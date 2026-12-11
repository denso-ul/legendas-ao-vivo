"""Onde o app guarda modelos, configurações e chaves."""
import glob, os

# LEGENDAS_BASE serve para testes
BASE = os.environ.get("LEGENDAS_BASE") or os.path.join(os.environ["LOCALAPPDATA"], "LegendasAoVivo")


def pastas_cuda():
    """Bibliotecas da NVIDIA: as baixadas pelo app ou as de uma instalação antiga."""
    achadas = [os.path.join(BASE, "cuda")] + glob.glob(
        os.path.join(BASE, "venv", "Lib", "site-packages", "nvidia", "*", "bin"))
    return [p for p in achadas if os.path.isdir(p)]
