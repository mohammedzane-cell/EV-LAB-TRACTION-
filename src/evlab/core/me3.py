"""Études ME3 en régime sinusoïdal. Axes du cercle (−Im I, Re I), tensions simples efficaces."""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import pi, sqrt

import numpy as np
from scipy.integrate import cumulative_trapezoid

from evlab.core import characteristics
from evlab.core import circuit as cc
from evlab.core.session import MotorParams, td5_ex1


def example(n):
    if n == 1:
        return td5_ex1()
    if n == 5:
        v = 220.0
        return MotorParams(
            v,
            50.0,
            2,
            0.0,
            0.23,
            1.0,
            v / sqrt(6**2 - (790 / (3 * v)) ** 2),
            3 * v * v / 360,
            "TD5 · 5",
            p_mech=430.0,
        )
    if n != 6:
        raise ValueError("Exercice inconnu")
    # Y/y, m = 380/380. Model all blocked power by R'2, neglect shunt conductance.
    v = 380 / sqrt(3)
    r = 7590 / (3 * 100**2)
    return MotorParams(
        v,
        50.0,
        4,
        0.0,
        r,
        sqrt((196 / sqrt(3) / 100) ** 2 - r * r),
        v / 20,
        1e30,
        "TD5 · 6 (fer négligé)",
    )


@dataclass(frozen=True)
class Study:
    base: MotorParams
    wound: bool = False
    ratio: float = 1.0  # rotor/stator phase voltage at standstill
    rh: float = 0.0  # physical, Ω per rotor phase
    voltage: float = 1.0  # fraction of rated
    hz: float | None = None
    vf: bool = False
    leakage: float = 1.0
    mutual: float = 1.0
    rotor_c: float = 20.0
    rotor_scale: float = 1.0

    def __post_init__(self):
        values = [
            self.ratio,
            self.voltage,
            self.frequency,
            self.leakage,
            self.mutual,
            self.rotor_scale,
        ]
        if (
            not np.isfinite([*values, self.rh, self.rotor_c]).all()
            or min(values) <= 0
            or self.rotor_c < -50
        ):
            raise ValueError(
                "Vérifier rapport, tension, fréquence, réactances et température."
            )
        if self.rh < 0 or (self.rh and not self.wound):
            raise ValueError("Résistance externe positive réservée au rotor bobiné.")

    @property
    def frequency(self):
        return self.base.f_rated if self.hz is None else self.hz

    @property
    def volts(self):
        ratio = min(1.0, self.frequency / self.base.f_rated) if self.vf else 1.0
        return self.base.v_phase * self.voltage * ratio

    @property
    def internal(self):
        m = characteristics.rotor_at_temperature(
            self.base,
            self.rotor_c + 273.15,
            293.15,
            "cuivre" if self.wound else "aluminium",
        )
        return replace(
            m,
            r2p=m.r2p * self.rotor_scale,
            x_leak=m.x_leak * self.leakage,
            x_m=m.x_m * self.mutual,
        )

    @property
    def motor(self):
        m = self.internal
        return replace(m, r2p=m.r2p + self.rh / self.ratio**2)

    @property
    def sync(self):
        return 2 * pi * self.frequency / self.base.pole_pairs

    @property
    def critical(self):
        return cc.breakdown_slip(self.motor, self.frequency)

    def optimum(self):
        if not self.wound:
            raise ValueError("Aucune bague sur un rotor à cage.")
        m = self.internal
        return (
            max(0.0, m.r2p / cc.breakdown_slip(m, self.frequency) - m.r2p)
            * self.ratio**2
        )

    def op(self, g):
        return cc.operating_point(self.motor, g, self.volts, self.frequency)

    def points(self, g):
        o = self.op(g)
        return np.stack([o.q_in, o.p_in], axis=-1) / (3 * self.volts)

    def curves(self, g):
        o = self.op(g)
        # Loss law used in the maps, half linear and half quadratic at rated speed.
        x = abs(o.omega_mech) / self.base.omega_sync
        out = o.p_mech - 0.5 * self.base.p_mech * x * (1 + x)
        eff = np.full_like(np.asarray(out, float), np.nan)
        np.divide(out, o.p_in, out=eff, where=(o.p_in > 0) & (out >= 0))
        np.divide(o.p_in, out, out=eff, where=(out < 0) & (o.p_in < 0))
        return dict(
            g=np.asarray(g),
            rpm=o.omega_mech * 30 / pi,
            A=o.i1,
            cos_phi=o.power_factor,
            Nm=o.torque,
            W_in=o.p_in,
            W_gap=o.p_gap,
            W_out=out,
            W_J1=o.p_cu1,
            W_fe=o.p_fe,
            W_J2=self.internal.r2p * 3 * o.i2**2,
            W_Rh=3 * o.i2**2 * self.rh / self.ratio**2,
            eta_pct=100 * eff,
            flux_pu=o.e * self.base.f_rated / (self.frequency * self.base.v_phase),
        )


