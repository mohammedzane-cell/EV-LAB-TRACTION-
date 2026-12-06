"""Two steady-state operating points of the session motor for the course slip experiments."""

from __future__ import annotations

import math

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QIODevice, QSaveFile, QSignalBlocker, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from evlab.core import circuit
from evlab.core.session import Session
from evlab.gui import theme
from evlab.gui.widgets import french_spin
from evlab.io.cours import format_value, slip_experiment_json

# Two editable slips in percent per procedure. These are experiment inputs.
PROCEDURES = (
    ("Du synchronisme au démarrage", 0.0, 100.0,
     "Pourquoi y a-t-il du courant au synchronisme et du couple à vitesse nulle ?"),
    ("Recherche du couple maximal", 5.0, 25.0,
     "Déplacez B jusqu'au sommet accessible. Comment évoluent les pertes cuivre rotor ?"),
    ("Passage en génératrice", 5.0, -5.0,
     "Le couple et la puissance électrique changent-ils de signe au même glissement ?"),
)

READINGS = (
    ("Vitesse (tr/min)", "omega_mech", 30.0 / math.pi),
    ("Couple électromagnétique (N·m)", "torque", 1.0),
    ("Courant de ligne efficace (A)", "i1", 1.0),
    ("Puissance électrique absorbée (W)", "p_in", 1.0),
    ("Pertes cuivre stator (W)", "p_cu1", 1.0),
    ("Pertes fer (W)", "p_fe", 1.0),
    ("Pertes cuivre rotor (W)", "p_cu2", 1.0),
    ("Puissance mécanique interne (W)", "p_mech", 1.0),
)


class SlipLab(QDialog):
    """Modeless course experiment, evaluated at the rated sinusoidal supply of the session motor."""

    def __init__(self, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session = session
        self.setWindowTitle("EV-LAB · Atelier de glissement")
        self.resize(900, 480)
        root = QVBoxLayout(self)
        self.procedure = QComboBox()
        self.procedure.addItems([p[0] for p in PROCEDURES])
        fields = QFormLayout()
        fields.addRow("&Expérience", self.procedure)
        self.supply = QLabel()
        self.supply.setTextFormat(Qt.TextFormat.PlainText)
        self.supply.setWordWrap(True)
        fields.addRow("Alimentation nominale", self.supply)
        root.addLayout(fields)
        self.prompt = QLabel()
        self.prompt.setWordWrap(True)
        root.addWidget(self.prompt)
        controls = QHBoxLayout()
        self.slips = []
        for label in ("&A · glissement", "&B · glissement"):
            spin = french_spin(-20.0, 100.0, 2, "%", 0.0)
            spin.setSingleStep(0.5)
            caption = QLabel(label)
            caption.setBuddy(spin)
            controls.addWidget(caption)
            controls.addWidget(spin)
            spin.valueChanged.connect(self.refresh_points)
            self.slips.append(spin)
        controls.addStretch()
        root.addLayout(controls)
        body = QHBoxLayout()
        self.table = QTableWidget(len(READINGS), 2)
        self.table.setAccessibleName("Comparaison des deux points de fonctionnement")
        self.table.setHorizontalHeaderLabels(["A", "B"])
        self.table.setVerticalHeaderLabels([name for name, _, _ in READINGS])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for row in range(len(READINGS)):
            for column in range(2):
                value = QTableWidgetItem()
                value.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, value)
        body.addWidget(self.table, 1)
        self.plot = pg.PlotWidget(title="Couple en régime établi")
        self.plot.setLabel("bottom", "Glissement", units="%")
        self.plot.setLabel("left", "Couple", units="N·m")
        self.plot.showGrid(x=True, y=True, alpha=0.2)
        self.plot.addLegend(offset=(10, 10))
        self.curve = self.plot.plot(pen=theme.pen("blue"))
        self.markers = [
            self.plot.plot(name=label, pen=None, symbol=symbol, symbolSize=size, symbolBrush=theme.color(color))
            for label, symbol, size, color in (("A", "o", 12, "green"), ("B", "t", 9, "orange"))
        ]
        self.slips[0].setToolTip("Point A · cercle sur la courbe")
        self.slips[1].setToolTip("Point B · triangle sur la courbe")
        theme.style_plot(self.plot)
        body.addWidget(self.plot, 1)
        root.addLayout(body, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Fermer")
        self.btn_export = QPushButton("Exporter les deux points en JSON…")
        buttons.addButton(self.btn_export, QDialogButtonBox.ButtonRole.ActionRole)
        self.btn_export.clicked.connect(self.choose_export)
        buttons.rejected.connect(self.close)
        root.addWidget(buttons)
        self.procedure.currentIndexChanged.connect(self.set_procedure)
        self.set_procedure(0)

    def set_procedure(self, index: int) -> None:
        _, a, b, prompt = PROCEDURES[index]
        self.prompt.setText(prompt)
        for spin, value in zip(self.slips, (a, b)):
            with QSignalBlocker(spin):
                spin.setValue(value)
        self.refresh_points()

    def refresh_motor(self) -> None:
        motor = self.session.motor
        label = motor.source + (" (démo)" if motor.is_demo else "")
        self.supply.setText(f"{label} · {format_value(motor.v_phase, None)} V efficaces par phase · "
                            f"{format_value(motor.f_rated, None)} Hz")
        slip = np.linspace(-0.2, 1.0, 601)
        self.curve.setData(100 * slip, circuit.torque(motor, slip))
        self.refresh_points()

    def refresh_points(self) -> None:
        self.calculated_motor = self.session.motor
        self.points = [circuit.operating_point(self.calculated_motor, spin.value() / 100.0) for spin in self.slips]
        for column, point in enumerate(self.points):
            self.markers[column].setData([100 * point.slip], [point.torque])
            for row, (_name, field, display_scale) in enumerate(READINGS):
                self.table.item(row, column).setText(format_value(getattr(point, field) * display_scale, "5"))

    def choose_export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Exporter l'expérience", "glissement.json", "JSON (*.json)")
        if path:
            try:
                self.save_points(path)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Export impossible", str(exc))

    def save_points(self, path: str) -> None:
        data = slip_experiment_json(self.calculated_motor, self.points).encode("utf-8")
        output = QSaveFile(path)
        if not output.open(QIODevice.OpenModeFlag.WriteOnly):
            raise OSError(output.errorString())
        if output.write(data) != len(data):
            output.cancelWriting()
            raise OSError(output.errorString())
        if not output.commit():
            raise OSError(output.errorString())
