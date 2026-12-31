"""Non-modal machine inspector. A draft stays private until explicitly published."""
from dataclasses import asdict, replace
import json
from pathlib import Path

from PySide6 import QtWidgets as Q
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen

from evlab.core.session import MotorParams
from evlab.gui import theme

PARTS = {
    "r1": ("R₁", "Résistance statorique", "Les pertes Joule dépendent du courant traversant R₁ et de la température."),
    "x_leak": ("Xσ", "Réactance de fuite totale", "À la fréquence nominale, Xσ = 2πf Lσ. Cette réactance limite le courant au démarrage."),
    "r2p": ("R′₂ / g", "Résistance rotorique ramenée au stator", "Saisir R′₂. Le calcul tient compte du glissement g dans la branche rotorique."),
    "r_fe": ("Rf", "Résistance des pertes fer", "La tension aux bornes de cette branche fixe les pertes fer du modèle linéaire."),
    "x_m": ("Xm", "Réactance magnétisante", "Xm = 2πf Lm. La branche absorbe le courant nécessaire pour établir le flux."),
}


class Circuit(Q.QWidget):
    def __init__(self, select):
        super().__init__()
        self.layout_name = "tp3"
        self.setMinimumSize(362, 156)
        self.group = Q.QButtonGroup(self)
        self.components = {}
        for key, (symbol, name, note) in PARTS.items():
            button = Q.QPushButton(symbol, self)
            button.setCheckable(True)
            button.setAccessibleName(name)
            button.setToolTip(note)
            self.group.addButton(button)
            self.components[key] = button
            button.clicked.connect(lambda _, k=key: select(k))

    def position(self):
        w, h = self.width(), self.height()
        self.xs = [int(w*f) for f in (.15, .36, .56, .77, .94)]
        a, b, c, d, e = self.xs
        self.centers = [(a if self.layout_name == "tp3" else c, 28),
                        (d, 28), (e-22, h//2), (b if self.layout_name == "tp3" else a, h//2),
                        (c if self.layout_name == "tp3" else b, h//2)]
        for btn, (x, y) in zip(self.components.values(), self.centers):
            btn.setGeometry(x-35, y-17, 70, 34)
        self.update()

    def resizeEvent(self, event):
        self.position()

    def paintEvent(self, event):
        with QPainter(self) as pen:
            pen.setPen(QPen(QColor(theme.color("primary")), 2))
            end = self.centers[2][0]
            for y in (28, self.height()-20):
                pen.drawLine(6, y, end, y)
                pen.drawEllipse(2, y-3, 6, 6)
            for x, _ in self.centers[2:]:
                pen.drawLine(x, 28, x, self.height()-20)


class MachinePanel(Q.QDockWidget):
    def __init__(self, shell):
        super().__init__("Schéma équivalent par phase", shell)
        self.shell = shell
        self.setAllowedAreas(Qt.DockWidgetArea.NoDockWidgetArea)
        self.setFloating(True)
        self.setObjectName("machineInspector")
        surface = Q.QWidget()
        self.setWidget(surface)
        column = Q.QVBoxLayout(surface)
        self.origin = Q.QLabel()
        self.origin.setWordWrap(True)
        self.origin.setTextFormat(Qt.TextFormat.PlainText)
        column.addWidget(self.origin)
        self.circuit = Circuit(self.select)
        column.addWidget(self.circuit)
        self.field = Q.QLineEdit()
        self.field.setAccessibleName("Valeur de la résistance ou réactance en ohms")
        self.field.textEdited.connect(self.edit)
        self.title = Q.QLabel()
        self.title.setBuddy(self.field)
        self.title.setWordWrap(True)
        column.addWidget(self.title)
        column.addWidget(self.field)
        self.note = Q.QLabel()
        self.note.setWordWrap(True)
        column.addWidget(self.note)
        self.message = Q.QLabel()
        self.message.setWordWrap(True)
        column.addWidget(self.message)
        bar = Q.QHBoxLayout()
        for title, callback in (("Machine active", self.reset), ("Ouvrir…", self.load), ("Enregistrer sous…", self.save)):
            btn = Q.QPushButton(title)
            btn.clicked.connect(callback)
            bar.addWidget(btn)
        column.addLayout(bar)
        self.publish = Q.QPushButton("Appliquer à la machine active")
        self.publish.setProperty("role", "primary")
        self.publish.clicked.connect(self.apply)
        column.addWidget(self.publish)
        self.key = "r1"
        self.reset()

    def reset(self):
        self.set_motor(self.shell.session.motor)

    def set_motor(self, motor):
        self.valid = True
        for b in self.circuit.components.values():
            b.setEnabled(True)
        self.draft = motor
        self.base = self.shell.session.motor
        self.circuit.layout_name = motor.layout
        self.circuit.position()
        self.origin.setText(f"{motor.source} · {motor.v_phase:g} V · {motor.f_rated:g} Hz · {2*motor.pole_pairs} pôles")
        self.message.setText("Copie locale · sélectionnez un composant pour le régler.")
        self.circuit.components[self.key].click()
        self.publish.setEnabled(self.draft != self.base)

    def select(self, key):
        self.key = key
        symbol, name, note = PARTS[key]
        self.title.setText(f"{name} [Ω]")
        self.note.setText(note)
        self.field.setText(str(getattr(self.draft, key)).replace(".", ","))
        self.field.setAccessibleDescription(note)

    def edit(self, text):
        try:
            value = float(text.replace(",", "."))
            if value > 1e9 or (self.key != "r1" and value < 1e-9):
                raise ValueError
            self.draft = replace(self.draft, **{self.key: value}, source="Réglage local")
        except ValueError:
            self.message.setText("Valeur invalide. Saisissez une résistance ou une réactance positive en Ω. R₁ peut être nulle.")
            valid = False
        else:
            valid = True
            self.message.setText("Paramètres modifiés · les résultats de session restent inchangés.")
        for b in self.circuit.components.values():
            b.setEnabled(valid)
        self.publish.setEnabled(valid)
        self.valid = valid

    def apply(self):
        if self.shell.session.motor != self.base:
            self.message.setText("La machine active a changé. Enregistrez votre copie ou rechargez la machine active.")
            return
        self.shell.session.set_motor(self.draft)
        self.shell._on_motor_published(self.draft)
        self.base = self.draft
        self.publish.setEnabled(False)
        self.message.setText("Machine active mise à jour. Les études locales gardent leur propre copie.")

    def save(self):
        if not getattr(self, "valid", True):
            return
        path, _ = Q.QFileDialog.getSaveFileName(self, "Nouvelle configuration", "machine.json", "Machine (*.json)")
        if path:
            try:
                Path(path).write_text(json.dumps(asdict(self.draft), ensure_ascii=False, indent=2), encoding="utf-8")
                self.message.setText("Configuration enregistrée.")
            except OSError as exc:
                self.message.setText(f"Écriture impossible · {exc}")

    def load(self):
        path, _ = Q.QFileDialog.getOpenFileName(self, "Lire une copie locale", "", "Machine (*.json)")
        if path:
            try:
                motor = MotorParams(**json.loads(Path(path).read_text(encoding="utf-8")))
                if not isinstance(motor.source, str) or type(motor.is_demo) is not bool:
                    raise ValueError("métadonnées invalides")
                self.set_motor(motor)
            except (ValueError, TypeError, OSError, OverflowError) as exc:
                self.message.setText(f"Configuration illisible · {exc}")
