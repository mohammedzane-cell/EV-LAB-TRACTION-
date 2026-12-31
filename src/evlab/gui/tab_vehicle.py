"""Tab "4 · Véhicule & WLTC": the vehicle fitted to the Session motor, driven on its WLTC class (core.vehicle).

Thin view: reads the vehicle parameters, runs core.vehicle (sizing + cycle
simulation) in a QThreadPool worker and draws the results. Every number comes
from core/; this module only converts units for display (m/s → km/h, J → Wh,
W → kW, rad → %) and picks which cycle file to load.
"""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

import pyqtgraph as pg
from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QStackedWidget,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QAbstractItemView,
    QTableWidget,
    QTableWidgetItem,
    QLabel,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import numpy as np

from evlab.core import battery, drive, losses, vehicle
from evlab.core.session import Session
from evlab.gui import theme
from evlab.gui.format import fr, fr_fixed
from evlab.gui.widgets import card, chip, french_spin, KpiTile, scroll_panel, set_demo_chip
from evlab.gui.workers import CoreWorker
from evlab.io.cycles import load_cycle, wltc_file
from evlab.io.demo_data import CYCLE_FILE
from evlab.io.notes import demo_labels
from evlab.io.paths import data_dir

TITLE = "4 · Véhicule & WLTC"
LEFT_WIDTH = 300
DATA = data_dir()
KMH = 3.6  # m/s → km/h (display only)
DEFAULT_DRIVE = drive.demo_settings()  # until tab 2 sends its envelope (A16)


