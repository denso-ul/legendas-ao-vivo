# Builds dist/LegendasAoVivo.exe:  pyinstaller LegendasAoVivo.spec
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_dynamic_libs, copy_metadata
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                 VarFileInfo, VarStruct, VSVersionInfo)

VERSION = "1.2"
v = tuple(int(x) for x in VERSION.split(".")) + (0, 0)
info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=v, prodvers=v),
    kids=[StringFileInfo([StringTable("041604B0", [
        StringStruct("CompanyName", "denso-ul"),
        StringStruct("FileDescription", "Legendas ao Vivo"),
        StringStruct("ProductName", "Legendas ao Vivo"),
        StringStruct("OriginalFilename", "LegendasAoVivo.exe"),
        StringStruct("FileVersion", VERSION),
        StringStruct("ProductVersion", VERSION),
    ])]), VarFileInfo([VarStruct("Translation", [0x0416, 1200])])])

sd, sb, sh = collect_all("sherpa_onnx")
a = Analysis(
    ["app.py"],
    datas=collect_data_files("faster_whisper") + copy_metadata("anthropic") + sd,
    binaries=collect_dynamic_libs("ctranslate2") + sb,
    hiddenimports=sh,
    excludes=["tkinter", "torch", "transformers", "hf_xet", "PySide6.QtQml", "PySide6.QtQuick", "nvidia",
              "IPython", "matplotlib", "pytest"],
)
# the NVIDIA libraries are too large; the app downloads them on first run
a.binaries = [b for b in a.binaries if not b[0].lower().startswith(("cublas", "cublaslt", "nvrtc", "nvblas"))
              and "nvidia" not in b[0].lower()]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="LegendasAoVivo", console=False, upx=False, icon="icon.ico",
          version=info)
