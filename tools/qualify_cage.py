"""Check three captured FEMM cage runs. Use --solve on native Windows for a fresh study."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from evlab.io import cage
from evlab.io.field_mesh import FieldMesh, REGIONS


def check(folder: Path, layers: int) -> dict:
    raw = json.loads((folder / "sweep.json").read_text())
    samples = raw["samples"]
    if len(samples) != 10 or raw["case"]["gap_layers"] != layers:
        raise ValueError(f"{folder}: expected ten samples and {layers} air-gap layers")
    mesh = FieldMesh.load(folder / "field.npz")
    settings = {"case": raw["case"], "cage": raw["cage"]}
    first = samples[0]
    model = folder / f"slip-{float(first['slip_Hz'])}.fem"
    digest = hashlib.sha256(model.read_bytes()).hexdigest()
    if (mesh.metadata["settings"] != settings or mesh.metadata["model_sha256"] != digest
            or first["slip_Hz"] != mesh.metadata["Hz"] or first["elements"] != len(mesh.elements)
            or set(mesh.groups) != set(REGIONS)):
        raise ValueError(f"{folder}: field, input model, groups or sweep mismatch")
    frequency = [row["slip_Hz"] for row in samples]
    z = [complex(row["real_H"], row["imag_H"]) for row in samples]
    fit = cage.identify(frequency, z)
    if fit["relative_residual"] >= .02:
        raise ValueError(f"{folder}: relative residual exceeds screening tolerance")
    return dict(settings=settings, sha256=digest, fit=fit, frequencies=frequency,
                elements=[row["elements"] for row in samples])


def qualify(root: Path) -> dict:
    runs = [check(root / f"mesh{n}", n) for n in (3, 6, 12)]
    for before, after in zip(runs, runs[1:]):
        first, last = before["settings"], after["settings"]
        expected = {**first["case"], "gap_layers": last["case"]["gap_layers"]}
        if (expected != last["case"] or first["cage"] != last["cage"]
                or before["frequencies"] != after["frequencies"]):
            raise ValueError("Only mesh density may vary")
        if not np.all(np.array(after["elements"]) > np.array(before["elements"])):
            raise ValueError("Mesh element counts must increase at every frequency")
    changes = {key: abs(runs[1]["fit"][key] / runs[2]["fit"][key] - 1)
               for key in ("magnetizing_H", "leakage_H", "referred_rotor_ohm")}
    if max(changes.values()) >= .02:
        raise ValueError(f"Parameter convergence failed: {changes}")
    return {"runs": runs, "relative_changes_6_to_12": changes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--solve", action="store_true", help="Create three new runs via native pyfemm")
    args = parser.parse_args()
    if args.solve:
        args.directory.mkdir(parents=True, exist_ok=False)
        for density in (3, 6, 12):
            cage.sweep(args.directory / f"mesh{density}", cage.Cage(), density, capture=True)
    print(json.dumps(qualify(args.directory), indent=2, allow_nan=False))
