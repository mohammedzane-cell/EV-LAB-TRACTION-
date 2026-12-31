import json
from dataclasses import replace

import numpy as np
import pytest

from evlab.core import foc
from evlab.core.session import td5_ex1
from evlab.io import cage, transfer
from evlab.io import femm_model as fm


def test_local_fit_and_compatibility():
    m = td5_ex1()
    c = fm.FemCase(material="linear")
    r = cage.Cage()
    evidence = transfer.fixture(m, c, r)
    p = transfer.preview(m, c, r, evidence)
    assert p.candidate.lr / p.candidate.motor.r2p == pytest.approx(
        0.72 * p.original.lr / m.r2p
    )
    assert p.candidate.motor.x_leak == pytest.approx(m.x_leak * 1.15)
    assert p.original.motor == td5_ex1()
    assert json.loads(json.dumps(p.record()))["evidence"]["origin"] == transfer.FIXTURE
    for case, rotor, data in [
        (replace(c, current=c.current * 2), r, evidence),
        (replace(c, geometry=replace(c.geometry, stack=100)), r, evidence),
        (c, replace(r, bars=26), evidence),
        (c, r, dict(evidence, origin="FEMM")),
        (c, r, dict(evidence, convention="rms_line")),
    ]:
        with pytest.raises(ValueError):
            transfer.preview(m, case, rotor, data)


def test_frozen_controller_observer_and_energy():
    m = td5_ex1()
    c = fm.FemCase(material="linear")
    r = cage.Cage()
    p = transfer.preview(m, c, r, transfer.fixture(m, c, r))
    settings = foc.Settings(p.candidate, duration=0.20, preflux=0.08, speed_rpm=200.0)
    tuned = foc.simulate(settings)
    fixed = foc.simulate(settings, controller_machine=p.original)
    assert (
        fixed.metrics()["flux_rms_error_Wb"] > 10 * tuned.metrics()["flux_rms_error_Wb"]
    )
    for run in (fixed, tuned):
        assert abs(run.metrics()["residual_J"]) < 0.001
        np.testing.assert_array_equal(run.data["t_s"], tuned.data["t_s"])


def test_harmonic_sampling_no_solver(tmp_path):
    from tools.me3_mesh import measure

    case = fm.FemCase(material="linear")
    theta = 2 * np.pi * (np.arange(case.n_gap) + 0.5) / case.n_gap
    br = 0.6 * np.cos(2 * theta) + 0.03 * np.sin(34 * theta)
    np.savetxt(tmp_path / "gap.csv", np.column_stack([theta, br]), delimiter=",")
    sample = dict(real_H=0.01, imag_H=-0.02, slip_Hz=0.1, elements=120)
    (tmp_path / "sweep.json").write_text(json.dumps(dict(samples=[sample])))
    (tmp_path / "fit.json").write_text("{}")
    result = measure(tmp_path, case, 1.0)
    assert result["B2_T"] == pytest.approx(0.6)
    assert result["B34_T"] == pytest.approx(0.03)
    assert result["B38_T"] == pytest.approx(0.0, abs=1e-12)
    assert result["linkage_imag_Wb"] == pytest.approx(-0.02 * case.current)
