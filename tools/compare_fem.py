"""Compare recorded magnetostatic fields from two gap mesh densities."""
import argparse
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from evlab.io import femm_model as fm


def compare(coarse: fm.FemResult, fine: fm.FemResult) -> dict:
    if (fine.case.gap_layers <= coarse.case.gap_layers or
            replace(coarse.case, gap_layers=fine.case.gap_layers) != fine.case):
        raise ValueError("Only gap_layers may differ and the second mesh must be finer")
    if any(len(run.frames) != run.case.n_frames for run in (coarse, fine)):
        raise ValueError("Both recordings must be complete")
    first, last = [np.stack([frame.b_r for frame in run.frames]) for run in (coarse, fine)]
    scale = np.linalg.norm(last)
    base = float(fine.fundamental().mean())
    if not np.isfinite(first).all() or not np.isfinite(last).all() or not scale or base <= 0:
        raise ValueError("A finite field and nonzero reference fundamental are required")
    spectrum = np.abs(np.fft.rfft(last, axis=1)).mean(axis=0) / last.shape[1]
    spectrum[1:(last.shape[1]+1)//2] *= 2
    return {
        "gap_layers": [coarse.case.gap_layers, fine.case.gap_layers],
        "fine_mean_peak_T_by_mechanical_order": spectrum.tolist(),
        "fine_fundamental_T": base,
        "relative_fundamental_change": abs(float(coarse.fundamental().mean()) - base) / base,
        "relative_field_l2_change": float(np.linalg.norm(last-first)/scale),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=2)
    paths = parser.parse_args().folders
    report = compare(*(fm.load_cache(folder) for folder in paths))
    report["inputs"] = [
        {"folder": str(folder), "sha256": {
            name: hashlib.sha256((folder/name).read_bytes()).hexdigest()
            for name in ("meta.json", "b_r_demo.csv")}} for folder in paths]
    print(json.dumps(report, indent=2, allow_nan=False))
