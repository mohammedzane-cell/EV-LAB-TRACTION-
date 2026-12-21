"""Exercise the production UI on an RHI desktop. Run from an installed wheel for delivery."""
import argparse
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from PySide6.QtCore import QEventLoop, QSettings, QThreadPool, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from evlab.gui.layout_check import layout_problems
from evlab.gui.main_window import MainWindow


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def check(out, scaled):
    out.mkdir(exist_ok=True, parents=True)
    app = QApplication.instance() or QApplication([])
    data = {"platform": app.platformName(), "layouts": {}, "checks": {}}
    checks = data["checks"]
    start = perf_counter()
    w = MainWindow(theme_name="dark")
    w.show_dashboard()
    w.resize(1366, 768)
    w.show()
    w.activateWindow()  # Xvfb has no window manager to route keyboard shortcuts.
    app.processEvents()
    data["construct_show_process_ms"] = round(1000*(perf_counter()-start), 2)
    data["pixel_ratio"] = w.devicePixelRatioF()

    def capture(name):
        wait(350)
        page = w.pages.currentWidget()
        issues = layout_problems(page)
        if hasattr(page, "stack"):
            scroll = page.stack.currentWidget()
            if scroll.horizontalScrollBar().maximum() or scroll.verticalScrollBar().maximum():
                issues.append("studio scroll range " + str((scroll.horizontalScrollBar().maximum(),
                                                            scroll.verticalScrollBar().maximum())))
        data["layouts"][name] = [w.width(), w.height(), issues]
        if not w.grab().save(str(out/f"{name}.png")):
            raise OSError(name)

    capture("signature_home")
    w.studio_buttons["foc"].click()
    foc = w.studios["foc"].instrument
    deadline = perf_counter()+60
    while foc.worker and perf_counter() < deadline:
        wait(80)
    if not foc.result:
        raise RuntimeError(foc.status.text())
    checks["first_load"] = foc.result.settings.machine.motor == w.session.motor
    foc.jump_event(foc.events.findText("Charge"))
    checks["event"] = bool(foc.result.data["load_Nm"][foc.bar.value()])
    w.resize(1100, 650)
    capture("minimum_foc")
    w.show_studio("pwm")
    capture("minimum_pwm")
    w.open_recording()
    fem = w.studios["fem"].instrument
    fem.probe_index.setValue(120)
    capture("minimum_gap")
    if not scaled:
        w.resize(1920, 1080)
        wait(200)
        w.show_studio("foc")
        foc.flow.button(3).click()
        foc.bar.setValue(8300)
        foc.scope.setCurrentIndex(1)
        foc.show_motor.setChecked(True)
        if not foc.motor_view or not foc.motor_view.available:
            raise RuntimeError("FOC 3D unavailable")
        capture("signature_vectors")
        checks["vector_identity"] = bool(abs(foc.vectors.torque-foc.result.data["torque_Nm"][8300]) < 1e-10)
        w.show_studio("fem")
        fem.show_3d.setChecked(True)
        if not fem.inspector or not fem.inspector.available:
            raise RuntimeError("FEM 3D unavailable")
        fem.inspector.camera.setCurrentIndex(3)
        fem.frame.setValue(4)
        checks["probe_retained"] = fem.probe_index.value() == 120
        capture("signature_gap")
        w.show_workspace(8)
        lab = w.tabs.widget(8)
        lab.combo_scene.setCurrentIndex(1)
        lab.combo_body.setCurrentIndex(lab.combo_body.findData("transparent"))
        lab.chk_labels.setChecked(False)
        lab.part_picker.activated.emit(lab.part_picker.findData("battery"))
        wait(500)
        before = lab.view.grabFramebuffer()
        lab.isolate.click()
        wait(400)
        after = lab.view.grabFramebuffer()
        checks["isolated"] = not before.isNull() and not after.isNull() and before != after
        lab.ortho.click()
        wait(250)
        checks["orthographic"] = lab.view.rootObject().property("orthographic") and lab.view.grabFramebuffer() != after
        lab.isolate.click()
        lab.ortho.click()
        w.resize(1366, 768)
        capture("signature_vehicle")
        w.activateWindow()
        wait(200)
        checks["active_window"] = w.isActiveWindow()
        QTest.keyClick(w, Qt.Key.Key_F11)
        wait(200)
        checks["fullscreen"] = w.isFullScreen() and w.sidebar.isHidden()
        QTest.keyClick(w, Qt.Key.Key_F11)
        wait(200)
        checks["restored"] = not w.isFullScreen() and w.sidebar.isVisible()
    w.set_theme("light")
    w.resize(1366, 768)
    w.show_studio("foc")
    foc.show_motor.setChecked(False)
    foc.flow.button(0).click()
    capture("signature_light")
    timings = []
    for _ in range(5):
        start = perf_counter()
        w.show_dashboard()
        w.show_studio("foc")
        app.processEvents()
        timings.append(1000*(perf_counter()-start))
    data["home_foc_roundtrip_median_ms"] = round(median(timings), 2)
    checks["retained"] = w.studios["foc"].instrument is foc and foc.result is not None
    if Path("/proc/self/status").exists():
        data["peak_rss_kib"] = int(Path("/proc/self/status").read_text().split("VmHWM:")[1].split()[0])
    QThreadPool.globalInstance().waitForDone()
    w.close()
    print(json.dumps(data, indent=2), flush=True)
    return all(checks.values()) and not any(x[2] for x in data["layouts"].values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--scaled", action="store_true", help="Short pass with QT_SCALE_FACTOR supplied externally")
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, work)
        raise SystemExit(0 if check(args.out, args.scaled) else 1)
