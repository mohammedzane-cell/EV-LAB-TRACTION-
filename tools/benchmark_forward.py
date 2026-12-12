"""Compare the cost and tracking outcome of two drive analyses on a synthetic demand ramp."""
from __future__ import annotations

import json
from dataclasses import replace
from statistics import median
from time import perf_counter

import numpy as np

from evlab.core import battery, drive, losses, vehicle
from evlab.core.session import td5_ex1


def benchmark(include_forward: bool = True) -> dict:
    motor = td5_ex1()
    env = drive.envelope(motor, drive.demo_settings())
    settings = losses.LossSettings()
    torque, speed = losses.default_grid(motor, env, settings, 80, 60)
    emap = losses.efficiency_map(motor, torque, speed, env.settings, settings, envelope=env)
    car = vehicle.demo_quadricycle()
    time = np.arange(61, dtype=float)
    cycle = vehicle.Cycle(time, np.interp(time, [0, 10, 40, 60], [0, 16, 16, 0]), "Rampe 60 s", True)
    pack = battery.demo_pack()
    pack = replace(pack, cell=replace(pack.cell, i_discharge_max=5))
    def backward():
        result = vehicle.simulate(cycle, car, motor, env, emap, settings)
        battery.simulate(pack, result.p_battery, np.diff(time), .8)
        return result

    cases = {"backward": backward}
    if include_forward:
        from evlab.core.forward import simulate_forward
        cases["forward"] = lambda: simulate_forward(cycle, car, motor, env, emap, pack, .8)
    report = {}
    for name, run in cases.items():
        run()
        durations = []
        for _ in range(5):
            start = perf_counter()
            result = run()
            durations.append(perf_counter() - start)
        report[name] = {"median_ms": round(median(durations) * 1000, 3)}
        if name == "forward":
            report[name].update(speed_error_rms_m_s=result.speed_error_rms,
                                peak_speed_m_s=float(max(result.achieved.v)),
                                target_peak_m_s=float(max(result.requested.v)))
    return report


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
