"""Desktop integration and numerical identity of the signature instruments."""
from dataclasses import replace

import numpy as np
import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QLineEdit

from evlab.gui.main_window import MainWindow
from evlab.io import femm_model as fm


def test_studio_vectors_events_navigation_and_stale_inputs(qtbot):
    w = MainWindow(theme_name="dark")
    qtbot.addWidget(w)
    w.resize(1100, 650)
    w.show_dashboard()
    w.show()
    assert not w.studios
    w.dashboard.routes["foc"].click()
    page = w.studios["foc"]
    s = page.instrument
    qtbot.waitUntil(lambda: s.worker is None, timeout=30000)
    result = s.result
    assert result is not None and w.dashboard.foc_summary.text()
    s.jump_event(s.events.findText("Charge"))
    assert s.bar.value() == np.flatnonzero(result.data["load_Nm"])[0]
    s.scope.setCurrentIndex(1)
    for j in (0, 3500, 8200):
        s.bar.setValue(j)
        i, flux = s.vectors.sample[1]
        assert i == pytest.approx(complex(result.data["id_A"][j], result.data["iq_A"][j]))
        assert abs(flux) == pytest.approx(result.data["rotor_Wb"][j])
        assert s.vectors.torque == pytest.approx(result.data["torque_Nm"][j], abs=1e-10)
    assert s.vectors.isVisible()
    s.scope.setCurrentIndex(3)
    assert [p.isVisible() for p in s.panels] == [False, True, False, False]
    s.play()
    w.show_dashboard()
    assert not s.timer.isActive()
    w.session.set_motor(replace(w.session.motor, r2p=4.0))
    assert w.show_studio("foc") is s and page.warning.isVisible()
    assert s.result is result and s.bar.value() == 8200
    w.show_studio("pwm")
    w.set_theme("light")
    assert w.show_studio("foc").result is result
    w.show_dashboard()

    def find():
        field = QApplication.activeModalWidget().findChild(QLineEdit)
        field.setText("onduleur mli")
        qtbot.keyClick(field, Qt.Key.Key_Return)

    QTimer.singleShot(120, find)
    qtbot.keyClick(w, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
    assert w.pages.currentWidget() is w.studios["pwm"]
    w.show_workspace(1)
    plot = w.tabs.widget(1).plot_torque
    parent = plot.parentWidget()
    QTimer.singleShot(150, lambda: QApplication.activeModalWidget().reject())
    plot.magnifier.open()
    assert plot.isVisible() and plot.parentWidget() is parent
    w.show_workspace(8)
    lab = w.tabs.widget(8)
    lab.part_picker.activated.emit(lab.part_picker.findData("rotor_bars"))
    lab.isolate.click()
    assert lab.view.rootObject().property("isolatedGroup") == "cage"
    lab.select("")
    assert not lab.view.rootObject().property("isolatedGroup")


def test_embedded_recording_keeps_exact_spatial_probe(qtbot):
    w = MainWindow(theme_name="dark")
    qtbot.addWidget(w)
    w.show()
    w.open_recording()
    page = w.studios["fem"]
    studio = page.instrument
    studio.probe_index.setValue(70)
    studio.frame.setValue(2)
    assert studio.probe_index.value() == 70
    frame = studio.record.frames[1]
    assert f"{frame.b_r[69]:+.6g}" in studio.probe.text()
    assert studio.cursor.get_xdata()[0] == pytest.approx(np.degrees(frame.theta[69]))
    studio.mode.setCurrentIndex(0)
    studio.controls["gap"].setValue(.65)
    studio.redraw()
    studio.apply_button.click()
    assert page.solver.isVisible() and page.solver.case().geometry.gap == .65
    page.solver.studio_button.click()
    assert studio.isVisible() and not page.solver.isVisible()


@pytest.mark.parametrize("denied", [False, True])
def test_fem_worker_delivers_result_even_if_cache_is_readonly(qtbot, monkeypatch, tmp_path, denied):
    from evlab.gui.fem_view import FemDialog
    archive = fm.load_cache(fm.cached_runs()[0])
    monkeypatch.setattr(fm, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(fm, "run", lambda *args, **kwargs: archive)
    monkeypatch.setattr(fm, "femm_available", lambda: (True, "test"))
    if denied:
        def blocked(result):
            raise PermissionError("lecture seule")
        monkeypatch.setattr(fm, "save_cache", blocked)
    d = FemDialog(None, archive.case.winding)
    qtbot.addWidget(d)
    d.spin_frames.setValue(archive.case.n_frames)
    with qtbot.waitSignal(d.fem_done, timeout=10000):
        assert d.run()
    assert d.result is archive and d.btn_run.isEnabled() and d._worker is None
    assert ("lecture seule" if denied else "Enregistré") in d.lbl_status.text()
