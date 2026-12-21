"""Inspector of the ideal switching states of a two-level three-phase inverter."""

from dataclasses import replace
from math import radians

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QLabel, QVBoxLayout, QHBoxLayout, QSlider

from evlab.core import inverter
from evlab.gui import theme
from evlab.gui.format import fr
from evlab.gui.widgets import french_spin, enable_plot_focus


class PwmLab(QDialog):
    """Inspect a held voltage vector at the switching frequency of the selected inverter."""

    def __init__(self, params, phase_rms, parent=None):
        super().__init__(parent)
        self.params = params
        self.held = None
        self.setWindowTitle("Laboratoire MLI · Onduleur triphasé")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.resize(960, 670)
        layout = QVBoxLayout(self)
        model = QLabel("Pont idéal à deux niveaux · étoile isolée · commandes complémentaires sans temps mort. "
                       "La référence est maintenue pendant une période de découpage.")
        model.setWordWrap(True)
        layout.addWidget(model)
        form = QFormLayout()
        layout.addLayout(form)
        self.modulation = QComboBox()
        self.modulation.addItem("Sinusoïdale (SPWM)", "spwm")
        self.modulation.addItem("Vectorielle symétrique (SVPWM)", "svpwm")
        self.modulation.setCurrentIndex(self.modulation.findData(params.modulation))
        self.bus = french_spin(50, 2000, 1, "V", params.v_dc)
        self.frequency = french_spin(0.5, 100, 1, "kHz", params.f_sw / 1000)
        self.voltage = french_spin(0, 2000, 2, "V", phase_rms)
        self.angle = french_spin(-180, 180, 1, "°", 15)
        for name, field in (("Modulation", self.modulation), ("Bus continu", self.bus),
                            ("Découpage", self.frequency), ("Tension simple efficace demandée", self.voltage),
                            ("Angle électrique", self.angle)):
            form.addRow(name, field)
        self.gates = pg.PlotWidget()
        self.phase = pg.PlotWidget()
        self.phase.setXLink(self.gates)
        self.gates.setLabel("left", "Commandes hautes")
        self.gates.getAxis("left").setTicks([[(0, "A"), (2, "B"), (4, "C")]])
        self.phase.setLabel("left", "Phase A / neutre", units="V")
        self.phase.setLabel("bottom", "Temps", units="µs")
        charts = QHBoxLayout()
        traces = QVBoxLayout()
        charts.addLayout(traces, 3)
        self.vector = pg.PlotWidget(title="Plan αβ · état et moyenne")
        self.vector.setAspectLocked()
        self.vector.setLabel("left", "β", units="V")
        self.vector.setLabel("bottom", "α", units="V")
        charts.addWidget(self.vector, 2)
        layout.addLayout(charts, 1)
        self.step = QSlider(Qt.Orientation.Horizontal)
        self.step.setAccessibleName("État de commutation")
        self.step.valueChanged.connect(self.inspect)
        self.readout = QLabel()
        self.readout.setWordWrap(True)
        layout.addWidget(self.step)
        layout.addWidget(self.readout)
        for plot in (self.gates, self.phase):
            plot.showGrid(x=True, y=True, alpha=.15)
            traces.addWidget(plot, 1)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        for field in (self.bus, self.frequency, self.voltage, self.angle):
            field.valueChanged.connect(self.refresh)
        self.modulation.currentIndexChanged.connect(self.refresh)
        for plot in (self.gates, self.phase, self.vector):
            enable_plot_focus(plot)
        self.on_theme_changed()

    def on_theme_changed(self):
        for plot in (self.gates, self.phase, self.vector):
            theme.style_plot(plot)
        self.refresh()

    def follow(self, result, index):
        """Inspect the exact voltage command, without rounding to editor precision."""
        from math import atan2, degrees, hypot, sqrt
        d = result.data
        x, y = d["v_alpha_V"][index], d["v_beta_V"][index]
        self.held = result, index
        for widget in (self.modulation, self.bus, self.frequency, self.voltage, self.angle):
            widget.setEnabled(False)
        for widget, value in ((self.voltage, hypot(x, y)/sqrt(2)), (self.angle, degrees(atan2(y, x)))):
            widget.blockSignals(True)
            widget.setValue(value)
            widget.blockSignals(False)
        self.setWindowTitle(f"FOC   /   MLI idéale à {1000*d['t_s'][index]:.2f} ms")
        self.refresh()

    def refresh(self):
        params = replace(self.params, v_dc=self.bus.value(), f_sw=self.frequency.value() * 1000,
                         modulation=self.modulation.currentData())
        self.gates.clear()
        self.phase.clear()
        self.vector.clear()
        self.wave = None
        self.step.setEnabled(False)
        self.readout.clear()
        if self.held is None and self.voltage.value() > inverter.max_phase_voltage(params):
            self.summary.setText(f"Référence hors plage linéaire. Maximum à ce bus et dans ce mode : "
                                 f"{fr(inverter.max_phase_voltage(params))} V efficaces par phase.")
            return
        wave = (self.held[0].pwm(self.held[1]) if self.held else
                inverter.switching_period(params, self.voltage.value(), radians(self.angle.value())))
        self.wave = wave
        self.step.setEnabled(True)
        self.step.setRange(0, len(wave.upper_gates) - 1)
        x = wave.edges * 1e6
        for j, colour in enumerate(("blue", "orange", "green")):
            self.gates.plot(x, 2 * j + wave.upper_gates[:, j], stepMode="center",
                            pen=pg.mkPen(theme.color(colour), width=2))
        self.phase.plot(x, wave.phase_v[:, 0], stepMode="center", pen=pg.mkPen(theme.color("blue"), width=2))
        self.phase.addLine(y=wave.mean_phase_v[0], pen=pg.mkPen(theme.color("orange"),
                           style=Qt.PenStyle.DashLine))
        self.summary.setText(f"Tensions simples moyennes sur la période · A {fr(wave.mean_phase_v[0])} V  ·  "
                             f"B {fr(wave.mean_phase_v[1])} V  ·  C {fr(wave.mean_phase_v[2])} V")

        self.markers = [plot.addLine(x=0, pen=theme.pen("primary", 1.3)) for plot in (self.gates, self.phase)]
        self.inspect()

    def inspect(self):
        wave = self.wave
        if wave is None or not hasattr(self, "markers"):
            return
        k = self.step.value()
        start, end = wave.edges[k:k + 2] * 1e6
        for marker in self.markers:
            marker.setValue((start + end) / 2)
        gates = "".join(str(int(value)) for value in wave.upper_gates[k])
        self.vector.clear()
        hexagon = np.array([inverter.active_vector(i, self.bus.value()) for i in (1, 2, 3, 4, 5, 6, 1)])
        self.vector.plot(*hexagon.T, pen=theme.pen("muted", 1), symbol="o", symbolSize=5)
        state, mean = inverter.space_vector([wave.phase_v[k], wave.mean_phase_v])
        for (x, y), colour in ((state, "orange"), (mean, "primary")):
            self.vector.plot([0, x], [0, y], pen=theme.pen(colour, 2.5),
                             symbol="o", symbolBrush=theme.color(colour), symbolSize=7)
        self.readout.setText(f"Commandes hautes ABC · {gates}     {fr(start)} → {fr(end)} µs     "
                             f"État orange ({fr(state[0])}, {fr(state[1])}) V     "
                             f"Moyenne cyan ({fr(mean[0])}, {fr(mean[1])}) V")
