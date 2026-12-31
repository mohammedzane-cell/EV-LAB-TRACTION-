"""Entry point: `python -m evlab` (or the `evlab` command, or EVLab.exe) starts the GUI.

`--smoke [out_dir]` runs the start-up self-test instead (evlab.smoke) and exits.
"""

from __future__ import annotations

import multiprocessing
import sys


def main(argv: list[str] | None = None) -> int:
    """Start the Qt application and show the main window (or run the smoke test)."""
    argv = sys.argv[1:] if argv is None else argv
    import os
    import logging
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from evlab import diagnostics
    path = diagnostics.start()
    diagnostic = "--diagnostic" in argv
    if diagnostic:
        os.environ["EVLAB_SAFE_2D"] = "1"
        os.environ["QT_QUICK_BACKEND"] = "software"
        os.environ["OPENBLAS_NUM_THREADS"] = "1"
    if argv and argv[0] == "--smoke":
        from evlab import smoke

        return smoke.run(argv[1] if len(argv) > 1 else None)
    from PySide6.QtWidgets import QApplication

    from evlab.gui.main_window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv)
    if diagnostic:
        from PySide6.QtCore import qInstallMessageHandler
        qInstallMessageHandler(lambda kind, context, message: logging.getLogger("evlab.qt").warning("%s", message))
    window = MainWindow()
    window.show_for_screen()
    if diagnostic:
        window.navigate("geometry")
        window.statusBar().showMessage(f"Diagnostic FEMM · rendu 2D · journal {path}")
    try:
        return app.exec()
    finally:
        # Drain worker callbacks before Python destroys Qt wrappers on shutdown.
        from PySide6.QtCore import QEvent, QThreadPool
        QThreadPool.globalInstance().waitForDone()
        app.processEvents()
        window.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)


if __name__ == "__main__":
    multiprocessing.freeze_support()  # tab 7's process pool re-launches the frozen executable
    sys.exit(main())
