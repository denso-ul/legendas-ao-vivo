"""Primeiro uso: baixa os modelos de IA (e as bibliotecas da NVIDIA, se houver placa), conferindo cada arquivo."""
import hashlib, os, shutil, threading, time, urllib.error, urllib.request, zipfile

from caminhos import BASE, pastas_cuda
from idioma import T
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout

_W = "https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/"
_N = "https://huggingface.co/OpenNMT/nllb-200-distilled-1.3B-ct2-int8/resolve/70f572adafa4794890ce7826156a4209717855af/"
_P = "https://files.pythonhosted.org/packages/"
# (endereço, destino, tamanho, sha256)
MODELOS = [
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


def _destino(item):
    return os.path.join(BASE, *item[1].split("/"))


def tem_nvidia():
    return os.path.exists(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvcuda.dll"))


def _falta_cuda(item):
    if os.path.exists(_destino(item) + ".ok"):
        return False
    prova = "cublas64_12.dll" if "cublas" in item[1] else "cudnn64_9.dll"
    # instalação antiga, feita pelo venv
    return not any(os.path.exists(os.path.join(p, prova)) for p in pastas_cuda() if "venv" in p)


def faltando():
    f = [i for i in MODELOS if not os.path.exists(_destino(i)) or os.path.getsize(_destino(i)) != i[2]]
    if tem_nvidia():
        f += [i for i in CUDA if _falta_cuda(i)]
    return f


class Cancelado(Exception):
    pass


class Corrompido(Exception):
    pass


def _baixar(item, andou, parar):
    url, _, tamanho, sha = item
    destino, parte = _destino(item), _destino(item) + ".parte"
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    h = hashlib.sha256()
    feito = 0
    if os.path.exists(parte) and os.path.getsize(parte) <= tamanho:  # continua de onde parou
        with open(parte, "rb") as f:
            while b := f.read(1 << 20):
                if parar.is_set():
                    raise Cancelado
                h.update(b)
                feito += len(b)
        andou(feito)
    if feito < tamanho:
        req = urllib.request.Request(url, headers={"User-Agent": "LegendasAoVivo",
                                                   **({"Range": f"bytes={feito}-"} if feito else {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            if feito and r.status != 206:  # o servidor recomeçou do zero
                andou(-feito)
                h, feito = hashlib.sha256(), 0
            with open(parte, "ab" if feito else "wb") as f:
                while b := r.read(1 << 18):
                    if parar.is_set():
                        raise Cancelado
                    f.write(b)
                    h.update(b)
                    feito += len(b)
                    andou(len(b))
        if feito < tamanho:
            raise ConnectionError("download incompleto")
    if feito != tamanho or h.hexdigest() != sha:
        os.remove(parte)
        andou(-feito)
        raise Corrompido(os.path.basename(destino))
    os.replace(parte, destino)


def _extrair(item):
    """Tira do pacote da NVIDIA só as bibliotecas."""
    pacote = _destino(item)
    with zipfile.ZipFile(pacote) as z:
        for n in z.namelist():
            base = os.path.basename(n)
            if "/bin/" in n and base.endswith(".dll") and not base.startswith(("nvblas", "nvrtc64_120_0.alt")):
                alvo = os.path.join(os.path.dirname(pacote), base)
                with z.open(n) as de, open(alvo + ".parte", "wb") as para:
                    shutil.copyfileobj(de, para, 1 << 20)
                os.replace(alvo + ".parte", alvo)
    open(pacote + ".ok", "w").close()
    os.remove(pacote)


def baixar_tudo(itens, andou, parar, aviso=lambda t: None):
    for item in itens:
        espera, tentativa, completo = 0, 0, False
        while not completo:
            contado = [0]

            def conta(n):
                contado[0] += n
                andou(n)
            try:
                _baixar(item, conta, parar)
                if item in CUDA:
                    aviso(T("Preparando as bibliotecas da placa de vídeo…"))
                    _extrair(item)
                completo = True
            except (urllib.error.URLError, ConnectionError, TimeoutError, OSError, Corrompido) as e:
                sem_espaco = isinstance(e, OSError) and getattr(e, "errno", 0) == 28
                tentativa += 1
                if sem_espaco or tentativa > 5:
                    raise
                andou(-contado[0])  # a próxima tentativa conta de novo o que já está no disco
                espera = min(15 * 2 ** (tentativa - 1), 120)
                if isinstance(e, urllib.error.HTTPError):
                    ra = e.headers.get("Retry-After", "")
                    espera = max(espera, min(int(ra), 600)) if ra.isdigit() else espera
                aviso(T("A conexão falhou. Tentando de novo em {} s…").format(espera))
                if parar.wait(espera):
                    raise Cancelado
            finally:
                if parar.is_set() and not completo:
                    raise Cancelado


class Preparar(QDialog):
    andou = Signal(float)
    avisou = Signal(str)
    acabou = Signal(str)

    def __init__(self, itens):
        super().__init__()
        self.itens, self.total = itens, sum(i[2] for i in itens)
        self.feito, self.parar, self.ultimo = 0, threading.Event(), 0
        self.trabalho = None
        self.setWindowTitle(T("Legendas ao Vivo"))
        self.setMinimumWidth(480)
        cx = QVBoxLayout(self)
        cx.setSpacing(12)
        self.texto = QLabel(T("Falta baixar os modelos de IA que entendem e traduzem a fala ({} GB). "
                              "É só na primeira vez, e depois o app funciona sem internet.").format(
                                  f"{self.total / 1e9:.1f}"), wordWrap=True)
        self.barra = QProgressBar()
        self.barra.setRange(0, 1000)
        self.barra.hide()
        cx.addWidget(self.texto)
        cx.addWidget(self.barra)
        h = QHBoxLayout()
        h.addStretch()
        self.nao = QPushButton(T("Cancelar"))
        self.sim = QPushButton(T("Baixar"))
        self.sim.setDefault(True)
        h.addWidget(self.nao)
        h.addWidget(self.sim)
        cx.addLayout(h)
        self.nao.clicked.connect(self.reject)
        self.sim.clicked.connect(self.comecar)
        self.andou.connect(self.mostrar)
        self.avisou.connect(self.texto.setText)
        self.acabou.connect(self.terminar)

    def comecar(self):
        livre = shutil.disk_usage(os.path.splitdrive(os.path.abspath(BASE))[0] + os.sep).free
        # as bibliotecas da NVIDIA ocupam mais depois de abertas
        precisa = self.total + (3e9 if any(i in CUDA for i in self.itens) else 5e8)
        if livre < precisa:
            self.texto.setText(T("Não há espaço no disco: são necessários {} GB livres.").format(f"{precisa / 1e9:.0f}"))
            return
        self.sim.setEnabled(False)
        self.barra.show()
        self.feito = 0
        self.parar.clear()
        self.trabalho = threading.Thread(target=self._rodar, daemon=True)
        self.trabalho.start()

    def _rodar(self):
        def conta(n):
            self.feito += n
            if time.time() - self.ultimo > 0.2:
                self.ultimo = time.time()
                self.andou.emit(self.feito)
        try:
            baixar_tudo(self.itens, conta, self.parar, self.avisou.emit)
            self.acabou.emit("")
        except Cancelado:
            pass
        except Exception as e:
            print("download:", type(e).__name__, e)
            self.acabou.emit(T("Não foi possível baixar. Confira a internet e tente de novo; o que já veio não se perde."))

    def mostrar(self, n):
        self.barra.setValue(int(1000 * n / self.total))
        self.texto.setText(T("Baixando… {} de {} GB").format(f"{n / 1e9:.2f}", f"{self.total / 1e9:.1f}"))

    def terminar(self, erro):
        if erro:
            self.itens = faltando()
            self.total = max(1, sum(i[2] for i in self.itens))
            self.texto.setText(erro)
            self.sim.setText(T("Tentar de novo"))
            self.sim.setEnabled(True)
        else:
            self.accept()

    def reject(self):
        self.parar.set()
        super().reject()
