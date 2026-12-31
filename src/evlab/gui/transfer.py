"""Review a locked-rotor response, then run an isolated three-way FOC comparison."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import numpy as np
from PySide6 import QtWidgets as Q

from evlab.gui.me3_lab import Charts, button, combo, label
from evlab.io import transfer


class Transfer(Charts):
    def __init__(self, studio, case, cage):
        super().__init__(studio, "Transfert des paramètres FEMM")
        self.case, self.cage, self.motor = case, cage, studio.source.motor
        self.plan = self.runs = None
        self.scenario = combo(
            [
                "Échelon de charge · 12 N·m",
                "Freinage · 1 000 tr/min",
                "Défluxage · 2 400 tr/min",
            ]
        )
        self.origin = label(
            "Choisir un balayage harmonique de la coupe active ou essayer le protocole sur un étalon."
        )
        self.left.addWidget(self.origin)
        self.left.addWidget(button("Ouvrir balayage ou étude JSON…", self.open))
        self.left.addWidget(button("Essayer l’étalon analytique", self.demo))
        self.proof = label()
        self.left.addWidget(self.proof)
        self.attest = Q.QCheckBox("J’ai vérifié la correspondance physique")
        self.left.addWidget(self.attest)
        self.left.addWidget(
            label(
                "Contrôler bobinage, tôles, cage et empilage du moteur A. Les paramètres électriques seuls ne prouvent pas l’identité de la machine."
            )
        )
        self.left.addWidget(self.scenario)
        self.apply = button("Confirmer et comparer en FOC", self.launch)
        self.apply.setProperty("role", "primary")
        self.apply.setEnabled(False)
        self.left.addWidget(self.apply)
        self.left.addWidget(button("Restaurer le moteur A", self.restore))
        self.save_btn = button("Enregistrer l’étude JSON", self.save)
        self.left.addWidget(self.save_btn)
        self.left.addStretch()
        self.stop = button("Interrompre", self.stop_run)
        self.stop.setEnabled(False)
        self.top.insertWidget(2, self.stop)
        self.table = Q.QTableWidget()
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(Q.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setMaximumHeight(170)
        self.area.insertWidget(1, self.table)
        self.scenario.currentIndexChanged.connect(self.clear_result)
        self.restore()

    def stop_run(self):
        self.cancelled = True

    def clear_result(self):
        self.runs = None
        self.fig.clear()
        self.toolbar.update()
        self.table.setRowCount(0)
        self.canvas.draw_idle()
        self.status.setText(
            "Même charge, bus, consigne et inertie. Étude locale, sans modification du moteur commun."
        )
        if self.plan:
            self.preview_plot()

    def restore(self):
        self.plan = None
        self.apply.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.attest.setChecked(False)
        self.proof.setText(
            "Fer linéaire · A crête par phase · rotor bloqué. Seule la fuite totale est identifiée. L’étude utilise une fuite en série côté entrée."
        )
        self.clear_result()
        self.origin.setText(
            f"A   /   {self.motor.source}   ·   {self.motor.pole_pairs} paires\nSélectionner une réponse complexe λA / IA (H)."
        )

    def demo(self):
        self.load(transfer.fixture(self.motor, self.case, self.cage))

    def open(self):
        path, _ = Q.QFileDialog.getOpenFileName(
            self, "Résultats harmoniques", "", "JSON (*.json)"
        )
        if path:
            try:
                if Path(path).stat().st_size > 5_000_000:
                    raise ValueError("Fichier trop volumineux.")
                data = json.loads(Path(path).read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("schema") == "evlab.me3.1":
                    if data["original"]["motor"] != vars(self.motor):
                        raise ValueError("Le moteur d’origine diffère de la session.")
                    self.scenario.setCurrentIndex(data.get("scenario", 0))
                    data = data["evidence"]
                self.load(data)
            except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
                self.restore()
                self.status.setText("Import refusé · " + str(exc))

    def load(self, data):
        self.restore()
        try:
            self.plan = transfer.preview(self.motor, self.case, self.cage, data)
        except (KeyError, ValueError, TypeError, OverflowError) as exc:
            self.status.setText("Incompatible · " + str(exc))
            return
        fixture = data["origin"] == transfer.FIXTURE
        self.attest.setVisible(not fixture)
        self.origin.setText(
            "A   /   "
            + self.motor.source
            + "\nB   /   "
            + data["origin"]
            + (
                "\nLm × 0,90   ·   Lσ × 1,15   ·   R′₂ × 1,25"
                if fixture
                else " · origine déclarée"
            )
        )
        c = self.case
        self.proof.setText(
            f"{c.winding.z} encoches   ·   {c.winding.poles} pôles   ·   pas {c.winding.y}\n"
            f"{c.turns_per_coil} spires/bobine   ·   {c.geometry.stack:g} mm   ·   {c.current:g} A crête\n"
            f"{self.cage.bars} barres   ·   Ranneau/Rbarre = {self.cage.ring_ratio:g}\n"
            f"Résidu {100 * self.plan.fit['relative_residual']:.3g} %   ·   κ(J) {self.plan.fit['jacobian_condition']:.2f}\n"
            "Fuite série à l’entrée · R′₂ équivalente supposée à 20 °C. R₁ et inertie inchangées."
        )
        self.apply.setEnabled(True)
        self.save_btn.setEnabled(True)
        self.preview_plot()

    def rows(self, head, lines):
        t = self.table
        t.setColumnCount(len(head))
        t.setHorizontalHeaderLabels(head)
        t.setRowCount(len(lines))
        for i, values in enumerate(lines):
            for j, n in enumerate(values):
                item = Q.QTableWidgetItem(
                    n if isinstance(n, str) else "—" if n is None else f"{n:.5g}"
                )
                t.setItem(i, j, item)
        t.horizontalHeader().setSectionResizeMode(
            Q.QHeaderView.ResizeMode.ResizeToContents
        )
        t.horizontalHeader().setStretchLastSection(True)

    def preview_plot(self):
        a, b = self.plan.original, self.plan.candidate
        lines = [
            (name, x, y, 100 * (y / x - 1))
            for name, x, y in (
                ("Lm (mH)", 1e3 * a.motor.l_m, 1e3 * b.motor.l_m),
                ("Fuite série (mH)", 1e3 * a.motor.l_leak, 1e3 * b.motor.l_leak),
                ("R′₂ (Ω)", a.motor.r2p, b.motor.r2p),
                ("τr (ms)", 1e3 * a.lr / a.motor.r2p, 1e3 * b.lr / b.motor.r2p),
            )
        ]
        self.rows(["Paramètre", "A · initial", "B · candidat", "Écart (%)"], lines)
        self.fig.clear()
        self.toolbar.update()
        with mpl.rc_context(self.rc):
            axes = self.fig.subplots(2, 1, sharex=True)
            samples = self.plan.evidence["samples"]
            f = np.array([r["slip_Hz"] for r in samples])
            x = np.geomspace(f.min(), f.max(), 200)
            for model, name in ((a, "A"), (b, "B ajusté")):
                m = model.motor
                z = m.l_leak + m.l_m / (1 + 2j * np.pi * x * m.l_m / m.r2p)
                for ax, y in zip(axes, [z.real, z.imag]):
                    ax.semilogx(x, y * 1000, label=name)
            for ax, col, name in zip(
                axes, ["real_H", "imag_H"], ["Partie réelle", "Partie imaginaire"]
            ):
                ax.scatter(
                    f, [1000 * r[col] for r in samples], label="Échantillons", s=14
                )
                ax.set_ylabel(name + " (mH)")
            axes[0].legend()
            axes[1].set_xlabel("Fréquence rotorique (Hz)")
        self.canvas.draw_idle()

    def launch(self):
        if self.plan.evidence["origin"] == "FEMM" and not self.attest.isChecked():
            self.status.setText(
                "Vérifier puis confirmer la correspondance de la machine."
            )
            return
        self.clear_result()
        i = self.scenario.currentIndex()
        self.stop.setEnabled(True)
        self.run(
            lambda progress: transfer.compare(
                self.plan,
                ("load", "brake", "speed")[i],
                (1000.0, 1000.0, 2400.0)[i],
                progress,
                lambda: self.cancelled,
            ),
            self.show_runs,
        )

    def finish(self, msg):
        self.stop.setEnabled(False)
        super().finish(msg)

    def show_runs(self, runs):
        self.runs = runs
        rows = []
        self.fig.clear()
        self.toolbar.update()
        with mpl.rc_context(self.rc):
            axes = self.fig.subplots(2, 2).ravel()
            for (name, (metrics, result)), style in zip(runs.items(), ("-", "--", ":")):
                d = result.data
                rows.append(
                    [name]
                    + [
                        metrics[k]
                        for k in (
                            "rise_s",
                            "overshoot_pct",
                            "flux_rms_error_Wb",
                            "peak_torque_Nm",
                            "peak_A",
                            "load_deviation_rpm",
                            "weakening_s",
                            "returned_J",
                        )
                    ]
                )
                for ax, k, unit in zip(
                    axes,
                    ["rpm", "torque_Nm", "flux_error_Wb", "returned_J"],
                    [
                        "Vitesse (tr/min)",
                        "Couple (N·m)",
                        "Erreur de flux (Wb)",
                        "Retour bus (J)",
                    ],
                ):
                    ax.plot(d["t_s"], d[k], style, label=name)
                    ax.set(xlabel="Temps (s)", ylabel=unit)
            axes[0].legend()
        self.rows(
            [
                "Essai",
                "tₘ (s)",
                "Dép. %",
                "εψ (Wb)",
                "N·m max",
                "A crête",
                "Δ tr/min",
                "Déflux. s",
                "Retour J",
            ],
            rows,
        )
        self.canvas.draw_idle()
        self.finish(
            "B · réglages A conserve l’observateur, les gains et le découplage initiaux. Réaccordé adapte les trois. Retour au bus idéal."
        )

    def save(self):
        path, _ = Q.QFileDialog.getSaveFileName(
            self, "Enregistrer la comparaison", "transfert.json", "JSON (*.json)"
        )
        if path:
            record = self.plan.record()
            record.update(
                scenario=self.scenario.currentIndex(), confirmed=bool(self.runs)
            )
            if self.runs:
                record["metrics"] = {
                    name: value[0] for name, value in self.runs.items()
                }
                from dataclasses import asdict

                record["settings"] = asdict(self.runs["A"][1].settings)
            try:
                Path(path).write_text(
                    json.dumps(record, indent=2, allow_nan=False, ensure_ascii=False),
                    encoding="utf-8",
                )
            except (OSError, ValueError) as exc:
                self.status.setText(str(exc))