def td5_generator(watts=6900.0):
    """Positive delivered power. Solve the two branches, including core loss."""
    if not np.isfinite(watts) or watts <= 0:
        raise ValueError("Puissance fournie positive exigée.")
    m = td5_ex1()
    a = watts + 3 * m.v_phase**2 / m.r_fe
    b = 3 * m.v_phase**2 * m.r2p
    delta = b * b - 4 * (a * m.x_leak * m.r2p) ** 2
    if delta < 0:
        return ()
    slips = [-2 * a * m.r2p**2 / (b + sqrt(delta))]
    if delta:
        slips.append(-(b + sqrt(delta)) / (2 * a * m.x_leak**2))
    return tuple(cc.operating_point(m, g) for g in slips)


@dataclass(frozen=True)
class Circle:
    zero: np.ndarray
    locked: np.ndarray
    centre: np.ndarray
    infinite: np.ndarray

    @classmethod
    def analytical(cls, s: Study):
        # Current locus is a Möbius transform. Three finite/infinite anchors fix the circle.
        m = s.motor
        vt, zt = cc.thevenin(m, s.volts, s.frequency)
        d = zt + 1j * m.l_leak * 2 * pi * s.frequency
        zero, locked = s.points([0.0, 1.0])
        change = vt / d * (vt / s.volts)  # divider in TP3, unity at terminals
        inf = zero + np.array([-change.imag, change.real])
        # antipode lies on the diameter through zero in the direction of the rotated admittance
        diameter = vt**2 / s.volts / (1j * d.imag)
        return cls(
            zero, locked, zero + np.array([-diameter.imag, diameter.real]) / 2, inf
        )

    @classmethod
    def ute(cls, v, i0, p0, vcc, icc, pcc, rs):
        """MAS B §5. All voltages phase RMS, powers three-phase. γ small-angle approximation."""
        if (
            not np.isfinite([v, i0, p0, vcc, icc, pcc, rs]).all()
            or min(v, vcc, i0, icc, pcc) <= 0
            or min(p0, rs) < 0
            or vcc > v
            or p0 >= 3 * v * i0
            or pcc >= 3 * vcc * icc
        ):
            raise ValueError("UTE : vérifier 0 ≤ P < 3 VI et la tension réduite.")

        def point(u, i, p):
            y = p / (3 * u)
            return v / u * np.array([sqrt(i * i - y * y), y])

        zero, locked = point(v, i0, p0), point(vcc, icc, pcc)
        dx, dy = locked - zero
        rise = rs * (icc * v / vcc) ** 2 / v
        k = 2 * rs * zero[0] / v
        if dx <= 0 or dy <= rise or k > 0.2:
            raise ValueError(
                "UTE : couple de départ non positif ou correction de centre excessive."
            )
        direction = np.array([1.0, k])
        centre = zero + direction * (dx * dx + dy * dy) / (2 * (dx + k * dy))
        axis = np.array([dx, rise])
        infinite = zero + axis * 2 * ((centre - zero) @ axis) / (axis @ axis)
        return cls(zero, locked, centre, infinite)

    @property
    def radius(self):
        return np.linalg.norm(self.centre - self.zero)

    def rule(self, g):
        # Ray from M0 through the graduation cuts the circle at M(g).
        d = self.centre - self.zero
        t = np.array([-d[1], d[0]])
        u, a = self.infinite - self.zero, self.locked - self.zero
        k = np.linalg.det([a, t]) / np.linalg.det([u, a])
        return self.zero + t + np.asarray(g)[..., None] * k * u

    def point(self, g):
        r = self.rule(g) - self.zero
        return (
            self.zero
            + r
            * (2 * (r @ (self.centre - self.zero)) / np.sum(r * r, axis=-1))[..., None]
        )

    def slip_for_output(self, watts, v):
        """Low-slip intersection with a line parallel to M0–M1 in the UTE construction."""
        from scipy.optimize import brentq, minimize_scalar

        def gap(g):
            return self.readings(g, v, 1.0)["W_out"] - watts

        peak = minimize_scalar(lambda g: -gap(g), bounds=(0.0, 1.0), method="bounded")
        if not np.isfinite(watts) or watts <= 0 or not peak.success or peak.fun > 0:
            raise ValueError("Puissance hors de la branche motrice accessible.")
        return brentq(gap, 0.0, peak.x)

    def readings(self, g, v, sync):
        x, y = np.moveaxis(self.point(g), -1, 0)

        def height(end):
            dx, dy = end - self.zero
            return y - self.zero[1] - (x - self.zero[0]) * dy / dx

        gap = 3 * v * height(self.infinite)
        useful = 3 * v * height(self.locked)
        return dict(
            A=np.hypot(x, y),
            W_in=3 * v * y,
            W_gap=gap,
            W_out=useful,
            Nm=gap / sync,
            cos_phi=y / np.hypot(x, y),
        )


