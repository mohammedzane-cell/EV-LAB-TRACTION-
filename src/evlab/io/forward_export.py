"""Export the common time base of a constrained driving experiment in SI units."""

from __future__ import annotations

import csv
import os
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from evlab.core.forward import ForwardResult


def write_csv(path: str | Path, result: ForwardResult) -> None:
    """Write one row per integration interval, including both boundary speeds and SOC."""
    cycle, target = result.achieved, result.requested
    pack, drive = result.battery, result.drive
    columns = {
        "start_s": cycle.t[:-1], "end_s": cycle.t[1:],
        "target_start_m_s": target.v[:-1], "target_end_m_s": target.v[1:],
        "speed_start_m_s": cycle.v[:-1], "speed_end_m_s": cycle.v[1:],
        "soc_start": pack.soc[:-1], "soc_end": pack.soc[1:],
        "motor_speed_rad_s": drive.omega, "shaft_torque_Nm": drive.torque,
        "shaft_W": drive.p_shaft, "terminal_W": pack.p_terminal,
        "terminal_V": pack.v_terminal, "current_A": pack.current,
        "pack_heat_W": pack.p_loss, "friction_brake_W": result.p_friction,
        "auxiliary_W": result.p_auxiliary, "inverter_loss_W": result.p_inverter,
    }
    for name, flags in sorted(result.limits.items()):
        columns[f"limit_{name}"] = flags.astype(int)
    destination = Path(path)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with temp.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(columns)
            writer.writerows(zip(*columns.values(), strict=True))
        os.replace(temp, destination)
    finally:
        temp.unlink(missing_ok=True)
