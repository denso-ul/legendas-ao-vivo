"""Motor: áudio do PC -> Whisper -> tradução. Emite eventos para a interface."""
import json, os, queue, re, subprocess, sys, threading, time
import numpy as np

import av
from caminhos import BASE, pastas_cuda
from idioma import T
from tradutores import Revisor
import ctranslate2
from faster_whisper import WhisperModel
from faster_whisper.vad import VadOptions, get_speech_timestamps
from tokenizers import Tokenizer

SR = 16000


def ligar_cuda():
    """Deixa o ctranslate2 achar as bibliotecas da NVIDIA."""
    for d in pastas_cuda():
        os.add_dll_directory(d)
        os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]


FIM_FRASE = re.compile(r"[.!?。！？…][\"'”’)]*$")

PADRAO = {
    "origem": None, "destino": "pt", "ritmo": "equilibrado", "pausa": 0.5, "previa": True,
    "dispositivo": None, "termos": "", "trocas": {"pt": "fixe = legal\nconnosco = conosco\nespectáculo = espetáculo\nfacto = fato\nequipa = equipe\necrã = tela\ntelemóvel = celular\nautocarro = ônibus\ncontacto = contato\npara ti = para você"}, "disp_fala": "auto", "disp_trad": "auto",
    "pausado": False, "vozes": True, "sensib": 50, "max_vozes": 6,
    "tradutor": "local", "modelos": {}, "urls": {},
}
# intervalo entre atualizações (s), feixe da prévia, feixe final, feixe da tradução final
RITMOS = {"rapido": (0.4, 1, 2, 1), "equilibrado": (0.6, 2, 5, 4), "preciso": (0.9, 5, 8, 6)}

# nome, código do Whisper -> código do NLLB
IDIOMAS = {
    "pt": ("Português", "por_Latn"), "en": ("Inglês", "eng_Latn"), "es": ("Espanhol", "spa_Latn"),
    "fr": ("Francês", "fra_Latn"), "de": ("Alemão", "deu_Latn"), "it": ("Italiano", "ita_Latn"),
    "ja": ("Japonês", "jpn_Jpan"), "ko": ("Coreano", "kor_Hang"), "zh": ("Chinês", "zho_Hans"),
    "ru": ("Russo", "rus_Cyrl"), "ar": ("Árabe", "arb_Arab"), "hi": ("Hindi", "hin_Deva"),
    "tr": ("Turco", "tur_Latn"), "pl": ("Polonês", "pol_Latn"), "nl": ("Holandês", "nld_Latn"),
    "uk": ("Ucraniano", "ukr_Cyrl"), "sv": ("Sueco", "swe_Latn"), "id": ("Indonésio", "ind_Latn"),
    "vi": ("Vietnamita", "vie_Latn"), "th": ("Tailandês", "tha_Thai"),
}


def listar_saidas():
    import pyaudiowpatch as pa
    p = pa.PyAudio()
    try:
        return [d["name"] for d in p.get_loopback_device_info_generator()]
    finally:
        p.terminate()


def aplicar_trocas(texto, cfg):
    """Correções do usuário, uma por linha: "errado = certo"."""
    for linha in cfg["trocas"].get(cfg["destino"], "").splitlines():
        a, sep, b = linha.partition("=")
        if sep and a.strip():
            b = b.strip()
            texto = re.sub(rf"(?<!\w){re.escape(a.strip())}(?!\w)",
                           lambda m: b[:1].upper() + b[1:] if m[0][:1].isupper() else b, texto, flags=re.I)
    return texto