def stages(s, lower, upper):
    """Successive rotor resistances at equal torque, stable (low-slip) branch."""
    if not s.wound or not 0 < lower < upper:
        raise ValueError("Rotor bobiné et 0 < Cmin < Cmax requis.")
    m = s.internal
    v, z = cc.thevenin(m, s.volts, s.frequency)
    d = abs(z + 1j * m.l_leak * 2 * pi * s.frequency)

    def resistance(t):
        b = 3 * abs(v) ** 2 / (2 * s.sync * t) - z.real
        if b < d - 1e-10:
            raise ValueError("Seuil au-dessus du couple de décrochage.")
        return b + sqrt(max(0.0, b * b - d * d))

    high, low = resistance(upper), resistance(lower)
    if high <= m.r2p:
        raise ValueError("Bande incompatible avec la résistance interne.")
    total = high
    result = []
    while total > m.r2p:
        result.append((total / low, (total - m.r2p) * s.ratio**2))
        total *= high / low
        if len(result) > 100:
            raise ValueError("Plus de cent paliers, écarter les seuils.")
    return (
        result  # final cut to zero external resistance may fall short of upper torque
    )


def start(
    s,
    method,
    load=12.0,
    inertia=0.08,
    friction=0.012,
    target=0.9,
    fraction=0.7,
    switch=0.7,
    delta_rated=False,
    lower=60.0,
    upper=110.0,
    steps=600,
):
    """Speed-domain quadrature of J dΩ/dt = C − Cr − BΩ. Events have two samples."""
    if (
        not np.isfinite([load, inertia, friction, target, fraction, switch]).all()
        or min(load, friction) < 0
        or inertia <= 0
        or not 0 < target < 1
    ):
        raise ValueError("Inertie, frottement, charge ou vitesse cible invalide.")
    cuts = []
    if method == "Y-Δ":
        if not delta_rated or not 0 < switch < target:
            raise ValueError(
                "Confirmer U réseau = tension de bobine en Δ et basculer avant la cible."
            )
        cuts = [(1 - switch, 0.0, 1 / sqrt(3))]
    elif method == "Réduit":
        if not 0 < fraction <= 1:
            raise ValueError("Fraction de tension hors domaine.")
    elif method == "Paliers":
        cuts = [(g, r, 1.0) for g, r in stages(s, lower, upper)]
    elif method == "Rhéostat":
        if not s.wound:
            raise ValueError("Rotor bobiné requis.")
    elif method != "Direct":
        raise ValueError("Mode de départ inconnu.")
    cuts.append(
        (
            1 - target,
            s.rh if method == "Rhéostat" else 0.0,
            fraction if method == "Réduit" else 1.0,
        )
    )
    # Compare the same windings at the same line voltage. Direct-on-line is Δ when confirmed.
    previous, elapsed = 1.0, 0.0
    series = []
    for stop, rh, factor in cuts:
        stop = max(stop, 1 - target)
        g = np.linspace(previous, stop, max(3, int(steps * (previous - stop)) + 2))
        case = replace(s, rh=rh, voltage=s.voltage * factor)
        op = case.op(g)
        w = op.omega_mech
        acc = (op.torque - load - friction * w) / inertia
        if np.min(acc) <= 0:
            raise ValueError("Charge non franchissable avant la cible.")
        t = elapsed + cumulative_trapezoid(1 / acc, w, initial=0)
        line = op.i1 * (sqrt(3) if delta_rated and method != "Y-Δ" else 1.0)
        if method == "Y-Δ" and factor == 1.0:
            line = op.i1 * sqrt(3)
        series.append(
            np.column_stack(
                [
                    t,
                    w * 30 / pi,
                    g,
                    op.torque,
                    line,
                    op.i1,
                    acc,
                    np.full_like(g, rh),
                    op.p_cu2,
                    3 * op.i2**2 * rh / s.ratio**2,
                ]
            )
        )
        previous, elapsed = stop, t[-1]
        if stop <= 1 - target:
            break
    result = dict(
        zip(
            [
                "s",
                "rpm",
                "g",
                "Nm",
                "A_line",
                "A_phase",
                "rad_s2",
                "Rh_ohm",
                "W_rotor",
                "W_Rh",
            ],
            np.vstack(series).T,
        )
    )
    for name in ("rotor", "Rh"):
        result["J_" + name] = cumulative_trapezoid(
            result["W_" + name], result["s"], initial=0
        )
    return result
