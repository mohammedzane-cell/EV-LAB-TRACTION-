"""Two steady-state operating points of the session motor for the course slip experiments."""

from __future__ import annotations

import math

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QIODevice, QSaveFile, QSignalBlocker, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from evlab.core import circuit
from evlab.core.session import Session
from evlab.gui import theme
from evlab.gui.widgets import card, french_spin
from evlab.io.cours import format_value, slip_experiment_json, terminal_flow

# Two editable slips in percent per procedure. These are experiment inputs.
PROCEDURES = (
    ("Du synchronisme au démarrage", 0.0, 100.0,
     "Pourquoi y a-t-il du courant au synchronisme et du couple à vitesse nulle ?"),
    ("Recherche du couple maximal", 5.0, 25.0,
     "Déplacez B jusqu'au sommet accessible. Comment évoluent les pertes cuivre rotor ?"),
    ("Passage en génératrice", 5.0, -5.0,
     "Le couple et la puissance électrique changent-ils de signe au même glissement ?"),
)

FLOW_CHALLENGE = "Freiner et restituer de l'énergie"
DIRECTIONS = {
    "absorbed": "La machine absorbe de la puissance",
    "returned": "La machine restitue de la puissance",
    "balanced": "La puissance active est nulle",
}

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
        self.procedure.addItem(FLOW_CHALLENGE, "terminal_flow")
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
        self.challenge, challenge_body, _ = card("Prédire le sens de la puissance active au point B")
        choice = QHBoxLayout()
        self.prediction = QComboBox()
        self.prediction.setAccessibleName("Prédiction pour le point B")
        self.prediction.addItem("Choisir une prédiction…")
        for key, text in DIRECTIONS.items():
            self.prediction.addItem(text, key)
        self.verify = QPushButton("Vérifier au point B")
        self.verify.setProperty("role", "primary")
        self.verify.clicked.connect(self.reveal_flow)
        self.prediction.currentIndexChanged.connect(
            lambda index: self.verify.setEnabled(index > 0 and self.prediction.isEnabled()))
        choice.addWidget(self.prediction, 1)
        choice.addWidget(self.verify)
        challenge_body.addLayout(choice)
        self.observation = QLabel()
        self.observation.setWordWrap(True)
        self.observation.setTextFormat(Qt.TextFormat.PlainText)
        challenge_body.addWidget(self.observation)
        self.reflection = QLineEdit()
        self.reflection.setPlaceholderText("Votre explication · reliez le couple, les pertes et la puissance aux bornes.")
        self.reflection.setAccessibleName("Votre explication")
        challenge_body.addWidget(self.reflection)
        root.addWidget(self.challenge)
        self.answer = None
        self.evidence_key = None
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
        guided = self.procedure.currentData() == "terminal_flow"
        self.challenge.setVisible(guided)
        if guided:
            a, b = -5.0, -0.5
            prompt = ("Le rotor dépasse le synchronisme. Prévoyez le sens de la puissance aux bornes "
                      "de la machine, puis testez une autre valeur de B.")
        else:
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
        key = (self.session.motor, self.procedure.currentIndex(), *(s.value() for s in self.slips))
        if key != self.evidence_key:
            self.evidence_key = key
            self.answer = None
            self.prediction.setEnabled(True)
            self.prediction.setCurrentIndex(0)
            self.verify.setEnabled(False)
            self.reflection.clear()
            self.reflection.hide()
            self.observation.setText("Pensez au signe du couple et aux pertes du circuit avant d’afficher les résultats.")
            show_readings = self.procedure.currentData() != "terminal_flow"
            self.table.setVisible(show_readings)
            self.plot.setVisible(show_readings)
            self.btn_export.setEnabled(show_readings)
        self.calculated_motor = self.session.motor
        self.points = [circuit.operating_point(self.calculated_motor, spin.value() / 100.0) for spin in self.slips]
        for column, point in enumerate(self.points):
            self.markers[column].setData([100 * point.slip], [point.torque])
            for row, (_name, field, display_scale) in enumerate(READINGS):
                self.table.item(row, column).setText(format_value(getattr(point, field) * display_scale, "5"))

    def reveal_flow(self) -> None:
        prediction = self.prediction.currentData()
        if self.procedure.currentData() != "terminal_flow" or prediction not in DIRECTIONS:
            return
        b = self.points[1]
        observed = terminal_flow(b.p_in)
        self.answer = {"question": "terminal_active_power_direction_at_B", "prediction": prediction,
                       "observed": observed, "agrees": prediction == observed}
        outcome = "Prédiction confirmée." if prediction == observed else "Le calcul donne un autre résultat."
        self.observation.setText(
            f"{outcome} {DIRECTIONS[observed]}. En B, le couple vaut {format_value(b.torque, '4')} N·m "
            f"et la puissance mécanique interne {format_value(b.p_mech, '5')} W. "
            f"En ajoutant les pertes cuivre stator ({format_value(b.p_cu1, '4')} W), "
            f"cuivre rotor ({format_value(b.p_cu2, '4')} W) et fer ({format_value(b.p_fe, '4')} W), "
            f"on retrouve la puissance électrique absorbée de {format_value(b.p_in, '5')} W.")
        self.prediction.setEnabled(False)
        self.verify.setEnabled(False)
        self.table.show()
        self.plot.show()
        self.reflection.show()
        self.btn_export.setEnabled(True)

    def choose_export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Exporter l'expérience", "glissement.json", "JSON (*.json)")
        if path:
            try:
                self.save_points(path)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "Export impossible", str(exc))

    def save_points(self, path: str) -> None:
        record = None
        if self.procedure.currentData() == "terminal_flow":
            if self.answer is None:
                raise ValueError("Vérifiez la prédiction avant d'exporter l'expérience.")
            record = {**self.answer, "learner_explanation": self.reflection.text().strip()}
        data = slip_experiment_json(self.calculated_motor, self.points, record).encode("utf-8")
        output = QSaveFile(path)
        if not output.open(QIODevice.OpenModeFlag.WriteOnly):
            raise OSError(output.errorString())
        if output.write(data) != len(data):
            output.cancelWriting()
            raise OSError(output.errorString())
        if not output.commit():
            raise OSError(output.errorString())
