"""Engine: PC audio -> Whisper -> translation. Emits events to the interface."""
import json, os, queue, re, subprocess, sys, threading, time
import numpy as np

import av
from paths import MODELS_DIR, cuda_dirs
import names
from i18n import T
from translators import OnlineReviser
import ctranslate2
from faster_whisper import WhisperModel
from faster_whisper.vad import VadOptions, get_speech_timestamps
from tokenizers import Tokenizer

SR = 16000


def enable_cuda():
    """Lets ctranslate2 find the NVIDIA libraries."""
    for d in cuda_dirs():
        os.add_dll_directory(d)
        os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]


SENTENCE_END = re.compile(r"[.!?。！？…][\"'”’)]*$")

DEFAULTS = {
    "source": None, "target": "pt", "pace": "balanced", "pause": 0.5, "preview": True,
    "audio_device": None, "speech_device": "auto", "translation_device": "auto",
    "terms": "", "keep_names": True,
    # the free translator leans towards European Portuguese
    "fixes": {"pt": "fixe = legal\nconnosco = conosco\nespectáculo = espetáculo\nfacto = fato\nequipa = equipe\n"
                    "ecrã = tela\ntelemóvel = celular\nautocarro = ônibus\ncontacto = contato\npara ti = para você"},
    "paused": False, "voices": True, "voice_sensitivity": 50, "max_voices": 6,
    "translator": "local", "models": {}, "urls": {},
}
# seconds between updates, preview beam, final beam, final translation beam
PACES = {"fast": (0.4, 1, 2, 1), "balanced": (0.6, 2, 5, 4), "accurate": (0.9, 5, 8, 6)}

# Whisper code -> name, NLLB code
LANGUAGES = {
    "pt": ("Portuguese", "por_Latn"), "en": ("English", "eng_Latn"), "es": ("Spanish", "spa_Latn"),
    "fr": ("French", "fra_Latn"), "de": ("German", "deu_Latn"), "it": ("Italian", "ita_Latn"),
    "ja": ("Japanese", "jpn_Jpan"), "ko": ("Korean", "kor_Hang"), "zh": ("Chinese", "zho_Hans"),
    "ru": ("Russian", "rus_Cyrl"), "ar": ("Arabic", "arb_Arab"), "hi": ("Hindi", "hin_Deva"),
    "tr": ("Turkish", "tur_Latn"), "pl": ("Polish", "pol_Latn"), "nl": ("Dutch", "nld_Latn"),
    "uk": ("Ukrainian", "ukr_Cyrl"), "sv": ("Swedish", "swe_Latn"), "id": ("Indonesian", "ind_Latn"),
    "vi": ("Vietnamese", "vie_Latn"), "th": ("Thai", "tha_Thai"),
}


def list_outputs():
    import pyaudiowpatch as pa
    p = pa.PyAudio()
    try:
        return [d["name"] for d in p.get_loopback_device_info_generator()]
    finally:
        p.terminate()


def apply_fixes(text, cfg):
    """User corrections, one per line: "wrong = right"."""
    for line in cfg["fixes"].get(cfg["target"], "").splitlines():
        a, sep, b = line.partition("=")
        if sep and a.strip():
            b = b.strip()
            text = re.sub(rf"(?<!\w){re.escape(a.strip())}(?!\w)",
                           lambda m: b[:1].upper() + b[1:] if m[0][:1].isupper() else b, text, flags=re.I)
    return text


