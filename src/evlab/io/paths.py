"""Where the input files live: data/ next to the source tree, or next to the frozen executable."""

from __future__ import annotations

import os
import sys
from importlib import metadata
from pathlib import Path


def app_root() -> Path:
    """Repository root when run from source; folder of EVLab.exe in a PyInstaller build."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[3]


def data_dir() -> Path:
    """data/ (demo CSV files, WLTC files dropped in by the user, FEM cache); EVLAB_DATA overrides it."""
    override = os.environ.get("EVLAB_DATA")
    if override:
        return Path(override).expanduser().resolve()
    local = app_root() / "data"
    if getattr(sys, "frozen", False) or Path(__file__).resolve().parents[2].name == "src":
        return local
    # The wheel RECORD knows the actual install scheme (venv, --user or --target).
    dist = metadata.distribution("evlab")
    # pip --target places shared files directly below the import root.
    target = Path(dist.locate_file("share/evlab/data"))
    if (target / "bench_tests_demo.csv").is_file():
        return target.resolve()
    for entry in dist.files or ():
        if entry.parts[-4:] == ("share", "evlab", "data", "bench_tests_demo.csv"):
            return Path(dist.locate_file(entry)).resolve().parent
    raise FileNotFoundError("EV-LAB demo data is missing. Reinstall evlab or set EVLAB_DATA.")
