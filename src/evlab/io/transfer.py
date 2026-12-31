"""Local comparison between a specified motor and a documented harmonic locked-rotor sweep."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace

import numpy as np

from evlab.core import foc, induction
from evlab.io import cage
from evlab.io import femm_model as fm

CONVENTION = "phase_A_peak_flux_over_peak_current_H_locked"
FIXTURE = "Étalon analytique · sans FEMM"


def fixture(motor, case, rotor):
    """Controlled perturbation of an analytical reference. Never a field solution."""
    f = np.geomspace(0.05, 200.0, 24)
    lm = 0.9 * motor.l_m
    z = 1.15 * motor.l_leak + lm / (1 + 2j * np.pi * f * lm / (1.25 * motor.r2p))
    return dict(
        origin=FIXTURE,
        convention=CONVENTION,
        case=fm._case_dict(case),
        cage=asdict(rotor),
        samples=[dict(slip_Hz=h, real_H=v.real, imag_H=v.imag) for h, v in zip(f, z)],
    )


@dataclass(frozen=True)
class Preview:
    original: induction.Machine
    candidate: induction.Machine
    evidence: dict
    fit: dict

    def record(self):
        return dict(
            schema="evlab.me3.1",
            original=asdict(self.original),
            candidate=asdict(self.candidate),
            evidence=self.evidence,
            fit=self.fit,
        )


def preview(motor, case, rotor, evidence):
    """Reject unsigned conventions and incompatible design data. Does not mutate the session."""
    if (
        rotor is None
        or case.material != "linear"
        or motor.pole_pairs != case.winding.pole_pairs
    ):
        raise ValueError("Activer une cage linéaire de même polarité que la machine.")
    rotor.centres(case.geometry)
    if (
        not isinstance(evidence, dict)
        or evidence.get("origin") not in ("FEMM", FIXTURE)
        or evidence.get("convention") != CONVENTION
    ):
        raise ValueError(
            "Origine ou convention absente. Relancer le balayage harmonique documenté."
        )

    # Display grids and animation length have no effect on a locked-rotor solve.
    def physical(fields):
        return {
            k: v
            for k, v in fields.items()
            if k not in ("n_frames", "n_gap", "n_radial", "n_angular")
        }

    if (
        not isinstance(evidence.get("case"), dict)
        or physical(evidence["case"]) != physical(fm._case_dict(case))
        or evidence.get("cage") != asdict(rotor)
    ):
        raise ValueError(
            "Coupe, bobinage, excitation, matériau ou cage différents du balayage."
        )
    rows = evidence["samples"]
    if (
        not isinstance(rows, list)
        or not 4 <= len(rows) <= 2048
        or not all(isinstance(r, dict) for r in rows)
    ):
        raise ValueError("Série harmonique absente ou trop volumineuse.")
    if evidence["origin"] == "FEMM" and not all(r.get("elements", 0) > 0 for r in rows):
        raise ValueError("Nombre d’éléments FEMM absent.")
    fit = cage.identify(
        [r["slip_Hz"] for r in rows], [complex(r["real_H"], r["imag_H"]) for r in rows]
    )
    if not np.isfinite(list(fit.values())).all() or fit["relative_residual"] > 0.05:
        raise ValueError(
            "Écart relatif de l’ajustement supérieur à 5 % ou résultat invalide."
        )
    # The series leakage in the fit is on the input side: use inverse Γ for BOTH runs.
    a = induction.Machine(motor, stator_share=1.0)
    b = replace(
        motor,
        x_m=motor.omega_rated * fit["magnetizing_H"],
        x_leak=motor.omega_rated * fit["leakage_H"],
        r2p=fit["referred_rotor_ohm"],
        source=evidence["origin"],
        is_demo=motor.is_demo or evidence["origin"] == FIXTURE,
    )
    return Preview(a, replace(a, motor=b), evidence, fit)


def compare(plan, mode="load", speed=1000.0, progress=None, cancelled=None):
    """Fixed mechanics, initial state, bus and command schedule. No manual gains."""
    ref = foc.Settings(plan.original, mode=mode, speed_rpm=speed)
    runs = {}
    for i, (name, plant, control) in enumerate(
        [
            ("A", plan.original, plan.original),
            ("B · réglages A", plan.candidate, plan.original),
            ("B · réaccordé", plan.candidate, plan.candidate),
        ]
    ):

        def stage(value):
            if progress:
                progress(str((i * 100 + int(value)) // 3))

        result = foc.simulate(
            replace(ref, machine=plant),
            progress=stage,
            cancelled=cancelled,
            controller_machine=control,
        )
        d = result.data
        if d["overcurrent"].any():
            raise ValueError(
                f"{name} : surintensité à {d['t_s'][-1]:.4f} s. Comparaison interrompue."
            )
        metrics = result.metrics()
        metrics.update(voltage_sat_s=float(np.count_nonzero(d["voltage_limit"][:-1])/ref.control_hz),
                       peak_id_A=float(np.max(abs(d["id_A"]))),
                       peak_iq_A=float(np.max(abs(d["iq_A"]))))
        after = d["t_s"] >= ref.event
        metrics.update(
            plant_tau_s=plant.lr / plant.motor.r2p,
            peak_torque_Nm=float(max(abs(d["torque_Nm"]))),
            load_deviation_rpm=float(max(abs(d["rpm"][after] - speed)))
            if mode == "load"
            else None,
            weakening_s=float(np.count_nonzero(d["weakening"][:-1]) / ref.control_hz),
        )
        runs[name] = (metrics, result)
    return runs
