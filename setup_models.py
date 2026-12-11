"""First run: downloads the AI models (and the NVIDIA libraries, if there is a card), verifying each file."""
import hashlib, os, shutil, threading, time, urllib.error, urllib.request, zipfile

from paths import DATA_DIR, cuda_dirs
from i18n import T
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout

_W = "https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/"
_N = "https://huggingface.co/OpenNMT/nllb-200-distilled-1.3B-ct2-int8/resolve/70f572adafa4794890ce7826156a4209717855af/"
_P = "https://files.pythonhosted.org/packages/"
# (address, destination, size, sha256)
MODELS = [
    (_W + "config.json", "modelos/whisper/config.json", 2263,
     "b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e"),
    (_W + "preprocessor_config.json", "modelos/whisper/preprocessor_config.json", 340,
     "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711"),
    (_W + "tokenizer.json", "modelos/whisper/tokenizer.json", 2710337,
     "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd"),
    (_W + "vocabulary.json", "modelos/whisper/vocabulary.json", 1068114,
     "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1"),
    (_N + "config.json", "modelos/nllb/config.json", 1071,
     "bb11352c2579e31d4251500cd3d813beb6ab083c8a60268db52e9698c1c9cda2"),
    (_N + "shared_vocabulary.json", "modelos/nllb/shared_vocabulary.json", 5921176,
     "af53bfd0e6f726209e7325e45b87ab3b14e5856f7d42d7b9be91de3287c45267"),
    (_N + "tokenizer.json", "modelos/nllb/tokenizer.json", 17331176,
     "e316b82de11d0f951f370943b3c438311629547285129b0b81dadabd01bca665"),
    ("https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/"
     "wespeaker_en_voxceleb_resnet34_LM.onnx", "modelos/voz/voz.onnx", 26530589,
     "ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b"),
    (_W + "model.bin", "modelos/whisper/model.bin", 1617884929,
     "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da"),
    (_N + "model.bin", "modelos/nllb/model.bin", 1377755738,
     "89dc4b9eb7f4dcd3ff36023c9b1c55fcecb47ddc0df97ab31b068ef9cf194940"),
]
CUDA = [
    (_P + "20/e2/fc9a0e985249d873150276d5afb02e39a66817fedbf1a385724393e505ed/"
     "nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl", "cuda/cublas.zip", 553162896,
     "623f43027d40d44ceadf0043f002bd25cf353e8f13ce90b9a87057019f560661"),
    (_P + "3e/fe/ed733d2337cdde5af83f6520778c90d5fe6bd5e5cbca16e368e8392ae5f8/"
     "nvidia_cudnn_cu12-9.29.0.40-py3-none-win_amd64.whl", "cuda/cudnn.zip", 698319054,
     "69e3b98a4307d9981cdb9503e252a9c7d1d760ded838b5728db98b714ba97088"),
]


def _target_path(item):
    return os.path.join(DATA_DIR, *item[1].split("/"))


