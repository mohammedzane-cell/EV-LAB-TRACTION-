"""Create and validate the portable ZIP after a successful Windows self-test."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
FOLDER = DIST / "EVLab"
REQUIRED = (
    "EVLab.exe", "DEMARRAGE.md", "Lancer_EVLab.cmd", "Diagnostic_FEMM.cmd",
    "_internal/evlab/gui/qml/lab3d.qml", "_internal/PySide6/plugins/platforms/qwindows.dll",
)


def main():
    parser = ArgumentParser()
    parser.add_argument("--check", type=Path, help="Vérifier une archive sans la recréer.")
    args = parser.parse_args()
    files = sorted(p for p in FOLDER.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    for p in files:
        if p.is_symlink() or set(p.parts).intersection({".git", ".env", ".codex"}) or p.suffix.lower() in {
            ".key", ".pem", ".pfx", ".log",
        }:
            raise ValueError(f"Fichier à vérifier avant diffusion : {p.name}")
    data = {p.relative_to(FOLDER / "data").as_posix() for p in files if p.is_relative_to(FOLDER / "data")}
    if data != set((ROOT / "packaging/demo_files.txt").read_text(encoding="utf-8").splitlines()):
        raise ValueError("Les fichiers de démonstration ne correspondent pas au manifeste.")
    target = args.check or DIST / "EV-LAB-Windows-x64.zip"
    if not args.check:
        with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=3) as archive:
            for p in files:
                archive.write(p, p.relative_to(DIST))
    with ZipFile(target) as archive:
        if sorted(archive.namelist()) != sorted(p.relative_to(DIST).as_posix() for p in files):
            raise ValueError("Fichiers manquants ou inattendus dans le ZIP.")
        broken = archive.testzip()
        if broken:
            raise ValueError(f"Fichier corrompu : {broken}")
        for name in REQUIRED:
            if archive.getinfo(f"EVLab/{name}").file_size == 0:
                raise ValueError(f"Fichier vide : {name}")
    with target.open("rb") as stream:
        print(target.name, file_digest(stream, "sha256").hexdigest())


if __name__ == "__main__":
    main()
