"""FEMM 4.2 + pyfemm. Run from repository root: python tools/me3_mesh.py NEW_DIRECTORY."""

import argparse
import csv
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from evlab.io import cage
from evlab.io import femm_model as fm


def measure(folder, case, elapsed):
    row = json.loads((folder / "sweep.json").read_text())["samples"][0]
    theta, br = np.loadtxt(folder / "gap.csv", delimiter=",").T
    if len(theta) != case.n_gap or not np.isfinite(br).all():
        raise ValueError("Échantillonnage d’entrefer incomplet")
    p, z = case.winding.pole_pairs, case.winding.z
    harmonics = {
        f"B{h}_T": 2 * abs(np.mean(br * np.exp(-1j * h * theta)))
        for h in (p, z - p, z + p)
    }
    return dict(
        layers=case.gap_layers,
        gap_step_mm=case.geometry.gap / case.gap_layers,
        elements=row["elements"],
        slip_Hz=row["slip_Hz"],
        **harmonics,
        linkage_real_Wb=case.current * row["real_H"],
        linkage_imag_Wb=case.current * row["imag_H"],
        **json.loads((folder / "fit.json").read_text()),
        sweep_s=elapsed,
    )


def run(root):
    import matplotlib.pyplot as plt

    root.mkdir(parents=True, exist_ok=False)
    results = []
    for layers in (2, 4, 8):
        sub = root / str(layers)
        case = fm.FemCase(material="linear", gap_layers=layers)
        t = perf_counter()
        cage.sweep(sub, cage.Cage(), layers, case=case, sample_gap=True)
        result = measure(sub, case, perf_counter() - t)
        for key in list(result):
            if key.endswith(("_T", "_Wb", "_H", "_ohm")):
                previous = results[-1][key] if results else None
                result[key + "_change_pct"] = (
                    100 * abs(result[key] / previous - 1) if previous else None
                )
        results.append(result)
        with (root / "convergence.csv").open("w", newline="") as f:
            out = csv.DictWriter(f, fieldnames=result.keys())
            out.writeheader()
            out.writerows(results)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for key in results[0]:
        if key.endswith("_T"):
            axes[0].plot(
                [r["elements"] for r in results],
                [r[key] for r in results],
                "o-",
                label=key,
            )
        if key.endswith("_change_pct"):
            axes[1].plot(
                [r["layers"] for r in results[1:]],
                [r[key] for r in results[1:]],
                "o-",
                label=key[:-11],
            )
    axes[0].set(xlabel="Éléments à 0,1 Hz", ylabel="Amplitude spatiale (T)")
    axes[1].set(xlabel="Couches d’air", ylabel="Variation absolue (%)")
    for ax in axes:
        ax.legend(fontsize=8)
    fig.savefig(root / "convergence.svg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
