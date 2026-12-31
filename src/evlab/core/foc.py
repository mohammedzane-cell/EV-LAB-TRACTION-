"""Encoder-based rotor field orientation. Sampled controllers and lossless averaged bridge."""
from __future__ import annotations

import cmath
from dataclasses import dataclass, field
from math import isfinite, pi, sqrt

import numpy as np

from evlab.core import induction as im, inverter, thermal

RPM = 30/pi
MODES = ("speed", "load", "brake", "reverse", "torque")
SQRT2 = sqrt(2)


@dataclass(frozen=True)
class Gains:
    kp_d: float
    ki_d: float
    kp_q: float
    ki_q: float
    kp_speed: float
    ki_speed: float

    def __post_init__(self):
        if any(not isfinite(x) or x < 0 for x in vars(self).values()):
            raise ValueError("Gains PI négatifs ou non finis")


@dataclass(frozen=True)
class Settings:
    machine: im.Machine
    bridge: inverter.InverterParams = field(default_factory=inverter.demo_inverter)
    mode: str = "speed"
    duration: float = 1.6
    control_hz: float = 10000.
    substeps: int = 2
    speed_rpm: float = 1000.
    torque_nm: float = 8.
    torque_slew: float = 0.  # N m/s, zero requests a torque step
    acceleration: float = 400.  # rad/s², zero requests a speed step
    load_nm: float = 12.        # signed external shaft torque pulse
    event: float = .8
    removal: float = 1.1
    preflux: float = .25
    current_rms: float = 20.
    torque_limit: float = 60.
    flux_fraction: float = 1.
    observer_ratio: float = 1.
    correct_rotor: bool = True
    winding_c: float = 20.
    rotor_c: float = 20.
    derate_c: float = 110.
    cutoff_c: float = 155.
    gains: Gains | None = None

    def __post_init__(self):
        if self.mode not in MODES or any(not isfinite(x) for x in vars(self).values() if isinstance(x, (int, float))):
            raise ValueError("Scénario ou valeurs non valides")
        if (type(self.substeps) is not int or not 1 <= self.substeps <= 32
                or not 500 <= self.control_hz <= self.bridge.f_sw or self.duration*self.control_hz < 10
                or self.duration*self.control_hz*self.substeps > 600000 or self.duration*self.control_hz > 150000):
            raise ValueError("Fréquence de commande entre 500 Hz et la MLI · max. 150 000 commandes et 600 000 pas")
        if not 0 < self.preflux < self.duration or min(self.acceleration, self.torque_slew) < 0:
            raise ValueError("Préflux à l’intérieur de l’essai et accélération positive ou nulle")
        if self.mode in ("load", "brake", "reverse") and not self.preflux < self.event < self.duration:
            raise ValueError("L’événement doit suivre le préflux et précéder la fin")
        if self.mode == "load" and not self.event < self.removal <= self.duration:
            raise ValueError("Retrait de charge après application et avant la fin")
        if (min(self.observer_ratio, self.current_rms, self.torque_limit) <= 0
                or not 0 < self.flux_fraction <= 1 or not -50 <= self.derate_c < self.cutoff_c
                or min(self.winding_c, self.rotor_c) < -50 or max(self.winding_c, self.rotor_c) >= self.cutoff_c):
            raise ValueError("Vérifier les limites, températures et références de flux")

    @property
    def voltage_peak(self):
        return SQRT2*inverter.max_phase_voltage(self.bridge)

    def tuning(self):
        """PI zero at the transient RL pole. Speed natural frequency ≤ 1/20 inner bandwidth."""
        m = self.machine
        wi = 2*pi*min(250., self.control_hz/40)
        wn = min(2*pi*8., wi/20)
        kp = wi*m.sigma
        ki = wi*(m.motor.r1+m.k**2*m.motor.r2p)
        return Gains(kp, ki, kp, ki, max(0., 1.9*wn*m.inertia-m.friction), wn**2*m.inertia)


def clip(x, limit):
    return min(limit, max(-limit, x))


