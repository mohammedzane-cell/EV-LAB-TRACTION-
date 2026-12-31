"""Persistent per-process fault reports, including native Windows exceptions."""
import faulthandler
import logging
import os
import sys
import tempfile
from pathlib import Path

_fault = None


def start():
    global _fault
    if _fault is not None:
        return _fault.name
    try:
        folder = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "EV-LAB" / "logs"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"evlab-{os.getpid()}.log"
        _fault = path.open("a", encoding="utf-8")
    except OSError:
        _fault = tempfile.NamedTemporaryFile(mode="a", encoding="utf-8", prefix="EVLab-", suffix=".log", delete=False)
    handler = logging.StreamHandler(_fault)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger = logging.getLogger("evlab")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    faulthandler.enable(file=_fault, all_threads=True)
    logger.info("Python %s / %s / graphique %s", sys.version, sys.platform, os.getenv("QSG_RHI_BACKEND", "auto"))
    original = sys.excepthook

    def report(kind, value, tb):
        logger.error("Exception non traitée", exc_info=(kind, value, tb))
        if sys.stderr is not None:
            original(kind, value, tb)

    sys.excepthook = report
    return _fault.name
