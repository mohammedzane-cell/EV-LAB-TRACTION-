"""Portable JSON records of deterministic tab 7 sweeps. No original cycle file is needed for replay."""

from __future__ import annotations

import hashlib
import json
import math
import platform
import tempfile
from dataclasses import asdict
from importlib.resources import files
from pathlib import Path

import numpy as np
import scipy

from evlab import __version__
from evlab.core import drive, inverter, losses, optimise, sweep, thermal, vehicle
from evlab.core.session import MotorParams

SCHEMA = "evlab.design-sweep/1"


def _source_digest() -> str | None:
    """Fingerprint the source of the model chain when Python sources are available."""
    digest = hashlib.sha256()
    try:
        for name in ("session", "circuit", "drive", "inverter", "losses", "vehicle", "thermal", "optimise", "sweep"):
            source = files("evlab.core").joinpath(name + ".py").read_text(encoding="utf-8")
            digest.update(name.encode("ascii") + b"\0" + source.encode("utf-8") + b"\0")
    except (FileNotFoundError, NotADirectoryError):
        return None
    return digest.hexdigest()


def _record(point: optimise.Evaluation) -> dict:
    record = asdict(point)
    del record["elapsed"]  # wall time depends on cache state and the host
    return {key: None if isinstance(value, float) and not math.isfinite(value) else value
            for key, value in record.items()}


def save_sweep(path: str | Path, result: sweep.SweepResult) -> None:
    """Save inputs, model/software versions, grid, constraints and full-precision outcomes as strict JSON."""
    problem = asdict(result.problem)
    for name in ("t", "v"):
        problem["cycle"][name] = problem["cycle"][name].tolist()
    record = {
        "schema": SCHEMA,
        "software": {"evlab": __version__, "python": platform.python_version(),
                     "numpy": np.__version__, "scipy": scipy.__version__},
        "model": {"source_sha256": _source_digest(), "envelope_points": optimise.ENVELOPE_POINTS, "map_grid": optimise.MAP_GRID,
                  "maximum_flux_ratio": optimise.FLUX_LIMIT, "insulation_margin_K": optimise.T_LIMIT_MARGIN_K},
        "units": {"t": "s", "v": "m/s", "boost": "V", "wh_per_km": "Wh/km",
                  "t_0_50": "s", "t_winding_max": "K", "i_cycle_max": "A"},
        "settings": asdict(result.settings), "problem": problem,
        "complete": len(result.points) == result.settings.samples,
        "baseline": _record(result.baseline), "points": [_record(e) for e in result.points],
    }
    data = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)
    destination = Path(path)
    with tempfile.NamedTemporaryFile(dir=destination.parent, mode="w", encoding="utf-8", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_text(data + "\n", encoding="utf-8")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def load_sweep_inputs(path: str | Path) -> tuple[optimise.Problem, sweep.SweepSettings]:
    """Read the recorded SI model inputs for a new run on the installed model version."""
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        raise ValueError("unsupported design sweep file version")
    try:
        pb = record["problem"]
        loss = dict(pb["loss_settings"])
        if loss.get("inverter_params") is not None:
            loss["inverter_params"] = inverter.InverterParams(**loss["inverter_params"])
        cycle = dict(pb["cycle"])
        for name in ("t", "v"):
            cycle[name] = np.asarray(cycle[name], dtype=float)
        problem = optimise.Problem(
            MotorParams(**pb["motor"]), drive.DriveSettings(**pb["drive"]), losses.LossSettings(**loss),
            vehicle.Vehicle(**pb["vehicle"]), vehicle.Cycle(**cycle), thermal.ThermalParams(**pb["thermal"]),
            insulation_class=pb["insulation_class"], n_thermal_cycles=pb["n_thermal_cycles"],
        )
        return problem, sweep.SweepSettings(**record["settings"])
    except (KeyError, TypeError) as exc:
        raise ValueError(f"invalid design sweep inputs: {exc}") from exc
