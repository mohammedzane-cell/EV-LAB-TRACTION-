"""Export the common time base of a constrained driving experiment in SI units."""

from __future__ import annotations

import csv
import os
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from evlab.core.forward import ForwardResult


def _columns(result: ForwardResult):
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
    if result.motor_temperature_c is not None:
        for i, name in enumerate(("winding", "rotor")):
            columns[f"{name}_start_degC"] = result.motor_temperature_c[:-1, i]
            columns[f"{name}_end_degC"] = result.motor_temperature_c[1:, i]
            columns[f"{name}_copper_W"] = result.motor_copper_w[:, i]
    if result.pack_temperature_c is not None:
        columns["pack_start_degC"] = result.pack_temperature_c[:-1]
        columns["pack_end_degC"] = result.pack_temperature_c[1:]
    for name, flags in sorted(result.limits.items()):
        columns[f"limit_{name}"] = flags.astype(int)
    return columns


def write_csv(path: str | Path, result: ForwardResult) -> None:
    _write(path, result, ".csv")


def write_report(path: str | Path, result: ForwardResult) -> None:
    _write(path, result, Path(path).suffix.lower())


def _write(path: str | Path, result: ForwardResult, extension: str) -> None:
    columns = _columns(result)
    destination = Path(path)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        if extension == ".csv":
            with temp.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(columns)
                writer.writerows(zip(*columns.values(), strict=True))
        elif extension == ".xlsx":
            from openpyxl import Workbook

            book = Workbook(write_only=True)
            sheet = book.create_sheet("Intervals SI")
            sheet.append(list(columns))
            for row in zip(*columns.values(), strict=True):
                sheet.append([value.item() for value in row])
            book.save(temp)
        elif extension == ".pdf":
            from reportlab.pdfgen.canvas import Canvas

            page = Canvas(str(temp))
            page.setTitle("EV-LAB | Forward dynamics")
            page.setFont("Helvetica-Bold", 18)
            page.drawString(48, 784, "EV-LAB | Forward dynamics")
            page.setFont("Helvetica", 12)
            lines = [
                result.requested.name,
                f"Simulated distance: {result.drive.summary.distance_m:.2f} m",
                f"RMS speed tracking error: {result.speed_error_rms:.3f} m/s",
                f"Final achieved / requested speed: {result.achieved.v[-1]:.3f} / {result.requested.v[-1]:.3f} m/s",
                f"Initial / final SOC: {result.battery.soc[0]:.5f} / {result.battery.soc[-1]:.5f}",
                "Active constraints (interval count, simultaneous limits possible)",
                *(f"{name}: {int(flags.sum())}" for name, flags in sorted(result.limits.items())),
                "Ideal tracking driver, quasi-static traction map and longitudinal dynamics.",
                "CSV and XLSX contain the interval channels used for this summary.",
            ]
            for index, line in enumerate(lines):
                page.drawString(48, 748 - index * 22, line)
            page.save()
        else:
            raise ValueError("Use .csv, .xlsx or .pdf")
        os.replace(temp, destination)
    finally:
        temp.unlink(missing_ok=True)
