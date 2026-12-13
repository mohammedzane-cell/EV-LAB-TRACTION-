"""A visitor's introduction to electric traction with original schematic illustrations."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QButtonGroup, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QScrollArea, QVBoxLayout, QWidget)

from evlab.gui import theme
from evlab.gui.widgets import card


@dataclass(frozen=True)
class Exhibit:
    title: str
    body: str
    captions: tuple[str, str, str]
    symbols: tuple[str, str, str]
    question: str
    choices: tuple[str, str]
    correct: int
    explanation: str
    lab: str
    action: str


EXHIBITS = (
    Exhibit("Bien avant la prise de recharge",
            "En 1859, Gaston Planté réalise un accumulateur au plomb rechargeable. En 1899, "
            "la voiture électrique La Jamais Contente dépasse 100 km/h à Achères. Le record "
            "montre que la vitesse est possible. L’autonomie pose une autre question.",
            ("1859   ·   Accumulateur", "1899   ·   Record de vitesse", "Aujourd’hui   ·   Autonomie"),
            ("battery", "record", "distance"),
            "Le record indique-t-il la distance que le véhicule peut parcourir sur une charge ?",
            ("Oui, grâce à la vitesse maximale", "Il faut aussi connaître l’énergie et la consommation"),
            1, "Une vitesse de pointe décrit un instant. La distance sur une charge dépend de "
               "l’énergie utilisable et des wattheures consommés par kilomètre.",
            "vehicule", "Étudier la consommation sur un trajet"),
    Exhibit("Du courant continu au couple",
            "La batterie alimente un bus continu. L’onduleur commande les tensions des trois "
            "phases du stator. Leur champ tournant induit des courants dans le rotor du moteur "
            "asynchrone. Le couple à l’arbre passe ensuite par le réducteur vers les roues.",
            ("Batterie   ·   courant continu", "Onduleur   ·   trois phases", "Moteur   ·   couple"),
            ("battery", "waves", "motor"),
            "Quel composant règle la fréquence des tensions appliquées au stator ?",
            ("L’onduleur", "Le réducteur"), 0,
            "L’onduleur impose la fréquence électrique. Le réducteur relie mécaniquement "
            "la vitesse de l’arbre moteur à celle des roues.",
            "rendement", "Examiner l’onduleur et les pertes"),
    Exhibit("Un bus urbain entre deux arrêts",
            "Un autobus urbain redémarre et ralentit souvent. En freinage régénératif, les roues "
            "entraînent le moteur. Une partie de l’énergie cinétique peut traverser l’onduleur et "
            "recharger la batterie. Les pertes et les limites de charge réduisent cette récupération.",
            ("Arrêt   ·   redémarrage", "Ligne   ·   déplacement", "Freinage   ·   récupération"),
            ("bus", "distance", "battery"),
            "Une batterie déjà à sa limite de charge peut-elle accepter tout le freinage électrique ?",
            ("Oui, tant que les roues tournent", "La récupération est limitée"), 1,
            "Si le pack refuse la puissance de charge, les freins mécaniques doivent assurer "
            "le complément. Le bilan du cycle détaille l’énergie acceptée et l’énergie refusée.",
            "vehicule", "Comparer freinage et énergie récupérée"),
)


class ExhibitStrip(QWidget):
    """Illustrated sequence. Its labels and accessibility text carry the same meaning."""

    def __init__(self) -> None:
        super().__init__()
        self.exhibit = EXHIBITS[0]
        self.setMinimumHeight(134)

    @staticmethod
    def _draw_symbol(p: QPainter, symbol: str) -> None:
        if symbol == "battery":
            p.drawRoundedRect(QRectF(-32, -15, 60, 30), 4, 4)
            p.drawRect(QRectF(28, -6, 5, 12))
            for x in (-25, -14, -3, 8, 19):
                p.drawLine(x, -9, x, 9)
        elif symbol == "waves":
            for phase in range(3):
                points = [QPointF(x, 13 * sin(x / 10 + phase * 2 * pi / 3)) for x in range(-33, 34)]
                p.drawPolyline(points)
        elif symbol == "motor":
            for radius in (26, 17, 6):
                p.drawEllipse(QPointF(0, 0), radius, radius)
            for slot in range(12):
                a = 2 * pi * slot / 12
                p.drawLine(QPointF(20 * cos(a), 20 * sin(a)), QPointF(25 * cos(a), 25 * sin(a)))
        elif symbol == "distance":
            p.drawLine(-33, 12, 33, -12)
            for x, y in ((-28, 10), (0, 0), (28, -10)):
                p.drawEllipse(QPointF(x, y), 4, 4)
        else:
            if symbol == "record":
                p.drawEllipse(QRectF(-36, -13, 72, 19))
                p.drawLine(-18, 8, 24, 8)
            else:
                p.drawRoundedRect(QRectF(-36, -19, 72, 27), 4, 4)
                for x in (-27, -14, -1, 12):
                    p.drawRect(QRectF(x, -14, 10, 9))
            for x in (-22, 22):
                p.drawEllipse(QPointF(x, 10), 7, 7)

    def paintEvent(self, event) -> None:  # noqa: N802
        pal = theme.palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal["accent_soft"]))
        p.drawRoundedRect(QRectF(self.rect()), 9, 9)
        width = self.width() / 3
        for index, (label, symbol) in enumerate(zip(self.exhibit.captions, self.exhibit.symbols)):
            x = width * (index + 0.5)
            if index < 2:
                p.setPen(QPen(QColor(pal["primary"]), 1, Qt.PenStyle.DotLine))
                p.drawLine(QPointF(x + 46, 50), QPointF(x + width - 46, 50))
            p.save()
            p.translate(x, 50)
            p.setPen(QPen(QColor(pal["primary"]), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.BrushStyle.NoBrush)
            self._draw_symbol(p, symbol)
            p.restore()
            p.setPen(QColor(pal["text"]))
            p.drawText(QRectF(width * index + 4, 84, width - 8, 44),
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, label)
        p.end()


class DiscoveryTour(QDialog):
    """Three self-contained stops, answer feedback and navigation to the engineering workspaces."""

    open_tab = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("EV-LAB · Parcours découverte")
        self.resize(820, 580)
        self.answers: dict[int, int] = {}
        self.index = 0
        layout = QVBoxLayout(self)
        self.station_group = QButtonGroup(self)
        nav = QHBoxLayout()
        for i, text in enumerate(("Origines", "Traction", "En service")):
            button = QPushButton(text)
            button.setCheckable(True)
            self.station_group.addButton(button, i)
            nav.addWidget(button)
        self.station_group.idClicked.connect(self.show_station)
        layout.addLayout(nav)

        content = QWidget()
        content.setObjectName("workspace")
        column = QVBoxLayout(content)
        column.setContentsMargins(12, 12, 12, 12)
        column.setSpacing(12)
        self.title = QLabel()
        self.title.setWordWrap(True)
        font = QFont(self.title.font())
        font.setPointSize(21)
        font.setWeight(QFont.Weight.DemiBold)
        self.title.setFont(font)
        column.addWidget(self.title)
        self.body = QLabel()
        self.body.setWordWrap(True)
        column.addWidget(self.body)
        self.strip = ExhibitStrip()
        column.addWidget(self.strip)
        panel, inner, _ = card("À vous de choisir")
        self.question = QLabel()
        self.question.setWordWrap(True)
        inner.addWidget(self.question)
        self.choices = QButtonGroup(self)
        for i in range(2):
            choice = QPushButton()
            choice.setCheckable(True)
            self.choices.addButton(choice, i)
            inner.addWidget(choice)
        self.choices.idClicked.connect(self.answer)
        self.feedback = QLabel()
        self.feedback.setWordWrap(True)
        inner.addWidget(self.feedback)
        column.addWidget(panel)
        column.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        content.setAutoFillBackground(False)
        scroll.viewport().setAutoFillBackground(False)
        layout.addWidget(scroll)
        footer = QHBoxLayout()
        self.launch = QPushButton()
        self.launch.clicked.connect(self.open_lab)
        footer.addWidget(self.launch)
        footer.addStretch()
        self.next = QPushButton()
        self.next.setProperty("role", "primary")
        self.next.clicked.connect(self.advance)
        footer.addWidget(self.next)
        layout.addLayout(footer)
        self.show_station(0)

    def show_station(self, index: int) -> None:
        self.index = index
        page = EXHIBITS[index]
        self.station_group.button(index).setChecked(True)
        self.title.setText(page.title)
        self.body.setText(page.body)
        self.strip.exhibit = page
        self.strip.setAccessibleName(" → ".join(page.captions))
        self.strip.update()
        self.question.setText(page.question)
        self.choices.setExclusive(False)
        for i, text in enumerate(page.choices):
            button = self.choices.button(i)
            button.setText(text)
            button.setChecked(self.answers.get(index) == i)
        self.choices.setExclusive(True)
        self.feedback.setVisible(index in self.answers)
        if index in self.answers:
            self.answer(self.answers[index])
        self.next.setText("Étape suivante" if index + 1 < len(EXHIBITS) else "Revenir au cours")
        self.launch.setText(page.action)

    def answer(self, answer: int) -> None:
        self.answers[self.index] = answer
        page = EXHIBITS[self.index]
        prefix = "Exact. " if answer == page.correct else "À reconsidérer. "
        self.feedback.setText(prefix + page.explanation)
        self.feedback.show()

    def advance(self) -> None:
        if self.index + 1 < len(EXHIBITS):
            self.show_station(self.index + 1)
        else:
            self.close()

    def open_lab(self) -> None:
        self.close()
        self.open_tab.emit(EXHIBITS[self.index].lab)
