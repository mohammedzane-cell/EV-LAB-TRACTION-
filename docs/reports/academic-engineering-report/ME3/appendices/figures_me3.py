"""Recalculs directs, sans accès au solveur."""

from dataclasses import replace
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from evlab.core import me3

root = Path(__file__).resolve().parents[1]
figures = root / "figures"
data = root / "appendices"
plt.rcParams.update(
    {
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#8696a8",
        "axes.grid": True,
        "grid.alpha": 0.24,
        "lines.linewidth": 1.45,
        "axes.prop_cycle": plt.cycler(color=["#195895", "#ce6611", "#008277"]),
    }
)


def save(fig, key):
    for ext in ["pdf", "png"]:
        fig.savefig(figures / f"{key}.{ext}", dpi=275)
    plt.close(fig)


def store(name, series):
    np.savetxt(
        data / (name + ".csv"),
        np.column_stack(list(series.values())),
        delimiter=",",
        header=",".join(series),
    )


s = me3.Study(me3.example(1), True, rh=2.0)
for key in ("Direct", "Y-Δ", "Réduit", "Paliers", "Rhéostat"):
    a = me3.start(s, key, delta_rated=True, lower=90)
    store("depart-" + key, a)

fig, axes = plt.subplots(2, 2, figsize=(7.35, 4.15), layout="constrained", sharex=True)
for ax, key, title in zip(
    axes.flat,
    ["Rh_ohm", "Nm", "rpm", "J_Rh"],
    [
        "Résistance externe (Ω)",
        "Couple (N·m)",
        "Vitesse (tr/min)",
        "Énergie externe (J)",
    ],
):
    for name, style in zip(["Paliers", "Rhéostat"], ["-", "--"]):
        a = me3.start(s, name, lower=90)
        ax.plot(a["s"] * 1000, a[key], style, label=name)
        for j in np.where(np.diff(a["Rh_ohm"]) < 0)[0]:
            ax.axvline(a["s"][j] * 1000, color="#65758c", ls=":", lw=0.8)
    ax.set_ylabel(title)
for ax in axes[1]:
    ax.set_xlabel("Temps (ms)")
axes[0, 1].legend(frameon=False, fontsize=8)
save(fig, "paliers")

fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.72), layout="constrained")
base = me3.Study(me3.example(1))
for a, name, style in zip(
    [base, replace(base, hz=25, vf=True), replace(base, hz=75, vf=True)],
    ["50 Hz", "25 Hz", "75 Hz"],
    ["-", "--", "-."],
):
    g = np.linspace(0, 1, 801)
    d = a.curves(g)
    store(f"vf-{int(a.frequency)}", d)
    axes[0].plot(d["rpm"], d["Nm"], style, label=name)
    axes[1].plot(g, d["A"], style, label=name)
    if a.critical <= 1:
        axes[0].scatter(
            (1 - a.critical) * a.sync * 30 / np.pi,
            a.op(a.critical).torque,
            s=20,
            color=axes[0].lines[-1].get_color(),
        )
axes[0].set(xlabel="Vitesse (tr/min)", ylabel="Couple (N·m)")
axes[1].set(xlabel="Glissement", ylabel="Courant de phase (A)")
axes[0].legend(frameon=False)
save(fig, "famille")
fig, axes = plt.subplots(2, 2, figsize=(7.35, 4.34), layout="constrained")
for ax, case, k, y in zip(
    axes.flat,
    ["load", "load", "speed", "brake"],
    ["rpm", "flux_error_Wb", "rpm", "returned_J"],
    ["Vitesse (tr/min)", "Écart de flux (Wb)", "Vitesse (tr/min)", "Retour au bus (J)"],
):
    a = np.load(root / (case + ".npz"))
    for v, label, style in zip(
        a[k], ["A", "B, réglages A", "B réaccordé"], ["-", "--", ":"]
    ):
        ax.plot(a["t_s"], v, style, label=label)
    if case == "load":
        ax.axvspan(0.8, 1.1, color="#647e99", alpha=0.1)
    ax.set(xlabel="Temps (s)", ylabel=y)
axes[0, 0].set(xlim=(0.77, 1.24), ylim=(985, 1016))
axes[0, 0].legend(fontsize=7, frameon=False, ncol=3, loc="upper left")
save(fig, "accord")
fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.24), layout="constrained")
ref = np.loadtxt(data / "tp3-Relevés.csv", delimiter=",")
for key in ["Classique", "Ajusté"]:
    err = np.loadtxt(data / f"tp3-{key}.csv", delimiter=",") - ref
    print(key, np.sqrt(np.mean(err[:, 2:] ** 2, axis=0)))
    for j, ax in enumerate(axes):
        ax.plot(ref[:, 0], err[:, 2 + j], ".-", label=key)
        ax.set(
            xlabel="Glissement",
            ylabel=["Écart de couple (N·m)", "Écart de courant (A)"][j],
        )
axes[0].legend(frameon=False, fontsize=8)
save(fig, "residus")
