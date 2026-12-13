"""Forward vehicle test instrument. All displayed measurements are solver outputs."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDoubleSpinBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from evlab.gui import theme
from evlab.gui.format import fr, fr_fixed
from evlab.gui.widgets import KpiTile, card, chip, muted
from evlab.io.forward_export import write_report

if TYPE_CHECKING:
    from evlab.core.forward import ForwardResult


LIMIT_LABELS = {
    "motor_thermal": "Courant moteur réduit ou coupé par protection thermique",
    "pack_thermal": "Plage de courant réduite par la température du pack",
    "motor": "Enveloppe du moteur atteinte",
    "battery": "Courant, puissance ou SOC du pack limitant",
    "voltage": "Tension disponible insuffisante",
    "friction": "Frein mécanique sollicité",
    "auxiliary": "Demande auxiliaire partiellement fournie",
}


class ForwardPanel(QWidget):
    """Inspect any integration interval or jump to a change in active constraints."""

    inspect_requested = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self.result: ForwardResult | None = None
        self.events = np.array([], dtype=int)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        metrics = QHBoxLayout()
        self.distance = KpiTile("Distance parcourue", "km")
        self.error = KpiTile("Écart quadratique de vitesse", "km/h")
        self.energy = KpiTile("Énergie nette aux bornes", "Wh")
        for tile in (self.distance, self.error, self.energy):
            metrics.addWidget(tile, 1)
        layout.addLayout(metrics)
        chart, body, head = card("Réponse du véhicule")
        self.provenance = chip("pack démo")
        self.provenance.setToolTip("Cellules NMC de démonstration (A34)")
        self.thermal = QCheckBox("Protection thermique du pack")
        self.thermal.setToolTip("Modèle illustratif à un nœud, ambiance 25 °C, réduction entre 40 et 55 °C.")
        self.initial_temperature = QDoubleSpinBox()
        self.initial_temperature.setRange(-10., 70.)
        self.initial_temperature.setValue(25.)
        self.initial_temperature.setSuffix(" °C")
        self.initial_temperature.setAccessibleName("Température initiale du pack")
        self.initial_temperature.setToolTip("Température initiale du pack, ambiance fixée à 25 °C")
        self.initial_temperature.hide()
        self.thermal.toggled.connect(self.initial_temperature.setVisible)
        head.addWidget(self.thermal)
        head.addWidget(self.initial_temperature)
        head.addWidget(self.provenance)
        self.status = muted(QLabel())
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        body.addWidget(self.status)
        self.plot = pg.PlotWidget()
        self.plot.setLabel("left", "Vitesse (km/h)")
        self.plot.setLabel("bottom", "Temps (s)")
        self.plot.showGrid(x=True, y=True, alpha=0.22)
        self.plot.addLegend()
        self.target_curve = self.plot.plot(pen=theme.pen("orange", 1.6, True), name="consigne")
        self.actual_curve = self.plot.plot(pen=theme.pen("primary", 2.5), name="vitesse atteinte")
        self.cursor_line = pg.InfiniteLine(angle=90, movable=False, pen=theme.pen("muted", 1))
        self.plot.addItem(self.cursor_line, ignoreBounds=True)
        body.addWidget(self.plot, 1)

        row = QHBoxLayout()
        row.addWidget(QLabel("Intervalle"))
        self.cursor = QSlider(Qt.Orientation.Horizontal)
        self.cursor.setAccessibleName("Intervalle de simulation")
        self.cursor.valueChanged.connect(self._inspect)
        row.addWidget(self.cursor, 1)
        self.next_limit = QPushButton("Limite suivante")
        self.next_limit.setToolTip("Passer au prochain changement de contrainte active")
        self.next_limit.clicked.connect(self._next_event)
        row.addWidget(self.next_limit)
        body.addLayout(row)
        self.measurements = QLabel()
        self.measurements.setWordWrap(True)
        self.measurements.setTextFormat(Qt.TextFormat.PlainText)
        body.addWidget(self.measurements)
        self.causes = QLabel()
        self.causes.setWordWrap(True)
        self.causes.setTextFormat(Qt.TextFormat.PlainText)
        body.addWidget(self.causes)
        actions = QHBoxLayout()
        self.motor_heat = QCheckBox("Thermique moteur")
        self.motor_heat.setToolTip("Estimation cuivre à courant figé. Réduction dès 120 °C, coupure à 155 °C.")
        self.motor_start = QDoubleSpinBox()
        self.motor_start.setRange(-20, 200)
        self.motor_start.setValue(25)
        self.motor_start.setSuffix(" °C")
        self.motor_start.setAccessibleName("Température initiale commune du bobinage et du rotor")
        self.motor_start.hide()
        self.motor_heat.toggled.connect(self.motor_start.setVisible)
        actions.addWidget(self.motor_heat)
        actions.addWidget(self.motor_start)
        actions.addStretch()
        self.export = QPushButton("Exporter le résultat…")
        self.export.clicked.connect(self._choose_export)
        actions.addWidget(self.export)
        self.inspect = QPushButton("Voir cet intervalle en 3D")
        self.inspect.clicked.connect(lambda: self.inspect_requested.emit(self.cursor.value()))
        actions.addWidget(self.inspect)
        body.addLayout(actions)
        layout.addWidget(chart, 1)
        self.clear("Le modèle calcule la vitesse atteinte à partir des efforts disponibles. Lancez un essai.")

    def clear(self, message: str) -> None:
        self.result = None
        self.events = np.array([], dtype=int)
        for tile in (self.distance, self.error, self.energy):
            tile.set_value("—")
        for w in (self.cursor, self.next_limit, self.export, self.inspect):
            w.setEnabled(False)
        self.cursor_line.hide()
        self.target_curve.setData([], [])
        self.actual_curve.setData([], [])
        self.measurements.clear()
        self.causes.clear()
        self.status.setText(message)

    def display(self, result: ForwardResult, source: str) -> None:
        self.result = result
        self.distance.set_value(fr(result.drive.summary.distance_m / 1000))
        self.error.set_value(fr(result.speed_error_rms * 3.6))
        self.energy.set_value(fr(result.battery.energy_wh("p_terminal")))
        self.target_curve.setData(result.requested.t, result.requested.v * 3.6)
        self.actual_curve.setData(result.achieved.t, result.achieved.v * 3.6)
        self.plot.enableAutoRange()
        flags = np.column_stack(list(result.limits.values()))
        changed = np.r_[True, np.any(flags[1:] != flags[:-1], axis=1)]
        self.events = np.flatnonzero(changed & flags.any(axis=1))
        self.cursor.setRange(0, result.drive.t.size - 1)
        self.next_limit.setEnabled(bool(self.events.size))
        for w in (self.cursor, self.export, self.inspect):
            w.setEnabled(True)
        self.cursor_line.show()
        self.cursor.setValue(0)
        self._inspect(0)
        self.status.setText(source)

    def _next_event(self) -> None:
        if self.events.size:
            next_index = np.searchsorted(self.events, self.cursor.value(), side="right")
            self.cursor.setValue(int(self.events[next_index % self.events.size]))

    def _inspect(self, k: int) -> None:
        result = self.result
        if result is None:
            return
        t = result.achieved.t
        self.cursor_line.setValue(t[k + 1])
        self.measurements.setText(
            f"{fr(t[k], 5)} → {fr(t[k + 1], 5)} s   ·   Fin du pas : "
            f"{fr(result.achieved.v[k+1] * 3.6)} km/h atteints / {fr(result.requested.v[k+1] * 3.6)} demandés"
            f"   ·   SOC {fr_fixed(100 * result.battery.soc[k+1], 1)} %\n"
            f"Sur le pas : {fr(result.drive.torque[k])} N·m à l’arbre   ·   "
            f"{fr(result.battery.v_terminal[k])} V   ·   {fr(result.battery.p_terminal[k] / 1000)} kW au pack"
            f"   ·   {fr(result.p_friction[k] / 1000)} kW au frein")
        if result.pack_temperature_c is not None:
            self.measurements.setText(self.measurements.text() + f" · Pack {fr(result.pack_temperature_c[k+1])} °C")
        if result.motor_temperature_c is not None:
            winding, rotor = result.motor_temperature_c[k+1]
            self.measurements.setText(self.measurements.text() +
                                      f"\nBobinage {winding:.2f} °C · Rotor {rotor:.2f} °C")
        labels = [LIMIT_LABELS.get(key, key) for key, flags in result.limits.items() if flags[k]]
        self.causes.setText(" · ".join(labels) if labels else "Aucune limite active sur cet intervalle.")
        theme.set_role(self.causes, "warning" if labels else "muted")

    def _choose_export(self) -> None:
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter le signal calculé", "dynamique_directe", "CSV (*.csv);;Excel (*.xlsx);;PDF (*.pdf)")
        if path:
            try:
                write_report(path, self.result)
            except (OSError, ValueError) as exc:
                self.status.setText(f"Échec de l’export : {exc}")
            else:
                self.status.setText(f"Signal exporté dans {path}")