def has_nvidia():
    return os.path.exists(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvcuda.dll"))


def _missing_cuda(item):
    if os.path.exists(_target_path(item) + ".ok"):
        return False
    probe = "cublas64_12.dll" if "cublas" in item[1] else "cudnn64_9.dll"
    # older install, made with a venv
    return not any(os.path.exists(os.path.join(p, probe)) for p in cuda_dirs() if "venv" in p)


def missing_files():
    f = [i for i in MODELS if not os.path.exists(_target_path(i)) or os.path.getsize(_target_path(i)) != i[2]]
    if has_nvidia():
        f += [i for i in CUDA if _missing_cuda(i)]
    return f


class Cancelled(Exception):
    pass


class Corrupted(Exception):
    pass


def _download(item, progressed, stop):
    url, _, size, sha = item
    target, part = _target_path(item), _target_path(item) + ".part"
    os.makedirs(os.path.dirname(target), exist_ok=True)
    h = hashlib.sha256()
    bytes_done = 0
    if os.path.exists(part) and os.path.getsize(part) <= size:  # resume where it stopped
        with open(part, "rb") as f:
            while b := f.read(1 << 20):
                if stop.is_set():
                    raise Cancelled
                h.update(b)
                bytes_done += len(b)
        progressed(bytes_done)
    if bytes_done < size:
        req = urllib.request.Request(url, headers={"User-Agent": "LegendasAoVivo",
                                                   **({"Range": f"bytes={bytes_done}-"} if bytes_done else {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            if bytes_done and r.status != 206:  # the server started over
                progressed(-bytes_done)
                h, bytes_done = hashlib.sha256(), 0
            with open(part, "ab" if bytes_done else "wb") as f:
                while b := r.read(1 << 18):
                    if stop.is_set():
                        raise Cancelled
                    f.write(b)
                    h.update(b)
                    bytes_done += len(b)
                    progressed(len(b))
        if bytes_done < size:
            raise ConnectionError("incomplete download")
    if bytes_done != size or h.hexdigest() != sha:
        os.remove(part)
        progressed(-bytes_done)
        raise Corrupted(os.path.basename(target))
    os.replace(part, target)


def _extract(item):
    """Takes only the libraries out of the NVIDIA package."""
    package = _target_path(item)
    with zipfile.ZipFile(package) as z:
        for n in z.namelist():
            base = os.path.basename(n)
            if "/bin/" in n and base.endswith(".dll") and not base.startswith(("nvblas", "nvrtc64_120_0.alt")):
                dest = os.path.join(os.path.dirname(package), base)
                with z.open(n) as src, open(dest + ".part", "wb") as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
                os.replace(dest + ".part", dest)
    open(package + ".ok", "w").close()
    os.remove(package)


def download_all(items, progressed, stop, notice=lambda t: None):
    for item in items:
        wait_s, attempt, complete = 0, 0, False
        while not complete:
            counted = [0]

            def count_bytes(n):
                counted[0] += n
                progressed(n)
            try:
                _download(item, count_bytes, stop)
                if item in CUDA:
                    notice(T("Preparing the graphics card libraries…"))
                    _extract(item)
                complete = True
            except (urllib.error.URLError, ConnectionError, TimeoutError, OSError, Corrupted) as e:
                disk_full = isinstance(e, OSError) and getattr(e, "errno", 0) == 28
                attempt += 1
                if disk_full or attempt > 5:
                    raise
                progressed(-counted[0])  # the next attempt counts again what is already on disk
                wait_s = min(15 * 2 ** (attempt - 1), 120)
                if isinstance(e, urllib.error.HTTPError):
                    ra = e.headers.get("Retry-After", "")
                    wait_s = max(wait_s, min(int(ra), 600)) if ra.isdigit() else wait_s
                notice(T("Connection failed. Trying again in {} s…").format(wait_s))
                if stop.wait(wait_s):
                    raise Cancelled
            finally:
                if stop.is_set() and not complete:
                    raise Cancelled


class SetupDialog(QDialog):
    progressed = Signal(float)
    noticed = Signal(str)
    ended = Signal(str)

    def __init__(self, items):
        super().__init__()
        self.items, self.total = items, sum(i[2] for i in items)
        self.bytes_done, self.stop, self.last = 0, threading.Event(), 0
        self.worker = None
        self.setWindowTitle(T("Live Subtitles"))
        self.setMinimumWidth(480)
        box = QVBoxLayout(self)
        box.setSpacing(12)
        self.text = QLabel(T("The AI models that understand and translate speech need to be downloaded ({} GB). "
                              "This happens only once; afterwards the app works offline.").format(
                                  f"{self.total / 1e9:.1f}"), wordWrap=True)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.hide()
        box.addWidget(self.text)
        box.addWidget(self.bar)
        h = QHBoxLayout()
        h.addStretch()
        self.no_button = QPushButton(T("Cancel"))
        self.yes_button = QPushButton(T("Download"))
        self.yes_button.setDefault(True)
        h.addWidget(self.no_button)
        h.addWidget(self.yes_button)
        box.addLayout(h)
        self.no_button.clicked.connect(self.reject)
        self.yes_button.clicked.connect(self.start_download)
        self.progressed.connect(self.display)
        self.noticed.connect(self.text.setText)
        self.ended.connect(self.finish)

    def start_download(self):
        free = shutil.disk_usage(os.path.splitdrive(os.path.abspath(DATA_DIR))[0] + os.sep).free
        # the NVIDIA libraries take more room once extracted
        needed = self.total + (3e9 if any(i in CUDA for i in self.items) else 5e8)
        if free < needed:
            self.text.setText(T("Not enough disk space: {} GB free needed.").format(f"{needed / 1e9:.0f}"))
            return
        self.yes_button.setEnabled(False)
        self.bar.show()
        self.bytes_done = 0
        self.stop.clear()
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def _run(self):
        def count_bytes(n):
            self.bytes_done += n
            if time.time() - self.last > 0.2:
                self.last = time.time()
                self.progressed.emit(self.bytes_done)
        try:
            download_all(self.items, count_bytes, self.stop, self.noticed.emit)
            self.ended.emit("")
        except Cancelled:
            pass
        except Exception as e:
            print("download:", type(e).__name__, e)
            self.ended.emit(T("Couldn't download. Check your internet and try again; what was already downloaded is "
                               "kept."))

    def display(self, n):
        self.bar.setValue(int(1000 * n / self.total))
        self.text.setText(T("Downloading… {} of {} GB").format(f"{n / 1e9:.2f}", f"{self.total / 1e9:.1f}"))

    def finish(self, error):
        if error:
            self.items = missing_files()
            self.total = max(1, sum(i[2] for i in self.items))
            self.text.setText(error)
            self.yes_button.setText(T("Try again"))
            self.yes_button.setEnabled(True)
        else:
            self.accept()

    def reject(self):
        self.stop.set()
        super().reject()
