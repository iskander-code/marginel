# Сборка программы без Python: python -m PyInstaller packaging/marginel.spec
import re
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

ROOT = Path(SPECPATH).parent
VERSION = re.search(r'APP_VERSION = "(.+?)"', (ROOT / "core/version.py").read_text("utf-8"))[1]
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

EXCLUDES = [
    # Большие пакеты, которые могут стоять рядом, но программе не нужны.
    "tkinter", "matplotlib", "scipy", "pandas", "PIL", "IPython", "pytest", "faster_whisper",
    "unittest", "doctest", "pdb", "pydoc",
    *(f"PyQt6.Qt{name}" for name in (
        "Bluetooth", "DBus", "Designer", "Help", "Multimedia", "MultimediaWidgets", "Network", "OpenGL",
        "OpenGLWidgets", "Pdf", "PdfWidgets", "Positioning", "Qml", "Quick", "Quick3D", "QuickWidgets",
        "Sensors", "SerialPort", "Sql", "Test", "WebChannel", "WebEngineCore", "WebEngineWidgets", "WebSockets",
    )),
    # Части нужных библиотек, которые программа не вызывает.
    "numpy.f2py", "numpy.testing", "numpy.polynomial", "numpy.random", "numpy.fft", "numpy.ma",
    "numpy.ctypeslib", "numpy._core._multiarray_tests",
    "lxml.objectify", "lxml.isoschematron", "lxml.sax", "lxml.builder", "lxml.doctestcompare",
    "lxml.html.diff", "lxml.html._difflib", "lxml.html._diffcommand",
    "ddgs.api_server", "ddgs.cli", "click",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=datas,
    binaries=binaries,
    hiddenimports=hidden,
    excludes=EXCLUDES,
)
# Файлы, которые PyInstaller берёт вместе с библиотеками, а программа не открывает:
# программный OpenGL, переводы и лишние форматы картинок Qt, описания типов, списки файлов пакетов,
# и части самой Windows, которые попадают в сборку на сервере GitHub.
UNUSED = re.compile(
    r"^api-ms-win-|^ucrtbase\.dll$|opengl32sw|Qt6(Pdf|Network|Qml|Quick)|/translations/|/platforms/q(minimal|offscreen)"
    r"|/imageformats/q(pdf|gif|icns|tga|tiff|wbmp|webp)|/generic/|/styles/"
    r"|lxml/isoschematron/|\.dist-info/(RECORD|INSTALLER|WHEEL|REQUESTED|sboms/)|\.pyi$|__pycache__"
)
a.binaries = [x for x in a.binaries if not UNUSED.search(x[0].replace("\\", "/"))]
a.datas = [x for x in a.datas if not UNUSED.search(x[0].replace("\\", "/"))]

exe = EXE(
    PYZ(a.pure), a.scripts, exclude_binaries=True, name="Marginel", console=False, upx=False,
    icon=str(ROOT / "assets/icon.ico"), version=version,
)
COLLECT(exe, a.binaries, a.datas, upx=False, name="Marginel")