def fonte_loopback(fila, parar, erro, cfg):
    """Captura o que está tocando na saída de áudio padrão; segue trocas de dispositivo."""
    import pyaudiowpatch as pa
    while not parar.is_set():
        p = pa.PyAudio()
        st = None
        try:
            nome = cfg["dispositivo"]
            dev = next((d for d in p.get_loopback_device_info_generator() if d["name"] == nome), None) if nome else None
            dev = dev or p.get_default_wasapi_loopback()
            taxa, canais = int(dev["defaultSampleRate"]), dev["maxInputChannels"]
            ultimo = [time.time()]

            def cb(dados, n, info, status):
                x = np.frombuffer(dados, np.float32).reshape(-1, canais).mean(axis=1)
                fila.put((taxa, x))
                ultimo[0] = time.time()
                return (None, pa.paContinue)

            st = p.open(format=pa.paFloat32, channels=canais, rate=taxa, input=True,
                        input_device_index=dev["index"], frames_per_buffer=taxa // 20,
                        stream_callback=cb)
            # Sem dados = nada tocando, ou a saída padrão mudou: reabre e confere de novo.
            while not parar.is_set() and st.is_active() and cfg["dispositivo"] == nome and time.time() - ultimo[0] < 3:
                time.sleep(0.2)
        except Exception as e:
            erro(f"{T('Áudio')}: {e}")
            parar.wait(2)
        finally:
            try:
                if st:
                    st.close()
            finally:
                p.terminate()


def fonte_arquivo(caminho, fila, parar):
    """Para testes: entrega um arquivo em velocidade real."""
    from faster_whisper.audio import decode_audio
    x, passo = decode_audio(caminho), SR // 20
    t0 = time.time()
    for k, i in enumerate(range(0, len(x), passo)):
        if parar.is_set():
            return
        fila.put((SR, x[i:i + passo]))
        time.sleep(max(0, t0 + (k + 1) * 0.05 - time.time()))


class Reamostrador:
    def __init__(self):
        self.taxa, self.r = None, None

    def __call__(self, taxa, x):
        if taxa == SR:
            return x
        if taxa != self.taxa:
            self.taxa, self.r = taxa, av.AudioResampler("fltp", "mono", SR)
        f = av.AudioFrame.from_ndarray(np.ascontiguousarray(x, np.float32)[None, :], "fltp", "mono")
        f.sample_rate = taxa
        s = [q.to_ndarray()[0] for q in self.r.resample(f)]
        return np.concatenate(s) if s else np.zeros(0, np.float32)


class Tradutor:
    def __init__(self, pasta, onde):
        self.tok = Tokenizer.from_file(os.path.join(pasta, "tokenizer.json"))
        try:
            livre = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                                       capture_output=True, text=True, creationflags=0x08000000).stdout.split()[0])
        except Exception:
            livre = 0
        # na GPU só com folga, para não disputar VRAM com jogos
        self.gpu = onde == "gpu" or onde == "auto" and livre > 3000
        self.m = ctranslate2.Translator(pasta, device="cuda", compute_type="int8_float16") if self.gpu else             ctranslate2.Translator(pasta, device="cpu", compute_type="int8", intra_threads=6)

    def __call__(self, texto, de, para, feixe):
        if de == para or de not in IDIOMAS:
            return texto
        a, b = IDIOMAS[de][1], IDIOMAS[para][1]
        frases = [f.strip() for f in re.split(r"(?<=[.!?。！？])\s*(?=\S)", texto) if f.strip()] \
            if de in ("ja", "zh") else [f for f in re.split(r"(?<=[.!?])\s+", texto) if f]
        ent = [[a] + self.tok.encode(f, add_special_tokens=False).tokens + ["</s>"] for f in frases]
        res = self.m.translate_batch(ent, target_prefix=[[b]] * len(ent), beam_size=feixe,
                                     max_decoding_length=200, no_repeat_ngram_size=4)
        out = []
        for r in res:
            ids = [self.tok.token_to_id(t) for t in r.hypotheses[0] if t != b]
            out.append(self.tok.decode([i for i in ids if i is not None]).strip())
        return " ".join(out)


