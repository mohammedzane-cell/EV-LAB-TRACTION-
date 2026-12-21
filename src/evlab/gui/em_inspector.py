"""Electromagnetic inspection mode of Lab 3D. No traction playback clock."""
import math

import numpy as np
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtQuick import QSGRendererInterface
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton, QSlider,
                               QVBoxLayout, QWidget)

from evlab.gui import theme
from evlab.gui.em_geometry import machine, sample_band, field_surface
from evlab.gui.scene3d_bridge import SceneBridge
from evlab.gui.tab_lab3d import QML_FILE
from evlab.io import cage, femm_model as fm

GROUPS = {"stator": "Stator", "top": "Couche haute", "bottom": "Couche basse",
          "ends": "Têtes de bobine", "rotor": "Rotor", "bars": "Barres",
          "rings": "Anneaux", "shaft": "Arbre et paliers", "housing": "Carter"}
MECHANICS = {"ends", "rings", "shaft", "housing"}


def mesh_model(mesh):
    settings = mesh.metadata.get("settings")
    if not isinstance(settings, dict) or not {"case", "cage"} <= settings.keys():
        raise ValueError("Géométrie source absente · inspection 2D uniquement")
    case = fm._case_from(settings["case"])
    rotor = cage.Cage(**settings["cage"])
    g = case.geometry
    rotor.centres(g)
    if (case.winding.z, case.winding.poles) not in ((36, 4), (72, 8)) or rotor.bars > 120:
        raise ValueError("Configuration hors domaine 3D")
    if case.material != "linear" or not np.isclose(
            np.linalg.norm(mesh.nodes, axis=1).max(), g.r_outer, atol=.001, rtol=0):
        raise ValueError("Domaine incompatible avec le modèle de cage")
    return case, rotor


