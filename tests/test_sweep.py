"""Response points, constraints, saved SI inputs and exact replay of a small study."""

import json
from dataclasses import replace

import numpy as np
import pytest

from evlab.core import drive, inverter, losses, optimise, sweep, thermal, vehicle
from evlab.core.session import td5_ex1
from evlab.io.research import load_sweep_inputs, save_sweep


@pytest.fixture
def problem():
    return optimise.Problem(
        td5_ex1(), drive.demo_settings(),
        losses.LossSettings(inverter_model="moyen", inverter_params=inverter.demo_inverter()),
        vehicle.demo_quadricycle(), vehicle.Cycle(np.array([0., 2., 5., 15.]), np.array([0., 1., 3., 0.]),
                                                 "cycle irrégulier (démo)", True),
        thermal.demo_thermal(), n_thermal_cycles=1,
    )


def test_sweep_is_evaluated_on_model_and_replayed_from_portable_json(problem, tmp_path):
    settings = sweep.SweepSettings("k_n", 0.4, 1.0, 4)
    progress = []
    result = sweep.run_sweep(problem, settings, progress=progress.append)
    assert progress == [1, 2, 3, 4]
    assert [e.design.k_n for e in result.points] == pytest.approx([0.4, 0.6, 0.8, 1.0])
    for e in result.points:
        assert e.design == replace(problem.baseline(), k_n=e.design.k_n)
        direct = optimise.evaluate(problem, e.design)
        assert e.feasible == direct.feasible
        assert e.wh_per_km == pytest.approx(direct.wh_per_km, nan_ok=True)
    assert not result.points[0].feasible and result.points[-1] is result.baseline
    path = tmp_path / "sweep.json"
    save_sweep(path, result)
    text = path.read_text(encoding="utf-8")
    assert "NaN" not in text and "Infinity" not in text
    record = json.loads(text)
    assert record["complete"]
    assert record["points"][0]["wh_per_km"] is None
    assert record["problem"]["cycle"]["t"] == problem.cycle.t.tolist()
    assert "numpy" in record["software"]
    pb, spec = load_sweep_inputs(path)
    assert pb.loss_settings == problem.loss_settings and pb.cycle.is_demo and spec == settings
    again = tmp_path / "replay.json"
    save_sweep(again, sweep.run_sweep(pb, spec))
    assert json.loads(again.read_text(encoding="utf-8")) == record


@pytest.mark.parametrize("args", [
    ("unknown", 0, 1, 5), ("margin", 0.4, 1.1, 4), ("k_n", 1, 1, 3),
    ("boost", 2, 1, 4), ("boost", 0, 1, 1), ("boost", 0, np.nan, 4),
])
def test_invalid_sweep_settings(args):
    with pytest.raises(ValueError):
        sweep.SweepSettings(*args)


def test_cancelled_sweep_saves_completed_prefix(problem, tmp_path):
    calls = []
    result = sweep.run_sweep(problem, sweep.SweepSettings("gear_ratio", 3, 4, 5),
                             progress=calls.append, cancelled=lambda: len(calls) >= 2)
    path = tmp_path / "partial.json"
    save_sweep(path, result)
    record = json.loads(path.read_text(encoding="utf-8"))
    assert not record["complete"] and len(record["points"]) == 2 and record["settings"]["samples"] == 5


def test_rejects_unknown_schema(tmp_path):
    path = tmp_path / "future.json"
    path.write_text('{"schema": "future"}', encoding="utf-8")
    with pytest.raises(ValueError, match="version"):
        load_sweep_inputs(path)


def test_sweep_uses_elapsed_heat_load_time(problem):
    model = problem.motor
    ds = replace(problem.drive, n_points=optimise.ENVELOPE_POINTS)
    env, emap = optimise._motor_side(model, ds, problem.loss_settings)
    cycle = vehicle.simulate(problem.cycle, problem.vehicle, model, env, emap, problem.loss_settings)
    pc, pf = thermal.cycle_losses(cycle, emap)
    expected = thermal.simulate(problem.thermal, pc, pf, dt=np.diff(problem.cycle.t)).summary.t_max
    assert optimise.evaluate(problem, problem.baseline()).t_winding_max == pytest.approx(expected, abs=1e-9)
