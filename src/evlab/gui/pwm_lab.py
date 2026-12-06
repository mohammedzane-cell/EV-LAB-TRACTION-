"""Inspector of the ideal switching states of a two-level three-phase inverter."""

from dataclasses import replace
from math import radians

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QLabel, QVBoxLayout

from evlab.core import inverter
from evlab.gui import theme
from evlab.gui.format import fr
from evlab.gui.widgets import french_spin


class PwmLab(QDialog):
    """Inspect a held voltage vector at the switching frequency of the selected inverter."""

    def __init__(self, params, phase_rms, parent=None):
        super().__init__(parent)
        self.params = params
        self.setWindowTitle("Laboratoire MLI · Onduleur triphasé")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.resize(760, 620)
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
        for plot in (self.gates, self.phase):
            plot.showGrid(x=True, y=True, alpha=.15)
            layout.addWidget(plot, 1)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        for field in (self.bus, self.frequency, self.voltage, self.angle):
            field.valueChanged.connect(self.refresh)
        self.modulation.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        params = replace(self.params, v_dc=self.bus.value(), f_sw=self.frequency.value() * 1000,
                         modulation=self.modulation.currentData())
        self.gates.clear()
        self.phase.clear()
        if self.voltage.value() > inverter.max_phase_voltage(params):
            self.summary.setText(f"Référence hors plage linéaire. Maximum à ce bus et dans ce mode : "
                                 f"{fr(inverter.max_phase_voltage(params))} V efficaces par phase.")
            return
        wave = inverter.switching_period(params, self.voltage.value(), radians(self.angle.value()))
        x = wave.edges * 1e6
        for j, colour in enumerate(("blue", "orange", "green")):
            self.gates.plot(x, 2 * j + wave.upper_gates[:, j], stepMode="center",
                            pen=pg.mkPen(theme.color(colour), width=2))
        self.phase.plot(x, wave.phase_v[:, 0], stepMode="center", pen=pg.mkPen(theme.color("blue"), width=2))
        self.phase.addLine(y=wave.mean_phase_v[0], pen=pg.mkPen(theme.color("orange"),
                           style=Qt.PenStyle.DashLine))
        self.summary.setText(f"Tensions simples moyennes sur la période · A {fr(wave.mean_phase_v[0])} V  ·  "
                             f"B {fr(wave.mean_phase_v[1])} V  ·  C {fr(wave.mean_phase_v[2])} V")
