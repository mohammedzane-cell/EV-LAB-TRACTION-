from dataclasses import replace

import numpy as np
import pytest

from evlab.core import circuit as cc
from evlab.core import me3


@pytest.mark.parametrize("layout", ("tp3", "terminals"))
def test_circle_homography_and_signed_balance(layout):
    s = me3.Study(replace(me3.example(1), r1=0.6, layout=layout), True, 2, 1.6, hz=45)
    c = me3.Circle.analytical(s)
    g = np.linspace(-2, 2, 81)
    np.testing.assert_allclose(c.point(g), s.points(g), atol=1e-10)
    np.testing.assert_allclose(np.linalg.norm(c.point(g) - c.centre, axis=1), c.radius)
    a = s.curves(g)
    np.testing.assert_allclose(
        a["W_in"], a["W_J1"] + a["W_J2"] + a["W_Rh"] + a["W_fe"] + a["W_out"], atol=1e-9
    )
    assert s.motor.r2p == pytest.approx(2.4)
    assert replace(s, rh=s.optimum()).critical == pytest.approx(1.0)
    assert cc.max_torque(s.motor) == pytest.approx(cc.max_torque(s.base))
    assert replace(s, voltage=0.8).op(0.1).torque == pytest.approx(
        0.64 * s.op(0.1).torque
    )


def test_ute_from_reduced_voltage_and_td5_power():
    s = me3.Study(me3.example(1))
    c = me3.Circle.ute(230, np.hypot(1, 5), 690, 115, s.op(1.0).i1 / 2, 16560 / 4, 0.0)
    np.testing.assert_allclose(c.point(0.10), s.points(0.10))
    assert c.readings(0.1, 230, s.sync)["Nm"] == pytest.approx(s.op(0.1).torque)
    roots = me3.td5_generator()
    assert len(roots) == 2
    assert roots[0].omega_mech * 30 / np.pi == pytest.approx(1649.15274)
    for r in roots:
        assert r.p_in == pytest.approx(-6900.0)
        assert r.p_gap == pytest.approx(-7590.0)
        assert r.p_mech < r.p_gap
    assert not me3.td5_generator(1e6)
    with pytest.raises(ValueError):
        me3.Circle.ute(230, 5, 9999, 115, 6, 500, 1.0)


def test_start_transitions_and_inertia():
    s = me3.Study(me3.example(1))
    with pytest.raises(ValueError):
        replace(s, rh=1.0)
    with pytest.raises(ValueError):
        me3.start(s, "Y-Δ")
    with pytest.raises(ValueError):
        me3.start(s, "Direct", load=150)
    d, y = [me3.start(s, key, delta_rated=True) for key in ("Direct", "Y-Δ")]
    for k in ("A_line", "Nm"):
        assert d[k][0] == pytest.approx(3 * y[k][0])
    assert d["A_phase"][0] == pytest.approx(np.sqrt(3) * y["A_phase"][0])
    p = me3.start(replace(s, wound=True), "Paliers", lower=90, upper=110)
    j = np.flatnonzero(np.diff(p["Rh_ohm"]) < 0)
    assert len(j) >= 2
    np.testing.assert_allclose(p["Nm"][j], 90)
    np.testing.assert_allclose(p["Nm"][j[:-1] + 1], 110)
    assert p["J_Rh"][-1] > 0
    assert p["s"][-1] == pytest.approx(
        me3.start(replace(s, wound=True), "Paliers", lower=90, upper=110, steps=2000)[
            "s"
        ][-1],
        rel=2e-4,
    )


def test_ute_td5_rating_is_low_slip_intersection():
    v = 380 / np.sqrt(3)
    c = me3.Circle.ute(v, 3.7, 350, 87.4 / np.sqrt(3), 6.9, 370, 1)
    g = c.slip_for_output(3500, v)
    assert g == pytest.approx(0.05242284)
    d = c.readings(g, v, 50 * np.pi)
    assert d["W_out"] == pytest.approx(3500)
    assert d["A"] == pytest.approx(7.819474)
    with pytest.raises(ValueError):
        c.slip_for_output(1e6, v)
