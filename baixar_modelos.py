"""Baixa os modelos (uma vez só, cerca de 3 GB)."""
import hashlib, os, sys, time, urllib.request
from huggingface_hub import hf_hub_download

PASTA = os.path.join(os.environ["LOCALAPPDATA"], "LegendasAoVivo", "modelos")
HF = {
    "whisper": ("mobiuslabsgmbh/faster-whisper-large-v3-turbo",
                ["config.json", "preprocessor_config.json", "tokenizer.json", "vocabulary.json", "model.bin"]),
    "nllb": ("OpenNMT/nllb-200-distilled-1.3B-ct2-int8",
             ["config.json", "shared_vocabulary.json", "tokenizer.json", "model.bin"]),
}
VOZ = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/"
       "wespeaker_en_voxceleb_resnet34_LM.onnx")
VOZ_SHA256 = "\ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b"

for pasta, (repo, arquivos) in HF.items():
    for a in arquivos:
        for tentativa in range(5):
            try:
                print("Baixando", pasta, a, flush=True)
                hf_hub_download(repo, a, local_dir=os.path.join(PASTA, pasta))
                break
            except Exception as e:
                if tentativa == 4:
                    sys.exit(f"Não foi possível baixar {a}: {e}")
                espera = 60 * 2 ** tentativa  # o site às vezes limita os downloads
                print(f"Falhou; nova tentativa em {espera} s.", flush=True)
                time.sleep(espera)

destino = os.path.join(PASTA, "voz", "voz.onnx")
if not os.path.exists(destino):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    print("Baixando modelo de vozes", flush=True)
    urllib.request.urlretrieve(VOZ, destino + ".parte")
    with open(destino + ".parte", "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != VOZ_SHA256:
            sys.exit("O modelo de vozes veio diferente do esperado. Tente de novo.")
    os.replace(destino + ".parte", destino)
print("Modelos prontos.")
