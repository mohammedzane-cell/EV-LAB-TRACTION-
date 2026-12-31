"""Dynamic induction drive instrument. Every view uses the same sampled trajectory."""
from __future__ import annotations

from dataclasses import replace
from threading import Event
from time import perf_counter

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QSizePolicy, QButtonGroup, QCheckBox, QComboBox, QDialog, QFileDialog,
                               QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                               QPushButton, QSlider, QSplitter, QVBoxLayout, QWidget)

from evlab.core import foc, induction
from evlab.gui import theme
from evlab.gui.foc_vectors import VectorScope
from evlab.gui.widgets import french_spin, scroll_panel
from evlab.gui.workers import CoreWorker
from evlab.io.foc_export import export_trace

# Each trace is a named channel in the exported time record.
SPEED = ("Vitesse · tr/min", ("rpm", "n"), ("ref_rpm", "n*"))
TORQUE = ("Couple · N·m", ("torque_Nm", "Ce"), ("ref_Nm", "C*"), ("load_Nm", "Charge"))
ID = ("Axe d · A", ("id_A", "id"), ("id_ref_A", "id*"))
IQ = ("Axe q · A", ("iq_A", "iq"), ("iq_ref_A", "iq*"))
FLUX = ("Flux rotor · Wb", ("rotor_Wb", "Modèle"), ("estimate_Wb", "Estimé"))
ANGLE = ("Orientation · rad", ("rotor_rad", "Modèle"), ("estimate_rad", "Estimée"))
SLIP = ("Fréquence · Hz", ("slip_Hz", "Glissement"), ("sync_Hz", "Synchrone"))
ERROR = ("Erreur vectorielle · Wb", ("flux_error_Wb", "|Δψ|"))
VOLTAGE = ("Tension · V", ("vd_V", "vd"), ("vq_V", "vq"))
CURRENT = ("Vecteur · A", ("peak_A", "|i|"), ("limit_A", "Limite"))
ABC = ("Phases · A", ("ia_A", "A"), ("ib_A", "B"), ("ic_A", "C"))
POWER = ("Bus idéal · W", ("dc_W", "Pdc"))
LIMITS = ("Limites · 0 / 1", ("voltage_limit", "U"), ("current_limit", "I"), ("weakening", "Flux"))
HEAT = ("Température · °C", ("winding_C", "Cu"), ("rotor_proxy_C", "Proxy rotor"))
PAGES = (
    ("PI vitesse", "Le PI externe demande un couple. La rampe limite la pente de la consigne.",
     (SPEED, TORQUE, ID, IQ)),
    ("Flux → id*", "Le préflux précède le couple. À haute vitesse, la réserve de tension réduit le courant d.",
     (FLUX, ID, CURRENT, LIMITS)),
    ("PI d / q", "Kp règle la rapidité. Ki corrige l’écart durable. Le retour de saturation limite l’intégrale.",
     (ID, IQ, VOLTAGE, CURRENT)),
    ("Park / Clarke", "La transformation conserve les amplitudes crête. L’axe d suit le flux rotorique estimé.",
     (ABC, ANGLE, ID, IQ)),
    ("Onduleur", "Pont moyen idéal. Pdc < 0 indique un retour vers la source idéale réversible. MLI inspecte une période.",
     (VOLTAGE, POWER, CURRENT, LIMITS)),
    ("Machine", "Le couple accélère l’inertie après déduction du frottement et de la charge signée.",
     (SPEED, TORQUE, POWER, HEAT)),
    ("Observateur", "Le modèle courant utilise iαβ et la vitesse codeur. Modifier R′₂ estimée pour étudier le déphasage.",
     (FLUX, ANGLE, ERROR, SLIP)),
)

def trace_colors():
    return ("primary", "note", "info") if theme.current() == theme.LIGHT else ("primary", "orange", "light_blue")


SCENARIOS = ("Vitesse", "Échelon de charge", "Freinage régénératif", "Inversion", "Couple")


def label(text="", role="muted"):
    widget = QLabel(text)
    widget.setWordWrap(True)
    widget.setProperty("role", role)
    return widget


def button(layout, text, action):
    obj = QPushButton(text)
    obj.clicked.connect(action)
    layout.addWidget(obj)
    return obj