def loopback_source(inbox, stop, error, cfg):
    """Captures what is playing on the audio output; follows device changes."""
    import pyaudiowpatch as pa
    while not stop.is_set():
        p = pa.PyAudio()
        st = None
        try:
            name = cfg["audio_device"]
            dev = next((d for d in p.get_loopback_device_info_generator() if d["name"] == name), None) if name else None
            dev = dev or p.get_default_wasapi_loopback()
            rate, channels = int(dev["defaultSampleRate"]), dev["maxInputChannels"]
            last = [time.time()]

            def cb(data, n, info, status):
                x = np.frombuffer(data, np.float32).reshape(-1, channels).mean(axis=1)
                inbox.put((rate, x))
                last[0] = time.time()
                return (None, pa.paContinue)

            st = p.open(format=pa.paFloat32, channels=channels, rate=rate, input=True,
                        input_device_index=dev["index"], frames_per_buffer=rate // 20,
                        stream_callback=cb)
            # No data = nothing playing, or the default output changed: reopen and check again.
            while not stop.is_set() and st.is_active() and cfg["audio_device"] == name and time.time() - last[0] < 3:
                time.sleep(0.2)
        except Exception as e:
            error(f"{T("Audio")}: {e}")
            stop.wait(2)
        finally:
            try:
                if st:
                    st.close()
            finally:
                p.terminate()


def file_source(path, inbox, stop):
    """For tests: feeds a file at real-time speed."""
    from faster_whisper.audio import decode_audio
    x, step = decode_audio(path), SR // 20
    t0 = time.time()
    for k, i in enumerate(range(0, len(x), step)):
        if stop.is_set():
            return
        inbox.put((SR, x[i:i + step]))
        time.sleep(max(0, t0 + (k + 1) * 0.05 - time.time()))


class Resampler:
    def __init__(self):
        self.rate, self.r = None, None

    def __call__(self, rate, x):
        if rate == SR:
            return x
        if rate != self.rate:
            self.rate, self.r = rate, av.AudioResampler("fltp", "mono", SR)
        f = av.AudioFrame.from_ndarray(np.ascontiguousarray(x, np.float32)[None, :], "fltp", "mono")
        f.sample_rate = rate
        s = [q.to_ndarray()[0] for q in self.r.resample(f)]
        return np.concatenate(s) if s else np.zeros(0, np.float32)


class LocalTranslator:
    def __init__(self, folder, device):
        self.tok = Tokenizer.from_file(os.path.join(folder, "tokenizer.json"))
        try:
            free = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                                       capture_output=True, text=True, creationflags=0x08000000).stdout.split()[0])
        except Exception:
            free = 0
        # on the GPU only with room to spare, to avoid competing with games for VRAM
        self.gpu = device == "gpu" or device == "auto" and free > 3000
        self.m = ctranslate2.Translator(folder, device="cuda", compute_type="int8_float16") if self.gpu else             ctranslate2.Translator(folder, device="cpu", compute_type="int8", intra_threads=6)

    def __call__(self, text, src, dst, beam):
        if src == dst or src not in LANGUAGES:
            return text
        a, b = LANGUAGES[src][1], LANGUAGES[dst][1]
        sentences = [f.strip() for f in re.split(r"(?<=[.!?。！？])\s*(?=\S)", text) if f.strip()] \
            if src in ("ja", "zh") else [f for f in re.split(r"(?<=[.!?])\s+", text) if f]
        inputs = [[a] + self.tok.encode(f, add_special_tokens=False).tokens + ["</s>"] for f in sentences]
        res = self.m.translate_batch(inputs, target_prefix=[[b]] * len(inputs), beam_size=beam,
                                     max_decoding_length=200, no_repeat_ngram_size=4)
        out = []
        for r in res:
            ids = [self.tok.token_to_id(t) for t in r.hypotheses[0] if t != b]
            out.append(self.tok.decode([i for i in ids if i is not None]).strip())
        return " ".join(out)