class Vozes:
    """Reconhece quem fala comparando a "impressão" da voz com as já ouvidas."""

    def __init__(self, cfg):
        import sherpa_onnx
        self.cfg = cfg
        self.ex = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=os.path.join(BASE, "modelos", "voz", "voz.onnx"), num_threads=2, provider="cpu"))
        self.lista, self.ultima = [], None  # somas das impressões de cada voz

    def zerar(self):
        self.lista, self.ultima = [], None

    def limiar(self):  # sensibilidade 0..100 -> semelhança mínima para ser a mesma voz
        return 0.2 + 0.5 * self.cfg["sensib"] / 100

    def impressao(self, x):
        st = self.ex.create_stream()
        st.accept_waveform(SR, x)
        st.input_finished()
        e = np.array(self.ex.compute(st), np.float32)
        return e / (np.linalg.norm(e) + 1e-9)

    def mudou(self, a, b):
        # mais rígido que o limiar: trechos curtos variam bastante
        return float(self.impressao(a) @ self.impressao(b)) < self.limiar() * 0.75

    def quem(self, x, gravar):
        """Número da voz. Só cadastra voz nova com gravar=True e fala suficiente."""
        if len(x) < SR:
            return self.ultima
        e = self.impressao(x)
        sim = [float(e @ (c / np.linalg.norm(c))) for c in self.lista]
        i = int(np.argmax(sim)) if sim else -1
        if i < 0 or sim[i] < self.limiar():
            if len(x) < 1.3 * SR:
                return self.ultima
            if len(self.lista) < int(self.cfg["max_vozes"]):
                if not gravar:
                    return len(self.lista)
                self.lista.append(e)
                i = len(self.lista) - 1
        elif gravar:
            self.lista[i] = self.lista[i] + e
        if gravar:
            self.ultima = i
        return i


