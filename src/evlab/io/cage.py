"""Experimental current-driven locked-rotor FEMM sweep, SI except geometry in mm."""
from __future__ import annotations

import argparse
import cmath
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from evlab.io import femm_model as fm


@dataclass(frozen=True)
class Cage:
    bars: int = 28
    bar_radius: float = 3.
    bridge: float = 1.
    conductivity: float = 34.45  # MS/m aluminium
    ring_ratio: float = 0.  # assumed equivalent extra resistance / bar resistance

    def centres(self, geometry):
        if type(self.bars) is not int or self.bars < 3:
            raise ValueError("invalid bar count")
        if not all(math.isfinite(v) for v in vars(self).values()) or min(
                self.bar_radius, self.bridge, self.conductivity) <= 0 or self.ring_ratio < 0:
            raise ValueError("invalid cage dimensions or material")
        radius = geometry.r_rotor - self.bridge - self.bar_radius
        if radius * math.sin(math.pi / self.bars) <= self.bar_radius:
            raise ValueError("rotor bars intersect")
        angles = np.arange(self.bars) * (2*math.pi/self.bars)
        return radius * np.column_stack((np.cos(angles), np.sin(angles)))

    def draw(self, solver, geometry, label):
        centres = self.centres(geometry)
        solver.mi_addmaterial("CageAl", 1, 1, 0, 0, self.conductivity/(1+self.ring_ratio))
        solver.mi_addcircprop("Cage", 0, 0)  # common parallel circuit, zero total current
        for x, y in centres:
            for sign in (-1, 1):
                solver.mi_drawarc(x+sign*self.bar_radius, y, x-sign*self.bar_radius, y, 180, 5)
            label(x, y, "CageAl", "Cage", 1, self.bar_radius/4)


def identify(frequency, linkage_per_amp):
    """Fit Ll + M/(1+j omega M/Rr) to per-phase peak phasors in H."""
    f = np.asarray(frequency, float)
    z = np.asarray(linkage_per_amp, complex)
    if (f.ndim != 1 or f.shape != z.shape or len(f) < 4 or not np.isfinite(f).all()
            or not np.isfinite(z).all() or min(f) <= 0 or min(np.diff(f)) <= 0
            or min(z.real) <= 0 or max(z.imag) >= 0):
        raise ValueError("expected four or more increasing positive frequencies and passive inductances")
    omega = 2 * np.pi * f
    peak = np.argmax(-z.imag)
    if peak in (0, len(f)-1):
        raise ValueError("extend the sweep to bracket the loss peak")

    def residual(log_params):
        leakage, magnetizing, resistance = np.exp(log_params)
        error = leakage + magnetizing/(1 + 1j*omega*magnetizing/resistance) - z
        return np.r_[error.real, error.imag] / np.linalg.norm(z)

    m = -2*z.imag[peak]
    fit = least_squares(residual, np.log([min(z.real), m, m*omega[peak]]))
    if not fit.success or np.linalg.cond(fit.jac) > 1e6:
        raise ValueError("ill-conditioned induction parameter fit")
    leakage, magnetizing, resistance = np.exp(fit.x)
    return dict(leakage_H=leakage, magnetizing_H=magnetizing, referred_rotor_ohm=resistance,
                relative_residual=float(np.linalg.norm(fit.fun)), jacobian_condition=float(np.linalg.cond(fit.jac)))


def sweep(folder: Path, cage: Cage, layers: int, *, case=None, frequencies=None,
          capture=False, progress=None, sample_gap=False, refine=False):
    """Run native FEMM with linear, nonconducting iron and balanced peak currents."""
    import femm
    if case is None:
        case = fm.FemCase(material="linear", gap_layers=layers)
    if case.material != "linear" or case.gap_layers != layers:
        raise ValueError("Cage requires linear iron and consistent mesh settings")
    if frequencies is None:
        frequencies = (.1, .25, .5, 1., 2., 4., 8., 16., 32., 64.)
    if (len(frequencies) < 4 or not np.isfinite(frequencies).all() or min(frequencies) <= 0
            or min(np.diff(frequencies)) <= 0):
        raise ValueError("Invalid slip frequencies")
    cage.centres(case.geometry)
    folder.mkdir(parents=True, exist_ok=False)
    rows = []
    femm.openfemm(1)
    try:
        for index, hz in enumerate(frequencies):
            if progress:
                progress(f"FEMM · {index+1}/{len(frequencies)} · {hz:.4g} Hz")
            from time import perf_counter
            start = perf_counter()
            model = folder / f"slip-{hz}.fem"
            fm._build(femm, case, model.resolve(), cage=cage, slip_hz=hz, refine=refine)
            for phase, angle in fm.wd.PHASE_SHIFT.items():
                femm.mi_modifycircprop(phase, 1, cmath.rect(case.current, angle))
            femm.mi_saveas(str(model.resolve()))
            femm.mi_analyze(1)
            femm.mi_loadsolution()
            current, _, linkage = femm.mo_getcircuitproperties("A")
            if abs(current-case.current) > 1e-5:
                raise ValueError("unexpected phase A excitation")
            inductance = complex(linkage/current)
            rows.append(dict(slip_Hz=hz, real_H=inductance.real, imag_H=inductance.imag,
                             elements=femm.mo_numelements(),nodes=femm.mo_numnodes(),
                             omega_rad_s=2*math.pi*hz,current_A=[current.real,current.imag],
                             linkage_Wb=[linkage.real,linkage.imag],elapsed_s=perf_counter()-start,
                             status="solved"))
            if sample_gap and index == 0:
                # Phasors at one fixed time origin, not absolute values of complex B.
                theta = 2*np.pi*(np.arange(case.n_gap)+.5)/case.n_gap
                unit = np.column_stack([np.cos(theta),np.sin(theta)])
                femm.mo_smooth("off")
                field = np.asarray([femm.mo_getb(float(x),float(y)) for x,y in
                                    case.geometry.r_mid_gap*unit], complex)
                radial = np.sum(unit*field.real, axis=1)
                if not np.isfinite(radial).all():
                    raise ValueError("Induction non finie dans l’entrefer.")
                np.savetxt(folder/"gap.csv",np.column_stack([theta,radial]),delimiter=",",
                           header="theta_rad,Br_real_T")
            if capture and index == 0:
                from evlab.io.field_mesh import extract
                settings = dict(case=fm._case_dict(case), cage=asdict(cage))
                mesh = extract(femm, model, hz, settings)
                mesh.save(folder/"field.npz")
            femm.mo_close()
            femm.mi_close()
    finally:
        femm.closefemm()
    evidence = dict(case=fm._case_dict(case), cage=asdict(cage), samples=rows,
                    regional_refinement=refine, origin="FEMM", convention="phase_A_peak_flux_over_peak_current_H_locked")
    (folder/"sweep.json").write_text(json.dumps(evidence, indent=2, allow_nan=False))
    fit = identify([r["slip_Hz"] for r in rows], [complex(r["real_H"], r["imag_H"]) for r in rows])
    (folder/"fit.json").write_text(json.dumps(fit, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--layers", type=int, default=3)
    parser.add_argument("--bars", type=int, default=28)
    parser.add_argument("--ring-ratio", type=float, default=0.)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    sweep(args.output, Cage(bars=args.bars, ring_ratio=args.ring_ratio), args.layers, capture=args.capture)
