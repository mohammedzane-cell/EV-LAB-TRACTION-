"""Integrated worker, trace selection, inverter inspection, fallback and export."""
import json

import numpy as np
import pytest

from evlab.core import induction
from evlab.core.session import Session
from evlab.gui.tab_efficiency import EfficiencyTab
from evlab.io.foc_export import export_trace


def test_instrument_worker_replay_and_export(qtbot, tmp_path):
    tab = EfficiencyTab(Session())
    qtbot.addWidget(tab)
    tab.spin_vdc.setValue(565)
    s = tab.open_foc(show_motor=True)
    qtbot.waitUntil(lambda: s.worker is None, timeout=30000)
    assert s.result is not None, s.status.text()
    assert s.result.settings.machine.motor == tab.session.motor
    assert s.result.settings.bridge.v_dc == 565
    s.flow.button(6).click()
    assert "rotor_Wb" in s.panels[0].spec[1]
    s.open_pwm()
    s.bar.setValue(3500)
    j = s.bar.value()
    d = s.result.data
    assert s.panels[1].cursor.value() == pytest.approx(d["t_s"][j])
    assert induction.clarke(s.pwm_view.wave.mean_phase_v) == pytest.approx(
        complex(d["v_alpha_V"][j], d["v_beta_V"][j]))
    s.pwm_view.close()
    s.rewind()
    assert s.bar.value() == 0
    s.play()
    qtbot.waitUntil(lambda: s.bar.value() > 0)
    s.pause()
    assert not s.timer.isActive()
    s.fields["inertia"].setValue(.12)
    assert s.result.settings.machine.inertia == .08  # previous trace retains its own settings
    s.auto.setChecked(False)
    s.fields["kp_q"].setValue(21)
    assert s.settings().gains.kp_q == 21
    if not s.motor_view.available:
        assert "indisponible" in s.motor_view.note.text()
    path = tmp_path/"drive.csv"
    export_trace(path, s.result)
    with path.open(encoding="utf-8") as handle:
        assert json.loads(handle.readline()[2:])["settings"]["machine"]["inertia"] == .08
        assert handle.readline().strip().split(",") == list(d)
        np.testing.assert_allclose(np.loadtxt(handle, delimiter=",", usecols=(0, 1)).T,
                                   [d["t_s"], d["rpm"]])
    s.close()
