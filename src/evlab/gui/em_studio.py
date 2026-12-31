"""Electromagnetic inspection at physical cross-section coordinates (mm)."""
from __future__ import annotations

from dataclasses import replace
import json
import math
from pathlib import Path
import sys
import tempfile

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure
from matplotlib.patches import Circle
from matplotlib.tri import Triangulation
from PySide6.QtCore import Qt, QThreadPool, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QPushButton, QSpinBox, QSplitter, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from evlab.core import winding as wd
from evlab.gui import theme
from evlab.gui.widgets import french_spin, scroll_panel
from evlab.gui.workers import CoreWorker
from evlab.io import cage, femm_model as fm
from evlab.io.field_mesh import CHANNELS, REGIONS, FieldMesh


def winding_section(ax, case, rotor):
    """Draw the same slot vertices and bar centres used by the FEMM builder."""
    g = case.geometry
    layers = []
    colors = []
    palette = {"A": "#fa9857", "B": "#35cbd3", "C": "#858ced"}
    def disk(xy, radius, face, edge):
        ax.add_patch(Circle(xy, radius, facecolor=face, edgecolor=edge, lw=.7))

    disk((0, 0), g.r_outer, "#354958", "#93afbd")
    disk((0, 0), g.r_bore, "#72e3eb", "#72e3eb")
    disk((0, 0), g.r_rotor, "#1c303e", "#142631")
    for vertices, slot in zip(fm.slot_sections(case), wd.slot_table(case.winding)):
        p = np.array(vertices)
        layers.extend([p[[0, 1, 8, 9]], p[[2, 3, 6, 7]], p[[3, 4, 5, 6]]])
        colors.extend(["#72e3eb", palette[slot.top[0]], palette[slot.bottom[0]]])
    ax.add_collection(PolyCollection(layers, facecolors=colors, edgecolors="#102633", linewidths=.5))
    if rotor:
        for centre in rotor.centres(g):
            disk(centre, rotor.bar_radius, "#c9d6dd", "#94afbd")
    ax.text(0, 0, f"{case.winding.z}   /   {case.winding.poles}\nencoches   ·   pôles",
            color="#c2e5ee", ha="center", va="center", fontsize=10, linespacing=1.6)
    r = g.r_outer
    ax.annotate("", (-r, -r-6), (r, -r-6), arrowprops={"arrowstyle": "<->", "color": theme.color("muted")})
    ax.text(0, -r-15, f"Ø {2*r:g} mm   ·   g {g.gap:g} mm", ha="center", color=theme.color("text"))
    ax.set(xlim=(-r-18, r+18), ylim=(-r-22, r+10), aspect="equal")
    ax.set_axis_off()


def carter_reference(case):
    g = case.geometry
    kc = wd.carter_factor(g.slot_pitch(case.winding.z)*.001, g.slot_opening*.001, g.gap*.001)
    excitation = np.array(case.currents(0)) @ wd.fundamental_phasors(case.winding, case.turns_per_coil)
    return wd.gap_flux_density(abs(excitation), g.gap*.001, kc)


