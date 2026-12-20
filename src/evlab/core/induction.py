"""Balanced linear induction machine. Stationary α+jβ, peak quantities, referred rotor."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from evlab.core import circuit, inverter
from evlab.core.session import MotorParams


def clarke(abc):
    """Amplitude invariant. Isolated star, no zero sequence."""
    ab = inverter.space_vector(abc)
    return ab[..., 0] + 1j*ab[..., 1]


def inverse_clarke(ab):
    z = np.asarray(ab)
    return np.stack((z.real, -.5*z.real + math.sqrt(.75)*z.imag,
                     -.5*z.real - math.sqrt(.75)*z.imag), axis=-1)


def park(ab, theta):
    return ab*np.exp(-1j*np.asarray(theta))


def inverse_park(dq, theta):
    return dq*np.exp(1j*np.asarray(theta))


@dataclass(frozen=True)
class Machine:
    """Γ to linear T. Split total leakage explicitly. Iron shunt omitted.

    Default split puts all leakage on the rotor, reproducing the tp3
    circuit with the iron shunt open. The terminals layout is approximate
    for nonzero Rs. Mechanical parameters are assumptions, independent of Γ.
    """
    motor: MotorParams
    stator_share: float = 0.
    inertia: float = .08
    friction: float = .012

    def __post_init__(self):
        if (not 0 <= self.stator_share <= 1 or not math.isfinite(self.inertia)
                or self.inertia <= 0 or not math.isfinite(self.friction) or self.friction < 0):
            raise ValueError("Part de fuite, inertie ou frottement invalide")
        if self.motor.r1_temperature_k is not None:
            circuit.check_copper_temperature("T1", self.motor.r1_temperature_k)

    @property
    def lr(self):
        return self.motor.l_m + (1-self.stator_share)*self.motor.l_leak

    @property
    def k(self):
        return self.motor.l_m/self.lr

    @property
    def sigma(self):
        """Transient stator inductance Ls − Lm²/Lr [H], stable for small leakage."""
        return (self.stator_share + self.k*(1-self.stator_share))*self.motor.l_leak

    @property
    def nominal_flux(self):
        return math.sqrt(2)*self.motor.v_phase/self.motor.omega_rated

    def resistances(self, winding_c, rotor_c):
        """R1 unchanged without reference temperature. Assume R'2 at 20 °C, Cu law proxy."""
        m = self.motor
        rs = m.r1
        if m.r1_temperature_k is not None:
            rs *= (circuit.COPPER_T0+winding_c)/(circuit.COPPER_T0+m.r1_temperature_k-circuit.T_ZERO_C)
        return rs, circuit.copper_resistance(m.r2p, rotor_c+circuit.T_ZERO_C)

    def currents(self, stator, rotor):
        i = (stator-self.k*rotor)/self.sigma
        return i, rotor/self.lr-self.k*i

    def torque(self, rotor, i):
        return 1.5*self.motor.pole_pairs*self.k*(rotor.conjugate()*i).imag

    def energy(self, i, rotor, speed):
        magnetic = .75*(self.sigma*abs(i)**2 + abs(rotor)**2/self.lr)
        return magnetic + .5*self.inertia*speed**2


class State(NamedTuple):
    stator: complex = 0j
    rotor: complex = 0j
    speed: float = 0.
    angle: float = 0.


class Power(NamedTuple):
    dc: float
    stator: float
    rotor: float
    friction: float
    load: float
    converted: float


def step(machine: Machine, state: State, v: complex, load: float, rs: float, rr: float,
         dt: float, fixed_speed: bool = False) -> tuple[State, Power]:
    """Implicit midpoint. Solve the two complex flux equations exactly for
    a trial midpoint speed. Iterate the scalar mechanical balance. A fixed
    speed test bench supplies the reaction torque in place of the load.
    """
    s, r, w, theta = state
    h = .5*dt
    p, lm, lr, k = machine.motor.pole_pairs, machine.motor.l_m, machine.lr, machine.k
    decay = h*rr/lr
    wm = w
    for _ in range(10):
        den = 1 + decay - 1j*(h*p*wm)
        i = (s + h*v - k*r/den)/(machine.sigma+h*rs + k*decay*lm/den)
        rm = (r+decay*lm*i)/den
        torque = 1.5*p*k*(rm.conjugate()*i).imag
        if fixed_speed:
            load = torque-machine.friction*w
            break
        updated = (machine.inertia*w + h*(torque-load))/(machine.inertia+h*machine.friction)
        if abs(updated-wm) <= 1e-12*(1+abs(wm)):
            break
        wm = updated
    else:
        raise ValueError("Bilan mécanique non convergent · réduire le pas ou vérifier J")
    ir = rm/lr-k*i
    power = Power(1.5*(v.conjugate()*i).real, 1.5*rs*abs(i)**2, 1.5*rr*abs(ir)**2,
                  machine.friction*wm**2, load*wm, torque*wm)
    return State(s+dt*(v-rs*i), 2*rm-r, 2*wm-w, theta+dt*wm), power


def observe(estimate: complex, current_mid: complex, speed_mid: float, pole_pairs: int,
            lm: float, tau: float, period: float) -> complex:
    """Sampled rotor current model. Inputs are encoder speed and measured stator current."""
    a = .5*period*(1j*pole_pairs*speed_mid-1/tau)
    return ((1+a)*estimate + period*lm/tau*current_mid)/(1-a)
