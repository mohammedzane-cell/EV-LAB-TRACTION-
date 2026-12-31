"""Tab "3 · Rendement": efficiency map η(T, Ω) of the Session motor under the drive of tab 2 (core.losses).

Thin view: reads the loss settings, runs core.losses.efficiency_map in a
QThreadPool worker, draws the contour map with % labels, the envelope overlay
and (from stage 5) the cycle points. Every number comes from core/; this module
only converts units for display (rad/s → tr/min, °C ↔ K, η → %).
The « Bilan au point » panel reads the arrays of the map at one grid point (the best point,
or the one clicked): η, P_out, P_in, I1, f and each loss term as computed by core.losses;
its bars only draw each term as a share of P_in (no number is derived from them).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import matplotlib
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from evlab.core import drive, inverter, losses
from evlab.core.session import Session
from evlab.gui import theme
from evlab.gui.format import fr, fr_fixed
from evlab.gui.widgets import card, chip, divider, french_spin, scroll_panel, section_header, set_demo_chip
from evlab.gui.workers import CoreWorker
from evlab.io.notes import demo_labels

TITLE = "3 · Rendement"
LEFT_WIDTH = 300
RPM = 60.0 / (2.0 * 3.141592653589793)  # rad/s → tr/min (display only)
T_ZERO_C = 273.15
LEVELS = (50, 60, 70, 75, 78, 80, 82, 84, 86, 88, 90, 92, 94)  # contour lines, %
DEFAULT_DRIVE = drive.demo_settings()  # until tab 2 sends its envelope (A16)
POINT_ROWS = (("torque", "Couple à l'arbre", "N·m"), ("speed", "Vitesse", "tr/min"), ("eta", "Rendement η", "%"),
              ("p_out", "Puissance utile", "W"), ("p_in", "Puissance absorbée", "W"), ("i1", "Courant I1", "A"),
              ("f", "Fréquence f", "Hz"))
LOSS_ROWS = (("p_cu1", "Cuivre stator", "P_cu1"), ("p_cu2", "Cuivre rotor", "P_cu2"), ("p_fe", "Fer", "P_fer"),
             ("p_mech", "Mécaniques", "P_méc"), ("p_inv", "Onduleur", "P_ond"))
PANEL_WIDTH = 236


class EfficiencyTab(QWidget):
    """Tab 3: loss settings → η(T, Ω) map, envelope overlay, cycle points, PNG export."""

    status_message = Signal(str)
    busy = Signal(bool)
    map_done = Signal(object)  # core.losses.EfficiencyMap
    map_failed = Signal(str)

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self.title = TITLE
        self.envelope: drive.Envelope | None = None
        self.emap: losses.EfficiencyMap | None = None
        self.cycle_points: tuple[np.ndarray, np.ndarray] | None = None
        self._worker: CoreWorker | None = None
        self.stale = True  # inputs changed since the last map; recomputed when the tab is shown

        root = QHBoxLayout(self)
        left = QWidget()
        left.setFixedWidth(LEFT_WIDTH)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)

        box = QGroupBox("Pertes")
        form = QFormLayout(box)
        self.spin_beta = french_spin(0.5, 3.0, 2, "", 1.5)
        self.spin_beta.setToolTip("Exposant de Steinmetz : P_fer ∝ f^β·B² (hypothèse A19)")
        self.spin_tw = french_spin(-40.0, 250.0, 0, "°C", 75.0)
        self.spin_tw.setToolTip("Température du bobinage pour R1 (loi du cuivre)")
        self.chk_mech = QCheckBox("Pertes mécaniques (essai à vide)")
        self.chk_mech.setChecked(True)
        self.spin_friction = french_spin(0.0, 100.0, 0, "%", 50.0)
        self.spin_friction.setToolTip("Part de p_méc ∝ Ω (frottements), le reste ∝ Ω² (ventilation) — A20")
        self.chk_inv = QCheckBox("Pertes onduleur (démo)")
        self.chk_inv.setChecked(True)
        self.spin_inv0 = french_spin(0.0, 1e4, 0, "W", 50.0)
        self.spin_invk = french_spin(0.0, 50.0, 1, "%", 2.0)
        for w in (self.spin_inv0, self.spin_invk):
            w.setToolTip("Valeurs de démonstration (A21)")
        form.addRow("Exposant β fer", self.spin_beta)
        form.addRow("Température bobinage", self.spin_tw)
        form.addRow(self.chk_mech)
        form.addRow("Part frottements", self.spin_friction)
        self.combo_inv_model = QComboBox()
        self.combo_inv_model.addItem("linéaire P₀ + k·P (A21)", "lineaire")
        self.combo_inv_model.addItem("moyen IGBT/diode (A35)", "moyen")
        self.combo_inv_model.setToolTip("Linéaire : modèle de base. Moyen : pertes de conduction et de commutation "
                                        "des IGBT et des diodes (core.inverter), limite de tension du bus continu")
        self.combo_modulation = QComboBox()
        self.combo_modulation.addItem("Vectorielle (SVPWM)", "svpwm")
        self.combo_modulation.addItem("Sinusoïdale (SPWM)", "spwm")
        self.combo_modulation.setToolTip("Tension simple efficace maximale : V_dc/√6 en SVPWM, V_dc/(2√2) en SPWM")
        self.spin_vdc = french_spin(50.0, 2000.0, 0, "V", inverter.DEMO_A35["v_dc"])
        self.spin_vdc.setToolTip("Tension nominale du bus continu du modèle moyen (démo A35)")
        self.spin_fsw = french_spin(0.5, 100.0, 1, "kHz", inverter.DEMO_A35["f_sw"] / 1000.0)
        self.spin_fsw.setToolTip("Fréquence de découpage (démo A35)")
        self.combo_inv_model.currentIndexChanged.connect(self._inverter_model_changed)
        form.addRow(self.chk_inv)
        form.addRow("Modèle onduleur", self.combo_inv_model)
        form.addRow("Onduleur fixe", self.spin_inv0)
        form.addRow("Onduleur proportionnel", self.spin_invk)
        form.addRow("Modulation", self.combo_modulation)
        form.addRow("Bus continu V_dc", self.spin_vdc)
        form.addRow("Découpage f_sw", self.spin_fsw)
        self._inverter_model_changed()
        lv.addWidget(box)

        grid = QGroupBox("Grille et affichage")
        gf = QFormLayout(grid)
        self.spin_nt = QSpinBox()
        self.spin_nt.setRange(10, 400)
        self.spin_nt.setValue(160)
        self.spin_nw = QSpinBox()
        self.spin_nw.setRange(10, 400)
        self.spin_nw.setValue(120)
        self.chk_cycle = QCheckBox("Points du cycle")
        self.chk_cycle.setEnabled(False)
        self.chk_cycle.setToolTip("Disponible avec l'onglet 4 · Véhicule & WLTC (étape 5)")
        self.chk_cycle.toggled.connect(lambda _on: self._draw())
        gf.addRow("Points en couple", self.spin_nt)
        gf.addRow("Points en vitesse", self.spin_nw)
        gf.addRow(self.chk_cycle)
        lv.addWidget(grid)

        self.lbl_drive = QLabel()
        self.lbl_drive.setWordWrap(True)
        self.lbl_drive.setProperty("role", "muted")
        lv.addWidget(self.lbl_drive)

        self.btn_compute = QPushButton("Calculer la carte")
        self.btn_compute.setMinimumHeight(34)
        self.btn_compute.setProperty("role", "primary")
        self.btn_compute.clicked.connect(self.compute)
        self.btn_png = QPushButton("Exporter PNG")
        self.btn_png.setEnabled(False)
        self.btn_png.clicked.connect(self._choose_png)
        lv.addWidget(self.btn_compute)
        lv.addWidget(self.btn_png)
        self.btn_pwm = QPushButton("Explorer la commutation MLI")
        self.btn_pwm.clicked.connect(self._open_pwm)
        lv.addWidget(self.btn_pwm)
        self.btn_foc = QPushButton("Studio FOC · moteur dynamique")
        self.btn_foc.clicked.connect(self.open_foc)
        lv.addWidget(self.btn_foc)
        lv.addStretch(1)
        root.addWidget(scroll_panel(left))

        map_card, lay, head = card("Carte de rendement η(C, n)")
        self.chip_demo = chip("démo")
        self.chip_demo.setVisible(False)
        head.addWidget(self.chip_demo)
        self.figure = Figure(figsize=(8, 6), layout="constrained")
        self.figure.set_facecolor(theme.color("plot_bg"))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setToolTip("Cliquez dans la carte : bilan de puissance au point de la grille le plus proche")
        self.canvas.mpl_connect("button_press_event", self._on_click)
        self.ax = None
        self.selected: tuple[int, int] | None = None  # grid indices (torque, speed) of « Bilan au point »
        body = QHBoxLayout()
        body.addWidget(self.canvas, 1)
        body.addWidget(self._build_point_panel())
        lay.addLayout(body, 1)
        self.lbl_best = QLabel("")
        lay.addWidget(self.lbl_best)
        root.addWidget(map_card, 1)

        self.on_motor_changed(recompute=False)

    def foc_source(self, winding=None):
        bridge = replace(inverter.demo_inverter(self.spin_vdc.value(), self.spin_fsw.value()*1000),
                         modulation=self.combo_modulation.currentData())
        return self.session.motor, bridge, self.drive_settings().i_max, winding

    def open_foc(self, *, show_motor=False, winding=None):
        if hasattr(self.window(), "show_studio"):
            self.foc = self.window().show_studio("foc")
            if show_motor and self.foc:
                self.foc.show_motor.setChecked(True)
            return self.foc
        from evlab.gui.foc_studio import FocStudio
        _, bridge, limit, winding = self.foc_source(winding)
        self.foc = FocStudio(self.session, bridge, limit, self.window(), winding)
        self.foc.show()
        self.foc.show_motor.setChecked(show_motor)
        self.foc.start()
        return self.foc

    def pwm_source(self):
        params = self.settings().inverter_params or inverter.demo_inverter()
        volts = self.session.motor.v_phase
        if self._selected_ok() and self.emap.valid[self.selected]:
            volts = float(self.emap.v[self.selected])
        return self.session.motor, params, volts

    def _open_pwm(self) -> None:
        if hasattr(self.window(), "show_studio"):
            self.window().show_studio("pwm")
            return
        from evlab.gui.pwm_lab import PwmLab
        _, params, volts = self.pwm_source()
        PwmLab(params, volts, self).show()

    def _build_point_panel(self) -> QWidget:
        """« Bilan au point »: values of the map at one grid point and the loss terms (core arrays)."""
        panel = QWidget()
        panel.setFixedWidth(PANEL_WIDTH)
        v = QVBoxLayout(panel)
        v.setContentsMargins(6, 0, 0, 0)
        v.setSpacing(4)
        v.addWidget(section_header("Bilan au point"))
        self.lbl_point_where = QLabel("—")
        self.lbl_point_where.setProperty("role", "hint")
        self.lbl_point_where.setWordWrap(True)
        v.addWidget(self.lbl_point_where)
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(3)
        self.point_values: dict[str, QLabel] = {}
        for r, (key, label, unit) in enumerate(POINT_ROWS):
            name = QLabel(label)
            name.setProperty("role", "muted")
            val = QLabel("—")
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            val.setToolTip(unit)
            grid.addWidget(name, r, 0)
            grid.addWidget(val, r, 1)
            self.point_values[key] = val
        v.addLayout(grid)
        v.addWidget(divider())
        v.addWidget(section_header("Pertes"))
        lgrid = QGridLayout()
        lgrid.setHorizontalSpacing(8)
        lgrid.setVerticalSpacing(2)
        self.loss_values: dict[str, QLabel] = {}
        self.loss_bars: dict[str, QProgressBar] = {}
        for r, (key, label, symbol) in enumerate(LOSS_ROWS):
            name = QLabel(f"{label}")
            name.setToolTip(symbol)
            val = QLabel("—")
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            bar = QProgressBar()
            bar.setObjectName("lossBar")
            bar.setRange(0, 1000)
            bar.setValue(0)
            bar.setTextVisible(False)
            bar.setToolTip(f"{symbol} : longueur = part de la puissance absorbée P_in")
            lgrid.addWidget(name, 2 * r, 0)
            lgrid.addWidget(val, 2 * r, 1)
            lgrid.addWidget(bar, 2 * r + 1, 0, 1, 2)
            self.loss_values[key] = val
            self.loss_bars[key] = bar
        v.addLayout(lgrid)
        note = QLabel("Valeurs de la carte (core.losses) au point de grille le plus proche du clic.")
        note.setProperty("role", "hint")
        note.setWordWrap(True)
        v.addWidget(note)
        v.addStretch(1)
        return panel

    def select_point(self, i: int, j: int) -> None:
        """Show « Bilan au point » for grid indices (torque i, speed j) and mark the point on the map."""
        self.selected = (i, j)
        self._fill_point_panel()
        self._draw()

    def _selected_ok(self) -> bool:
        """The selected indices exist on the current map's grid."""
        if self.emap is None or self.selected is None:
            return False
        i, j = self.selected
        return 0 <= i < len(self.emap.torque) and 0 <= j < len(self.emap.speed)

    def _fill_point_panel(self) -> None:
        emap = self.emap
        if not self._selected_ok():
            for lbl in (*self.point_values.values(), *self.loss_values.values()):
                lbl.setText("—")
            for bar in self.loss_bars.values():
                bar.setValue(0)
            self.lbl_point_where.setText("Calculez la carte, puis cliquez un point.")
            return
        i, j = self.selected
        self.point_values["torque"].setText(f"{fr(float(emap.torque[i]))} N·m")
        self.point_values["speed"].setText(f"{fr_fixed(float(emap.speed[j]) * RPM, 0)} tr/min")
        if not emap.valid[i, j]:
            self.lbl_point_where.setText("Point hors de l'enveloppe : la carte n'y a pas de valeur.")
            for key in ("eta", "p_out", "p_in", "i1", "f"):
                self.point_values[key].setText("—")
            for key in self.loss_values:
                self.loss_values[key].setText("—")
                self.loss_bars[key].setValue(0)
            return
        best = losses.best_point(emap)
        is_best = abs(best[1] - emap.torque[i]) < 1e-12 and abs(best[2] - emap.speed[j]) < 1e-12
        self.lbl_point_where.setText("Point de meilleur rendement" if is_best else "Point choisi sur la carte")
        self.point_values["eta"].setText(f"{fr_fixed(100.0 * float(emap.eta[i, j]), 1)} %")
        for key in ("p_out", "p_in"):
            self.point_values[key].setText(f"{fr(float(getattr(emap, key)[i, j]))} W")
        self.point_values["i1"].setText(f"{fr(float(emap.i1[i, j]))} A")
        self.point_values["f"].setText(f"{fr(float(emap.f[i, j]))} Hz")
        p_in = float(emap.p_in[i, j])
        for key, _label, _symbol in LOSS_ROWS:
            x = float(getattr(emap, key)[i, j])
            self.loss_values[key].setText(f"{fr(x)} W")
            self.loss_bars[key].setValue(int(round(1000 * x / p_in)) if p_in > 0 and np.isfinite(x) else 0)

    def _on_click(self, event) -> None:
        if self.emap is None or self.ax is None or event.inaxes is not self.ax or event.xdata is None:
            return
        i = int(np.argmin(np.abs(self.emap.torque - event.ydata)))
        j = int(np.argmin(np.abs(self.emap.speed * RPM - event.xdata)))
        self.select_point(i, j)

    # --- inputs -----------------------------------------------------------------

    def settings(self) -> losses.LossSettings:
        """Core LossSettings from the fields (raises ValueError)."""
        use_tw = self.spin_tw.isEnabled()
        params = None
        if self.combo_inv_model.currentData() == "moyen":
            params = replace(inverter.demo_inverter(self.spin_vdc.value(), 1000.0 * self.spin_fsw.value()),
                             modulation=self.combo_modulation.currentData())
        return losses.LossSettings(
            beta=self.spin_beta.value(),
            winding_temperature_k=self.spin_tw.value() + T_ZERO_C if use_tw else None,
            mechanical=self.chk_mech.isChecked(),
            friction_share=self.spin_friction.value() / 100.0,
            inverter=self.chk_inv.isChecked(),
            inverter_fixed_w=self.spin_inv0.value(),
            inverter_fraction=self.spin_invk.value() / 100.0,
            inverter_model=self.combo_inv_model.currentData(),
            inverter_params=params,
        )

    def _inverter_model_changed(self, _index: int = 0) -> None:
        """Only the fields of the selected inverter model are editable."""
        moyen = self.combo_inv_model.currentData() == "moyen"
        for w in (self.spin_inv0, self.spin_invk):
            w.setEnabled(not moyen)
        for w in (self.spin_vdc, self.spin_fsw, self.combo_modulation):
            w.setEnabled(moyen)
        if hasattr(self, "chip_demo"):  # not yet built during the panel's construction
            self._update_demo_chip()

    def drive_settings(self) -> drive.DriveSettings:
        return self.envelope.settings if self.envelope is not None else DEFAULT_DRIVE

    def on_motor_changed(self, recompute: bool = True) -> None:
        """Tab 1 published a motor: R1 reference temperature and p_mec come with it."""
        m = self.session.motor
        known = m.r1 > 0 and m.r1_temperature_k is not None
        self.spin_tw.setEnabled(known)
        if known:
            self.spin_tw.setValue(m.r1_temperature_k - T_ZERO_C)
        self.spin_tw.setToolTip("Température du bobinage pour R1 (loi du cuivre)" if known
                                else "R1 sans température de référence : pas de correction")
        self.chk_mech.setText(f"Pertes mécaniques (p_méc = {fr(m.p_mech)} W)")
        self._update_demo_chip()
        if recompute:
            self._invalidate()

    def on_envelope(self, env: drive.Envelope) -> None:
        """Tab 2 computed an envelope: use its drive settings and boundary, then recompute."""
        self.envelope = env
        st = env.settings
        self.lbl_drive.setText(f"Variateur (onglet 2) : {fr(st.i_max)} A, boost {fr(st.boost)} V, "
                               f"marge {fr_fixed(100 * st.margin, 0)} %, f max {fr(st.f_max)} Hz")
        self._invalidate()

    def _update_demo_chip(self, emap: losses.EfficiencyMap | None = None) -> None:
        """Démo chip from what the map depends on: motor, drive settings (A16), inverter losses (A21)."""
        if emap is not None:
            dst, st = emap.envelope.settings, emap.settings
        else:
            dst = self.drive_settings()
            try:
                st = self.settings()
            except ValueError:
                st = None
        set_demo_chip(self.chip_demo, demo_labels(motor=self.session.motor, drive_settings=dst, loss_settings=st))

    def _invalidate(self) -> None:
        """Inputs changed: recompute now if the tab is visible, otherwise when it is shown."""
        self.stale = True
        if self.isVisible():
            self.compute()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        if self.stale:
            self.compute()

    def set_cycle_points(self, torque: np.ndarray, omega: np.ndarray) -> None:
        """Operating points of a driving cycle (shaft torque N·m, speed rad/s), from stage 5."""
        self.cycle_points = (np.asarray(torque, dtype=float), np.asarray(omega, dtype=float))
        self.chk_cycle.setEnabled(True)
        self.chk_cycle.setToolTip("Points de fonctionnement du cycle")
        self._draw()

    # --- computation --------------------------------------------------------------

    def compute(self) -> bool:
        """Start core.losses.efficiency_map in a pool thread. Returns False if the inputs are refused."""
        try:
            st = self.settings()
        except ValueError as exc:
            msg = f"Paramètres de pertes invalides : {exc}"
            self.status_message.emit(msg)
            self.map_failed.emit(msg)
            return False
        motor, dst, env = self.session.motor, self.drive_settings(), self.envelope
        if env is not None and env.settings != dst:
            env = None
        n_t, n_w = self.spin_nt.value(), self.spin_nw.value()

        def job(progress):
            e = env if env is not None else drive.envelope(motor, dst)
            t, w = losses.default_grid(motor, e, st, n_t, n_w)
            return losses.efficiency_map(motor, t, w, dst, st, envelope=e)

        worker = CoreWorker(job)
        worker.signals.finished.connect(self._on_done)
        worker.signals.failed.connect(self._on_failed)
        self._worker = worker
        self.btn_compute.setEnabled(False)
        self.busy.emit(True)
        self.status_message.emit(f"Calcul de la carte {n_t} × {n_w}…")
        QThreadPool.globalInstance().start(worker)
        return True

    def _on_done(self, emap: losses.EfficiencyMap) -> None:
        self.emap = emap
        self.selected = None  # indices of the previous map are not valid on a new grid
        self.stale = False
        self.btn_compute.setEnabled(True)
        self.btn_png.setEnabled(True)
        self.busy.emit(False)
        self._draw()
        self._update_demo_chip(emap)
        eta, t, w = losses.best_point(emap)
        k = int(np.nanargmax(emap.eta))
        self.selected = tuple(int(x) for x in np.unravel_index(k, emap.eta.shape))  # same point as best_point
        self._fill_point_panel()
        self._draw()
        self.lbl_best.setText(f"Rendement max {fr_fixed(100 * eta, 1)} % à {fr(t)} N·m, "
                              f"{fr_fixed(w * RPM, 0)} tr/min (rendement chaîne onduleur + moteur, arbre)")
        self.status_message.emit("Carte de rendement calculée")
        self.map_done.emit(emap)

    def _on_failed(self, message: str) -> None:
        self.btn_compute.setEnabled(True)
        self.busy.emit(False)
        msg = f"Échec du calcul de la carte : {message}"
        self.status_message.emit(msg)
        self.map_failed.emit(msg)

    # --- drawing and export ---------------------------------------------------------

    def _draw(self) -> None:
        """Draw the map with the matplotlib colours of the current theme."""
        with matplotlib.rc_context(theme.mpl_rc()):
            self.figure.set_facecolor(theme.color("plot_bg"))
            self._draw_map()

    def on_theme_changed(self) -> None:
        self._draw()

    def _draw_map(self) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot()
        self.ax = ax
        emap = self.emap
        if emap is None:
            ax.set_axis_off()
            self.canvas.draw_idle()
            return
        n = emap.speed * RPM
        eta = 100.0 * emap.eta
        filled = ax.contourf(n, emap.torque, eta, levels=np.arange(0, 101, 2.5), cmap="viridis", extend="neither")
        levels = [lv for lv in LEVELS if np.nanmin(eta) < lv < np.nanmax(eta)]
        if levels:
            lines = ax.contour(n, emap.torque, eta, levels=levels, colors="white", linewidths=0.8)
            ax.clabel(lines, fmt=lambda v: f"{fr_fixed(v, 0)} %", fontsize=8)
        self.figure.colorbar(filled, ax=ax, label="Rendement (%)")
        env = emap.envelope
        ax.plot(env.omega * RPM, losses.shaft_torque_limit(self.session.motor, env, emap.settings),
                color=theme.color("red"), linewidth=2, label="enveloppe (couple à l'arbre)")
        if self.chk_cycle.isChecked() and self.cycle_points is not None:
            t, w = self.cycle_points
            ax.scatter(w * RPM, t, s=6, color=theme.color("orange"), alpha=0.6, label="points du cycle")
        if self._selected_ok():
            i, j = self.selected
            ax.plot([n[j]], [emap.torque[i]], marker="+", markersize=14, markeredgewidth=1.8,
                    color=theme.color("text"), linestyle="none", label="point du bilan")
        demo = " (démo)" if self.session.motor.is_demo else ""
        ax.set_title(f"{self.session.motor.source}{demo}", fontsize=8.5, loc="left", color=theme.color("muted"))
        ax.set_xlabel("Vitesse (tr/min)")
        ax.set_ylabel("Couple à l'arbre (N·m)")
        # legend under the figure (constrained layout makes room): never over the map nor the title
        self.figure.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncol=3, fontsize=8,
                           frameon=False, handlelength=1.6)
        ax.set_ylim(0, float(emap.torque[-1]))
        ax.set_xlim(0, float(n[-1]))
        self.canvas.draw_idle()

    def _choose_png(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Exporter la carte", "carte_rendement.png", "PNG (*.png)")
        if path:
            self.export_png(path)

    def export_png(self, path) -> None:
        """Save the current map as a PNG (150 dpi)."""
        self.figure.savefig(str(path), dpi=150)
        self.status_message.emit(f"Carte exportée : {path}")