class Command:
    """Separate controller state. No access to the machine's true flux or torque."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.gains = cfg.gains or cfg.tuning()
        self.current_sum = 0j
        self.speed_sum = self.target = 0.
        self.orientation = 1+0j

    def sample(self, t, i, w, estimate, rs, tau, cap):
        c = self.cfg
        m, g, dt = c.machine, self.gains, 1/c.control_hz
        lm, p = m.motor.l_m, m.motor.pole_pairs
        flux = abs(estimate)
        valid = flux > .03*m.nominal_flux
        if valid:
            self.orientation = estimate/flux
        measured = i*self.orientation.conjugate()
        slip = lm*measured.imag/(tau*flux) if valid else 0.
        we = p*w + slip
        # Voltage reserve for leakage and transients. Never increase above rated flux.
        rated = c.flux_fraction*m.nominal_flux
        weakened = min(rated, .83*c.voltage_peak/max(abs(we), 1e-6))
        # Speed up flux decay when the former flux no longer fits the voltage budget.
        drive_flux = max(0., weakened-2*max(0., flux-weakened))
        id_request = drive_flux/lm*min(1., t/(.4*c.preflux))
        # Reserve 5% of peak current for sampled tracking transients.
        id_ref = min(id_request, .95*cap)
        iq_max = sqrt(max(0., (.95*cap)**2-id_ref**2))
        kt = 1.5*p*m.k*flux
        ready = t >= c.preflux and valid
        # For motoring, reserve voltage for the slip needed by q current.
        # Use the observed flux, not the plant flux. Braking has a different
        # voltage locus and is still subject to the applied-vector limiter.
        motoring_max = iq_max
        if ready and abs(p*w) > .55*c.voltage_peak/rated:
            def required(q):
                freq = abs(p*w) + lm*q/(tau*flux)
                return abs(complex(rs*id_ref-freq*m.sigma*q,
                                   rs*q+freq*(m.sigma*id_ref+m.k*flux)))
            if required(iq_max) > .96*c.voltage_peak:
                lo, hi = 0., iq_max
                for _ in range(12):
                    q = (lo+hi)/2
                    if required(q) > .96*c.voltage_peak:
                        hi = q
                    else:
                        lo = q
                motoring_max = lo
        def capacity(demand):
            q = motoring_max if demand*w > 0 else iq_max
            return min(c.torque_limit, kt*q) if ready else 0.
        demand = 0.
        if ready and c.mode == "torque":
            demand = clip(c.torque_nm, c.torque_slew*(t-c.preflux)) if c.torque_slew else c.torque_nm
        elif ready:
            target = c.speed_rpm/RPM
            if t >= c.event and c.mode in ("reverse", "brake"):
                target = -target if c.mode == "reverse" else 0.
            delta = target-self.target
            if c.acceleration:
                delta = clip(delta, c.acceleration*dt)
            self.target += delta
            error = self.target-w
            feed = m.friction*self.target + (m.inertia*delta/dt if c.acceleration else 0.)
            demand = feed + g.kp_speed*error + self.speed_sum
            # Conditional integration in torque units, including the live q-current limit.
            if (demand-clip(demand, capacity(demand)))*error <= 0.:
                self.speed_sum += dt*g.ki_speed*error
        torque_ref = clip(demand, capacity(demand))
        iq_ref = torque_ref/kt if ready else 0.
        ir = complex(id_ref, iq_ref)
        error = ir-measured
        # v = Rs i + Lσ di/dt + k dψr/dt + jωe (Lσ i + k ψr)
        feed = rs*measured + m.k*(lm*measured.real-flux)/tau + 1j*we*(m.sigma*measured+m.k*flux)
        raw = feed + self.current_sum + complex(g.kp_d*error.real, g.kp_q*error.imag)
        factor = c.voltage_peak/max(c.voltage_peak, abs(raw))
        voltage = raw*factor
        self.current_sum += dt*complex(g.ki_d*error.real, g.ki_q*error.imag) + .25*(voltage-raw)
        # Advance to the middle of the stationary voltage hold.
        applied = voltage*self.orientation*cmath.exp(.5j*we*dt)
        limited = id_request > .95*cap or abs(demand) > kt*iq_max
        voltage_bound = demand*w > 0 and abs(demand) > motoring_max*kt and motoring_max < iq_max
        return (applied, self.target, demand, torque_ref, ir, self.orientation, slip, we,
                factor < 1, limited, abs(demand) > c.torque_limit, weakened < rated, valid, voltage_bound)


@dataclass
class Result:
    settings: Settings
    data: dict[str, np.ndarray]

    def pwm(self, index):
        v = self.data["v_alpha_V"][index] + 1j*self.data["v_beta_V"][index]
        return inverter.switching_period(self.settings.bridge, abs(v)/SQRT2, cmath.phase(v))

    def metrics(self):
        """Response to first command only. Undefined metrics are None, never zero-filled."""
        c, d = self.settings, self.data
        t = d["t_s"]
        stop = c.event if c.mode in ("load", "brake", "reverse") else c.duration
        window = (t >= c.preflux) & (t < stop)
        x = t[window]
        torque = c.mode == "torque"
        target = c.torque_nm if torque else c.speed_rpm
        output = d["torque_Nm" if torque else "rpm"][window]
        rise = settling = overshoot = error = None
        if len(x) and target:
            relative = output/target
            a, b = np.flatnonzero(relative >= .1), np.flatnonzero(relative >= .9)
            if a.size and b.size:
                rise = float(x[b[0]]-x[a[0]])
            outside = np.flatnonzero(abs(relative-1) > .02)
            start = outside[-1]+1 if outside.size else 0
            if start < len(x) and x[-1]-x[start] >= .02:
                settling = float(x[start]-c.preflux)
            overshoot = max(0., float(relative.max()-1)*100)
            error = float(target-output[x >= x[-1]-.05].mean())
        def rms(a):
            return float(np.sqrt(np.mean(a**2)))
        return dict(rise_s=rise, settling_s=settling, overshoot_pct=overshoot, end_error=error,
                    current_rms_error_A=rms(np.hypot(d["id_A"]-d["id_ref_A"], d["iq_A"]-d["iq_ref_A"])),
                    flux_rms_error_Wb=rms(d["flux_error_Wb"]), peak_A=float(d["peak_A"].max()),
                    drawn_J=float(d["drawn_J"][-1]), returned_J=float(d["returned_J"][-1]),
                    residual_J=float(d["residual_J"][-1]))


def simulate(cfg: Settings, progress=None, cancelled=None, *, controller_machine=None) -> Result:
    """Simulate from rest. Samples at controller boundaries. Energy integrates midpoint power."""
    m, dt = cfg.machine, 1/cfg.control_hz
    n = round(cfg.duration*cfg.control_hz)
    h = dt/cfg.substeps
    network = thermal.demo_thermal()
    tw, tr = cfg.winding_c, cfg.rotor_c
    state = im.State()
    observer = 0j
    # A frozen controller must keep its decoupling, limits, gains AND flux observer.
    control = controller_machine if controller_machine is not None else m
    if control.motor.pole_pairs != m.motor.pole_pairs:
        raise ValueError("Nombre de pôles incompatible avec la commande.")
    from dataclasses import replace
    ctl = Command(cfg if control is m else replace(cfg, machine=control))
    drawn = returned = copper = drag = work = 0.
    rows = np.empty((n+1, 34), dtype=complex)
    converted = 0.
    for j in range(n+1):
        if j % 256 == 0:
            if cancelled and cancelled():
                raise ValueError("Calcul interrompu")
            if progress:
                progress(str(100*j//n))
        t = j*dt
        rs, rr = m.resistances(tw, tr)
        crs, crr = (rs, rr) if control is m else control.resistances(tw, tr)
        tau = control.lr/((crr if cfg.correct_rotor else control.motor.r2p)*cfg.observer_ratio)
        fraction = min(1., (cfg.cutoff_c-max(tw, tr))/(cfg.cutoff_c-cfg.derate_c))
        if fraction <= 0:
            raise ValueError(f"Coupure thermique à {t:.5g} s · réduire la charge")
        cap = cfg.current_rms*SQRT2*fraction
        load = cfg.load_nm if cfg.mode == "load" and cfg.event <= t < cfg.removal else 0.
        i, ir = m.currents(state.stator, state.rotor)
        speed = state.speed
        command = ctl.sample(t, i, speed, observer, crs, tau, cap)
        v = command[0]
        rows[j] = (t, speed, state.angle, i, ir, state.stator, state.rotor, observer,
                   *command, load, tw, tr, cap, tau, drawn, returned, copper, drag, work, m.energy(i, state.rotor, speed), converted)
        # Sampled protection. Retain the measured trip point for diagnostics.
        # Do not clip the physical currents or extrapolate a post-trip trajectory.
        if abs(i) > cap:
            rows = rows[:j+1]
            break
        if j == n:
            break
        for _ in range(cfg.substeps):
            state, power = im.step(m, state, v, load, rs, rr, h)
            converted += power.converted*h
            drawn += max(0., power.dc)*h
            returned += max(0., -power.dc)*h
            copper += (power.stator+power.rotor)*h
            drag += power.friction*h
            work += power.load*h
            transfer = (tw-tr)/network.r_ws
            tw += h*(power.stator-transfer)/network.c_w
            tr += h*(power.rotor+transfer-(tr-network.t_ambient_k+273.15)/network.r_sa)/network.c_s
        end_i = m.currents(state.stator, state.rotor)[0]
        if (not isfinite(abs(end_i)+abs(state.speed)) or abs(state.speed)*m.motor.pole_pairs*dt > .35
                or abs(end_i) > 2*cfg.current_rms*SQRT2):
            raise ValueError(f"Régime hors domaine à {t+dt:.5g} s · vérifier gains, charge et échantillonnage")
        observer = im.observe(observer, .5*(i+end_i), .5*(speed+state.speed), m.motor.pole_pairs,
                              control.motor.l_m, tau, dt)
    return _trace(cfg, rows)


def _trace(cfg, rows):
    (t, speed, angle, i, ir, s, r, estimate, v, target, demand, torque_ref, ref, axis, slip, we,
     v_sat, i_sat, t_sat, fw, valid, voltage_bound, load, tw, tr, cap, tau, drawn, returned, copper, drag, work, stored, converted) = rows.T
    m = cfg.machine
    ia, ib, ic = im.inverse_clarke(i).T
    iq = i*axis.conjugate()
    vdq = v*axis.conjugate()
    torque = m.torque(r, i)
    kinetic = .5*m.inertia*speed.real**2
    data = dict(t_s=t, rpm=speed*RPM, ref_rpm=target*RPM, mechanical_rad=angle, torque_Nm=torque,
                request_Nm=demand, ref_Nm=torque_ref, load_Nm=load, id_A=iq.real, iq_A=iq.imag,
                id_ref_A=ref.real, iq_ref_A=ref.imag, ia_A=ia, ib_A=ib, ic_A=ic,
                ir_alpha_A=ir.real, ir_beta_A=ir.imag, peak_A=abs(i), limit_A=cap,
                stator_alpha_Wb=s.real, stator_beta_Wb=s.imag, rotor_Wb=abs(r), estimate_Wb=abs(estimate),
                flux_error_Wb=abs(estimate-r), rotor_rad=np.angle(r), estimate_rad=np.angle(axis),
                slip_Hz=slip/(2*pi), sync_Hz=we/(2*pi), tau_s=tau,
                vd_V=vdq.real, vq_V=vdq.imag, v_alpha_V=v.real, v_beta_V=v.imag,
                dc_W=1.5*(v*i.conjugate()).real, voltage_limit=v_sat, current_limit=i_sat,
                torque_limit=t_sat, voltage_reserve=voltage_bound, weakening=fw, oriented=valid, derating=cap.real < cfg.current_rms*SQRT2,
                overcurrent=abs(i) > cap.real, winding_C=tw, rotor_proxy_C=tr,
                drawn_J=drawn, returned_J=returned, copper_J=copper, friction_J=drag, load_J=work,
                stored_J=stored, converted_J=converted, kinetic_J=kinetic, magnetic_J=stored-kinetic,
                mechanical_residual_J=converted-drag-work-kinetic,
                magnetic_residual_J=drawn-returned-copper-converted-stored+kinetic,
                residual_J=drawn-returned-copper-drag-work-stored)
    return Result(cfg, {name: values.real.copy() for name, values in data.items()})