class Studio(QDialog):
    static_requested = Signal()

    def __init__(self, source):
        super().__init__(source)
        self.source = source
        self.setWindowTitle("EV-LAB   /   Studio électromagnétique")
        self.resize(1320, 818)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.reference = self.mesh = self.record = self.worker = None
        self.previous_point = None
        layout = QHBoxLayout(self)
        sidebar = QWidget()
        sidebar.setFixedWidth(306)
        self.parameters = scroll_panel(sidebar)
        layout.addWidget(self.parameters)
        left = QVBoxLayout(sidebar)
        self.heading = QLabel()
        left.addWidget(self.heading)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setMinimumHeight(120)
        left.addWidget(self.tree)
        self.editor = QWidget()
        inputs = QVBoxLayout(self.editor)
        inputs.setContentsMargins(0, 0, 0, 0)
        left.addWidget(self.editor)
        form = QFormLayout()
        inputs.addLayout(form)
        self.controls = {}
        w = source.winding
        self.compare_record = None
        self.inspector = None
        self.material = QComboBox()
        for i in range(source.combo_mat.count()):
            self.material.addItem(source.combo_mat.itemText(i), source.combo_mat.itemData(i))
        self.material.setCurrentIndex(source.combo_mat.currentIndex())
        self.material.currentIndexChanged.connect(self.schedule)
        form.addRow("Fer", self.material)
        g = source.base_geometry
        for key, title, lo, hi, value, unit in (
                ("r_outer", "Rayon externe", 40, 300, g.r_outer, "mm"),
                ("r_bore", "Alésage · r", 20, 250, g.r_bore, "mm"),
                ("stack", "Longueur active", 10, 500, g.stack, "mm"),
                ("slot_opening", "Ouverture", .2, 10, g.slot_opening, "mm"),
                ("lip", "Hauteur du bec", .5, 6, g.lip, "mm"),
                ("gap", "Entrefer", .05, 5, source.gap.value(), "mm"),
                ("slot_width", "Largeur", 2.51, 15, source.slot_width.value(), "mm"),
                ("slot_depth", "Profondeur", 1, 40, source.slot_depth.value(), "mm"),
                ("pitch", "Pas de bobine", 1, w.tau, source.pitch.value(), None),
                ("layers", "Couches d’air", 1, 20, source.mesh_layers.value(), None)):
            self.parameter(form, key, title, lo, hi, value, unit)
        self.enable_cage = QCheckBox("Cage harmonique · fer linéaire")
        inputs.addWidget(self.enable_cage)
        self.options = QWidget()
        extra = QFormLayout(self.options)
        extra.setContentsMargins(0, 0, 0, 0)
        for spec in (("bars", "Barres", 4, 120, 28, None), ("bar_radius", "Rayon", .2, 10, 3, "mm"),
                     ("bridge", "Pont", .1, 15, 1, "mm"), ("conductivity", "Conductivité", 1, 65, 34.45, "MS/m"),
                     ("ring_ratio", "R anneau / barre", 0, 5, 0, ""), ("start", "Glissement min.", .01, 50, .1, "Hz"),
                     ("stop", "Glissement max.", .1, 500, 64, "Hz")):
            self.parameter(extra, *spec)
        inputs.addWidget(self.options)
        self.transfer_button = self.action(inputs, "Transfert des paramètres FEMM", self.open_transfer)
        self.options.hide()
        self.enable_cage.toggled.connect(self.options.setVisible)
        self.enable_cage.toggled.connect(self.material.setDisabled)
        self.enable_cage.toggled.connect(self.cage_material)
        self.action(inputs, "Mémoriser la coupe A", self.pin)
        self.prediction = QComboBox()
        self.prediction.addItems(["Si g augmente, B₁…", "B₁ diminue", "B₁ augmente", "B₁ reste constant"])
        self.prediction.currentIndexChanged.connect(self.redraw)
        inputs.addWidget(self.prediction)
        self.apply_button = self.action(inputs, "Appliquer au calcul statique", self.apply_case)
        self.solve = self.action(inputs, "Balayage FEMM + maillage…", self.start)
        self.action(left, "Ouvrir sweep.json ou field.npz…", self.open_file)
        self.history = QComboBox()
        self.history.setPlaceholderText("Historique des fichiers")
        left.addWidget(self.history)
        self.history.activated.connect(lambda i: self.load(Path(self.history.itemData(i))))
        left.addStretch()
        main = QVBoxLayout()
        layout.addLayout(main, 1)
        top = QHBoxLayout()
        main.addLayout(top)
        self.action(top, "Panneau", lambda: self.parameters.setVisible(self.parameters.isHidden()))
        self.mode = QComboBox()
        self.mode.setAccessibleName("Étude électromagnétique")
        self.mode.addItems(["Conception", "Entrefer FEM", "Maillage", "Identification"])
        top.addWidget(self.mode)
        self.show_3d = QCheckBox("Labo 3D")
        import os
        if os.environ.get("EVLAB_SAFE_2D") == "1":
            self.show_3d.setEnabled(False)
            self.show_3d.setToolTip("Diagnostic 2D · relancez normalement pour activer la 3D")
        self.show_3d.toggled.connect(self.toggle_inspector)
        top.addWidget(self.show_3d)
        self.static_button = self.action(top, "Calcul statique", self.show_static)
        self.static_button.setToolTip("Ouvrir les réglages du solveur et les cartes d’induction enregistrées")
        self.recordings = QComboBox()
        self.recordings.setAccessibleName("Archives FEMM")
        for path in fm.cached_runs():
            self.recordings.addItem(path.name, path)
        self.recordings.setMaximumWidth(172)
        self.recordings.activated.connect(self.open_record)
        self.frame = QSpinBox()
        self.frame.setPrefix("Image ")
        self.scale = french_spin(0., 1e6, 4, "", 0.)
        self.scale.setSpecialValueText("Échelle auto")
        self.scale.setToolTip("Limite absolue de la gamme de couleurs, dans les unités affichées")
        self.scale.editingFinished.connect(self.redraw)
        self.channel = QComboBox()
        self.channel.addItems(CHANNELS.keys())
        self.part = QComboBox()
        self.part.addItems(["Module", "Réel", "Imaginaire", "Phase", "Instantané"])
        self.angle = QSpinBox()
        self.angle.setRange(0, 359)
        self.angle.setSuffix("° él.")
        self.angle.valueChanged.connect(self.update_angle)
        self.angle.setToolTip("Re[X exp(jθ)] · angle électrique, rotor bloqué")
        self.motion = QTimer(self, interval=320)
        self.motion.timeout.connect(self.advance_phase)
        self.play = QCheckBox("Cycle él.")
        self.play.toggled.connect(lambda on: self.motion.start() if on else self.motion.stop())
        options = QHBoxLayout()
        main.addLayout(options)
        self.probe_index = QSpinBox()
        self.probe_index.setPrefix("Point ")
        self.probe_index.setAccessibleName("Indice de l’échantillon circulaire")
        self.probe_index.setMinimum(1)
        self.probe_index.setWrapping(True)
        self.probe_index.valueChanged.connect(self.move_probe)
        for control in (self.recordings, self.frame, self.probe_index):
            options.addWidget(control)
        self.baseline = self.action(options, "Comparer…", self.compare)
        options.addWidget(self.angle)
        options.addWidget(self.play)
        self.line = QCheckBox("Sonde linéaire")
        self.line.setToolTip("Cliquez sur deux éléments pour échantillonner le segment.")
        options.addWidget(self.line)
        self.line.toggled.connect(self.redraw)
        self.vectors = QCheckBox("Vecteurs B")
        self.vectors.setToolTip("Partie réelle des composantes Bx et By, au plus 500 flèches.")
        self.vectors.toggled.connect(self.redraw)
        options.addWidget(self.vectors)
        top.addWidget(self.scale)
        options.addStretch()
        self.edges = QCheckBox("Triangles")
        for control in (self.channel, self.part, self.edges):
            top.addWidget(control)
        top.addStretch()
        self.action(top, "PNG…", self.export)
        self.fullscreen = self.action(top, "Plein écran", self.toggle_fullscreen)
        self.figure = Figure(layout="constrained", dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self.toolbar.setStyleSheet("QToolBar { background: "+theme.color("plot_bg")+"; color: "+theme.color("text")+"; }")
        main.addWidget(self.toolbar)
        self.split = QSplitter()
        self.split.addWidget(self.canvas)
        self.split.setChildrenCollapsible(False)
        main.addWidget(self.split, 1)
        self.status = QLabel()
        self.probe = QLabel()
        self.probe.setObjectName("studioReadout")
        for label in (self.status, self.probe):
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            main.addWidget(label)
        self.timer = QTimer(self, singleShot=True, interval=100)
        self.timer.timeout.connect(self.redraw)
        for spin in self.controls.values():
            spin.valueChanged.connect(self.schedule)
        self.enable_cage.toggled.connect(self.schedule)
        self.mode.currentIndexChanged.connect(self.redraw)
        self.frame.valueChanged.connect(self.redraw)
        self.channel.currentIndexChanged.connect(self.redraw)
        self.part.currentIndexChanged.connect(self.redraw)
        self.edges.toggled.connect(self.redraw)
        self.canvas.mpl_connect("button_press_event", self.inspect)
        self.tree.itemClicked.connect(lambda item, column: self.select(item))
        self.tree.itemActivated.connect(lambda item, column: self.select(item))
        self.tree.setAccessibleName("Composants et ordres harmoniques")
        self.redraw()

    def toggle_inspector(self, enabled):
        if enabled and self.width() < 1220:
            self.parameters.hide()
        elif not enabled:
            self.parameters.show()
        self.redraw()

    def show_static(self):
        self.play.setChecked(False)
        if self.isWindow():
            self.reject()
        else:
            self.static_requested.emit()

    def move_probe(self, index):
        if self.record and self.ax and self.mode.currentIndex() == 1:
            self.sample(self.record.frames[self.frame.value()-1].theta[index-1])

    def on_theme_changed(self):
        self.toolbar.setStyleSheet("QToolBar { background: "+theme.color("plot_bg")+"; color: "+theme.color("text")+"; }")
        if self.inspector:
            self.inspector.on_theme_changed()
        self.redraw()

    def toggle_fullscreen(self):
        view = self.window()
        if view is self:
            self.showNormal() if self.isFullScreen() else self.showFullScreen()
        else:
            view.toggle_focus()

    def parameter(self, form, key, title, lo, hi, value, unit):
        if unit is None:
            spin = QSpinBox()
            spin.setRange(lo, hi)
            spin.setValue(value)
        else:
            spin = french_spin(lo, hi, 2, unit, value)
        spin.setAccessibleName(title)
        form.addRow(title, spin)
        self.controls[key] = spin

    def action(self, layout, text, callback):
        button = QPushButton(text)
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def open_transfer(self):
        from evlab.gui.transfer import Transfer

        try:
            case, rotor = self.design()
            if self.source.motor is None or rotor is None:
                raise ValueError("Sélectionner un moteur et activer la cage harmonique avant le transfert.")
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        dialog = Transfer(self, case, rotor)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.show()
        return dialog

    def cage_material(self, enabled):
        if enabled:
            self.static_material = self.material.currentIndex()
        self.material.setCurrentIndex(self.material.findData("linear") if enabled else self.static_material)

    def schedule(self):
        self.mode.setCurrentIndex(0)
        self.apply_button.setEnabled(False)
        self.solve.setEnabled(False)
        self.timer.start()

    def design(self):
        v = {key: spin.value() for key, spin in self.controls.items()}
        geometry = fm.StatorGeometry(**{key: v[key] for key in fm.StatorGeometry.__dataclass_fields__})
        case = self.source.case(geometry)
        case = replace(case, material=self.material.currentData(), winding=replace(case.winding, y=v["pitch"]), gap_layers=v["layers"])
        rotor = None
        if self.enable_cage.isChecked():
            case = replace(case, material="linear")
            rotor = cage.Cage(**{key: v[key] for key in cage.Cage.__dataclass_fields__})
            rotor.centres(geometry)
            if v["start"] >= v["stop"]:
                raise ValueError("La fréquence maximale doit dépasser la fréquence minimale.")
        return case, rotor

    def pin(self):
        try:
            self.reference = self.design()
            self.mode.setCurrentIndex(0)
            self.redraw()
        except ValueError as exc:
            self.status.setText(str(exc))

    def apply_case(self):
        case, _ = self.design()
        self.source.base_geometry = case.geometry
        self.source.combo_mat.setCurrentIndex(self.material.currentIndex())
        self.source.gap.setValue(case.geometry.gap)
        self.source.slot_depth.setValue(case.geometry.slot_depth)
        self.source.slot_width.setValue(case.geometry.slot_width)
        self.source.mesh_layers.setValue(case.gap_layers)
        self.source.pitch.setValue(case.winding.y)
        if self.isWindow():
            self.accept()
        else:
            self.static_requested.emit()

    def set_source_result(self, result):
        if result.frames:
            self.record = result
            self.recordings.setCurrentIndex(-1)
            self.recordings.setPlaceholderText("Résultat courant")
            self.mode.setCurrentIndex(1)

    def compare(self):
        self.compare_record = None if self.compare_record else self.record
        self.baseline.setText("Libérer A" if self.compare_record else "Comparer…")
        self.redraw()

    def open_record(self):
        try:
            self.record = fm.load_cache(self.recordings.currentData())
            self.mode.setCurrentIndex(1)
            self.redraw()
        except (TypeError, ValueError) as exc:
            self.record = None
            self.figure.clear()
            if self.inspector:
                self.inspector.hide()
            self.canvas.draw_idle()
            self.status.setText(str(exc))

    def advance_phase(self):
        if self.mode.currentIndex() == 1:
            self.frame.setValue(self.frame.value() % self.frame.maximum()+1)
        else:
            self.angle.setValue((self.angle.value()+15) % 360)

    def update_angle(self):
        if self.mode.currentIndex() != 2 or self.mesh is None or self.ax is None:
            return
        self.field = self.mesh.component(self.channel.currentText(), "Instantané", self.angle.value())
        self.artist.set_array(self.field)
        if self.arrows is not None:
            b = (self.mesh.values[::self.stride, 1:3]*np.exp(1j*np.deg2rad(self.angle.value()))).real
            self.arrows.set_UVC(*b.T)
        if self.inspector and self.show_3d.isChecked() and not self.inspector.isHidden():
            self.inspector.refresh()
        if self.previous_point:
            if self.line.isChecked() and len(self.marker.get_xdata()) == 2:
                self.previous_point = (self.marker.get_xdata()[0], self.marker.get_ydata()[0])
                self.mesh_point(self.marker.get_xdata()[1], self.marker.get_ydata()[1])
            else:
                self.previous_point, point = None, self.previous_point
                self.mesh_point(*point)
        self.canvas.draw_idle()

    def sync_scene(self, mode):
        if not self.show_3d.isChecked() or mode == 3 or self.ax is None:
            if self.inspector:
                self.inspector.hide()
            return
        try:
            from evlab.gui.em_inspector import Inspector, mesh_model
            if self.inspector is None:
                self.inspector = Inspector()
                self.split.addWidget(self.inspector)
                self.split.setSizes([460, 540])
                self.inspector.component.connect(self.from_scene)
                self.inspector.sample.connect(self.sample)
                self.inspector.point.connect(self.mesh_point)
            self.inspector.show()
            if mode == 0:
                self.inspector.present(*self.current)
            elif mode == 1:
                self.inspector.present(self.record.case, None, mode,
                                       self.record.frames[self.frame.value()-1], self.ring)
                self.move_probe(self.probe_index.value())
            else:
                self.inspector.present(*mesh_model(self.mesh), mode, self.mesh, self.artist, self.edges.isChecked())
        except (ValueError, TypeError, KeyError, AttributeError, RuntimeError, ImportError) as exc:
            if self.inspector:
                self.inspector.hide()
            import logging
            logging.getLogger(__name__).exception("Échec de l’inspecteur 3D")
            self.status.setText(self.status.text()+f"\n3D indisponible · {exc}")

    def from_scene(self, key):
        if self.mode.currentIndex() != 0 or not self.ax:
            return
        group, _, number = key.partition("_")
        if group in ("bar", "top", "bottom"):
            item = self.tree.topLevelItem(int(group == "bar")).child(int(number))
            self.select(item, group)
        elif key:
            case, rotor = self.current
            g = case.geometry
            self.highlight.set_data([], [])
            if key in ("rotor", "sheets_rotor", "stator", "sheets_stator"):
                rotor_selected = key.endswith("rotor")
                r = g.r_rotor if rotor_selected else g.r_outer
                self.highlight.set_data([0 if rotor_selected else -(g.r_outer+g.r_bore+g.lip+g.slot_depth)/2], [0])
                self.probe.setText(f"{'Rotor' if rotor_selected else 'Stator'} · {case.material} · Ø {2*r:g} mm · L {g.stack:g} mm")
            else:
                self.probe.setText(f"{key} · mécanique illustrative hors du domaine FEMM 2D")
            self.canvas.draw_idle()

    def redraw(self):
        self.timer.stop()
        self.figure.clear()
        self.toolbar.update()
        self.previous_point = None
        self.probe.clear()
        mode = self.mode.currentIndex()
        self.editor.setVisible(mode == 0)
        self.static_button.setVisible(mode in (0, 1))
        self.static_button.setEnabled(not self.worker)
        self.fullscreen.setVisible(self.isWindow())
        self.heading.setText(("<b>MODÈLE   /   Coupe transversale</b>", "<b>HARMONIQUES   /   Bᵣ</b>",
                              "<b>DOMAINES   /   Maillage</b>", "<b>IDENTIFICATION</b>")[mode])
        instant = mode == 2 and self.part.currentText() == "Instantané"
        self.angle.setVisible(instant)
        self.play.setVisible(instant or mode == 1)
        if not (instant or mode == 1):
            self.play.setChecked(False)
        self.show_3d.setVisible(mode != 3)
        self.vectors.setVisible(mode == 2)
        self.line.setVisible(mode == 2)
        self.scale.setVisible(mode in (1, 2))
        for widget in (self.recordings, self.frame, self.baseline, self.probe_index):
            widget.setVisible(mode == 1)
        for widget in (self.channel, self.part, self.edges):
            widget.setVisible(mode == 2)
        self.tree.clear()
        self.apply_button.setEnabled(False)
        self.solve.setEnabled(False)
        self.figure.set_facecolor(theme.color("plot_bg"))
        try:
            if mode == 0:
                self.draw_design()
            elif mode == 1:
                if self.record is None:
                    if self.source.result and self.source.result.frames:
                        self.record = self.source.result
                    elif self.recordings.currentData() is not None:
                        self.record = fm.load_cache(self.recordings.currentData())
                    else:
                        raise ValueError("Aucune archive disponible. Ouvrez Calcul statique pour lancer FEMM.")
                    self.recordings.setCurrentIndex(-1)
                    self.recordings.setPlaceholderText("Résultat courant")
                self.draw_record()
            elif mode == 2:
                self.draw_mesh()
            else:
                self.draw_fit()
        except (ValueError, TypeError, OSError, KeyError, RuntimeError) as exc:
            self.play.setChecked(False)
            self.figure.clear()
            self.ax = None
            self.status.setText(str(exc))
        self.sync_scene(mode)
        for ax in self.figure.axes:
            ax.set_facecolor(theme.color("plot_bg"))
            ax.tick_params(colors=theme.color("text"), labelsize=8)
            for item in (ax.title, ax.xaxis.label, ax.yaxis.label):
                item.set_color(theme.color("text"))
            for spine in ax.spines.values():
                spine.set_color(theme.color("muted"))
        self.canvas.draw_idle()

    def draw_design(self):
        case, rotor = self.design()
        self.current = case, rotor
        w, g = case.winding, case.geometry
        axes = self.figure.subplots(1, 2 if self.reference else 1, squeeze=False, sharex=True, sharey=True)[0]
        self.ax = axes[-1]
        if self.reference:
            winding_section(axes[0], *self.reference)
            axes[0].set_title("A   /   Référence")
        winding_section(self.ax, case, rotor)
        self.ax.set_title(f"{'B   /   ' if self.reference else ''}{case.material}    ·    pas {w.y}/{w.tau}    ·    {case.turns_per_coil} spires")
        for title, count in (("Stator", w.z), ("Rotor", rotor.bars if rotor else 0)):
            root = QTreeWidgetItem(self.tree, [f"{title}   ·   {count}"])
            for i in range(count):
                node = QTreeWidgetItem(root, [f"{'Encoche' if title == 'Stator' else 'Barre'} {i+1}"])
                node.setData(0, Qt.ItemDataRole.UserRole, (title, i))
        self.highlight, = self.ax.plot([], [], "o", mfc="none", mec="#ffce53", ms=14, mew=2)
        self.apply_button.setEnabled(not rotor and self.worker is None)
        self.solve.setEnabled(bool(rotor and self.source.btn_run.isEnabled() and self.source.available and sys.platform == "win32" and not self.worker))
        info = ("Approximation harmonique 2D · anneaux résistifs équivalents · exécution native Windows avec FEMM"
                if rotor else "Magnétostatique · rotor lisse · cliquer sur une encoche pour lire les deux couches")
        self.status.setText(f"{info}\nA orange   ·   B cyan   ·   C violet     |     q = {w.q}    kw₁ = {wd.winding_factor(w):.4f}"
                            f"    ·    rayon rotor {g.r_rotor:g} mm    ·    maille d’air {g.gap/case.gap_layers:.3f} mm")

        if self.reference:
            old = self.reference[0]
            first, second = carter_reference(old), carter_reference(case)
            text = f"Fondamental analytique de Carter · A {first:.4f} T → B {second:.4f} T"
            if self.prediction.currentIndex() and g.gap > old.geometry.gap:
                if replace(case, geometry=replace(g, gap=old.geometry.gap)) == old:
                    verdict = "Exact" if self.prediction.currentIndex() == 1 else "À revoir"
                    text += f" · {verdict} : à excitation fixée, B₁ = μ₀ F₁ / (kc g)."
                else:
                    text += " · Modifiez seulement l’entrefer pour isoler son effet."
            self.probe.setText(text)

    def select(self, item, layer="top"):
        selection = item.data(0, Qt.ItemDataRole.UserRole)
        if not selection:
            return
        self.tree.setCurrentItem(item)
        title, index = selection
        key = f"bar_{index}" if title == "Rotor" else f"{layer}_{index}"
        if self.inspector and self.show_3d.isChecked():
            if self.inspector.cut.value() > index and title == "Stator":
                self.inspector.cut.setValue(0)
            self.inspector.bridge.highlight(key)
        case, rotor = self.current
        g = case.geometry
        if title == "Rotor":
            x, y = rotor.centres(g)[index]
            detail = f"Al · Ø {2*rotor.bar_radius:g} mm · pont {rotor.bridge:g} mm"
        else:
            xy = np.array(list(fm.slot_sections(case))[index])
            x, y = xy[[2, 3, 6, 7] if layer == "top" else [3, 4, 5, 6]].mean(axis=0)
            upper, lower = wd.slot_table(case.winding)[index].labels()
            detail = ("Haute" if layer == "top" else "Basse") + f" · Cu · haut {upper} · bas {lower} · {g.slot_width:g} × {g.slot_depth:g} mm"
        self.highlight.set_data([x], [y])
        self.probe.setText(f"{item.text(0)}   ·   {detail}    |    ({x:.2f}, {y:.2f}) mm")
        self.canvas.draw_idle()

    def draw_record(self):
        result = self.record
        self.frame.blockSignals(True)
        self.frame.setRange(1, len(result.frames))
        self.frame.blockSignals(False)
        self.probe_index.blockSignals(True)
        self.probe_index.setRange(1, len(result.frames[0].theta))
        self.probe_index.blockSignals(False)
        k = self.frame.value()-1
        f = result.frames[k]
        case = result.case
        p = case.winding.pole_pairs
        spectrum = result.spectrum()[k]
        if self.show_3d.isChecked():
            self.ax, self.graph = self.figure.subplots(2, 1, gridspec_kw={"height_ratios": [1.6, 1]})
        else:
            self.ax, self.graph = self.figure.subplots(1, 2, gridspec_kw={"width_ratios": [1.15, 1]})
        winding_section(self.ax, case, None)
        radius = case.geometry.r_mid_gap
        self.ring = self.ax.scatter(radius*np.cos(f.theta), radius*np.sin(f.theta), c=f.b_r,
                                    cmap="coolwarm", s=9, zorder=4)
        maximum = max(float(np.max(np.abs(frame.b_r))) for frame in result.frames)
        other = self.compare_record
        if other:
            if (other.case.n_frames, other.case.n_gap, other.case.winding.poles) != (
                    case.n_frames, case.n_gap, case.winding.poles):
                raise ValueError("Comparaison impossible · grilles ou nombres de pôles différents. Libérez A.")
            if k >= len(other.frames) or not np.allclose(other.frames[k].theta, f.theta, rtol=0, atol=1e-10):
                raise ValueError("Grille angulaire différente ou image absente. Libérez A.")
            maximum = max(maximum, max(float(np.max(abs(frame.b_r))) for frame in other.frames))
        maximum = self.scale.value() or maximum
        self.ring.set_clim(-maximum, maximum)
        self.figure.colorbar(self.ring, ax=self.ax, orientation="horizontal", label="Bᵣ (T)", shrink=.78)
        self.ax.set_title(f"Entrefer · {f.t*1000:.2f} ms")
        self.graph.plot(np.degrees(f.theta), f.b_r, color=theme.color("primary"), lw=1.2)
        _, reference = fm.analytic_fields(result)
        self.graph.plot(np.degrees(f.theta), reference[k], color=theme.color("orange"), lw=1.4)
        self.graph.set(xlabel="Angle mécanique (°)", ylabel="Bᵣ (T)", xlim=(0, 360))
        self.graph.set_title("Bᵣ  /  Carter en orange", fontsize=10)
        self.graph.grid(alpha=.18)
        self.marker, = self.ax.plot([], [], "o", mec="#ffce53", mfc="none", ms=12, mew=2, zorder=5)
        self.cursor = self.graph.axvline(0, color=theme.color("muted"))
        for j in np.argsort(-spectrum)[:12]:
            QTreeWidgetItem(self.tree, [f"Ordre {j}    ·    {spectrum[j]:.5g} T"])
        origin = ("Archive FEMM" if result.cached else "FEMM · calcul en session") if result.solved else "Source sans indices de résolution"
        method = ("résolu" if k in result.solved else "symétrie") if result.solved else "origine à vérifier"
        self.status.setText(f"{origin} · Z {case.winding.z} · {case.winding.poles} pôles · {case.material} · {case.current:g} A crête · {len(f.theta)} points · "
                            f"ordre {p} : {spectrum[p]:.5g} T · " +
                            method +
                            "\nSonde circulaire · cliquez sur la coupe ou la courbe. Seul le cercle porte des valeurs de champ.")
        if other:
            first = other.frames[k]
            delta = f.b_r - first.b_r
            self.graph.plot(np.degrees(f.theta), first.b_r, color="#aa84e7", lw=1.)
            self.graph.plot(np.degrees(f.theta), delta, color="#88ab8b", lw=.8)
            self.status.setText(self.status.text()+f"\nA violet {other.case.current:g} A · écart B−A vert · "
                                f"RMS spatial {np.sqrt(np.mean(delta**2)):.5g} T à phase électrique égale")
        self.sample(f.theta[self.probe_index.value()-1])

    def sample(self, angle):
        f = self.record.frames[self.frame.value()-1]
        i = int(np.argmin(abs(np.angle(np.exp(1j*(f.theta-angle))))))
        self.probe_index.blockSignals(True)
        self.probe_index.setValue(i+1)
        self.probe_index.blockSignals(False)
        theta = f.theta[i]
        r = self.record.case.geometry.r_mid_gap
        if self.inspector and self.show_3d.isChecked():
            self.inspector.bridge.mark(r*np.cos(theta), r*np.sin(theta), self.record.case.geometry.stack/2+.25)
        self.marker.set_data([r*np.cos(theta)], [r*np.sin(theta)])
        self.cursor.set_xdata([np.degrees(theta)]*2)
        text = f"θ {np.degrees(theta):.3f}°   ·   r {r:.3f} mm   ·   Bᵣ {f.b_r[i]:+.6g} T"
        if self.compare_record:
            delta = f.b_r[i] - self.compare_record.frames[self.frame.value()-1].b_r[i]
            text += f"   ·   Δ(B−A) {delta:+.6g} T"
        self.probe.setText(text)
        self.canvas.draw_idle()

    def draw_mesh(self):
        if self.mesh is None:
            raise ValueError("Ouvrez field.npz issu d’un balayage harmonique avec extraction.")
        m = self.mesh
        if self.line.isChecked():
            self.ax, self.profile = self.figure.subplots(2, 1, gridspec_kw={"height_ratios": [3, 1]})
            self.profile.set(xlabel="Distance (mm)", ylabel=self.channel.currentText())
            self.profile_line, = self.profile.plot([], [], color=theme.color("primary"))
        else:
            self.ax = self.figure.subplots()
        self.ax.set_aspect("equal")
        name = self.channel.currentText()
        part = self.part.currentText()
        unit = "°" if part == "Phase" else CHANNELS[name][1]
        self.field = m.component(name, part, self.angle.value())
        artist = self.ax.tripcolor(self.tri, facecolors=self.field, shading="flat",
                                   edgecolors="#354958" if self.edges.isChecked() else "none", linewidth=.2,
                                   cmap="twilight" if part == "Phase" else "viridis")
        self.artist = artist
        if self.scale.value():
            limit = self.scale.value()
            artist.set_clim(0 if part == "Module" else -limit, limit)
        elif part == "Phase":
            artist.set_clim(-180, 180)
        elif part == "Instantané":
            limit = max(np.max(m.component(name, "Module")), 1e-15)
            artist.set_clim(-limit, limit)
        self.arrows = None
        if self.vectors.isChecked():
            self.stride = stride = max(1, math.ceil(len(m.elements)/500))
            centres = m.nodes[m.elements[::stride]].mean(axis=1)
            theta = np.deg2rad(self.angle.value()) if part == "Instantané" else 0.
            b = (m.values[::stride, 1:3]*np.exp(1j*theta)).real
            if np.any(b):
                self.arrows = self.ax.quiver(*centres.T, *b.T, color="#f7f6ed", angles="xy", pivot="mid")
        self.figure.colorbar(artist, ax=self.ax, label=f"{part} · {name} ({unit})")
        self.ax.set(xlabel="x (mm)", ylabel="y (mm)")
        for group in np.unique(m.groups):
            QTreeWidgetItem(self.tree, [f"{REGIONS[group]} · {np.count_nonzero(m.groups == group)} éléments"])
        origin = m.metadata.get("model_sha256", "")
        source = f"Modèle déclaré {origin[:12]}" if origin else "Source non vérifiée"
        self.status.setText(f"{source} · {m.metadata['Hz']:g} Hz · {len(m.elements)} triangles · valeurs au centroïde, sans lissage")
        self.marker, = self.ax.plot([], [], "o-", color="#ffce53", ms=3)

    def draw_fit(self):
        if not hasattr(self, "sweep"):
            raise ValueError("Ouvrez sweep.json issu du calcul harmonique.")
        f, z, fit = self.sweep
        self.ax, bottom = self.figure.subplots(2, 1, sharex=True)
        m, r = fit["magnetizing_H"], fit["referred_rotor_ohm"]
        y = fit["leakage_H"] + m/(1+2j*np.pi*f*m/r)
        for ax, component, label in ((self.ax, np.real, "Réel"), (bottom, np.imag, "Imaginaire")):
            ax.semilogx(f, component(y)*1000, color=theme.color("primary"))
            ax.scatter(f, component(z)*1000, color=theme.color("orange"))
            ax.set_ylabel(f"{label} (mH)")
            ax.grid(alpha=.2)
        bottom.set_xlabel("Fréquence de glissement (Hz)")
        self.ax.set_title("Échantillons orange   /   Circuit ajusté")
        self.status.setText(f"M {1000*m:.4g} mH   ·   Lσ {1000*fit['leakage_H']:.4g} mH   ·   R′₂ {r:.5g} Ω"
                            f"   ·   résidu {fit['relative_residual']:.3%}   ·   condition {fit['jacobian_condition']:.3g}"
                            "\nÉtude harmonique linéaire à rotor bloqué · aucune modification du moteur actif.")

    def mesh_point(self, x, y):
        index = int(self.finder(x, y))
        if index < 0:
            return
        unit = "°" if self.part.currentText() == "Phase" else CHANNELS[self.channel.currentText()][1]
        reading = f"{self.field[index]:.6g} {unit}" if np.isfinite(self.field[index]) else "phase indéfinie"
        self.probe.setText(f"Élément {index+1} · {REGIONS[self.mesh.groups[index]]} · {reading}")
        if self.previous_point and self.line.isChecked():
            start = self.previous_point
            points = np.linspace(start, (x, y), 401)
            indices = self.finder(*points.T)
            # Preserve jumps at interfaces. Invalid samples are gaps in the trace.
            profile = np.where(indices >= 0, self.field[indices], np.nan)
            self.profile_line.set_data(np.linspace(0, math.dist(start, (x, y)), len(points)), profile)
            self.profile_line.set_drawstyle("steps-mid")
            self.profile.set_ylabel(f"{self.channel.currentText()} ({unit})")
            self.profile.relim()
            self.profile.autoscale_view()
            self.marker.set_data([start[0], x], [start[1], y])
        else:
            self.marker.set_data([x], [y])
        if self.inspector and self.show_3d.isChecked():
            if not self.inspector.isHidden() and self.inspector.field_mode.currentIndex() != 2:
                self.inspector.bridge.mark(x, y, self.inspector.half+.2)
        self.previous_point = x, y
        self.probe.setText(self.probe.text()+f" · x {x:.3f}  y {y:.3f} mm")
        self.canvas.draw_idle()

    def inspect(self, event):
        if event.button != 1 or self.toolbar.mode or event.inaxes is None:
            return
        x, y = event.xdata, event.ydata
        mode = self.mode.currentIndex()
        if mode == 1:
            if event.inaxes in (self.ax, self.graph):
                self.sample(np.radians(x) if event.inaxes is self.graph else math.atan2(y, x))
            return
        if event.inaxes is not self.ax:
            return
        if mode == 2:
            self.mesh_point(x, y)
            return
        elif mode == 0:
            case, rotor = self.current
            g, w = case.geometry, case.winding
            r = math.hypot(x, y)
            i = round(math.atan2(y, x)*w.z/(2*np.pi)) % w.z
            u, v = fm._rot(x, y, -2*np.pi*i/w.z)
            if g.r_bore+g.lip <= u <= g.r_bore+g.lip+g.slot_depth and abs(v) <= g.slot_width/2:
                layer = "top" if u < g.r_bore+g.lip+g.slot_depth/2 else "bottom"
                self.select(self.tree.topLevelItem(0).child(i), layer)
            elif rotor and min(dist := np.linalg.norm(rotor.centres(g)-[x, y], axis=1)) <= rotor.bar_radius:
                self.select(self.tree.topLevelItem(1).child(int(dist.argmin())))
            else:
                region = "Rotor" if r < g.r_rotor else "Stator"
                if r > g.r_outer:
                    region = "Extérieur"
                elif r >= g.r_rotor and (r < g.r_bore or (u < g.r_bore+g.lip and abs(v) < g.slot_opening/2)):
                    region = "Air"
                if self.inspector:
                    self.inspector.bridge.highlight(region.lower())
                self.probe.setText(region)
                self.highlight.set_data([x], [y])
        else:
            return
        detail = f"    ·    x {x:.3f}  y {y:.3f} mm"
        if self.previous_point is not None:
            detail += f"    ·    Δ {math.dist(self.previous_point, (x,y)):.3f} mm"
        self.previous_point = x, y
        self.probe.setText(self.probe.text()+detail)
        self.canvas.draw_idle()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exporter", "studio.png", "PNG (*.png)")
        if path:
            try:
                self.figure.savefig(path, dpi=240)
            except (ValueError, OSError) as exc:
                self.status.setText(str(exc))

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Résultats FEMM", "", "FEMM (*.json *.npz)")
        if path:
            self.load(Path(path))

    def load(self, path):
        try:
            if path.suffix == ".npz":
                mesh = FieldMesh.load(path)
                tri = Triangulation(*mesh.nodes.T, triangles=mesh.elements)
                finder = tri.get_trifinder()
                self.mesh, self.tri, self.finder = mesh, tri, finder
                mode = 2
            else:
                rows = json.loads(path.read_text())["samples"]
                f = np.array([row["slip_Hz"] for row in rows], float)
                z = np.array([complex(row["real_H"], row["imag_H"]) for row in rows])
                self.sweep = f, z, cage.identify(f, z)
                mode = 3
            if mode == self.mode.currentIndex():
                self.redraw()
            else:
                self.mode.setCurrentIndex(mode)
            if self.history.findData(str(path)) < 0:
                self.history.addItem(f"{path.parent.name} · {path.name}", str(path))
            self.history.setCurrentIndex(self.history.findData(str(path)))
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError) as exc:
            self.status.setText(f"Import refusé · {exc}")

    def reject(self):
        if self.worker is not None:
            self.status.setText("Calcul FEMM en cours. Attendez la fermeture du solveur.")
            return
        self.play.setChecked(False)
        super().reject()

    def start(self):
        case, rotor = self.design()
        root = QFileDialog.getExistingDirectory(self, "Dossier de recherche")
        if not root:
            return
        frequencies = np.geomspace(self.controls["start"].value(), self.controls["stop"].value(), 10)
        try:
            directory = Path(tempfile.mkdtemp(dir=root, prefix="EVLab-")) / "FEMM"
        except OSError as exc:
            self.status.setText(str(exc))
            return
        def run(progress):
            from evlab.io.native_solver import run as isolated
            return isolated("sweep", (directory, rotor, case, frequencies), progress)
        self.static_button.setEnabled(False)
        self.worker = CoreWorker(run)
        self.apply_button.setEnabled(False)
        self.solve.setEnabled(False)
        self.worker.signals.progress.connect(self.status.setText)
        self.worker.signals.failed.connect(self.failed)
        self.worker.signals.finished.connect(self.finished_sweep)
        QThreadPool.globalInstance().start(self.worker)

    def failed(self, reason):
        self.worker = None
        self.redraw()
        self.status.setText(reason)

    def finished_sweep(self, folder):
        self.worker = None
        self.load(folder / "field.npz")
        self.load(folder / "sweep.json")
