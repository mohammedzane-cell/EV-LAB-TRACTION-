"""Forward longitudinal dynamics coupled to the induction-drive map and Rint pack (SI)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from evlab.core import battery, drive, inverter, losses, vehicle
from evlab.core.session import MotorParams


@dataclass(frozen=True)
class PackThermal:
    """Illustrative one-node pack, with a linear charge/discharge current taper."""
    ambient_c: float = 25.
    initial_c: float = 25.
    capacity_j_k: float = 40000.
    conductance_w_k: float = 6.
    taper_c: float = 40.
    cutoff_c: float = 55.

    def __post_init__(self):
        if not all(math.isfinite(value) for value in vars(self).values()):
            raise ValueError("pack thermal parameters must be finite")
        if min(self.capacity_j_k, self.conductance_w_k) <= 0 or self.cutoff_c <= self.taper_c:
            raise ValueError("invalid pack thermal capacitance, conductance or taper range")


@dataclass(frozen=True)
class ForwardResult:
    """Node speeds (m/s), interval powers (W), pack trajectory and time-weighted RMS speed error (m/s)."""

    requested: vehicle.Cycle
    achieved: vehicle.Cycle
    vehicle: vehicle.Vehicle
    drive: vehicle.DriveResult
    battery: battery.BatteryResult
    p_friction: np.ndarray
    p_auxiliary: np.ndarray
    p_inverter: np.ndarray
    limits: dict[str, np.ndarray]
    speed_error_rms: float
    pack_temperature_c: np.ndarray | None = None
    motor_temperature_c: np.ndarray | None = None
    motor_copper_w: np.ndarray | None = None


class _OperatingMap:
    """Bilinear lookup restricted to the contiguous valid part of both bracketing speed columns."""

    def __init__(self, motor: MotorParams, env: drive.Envelope, emap: losses.EfficiencyMap):
        self.t = emap.torque
        self.w = emap.speed
        if (min(len(self.t), len(self.w)) < 2 or self.t[0] != 0
                or np.any(np.diff(self.t) <= 0) or np.any(np.diff(self.w) <= 0)):
            raise ValueError("forward dynamics requires an increasing map grid starting at zero torque")
        self.env = env
        self.envelope_cap = losses.shaft_torque_limit(motor, env, emap.settings)
        self.last = np.logical_and.accumulate(emap.valid, axis=0).sum(axis=0) - 1
        self.data = np.stack((emap.p_in - emap.p_out, emap.p_inv, emap.v, emap.p_cu1, emap.p_cu2, emap.i1), axis=2)
        params = emap.settings.inverter_params
        modulation = params.modulation if params and emap.settings.inverter_model == "moyen" else "svpwm"
        self.dc_factor = inverter.required_dc_voltage(1.0, modulation)

    def read(self, torque: float, omega: float) -> np.ndarray | None:
        if omega > min(self.env.omega_max, self.w[-1]):
            return None
        w = max(self.w[0], omega)
        j = min(int(np.searchsorted(self.w, w)), len(self.w) - 1)
        j0 = j if self.w[j] == w else j - 1
        last = min(self.last[j0], self.last[j])
        cap = np.interp(omega, self.env.omega, self.envelope_cap)
        if last < 0 or torque > min(self.t[last], cap):
            return None
        i = min(int(np.searchsorted(self.t, torque)), len(self.t) - 1)
        i0 = i if self.t[i] == torque else i - 1
        a = 0.0 if i == i0 else (torque - self.t[i0]) / (self.t[i] - self.t[i0])
        b = 0.0 if j == j0 else (w - self.w[j0]) / (self.w[j] - self.w[j0])
        left = (1-a)*self.data[i0, j0] + a*self.data[i, j0]
        right = (1-a)*self.data[i0, j] + a*self.data[i, j]
        values = (1-b)*left + b*right
        values[2] *= self.dc_factor
        return values


@dataclass(frozen=True)
class _Point:
    v1: float
    mean_v: float
    force: float
    motor_force: float
    torque: float
    loss: float
    inverter_loss: float
    aux: float
    terminal: float
    copper: tuple[float, float]


def simulate_forward(cycle: vehicle.Cycle, veh: vehicle.Vehicle, motor: MotorParams, env: drive.Envelope,
                     emap: losses.EfficiencyMap, pack: battery.PackParams, soc0: float, *,
                     max_step_s: float = 1.0, pack_thermal: PackThermal | None = None,
                     motor_initial_c: float | None = None) -> ForwardResult:
    """Track a reference in m/s with constrained wheel force. Initial speed equals its first sample.

    max_step_s sets the largest integration step in seconds. The ideal driver targets the next
    interpolated reference speed from the achieved speed. Ideal foundation brakes supply the
    braking force left after regeneration. Pack current, SOC and linear PWM voltage are enforced.
    """
    if not math.isfinite(max_step_s) or max_step_s <= 0:
        raise ValueError("max_step_s must be finite and positive")
    if not pack.soc_min <= soc0 <= pack.soc_max:
        raise ValueError("initial SOC must be in the pack's operating window")
    if emap.envelope is not env:
        raise ValueError("forward dynamics requires the envelope used to build the supplied map")
    divisions = np.ceil(np.diff(cycle.t) / max_step_s)
    if np.sum(divisions) > 1_000_000:
        raise ValueError("more than one million forward steps; use a shorter cycle or a longer step")
    if (divisions == 1).all():
        time = np.array(cycle.t, dtype=float, copy=True)
    else:
        time = np.concatenate(([cycle.t[0]], *(np.linspace(start, end, int(n) + 1)[1:]
                              for start, end, n in zip(cycle.t[:-1], cycle.t[1:], divisions))))
    dt = np.diff(time)
    target = np.interp(time, cycle.t, cycle.v)
    speed = np.zeros_like(time)
    speed[0] = target[0]
    n = len(dt)
    mean_v, torque, force, loss, p_inv, aux, p_pack, friction = np.zeros((8, n))
    limits = {key: np.zeros(n, dtype=bool) for key in ("motor", "battery", "voltage", "friction", "auxiliary")}
    op = _OperatingMap(motor, env, emap)
    resistance = veh.crr * veh.mass * vehicle.G_EARTH * math.cos(veh.grade)
    slope = veh.mass * vehicle.G_EARTH * math.sin(veh.grade)
    drag = 0.25 * vehicle.RHO_AIR * veh.cx_s
    gear = veh.gear_ratio / veh.wheel_radius
    r, q = pack.r, pack.capacity_c
    soc = soc0

    temperatures = None
    if pack_thermal is not None:
        temperatures = np.empty(n + 1)
        temperatures[0] = pack_thermal.initial_c
        limits["pack_thermal"] = np.zeros(n, dtype=bool)

    motor_temp = copper = None
    if motor_initial_c is not None:
        if not -20 <= motor_initial_c <= 200:
            raise ValueError("motor start must be between -20 and 200 °C")
        motor_temp = np.empty((n+1, 2))
        motor_temp[0] = motor_initial_c
        copper = np.zeros((n, 2))
        limits["motor_thermal"] = np.zeros(n, dtype=bool)
        reference_k = emap.settings.winding_temperature_k or motor.r1_temperature_k or 293.15
        reference = np.array([reference_k - 273.15, 20.])
        conductance = np.array([6., 4.])  # W/K to ambient, illustrative
        capacity = np.array([3500., 5000.])  # J/K
        tripped = False

    for k, h in enumerate(dt):
        if motor_temp is not None:
            hottest = max(motor_temp[k])
            tripped = hottest >= 155 or (tripped and hottest > 135)
            allowance = 0. if tripped else min(1., (155.-hottest)/35.)
            limits["motor_thermal"][k] = allowance < 1.
            resistance_ratio = (234.5 + motor_temp[k]) / (234.5 + reference)

        v0, goal = speed[k], target[k + 1]
        voc = float(battery.ocv(pack, soc))
        charge = min(pack.i_charge_max, max(0., (pack.soc_max - soc) * q / h))
        discharge = min(pack.i_discharge_max, voc / (2*r), max(0., (soc - pack.soc_min) * q / h))
        if pack_thermal is not None:
            fraction = float(np.clip((pack_thermal.cutoff_c - temperatures[k]) /
                                     (pack_thermal.cutoff_c - pack_thermal.taper_c), 0., 1.))
            hot_charge = pack.i_charge_max * fraction
            hot_discharge = pack.i_discharge_max * fraction
            limits["pack_thermal"][k] = hot_charge < charge or hot_discharge < discharge
            charge, discharge = min(charge, hot_charge), min(discharge, hot_discharge)
        p_min, p_max = -charge * (voc + r * charge), discharge * (voc - r * discharge)
        inertia = veh.mass / h
        road = resistance + slope
        demand = inertia * (goal - v0) + road + drag * (goal**2 + v0**2)
        if goal == 0 and v0 == 0:
            demand = 0.0  # parking brake holds the vehicle
        braking = demand < 0

        def candidate(fraction: float) -> tuple[_Point | None, str]:
            motor_force = fraction * demand
            net_force = demand if braking else motor_force
            # Wheel work = kinetic increment + integrated road work. The stable
            # positive quadratic root gives the endpoint for this trial force.
            c = inertia * v0 + net_force - road - drag*v0**2
            if braking or fraction == 1 or (goal == 0 and v0 == 0):
                v1, vbar = goal, 0.5 * (v0 + goal)
            elif c > 0:
                v1 = 2*c / (inertia + math.sqrt(inertia**2 + 4*drag*c))
                vbar = 0.5 * (v0 + v1)
            else:
                v1 = 0.
                # A one-way vehicle can stop partway through the interval.
                moving_fraction = inertia*v0 / (road + drag*v0**2 - net_force) if v0 > 0 else 0.
                vbar = 0.5*v0*moving_fraction
            omega = gear * vbar
            shaft_t = motor_force / gear * (veh.gear_efficiency if braking else 1/veh.gear_efficiency)
            motor_loss = inv_loss = need_dc = 0.
            heat = (0., 0.)
            if motor_force != 0:
                values = op.read(abs(shaft_t), omega)
                if values is None:
                    return None, "motor"
                motor_loss, inv_loss, need_dc = values[:3]
                if motor_temp is not None:
                    if values[5] > allowance * env.settings.i_max or tripped:
                        return None, "motor_thermal"
                    # Replace only the two mapped copper terms at frozen currents.
                    corrected = values[3:5] * resistance_ratio
                    motor_loss += float(sum(corrected - values[3:5]))
                    heat = tuple(corrected)
            drive_power = shaft_t * omega + motor_loss
            auxiliary = min(veh.aux_power, max(0., p_max - min(drive_power, 0.)))
            p = drive_power + auxiliary
            if p < p_min or p > p_max:
                return None, "battery"
            current = battery.current_for_power(voc, r, p)
            if need_dc > voc - r*current:
                return None, "voltage"
            return _Point(v1, vbar, net_force, motor_force, shaft_t, motor_loss, inv_loss, auxiliary, p, heat), ""

        point, _ = candidate(0.0)
        assert point is not None
        if demand and (not braking or veh.regen):
            trial, reason = candidate(1.0)
            if reason:
                limits[reason][k] = True
                lo, hi = 0., 1.
                for _ in range(24):
                    mid = 0.5 * (lo + hi)
                    trial, reason = candidate(mid)
                    if reason:
                        hi = mid
                        limits[reason][k] = True
                    else:
                        lo, point = mid, trial
            else:
                point = trial
        # Blending uses mechanical braking at low speed when energising the
        # induction motor would draw power to brake.
        if braking and point.terminal >= point.aux:
            point, _ = candidate(0.0)
        if motor_temp is not None:
            copper[k] = point.copper
            equilibrium = 25. + copper[k]/conductance
            motor_temp[k+1] = motor_temp[k] + (equilibrium - motor_temp[k]) * (
                -np.expm1(-h*conductance/capacity))
        speed[k+1], mean_v[k] = point.v1, point.mean_v
        force[k], torque[k], loss[k] = point.force, point.torque, point.loss
        aux[k], p_pack[k], p_inv[k] = point.aux, point.terminal, point.inverter_loss
        friction[k] = max(0., (point.motor_force - point.force) * point.mean_v)
        limits["friction"][k] = friction[k] > 1e-8
        limits["auxiliary"][k] = point.aux < veh.aux_power - 1e-9
        current = battery.current_for_power(voc, r, point.terminal)
        if pack_thermal is not None:
            conductance = pack_thermal.conductance_w_k
            equilibrium = pack_thermal.ambient_c + current**2 * r / conductance
            step = -math.expm1(-conductance * h / pack_thermal.capacity_j_k)
            temperatures[k+1] = temperatures[k] + (equilibrium - temperatures[k]) * step
        soc = min(pack.soc_max, max(pack.soc_min, soc - current*h/q))

    om = gear * mean_v
    p_shaft = torque * om
    p_wheel = np.where(torque >= 0, p_shaft*veh.gear_efficiency, p_shaft/veh.gear_efficiency)
    distance = float(mean_v @ dt)
    energy = float(p_pack @ dt)
    drawn = float(np.maximum(0., p_pack) @ dt)
    recovery = float(np.maximum(0., -p_pack) @ dt)
    outside = np.abs(speed[1:] - target[1:]) > 1e-6
    summary = vehicle.DriveSummary(distance, float(dt.sum()), energy, drawn, recovery,
                                   energy / (3.6 * distance) if distance else math.nan,
                                   100*recovery/drawn if drawn else 0., int(outside.sum()))
    balance = dict(battery=energy, kinetic=0.5*veh.mass*(speed[-1]**2 - speed[0]**2),
                   aero=float((drag * (speed[:-1]**2 + speed[1:]**2) * mean_v) @ dt),
                   rolling=resistance*distance, grade=slope*distance, gear=float((p_shaft-p_wheel) @ dt),
                   friction_brake=float(friction @ dt), motor_inverter=float(loss @ dt), auxiliaries=float(aux @ dt))
    actual = vehicle.DriveResult(0.5*(time[1:] + time[:-1]), mean_v, np.diff(speed)/dt, force, om, torque,
                                 p_shaft, loss, p_pack, outside, summary, balance)
    batt = battery.simulate(pack, p_pack, dt, soc0)
    error = target - speed
    rms = math.sqrt(float((error[:-1]**2 + error[:-1]*error[1:] + error[1:]**2) @ dt) / (3 * dt.sum()))
    achieved = vehicle.Cycle(time, speed, f"{cycle.name} · réalisé", cycle.is_demo)
    return ForwardResult(vehicle.Cycle(time, target, cycle.name, cycle.is_demo), achieved, veh, actual, batt,
                         friction, aux, p_inv, limits, rms, temperatures, motor_temp, copper)