class Inspector(QWidget):
    component = Signal(str)
    sample = Signal(float)
    point = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.bridge = SceneBridge()
        self.view = QQuickWidget()
        self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.view.setMinimumSize(300, 240)
        self.view.rootContext().setContextProperty("bridge", self.bridge)
        self.bridge.setParent(self.view)
        self.on_theme_changed()
        self.view.setSource(QUrl.fromLocalFile(str(QML_FILE)))
        if self.view.errors():
            raise RuntimeError(self.view.errors()[0].toString())
        self.available = QSGRendererInterface.isApiRhiBased(self.view.quickWindow().rendererInterface().graphicsApi())
        self.bridge.picked.connect(self.component)
        self.bridge.locationPicked.connect(self.pick)
        self.key = self.surface_key = self.data = None
        self.states = dict.fromkeys(GROUPS, 0)
        self.states["housing"] = 2
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        layout.addLayout(row)

        def combo(items, action):
            control = QComboBox()
            control.addItems(items)
            row.addWidget(control)
            control.currentIndexChanged.connect(action)
            return control

        self.camera = combo(["Isométrie", "Face", "Profil", "Section"], self.preset)

        self.ortho = QCheckBox("Ortho")
        self.ortho.toggled.connect(lambda on: self.view.rootObject().setProperty("orthographic", on))
        row.addWidget(self.ortho)
        self.quality = combo(["Éco", "Normal", "Fin"], self.quality_changed)
        self.quality.setCurrentIndex(1)
        layout.addWidget(self.view, 1)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.group = combo(GROUPS.values(), self.group_changed)
        self.state = combo(["Visible", "Verre", "Masqué"], self.state_changed)
        self.copper = QCheckBox("Cuivre")
        self.copper.toggled.connect(lambda on: self.bridge.set_colour_mode("materials" if on else "phases"))
        row.addWidget(self.copper)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.opening = QSlider(Qt.Orientation.Horizontal)
        self.opening.setRange(0, 100)
        self.opening.setAccessibleName("Éclatement axial")
        self.opening.valueChanged.connect(lambda v: self.bridge.set_explode(v/100))
        self.cut = QSlider(Qt.Orientation.Horizontal)
        self.cut.setTracking(False)
        self.cut.setAccessibleName("Nombre de pas retirés du stator")
        self.cut.valueChanged.connect(self.refresh)
        self.cut_label = QLabel()
        self.cut_label.setMinimumWidth(74)
        self.opening_label = QLabel("Éclaté")
        for widget in (self.opening_label, self.opening, self.cut_label, self.cut):
            row.addWidget(widget)
        self.field_mode = combo(["Plan", "Extrusion 2D", "Géométrie"], self.refresh)
        self.fit = QPushButton("Recadrer")
        self.fit.setToolTip("Rétablir le cadrage de la caméra")
        self.fit.clicked.connect(self.reframe)
        row.addWidget(self.fit)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setProperty("role", "muted")
        layout.addWidget(self.note)
        self.view.setVisible(self.available)

    def on_theme_changed(self):
        self.bridge.set_theme({"background": theme.color("plot_bg"), "accent": theme.color("primary"),
                               "text": theme.color("text"), "card": theme.color("card"),
                               "border": theme.color("border"), "ground": theme.color("card")})

    def reframe(self):
        self.preset(self.camera.currentIndex())

    def preset(self, index):
        if index == 3:
            self.ortho.setChecked(True)
            self.opening.setValue(0)
            self.cut.setValue(0)
        self.visibility()
        self.bridge.request_camera(("iso", "front", "side", "front")[index])

    def quality_changed(self, index):
        self.bridge.set_quality(("low", "medium", "high")[index])
        self.refresh()

    def group_changed(self, index):
        self.state.setCurrentIndex(self.states[list(GROUPS)[index]])

    def state_changed(self, index):
        self.states[list(GROUPS)[self.group.currentIndex()]] = index
        self.visibility()

    def visibility(self):
        if not self.data:
            return
        field = self.data[2] != 0
        section = field or self.camera.currentIndex() == 3
        visible, ghost = {}, {}
        for group, state in self.states.items():
            hide = (section and group in MECHANICS) or (self.data[2] == 2 and self.field_mode.currentIndex() == 1)
            visible[group] = not hide and state != 2
            ghost[group] = state == 1
        self.bridge.set_inspection_visibility(visible, ghost)
        for slider in (self.cut, self.opening):
            slider.setEnabled(not section)

    def present(self, case, rotor, mode=0, source=None, artist=None, edges=False):
        self.bridge.mark()
        self.half = case.geometry.stack/2
        if not self.data or self.data[3] is not source:
            self.surface_key = None
        self.data = case, rotor, mode, source, artist, edges
        if not self.available:
            self.note.setText("Rendu 3D indisponible · la coupe et les sondes 2D restent actives.")
        else:
            self.refresh()

    def parts(self, *key):
        return machine(*key)

    def refresh(self):
        if not self.data or not self.available:
            return
        case, rotor, mode, source, artist, edges = self.data
        g, w = case.geometry, case.winding
        self.half = g.stack/2
        self.cut.blockSignals(True)
        self.cut.setRange(0, w.z//2)
        self.cut.blockSignals(False)
        cut = self.cut.value() if not mode and self.camera.currentIndex() != 3 else 0
        self.cut_label.setText(f"Coupe {360*cut/w.z:g}°")
        self.field_mode.setVisible(mode == 2)
        self.bridge.set_explode(self.opening.value()/100 if not mode else 0)
        self.opening.setVisible(not mode)
        self.cut.setVisible(not mode)
        self.cut_label.setVisible(not mode)
        self.opening_label.setVisible(not mode)
        dense = mode == 2 and len(source.elements) > 100000
        detail = self.quality.currentIndex() != 0 and not dense
        key = case, rotor, cut, detail
        if self.key != key:
            parts = self.parts(*key)
            radius = math.hypot(g.r_outer*1.14, self.half+.32*g.r_outer)
            self.bridge.set_parts("studio", parts, {}, (0., 0., 0.), radius*.0012)
            self.key = key
            self.preset(self.camera.currentIndex())
        self.visibility()
        if not mode:
            self.bridge.mark()
            self.bridge.highlight("")
        title = f"Z {w.z}   /   {w.poles} pôles    ·    L {g.stack:g} mm    ·    {case.material}"
        if dense:
            title += " · mécanique allégée"
        if mode == 0 or (mode == 2 and self.field_mode.currentIndex() == 2):
            self.surface_key = self.surface = None
            self.bridge.set_overlay()
            detail = "Cotes FEMM · têtes, anneaux, mécanique et feuilletage illustratifs."
        else:
            extrude = mode == 2 and self.field_mode.currentIndex() == 1
            surface_key = id(source), extrude
            if self.surface_key != surface_key:
                self.surface = (sample_band(source, g) if mode == 1 else
                                field_surface(source, self.half if extrude else self.half+.015, extrude))
                self.surface_key = surface_key
            vertices, ids, wire = self.surface
            rgba = artist.to_rgba(artist.get_array())
            # Unlit, no tonemapping. Preserve the Matplotlib palette at the framebuffer.
            rgba[rgba[:, 3] == 0] = [.35, .35, .35, 1.]
            self.bridge.set_overlay(vertices, rgba[ids], wire if edges else None)
            lo, hi = artist.get_clim()
            detail = ("Bᵣ · échantillons au rayon médian seul · largeur symbolique" if mode == 1 else
                      ("Extrusion 2D · champ constant selon z, hors têtes" if extrude else "Plan 2D · valeurs par élément"))
            detail += f"   [{lo:.4g} … {hi:.4g}] · {artist.colorbar.ax.get_ylabel() if mode == 2 else 'T'}"
        if mode == 2 and self.field_mode.currentIndex() == 2:
            self.bridge.mark()
        self.note.setText(title+"\n"+detail)

    def pick(self, x, y):
        if self.data[2] == 1:
            self.sample.emit(math.atan2(y, x))
        elif self.data[2] == 2:
            self.point.emit(x, y)
