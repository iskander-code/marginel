# Сборка программы без Python: python -m PyInstaller packaging/marginel.spec
import re
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

ROOT = Path(SPECPATH).parent
VERSION = re.search(r'APP_VERSION = "(.+?)"', (ROOT / "core/config.py").read_text("utf-8"))[1]
numbers = (*map(int, VERSION.split(".")), 0)

datas = [(str(ROOT / "assets"), "assets"), (str(ROOT / "LICENSE"), ".")]
binaries, hidden = [], []
for package in ("winrt", "pyaudiowpatch"):
    found = collect_all(package)
    datas += found[0]
    binaries += found[1]
    hidden += found[2]
hidden += collect_submodules("ddgs.engines")  # поисковики библиотека находит сама, по файлам
# Лицензии библиотек должны ехать вместе с программой.
for line in (ROOT / "requirements.txt").read_text("utf-8").splitlines():
    if line and not line.startswith("#"):
        datas += copy_metadata(re.split(r"[<>=]", line)[0], recursive=True)

text = StringTable("040904B0", [
    StringStruct("ProductName", "Marginel"), StringStruct("FileDescription", "Marginel"),
    StringStruct("ProductVersion", VERSION), StringStruct("FileVersion", VERSION),
    StringStruct("OriginalFilename", "Marginel.exe"), StringStruct("LegalCopyright", "GPL-3.0"),
])
version = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[StringFileInfo([text]), VarFileInfo([VarStruct("Translation", [0x409, 1200])])],
)

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=datas,
    binaries=binaries,
    hiddenimports=hidden,
    excludes=["tkinter", "faster_whisper", "unittest", "pydoc", "PyQt6.QtNetwork", "PyQt6.QtPdf",
              "ddgs.api_server", "ddgs.cli"],
)
# Не нужны: программный OpenGL, переводы Qt и модули, которые программа не загружает.
UNUSED = ("opengl32sw", "Qt6Pdf", "Qt6Network", "Qt6Qml", "Qt6Quick", "/translations/", "qpdf")
a.binaries = [x for x in a.binaries if not any(u in x[0].replace("\\", "/") for u in UNUSED)]
a.datas = [x for x in a.datas if not any(u in x[0].replace("\\", "/") for u in UNUSED)]

exe = EXE(
    PYZ(a.pure), a.scripts, exclude_binaries=True, name="Marginel", console=False, upx=False,
    icon=str(ROOT / "assets/icon.ico"), version=version,
)
COLLECT(exe, a.binaries, a.datas, upx=False, name="Marginel")
