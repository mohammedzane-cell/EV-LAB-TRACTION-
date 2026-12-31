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
        nodes=row.get("nodes"),
        peak_radial_gap_T=float(max(abs(br))),
        **harmonics,
        linkage_real_Wb=case.current * row["real_H"],
        linkage_imag_Wb=case.current * row["imag_H"],
        **json.loads((folder / "fit.json").read_text()),
        sweep_s=elapsed,
    )


def changes(current, previous, floor=1e-10):
    if previous is None:
        return None, None
    delta = abs(current - previous)
    return delta, 100 * delta / abs(current) if abs(current) > floor else None


def run(root, *, resume=False, frequencies=None):
    import matplotlib.pyplot as plt

    root.mkdir(parents=True, exist_ok=resume)
    results = []
    for layers in (2, 4, 8):
        sub = root / str(layers)
        case = fm.FemCase(material="linear", gap_layers=layers)
        t = perf_counter()
        checkpoint = sub / "completed.json"
        if resume and checkpoint.exists():
            saved = json.loads(checkpoint.read_text())
            if saved["frequencies"] != frequencies or saved["case"] != fm._case_dict(
                case
            ):
                raise ValueError("Configuration différente. Utiliser un dossier neuf.")
            elapsed = saved["elapsed"]
        else:
            if sub.exists():
                sub.rename(
                    root
                    / f"{layers}-partial-{len(list(root.glob(str(layers) + '-partial-*')))}"
                )
            cage.sweep(
                sub,
                cage.Cage(),
                layers,
                case=case,
                sample_gap=True,
                refine=True,
                capture=True,
                frequencies=frequencies,
                progress=lambda msg: print(layers, msg, flush=True),
            )
            elapsed = perf_counter() - t
            checkpoint.write_text(
                json.dumps(
                    dict(
                        frequencies=frequencies,
                        case=fm._case_dict(case),
                        elapsed=elapsed,
                    )
                )
            )
        result = measure(sub, case, elapsed)
        for key in list(result):
            if key.endswith(("_T", "_Wb", "_H", "_ohm")):
                previous = results[-1][key] if results else None
                result[key + "_absolute"], result[key + "_change_pct"] = changes(
                    result[key], previous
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
    axes[0].set(xlabel="Éléments à la première fréquence", ylabel="Amplitude spatiale (T)")
    axes[1].set(xlabel="Couches d’air", ylabel="Variation relative (%)")
    for ax in axes:
        ax.legend(fontsize=8)
    fig.savefig(root / "convergence.svg")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
