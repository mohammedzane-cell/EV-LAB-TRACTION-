"""Analytical and closed-loop acceptance of the TD5 teaching drive."""
import cmath
from dataclasses import replace
from math import pi, sqrt

import numpy as np
import pytest

from evlab.core import circuit, foc, induction as im
from evlab.core.session import td5_ex1


BASE = foc.Settings(im.Machine(td5_ex1()))


def test_balanced_frames_and_power():
    v, i = np.array([3+4j, -1j]), np.array([-1+2j, 3j])
    theta = np.array([.4, -pi])
    abc = im.inverse_clarke(v)
    np.testing.assert_allclose(abc.sum(axis=1), 0, atol=1e-14)
    np.testing.assert_allclose(im.inverse_park(im.park(im.clarke(abc), theta), theta), v)
    np.testing.assert_allclose((abc*im.inverse_clarke(i)).sum(axis=1), 1.5*(v*i.conjugate()).real)


@pytest.mark.parametrize("slip", [.04, -.04])
def test_steady_at_fixed_encoder_speed(slip):
    m = BASE.machine
    motor = m.motor
    dt = .00005
    # Rs=0 makes the stator a pure integrator. Start with the correct
    # sinusoidal stator integration constant, but zero rotor flux.
    s0 = -1j*m.nominal_flux
    state = im.State(s0, 0j, (1-slip)*motor.omega_sync)
    for k in range(20000):
        v = (s0*cmath.exp(1j*(k+1)*dt*motor.omega_rated)-state.stator)/dt
        state, _ = im.step(m, state, v, 0., 0., motor.r2p, dt, fixed_speed=True)
    i, ir = m.currents(state.stator, state.rotor)
    assert m.torque(state.rotor, i) == pytest.approx(circuit.torque(motor, slip), rel=.001)
    assert abs(ir)/sqrt(2) == pytest.approx(circuit.rotor_current(motor, slip), rel=.001)


@pytest.fixture(scope="module")
def nominal():
    return foc.simulate(BASE)


def test_speed_flux_current_and_integration(nominal):
    d, metrics = nominal.data, nominal.metrics()
    assert .18 <= metrics["rise_s"] <= .26
    assert metrics["settling_s"]+BASE.preflux < .65
    assert metrics["overshoot_pct"] < 5 and abs(metrics["end_error"]) < 10
    assert metrics["flux_rms_error_Wb"] < .01*BASE.machine.nominal_flux
    assert metrics["peak_A"] < sqrt(2)*BASE.current_rms
    for name in ("mechanical_residual_J", "magnetic_residual_J", "residual_J"):
        assert np.max(abs(d[name])) < .001*metrics["drawn_J"]
    assert np.all(d["ref_Nm"][d["t_s"] < BASE.preflux] == 0.)
    settled = d["t_s"] > .65
    err = np.hypot(d["id_A"]-d["id_ref_A"], d["iq_A"]-d["iq_ref_A"])
    assert np.sqrt(np.mean(err[settled]**2)) < .5
    refined = foc.simulate(replace(BASE, substeps=4))
    assert np.max(abs(d["rpm"]-refined.data["rpm"])) < 1.


@pytest.mark.parametrize("mode", ["load", "brake", "reverse", "torque"])
def test_quadrants(mode):
    r = foc.simulate(replace(BASE, mode=mode))
    d = r.data
    if mode == "load":
        assert np.max(abs(d["rpm"][d["t_s"] >= .8]-1000)) < 100
        assert np.max(abs(d["rpm"][d["t_s"] >= 1.3]-1000)) < 20
    elif mode == "torque":
        assert abs(d["torque_Nm"][-1]-BASE.torque_nm) < .2
    else:
        assert d["returned_J"][-1] > 200 and d["dc_W"].min() < 0
        assert abs(d["rpm"][-1] - (-1000 if mode == "reverse" else 0)) < 20
    assert max(abs(d["residual_J"])) < .001*d["drawn_J"][-1]


@pytest.mark.parametrize("modulation", ["svpwm", "spwm"])
def test_weakening_limits_and_switching(modulation):
    c = replace(BASE, speed_rpm=1900, acceleration=0., torque_limit=90.,
                bridge=replace(BASE.bridge, modulation=modulation))
    r = foc.simulate(c)
    d = r.data
    assert d["weakening"].any() and d["current_limit"].any() and d["voltage_limit"].any()
    assert np.max(np.hypot(d["vd_V"], d["vq_V"])) <= c.voltage_peak+1e-10
    assert np.all(np.hypot(d["id_ref_A"], d["iq_ref_A"]) <= d["limit_A"]+1e-10)
    assert not d["overcurrent"].any()
    assert abs(d["rpm"][-1]-1900) < 20
    j = np.argmax(d["voltage_limit"])
    assert im.clarke(r.pwm(j).mean_phase_v) == pytest.approx(d["v_alpha_V"][j]+1j*d["v_beta_V"][j])


def test_observer_is_sensitive_to_rotor_parameters_and_derating():
    hot = replace(BASE, rotor_c=120., duration=.7)
    matched = foc.simulate(hot)
    mismatch = foc.simulate(replace(hot, correct_rotor=False))
    assert matched.data["derating"].all()
    assert np.max(matched.data["limit_A"]) < sqrt(2)*BASE.current_rms
    assert mismatch.metrics()["flux_rms_error_Wb"] > 10*matched.metrics()["flux_rms_error_Wb"]
    assert not np.allclose(matched.data["torque_Nm"], mismatch.data["torque_Nm"])


def test_settings_and_cancellation():
    for bad in [dict(substeps=0), dict(control_hz=11000), dict(observer_ratio=0),
                dict(acceleration=np.nan), dict(mode="load", removal=.5)]:
        with pytest.raises(ValueError):
            replace(BASE, **bad)
    with pytest.raises(ValueError, match="interrompu"):
        foc.simulate(BASE, cancelled=lambda: True)


def test_measured_trip_preserves_samples_without_clipping():
    gains = replace(BASE.tuning(), kp_d=2000.)
    r = foc.simulate(replace(BASE, gains=gains, current_rms=1.))
    d = r.data
    assert d["t_s"][-1] < BASE.duration
    assert d["overcurrent"].sum() == 1 and d["peak_A"][-1] > d["limit_A"][-1]


def test_temperature_and_leakage_mapping():
    hot = im.Machine(replace(td5_ex1(), r1=1., r1_temperature_k=293.15), stator_share=.5)
    assert hot.resistances(120, 20) == pytest.approx((354.5/254.5, 2.))
    result = foc.simulate(replace(BASE, machine=hot, winding_c=120., mode="torque",
                                  torque_slew=40., duration=.65))
    assert result.data["winding_C"][-1] != 120.
    assert result.data["request_Nm"][3500] == pytest.approx(4.)
    assert result.data["torque_Nm"][-1] == pytest.approx(8., abs=.2)
