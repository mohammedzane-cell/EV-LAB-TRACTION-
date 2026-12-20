"""Reproduce the consolidated report's TD5 RFOC benchmarks. No hardware or FEMM."""
import cmath
from dataclasses import replace
import json
from time import perf_counter

import numpy as np

from evlab.core import circuit, foc, induction as im
from evlab.core.session import td5_ex1


def fixed_speed(machine, slip):
    m = machine.motor
    dt = 50e-6
    s = -1j*machine.nominal_flux
    state = im.State(s, 0j, (1-slip)*m.omega_sync)
    for j in range(20000):
        v = (s*cmath.exp(1j*m.omega_rated*(j+1)*dt)-state.stator)/dt
        state, _ = im.step(machine, state, v, 0., m.r1, m.r2p, dt, fixed_speed=True)
    i, _ = machine.currents(state.stator, state.rotor)
    torque = machine.torque(state.rotor, i)
    reference = circuit.torque(m, slip)
    return dict(slip=slip, dynamic_Nm=torque, gamma_Nm=reference, relative_error=abs(torque/reference-1))


def benchmark():
    cfg = foc.Settings(im.Machine(td5_ex1()))
    output = {"fixed_speed": [fixed_speed(cfg.machine, s) for s in (.04, -.04)]}
    cases = {mode: dict(mode=mode) for mode in foc.MODES}
    cases.update(refined=dict(substeps=4), high_speed=dict(speed_rpm=2400),
                 hot=dict(rotor_c=120.), uncorrected=dict(rotor_c=120., correct_rotor=False))
    for name, options in cases.items():
        start = perf_counter()
        r = foc.simulate(replace(cfg, **options))
        elapsed = perf_counter()-start
        d = r.data
        metrics = r.metrics()
        metrics.update(elapsed_s=elapsed, sample_count=len(d["rpm"]), final_rpm=d["rpm"][-1],
                       final_Nm=d["torque_Nm"][-1], max_voltage_V=max(np.hypot(d["vd_V"], d["vq_V"])),
                       max_current_fraction=max(d["peak_A"]/d["limit_A"]),
                       max_magnetic_residual_J=max(abs(d["magnetic_residual_J"])),
                       max_mechanical_residual_J=max(abs(d["mechanical_residual_J"])),
                       max_total_residual_J=max(abs(d["residual_J"])))
        if name == "speed":
            reference = d["rpm"]
            err = np.hypot(d["id_A"]-d["id_ref_A"], d["iq_A"]-d["iq_ref_A"])
            metrics["settled_current_rms_error_A"] = np.sqrt(np.mean(err[d["t_s"] > .65]**2))
        if name == "refined":
            metrics["peak_delta_rpm"] = max(abs(d["rpm"]-reference))
        if name == "load":
            metrics["peak_deviation_rpm"] = max(abs(d["rpm"][d["t_s"] >= .8]-1000))
            metrics["after_removal_rpm"] = max(abs(d["rpm"][d["t_s"] >= 1.3]-1000))
        output[name] = metrics
    return output


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2, allow_nan=False))