class VehicleTab(QWidget):
    """Tab 4: vehicle parameters → WLTC class, gear ratio, cycle energy."""

    status_message = Signal(str)
    busy = Signal(bool)
    forward_done = Signal(object)
    forward_invalidated = Signal()
    forward_inspect_requested = Signal(int)
    simulation_done = Signal(object)  # (Sizing, DriveResult, Cycle, EfficiencyMap)
    simulation_failed = Signal(str)
    battery_done = Signal(object)  # core.battery.BatteryResult or None (tab 9)
    cycle_points = Signal(object, object)  # motor shaft torque (N·m), speed (rad/s) for tab 3

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self.title = TITLE
        self.envelope: drive.Envelope | None = None
        self.emap: losses.EfficiencyMap | None = None
        self.loss_settings_provider = losses.LossSettings  # replaced by tab 3's settings()
        self.user_cycle: Path | None = None
        self.result = None
        self.stale = True
        self._worker: CoreWorker | None = None

        root = QHBoxLayout(self)
        left = QWidget()
        left.setFixedWidth(LEFT_WIDTH)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)

        demo = vehicle.demo_quadricycle()
        box = QGroupBox("Véhicule (quadricycle léger, démo)")
        form = QFormLayout(box)
        self.spin_mass = french_spin(50.0, 5e4, 0, "kg", demo.mass)
        self.spin_cxs = french_spin(0.05, 20.0, 3, "m²", demo.cx_s)
        self.spin_crr = french_spin(0.0, 0.1, 4, "", demo.crr)
        self.spin_r = french_spin(0.05, 2.0, 3, "m", demo.wheel_radius)
        self.spin_eta_g = french_spin(50.0, 100.0, 1, "%", 100 * demo.gear_efficiency)
        self.spin_aux = french_spin(0.0, 1e5, 0, "W", demo.aux_power)
        self.spin_grade = french_spin(-30.0, 30.0, 1, "%", 0.0)
        self.spin_g = french_spin(0.1, 50.0, 3, "", demo.gear_ratio)
        self.spin_g.valueChanged.connect(self._g_edited)
        self.btn_propose = QPushButton("Proposer")
        self.btn_propose.setToolTip("Rapport proposé par le dimensionnement (tout le cycle dans l'enveloppe)")
        self.btn_propose.clicked.connect(self.propose_gear)
        self.chk_regen = QCheckBox("Freinage récupératif")
        self.chk_regen.setChecked(True)
        form.addRow("Masse", self.spin_mass)
        form.addRow("Cx·S", self.spin_cxs)
        form.addRow("Crr", self.spin_crr)
        form.addRow("Rayon de roue", self.spin_r)
        form.addRow("Rendement transmission", self.spin_eta_g)
        form.addRow("Auxiliaires", self.spin_aux)
        form.addRow("Pente", self.spin_grade)
        form.addRow("Rapport G", self.spin_g)
        form.addRow("", self.btn_propose)  # own row: the label stays whole in the 300 px panel
        form.addRow(self.chk_regen)
        self.mode = QComboBox()
        self.mode.addItems(["Cycle imposé · demande", "Dynamique directe · limites"])
        self.mode.setAccessibleName("Méthode de simulation")
        lv.addWidget(self.mode)
        lv.addWidget(box)

        cyc = QGroupBox("Classe WLTC et cycle")
        cv = QVBoxLayout(cyc)
        self.lbl_class = QLabel("Classe WLTC : —")
        f = self.lbl_class.font()
        f.setBold(True)
        self.lbl_class.setFont(f)
        self.lbl_cycle = QLabel("Cycle : —")
        self.lbl_cycle.setWordWrap(True)
        self.lbl_gear = QLabel("")
        self.lbl_gear.setWordWrap(True)
        self.lbl_gear.setProperty("role", "muted")
        self.btn_cycle = QPushButton("Charger un cycle CSV…")
        self.btn_cycle.clicked.connect(self._choose_cycle)
        self.btn_class_cycle = QPushButton("Cycle de la classe")
        self.btn_class_cycle.clicked.connect(self.use_class_cycle)
        for w in (self.lbl_class, self.lbl_cycle, self.lbl_gear):
            cv.addWidget(w)
        cv.addWidget(self.btn_cycle)  # one per row: both labels stay whole in the 300 px panel
        cv.addWidget(self.btn_class_cycle)
        lv.addWidget(cyc)

        bat = QGroupBox("Batterie (pack, démo A34)")
        bf = QFormLayout(bat)
        self.spin_cells = QSpinBox()
        self.spin_cells.setRange(10, 400)
        self.spin_cells.setValue(168)
        self.spin_cells.setSuffix(" cellules")
        self.spin_cells.setToolTip("Cellules NMC en série (courbe OCV(SOC) typique, démo A34)")
        self.spin_cap = french_spin(1.0, 500.0, 1, "Ah", 10.0)
        self.spin_cap.setToolTip("Capacité d'une cellule (une branche en parallèle)")
        self.spin_soc0 = french_spin(5.0, 95.0, 0, "%", 90.0)
        self.spin_soc0.setToolTip("SOC au début du cycle (fenêtre utilisable 5 à 95 %)")
        self.lbl_pack = QLabel("")
        self.lbl_pack.setWordWrap(True)
        self.lbl_pack.setProperty("role", "hint")
        bf.addRow("En série", self.spin_cells)
        bf.addRow("Capacité cellule", self.spin_cap)
        bf.addRow("SOC initial", self.spin_soc0)
        bf.addRow(self.lbl_pack)
        for w in (self.spin_cells, self.spin_cap, self.spin_soc0):
            w.valueChanged.connect(lambda _v: self._run_battery())
        lv.addWidget(bat)
        self.battery_result: battery.BatteryResult | None = None
        self.dc_check: battery.DcLinkCheck | None = None

        self.btn_simulate = QPushButton("Simuler le cycle")
        self.btn_simulate.setMinimumHeight(34)
        self.btn_simulate.setProperty("role", "primary")
        self.btn_simulate.clicked.connect(self.simulate)
        lv.addWidget(self.btn_simulate)
        lv.addStretch(1)
        root.addWidget(scroll_panel(left))

        right = QVBoxLayout()
        self.lbl_warning = QLabel("")
        self.lbl_warning.setWordWrap(True)
        self.lbl_warning.setProperty("role", "warning")
        self.lbl_warning.setVisible(False)
        right.addWidget(self.lbl_warning)
        tiles = QHBoxLayout()
        self.tiles = {
            "distance": KpiTile("Distance cible", "km"),
            "energy": KpiTile("Énergie nette aux bornes", "Wh"),
            "whkm": KpiTile("Demande du cycle", "Wh/km"),
            "regen": KpiTile("Retour / débit demandé", "%"),
        }
        for t in self.tiles.values():
            tiles.addWidget(t)
        right.addLayout(tiles)
        plot_card, lay, head = card("Cycle : vitesse, puissances et couple moteur")
        self.chip_demo = chip("démo")
        self.chip_demo.setVisible(False)
        self.old_cycle = chip("Cycle antérieur", "alert")
        self.old_cycle.setToolTip("Le cycle affiché utilise les paramètres du dernier calcul. Relancez la simulation.")
        self.old_cycle.hide()
        head.addWidget(self.old_cycle)
        head.addWidget(self.chip_demo)
        self.plot_speed = pg.PlotWidget(title="Vitesse du véhicule")
        self.plot_power = pg.PlotWidget(title="Puissance batterie et puissance à l'arbre")
        # the motor side of the same cycle: shaft torque > 0 in traction, < 0 in regenerative braking
        self.plot_motor = pg.PlotWidget(title="Moteur : couple à l'arbre")
        for pw, ylab in ((self.plot_speed, "Vitesse (km/h)"), (self.plot_power, "Puissance (kW)"),
                         (self.plot_motor, "Couple (N·m)")):
            pw.setLabel("bottom", "Temps (s)")
            pw.setLabel("left", ylab)
            pw.showGrid(x=True, y=True, alpha=0.25)
            pw.addLegend(offset=(-10, 10))
        lay.addWidget(self.plot_speed, 1)  # the cycle on top, full width
        # what the cycle asks of the energy source, of the motor and of the battery: one page each
        self.plot_soc = pg.PlotWidget(title="Batterie : état de charge")
        self.plot_soc.setLabel("bottom", "Temps (s)")
        self.plot_soc.setLabel("left", "SOC (%)")
        self.plot_soc.showGrid(x=True, y=True, alpha=0.25)
        self.plot_soc.addLegend(offset=(-10, 10))
        self.cycle_tabs = QTabWidget()
        for pw, name in ((self.plot_power, "Puissances"), (self.plot_motor, "Couple moteur"),
                         (self.plot_soc, "Batterie")):
            page = QWidget()
            pl = QVBoxLayout(page)
            pl.setContentsMargins(0, 4, 0, 0)
            pl.addWidget(pw)
            self.cycle_tabs.addTab(page, name)
        self.balance_table = QTableWidget(0, 2)
        self.balance_table.setHorizontalHeaderLabels(["Énergie sur le cycle", "Wh"])
        self.balance_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.balance_table.verticalHeader().hide()
        self.balance_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.balance_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.cycle_tabs.addTab(self.balance_table, "Bilan du pack")
        lay.addWidget(self.cycle_tabs, 1)
        self.lbl_battery = QLabel("")
        self.lbl_battery.setWordWrap(True)
        self.lbl_battery.setProperty("role", "muted")
        lay.addWidget(self.lbl_battery)
        # one time axis for the three plots (zoom and pan included); setXLink would align them by their
        # position on screen, which is wrong for plots placed side by side
        self._syncing_x = False
        for pw in (self.plot_speed, self.plot_power, self.plot_motor, self.plot_soc):
            pw.sigXRangeChanged.connect(self._sync_time_axis)
        right.addWidget(plot_card, 1)
        from evlab.gui.forward_panel import ForwardPanel

        self.views = QStackedWidget()
        prescribed = QWidget()
        prescribed.setLayout(right)
        self.views.addWidget(prescribed)
        self.forward = ForwardPanel()
        self.forward.motor_heat.toggled.connect(self._clear_forward)
        self.forward.motor_start.valueChanged.connect(self._clear_forward)
        self.forward.initial_temperature.valueChanged.connect(self._clear_forward)
        self.forward.thermal.toggled.connect(self._clear_forward)
        self.forward.inspect_requested.connect(self.forward_inspect_requested)
        self.views.addWidget(self.forward)
        root.addWidget(self.views, 1)
        self.mode.currentIndexChanged.connect(self.views.setCurrentIndex)
        self.mode.currentIndexChanged.connect(self._mode_changed)
        self._revision = 0
        self._cycle_labels = None
        for field in (self.spin_mass, self.spin_cxs, self.spin_crr, self.spin_r, self.spin_eta_g,
                      self.spin_aux, self.spin_grade, self.spin_g, self.spin_cells, self.spin_cap, self.spin_soc0):
            field.valueChanged.connect(self._clear_forward)
        self.chk_regen.toggled.connect(self._clear_forward)
        for field in (self.spin_mass, self.spin_cxs, self.spin_crr, self.spin_r, self.spin_eta_g,
                      self.spin_aux, self.spin_grade, self.spin_g):
            field.valueChanged.connect(self.check_cycle)
        self.chk_regen.toggled.connect(self.check_cycle)
        self._g_from_user = False
        self._run_battery()  # pack values from core before any simulation

    def _sync_time_axis(self, viewbox, rng) -> None:
        """Give the other two cycle plots the time range of the one the user zoomed or panned."""
        if self._syncing_x:
            return
        self._syncing_x = True
        try:
            for pw in (self.plot_speed, self.plot_power, self.plot_motor, self.plot_soc):
                if pw.getPlotItem().getViewBox() is not viewbox:
                    pw.setXRange(float(rng[0]), float(rng[1]), padding=0)
        finally:
            self._syncing_x = False

    # --- inputs -------------------------------------------------------------------

    def vehicle(self) -> vehicle.Vehicle:
        """Core Vehicle from the fields (raises ValueError)."""
        demo = vehicle.demo_quadricycle()
        values = (self.spin_mass.value(), self.spin_cxs.value(), self.spin_crr.value(), self.spin_r.value(),
                  self.spin_eta_g.value() / 100, self.spin_aux.value())
        is_demo = values == (demo.mass, demo.cx_s, demo.crr, demo.wheel_radius, demo.gear_efficiency, demo.aux_power)
        return vehicle.Vehicle(
            mass=values[0], cx_s=values[1], crr=values[2], wheel_radius=values[3],
            gear_ratio=self.spin_g.value(), gear_efficiency=values[4], aux_power=values[5],
            regen=self.chk_regen.isChecked(), grade=math.atan(self.spin_grade.value() / 100.0),
            name=demo.name if is_demo else "véhicule", is_demo=is_demo,
        )

    def _g_edited(self, _v: float) -> None:
        self._g_from_user = True

    def on_motor_changed(self) -> None:
        self._invalidate()

    def on_envelope(self, env: drive.Envelope) -> None:
        self.envelope = env
        self.emap = None if self.emap is None or self.emap.envelope is not env else self.emap
        self._invalidate()

    def on_map(self, emap: losses.EfficiencyMap) -> None:
        self.emap = emap
        self._invalidate()

    def _mode_changed(self, index: int) -> None:
        self.btn_simulate.setText("Lancer l’essai" if index else "Simuler le cycle")
        self.btn_propose.setEnabled(not index)
        if index:
            self.lbl_gear.setText("Essai avec le rapport G affiché. Le rapport de session utilise le cycle imposé.")
        if index and self.forward.result is not None:
            self.lbl_cycle.setText(self.forward.result.requested.name)
            self.lbl_class.setText("Essai sous contraintes")
            return
        if not index and self._cycle_labels and not self.old_cycle.isHidden():
            self._cycle_labels = None
        if not index and self._cycle_labels:
            for label, value in zip((self.lbl_cycle, self.lbl_class, self.lbl_gear), self._cycle_labels):
                label.setText(value)
            return
        self.stale = True
        if self.isVisible() and self.btn_simulate.isEnabled():
            self.simulate()

    def check_cycle(self):
        if self.result is not None:
            current = self.vehicle()
            recorded = self.result[4]
            # The proposed ratio may have more digits than the three-decimal editor.
            same_ratio = abs(current.gear_ratio-recorded.gear_ratio) <= .0005
            same = same_ratio and replace(current, gear_ratio=recorded.gear_ratio) == recorded
            self.old_cycle.setVisible(not same or self.cycle_source != (self.session.motor, self.user_cycle))

    def _clear_forward(self) -> None:
        self._revision += 1
        self.forward.clear("Paramètres modifiés. Lancez un essai pour recalculer les limites.")
        self.forward_invalidated.emit()

    def _forward_ready(self, output) -> None:
        revision, result = output
        self.btn_simulate.setEnabled(True)
        self.mode.setEnabled(True)
        self.busy.emit(False)
        if revision != self._revision:
            return
        self.stale = False
        self.lbl_cycle.setText(result.requested.name)
        self.lbl_class.setText("Essai sous contraintes")
        self.forward.display(result, result.requested.name)
        self.status_message.emit("Essai sous contraintes terminé · exports CSV, Excel et PDF disponibles")
        self.forward_done.emit(result)

    def _invalidate(self) -> None:
        self._cycle_labels = None
        self._clear_forward()
        self.check_cycle()
        self.stale = True
        if self.isVisible():
            self.simulate()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        if self.stale and self.btn_simulate.isEnabled():
            self.simulate()

    def _choose_cycle(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Charger un cycle", str(DATA), "CSV (*.csv)")
        if path:
            self.load_user_cycle(path)

    def load_user_cycle(self, path) -> None:
        """Use this cycle file instead of the one of the WLTC class."""
        self.user_cycle = Path(path)
        self.simulate()

    def use_class_cycle(self) -> None:
        self.user_cycle = None
        self.simulate()

    def propose_gear(self) -> None:
        """Simulate with the gear ratio proposed by core.vehicle.size_vehicle."""
        self._g_from_user = False
        self.simulate()

    # --- computation ----------------------------------------------------------------

    def simulate(self) -> bool:
        """Start sizing + simulation in a pool thread. Returns False if the inputs are refused."""
        try:
            veh = self.vehicle()
            st = self.loss_settings_provider()
        except ValueError as exc:
            msg = f"Paramètres du véhicule invalides : {exc}"
            self.status_message.emit(msg)
            self.simulation_failed.emit(msg)
            return False
        motor = self.session.motor
        env, emap = self.envelope, self.emap
        user_cycle, use_proposed = self.user_cycle, not self._g_from_user
        dst = env.settings if env is not None else DEFAULT_DRIVE

        motor_start = self.forward.motor_start.value() if self.forward.motor_heat.isChecked() else None
        initial_pack_c = self.forward.initial_temperature.value()
        thermal_enabled = self.forward.thermal.isChecked()
        direct = self.mode.currentIndex() == 1
        pack, soc = self.pack(), self.spin_soc0.value() / 100
        self._clear_forward()
        revision = self._revision
        self.mode.setEnabled(False)
        if direct:
            self.forward.clear("Calcul des efforts disponibles et de la vitesse…")

        def job(progress):
            e = env if env is not None else drive.envelope(motor, dst)
            mp = emap if emap is not None and emap.envelope is e and emap.settings == st else None
            if mp is None:
                t, w = losses.default_grid(motor, e, st, 120, 90)
                mp = losses.efficiency_map(motor, t, w, dst, st, envelope=e)
            cls = vehicle.wltc_class_for(motor, e, st, veh)
            path = user_cycle or wltc_file(DATA, cls) or DATA / CYCLE_FILE
            cycle = load_cycle(path)
            if direct:
                from evlab.core.forward import PackThermal, simulate_forward
                return revision, simulate_forward(cycle, veh, motor, e, mp, pack, soc,
                                                  motor_initial_c=motor_start,
                                                  pack_thermal=PackThermal(initial_c=initial_pack_c) if thermal_enabled else None)
            sizing = vehicle.size_vehicle(motor, e, st, veh, cycle)
            v = replace(veh, gear_ratio=sizing.gear_ratio) if use_proposed else veh
            return sizing, vehicle.simulate(cycle, v, motor, e, mp, mp.settings), cycle, v, mp, e, motor, user_cycle, veh.gear_ratio

        worker = CoreWorker(job)
        worker.signals.finished.connect(self._forward_ready if direct else self._on_done)
        worker.signals.failed.connect(self._on_failed)
        self._worker = worker
        self.btn_simulate.setEnabled(False)
        self.busy.emit(True)
        self.status_message.emit("Simulation du cycle…")
        QThreadPool.globalInstance().start(worker)
        return True

    def _on_done(self, out) -> None:
        self.mode.setEnabled(True)
        sizing, res, cycle, veh, mp, env, motor, user_cycle, previous_ratio = out
        self.cycle_source = motor, user_cycle
        self.result = (sizing, res, cycle, mp, veh)
        self.stale = False
        self.btn_simulate.setEnabled(True)
        self.busy.emit(False)
        if veh.gear_ratio != self.spin_g.value() and self.spin_g.value() == previous_ratio:
            self.spin_g.blockSignals(True)
            self.spin_g.setValue(veh.gear_ratio)
            self.spin_g.blockSignals(False)
        self.check_cycle()
        self.lbl_class.setText(f"Classe WLTC {sizing.wltc_class} ({fr(sizing.pmr)} W/kg, "
                               f"P = {fr(sizing.rated_power / 1000)} kW)")
        official = wltc_file(DATA, sizing.wltc_class)
        note = "" if user_cycle or official else \
            f" — fichier WLTC classe {sizing.wltc_class} absent de data/, cycle démo utilisé"
        self.lbl_cycle.setText(f"Cycle : {cycle.name}{note}")
        feas = "toute la courbe dans l'enveloppe" if sizing.feasible else \
            f"aucun rapport ne tient tout le cycle (marge {fr(sizing.min_margin)})"
        self.lbl_gear.setText(f"G proposé {fr(sizing.gear_ratio)} (G max vitesse {fr(sizing.gear_ratio_max)}) : {feas}")
        self._cycle_labels = tuple(label.text() for label in (self.lbl_cycle, self.lbl_class, self.lbl_gear))
        s = res.summary
        self.tiles["distance"].set_value(fr(s.distance_m / 1000))
        self.tiles["whkm"].set_value(fr(s.wh_per_km))
        self.tiles["regen"].set_value(fr_fixed(s.regen_percent, 1))
        self.lbl_warning.setText(
            f"⚠ {s.n_outside} point(s) du cycle hors de l'enveloppe du moteur (couple ou vitesse insuffisants)"
            if s.n_outside else "")
        self.lbl_warning.setVisible(s.n_outside > 0)
        set_demo_chip(self.chip_demo, demo_labels(motor=self.session.motor, drive_settings=env.settings,
                                                  loss_settings=mp.settings, vehicle=veh, cycle=cycle))
        self._draw(res, cycle)
        self.cycle_points.emit(res.torque[res.torque > 0], res.omega[res.torque > 0])
        self._run_battery()
        self.status_message.emit(f"Cycle simulé : {fr(s.wh_per_km)} Wh/km")
        self.simulation_done.emit(self.result)

    def pack(self) -> battery.PackParams:
        """Core PackParams from the fields (démo cell, A34)."""
        return battery.demo_pack(n_series=self.spin_cells.value(), capacity_ah=self.spin_cap.value())

    def _run_battery(self) -> None:
        """Battery trajectory over the simulated cycle (core.battery), driven by its terminal power series."""
        pack = self.pack()
        self.lbl_pack.setText(f"Pack : {fr(battery.ocv(pack, 0.5))} V à 50 % de SOC, {fr(pack.energy_wh() / 1000)} kWh, "
                              f"R = {fr(pack.r)} Ω")
        if self.result is None:
            return
        _sizing, res, cycle, emap, _veh = self.result
        try:
            b = battery.simulate(pack, res.p_battery, np.diff(cycle.t), self.spin_soc0.value() / 100.0)
        except ValueError as exc:
            self.battery_result = self.dc_check = None
            self.plot_soc.clear()
            self.balance_table.setRowCount(0)
            self.tiles["energy"].set_value("—")
            self._draw_power(res, cycle)
            self.lbl_battery.setText(f"Batterie : {exc}")
            self.battery_done.emit(None)
            return
        self.battery_result = b
        energy = b.energy_balance()
        self.tiles["energy"].set_value(fr(energy.terminal_wh))
        self._draw_power(res, cycle, b)
        rows = (
            ("Demande nette du cycle", energy.requested_wh),
            ("Énergie débitée aux bornes", energy.drawn_wh),
            ("Énergie récupérée aux bornes", energy.returned_wh),
            ("Énergie nette aux bornes", energy.terminal_wh),
            ("Pertes Joule du pack", energy.loss_wh),
            ("Énergie nette prise aux cellules", energy.chemical_wh),
            ("Demande de décharge non fournie", energy.shortfall_wh),
            ("Récupération refusée", energy.refused_wh),
        )
        self.balance_table.setRowCount(len(rows))
        for row, (label, value) in enumerate(rows):
            self.balance_table.setItem(row, 0, QTableWidgetItem(label))
            self.balance_table.setItem(row, 1, QTableWidgetItem(fr(value)))
        self.plot_soc.clear()
        self.plot_soc.plot(cycle.t, 100.0 * b.soc, pen=pg.mkPen(theme.color("green"), width=2), name="SOC")
        parts = [f"Batterie : SOC {fr_fixed(100 * b.soc[0], 1)} % → {fr_fixed(100 * b.soc[-1], 1)} %",
                 f"énergie prise aux cellules {fr(energy.chemical_wh)} Wh"]
        if energy.shortfall_wh > 0 or energy.refused_wh > 0:
            parts.append(f"Cycle imposé : décharge non fournie {fr(energy.shortfall_wh)} Wh, "
                         f"récupération refusée {fr(energy.refused_wh)} Wh. Vitesse et couple imposés.")
        st = emap.settings
        modulation = (st.inverter_params.modulation if st.inverter_model == "moyen"
                      and st.inverter_params is not None else "svpwm")
        dc = battery.dc_link_check(b, vehicle.phase_voltage(res, emap), modulation)
        pwm = modulation.upper()
        self.dc_check = dc
        if dc.short_steps:
            parts.append(f"<span style='color:{theme.color('alert_fg')}'>tension du pack insuffisante pendant "
                         f"{fr(dc.short_time)} s (marge min {fr(dc.min_margin)} V) : l'onduleur ({pwm}) "
                         f"ne peut pas appliquer la tension de la carte</span>")
        elif np.isfinite(dc.min_margin):
            parts.append(f"tension DC suffisante ({pwm}, besoin max {fr(float(np.max(dc.required)))} V, "
                         f"marge min {fr(dc.min_margin)} V)")
        self.lbl_battery.setText(" · ".join(parts))
        self.battery_done.emit(b)

    def _on_failed(self, message: str) -> None:
        self.mode.setEnabled(True)
        if self.mode.currentIndex():
            self.forward.clear(message)
        self.btn_simulate.setEnabled(True)
        self.busy.emit(False)
        msg = f"Échec de la simulation : {message}"
        self.status_message.emit(msg)
        self.simulation_failed.emit(msg)

    def _draw_power(self, res: vehicle.DriveResult, cycle: vehicle.Cycle,
                    pack: battery.BatteryResult | None = None) -> None:
        """Interval averages as steps; show the terminal response when the pack limits demand."""
        self.plot_power.clear()
        self.plot_power.plot(cycle.t, res.p_shaft / 1000, stepMode="center",
                             pen=pg.mkPen(theme.color("orange"), width=1.2), name="arbre moteur")
        self.plot_power.plot(cycle.t, res.p_battery / 1000, stepMode="center",
                             pen=pg.mkPen(theme.color("blue"), width=1.5), name="demande aux bornes")
        if pack is not None and (pack.shortfall.any() or pack.regen_refused.any()):
            pen = pg.mkPen(theme.color("green"), width=2, style=Qt.PenStyle.DashLine)
            self.plot_power.plot(cycle.t, pack.p_terminal / 1000, stepMode="center", pen=pen, name="aux bornes du pack")
        self.plot_power.addLine(y=0, pen=pg.mkPen(theme.color("grey")))

    def _draw(self, res: vehicle.DriveResult, cycle: vehicle.Cycle) -> None:
        self.plot_speed.clear()
        self.plot_motor.clear()
        self.plot_speed.plot(cycle.t, cycle.v * KMH, pen=pg.mkPen(theme.color("blue"), width=2), name=cycle.name)
        if res.outside.any():
            self.plot_speed.plot(res.t[res.outside], res.v[res.outside] * KMH, pen=None, symbol="o", symbolSize=7,
                                 symbolBrush=theme.color("red"), symbolPen=None, name="hors enveloppe")
        self.plot_motor.plot(res.t, res.torque, pen=pg.mkPen(theme.color("blue"), width=1.2),
                             name="couple à l'arbre (négatif en récupération)")
        self.plot_motor.addLine(y=0, pen=pg.mkPen(theme.color("grey")))
