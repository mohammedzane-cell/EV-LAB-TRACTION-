"""End-to-end invariants of the shared EV-LAB shell."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAccessible, QPalette
from PySide6.QtWidgets import QApplication, QLineEdit, QListWidget
import pytest

from evlab.gui.main_window import MainWindow
from evlab.gui.routes import INDEX, ROUTES
from evlab.io import femm_model


@pytest.fixture
def window(qtbot):
    w = MainWindow(theme_name="light")
    qtbot.addWidget(w)
    w.show_dashboard()
    w.show()
    qtbot.waitExposed(w)
    return w


def test_presentation_and_history(window, qtbot):
    w = window
    assert len(INDEX) == len(ROUTES)
    assert set(w.route_buttons) == set(INDEX) - {"home"}
    assert w.mode.currentIndex() == 0
    assert w.tabs.widget(8).view is None
    assert not w.studios
    w.navigate("circle")
    lab = w.lab_me3
    lab.g.setValue(.117231)
    lab.freeze()
    point = lab.ref
    series = lab.series
    w.mode.setCurrentIndex(1)
    w.mode.setCurrentIndex(0)
    assert lab.series is series
    w.navigate("pwm")
    qtbot.keyClick(w, Qt.Key.Key_Left, Qt.KeyboardModifier.AltModifier)
    assert w.pages.currentWidget() is w.me_page
    assert lab.g.value() == pytest.approx(.117231)
    assert lab.ref is point
    w.next.click()
    assert w.pages.currentWidget() is w.studios["pwm"]
    w.navigate("tp3")
    assert not w.next.isEnabled()
    assert not lab.groups[1].toggle.isVisible()
    w.mode.setCurrentIndex(1)
    assert not lab.groups[1].isVisible()
    w.navigate("rheostat")
    lab.wound.setChecked(True)
    lab.opt.click()
    assert lab.params["rh"].value() == pytest.approx(lab.study().optimum(), abs=.0001)
    for width, height in [(1280,720), (1366,768), (1536,864), (1920,1080), (2560,1440)]:
        w.resize(width,height)
        qtbot.wait(50)
        assert lab.canvas.width() >= 300 and lab.canvas.height() >= 235
        assert lab.start_kind.isVisible()
        if w.sidebar_compact():
            for button in w.nav_buttons:
                assert button.isVisible()
                assert 0 <= button.geometry().center().x() < w.navigation.viewport().width()
                assert not button.icon().isNull()


def test_search_and_machine_copy(window, qtbot):
    w = window
    w.set_theme("dark")
    controls = [w.back, w.next, w.star, w.mode, w.search_button, w.focus_button,
                w.settings_button, w.dashboard.favorites, *w.route_buttons.values()]
    assert all(QAccessible.queryAccessibleInterface(c).text(QAccessible.Text.Name) for c in controls)
    matches = []
    colors = []

    def find():
        dialog = QApplication.activeModalWidget()
        query = dialog.findChild(QLineEdit)
        results = dialog.findChild(QListWidget)
        colors.extend(results.palette().color(role).name() for role in
                      (QPalette.ColorRole.Text, QPalette.ColorRole.Base))
        for term in ("Cercle", "UTE", "glissement", "MAS", "flux", "commande vectorielle",
                     "FOC", "MLI", "PWM", "FEMM", "TP3", "ψ", "η", "rheostat"):
            query.setText(term)
            matches.append(results.count())
        qtbot.keyClick(query, Qt.Key.Key_Return)
    QTimer.singleShot(120, find)
    qtbot.keyClick(w, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
    from evlab.gui import theme
    assert len(matches) == 14 and min(matches) > 0
    assert theme.contrast(*colors) >= 4.5
    assert w.lab_me3.start_kind.currentText() == "Rhéostat"
    active = w.session.motor
    w.inspect_machine()
    editor = w.machine_panel
    qtbot.waitExposed(editor)
    assert not editor.grab().isNull()
    editor.circuit.components["r2p"].click()
    editor.edit("0")
    assert not editor.publish.isEnabled()
    editor.reset()
    editor.edit("2,2")
    assert w.session.motor == active
    editor.publish.click()
    assert w.session.motor.r2p == 2.2 and active.r2p == 2
    assert w.lab_me3.base == active
    editor.close()


def test_geometry_is_independent_of_solver_and_archives(window, monkeypatch):
    w = window
    calls = []
    original = femm_model.load_cache

    def read(path):
        calls.append(path)
        return original(path)

    monkeypatch.setattr(femm_model, "load_cache", read)
    monkeypatch.setattr(femm_model, "femm_available", lambda: (False, "non installé"))
    monkeypatch.setattr(femm_model, "run", lambda *a, **kw: pytest.fail("unexpected solve"))
    w.navigate("geometry")
    page = w.studios["fem"]
    assert page.instrument.inspector is None
    assert not calls and page.solver.result is None
    assert not page.busy()
    w.navigate("gap")
    assert len(calls) == 1 and page.instrument.record.frames
    page.instrument.probe_index.setValue(80)
    w.navigate("home")
    w.back.click()
    assert page.instrument.probe_index.value() == 80 and len(calls) == 1
    w.navigate("solver")
    assert page.solver.result.cached and not page.solver.btn_run.isEnabled()
    w.navigate("geometry")
    assert w.studios["fem"] is page
