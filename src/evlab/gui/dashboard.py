"""Session overview. Engineering values come from the shared motor and completed cycle results."""

from __future__ import annotations

import math

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from evlab.core import circuit
from evlab.core.battery import PackParams
from evlab.core.session import MotorParams
from evlab.core.vehicle import Vehicle
from evlab.gui import glyphs, theme
from evlab.gui.format import fr
from evlab.gui.widgets import ElidedLabel, KpiTile, card, muted, section_header
from evlab.io.paths import data_dir


class ScenePreview(QWidget):
    """Static capture from the repository's illustrated traction scene."""

    def __init__(self) -> None:
        super().__init__()
        self.image = QPixmap(str(data_dir() / "previews" / "traction.png"))
        self.setMinimumHeight(88)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.setAccessibleName("Aperçu de la chaîne de traction du laboratoire 3D")
        self.setToolTip("Capture du laboratoire 3D · configuration de démonstration")
        self.setVisible(not self.image.isNull())

    def paintEvent(self, event) -> None:
        size = self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        target = self.rect()
        target.setSize(size)
        target.moveCenter(self.rect().center())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(target, self.image)


class Dashboard(QScrollArea):
    """Read-only overview of the live configuration and the five latest completed cycle summaries."""

    quick = Signal(str)
    open_workspace = Signal(int)
    open_studio = Signal(str)
    history_limit = 5

    def __init__(self) -> None:
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        content.setObjectName("workspace")
        self.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(18, 14, 18, 16)
        layout.setSpacing(10)

        mast = QHBoxLayout()
        identity = QVBoxLayout()
        identity.setSpacing(0)
        identity.addWidget(section_header("Session d’étude"))
        self.session_title = ElidedLabel()
        self.session_title.setObjectName("sessionTitle")
        self.session_title.setTextFormat(Qt.TextFormat.PlainText)
        identity.addWidget(self.session_title)
        mast.addLayout(identity, 1)
        self.resume = QPushButton("Reprendre")
        self.resume.clicked.connect(lambda: self.quick.emit(self.resume.property("route")))
        mast.addWidget(self.resume)
        self.favorites = QComboBox()
        self.favorites.setPlaceholderText("Favoris")
        self.favorites.setAccessibleName("Destinations favorites")
        self.favorites.activated.connect(lambda i: self.quick.emit(self.favorites.itemData(i)))
        mast.addWidget(self.favorites)
        self.course_button = self._link("Ouvrir le cours", 7)
        mast.addWidget(self.course_button)
        layout.addLayout(mast)

        routes = QHBoxLayout()
        self.routes = {}
        for key, title, tip in (
            (1, "Enveloppe", "Limites de couple et puissance du moteur actif"),
            (2, "Rendement", "Carte et bilan des pertes au point choisi"),
            ("pwm", "Onduleur MLI", "Examiner les états de commutation d’une période"),
            ("foc", "Studio FOC", "Lancer un échelon de charge ou reprendre votre essai"),
            (5, "Bobinage", "Étudier le pas, la FMM et les harmoniques"),
            ("fem", "Studio FEMM", "Inspecter la coupe et les archives d’entrefer")):
            if isinstance(key, int):
                button = self._link(title, key)
            else:
                button = QPushButton(title)
                button.clicked.connect(lambda _=False, k=key: self.open_studio.emit(k))
            button.setObjectName("route")
            button.setToolTip(tip)
            button.setAccessibleName(title)
            self.routes[key] = button
            routes.addWidget(button, 1)
        journeys = QHBoxLayout()
        for key, title in (("circle", "Diagramme du cercle"), ("start", "Démarrage"),
                           ("tp3", "TP3 virtuel"), ("gap", "Champ magnétique")):
            b = QPushButton(title)
            b.clicked.connect(lambda _, k=key: self.quick.emit(k))
            if key == "circle":
                b.setProperty("role", "primary")
            journeys.addWidget(b)
        layout.addLayout(journeys)
        layout.addLayout(routes)
        equipment = QHBoxLayout()
        equipment.setSpacing(12)
        rig, rl, head = card("Plateforme de traction")
        self.rig_button = self._link("Explorer en 3D", 8)
        head.addWidget(self.rig_button)
        self.preview = ScenePreview()
        rl.addWidget(self.preview, 1)
        if not self.preview.image.isNull():
            rl.addWidget(muted(QLabel("Vue du laboratoire 3D · géométrie illustrative")))
        self.vehicle_name = ElidedLabel()
        self.vehicle_name.setTextFormat(Qt.TextFormat.PlainText)
        self.gear = QLabel()
        self.pack = QLabel()
        instruments = QWidget()
        instruments.setObjectName("instrumentStrip")
        grid = QGridLayout(instruments)
        grid.setContentsMargins(10, 7, 10, 8)
        grid.setVerticalSpacing(2)
        for column, (title, readout) in enumerate((("Véhicule", self.vehicle_name),
                                                   ("Réduction", self.gear),
                                                   ("Pack démo", self.pack))):
            grid.addWidget(section_header(title), 0, column)
            grid.addWidget(readout, 1, column)
        grid.setColumnStretch(0, 1)
        rl.addWidget(instruments)
        equipment.addWidget(rig, 6)

        machine, ml, _ = card("Caractéristique du moteur")
        self.motor_name = muted(ElidedLabel())
        self.motor_name.setTextFormat(Qt.TextFormat.PlainText)
        ml.addWidget(self.motor_name)
        self.plot = pg.PlotWidget()
        self.plot.setMinimumHeight(125)
        self.plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self.plot.setLabel("left", "Couple", units="N·m")
        self.plot.setLabel("bottom", "Vitesse du rotor", units="tr/min")
        self.plot.getAxis("bottom").enableAutoSIPrefix(False)
        self.plot.showGrid(x=True, y=True, alpha=0.22)
        self.curve = self.plot.plot()
        self.marker = self.plot.plot(pen=None, symbol="o", symbolSize=9)
        self.plot.setAccessibleName("Couple électromagnétique à tension et fréquence nominales")
        ml.addWidget(self.plot, 1)
        locator = QHBoxLayout()
        self.point = QComboBox()
        self.point.setAccessibleName("Point de fonctionnement sur la courbe moteur")
        self.point.addItems(["Couple maximal", "Démarrage", "Synchronisme"])
        self.point.currentIndexChanged.connect(self._update_marker)
        self.point_readout = ElidedLabel()
        self.point_readout.setObjectName("instrumentValue")
        locator.addWidget(self.point)
        locator.addWidget(self.point_readout, 1)
        ml.addLayout(locator)
        self.machine_button = self._link("Identifier le moteur", 0)
        ml.addWidget(self.machine_button, 0, Qt.AlignmentFlag.AlignLeft)
        equipment.addWidget(machine, 5)
        layout.addLayout(equipment, 1)

        history, hl, head = card("Essais de la session")
        self.history = QComboBox()
        self.history.setAccessibleName("Cycles simulés, du plus récent au plus ancien")
        self.history.setPlaceholderText("Aucun cycle simulé")
        self.history.setMinimumContentsLength(18)
        self.history.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.history.setToolTip("Les cinq derniers cycles simulés depuis le lancement")
        self.history.hide()
        self.history.currentIndexChanged.connect(self._selected_run)
        head.addWidget(self.history)
        self.status = muted(QLabel("Ouvrez le banc véhicule pour simuler un cycle."))
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        hl.addWidget(self.status)
        self.foc_summary = ElidedLabel()
        self.foc_summary.hide()
        hl.addWidget(self.foc_summary)
        self.direct = ElidedLabel()
        self.direct.hide()
        hl.addWidget(self.direct)
        self.metrics = QWidget()
        row = QHBoxLayout(self.metrics)
        row.setContentsMargins(0, 0, 0, 0)
        self.distance = KpiTile("Distance du cycle", "km")
        self.consumption = KpiTile("Demande nette du cycle", "Wh/km")
        self.outside = KpiTile("Hors enveloppe", "intervalles")
        for tile in (self.distance, self.consumption, self.outside):
            row.addWidget(tile, 1)
        hl.addWidget(self.metrics)
        self.metrics.hide()
        foot = QHBoxLayout()
        self.run_context = muted(ElidedLabel())
        self.run_context.setTextFormat(Qt.TextFormat.PlainText)
        foot.addWidget(self.run_context, 1)
        self.vehicle_button = self._link("Ouvrir le banc véhicule", 3)
        self.vehicle_button.setProperty("role", "primary")
        foot.addWidget(self.vehicle_button)
        hl.addLayout(foot)
        layout.addWidget(history)
        self.motor: MotorParams | None = None
        self.run_count = 0
        self.restyle()

    def _link(self, label: str, index: int) -> QPushButton:
        button = QPushButton(label)
        button.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        button.clicked.connect(lambda: self.open_workspace.emit(index))
        return button

    def set_configuration(self, group: str, motor: MotorParams, veh: Vehicle, pack: PackParams) -> None:
        self.session_title.setText(group)
        self.motor = motor
        self._show_foc()
        demo = " · démo" if motor.is_demo else ""
        self.motor_name.setText(f"{motor.source}{demo} · {fr(motor.v_phase)} V par phase · "
                                f"{fr(motor.f_rated)} Hz · {motor.pole_pairs} paire(s) de pôles")
        slip = np.linspace(1.0, 0.0, 201)
        speed_rpm = circuit.mechanical_speed(motor, slip) * (60 / (2 * math.pi))
        self.curve.setData(speed_rpm, circuit.torque(motor, slip))
        self._update_marker()
        self.vehicle_name.setText(f"{veh.name} · {fr(veh.mass)} kg")
        self.gear.setText(f"G = {fr(veh.gear_ratio, 4)}")
        self.pack.setText(f"{pack.n_series}S{pack.n_parallel}P · {fr(pack.cell.capacity_ah)} Ah / cellule")

    def record_forward(self, result):
        self.direct.setText(f"Essai direct · {fr(result.drive.summary.distance_m/1000)} km parcourus · "
                            f"écart RMS {fr(result.speed_error_rms*3.6)} km/h · "
                            f"{fr(result.battery.energy_wh('p_terminal'))} Wh aux bornes du pack")
        self.direct.show()
        self.status.setText("Dynamique directe terminée · historique des cycles imposés séparé.")

    def invalidate_forward(self):
        if not self.direct.isHidden():
            self.direct.hide()
            self.status.setText("Paramètres modifiés · relancez l’essai direct.")

    def record_foc(self, result):
        self.foc_motor = result.settings.machine.motor
        self.foc_text = (f"FOC · {self.foc_motor.source} · {fr(result.data['rpm'][-1], 5)} tr/min en fin d’essai"
                         f" · {fr(result.data['returned_J'][-1], 5)} J restitués à la source idéale")
        self._show_foc()

    def _show_foc(self):
        if hasattr(self, "foc_motor"):
            prefix = "Moteur antérieur · " if self.foc_motor != self.motor else ""
            self.foc_summary.setText(prefix + self.foc_text)
            self.foc_summary.show()

    def _update_marker(self) -> None:
        if self.motor is None:
            return
        # The displayed motoring branch spans standstill to synchronism. A
        # breakdown slip above unity puts its highest accessible torque at start.
        slips = (min(1.0, float(circuit.breakdown_slip(self.motor))), 1.0, 0.0)
        slip = slips[self.point.currentIndex()]
        speed = circuit.mechanical_speed(self.motor, slip) * 60 / (2 * math.pi)
        torque = circuit.torque(self.motor, slip)
        self.marker.setData([speed], [torque])
        self.point_readout.setText(f"{fr(torque, 4)} N·m · {fr(speed, 4)} tr/min")

    def set_busy(self, busy: bool) -> None:
        if busy:
            self.status.setText("Simulation du cycle en cours…")

    def record_run(self, result: tuple) -> None:
        _, res, cycle, _, veh = result
        self.run_count += 1
        name = cycle.name
        if cycle.is_demo and "démo" not in name.casefold():
            name += " (démo)"
        context = f"{veh.name} · {fr(veh.mass)} kg · G = {fr(veh.gear_ratio, 4)}"
        if self.history.count() == self.history_limit:
            self.history.removeItem(self.history_limit - 1)
        self.history.insertItem(0, f"Essai {self.run_count} · {name}", (res.summary, context))
        self.history.show()
        self.metrics.show()
        self.history.setCurrentIndex(0)
        self.status.setText("Simulation du cycle terminée.")
        self._selected_run(0)

    def _selected_run(self, index: int) -> None:
        if index < 0:
            return
        summary, context = self.history.itemData(index)
        self.distance.set_value(fr(summary.distance_m / 1000))
        self.consumption.set_value(fr(summary.wh_per_km))
        self.outside.set_value(str(summary.n_outside))
        self.run_context.setText(context)

    def restyle(self) -> None:
        for key, button in self.routes.items():
            icon = glyphs.WORKSPACE_GLYPHS[key] if isinstance(key, int) else key
            button.setIcon(glyphs.icon(icon, theme.color("primary"), 18))
        theme.style_plot(self.plot)
        self.curve.setPen(theme.pen("primary", 2.4))
        self.marker.setSymbolPen(theme.pen("plot_bg", 1.5))
        self.marker.setSymbolBrush(theme.color("copper"))
