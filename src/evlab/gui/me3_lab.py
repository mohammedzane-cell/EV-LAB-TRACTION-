"""Laboratoire ME3 autonome. Les essais sont locaux et ne publient rien dans la session."""

from __future__ import annotations

import csv
from dataclasses import replace
from math import pi, sqrt
from pathlib import Path

import matplotlib as mpl
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure
from PySide6 import QtWidgets as Q
from PySide6.QtCore import Qt, QThreadPool, QTimer

from evlab.core import identification as ident
from evlab.core import me3
from evlab.gui import theme
from evlab.gui.widgets import french_spin, scroll_panel
from evlab.gui.workers import CoreWorker
from evlab.io import loaders, paths


def button(text, fn):
    b = Q.QPushButton(text)
    b.setAutoDefault(False)
    b.clicked.connect(fn)
    return b


def combo(items):
    w = Q.QComboBox()
    w.addItems(items)
    return w


def label(text=""):
    w = Q.QLabel(text)
    w.setWordWrap(True)
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return w


class Charts(Q.QDialog):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(1240, min(780, self.screen().availableGeometry().height() - 48))
        self.setMinimumSize(900, 560)
        self.worker = None
        self.cancelled = False
        root = Q.QVBoxLayout(self)
        top = Q.QHBoxLayout()
        root.addLayout(top)
        self.top = top
        heading = Q.QLabel("EV-LAB   /   " + title)
        heading.setStyleSheet("font-size:16px; color:" + theme.color("primary"))
        top.addWidget(heading)
        top.addStretch()
        self.full = button("Plein écran · F11", self.toggle)
        self.full.setShortcut("F11")
        top.addWidget(self.full)
        split = Q.QSplitter()
        root.addWidget(split, 1)
        self.panel = Q.QWidget()
        self.panel.setFixedWidth(306)
        self.left = Q.QVBoxLayout(self.panel)
        self.left.setContentsMargins(6, 4, 10, 6)
        self.parameters = scroll_panel(self.panel)
        split.addWidget(self.parameters)
        split.setChildrenCollapsible(False)
        right = Q.QWidget()
        split.addWidget(right)
        split.setSizes([305, 920])
        self.area = Q.QVBoxLayout(right)
        self.area.setContentsMargins(4, 0, 0, 0)
        self.fig = Figure(layout="constrained", facecolor=theme.color("plot_bg"))
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMinimumSize(300, 235)
        self.canvas.setAccessibleName("Graphiques de l’étude")
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self.area.addWidget(self.toolbar)
        self.area.addWidget(self.canvas, 1)
        self.status = label()
        self.area.addWidget(self.status)
        self.rc = dict(
            theme.mpl_rc(),
            **{
                "font.size": 9,
                "axes.grid": True,
                "grid.alpha": 0.55,
                "axes.spines.top": False,
                "axes.spines.right": False,
                "legend.fontsize": 8,
            },
        )
        self.rc["font.sans-serif"] = ["DejaVu Sans"]

    def toggle(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def run(self, fn, done):
        if self.worker:
            return
        self.cancelled = False
        self.panel.setEnabled(False)
        self.status.setText("Calcul en cours…")
        self.worker = CoreWorker(fn)
        self.worker.signals.finished.connect(done)
        self.worker.signals.failed.connect(self.finish)
        self.worker.signals.progress.connect(self.progress)
        QThreadPool.globalInstance().start(self.worker)

    def progress(self, s):
        self.status.setText("Calcul en cours · " + s)

    def finish(self, msg):
        self.worker = None
        self.panel.setEnabled(True)
        self.status.setText(msg)

    def reject(self):
        if self.worker:
            self.cancelled = True
            self.status.setText("Calcul en cours · attendre sa fin avant de fermer.")
        else:
            super().reject()


class Laboratory(Charts):
    def __init__(self, parent):
        super().__init__(parent, "Machine asynchrone    ·    ME3")
        self.session_motor = parent.session.motor
        self.preset = combo(
            [
                "TD5 · 1    230 V / 50 Hz",
                "TD5 · 5    rotor bobiné",
                "TD5 · 6    8 pôles",
                "Session · " + self.session_motor.source,
            ]
        )
        self.preset.setMaximumWidth(305)
        self.top.insertWidget(1, self.preset)
        self.preset.setAccessibleName("Cas d’étude local")
        self.detail = combo(["Diagramme", "Construction", "Caractéristiques", "Comparaison", "Données"])
        self.detail.setAccessibleName("Vue du cercle")
        self.top.addWidget(self.detail)
        self.results = Q.QCheckBox("Données")
        self.top.addWidget(self.results)
        self.start_kind = combo(["Comparer les méthodes", "Direct", "Réduit", "Y-Δ", "Rhéostat", "Paliers"])
        self.start_kind.setAccessibleName("Méthode de démarrage")
        self.top.addWidget(self.start_kind)
        self.tabs = Q.QTabBar()
        self.tabs.setExpanding(True)
        for name in (
            "Cercle",
            "Influences",
            "Quatre quadrants",
            "Démarrage",
            "UTE · essais",
            "TP3",
        ):
            self.tabs.addTab(name)
        self.area.insertWidget(0, self.tabs)
        self.ref = None
        self.g = french_spin(-4, 4, 6, "", 0.1)
        self.g.setSingleStep(0.01)
        self.g.setAccessibleName("Glissement g, sans dimension")
        self.g.setToolTip("g = (nₛ − n) / nₛ. Une valeur de 0,10 représente 10 %.")
        self.wound = Q.QCheckBox("Rotor bobiné · accès aux bagues")
        self.vf = Q.QCheckBox("Loi V/f plafonnée à Vn")
        self.delta = Q.QCheckBox("Plaque Δ compatible avec le réseau")
        self.params = {}
        self.groups = []
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.draw)
        self.slider = Q.QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(-4000, 4000)
        self.slider.setAccessibleName("Glissement en millièmes")
        self.slider.valueChanged.connect(lambda v: self.g.setValue(v / 1000))
        self.g.valueChanged.connect(self.update_cursor)
        self.group("Point étudié")
        self.form.addRow("Glissement g", self.g)
        self.form.addRow(self.slider)
        self.points = combo(
            [
                "Position libre",
                "À vide idéal",
                "Nominal TD5",
                "Décrochage",
                "Rotor bloqué",
                "Génératrice · 6,9 kW",
                "Permuter deux phases",
            ]
        )
        self.points.activated.connect(self.select)
        self.form.addRow(self.points)
        self.group("Rotor et alimentation")
        self.form.addRow(self.wound)
        self.field("m", "U₂ / U₁ · phase", 0.01, 100, 1)
        self.field("rh", "Rh par phase", 0, 500, 0, "Ω")
        self.opt = button("Calculer le rhéostat optimal", self.optimum)
        self.form.addRow(self.opt)
        self.field("r2", "R′₂ / R′₂n à 20 °C", 0.1, 5, 1)
        self.field("temp", "Rotor · réf. 20 °C", -20, 250, 20, "°C")
        self.field("v", "Tension / Vn", 0.1, 1.5, 1)
        self.field("f", "Fréquence", 1, 500, 50, "Hz")
        self.form.addRow(self.vf)
        self.field("x", "X fuite / Xn", 0.1, 4, 1)
        self.field("l", "Lm / Lmn", 0.1, 4, 1)
        self.form.addRow(
            button("Figer A · comparer", self.freeze), button("Libérer", self.release)
        )
        self.group("Accélération · régime quasi stationnaire")
        self.field("j", "Inertie", 0.001, 20, 0.08, "kg·m²")
        self.field("b", "Frottement", 0, 5, 0.012, "N·m·s")
        self.field("load", "Charge", 0, 5000, 12, "N·m")
        self.field("target", "Cible / Ωs", 0.1, 0.999, 0.9)
        self.field("fraction", "V réduit / V", 0.1, 1, 0.7)
        self.form.addRow(self.delta)
        self.field("switch", "Passage Δ / Ωs", 0.01, 0.99, 0.70)
        self.field("low", "Seuil bas", 0.1, 5000, 60, "N·m")
        self.field("high", "Seuil haut", 0.1, 5000, 110, "N·m")
        self.group("UTE · exemple TD5, exercice 2")
        for key, title, value, unit in [
            ("u", "U ligne", 380, "V"),
            ("i0", "I₀", 3.7, "A"),
            ("p0", "P₀", 350, "W"),
            ("ucc", "Ucc ligne", 87.4, "V"),
            ("icc", "Icc", 6.9, "A"),
            ("pcc", "Pcc", 370, "W"),
            ("rs", "R₁ à chaud", 1, "Ω"),
            ("ns", "Synchronisme", 1500, "tr/min"),
        ]:
            self.field(key, title, 0 if key == "rs" else 0.01, 1e6, value, unit)
        self.field("pu", "Pu visée", 1, 1e7, 3500, "W")
        self.form.addRow(button("Chercher le faible glissement", self.solve_ute))
        self.group("Essais sur rotor bobiné")
        self.bench = BenchEditor(self)
        self.form.addRow(self.bench)
        self.restore_case = button("Restaurer le cas", self.reset)
        self.left.addWidget(self.restore_case)
        self.left.addWidget(button("Exporter les séries CSV", self.export))
        self.method = label()
        self.left.addWidget(self.method)
        self.left.addStretch()
        self.grid = Q.QTableWidget()
        self.grid.setEditTriggers(Q.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.grid.setMaximumHeight(165)
        self.grid.verticalHeader().hide()
        self.grid.setAccessibleName("Résultats numériques")
        self.area.insertWidget(3, self.grid)
        self.detail.currentIndexChanged.connect(self.change)
        self.results.toggled.connect(self.display_table)
        self.start_kind.currentIndexChanged.connect(self.change)
        self.tabs.currentChanged.connect(self.change)
        self.preset.currentIndexChanged.connect(self.reset)
        for b in (self.wound, self.delta, self.vf):
            b.toggled.connect(self.schedule)
        self.drag = False
        self.canvas.mpl_connect("button_press_event", self.pick)
        self.canvas.mpl_connect("motion_notify_event", self.pick)
        self.canvas.mpl_connect("button_release_event", self.end_drag)
        self.reset()
        self.change()

    def group(self, title):
        w = Q.QGroupBox(title)
        self.groups.append(w)
        self.left.addWidget(w)
        self.form = Q.QFormLayout(w)
        self.form.setRowWrapPolicy(Q.QFormLayout.RowWrapPolicy.WrapLongRows)
        self.form.setContentsMargins(7, 8, 7, 8)

    def field(self, key, title, lo, hi, default, unit=""):
        s = french_spin(lo, hi, 4, unit, default)
        s.setSingleStep(0.01 if hi <= 5 else 1)
        s.setAccessibleName(title)
        self.params[key] = s
        s.setProperty("default", default)
        self.form.addRow(title, s)
        s.valueChanged.connect(self.schedule)

    def val(self, key):
        return self.params[key].value()

    def reset(self):
        self.ref = None
        i = self.preset.currentIndex()
        self.base = self.session_motor if i == 3 else me3.example([1, 5, 6][i])
        for spin in self.params.values():
            spin.setValue(spin.property("default"))
        self.params["f"].setValue(self.base.f_rated)
        self.wound.setChecked(i in (1, 2))
        self.vf.setChecked(False)
        self.delta.setChecked(False)
        self.g.setValue([0.1, 0.05, 0.11, 0.05][i])
        self.points.setCurrentIndex(0)
        self.schedule()

    def change(self):
        k = self.tabs.currentIndex()
        for box, visible in zip(
            self.groups, [k in (0, 1, 2, 4), k < 4, k == 3, k == 4, k == 5]
        ):
            if hasattr(box, "toggle"):
                box.toggle.setVisible(visible)
                visible = visible and box.toggle.isChecked()
            box.setVisible(visible)
        self.preset.setEnabled(k < 4)
        self.restore_case.setVisible(k != 5)
        self.points.setVisible(k < 3)
        self.detail.setVisible(k == 0)
        self.results.setVisible(k in (3, 4))
        self.start_kind.setVisible(k == 3)
        method = self.start_kind.currentIndex()
        for key, choices in (("fraction", (0, 2)), ("switch", (0, 3)), ("low", (0, 5)), ("high", (0, 5))):
            self.groups[2].layout().setRowVisible(self.params[key], method in choices)
        self.delta.setVisible(method in (0, 3))
        self.display_table()
        self.slider.setEnabled(k != 5)
        self.draw()

    def display_table(self):
        k = self.tabs.currentIndex()
        data = k == 0 and self.detail.currentIndex() == 4
        self.grid.setVisible(data or (k in (3, 4) and self.results.isChecked()))
        self.grid.setMaximumHeight(16777215 if data else 165)
        self.canvas.setVisible(not data)
        self.toolbar.setVisible(not data)

    def schedule(self):
        if not self.wound.isChecked():
            self.params["rh"].setValue(0)
        for w in (self.params["rh"], self.params["m"], self.opt):
            w.setEnabled(self.wound.isChecked())
        self.timer.start(110)

    def study(self):
        v = self.val
        return me3.Study(
            self.base,
            self.wound.isChecked(),
            v("m"),
            v("rh"),
            v("v"),
            v("f"),
            self.vf.isChecked(),
            v("x"),
            v("l"),
            v("temp"),
            v("r2"),
        )

    def optimum(self):
        s = self.study()
        self.params["rh"].setValue(s.optimum())

    def select(self, i):
        if i == 5:
            self.preset.setCurrentIndex(0)
            self.reset()
            self.tabs.setCurrentIndex(2)
            self.g.setValue(me3.td5_generator()[0].slip)
        elif i == 6:
            self.tabs.setCurrentIndex(2)
            if self.g.value() < -2:
                self.status.setText("Permutation hors domaine : g′ dépasserait 4.")
            else:
                self.g.setValue(2 - self.g.value())
        elif i == 3 and self.study().critical > 4:
            self.status.setText(
                "Glissement critique supérieur à 4, hors de la fenêtre."
            )
        elif i == 2 and self.preset.currentIndex() not in (0, 2):
            self.status.setText("Vitesse nominale non fournie pour ce cas.")
        elif i:
            self.g.setValue(
                [
                    0,
                    0,
                    0.11 if self.preset.currentIndex() == 2 else 0.1,
                    self.study().critical,
                    1,
                ][i]
            )
        self.points.setCurrentIndex(0)

    def freeze(self):
        self.ref = self.study()
        self.draw()

    def release(self):
        self.ref = None
        self.draw()

    def table(self, head, rows):
        rows = list(rows)
        w = self.grid
        w.setColumnCount(len(head))
        w.setHorizontalHeaderLabels(head)
        w.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, x in enumerate(row):
                item = Q.QTableWidgetItem(
                    x if isinstance(x, str) else f"{x:.5g}" if np.isfinite(x) else "—"
                )
                if j:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                w.setItem(i, j, item)
            w.setRowHeight(i, 24)
        w.horizontalHeader().setSectionResizeMode(Q.QHeaderView.ResizeMode.ResizeToContents)
        w.horizontalHeader().setStretchLastSection(True)

    def draw(self):
        self.timer.stop()
        self.markers = []
        self.locus = None
        self.series = {}
        self.grid.setRowCount(0)
        self.fig.clear()
        self.toolbar.update()
        self.status.clear()
        self.method.clear()
        k = self.tabs.currentIndex()
        with mpl.rc_context(self.rc):
            try:
                if k == 5:
                    self.bench.plot()
                elif k == 3:
                    self.starts()
                elif k in (0, 4):
                    self.circle(k == 4)
                else:
                    self.comparison(k == 2)
            except (ValueError, ZeroDivisionError, OSError) as exc:
                self.status.setText(str(exc))
        self.update_cursor()

    def marker(self, ax, xx, yy):
        (dot,) = ax.plot(
            [],
            [],
            "o",
            ms=7,
            color=theme.color("primary"),
            mec=theme.color("plot_fg"),
            zorder=9,
        )
        self.markers.append((ax, xx, yy, dot))

    def pick(self, event):
        if self.toolbar.mode or event.inaxes is None:
            return
        if event.name == "button_press_event":
            self.drag = event.button == 1
        if not self.drag:
            return
        best = np.inf
        selected = None
        for ax, x, y, _ in self.markers:
            if ax == event.inaxes:
                xy = ax.transData.transform(np.column_stack([x, y]))
                dist = np.linalg.norm(xy - [event.x, event.y], axis=1)
                if np.isfinite(dist).any() and np.nanmin(dist) < best:
                    best = np.nanmin(dist)
                    selected = self.slips[np.nanargmin(dist)]
        if selected is not None:
            self.g.setValue(selected)

    def end_drag(self, event):
        self.drag = False

    def update_cursor(self):
        self.slider.blockSignals(True)
        self.slider.setValue(round(self.g.value() * 1000))
        self.slider.blockSignals(False)
        if getattr(self, "markers", None):
            g = self.g.value()
            for ax, x, y, dot in self.markers:
                dot.set_data(
                    [np.interp(g, self.slips, x)], [np.interp(g, self.slips, y)]
                )
            if self.locus is not None:
                p = self.locus.point(g)
                tick = self.locus.rule(g)
                self.ray.set_data(*np.array([self.locus.zero, tick, p]).T)
                self.markers[0][3].set_data([p[0]], [p[1]])
            if self.tabs.currentIndex() == 4:
                self.ute_table(g)
                self.projection.set_data([p[0], p[0]], [0, p[1]])
            else:
                s = self.study()
                d = s.curves(g)
                if self.tabs.currentIndex() == 2:
                    label_pair = "± champ · n/C pour le champ + · "
                else:
                    label_pair = ""
                label0 = label_pair + (
                    "Génératrice"
                    if d["W_in"] < 0
                    else "Freinage sans retour"
                    if g < 0
                    else "Contre-courant"
                    if g > 1
                    else "Moteur"
                    if g
                    else "Synchronisme"
                )
                self.status.setText(
                    f"{label0}   ·   {d['rpm']:.1f} tr/min   ·   {d['Nm']:.2f} N·m   ·   {d['A']:.2f} A   ·   "
                    f"P₁ {d['W_in']:.1f} W   ·   Pu {d['W_out']:.1f} W   ·   Pj₂ {d['W_J2']:.1f} W   ·   Rh {d['W_Rh']:.1f} W"
                    + (
                        "   ·   E/f au-dessus du nominal"
                        if d["flux_pu"] > 1.001
                        else ""
                    )
                )
                if self.tabs.currentIndex() == 0:
                    self.op_table(s, g)
        self.canvas.draw_idle()

    def op_table(self, s, g):
        slips = [g, 0.0, s.critical, 1.0]
        tags = ["Sélection", "Synchr.", "Critique", "Bloqué"]
        if self.preset.currentIndex() in (0, 2):
            tags.insert(2, "TD5 · n")
            slips.insert(2, 0.11 if self.preset.currentIndex() == 2 else 0.1)
        d = s.curves(slips)
        self.table(
            ["Point", "g", "Ia (A)", "Ir (A)", "cos φ", "N·m", "Pδ (W)", "η (%)"],
            zip(
                tags,
                slips,
                d["W_in"] / (3 * s.volts),
                s.points(slips)[:, 0],
                d["cos_phi"],
                d["Nm"],
                d["W_gap"],
                d["eta_pct"],
            ),
        )

    def solve_ute(self):
        self.draw()
        if self.locus:
            try:
                self.g.setValue(
                    self.locus.slip_for_output(self.val("pu"), self.ute_supply[0])
                )
            except ValueError as exc:
                self.status.setText(str(exc))

    def ute_table(self, g):
        v, w = self.ute_supply
        p = self.locus.readings(g, v, w)
        self.status.setText(
            "ML = Pδ / (3 V)   ·   MN ≈ Pu / (3 V)   ·   "
            + f"Écart Pu − (1−g)Pδ : {p['W_out'] - (1 - g) * p['W_gap']:+.1f} W   ·   "
            + (
                f"η ≈ {100 * p['W_out'] / p['W_in']:.2f} %   ·   Cu ≈ {p['W_out'] / (w * (1 - g)):.3f} N·m"
                if 0 < g < 1 and p["W_in"] > 0
                else "Lecture graphique approximative"
            )
        )
        rows = []
        for name, slip in [("Sélection", g), ("M₀", 0.0), ("M₁", 1.0)]:
            d = self.locus.readings(slip, v, w)
            rows.append(
                [
                    name,
                    slip,
                    d["A"],
                    d["cos_phi"],
                    d["W_in"],
                    d["W_gap"],
                    d["W_out"],
                    d["Nm"],
                ]
            )
        self.table(
            ["Point", "g", "I (A)", "cos φ", "P₁ (W)", "Pδ (W)", "Pu (W)", "N·m"], rows
        )

    def circle(self, ute):
        v = self.val
        self.slips = g = np.linspace(-4, 4, 4001)
        if ute:
            self.ute_supply = (v("u") / sqrt(3), v("ns") * pi / 30)
            c = me3.Circle.ute(
                self.ute_supply[0],
                v("i0"),
                v("p0"),
                v("ucc") / sqrt(3),
                v("icc"),
                v("pcc"),
                v("rs"),
            )
            self.method.setText(
                f"MAS B §5 · UTE\nId = Icc U/Ucc = {np.linalg.norm(c.locked):.3f} A. "
                "Reporter Pcc avec le carré du rapport. Le centre est sur la médiatrice et la droite corrigée par tan γ ≈ 2 R₁ Ir₀ / V. Droites M₀M₁ et M₀M∞. "
                "Hypothèses de linéarité et de faible correction."
            )
        else:
            s = self.study()
            c = me3.Circle.analytical(s)
            self.method.setText(
                f"TD5 · Choisir g puis glisser sur un tracé. L’intersection du rayon issu de M₀ avec la règle donne g. "
                f"V = {s.volts:.2f} V simples. R′₂ total = {s.motor.r2p:.4f} Ω. "
                f"g critique = {s.critical:.4f}. Le point bloqué se déplace sur le même cercle quand Rh varie."
            )
        self.locus = c
        xy = c.point(g)
        if ute:
            vals = c.readings(g, *self.ute_supply)
            data = dict(g=g, **vals)
        else:
            data = s.curves(g)
        self.series["UTE" if ute else "Circuit"] = dict(
            data, Ir_A=xy[:, 0], Ia_A=xy[:, 1]
        )
        curves = ute or self.detail.currentIndex() == 2
        gs = self.fig.add_gridspec(2, 2, width_ratios=[1.32, 1]) if curves else self.fig.add_gridspec(1, 1)
        ax = self.fig.add_subplot(gs[:, 0])
        self.marker(ax, *xy.T)
        for name, mask, color in (
            ("Génératrice", g <= 0, "#358AD2"),
            ("Moteur", (g >= 0) & (g <= 1), "#11A490"),
            ("Freinage", g >= 1, "#DA8134"),
        ):
            ax.plot(*xy[mask].T, label=name, color=color, lw=2.4,
                    ls={"Moteur": "-", "Génératrice": "--", "Freinage": "-."}[name])
        ax.set(xlabel="I réactif (A)", ylabel="I actif (A)", aspect="equal")
        ax.legend(loc="lower left", fontsize=7)
        for end, ls in [(c.infinite, "--"), (c.locked, ":")]:
            ax.plot(*np.array([c.zero, end]).T, ls, color=theme.color("muted"))
        if self.ref and not ute:
            a = self.ref.points(g)
            ax.plot(*a.T, "--", lw=1, color=theme.color("muted"))
            ax.plot(*self.ref.points(1.0), "s", color=theme.color("muted"))
        if ute:
            (self.projection,) = ax.plot(
                [], [], ":", lw=1.5, color=theme.color("plot_fg")
            )
        rule = c.rule([0, 1])
        length = np.linalg.norm(rule[1] - rule[0])
        # Restrict the drawn ruler when critical slip is very small.
        span = min(1.0, 2.05 * c.radius / length)
        ax.plot(*c.rule([0, span]).T, "-", lw=1, color=theme.color("muted"))
        for gg in np.linspace(0, span, 5):
            pt = c.rule(gg)
            ax.plot(*pt, "+", color=theme.color("muted"))
            ax.annotate(
                f"{gg:.2g}", pt, xytext=(4, 2), textcoords="offset points", fontsize=7
            )
        labels = [("M₀", c.zero), ("M₁", c.locked), ("∞", c.infinite)]
        if not ute:
            labels.append(("Cmax", s.points(s.critical)))
            if self.preset.currentIndex() in (0, 2):
                labels.append(
                    ("N", s.points(0.1 if self.preset.currentIndex() == 0 else 0.11))
                )
        for tag, p in labels:
            ax.plot(*p, ".", color=theme.color("plot_fg"))
            ax.annotate(
                tag,
                p,
                xytext=(-16, -15) if tag == "Cmax" else (3, 5),
                textcoords="offset points",
            )
        ax.margins(0.16, 0.22)
        ax.autoscale_view()
        ax.set_autoscale_on(False)
        (self.ray,) = ax.plot([], [], lw=0.9, color=theme.color("primary"))
        if not curves:
            if self.detail.currentIndex() == 0:
                self.ray.set_visible(False)
            if self.detail.currentIndex() == 3 and self.ref is None:
                self.method.setText("Ouvrez Rotor et alimentation, puis Figer A. Modifiez ensuite un paramètre pour comparer les cercles.")
            return
        for i, key in enumerate(("Nm", "A")):
            a = self.fig.add_subplot(gs[i, 1])
            x = g if i else (1 - g) * (v("ns") if ute else s.sync * 30 / pi)
            a.plot(x, data[key], lw=1.6)
            a.set(
                xlabel="Glissement" if i else "Vitesse (tr/min)",
                ylabel="Courant (A)" if i else "Couple (N·m)",
            )
            self.marker(a, x, data[key])

    def comparison(self, quad):
        s = self.study()
        self.slips = g = np.linspace(-4, 4, 4001)
        axes = self.fig.subplots(2, 2 if quad else 3).ravel()
        if quad:
            roots = me3.td5_generator()
            self.method.setText(
                "MAS C §7 · À vitesse inchangée, inverser le champ donne g′ = 2 − g. "
                "Le trait discontinu inverse le référentiel du champ.\n"
                f"TD5 · 1 uniquement : P₁ = −6 900 W, Pδ = −7 590 W. Racines à {roots[0].omega_mech * 30 / pi:.2f} "
                f"et {roots[1].omega_mech * 30 / pi:.2f} tr/min. Retenir le faible glissement ; aucune limite mécanique fournie."
            )
            for a, key, unit in zip(
                axes,
                ["Nm", "W_in", "W_out", "W_J2"],
                ["Couple (N·m)", "Réseau (W)", "Arbre (W)", "Cuivre rotor (W)"],
            ):
                d = s.curves(g)
                self.series["Champ +"] = d
                self.series["Champ −"] = dict(d, rpm=-d["rpm"], Nm=-d["Nm"])
                a.plot(d["rpm"], d[key], label="Champ +")
                a.plot(
                    -d["rpm"], -d[key] if key == "Nm" else d[key], "--", label="Champ −"
                )
                a.axhline(0, lw=0.8, color=theme.color("muted"))
                a.axvline(0, lw=0.8, color=theme.color("muted"))
                a.set(xlabel="Vitesse (tr/min)", ylabel=unit)
                self.marker(a, d["rpm"], d[key])
                self.marker(a, -d["rpm"], -d[key] if key == "Nm" else d[key])
            axes[0].legend()
            return
        if self.ref is not None:
            cases = [("A figé", self.ref), ("B", s)]
        elif s.wound:
            cases = [
                ("Court-circuit", replace(s, rh=0)),
                ("Optimal", replace(s, rh=s.optimum())),
                ("Réglage", s),
            ]
        else:
            cases = [("Plaque", me3.Study(s.base)), ("Réglage", s)]
        text = []
        for name, study in cases:
            d = study.curves(g)
            self.series[name] = d
            text.append(
                f"{name}  ·  gc {study.critical:.3f}  ·  {study.op(study.critical).torque:.2f} N·m"
            )
            for a, key, unit in zip(
                axes,
                ["Nm", "A", "cos_phi", "eta_pct", "flux_pu", "W_Rh"],
                [
                    "Couple (N·m)",
                    "Courant (A)",
                    "cos φ",
                    "Rendement (%)",
                    "E/f (p.u.)",
                    "Rhéostat (W)",
                ],
            ):
                x = d["rpm"] if key == "Nm" else g
                a.plot(x, d[key], label=name)
                a.set(
                    xlabel="Vitesse (tr/min)" if key == "Nm" else "Glissement",
                    ylabel=unit,
                )
                if study is s:
                    self.marker(a, x, d[key])
        axes[0].legend()
        axes[4].axhline(1, color=theme.color("muted"), ls=":")
        if s.wound:
            text.append(
                f"Rh* = m² max(0, |Zth + jX| − R′₂)\n= {s.ratio**2:.3f} × max(0, "
                f"{s.motor.r2p / s.critical:.4f} − {s.internal.r2p:.4f}) = {s.optimum():.4f} Ω"
            )
        self.method.setText(
            "\n".join(text)
            + "\nÀ f et g fixés, C ∝ V². E/f reste un indicateur linéaire, sans saturation."
        )

    def starts(self):
        s = self.study()
        axes = self.fig.subplots(2, 3).ravel()
        rows = []
        issues = []
        methods = ["Direct", "Réduit", "Y-Δ", "Rhéostat", "Paliers"]
        if self.start_kind.currentIndex():
            methods = [self.start_kind.currentText()]
            if methods[0] in ("Rhéostat", "Paliers") and not s.wound:
                issues.append("Cochez Rotor bobiné pour accéder aux bagues ou sélectionnez TD5 · 5.")
            if methods[0] == "Y-Δ" and not self.delta.isChecked():
                issues.append("Vérifiez la compatibilité de la plaque Δ avec le réseau.")
        for method in methods:
            if method in ("Rhéostat", "Paliers") and not s.wound:
                continue
            if method == "Y-Δ" and not self.delta.isChecked():
                continue
            try:
                a = me3.start(
                    s,
                    method,
                    self.val("load"),
                    self.val("j"),
                    self.val("b"),
                    self.val("target"),
                    self.val("fraction"),
                    self.val("switch"),
                    self.delta.isChecked(),
                    self.val("low"),
                    self.val("high"),
                )
            except ValueError as e:
                issues.append(method + " · " + str(e))
                continue
            self.series[method] = a
            rows.append(
                [
                    method,
                    a["A_line"][0],
                    a["A_line"].max(),
                    a["Nm"][0],
                    a["rad_s2"][0],
                    a["s"][-1],
                    a["J_rotor"][-1] - a["J_Rh"][-1],
                    a["J_Rh"][-1],
                ]
            )
            for j, (ax, key, unit) in enumerate(
                zip(
                    axes,
                    ["rpm", "A_line", "Nm", "Rh_ohm", "W_rotor", "Nm"],
                    [
                        "Vitesse (tr/min)",
                        "Ligne (A)",
                        "Couple (N·m)",
                        "Rh (Ω)",
                        "Rotor + Rh (W)",
                        "Couple (N·m)",
                    ],
                )
            ):
                ax.plot(a["rpm" if j == 5 else "s"], a[key], label=method,
                        ls=("-", "--", "-.", ":", (0, (6, 2, 1, 2)))[len(rows)-1])
                ax.set(ylabel=unit, xlabel="tr/min" if j == 5 else "Temps (s)")
        if rows:
            axes[0].legend()
        else:
            self.fig.clear()
            self.fig.text(.5, .55, "Démarrage · configuration requise", ha="center", fontsize=13)
            self.fig.text(.5, .46, "\n".join(issues), ha="center", wrap=True)
        self.table(
            [
                "Départ",
                "I₀ (A)",
                "Imax (A)",
                "C₀ (N·m)",
                "α₀ (rad/s²)",
                "Durée (s)",
                "Joule r (J)",
                "Rh (J)",
            ],
            rows,
        )
        self.status.setText(
            "   ".join(issues)
            or "J dΩ/dt = C − Cr − BΩ   ·   Commutations idéales, sans transitoires électriques."
        )
        self.method.setText(
            "En Δ, la tension réseau est celle d’une bobine. En Y initial, tension de phase divisée par √3, courant de ligne et couple divisés par trois. "
            "Les paliers coupent Rh au seuil bas. Le dernier retour à zéro peut rester sous le seuil haut."
        )

    def export(self):
        if self.timer.isActive():
            self.draw()
        if not self.series:
            self.status.setText("Aucun résultat à exporter.")
            return
        path, _ = Q.QFileDialog.getSaveFileName(
            self, "Séries du calcul", "etude.csv", "CSV (*.csv)"
        )
        if path:
            try:
                with Path(path).open("w", newline="", encoding="utf-8-sig") as f:
                    w = csv.writer(f)
                    for i, (name, series) in enumerate(self.series.items()):
                        if i == 0:
                            w.writerow(["série", *series])
                        for row in zip(*series.values()):
                            w.writerow([name, *row])
            except OSError as exc:
                self.status.setText(str(exc))


class BenchEditor(Q.QWidget):
    """Use the same two CSV schemas and inverse problem as the identification tab."""

    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        box = Q.QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        self.source = label()
        box.addWidget(self.source)
        self.tables = Q.QTabWidget()
        self.meta = {}
        self.origin = {}
        for k in ("Banc", "Charge"):
            table = Q.QTableWidget()
            table.setAccessibleName("TP3 · " + k)
            table.setMinimumHeight(166)
            table.itemChanged.connect(self.invalidate)
            self.tables.addTab(table, k)
        box.addWidget(self.tables)
        for a, b in [
            (("Importer CSV", self.load), ("Sauver CSV", self.save)),
            (("+ Ligne", self.add), ("− Ligne", self.remove)),
        ]:
            row = Q.QHBoxLayout()
            row.addWidget(button(*a))
            row.addWidget(button(*b))
            box.addLayout(row)
        self.plate = french_spin(1, 5000, 2, "V", 230)
        self.hz = french_spin(1, 500, 2, "Hz", 50)
        self.poles = french_spin(1, 32, 0, "", 2)
        form = Q.QFormLayout()
        box.addLayout(form)
        for title, spin in zip(
            ("V simple", "Fréquence", "Paires"), (self.plate, self.hz, self.poles)
        ):
            form.addRow(title, spin)
            spin.valueChanged.connect(self.invalidate)
        box.addWidget(button("Identifier et comparer", self.calculate))
        self.resid = Q.QCheckBox("Résidus · modèle − relevé")
        self.resid.toggled.connect(lab.draw)
        box.addWidget(self.resid)
        box.addWidget(button("Charger la démo TP3", self.demo))
        box.addWidget(button("Méthode des wattmètres…", self.meters))
        self.result = None
        self.demo()

    def invalidate(self):
        self.result = None
        if self.lab.tabs.currentIndex() == 5:
            self.lab.schedule()

    def demo(self):
        for i, name in enumerate(("bench_tests_demo.csv", "load_points_demo.csv")):
            self.fill(i, paths.data_dir() / name)
        self.plate.setValue(230)
        self.hz.setValue(50)
        self.poles.setValue(2)

    def fill(self, i, path):
        text = path.read_text(encoding="utf-8-sig")
        data = (loaders.load_bench_tests if i == 0 else loaders.load_load_points)(
            path, text
        )
        rows = list(
            csv.reader(
                line
                for line in text.splitlines()
                if line.strip() and not line.startswith("#")
            )
        )
        t = self.tables.widget(i)
        t.setColumnCount(len(rows[0]))
        t.setHorizontalHeaderLabels(rows[0])
        t.setRowCount(len(rows) - 1)
        t.clearContents()
        for j, row in enumerate(rows[1:]):
            for k, val in enumerate(row):
                t.setItem(j, k, Q.QTableWidgetItem(val))
        t.resizeColumnsToContents()
        self.origin[i] = "Synthèse" if data.is_demo else "Import utilisateur"
        self.meta[i] = "".join(l + "\n" for l in text.splitlines() if l.startswith("#"))
        if data.is_demo and "# démo:" not in self.meta[i]:
            self.meta[i] += "# démo: oui\n"
        self.source.setText(" / ".join(self.origin.values()) + " · valeurs éditables")
        self.invalidate()

    def load(self):
        p, _ = Q.QFileDialog.getOpenFileName(
            self, "Table active du TP3", "", "CSV (*.csv)"
        )
        if p:
            try:
                self.fill(self.tables.currentIndex(), Path(p))
            except (ValueError, OSError) as e:
                Q.QMessageBox.warning(self, "Import", str(e))

    def add(self):
        t = self.tables.currentWidget()
        t.insertRow(t.rowCount())
        self.invalidate()

    def remove(self):
        t = self.tables.currentWidget()
        if t.currentRow() >= 0:
            t.removeRow(t.currentRow())
            self.invalidate()

    def text(self, i):
        from io import StringIO

        t = self.tables.widget(i)
        buff = StringIO()
        buff.write(self.meta[i])
        w = csv.writer(buff)
        w.writerow([t.horizontalHeaderItem(c).text() for c in range(t.columnCount())])
        for r in range(t.rowCount()):
            w.writerow(
                [
                    t.item(r, c).text().strip().replace(",", ".")
                    if t.item(r, c)
                    else ""
                    for c in range(t.columnCount())
                ]
            )
        return buff.getvalue()

    def save(self):
        p, _ = Q.QFileDialog.getSaveFileName(
            self, "Exporter la table active", "tp3.csv", "CSV (*.csv)"
        )
        if p:
            try:
                Path(p).write_text(
                    self.text(self.tables.currentIndex()), encoding="utf-8"
                )
            except OSError as e:
                Q.QMessageBox.warning(self, "Export", str(e))

    def meters(self):
        d = Q.QDialog(self)
        d.setWindowTitle("TP3 · Mesure des puissances")
        form = Q.QFormLayout(d)
        boxes = [french_spin(-1e6, 1e6, 2, "W", v) for v in (1100, -167, 0)]
        text = label(
            "Réseau équilibré · Q = √3 (W₁ − W₂) selon le câblage ME3.\n"
            "À vide déséquilibré, mesurer séparément les trois phases."
        )
        form.addRow(text)
        for i, box in enumerate(boxes, 1):
            form.addRow("W" + str(i), box)
        reading = label()
        form.addRow(reading)

        def update():
            a, b, c = (w.value() for w in boxes)
            q = sqrt(3) * (a - b)
            pf = (a + b) / np.hypot(a + b, q) if a or b else np.nan
            reading.setText(
                f"Deux · P = {a + b:.2f} W   Q = {q:.2f} var   cos φ = {pf:.4f}\n"
                f"Trois · P = {a + b + c:.2f} W"
            )

        for box in boxes:
            box.valueChanged.connect(update)
        update()
        d.exec()

    def calculate(self):
        try:
            b = loaders.load_bench_tests("banc.csv", self.text(0))
            pts = loaders.load_load_points("charge.csv", self.text(1))
            records = ident.TestRecords(
                b.dc,
                b.winding_temperature_k,
                b.no_load,
                b.locked,
                int(self.poles.value()),
                self.plate.value(),
                self.hz.value(),
                None if len({p.v_phase for p in b.no_load}) >= 2 else 0.0,
            )
            synthetic = b.is_demo or pts.is_demo

            def run(progress):
                result = ident.compare_methods(
                    records, "both", pts.points, is_demo=synthetic, progress=progress
                )
                return result, pts.points

            self.lab.tabs.setEnabled(False)
            self.lab.run(run, self.done)
            self.lab.worker.signals.failed.connect(self.failed)
        except ValueError as e:
            self.lab.status.setText(str(e))

    def failed(self, _):
        self.lab.tabs.setEnabled(True)

    def done(self, data):
        self.lab.tabs.setEnabled(True)
        self.result = data
        self.lab.finish("")
        self.lab.draw()

    def plot(self):
        lab = self.lab
        if self.result is None:
            lab.fig.text(.5, .58, "Essais à vide, rotor bloqué et en charge",
                         fontsize=14, ha="center", color=theme.color("text"))
            lab.fig.text(.5, .44, "1. Vérifiez les relevés dans Banc et Charge.\n"
                         "2. Indiquez la tension simple, la fréquence et le nombre de paires de pôles.\n"
                         "3. Choisissez Identifier et comparer pour tracer les caractéristiques.",
                         ha="center", linespacing=1.8, color=theme.color("muted"))
            lab.status.setText(
                "TP3 · compléter les deux tables puis choisir « Identifier et comparer »."
            )
            return
        result, points = self.result
        g = np.array([p.slip for p in points])
        rpm = np.array(
            [(1 - p.slip) * 60 * p.f / result.published.pole_pairs for p in points]
        )
        torque = np.array([p.torque for p in points])
        amps = np.array([p.i_line for p in points])
        axes = lab.fig.subplots(2, 2).ravel()
        residual = self.resid.isChecked()
        lab.series["Relevés · " + self.origin[1]] = dict(
            g=g, rpm=rpm, Nm=torque, A=amps
        )
        for k, ax in enumerate(axes):
            x = g if k % 2 else rpm
            if not residual:
                ax.scatter(
                    x, torque if k < 2 else amps, label=self.origin[1], s=22, zorder=4
                )
            ax.set(
                xlabel="Glissement" if k % 2 else "Vitesse (tr/min)",
                ylabel=("Δ " if residual else "")
                + ("Couple (N·m)" if k < 2 else "Courant (A)"),
            )
        for name, m in [
            ("Classique", result.classical.motor),
            ("Ajusté", result.published),
        ]:
            op = me3.cc.operating_point(
                m, g, [p.v_phase for p in points], [p.f for p in points]
            )
            shaft = op.torque - m.p_mech / op.omega_mech
            lab.series[name] = dict(g=g, rpm=rpm, Nm=shaft, A=op.i1)
            for k, ax in enumerate(axes):
                x = g if k % 2 else rpm
                y = shaft if k < 2 else op.i1
                if residual:
                    y = y - (torque if k < 2 else amps)
                j = x.argsort()
                ax.plot(x[j], y[j], label=name, marker="." if residual else None)
        axes[0].legend()
        m = result.published
        lab.status.setText(
            f"{len(g)} points   ·   R₁ {m.r1:.4f} Ω   ·   R′₂ {m.r2p:.4f} Ω   ·   "
            f"X {m.x_leak:.3f} Ω   ·   Xm {m.x_m:.3f} Ω   ·   Rf {m.r_fe:.2f} Ω   ·   Pm {m.p_mech:.2f} W"
        )
        lab.method.setText(
            "TP3 · Validation sur les données d’ajustement, sans jeu indépendant. "
            "Les valeurs importées restent déclaratives. Modifier la table puis relancer. Aucun transfert automatique."
        )
