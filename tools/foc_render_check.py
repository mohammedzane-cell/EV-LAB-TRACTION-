"""Exercise the production entry point and linked plots, PWM and 3D on a Qt RHI desktop."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest

from evlab.core import induction
from evlab.gui.main_window import LAB3D_INDEX, MainWindow


def run(out):
    app = QApplication.instance() or QApplication([])
    window = MainWindow(theme_name="dark")
    window.show()
    window.tabs.setCurrentIndex(LAB3D_INDEX)
    lab = window.tabs.widget(LAB3D_INDEX)
    lab.foc_button.click()
    s = window.tabs.widget(2).foc
    s.resize(1510, 888)
    out.mkdir(exist_ok=True, parents=True)
    checks = {}

    def ready():
        deadline = perf_counter()+60
        while s.worker and perf_counter() < deadline:
            QTest.qWait(30)
        if s.worker or not s.result:
            raise RuntimeError(s.status.text())

    def capture(name):
        QTest.qWait(300)
        if not s.grab().save(str(out/f"foc_{name}.png")):
            raise OSError(name)

    ready()
    panel = s.motor_view
    if not panel or not panel.available:
        raise RuntimeError("No Qt Quick 3D graphics API")
    checks["same_machine"] = s.result.settings.machine.motor == lab.session.motor
    checks["separate_clock"] = not lab.timer.isActive()
    s.show_motor.setChecked(False)
    s.bar.setValue(8190)
    capture("load")
    s.scenario.setCurrentIndex(3)
    s.start()
    ready()
    checks["reversal"] = bool(s.result.data["rpm"][-1] < -980)
    s.show_motor.setChecked(True)
    s.flow.button(5).click()
    s.bar.setValue(9200)
    capture("brake")
    checks["regeneration"] = bool(s.result.data["dc_W"][9200] < 0)
    checks["mechanical_angle"] = bool(np.isclose(panel.bridge.angleMotor,
                                               np.degrees(s.result.data["mechanical_rad"][9200])))
    first = panel.view.grabFramebuffer()
    s.bar.setValue(9300)
    QTest.qWait(300)
    checks["moving_overlay"] = first != panel.view.grabFramebuffer()
    s.open_pwm()
    s.bar.setValue(9380)
    z = induction.clarke(s.pwm_view.wave.mean_phase_v)
    d = s.result.data
    checks["held_vector"] = bool(abs(z-complex(d["v_alpha_V"][9380], d["v_beta_V"][9380])) < 1e-8)
    s.pwm_view.close()
    s.fields["rotor_c"].setValue(120.)
    s.correction.setChecked(False)
    s.scenario.setCurrentIndex(0)
    s.start()
    ready()
    checks["hot_observer"] = bool(s.result.data["derating"][4000] and s.result.metrics()["flux_rms_error_Wb"] > .05)
    s.flow.button(6).click()
    s.bar.setValue(4000)
    s.panels[0].plot.setXRange(.32, .48, padding=0)
    capture("observer")
    checks["cursor"] = all(abs(panel.cursor.value()-.4) < 1e-9 for panel in s.panels)
    s.close()
    window.close()
    app.processEvents()
    return dict(platform=app.platformName(), checks=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    report = run(parser.parse_args().out)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if all(report["checks"].values()) else 1)
