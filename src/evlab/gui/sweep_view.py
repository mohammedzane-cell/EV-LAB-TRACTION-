"""Model-backed response curves and sample diagnostics for a one-factor experiment."""

from __future__ import annotations

import math

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from evlab.core import sweep, thermal
from evlab.gui import theme
from evlab.gui.format import fr
from evlab.io.notes import R1_ZERO_NOTE, demo_labels
from evlab.io.research import save_sweep

# The numerical record uses native units. Axis and table titles identify every displayed conversion.
METRICS = (("wh_per_km", "Consommation (Wh/km)"), ("t_0_50", "0–50 km/h (s)"),
           ("t_winding_max", "T max bobinage (K)"), ("min_margin", "Marge couple"),
           ("i_cycle_max", "Courant max (A)"), ("flux_max", "E/f max (× En/fn)"))


class SweepView(QDialog):
    def __init__(self, result: sweep.SweepResult, variable_label: str, scale: float, parent=None):
        super().__init__(parent)
        self.result = result
        self.variable_label = variable_label
        self.scale = scale
        self.setWindowTitle("Balayage paramétrique")
        self.resize(860, 610)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(self)
        pb = result.problem
        self.context = QLabel(f"{pb.cycle.name} · {pb.motor.source} · {len(result.points)}/{result.settings.samples} points")
        self.context.setWordWrap(True)
        layout.addWidget(self.context)
        demos = demo_labels(motor=pb.motor, drive_settings=pb.drive, loss_settings=pb.loss_settings,
                            thermal_params=pb.thermal, vehicle=pb.vehicle, cycle=pb.cycle)
        if thermal.stator_copper_missing(pb.motor):
            layout.addWidget(QLabel(R1_ZERO_NOTE))
        if demos:
            label = QLabel("Entrées démo : " + ", ".join(demos))
            label.setWordWrap(True)
            layout.addWidget(label)
        controls = QHBoxLayout()
        self.metric_combo = QComboBox()
        for key, label in METRICS:
            self.metric_combo.addItem(label, key)
        controls.addWidget(self.metric_combo)
        controls.addStretch()
        export = QPushButton("Exporter l’expérience (JSON)…")
        export.clicked.connect(self.export)
        controls.addWidget(export)
        layout.addLayout(controls)

        self.plot = pg.PlotWidget()
        self.plot.addLegend()
        self.plot.showGrid(x=True, y=True, alpha=0.20)
        self.plot.setLabel("bottom", variable_label)
        layout.addWidget(self.plot, 3)
        headers = [variable_label, METRICS[0][1], METRICS[1][1], "Admissible", "Diagnostic du modèle"]
        self.table = QTableWidget(len(result.points), len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        for row, e in enumerate(result.points):
            cells = (fr(self._x_value(e), 5), fr(e.wh_per_km, 5), fr(e.t_0_50, 5),
                     "oui" if e.feasible else "non", "—" if e.feasible else e.message)
            for col, value in enumerate(cells):
                self.table.setItem(row, col, QTableWidgetItem(value))
        layout.addWidget(self.table, 2)
        self.status = QLabel()
        layout.addWidget(self.status)
        self.metric_combo.currentIndexChanged.connect(self.draw)
        self.draw()

    def _x_value(self, e):
        return self.scale * getattr(e.design, self.result.settings.variable)

    def draw(self):
        self.plot.clear()
        key = self.metric_combo.currentData()
        self.plot.setLabel("left", self.metric_combo.currentText())
        for ok, symbol, label, color in ((True, "o", "Admissible", "green"), (False, "x", "Non admissible", "alert_fg")):
            pts = [e for e in self.result.points if e.feasible == ok and math.isfinite(getattr(e, key))]
            if pts:
                self.plot.plot([self._x_value(e) for e in pts], [getattr(e, key) for e in pts], pen=None,
                               symbol=symbol, symbolBrush=theme.color(color), symbolPen=theme.color(color), name=label)
        b = self.result.baseline
        if math.isfinite(getattr(b, key)):
            self.plot.plot([self._x_value(b)], [getattr(b, key)], pen=None, symbol="star", symbolSize=14,
                           symbolBrush=theme.color("orange"), name="Base")

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exporter l’expérience", "balayage.json", "JSON (*.json)")
        if path:
            try:
                save_sweep(path, self.result)
            except (OSError, ValueError) as exc:
                self.status.setText(f"Échec de l’export : {exc}")
            else:
                self.status.setText(f"Expérience enregistrée dans {path}")