class Voices:
    """Recognizes who is speaking by comparing voice embeddings with those already heard."""

    def __init__(self, cfg):
        import sherpa_onnx
        self.cfg = cfg
        self.ex = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=os.path.join(MODELS_DIR, "voz", "voz.onnx"), num_threads=2, provider="cpu"))
        self.listing, self.last_id = [], None  # sum of the embeddings of each voice

    def reset(self):
        self.listing, self.last_id = [], None

    def threshold(self):  # sensitivity 0..100 -> minimum similarity to be the same voice
        return 0.2 + 0.5 * self.cfg["voice_sensitivity"] / 100

    def embedding(self, x):
        st = self.ex.create_stream()
        st.accept_waveform(SR, x)
        st.input_finished()
        e = np.array(self.ex.compute(st), np.float32)
        return e / (np.linalg.norm(e) + 1e-9)

    def changed(self, a, b):
        # stricter than the threshold: short clips vary a lot
        return float(self.embedding(a) @ self.embedding(b)) < self.threshold() * 0.75

    def identify(self, x, store):
        """Voice number. Only registers a new voice with store=True and enough speech."""
        if len(x) < SR:
            return self.last_id
        e = self.embedding(x)
        sim = [float(e @ (c / np.linalg.norm(c))) for c in self.listing]
        i = int(np.argmax(sim)) if sim else -1
        if i < 0 or sim[i] < self.threshold():
            if len(x) < 1.3 * SR:
                return self.last_id
            if len(self.listing) < int(self.cfg["max_voices"]):
                if not store:
                    return len(self.listing)
                self.listing.append(e)
                i = len(self.listing) - 1
        elif store:
            self.listing[i] = self.listing[i] + e
        if store:
            self.last_id = i
        return i


