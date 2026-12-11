"""Where the app keeps models, settings and keys."""
import glob, os

# LIVE_SUBTITLES_DATA is meant for tests
DATA_DIR = os.environ.get("LIVE_SUBTITLES_DATA") or os.path.join(os.environ["LOCALAPPDATA"], "LegendasAoVivo")
# folder names kept from version 1.0, so nobody downloads everything again
MODELS_DIR = os.path.join(DATA_DIR, "modelos")


def cuda_dirs():
    """NVIDIA libraries: downloaded by the app, or left by an older install."""
    found = [os.path.join(DATA_DIR, "cuda")] + glob.glob(
        os.path.join(DATA_DIR, "venv", "Lib", "site-packages", "nvidia", "*", "bin"))
    return [p for p in found if os.path.isdir(p)]
