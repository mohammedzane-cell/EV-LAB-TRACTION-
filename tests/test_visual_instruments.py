"""Regression of the voltage instrument and visual assembly controls."""

import numpy as np
import pytest

from evlab.core import inverter
from evlab.gui.pwm_lab import PwmLab


@pytest.mark.parametrize("mode", ["spwm", "svpwm"])
def test_switching_vector_tracks_the_selected_interval(qtbot, mode):
    lab = PwmLab(inverter.demo_inverter(), 180)
    qtbot.addWidget(lab)
    lab.modulation.setCurrentIndex(lab.modulation.findData(mode))
    lab.angle.setValue(32)
    wave = lab.wave
    xy = inverter.space_vector(wave.phase_v)
    assert np.diff(wave.edges) @ xy * 10000 == pytest.approx(
        np.sqrt(2) * 180 * np.array([np.cos(np.deg2rad(32)), np.sin(np.deg2rad(32))]))
    for k, state in enumerate(wave.upper_gates):
        lab.step.setValue(k)
        assert "".join(map(str, state.astype(int))) in lab.readout.text()
        assert lab.markers[0].value() == pytest.approx(wave.edges[k:k+2].mean() * 1e6)
    lab.bus.setValue(100)
    assert not lab.step.isEnabled() and not lab.vector.listDataItems()


def test_studio_probe_and_disassembly(qtbot):
    from evlab.core.session import Session
    from evlab.gui.tab_lab3d import Lab3DTab, QML_FILE

    assert QML_FILE.with_name("studio.ktx").read_bytes().startswith(b"\xabKTX 11")
    lab = Lab3DTab(Session())
    qtbot.addWidget(lab)
    lab.animate_assembly.click()
    qtbot.waitUntil(lambda: lab.bridge.explode == 1.0, timeout=4000)
    lab.combo_scene.setCurrentIndex(1)
    assert not lab.animate_assembly.isEnabled()
    assert lab.bridge.explode == 0