class ControlPath(QWidget):
    """Clickable engineering block diagram with separate forward and measurement paths."""

    def __init__(self):
        super().__init__()
        self.group = QButtonGroup(self)
        self.setFixedHeight(96)
        for index, (title, note, _) in enumerate(PAGES):
            item = QPushButton(title, self)
            item.setToolTip(note)
            item.setCheckable(True)
            item.setAutoDefault(False)
            item.setObjectName("controlBlock")
            item.setAccessibleName(title)
            self.group.addButton(item, index)
        self.group.button(0).setChecked(True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        pitch = (self.width()-12)//5
        for k, (x, y) in enumerate(((0, 2), (0, 40), (1, 19), (2, 2), (3, 2), (4, 2), (2, 56))):
            self.group.button(k).setGeometry(12+pitch*x, y, pitch-32, 34)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        boxes = [self.group.button(j).geometry() for j in range(7)]
        speed, flux, pi, park, vsi, motor, obs = boxes
        painter.setPen(QPen(QColor(theme.color("primary")), 1.4))

        def path(coords):
            for (x, y), (u, v) in zip(coords, coords[1:]):
                painter.drawLine(x, y, u, v)
            for sign in (-1, 1):
                dx, dy = (u > x)-(u < x), (v > y)-(v < y)
                painter.drawLine(u, v, u-5*dx+sign*3*dy, v-5*dy+sign*3*dx)

        for y, dest in ((19, 29), (57, 43)):
            x = speed.right()+14
            path([(speed.right(), y), (x, y), (x, dest), (pi.left()-2, dest)])
        x = pi.right()+15
        path([(pi.right(), 29), (x, 29), (x, 19), (park.left()-2, 19)])
        path([(park.right(), 19), (vsi.left()-2, 19)])
        path([(vsi.right(), 19), (motor.left()-2, 19)])
        painter.setPen(QPen(QColor(theme.color("muted")), 1.3))
        x = motor.center().x()
        path([(x, motor.bottom()), (x, 73), (obs.right()+2, 73)])
        path([(obs.left(), 73), (pi.center().x(), 73), (pi.center().x(), pi.bottom()+2)])
        path([(park.center().x(), obs.top()), (park.center().x(), park.bottom()+2)])
        path([(x+25, motor.bottom()), (x+25, 93), (4, 93), (4, 19), (10, 19)])
        painter.drawText(vsi.left(), 66, "i abc  ·  ω codeur")
        painter.drawText(pi.right()+6, 66, "θ̂")
        painter.end()

    def seek(self, result, j):
        d = result.data
        torque = result.settings.mode == "torque"
        values = (("Couple" if torque else "PI vitesse", f"{d['ref_Nm'][j]:+.2f} N·m"),
                  ("Flux → id*", f"{d['id_ref_A'][j]:.2f} A"),
                  ("PI d / q", f"{abs(complex(d['vd_V'][j], d['vq_V'][j])):.1f} V"),
                  ("Park / Clarke", f"{d['estimate_rad'][j]:+.2f} rad"),
                  (result.settings.bridge.modulation.upper(), f"{d['dc_W'][j]/1000:+.2f} kW"),
                  ("Machine", f"{d['rpm'][j]:.0f} tr/min"),
                  ("Observateur", f"{d['estimate_Wb'][j]:.3f} Wb"))
        for k, (name, value) in enumerate(values):
            self.group.button(k).setText(name+"\n"+value)
            self.group.button(k).setAccessibleName(f"{name} {value}")


class TracePanel(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.legend = QLabel()
        self.legend.setMargin(4)
        self.legend.setWordWrap(True)
        self.legend.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.legend.setObjectName("traceLegend")
        self.plot = pg.PlotWidget()
        self.plot.setMinimumSize(100, 78)
        self.plot.showGrid(x=True, y=True, alpha=.17)
        self.plot.setLabel("bottom", "t", units="s")
        self.plot.getAxis("left").setWidth(57)
        self.plot.setMouseEnabled(x=True, y=False)
        self.plot.setMenuEnabled(True)
        self.plot.setToolTip("Clic : curseur commun · molette : zoom · clic droit : exporter la courbe")
        theme.style_plot(self.plot)
        layout.addWidget(self.legend)
        layout.addWidget(self.plot, 1)
        self.reference = self.plot.plot(pen=theme.pen("muted", 1.8, dash=True))
        self.cursor = pg.InfiniteLine(angle=90, pen=theme.pen("text", 1))
        self.plot.addItem(self.cursor, ignoreBounds=True)
        self.curves = [self.plot.plot(pen=theme.pen(color, 1.6, dash=(k == 1)))
                       for k, color in enumerate(trace_colors())]
        for curve in self.curves:
            curve.setDownsampling(auto=True, method="peak")
            curve.setClipToView(True)

    def draw(self, spec, data):
        self.spec = spec
        self.plot.setAccessibleName(spec[0])
        for curve in self.curves:
            curve.clear()
        for (name, _), curve in zip(spec[1:], self.curves):
            curve.setData(data["t_s"], data[name])
        if spec is LIMITS:
            self.plot.setYRange(-.05, 1.05, padding=0)
        else:
            self.plot.enableAutoRange(axis="y")

    def seek(self, data, index):
        title, *channels = self.spec
        values = " &nbsp; ".join(f'<span style="color:{theme.color(color)}">{text} {data[key][index]:.4g}</span>'
                          for (key, text), color in zip(channels, trace_colors()))
        ref = f" · A (tirets gris) {channels[0][1]}" if self.reference.xData is not None else ""
        self.legend.setText(f"<b>{title}</b> &nbsp; {values}{ref}")
        self.cursor.setValue(data["t_s"][index])


class FocStudio(QDialog):
    completed = Signal(object)

    def __init__(self, session, bridge, current, parent=None, winding=None):
        super().__init__(parent)
        self.setWindowTitle("EV-LAB   /   Commande vectorielle · RFOC")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.resize(1470, 870)
        self.motor = session.motor
        self.winding = winding
        self.bridge = bridge
        self.worker = self.result = self.motor_view = self.pwm_view = None
        self.fields = {}
        self.timer = QTimer(self, interval=40)
        self.timer.timeout.connect(self.tick)
        layout = QHBoxLayout(self)
        self.parameters = scroll_panel(self.editor(current))
        layout.addWidget(self.parameters)
        main = QVBoxLayout()
        layout.addLayout(main, 1)
        head = QHBoxLayout()
        main.addLayout(head)
        self.edit = button(head, "Réglages", lambda: self.parameters.setVisible(self.parameters.isHidden()))
        self.scope = QComboBox()
        self.scope.setAccessibleName("Vue scientifique ou courbe isolée")
        self.scope.addItems(["4 courbes", "Vecteurs αβ / dq"])
        self.scope.currentIndexChanged.connect(self.isolate)
        head.addWidget(self.scope)
        self.events = QComboBox()
        self.events.setAccessibleName("Atteindre le premier échantillon d’un événement")
        self.events.setToolTip("Premier échantillon de chaque événement détecté dans cet essai")
        self.events.addItem("Événements")
        self.events.activated.connect(self.jump_event)
        head.addWidget(self.events)
        head.addStretch()
        self.show_motor = QCheckBox("Labo 3D")
        self.show_motor.toggled.connect(self.toggle_motor)
        head.addWidget(self.show_motor)
        self.pwm_button = button(head, "MLI ↗", self.open_pwm)
        self.csv = button(head, "CSV…", self.export)
        self.start_button = button(head, "Simuler", self.start)
        self.start_button.setProperty("role", "primary")
        self.scope.setToolTip("Comparer les vecteurs ou isoler une courbe. Cliquez sur un bloc pour revoir les quatre courbes.")
        self.path = ControlPath()
        main.addWidget(self.path)
        self.flow = self.path.group
        self.flow.idClicked.connect(self.draw)
        self.reference = None
        self.pin_button = QPushButton("Figer A pour comparer")
        self.pin_button.setCheckable(True)
        self.pin_button.setEnabled(False)
        self.pin_button.toggled.connect(self.pin_reference)
        self.sidebar.layout().insertWidget(1, self.pin_button)
        self.feedback = label()
        self.feedback.setTextFormat(Qt.TextFormat.PlainText)
        main.addWidget(self.feedback)
        self.readings = QLabel()
        self.readings.setWordWrap(True)
        self.readings.setObjectName("studioReadout")
        main.addWidget(self.readings)
        self.split = QSplitter()
        self.split.setChildrenCollapsible(False)
        main.addWidget(self.split, 1)
        charts = self.charts = QWidget()
        self.vectors = VectorScope()
        self.split.addWidget(charts)
        grid = QGridLayout(charts)
        grid.setContentsMargins(0, 0, 0, 0)
        self.panels = [TracePanel() for _ in range(4)]
        for k, panel in enumerate(self.panels):
            grid.addWidget(panel, *divmod(k, 2))
            if k:
                panel.plot.setXLink(self.panels[0].plot)
            panel.plot.scene().sigMouseClicked.connect(lambda event, view=panel.plot: self.click(event, view))
        grid.addWidget(self.vectors, 0, 0, 2, 2)
        self.vectors.hide()
        self.bar = QSlider(Qt.Orientation.Horizontal)
        self.bar.setAccessibleName("Temps simulé")
        self.bar.valueChanged.connect(self.seek)
        self.bar.sliderPressed.connect(self.pause)
        controls = QHBoxLayout()
        main.addLayout(controls)
        self.run = button(controls, "Lecture", self.play)
        self.reset = button(controls, "Début", self.rewind)
        self.rate = QComboBox()
        self.rate.setAccessibleName("Vitesse de lecture")
        for rate in (.01, .05, .25, 1.):
            self.rate.addItem(f"× {rate:g}", rate)
        self.rate.setCurrentIndex(1)
        self.rate.currentIndexChanged.connect(self.pause)
        controls.addWidget(self.rate)
        self.stamp = QLabel()
        self.stamp.setMinimumWidth(90)
        controls.addWidget(self.bar, 1)
        controls.addWidget(self.stamp)
        button(controls, "Toute la durée", self.fit)
        self.metrics = label("", "muted")
        self.status = label()
        main.addWidget(self.metrics)
        main.addWidget(self.status)
        self.status.setText("Prêt · source idéale réversible et onduleur moyen sans pertes.")
        self.enabled_trace(False)
        for widget in [*self.fields.values(), self.scenario, self.modulation, self.auto, self.correction]:
            if isinstance(widget, QComboBox):
                widget.currentIndexChanged.connect(self.changed)
            elif isinstance(widget, QCheckBox):
                widget.toggled.connect(self.changed)
            else:
                widget.valueChanged.connect(self.changed)
        for widget in self.findChildren(QPushButton):
            widget.setAutoDefault(False)
        self.conditions()
        self.changed()
        self.draw()

    def editor(self, current):
        self.sidebar = box = QWidget()
        box.setFixedWidth(304)
        left = QVBoxLayout(box)
        m = self.motor
        info = label(f"{m.source}{' · démo' if m.is_demo else ''}   /   {2*m.pole_pairs} pôles · {m.layout}\n"
                     f"{m.v_phase:g} V eff. · {m.f_rated:g} Hz · R₁ {m.r1:.4g} Ω · R′₂ {m.r2p:.4g} Ω\n"
                     f"Lm {m.l_m*1000:.4g} mH · fuite {m.l_leak*1000:.4g} mH")
        info.setTextFormat(Qt.TextFormat.PlainText)
        left.addWidget(info)

        def group(title):
            card = QGroupBox(title)
            form = QFormLayout(card)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            left.addWidget(card)
            return form

        def number(key, name, value, low, high, unit="", digits=2):
            field = french_spin(low, high, digits, unit, value)
            field.setAccessibleName(name)
            self.fields[key] = field
            form.addRow(name, field)
            return field

        form = group("01   /   Essai")
        self.scenario = QComboBox()
        self.scenario.setAccessibleName("Scénario de commande")
        self.scenario.addItems(SCENARIOS)
        self.scenario.setCurrentIndex(1)
        self.scenario.currentIndexChanged.connect(self.conditions)
        form.addRow(self.scenario)
        number("speed_rpm", "Vitesse", 1000, -10000, 10000, "tr/min", 0)
        number("acceleration", "Rampe", 400, 0, 5000, "rad/s²", 0).setToolTip("0 = échelon de vitesse")
        number("torque_nm", "Couple", 8, -2000, 2000, "N·m")
        number("torque_slew", "Rampe C", 0, 0, 20000, "N·m/s", 0).setToolTip("0 = échelon de couple")
        number("load_nm", "Charge", 12, -1000, 1000, "N·m")
        number("event", "Événement", .8, 0, 10, "s", 3)
        number("removal", "Retrait", 1.1, 0, 10, "s", 3)
        number("duration", "Durée", 1.6, .1, 10, "s", 3)
        self.experiment = form

        form = group("02   /   Pont moyen idéal")
        self.modulation = QComboBox()
        self.modulation.addItems(["SVPWM", "SPWM"])
        self.modulation.setCurrentIndex(int(self.bridge.modulation == "spwm"))
        form.addRow("Modulation", self.modulation)
        number("v_dc", "Bus", self.bridge.v_dc, 50, 2000, "V", 0)
        number("f_sw", "Découpage", self.bridge.f_sw, 500, 100000, "Hz", 0)
        number("control_hz", "Commande", min(10000, self.bridge.f_sw), 500, 100000, "Hz", 0)
        number("substeps", "Pas / cycle", 2, 1, 32, "", 0)
        number("current_rms", "Courant eff.", current, .1, 5000, "A")
        number("torque_limit", "Plafond C", 60, .1, 5000, "N·m")
        form = group("03   /   Mécanique et flux")
        form.addRow(label("Hypothèses modifiables · fer sans pertes. Part de fuite statorique entre 0 et 1."))
        number("inertia", "Inertie J", .08, .0001, 50, "kg·m²", 4)
        number("friction", "Frottement", .012, 0., 50, "N·m·s", 4)
        number("stator_share", "Part stator", 0., 0., 1.)
        number("preflux", "Préflux", .25, .001, 3, "s", 3)
        number("flux_fraction", "Flux / nominal", 1, .05, 1.)
        number("observer_ratio", "R′₂ obs. / réf.", 1, .1, 4.)
        self.correction = QCheckBox("Corriger R′₂ observée avec T")
        self.correction.setChecked(True)
        form.addRow(self.correction)
        self.derived = label()
        form.addRow(self.derived)
        form = group("04   /   Réglage PI")
        self.auto = QCheckBox("Accord automatique")
        self.auto.setChecked(True)
        form.addRow(self.auto)
        form.addRow(label("Kp pour la rapidité, Ki pour l’erreur persistante. Boucles internes en V/A, vitesse en N·m/(rad/s). Ki par seconde."))
        for key, title in zip(foc.Gains.__dataclass_fields__, ("Kp d", "Ki d", "Kp q", "Ki q", "Kp vitesse", "Ki vitesse")):
            number(key, title, 0., 0., 1e8, "", 5)
        form = group("05   /   Protection thermique")
        form.addRow(label("Réseau démo à deux nœuds · fer comme proxy rotor. R′₂ référée à 20 °C, loi cuivre."))
        number("winding_c", "Bobinage", 20, -50, 220, "°C", 1)
        number("rotor_c", "Rotor", 20, -50, 220, "°C", 1)
        number("derate_c", "Réduction", 110, -50, 220, "°C", 1)
        number("cutoff_c", "Coupure", 155, -50, 250, "°C", 1)
        left.addStretch()
        return box

    def conditions(self):
        mode = foc.MODES[self.scenario.currentIndex()]
        for names, show in ((("torque_nm", "torque_slew"), mode == "torque"),
                            (("speed_rpm", "acceleration"), mode != "torque"),
                            (("load_nm", "removal"), mode == "load"),
                            (("event",), mode in ("load", "brake", "reverse"))):
            for key in names:
                self.experiment.setRowVisible(self.fields[key], show)

    def settings(self):
        values = {name: widget.value() for name, widget in self.fields.items()}
        machine = induction.Machine(self.motor, **{k: values.pop(k) for k in ("inertia", "friction", "stator_share")})
        gains = {key: values.pop(key) for key in foc.Gains.__dataclass_fields__}
        params = replace(self.bridge, v_dc=values.pop("v_dc"), f_sw=values.pop("f_sw"),
                         modulation=self.modulation.currentText().lower())
        values["substeps"] = int(values["substeps"])
        return foc.Settings(machine, params, mode=foc.MODES[self.scenario.currentIndex()],
                            correct_rotor=self.correction.isChecked(),
                            gains=None if self.auto.isChecked() else foc.Gains(**gains), **values)

    def changed(self):
        self.pause()
        try:
            cfg = self.settings()
        except ValueError as exc:
            self.status.setText(str(exc)+(" · courbes du dernier calcul" if self.result else ""))
            self.start_button.setEnabled(False)
            return
        self.start_button.setEnabled(True)
        for name, value in vars(cfg.tuning()).items():
            field = self.fields[name]
            field.setEnabled(not self.auto.isChecked())
            if self.auto.isChecked():
                field.blockSignals(True)
                field.setValue(value)
                field.blockSignals(False)
        m = cfg.machine
        self.derived.setText(f"Lσ {1000*m.sigma:.3f} mH · τr réf. {1000*m.lr/self.motor.r2p:.2f} ms\n"
                             f"Pas {1e6/cfg.substeps/cfg.control_hz:.2f} µs · U max {cfg.voltage_peak:.1f} V crête")
        self.status.setText("Réglages modifiés · les courbes et l’export restent ceux du dernier calcul."
                            if self.result else "Simulation prête · source idéale réversible.")

    def enabled_trace(self, enabled):
        for ctl in (self.run, self.reset, self.bar, self.csv, self.pwm_button):
            ctl.setEnabled(enabled and (ctl is not self.csv or not getattr(self, "writing", False)))

    def start(self):
        if self.worker:
            self.cancel.set()
            return
        self.pause()
        try:
            cfg = self.settings()
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        self.cancel = Event()
        self.worker = CoreWorker(foc.simulate, cfg, cancelled=self.cancel.is_set)
        self.worker.signals.progress.connect(self.progress)
        self.worker.signals.finished.connect(self.done_run)
        self.worker.signals.failed.connect(self.failed)
        self.sidebar.setEnabled(False)
        self.enabled_trace(False)
        self.start_button.setText("Annuler")
        QThreadPool.globalInstance().start(self.worker)

    def progress(self, percent):
        self.status.setText(f"Intégration du modèle dynamique   /   {percent} %")

    def idle(self):
        self.worker = None
        self.sidebar.setEnabled(True)
        self.enabled_trace(self.result is not None)
        self.start_button.setText("Simuler")

    def failed(self, message):
        self.idle()
        self.status.setText(message+(" · résultats précédents conservés" if self.result else ""))

    def done_run(self, result):
        if self.pwm_view:
            self.pwm_view.close()
        d = result.data
        warnings = []
        for name, text in (("voltage_limit", "tension saturée"), ("current_limit", "courant limité"),
                           ("torque_limit", "couple limité"), ("voltage_reserve", "réserve de tension"),
                           ("weakening", "défluxage"), ("derating", "réduction thermique"),
                           ("overcurrent", "arrêt sur surintensité · série interrompue")):
            if d[name].any():
                warnings.append(text)
        if max(d["rotor_Wb"]) > 1.01*result.settings.machine.nominal_flux:
            warnings.append("flux supérieur au nominal")
        self.result = result
        self.pin_button.setEnabled(True)
        self.events.clear()
        self.events.addItem("Événements")
        for title, active in (("Couple autorisé", (d["t_s"] >= result.settings.preflux) & d["oriented"].astype(bool)),
                              ("Charge", d["load_Nm"] != 0), ("Limite U", d["voltage_limit"]),
                              ("Limite I", d["current_limit"]), ("Limite C", d["torque_limit"]),
                              ("Défluxage", d["weakening"]), ("Retour DC", d["dc_W"] < 0),
                              ("Inversion", d["rpm"] < 0), ("Thermique", d["derating"]),
                              ("Surintensité", d["overcurrent"])):
            if np.any(active):
                self.events.addItem(title, int(np.argmax(active)))
        self.vectors.bind(result)
        self.completed.emit(result)
        self.idle()
        theme.set_role(self.status, "error" if d["overcurrent"].any() else "muted")
        self.status.setText(("Limites rencontrées · "+" · ".join(warnings)) if warnings else
                            "Calcul terminé · pont moyen sans pertes · la source idéale absorbe l’énergie renvoyée.")
        self.bar.blockSignals(True)
        self.bar.setRange(0, len(d["t_s"])-1)
        position = result.settings.event+.02 if result.settings.mode == "load" else result.settings.preflux+.1
        self.bar.setValue(int(min(position, result.settings.duration)*result.settings.control_hz))
        self.bar.blockSignals(False)
        self.draw()
        self.fit()
        metrics = result.metrics()
        def number(key, factor=1.):
            value = metrics[key]
            if value is None:
                return "—"
            return f"{value*factor:.1f}" if abs(value*factor) >= 100 else f"{value*factor:.3g}"
        unit = "N·m" if result.settings.mode == "torque" else "tr/min"
        self.metrics.setText(f"Palier   /   montée {number('rise_s',1000)} ms    ·    stabilisation ±2 % {number('settling_s',1000)} ms"
                             f"    ·    dépassement {number('overshoot_pct')} %    ·    erreur finale {number('end_error')} {unit}\n"
                             f"Essai   /   écart RMS i {number('current_rms_error_A')} A    ·    Δψ {number('flux_rms_error_Wb',1000)} mWb"
                             f"    ·    crête {number('peak_A')} A    ·    prélevé {number('drawn_J')} J    ·    restitué {number('returned_J')} J"
                             f"    ·    résidu {number('residual_J')} J")

    def jump_event(self, index):
        if self.result and index > 0:
            self.pause()
            self.fit()
            self.bar.setValue(self.events.itemData(index))
            self.events.setCurrentIndex(0)

    def isolate(self):
        index = self.scope.currentIndex()
        for k, panel in enumerate(self.panels):
            panel.setVisible(index == 0 or k == index-2)
        self.vectors.setVisible(index == 1)
        if self.result:
            self.seek(self.bar.value())
        if index != 1:
            self.feedback.setText(self.note)

    def on_theme_changed(self):
        for panel in self.panels:
            panel.cursor.setPen(theme.pen("text", 1))
            for k, (curve, role) in enumerate(zip(panel.curves, trace_colors())):
                curve.setPen(theme.pen(role, 1.6, dash=k == 1))
        if self.motor_view:
            self.motor_view.on_theme_changed()
        if self.pwm_view:
            self.pwm_view.on_theme_changed()
        if self.result:
            self.seek(self.bar.value())

    def pin_reference(self, on):
        self.reference = self.result if on else None
        self.pin_button.setText("Libérer A · courbe grise" if on else "Figer A pour comparer")
        self.draw()

    def draw(self, block=None):
        _, note, plots = PAGES[self.flow.checkedId()]
        torque = self.result and self.result.settings.mode == "torque"
        if torque and self.flow.checkedId() == 0:
            note = "Couple direct · la vitesse évolue librement. Le flux estimé fixe la conversion entre C* et iq*."
        self.note = note
        self.feedback.setText(note)
        keep = self.scope.currentIndex()
        self.scope.blockSignals(True)
        while self.scope.count() > 2:
            self.scope.removeItem(2)
        self.scope.addItems([spec[0] for spec in plots])
        self.scope.setCurrentIndex(keep if block is None else 0)
        self.scope.blockSignals(False)
        if self.result:
            for panel, spec in zip(self.panels, plots):
                panel.draw(spec[:2] if torque and spec == SPEED else spec, self.result.data)
                panel.reference.clear()
                if self.reference:
                    d = self.reference.data
                    name, label_a = panel.spec[1]
                    panel.reference.setData(d["t_s"], d[name])
                    panel.reference.setPen(theme.pen("muted", 1.8, dash=True))
                    panel.reference.setToolTip(f"Référence A · {label_a}")
        self.isolate()

    def click(self, event, view):
        if self.result and event.button() == Qt.MouseButton.LeftButton:
            self.pause()
            x = view.plotItem.vb.mapSceneToView(event.scenePos()).x()
            self.bar.setValue(round(x*self.result.settings.control_hz))

    def fit(self):
        if self.result:
            self.panels[0].plot.setXRange(0., self.result.data["t_s"][-1], padding=.01)

    def seek(self, j):
        if not self.result:
            return
        d = self.result.data
        self.path.seek(self.result, j)
        self.stamp.setText(f"{1000*d['t_s'][j]:.2f} ms")
        for panel in self.panels:
            panel.seek(d, j)
        flags = [title for key, title in (("overcurrent", "SURINTENSITÉ"), ("voltage_limit", "U max"),
                 ("current_limit", "I max"), ("weakening", "Défluxage"), ("derating", "Thermique"),
                 ("voltage_reserve", "Réserve U"), ("torque_limit", "C max")) if d[key][j]]
        if not flags:
            flags = ["Préflux" if d["t_s"][j] < self.result.settings.preflux else
                     "Flux faible" if not d["oriented"][j] else
                     "Régénération" if d["dc_W"][j] < 0 else "Traction"]
        self.readings.setText(f"<b>{' · '.join(flags)}</b>　　Ce {d['torque_Nm'][j]:+.2f} N·m　　"
                              f"ψ̂r {d['estimate_Wb'][j]:.4f} Wb　　fgl {d['slip_Hz'][j]:+.2f} Hz　　"
                              f"Pdc {d['dc_W'][j]/1000:+.3f} kW　　τr {d['tau_s'][j]*1000:.2f} ms")
        if self.scope.currentIndex() == 1:
            self.vectors.seek(self.result, j)
            self.feedback.setText(self.vectors.explanation())
        if self.motor_view and self.show_motor.isChecked():
            self.motor_view.display(self.result, j)
        if self.pwm_view and self.pwm_view.isVisible():
            self.pwm_view.follow(self.result, j)

    def rewind(self):
        self.pause()
        self.bar.setValue(0)

    def pause(self):
        self.timer.stop()
        self.run.setText("Lecture")

    def play(self):
        if self.timer.isActive():
            self.pause()
            return
        if self.bar.value() == self.bar.maximum():
            self.rewind()
        self.origin = self.bar.value()
        self.started = perf_counter()
        self.timer.start()
        self.run.setText("Pause")

    def tick(self):
        steps = (perf_counter()-self.started)*self.rate.currentData()*self.result.settings.control_hz
        self.bar.setValue(self.origin+round(steps))
        if self.bar.value() == self.bar.maximum():
            self.pause()

    def open_pwm(self):
        from evlab.gui.pwm_lab import PwmLab
        if not self.pwm_view:
            self.pwm_view = PwmLab(self.result.settings.bridge, 0, self)
            self.pwm_view.finished.connect(self.close_pwm)
        self.pwm_view.follow(self.result, self.bar.value())
        self.pwm_view.show()

    def close_pwm(self):
        self.pwm_view = None

    def toggle_motor(self, enabled):
        if enabled and self.motor_view is None:
            try:
                from evlab.gui.foc_motor import FocMotor
                self.motor_view = FocMotor(self.motor, self.winding)
                self.split.addWidget(self.motor_view)
                self.split.setSizes([660, 450])
            except (ValueError, RuntimeError, ImportError) as exc:
                self.show_motor.setChecked(False)
                self.status.setText(str(exc))
                return
        if self.motor_view:
            self.motor_view.setVisible(enabled)
            if enabled and self.width() < 1240:
                self.parameters.hide()
            if enabled and self.result:
                self.motor_view.display(self.result, self.bar.value())

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Série et paramètres", "rfoc.csv", "CSV (*.csv)")
        if path:
            result = self.result
            def write(progress):
                export_trace(path, result)
                return path
            self.writing = True
            self.csv.setEnabled(False)
            self.writer = CoreWorker(write)
            self.writer.signals.finished.connect(self.exported)
            self.writer.signals.failed.connect(self.finish_export)
            QThreadPool.globalInstance().start(self.writer)

    def exported(self, path):
        self.finish_export(f"Export terminé · {path}")

    def finish_export(self, message):
        self.writing = False
        self.csv.setEnabled(self.worker is None)
        self.status.setText(message)

    def reject(self):
        self.pause()
        if self.worker:
            self.cancel.set()
        super().reject()
