"""The production launch, navigation, motor curve and completed drive cycles on the dashboard."""

import numpy as np
import pytest
from PySide6.QtCore import Qt

from evlab.core import circuit
from evlab.gui import theme
from evlab.gui.format import fr
from evlab.gui.main_window import COURSE_INDEX, MainWindow


@pytest.fixture
def win(qtbot):
    window = MainWindow(theme_name="dark")
    qtbot.addWidget(window)
    window.show_for_screen()
    qtbot.waitExposed(window)
    return window


def test_initial_overview_navigation_and_theme(win, qtbot):
    d = win.dashboard
    assert win.pages.currentWidget() is d
    assert win.btn_home.isChecked()
    assert d.history.count() == 0 and d.consumption.value.text() == "—"
    assert d.plot.isVisible() and d.machine_button.isVisible()
    assert win.session.motor.source in d.motor_name.text()
    assert "600 kg" in d.vehicle_name.text()
    x, y = d.curve.getData()
    assert x[0] == 0 and x[-1] == pytest.approx(1500.)
    assert y[0] == pytest.approx(circuit.torque(win.session.motor, 1))
    assert y[-1] == pytest.approx(0.)
    d.machine_button.click()
    assert win.tabs.isVisible() and win.tabs.currentIndex() == 0
    qtbot.keyClick(win, Qt.Key.Key_0, Qt.KeyboardModifier.ControlModifier)
    assert win.pages.currentWidget() is d
    win.theme_actions["light"].trigger()
    assert d.curve.opts["pen"].color().name().lower() == theme.color("primary").lower()
    qtbot.keyClick(win, Qt.Key.Key_F1)
    assert win.tabs.currentIndex() == COURSE_INDEX and win.tabs.isVisible()
    win.btn_home.click()
    win.nav_buttons[COURSE_INDEX].click()  # return to the already-selected workspace
    assert win.tabs.currentIndex() == COURSE_INDEX and win.tabs.isVisible()


def test_completed_cycle_and_history(win, qtbot):
    vehicle = win.tabs.widget(3)
    with qtbot.waitSignal(vehicle.simulation_done, timeout=120_000):
        win.dashboard.vehicle_button.click()
    win.btn_home.click()
    d = win.dashboard
    result = vehicle.result
    _, res, cycle, _, veh = result
    assert cycle.name in d.history.currentText()
    assert d.distance.value.text() == f"{fr(res.summary.distance_m / 1000)} km"
    assert d.consumption.value.text() == f"{fr(res.summary.wh_per_km)} Wh/km"
    assert d.outside.value.text() == f"{res.summary.n_outside} intervalles"
    assert fr(veh.gear_ratio, 4) in d.run_context.text()
    vehicle.spin_mass.setValue(725)
    with qtbot.waitSignal(vehicle.simulation_done, timeout=120_000):
        vehicle.simulate()
    assert d.history.count() == 2
    assert "725 kg" in d.run_context.text()
    second = vehicle.result[1].summary
    assert not np.isclose(second.wh_per_km, res.summary.wh_per_km)
    d.history.setCurrentIndex(1)
    assert d.consumption.value.text() == f"{fr(res.summary.wh_per_km)} Wh/km"
    for _ in range(d.history_limit):
        d.record_run(result)
    assert d.history.count() == d.history_limit


def test_inspector_tracks_motor_and_lies_on_the_displayed_branch(win):
    from dataclasses import replace

    d = win.dashboard
    veh = win.tabs.widget(3)
    for motor in (win.session.motor, replace(win.session.motor, r2p=9.0)):
        d.set_configuration("Essai", motor, veh.vehicle(), veh.pack())
        slips = (min(1., circuit.breakdown_slip(motor)), 1., 0.)
        for i, slip in enumerate(slips):
            d.point.setCurrentIndex(i)
            x, y = d.marker.getData()
            assert x[0] == pytest.approx(circuit.mechanical_speed(motor, slip) * 30 / np.pi)
            assert y[0] == pytest.approx(circuit.torque(motor, slip))
            assert fr(y[0], 4) in d.point_readout.text()


@pytest.mark.parametrize("width,height", [(1100, 650), (1600, 900)])
def test_overview_layout_and_empty_state(qtbot, win, width, height):
    from evlab.gui.layout_check import layout_problems

    win.showNormal()
    win.resize(width, height)
    qtbot.wait(80)
    assert not win.dashboard.history.isVisible() and not win.dashboard.metrics.isVisible()
    assert layout_problems(win.dashboard.widget()) == []
    assert win.dashboard.horizontalScrollBar().maximum() == 0
