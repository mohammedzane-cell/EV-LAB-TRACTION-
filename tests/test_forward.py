"""Numerical and cross-view checks for the forward traction experiment."""
import csv
from dataclasses import replace

import numpy as np
import pytest

from evlab.core import battery, drive, losses, scene3d, vehicle
from evlab.core.forward import simulate_forward
from evlab.core.session import td5_ex1
from evlab.io.forward_export import write_csv


@pytest.fixture(scope="module")
def rig():
    motor = td5_ex1()
    env = drive.envelope(motor, drive.demo_settings())
    st = losses.LossSettings()
    grid = losses.default_grid(motor, env, st, 80, 60)
    emap = losses.efficiency_map(motor, *grid, env.settings, st, envelope=env)
    return motor, env, emap


def test_limit_closes_work_and_drives_replay_and_export(rig, tmp_path):
    car = vehicle.demo_quadricycle()
    pack = battery.demo_pack()
    pack = replace(pack, cell=replace(pack.cell, i_discharge_max=5))
    cycle = vehicle.Cycle(np.arange(31), np.interp(np.arange(31), [0, 10, 20, 30], [0, 16, 16, 0]), "ramp", True)
    run = simulate_forward(cycle, car, *rig, pack, .8)
    assert run.achieved.v[10] < 16
    assert np.max(run.battery.current) <= 5 + 1e-8
    assert run.limits["battery"].any()
    ledger = run.drive.balance
    assert ledger["battery"] == pytest.approx(sum(v for k, v in ledger.items() if k != "battery"), abs=1e-5)
    assert run.battery.p_terminal == pytest.approx(run.drive.p_battery)
    pb = scene3d.forward_playback(run)
    frame = scene3d.frame_at(pb, 9.5)
    assert frame.v == pytest.approx(run.achieved.v[9:11].mean())
    assert frame.v_target > frame.v
    assert pb.angle_wheel[-1] * car.wheel_radius == pytest.approx(run.drive.summary.distance_m)
    path = tmp_path / "run.csv"
    write_csv(path, run)
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 30
    assert float(rows[9]["speed_end_m_s"]) == run.achieved.v[10]


def test_depleted_pack_and_friction_brakes(rig):
    car = replace(vehicle.demo_quadricycle(), regen=False)
    pack = battery.demo_pack()
    cycle = vehicle.Cycle(np.array([0., .25, 1.5]), np.array([0., 3., 5.]), "launch", True)
    run = simulate_forward(cycle, car, *rig, pack, pack.soc_min)
    assert np.all(run.achieved.v == 0)
    assert np.all(run.battery.p_terminal == 0)
    stop = replace(cycle, v=np.array([10., 7., 0.]))
    run = simulate_forward(stop, car, *rig, pack, .8)
    assert np.all(run.drive.torque == 0)
    assert np.all(run.p_friction > 0)
    assert run.achieved.v[-1] == 0


def test_forward_report_formats(rig, tmp_path):
    from openpyxl import load_workbook
    from pypdf import PdfReader
    from evlab.io.forward_export import write_report

    target = vehicle.Cycle(np.arange(3.), np.array([0., 3., 0.]), "Urban", True)
    result = simulate_forward(target, vehicle.demo_quadricycle(), *rig, battery.demo_pack(), .8)
    book = tmp_path / "cycle.xlsx"
    write_report(book, result)
    with book.open("rb") as stream:
        rows = list(load_workbook(stream, read_only=True).active.values)
    assert len(rows) == len(target.t)
    assert rows[1][rows[0].index("terminal_W")] == pytest.approx(result.battery.p_terminal[0])
    pdf = tmp_path / "cycle.pdf"
    write_report(pdf, result)
    assert f"{result.speed_error_rms:.3f} m/s" in PdfReader(pdf).pages[0].extract_text()


def test_hot_pack_cutoff_cooling_and_feedback(rig):
    from evlab.core.forward import PackThermal
    target = vehicle.Cycle(np.arange(5.), np.arange(5.), "start", True)
    model = PackThermal(initial_c=55., capacity_j_k=500., conductance_w_k=5.)
    result = simulate_forward(target, vehicle.demo_quadricycle(), *rig, battery.demo_pack(), .8,
                              pack_thermal=model)
    temperatures = result.pack_temperature_c
    assert result.battery.current[0] == 0
    assert result.achieved.v[1] == 0
    assert result.limits["pack_thermal"][0]
    equilibrium = model.ambient_c + result.battery.p_loss / model.conductance_w_k
    assert temperatures[1:] == pytest.approx(equilibrium + (temperatures[:-1] - equilibrium) * np.exp(-.01))
    assert result.battery.current[1] > 0


def test_motor_thermal_feedback_and_recovery(rig):
    target = vehicle.Cycle(np.arange(11.), np.arange(11.), "ramp", True)
    args = (target, vehicle.demo_quadricycle(), *rig, battery.demo_pack(), .8)
    cold = simulate_forward(*args, motor_initial_c=25.)
    hot = simulate_forward(*args, motor_initial_c=155.)
    assert hot.achieved.v[-1] == 0 < cold.achieved.v[-1]
    assert hot.limits["motor_thermal"].all()
    assert hot.motor_temperature_c[-1] == pytest.approx(25 + 130*np.exp(-10*np.array([6/3500,4/5000])))
    assert cold.motor_copper_w.sum() > 0
    ledger = cold.drive.balance
    assert ledger["battery"] == pytest.approx(sum(v for k,v in ledger.items() if k != "battery"))
    refined = simulate_forward(*args, motor_initial_c=25., max_step_s=.25)
    assert refined.motor_temperature_c[-1] == pytest.approx(cold.motor_temperature_c[-1], abs=.1)
    restart = vehicle.Cycle(np.arange(251.), np.clip(np.arange(251.)-240,0,10), "restart", True)
    run = simulate_forward(restart, *args[1:], motor_initial_c=155.)
    assert run.achieved.v[-1] > 0


def test_temperature_replaces_both_copper_losses_once():
    motor = replace(td5_ex1(), r1=.25, r1_temperature_k=293.15)
    env = drive.envelope(motor, drive.demo_settings())
    st = losses.LossSettings()
    grid = losses.default_grid(motor, env, st, 80, 60)
    emap = losses.efficiency_map(motor, *grid, env.settings, st, envelope=env)
    cycle = vehicle.Cycle(np.array([0., 1.]), np.array([2., 2.5]), "warm", True)
    args = cycle, vehicle.demo_quadricycle(), motor, env, emap, battery.demo_pack(), .8
    cold = simulate_forward(*args, motor_initial_c=20.)
    warm = simulate_forward(*args, motor_initial_c=80.)
    assert (cold.motor_copper_w > 0).all()
    assert warm.motor_copper_w == pytest.approx(cold.motor_copper_w * 314.5 / 254.5)
    assert warm.battery.p_terminal - cold.battery.p_terminal == pytest.approx(
        (warm.motor_copper_w - cold.motor_copper_w).sum(axis=1))