class Motor:
    """evento(dict): tipo = status | parcial | final | erro"""

    def __init__(self, evento, config, arquivo=None):
        self.ev, self.cfg, self.arquivo = evento, config, arquivo
        for k, v in PADRAO.items():
            config.setdefault(k, json.loads(json.dumps(v)))
        self.parar = threading.Event()
        self.fila = queue.Queue()
        self.cond = threading.Condition()
        self.finais, self.parcial, self.ult_parcial = [], None, None
        self.lingua, self.ocupado, self.votos, self.num = None, None, (None, 0), 0

    def iniciar(self):
        threading.Thread(target=self._seguro, args=(self._ouvir,), daemon=True).start()

    def _seguro(self, f):
        try:
            f()
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.ev({"tipo": "erro", "texto": f"{type(e).__name__}: {e}"})

    def _carregar_whisper(self):
        pasta = os.path.join(BASE, "modelos", "whisper")
        try:
            if self.cfg["disp_fala"] == "cpu":
                raise RuntimeError("CPU escolhida nas configurações")
            m = WhisperModel(pasta, device="cuda", compute_type="int8_float16")
            list(m.transcribe(np.zeros(SR, np.float32), language="en")[0])  # falha já se faltar VRAM
            return m, "GPU"
        except Exception as e:
            print("GPU indisponível:", e)
            return WhisperModel(pasta, device="cpu", compute_type="int8", cpu_threads=8), "CPU"

    def _ouvir(self):
        self.ev({"tipo": "status", "texto": T("Carregando modelos…")})
        ligar_cuda()
        self.w, onde = self._carregar_whisper()
        self.trad = Tradutor(os.path.join(BASE, "modelos", "nllb"), self.cfg["disp_trad"])
        threading.Thread(target=self._seguro, args=(self._traduzir,), daemon=True).start()
        try:
            self.vozes = Vozes(self.cfg)
        except Exception as e:
            print("vozes:", e)
            self.vozes = None
        self.revisor = Revisor(self.ev, self.cfg, aplicar_trocas, IDIOMAS)
        threading.Thread(target=self._vigiar, daemon=True).start()
        alvo, args = (fonte_arquivo, (self.arquivo, self.fila, self.parar)) if self.arquivo else \
            (fonte_loopback, (self.fila, self.parar, lambda t: self.ev({"tipo": "erro", "texto": t}), self.cfg))
        threading.Thread(target=alvo, args=args, daemon=True).start()
        self.ev({"tipo": "status", "texto": T("Ouvindo o áudio do PC (fala: {}, tradução: {})").format(
            onde, "GPU" if self.trad.gpu else "CPU")})

        vad = VadOptions(min_silence_duration_ms=200, speech_pad_ms=100)
        ream, buf, novo = Reamostrador(), np.zeros(0, np.float32), 0
        while not self.parar.is_set():
            partes = []
            try:
                partes.append(ream(*self.fila.get(timeout=0.25)))
                while True:
                    partes.append(ream(*self.fila.get_nowait()))
            except queue.Empty:
                if not partes and len(buf):  # loopback não manda nada quando está tudo mudo
                    partes.append(np.zeros(SR // 4, np.float32))
            if not partes:
                continue
            if self.cfg["pausado"]:
                buf, novo = np.zeros(0, np.float32), 0
                continue
            x = np.concatenate(partes)
            intervalo, pausa = RITMOS[self.cfg["ritmo"]][0], float(self.cfg["pausa"])
            buf, novo = np.concatenate([buf, x])[-30 * SR:], novo + len(x)
            if novo < intervalo * SR:
                continue
            novo, agora = 0, time.time()
            fala = get_speech_timestamps(buf, vad)
            if not fala:
                buf = buf[-SR // 2:]
                continue
            ini = max(0, fala[0]["start"] - SR // 5)
            buf, fim = buf[ini:], fala[-1]["end"] - ini
            dur = len(buf) / SR
            acabou = len(buf) - fim >= pausa * SR
            trecho = buf[:fim + SR // 5] if acabou else buf
            troca = self._achar_troca(buf, fala, ini)
            if troca:  # outra pessoa começou a falar: fecha a frase da anterior
                palavras, lingua = self._transcrever(buf[:troca], True)
                self._final(palavras, lingua, float(agora - (len(buf) - troca) / SR), buf[:troca])
                buf = buf[troca:]
                continue
            palavras, lingua = self._transcrever(trecho, acabou)
            if acabou:
                self._final(palavras, lingua, float(agora - (len(buf) - fim) / SR), trecho)
                buf = buf[fim:]
                continue
            corte = self._achar_corte(palavras, dur)
            if corte:
                t = palavras[corte - 1].end
                # corta no meio da pausa até a próxima palavra
                t = (t + palavras[corte].start) / 2 if corte < len(palavras) else t
                self._final(palavras[:corte], lingua, float(agora - (dur - t)), buf[:int(t * SR)])
                buf, palavras = buf[int(t * SR):], palavras[corte:]
            elif dur > 20:
                buf = buf[-5 * SR:]  # não reconheceu nada útil; segue em frente
            txt = "".join(p.word for p in palavras).strip()
            if txt and self.cfg["previa"] and txt != self.ult_parcial:
                self.ult_parcial = txt
                voz = self._quem(buf, False)
                with self.cond:
                    self.parcial = (txt, lingua, voz)
                    self.cond.notify()

    def _transcrever(self, x, final):
        self.ocupado = time.time()
        lingua = self.cfg.get("origem") or self._detectar(x)
        segs, info = self.w.transcribe(
            x, language=lingua, beam_size=RITMOS[self.cfg["ritmo"]][2 if final else 1],
            hotwords=self.cfg["termos"].strip() or None,
            word_timestamps=True, condition_on_previous_text=False, temperature=[0.0, 0.4] if final else 0.0)
        ps = []
        for s in segs:
            if s.no_speech_prob > 0.7 and s.avg_logprob < -0.7 or s.avg_logprob < -1.3 \
                    or s.compression_ratio > 2.4:
                continue  # provável alucinação
            ps += s.words or []
        self.ocupado = None
        return ps, info.language

    def _detectar(self, x):
        """Idioma estável: sotaque e trecho curto enganam, então só troca após 3 detecções firmes seguidas."""
        if self.lingua and len(x) < 3 * SR:
            return self.lingua
        ling, prob, _ = self.w.detect_language(x)
        if not self.lingua:
            if len(x) >= 2 * SR and prob > 0.6:
                self.lingua = ling
            return ling
        if ling == self.lingua or prob < 0.8:
            self.votos = (None, 0)
            return self.lingua
        n = self.votos[1] + 1 if self.votos[0] == ling else 1
        self.votos = (ling, n)
        if n >= 3:
            self.lingua, self.votos = ling, (None, 0)
        return self.lingua

    def _vigiar(self):
        while not self.parar.wait(2):
            t = self.ocupado
            if t and time.time() - t > 6:
                self.ev({"tipo": "erro", "texto": T("Placa de vídeo sobrecarregada (jogo aberto?). As legendas estão paradas.")})

    def _quem(self, x, gravar):
        if not (self.vozes and self.cfg["vozes"]):
            return None
        try:
            return self.vozes.quem(x, gravar)
        except Exception as e:
            print("vozes:", e)
            return None

    def _achar_troca(self, buf, fala, ini):
        """Amostra onde a voz muda dentro do trecho (0 = não muda)."""
        if not (self.vozes and self.cfg["vozes"]):
            return 0
        for k in range(len(fala) - 1, 0, -1):
            a, b = fala[k - 1]["end"] - ini, fala[k]["start"] - ini
            if a >= SR and fala[-1]["end"] - ini - b >= 1.3 * SR and self.vozes.mudou(buf[:a], buf[b:]):
                return max(0, (a + b) // 2)
        return 0

    @staticmethod
    def _achar_corte(ps, dur):
        """Índice até onde as palavras já podem virar legenda definitiva (0 = nenhum)."""
        if dur >= 3:
            for i in range(len(ps) - 1, 0, -1):
                if FIM_FRASE.search(ps[i - 1].word) and ps[i - 1].end < dur - 0.8:
                    return i
        if dur >= 11 and len(ps) > 3:  # frase longa demais: maior pausa na segunda metade
            c = [(ps[i].start - ps[i - 1].end, i) for i in range(len(ps) // 2, len(ps) - 1)]
            return max(c)[1] if c else 0
        return 0

    def _final(self, ps, lingua, t_fala, audio):
        txt = ""
        for a, p in zip([None] + ps[:-1], ps):
            # pausa + maiúscula sem ponto: é outra frase, e o tradutor precisa saber disso
            if a and p.start - a.end > 0.4 and p.word.strip()[:1].isupper() and txt[-1:].isalnum():
                txt += "."
            txt += p.word
        txt = txt.strip()
        if re.search(r"\w", txt):
            voz = self._quem(audio, True)
            with self.cond:
                self.finais.append((txt, lingua, voz, t_fala))
                self.parcial = None
                self.cond.notify()

    def _traduzir(self):
        while not self.parar.is_set():
            with self.cond:
                self.cond.wait_for(lambda: self.finais or self.parcial, 0.5)
                if self.finais:
                    item, tipo = self.finais.pop(0), "final"
                elif self.parcial:
                    item, tipo, self.parcial = self.parcial, "parcial", None
                else:
                    continue
            if item[1] == self.cfg["destino"] or item[1] not in IDIOMAS:
                continue  # nada a traduzir
            t = self.trad(item[0], item[1], self.cfg["destino"], RITMOS[self.cfg["ritmo"]][3] if tipo == "final" else 1)
            t = aplicar_trocas(t, self.cfg)
            e = {"tipo": tipo, "original": item[0], "texto": t, "lingua": item[1], "voz": item[2]}
            if tipo == "final":
                self.num += 1
                e.update(atraso=time.time() - item[3], id=self.num, provisorio=self.revisor.ligado())
            self.ev(e)
            if e.get("provisorio"):
                self.revisor.pedir(e)


if __name__ == "__main__":  # teste sem interface: motor.py [arquivo] [segundos]
    sys.stdout.reconfigure(encoding="utf-8")
    arq = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else None
    t0 = time.time()
    m = Motor(lambda e: print(f"{time.time() - t0:6.1f}s", json.dumps(e, ensure_ascii=False), flush=True),
              {"origem": None, "destino": "pt"}, arq)
    m.iniciar()
    time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 60)
    m.parar.set()
    time.sleep(1)
    os._exit(0)