class Engine:
    """engine_event(dict): kind = status | partial | final | error"""

    def __init__(self, engine_event, config, audio_file=None):
        self.emit, self.cfg, self.audio_file = engine_event, config, audio_file
        for k, v in DEFAULTS.items():
            config.setdefault(k, json.loads(json.dumps(v)))
        self.stop = threading.Event()
        self.inbox = queue.Queue()
        self.cond = threading.Condition()
        self.finals, self.partial, self.last_partial = [], None, None
        self.lang, self.busy_since, self.votes, self.count = None, None, (None, 0), 0

    def start(self):
        threading.Thread(target=self._guard, args=(self._listen,), daemon=True).start()

    def _guard(self, f):
        try:
            f()
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.emit({"kind": "error", "text": f"{type(e).__name__}: {e}"})

    def _load_whisper(self):
        folder = os.path.join(MODELS_DIR, "whisper")
        try:
            if self.cfg["speech_device"] == "cpu":
                raise RuntimeError("CPU chosen in settings")
            m = WhisperModel(folder, device="cuda", compute_type="int8_float16")
            list(m.transcribe(np.zeros(SR, np.float32), language="en")[0])  # fails right away if VRAM is short
            return m, "GPU"
        except Exception as e:
            print("GPU unavailable:", e)
            return WhisperModel(folder, device="cpu", compute_type="int8", cpu_threads=8), "CPU"

    def _listen(self):
        self.emit({"kind": "status", "text": T("Loading models…")})
        enable_cuda()
        self.w, device = self._load_whisper()
        self.translator = LocalTranslator(os.path.join(MODELS_DIR, "nllb"), self.cfg["translation_device"])
        threading.Thread(target=self._guard, args=(self._translate_loop,), daemon=True).start()
        try:
            self.voices = Voices(self.cfg)
        except Exception as e:
            print("voices:", e)
            self.voices = None
        self.reviser = OnlineReviser(self.emit, self.cfg, apply_fixes, LANGUAGES)
        threading.Thread(target=self._watchdog, daemon=True).start()
        dest, args = (file_source, (self.audio_file, self.inbox, self.stop)) if self.audio_file else \
            (loopback_source, (self.inbox, self.stop, lambda t: self.emit({"kind": "error", "text": t}), self.cfg))
        threading.Thread(target=dest, args=args, daemon=True).start()
        self.emit({"kind": "status", "text": T("Listening to PC audio (speech: {}, translation: {})").format(
            device, "GPU" if self.translator.gpu else "CPU")})

        vad = VadOptions(min_silence_duration_ms=200, speech_pad_ms=100)
        resample, buf, fresh = Resampler(), np.zeros(0, np.float32), 0
        while not self.stop.is_set():
            chunks = []
            try:
                chunks.append(resample(*self.inbox.get(timeout=0.25)))
                while True:
                    chunks.append(resample(*self.inbox.get_nowait()))
            except queue.Empty:
                if not chunks and len(buf):  # loopback sends nothing while everything is silent
                    chunks.append(np.zeros(SR // 4, np.float32))
            if not chunks:
                continue
            if self.cfg["paused"]:
                buf, fresh = np.zeros(0, np.float32), 0
                continue
            x = np.concatenate(chunks)
            interval, pause = PACES[self.cfg["pace"]][0], float(self.cfg["pause"])
            buf, fresh = np.concatenate([buf, x])[-30 * SR:], fresh + len(x)
            if fresh < interval * SR:
                continue
            fresh, now = 0, time.time()
            speech = get_speech_timestamps(buf, vad)
            if not speech:
                buf = buf[-SR // 2:]
                continue
            begin = max(0, speech[0]["start"] - SR // 5)
            buf, end = buf[begin:], speech[-1]["end"] - begin
            dur = len(buf) / SR
            ended = len(buf) - end >= pause * SR
            clip = buf[:end + SR // 5] if ended else buf
            switch_at = self._find_speaker_change(buf, speech, begin)
            if switch_at:  # someone else started speaking: close the previous sentence
                words, lang = self._transcribe(buf[:switch_at], True)
                self._final(words, lang, float(now - (len(buf) - switch_at) / SR), buf[:switch_at])
                buf = buf[switch_at:]
                continue
            words, lang = self._transcribe(clip, ended)
            if ended:
                self._final(words, lang, float(now - (len(buf) - end) / SR), clip)
                buf = buf[end:]
                continue
            cut = self._find_cut(words, dur)
            if cut:
                t = words[cut - 1].end
                # cut in the middle of the pause before the next word
                t = (t + words[cut].start) / 2 if cut < len(words) else t
                self._final(words[:cut], lang, float(now - (dur - t)), buf[:int(t * SR)])
                buf, words = buf[int(t * SR):], words[cut:]
            elif dur > 20:
                buf = buf[-5 * SR:]  # nothing useful recognized; move on
            txt = "".join(p.word for p in words).strip()
            if txt and self.cfg["preview"] and txt != self.last_partial:
                self.last_partial = txt
                voice = self._who(buf, False)
                with self.cond:
                    self.partial = (txt, lang, voice)
                    self.cond.notify()

    def _transcribe(self, x, final):
        self.busy_since = time.time()
        lang = self._detect_language(x)
        segs, info = self.w.transcribe(
            x, language=lang, beam_size=PACES[self.cfg["pace"]][2 if final else 1],
            hotwords=self.cfg["terms"].strip() or None,
            word_timestamps=True, condition_on_previous_text=False, temperature=[0.0, 0.4] if final else 0.0)
        ps = []
        for s in segs:
            if s.no_speech_prob > 0.7 and s.avg_logprob < -0.7 or s.avg_logprob < -1.3 \
                    or s.compression_ratio > 2.4:
                continue  # probably a hallucination
            ps += s.words or []
        self.busy_since = None
        return ps, info.language

    def _detect_language(self, x):
        """Language of the clip. Speech already in the subtitle language is recognized right away, so it gets no
        subtitle. Between foreign languages it only switches after 3 firm detections in a row, because accents and
        short clips mislead."""
        source, target = self.cfg["source"], self.cfg["target"]
        if self.lang == target:
            self.lang = None  # the user changed the subtitle language
        if len(x) < SR and (source or self.lang):
            return source or self.lang
        detected, prob, chances = self.w.detect_language(x)
        if dict(chances).get(target, 0) >= 0.75:
            return target
        if source:
            return source
        if not self.lang:
            if len(x) >= 2 * SR and prob > 0.6 and detected != target:
                self.lang = detected
            return detected
        if detected in (self.lang, target) or prob < 0.8 or len(x) < 3 * SR:
            if detected == self.lang:
                self.votes = (None, 0)
            return self.lang
        n = self.votes[1] + 1 if self.votes[0] == detected else 1
        self.votes = (detected, n)
        if n >= 3:
            self.lang, self.votes = detected, (None, 0)
        return self.lang

    def _watchdog(self):
        while not self.stop.wait(2):
            t = self.busy_since
            if t and time.time() - t > 6:
                self.emit({"kind": "error", "text": T("Graphics card overloaded (is a game open?). Subtitles are stalled.")})

    def _who(self, x, store):
        if not (self.voices and self.cfg["voices"]):
            return None
        try:
            return self.voices.identify(x, store)
        except Exception as e:
            print("voices:", e)
            return None

    def _find_speaker_change(self, buf, speech, begin):
        """Sample where the voice changes inside the clip (0 = no change)."""
        if not (self.voices and self.cfg["voices"]):
            return 0
        for k in range(len(speech) - 1, 0, -1):
            a, b = speech[k - 1]["end"] - begin, speech[k]["start"] - begin
            if a >= SR and speech[-1]["end"] - begin - b >= 1.3 * SR and self.voices.changed(buf[:a], buf[b:]):
                return max(0, (a + b) // 2)
        return 0

    @staticmethod
    def _find_cut(ps, dur):
        """Index up to which words can become a final subtitle (0 = none)."""
        if dur >= 3:
            for i in range(len(ps) - 1, 0, -1):
                if SENTENCE_END.search(ps[i - 1].word) and ps[i - 1].end < dur - 0.8:
                    return i
        if dur >= 11 and len(ps) > 3:  # sentence too long: longest pause in the second half
            c = [(ps[i].start - ps[i - 1].end, i) for i in range(len(ps) // 2, len(ps) - 1)]
            return max(c)[1] if c else 0
        return 0

    def _final(self, ps, lang, speech_time, audio):
        if lang == self.cfg["target"]:
            with self.cond:
                self.partial = None
            return  # already in the language the user understands
        txt = ""
        for a, p in zip([None] + ps[:-1], ps):
            # pause + capital letter without a period: it's a new sentence, and the translator must know
            if a and p.start - a.end > 0.4 and p.word.strip()[:1].isupper() and txt[-1:].isalnum():
                txt += "."
            txt += p.word
        txt = txt.strip()
        if re.search(r"\w", txt):
            voice = self._who(audio, True)
            with self.cond:
                self.finals.append((txt, lang, voice, speech_time))
                self.partial = None
                self.cond.notify()

    def _translate_loop(self):
        while not self.stop.is_set():
            with self.cond:
                self.cond.wait_for(lambda: self.finals or self.partial, 0.5)
                if self.finals:
                    item, kind = self.finals.pop(0), "final"
                elif self.partial:
                    item, kind, self.partial = self.partial, "partial", None
                else:
                    continue
            if item[1] == self.cfg["target"] or item[1] not in LANGUAGES:
                continue  # nothing to translate
            beam = PACES[self.cfg["pace"]][3] if kind == "final" else 1
            keep = names.find(item[0], item[1], self.cfg["terms"]) if self.cfg["keep_names"] else []
            t = names.translate_keeping(item[0], keep, lambda x: self.translator(x, item[1], self.cfg["target"], beam))
            if names.same(t, item[0]):
                continue  # only a name, for instance: the subtitle would add nothing
            t = apply_fixes(t, self.cfg)
            e = {"kind": kind, "original": item[0], "text": t, "lang": item[1], "voice": item[2]}
            if kind == "final":
                self.count += 1
                e.update(delay=time.time() - item[3], id=self.count, provisional=self.reviser.active())
            self.emit(e)
            if e.get("provisional"):
                self.reviser.submit(e)


if __name__ == "__main__":  # test without the interface: engine.py [file] [seconds]
    sys.stdout.reconfigure(encoding="utf-8")
    path = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else None
    t0 = time.time()
    m = Engine(lambda e: print(f"{time.time() - t0:6.1f}s", json.dumps(e, ensure_ascii=False), flush=True),
              {"source": None, "target": "pt"}, path)
    m.start()
    time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 60)
    m.stop.set()
    time.sleep(1)
    os._exit(0)
