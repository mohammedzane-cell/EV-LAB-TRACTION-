# PyInstaller spec: one-folder build of EV-Traction Lab.
#
#   pyinstaller --noconfirm packaging/EVLab.spec        (from the repository root)
#
# Output: dist/EVLab/EVLab(.exe), dist/EVLab/_internal/ (Python, Qt, numpy, scipy …) and
# dist/EVLab/data/ (demo CSV files, FEM cache; drop the official WLTC files here).
# PyInstaller does not cross-compile: run it on Windows for the Windows build
# (packaging/build_windows.bat). Self-test of the result: EVLab --smoke [dossier].
import shutil
import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
WINDOWS = sys.platform == "win32"

a = Analysis(
    [str(ROOT / "packaging" / "evlab_launcher.py")],
    pathex=[str(ROOT / "src")],
    datas=[(str(ROOT / "src" / "evlab" / "gui" / "style.qss"), "evlab/gui"),  # UI theme (gui/theme.py)
           (str(ROOT / "src" / "evlab" / "gui" / "fonts"), "evlab/gui/fonts"),
           (str(ROOT / "src" / "evlab" / "gui" / "icons"), "evlab/gui/icons"),
           (str(ROOT / "src" / "evlab" / "gui" / "qml"), "evlab/gui/qml"),
           (str(ROOT / "src" / "evlab" / "docs" / "cours"), "evlab/docs/cours")],  # course pages (tab 8)
    # course pages are read with importlib.resources from the package evlab.docs.cours
    hiddenimports=["PySide6.QtQuick3D", "evlab.smoke", "evlab.docs", "evlab.docs.cours"],
    excludes=["tkinter", "PyQt5", "PyQt6", "PySide2", "IPython", "pytest", "pytestqt", "femm", "pymoo",
              # QTextBrowser shows the course: the web engine (and its ~200 MB) is never used
              "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
              "PySide6.QtWebChannel", "PySide6.QtWebSockets", "PySide6.QtWebView"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="EVLab",
    console=not WINDOWS,  # windowed on Windows (EVLab --smoke writes smoke.log instead of printing)
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="EVLab", upx=False)

# data/ next to the executable (evlab.io.paths.data_dir): visible and writable by the user
dist = Path(DISTPATH) / "EVLab"
# Allow only the distributed datasets. A local study in data/ stays private.
included = set()
for entry in (ROOT / "packaging" / "demo_files.txt").read_text(encoding="utf-8").splitlines():
    item = Path(entry)
    if item.is_absolute() or ".." in item.parts or not (ROOT / "data" / item).is_file():
        raise ValueError(f"Ressource invalide ou absente : {item}")
    included.update([item, *item.parents])


def ignore_local(directory, names):
    rel = Path(directory).relative_to(ROOT / "data")
    return [name for name in names if rel / name not in included or (Path(directory) / name).is_symlink()]


shutil.copytree(ROOT / "data", dist / "data", ignore=ignore_local, dirs_exist_ok=True)
for name in ("docs/DEMARRAGE.md", "Lancer_EVLab.cmd", "Diagnostic_FEMM.cmd"):
    shutil.copy2(ROOT / name, dist / Path(name).name)
