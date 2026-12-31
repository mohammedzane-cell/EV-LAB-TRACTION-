"""Native, isolated commissioning study. Run as python -m tools.final_femm."""

import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from tools import me3_mesh
from evlab.io import cage, femm_model as fm, transfer
from evlab.core.session import td5_ex1


def inspect_mesh(folder, rows):
    from evlab.io.field_mesh import FieldMesh

    fig, axes = plt.subplots(3, 2, figsize=(10, 10), layout="constrained")
    cost, ax = plt.subplots(layout="constrained")
    for row, pair in zip(rows, axes):
        sub = folder / str(row["layers"])
        field = FieldMesh.load(sub / "field.npz")
        x, y = field.nodes.T
        b = np.linalg.norm(field.values[:, 1:3].real, axis=1)
        row["peak_snapshot_T"] = float(b.max())
        pair[0].triplot(x, y, field.elements, lw=0.25)
        pair[0].set(
            xlim=(61, 69), ylim=(-4, 4), title=f"{row['layers']} divisions visées"
        )
        im = pair[1].tripcolor(x, y, field.elements, facecolors=b, rasterized=True)
        fig.colorbar(im, ax=pair[1], label="Induction instantanée (T)")
        for a in pair:
            a.set(aspect="equal", xlabel="x (mm)", ylabel="y (mm)")
        sweep = json.loads((sub / "sweep.json").read_text())["samples"]
        ax.plot(row["elements"], sweep[0]["elapsed_s"], "o", label=str(row["layers"]))
    ax.set(xlabel="Triangles", ylabel="Durée du premier calcul (s)")
    ax.legend(title="Divisions")
    cost.savefig(folder / "cost.pdf")
    fig.savefig(folder / "mesh.pdf", dpi=225)


def main(root, resume):
    freq = np.geomspace(0.1, 128, 17).tolist()
    for attempt in range(3):
        folder = root / f"band{attempt}"
        try:
            rows = me3_mesh.run(folder, resume=resume, frequencies=freq)
            break
        except ValueError as exc:
            if "bracket" not in str(exc) or attempt == 2:
                raise
            # Extend all three meshes together, preserving the first sample frequency
            # across resolutions within a given band.
            freq = np.geomspace(freq[0] / 4, freq[-1] * 4, len(freq) + 6).tolist()
    inspect_mesh(folder, rows)
    case = fm.FemCase(material="linear", gap_layers=8)
    data = json.loads((folder / "8/sweep.json").read_text())
    plan = transfer.preview(td5_ex1(), case, cage.Cage(), data)
    record = plan.record()
    record["mesh"] = rows
    report = [
        "# Étude harmonique à rotor bloqué",
        "Comparaison locale de sensibilité sur le circuit TD5. Identité physique avec le TD5 non établie.",
        f"Résidu relatif {plan.fit['relative_residual']:.4g}, conditionnement {plan.fit['jacobian_condition']:.4g}.",
    ]
    for key in ("x_m", "x_leak", "r2p"):
        a, b = [getattr(m.motor, key) for m in (plan.original, plan.candidate)]
        report.append(
            f"{key} en Ω à 50 Hz, A {a:.5g}, B {b:.5g}, écart {100 * (b / a - 1):+.3f} %."
        )
    for key, val in rows[-1].items():
        if key.endswith("_change_pct"):
            report.append(
                f"{key} = {val}"
                if val is not None
                else f"{key} proche de zéro, voir écart absolu."
            )

    def save():
        (folder / "study.json").write_text(
            json.dumps(record, allow_nan=False, indent=2), encoding="utf8"
        )
        (folder / "summary.md").write_text("\n\n".join(report), encoding="utf8")

    save()
    for mode, speed in (("load", 1000), ("speed", 2400), ("brake", 1000)):
        print("FOC", mode, flush=True)
        runs = transfer.compare(plan, mode, speed)
        record[mode] = {name: m for name, (m, d) in runs.items()}
        fig, axes = plt.subplots(2, 2, figsize=(10, 6), layout="constrained")
        channels = [
            "rpm",
            "flux_error_Wb",
            "torque_Nm",
            "returned_J",
            "id_A",
            "iq_A",
            "voltage_limit",
        ]
        for tag, (name, (metrics, result)) in zip("ABC", runs.items()):
            d = result.data
            report.append(
                f"{mode} · {name} · erreur de flux {metrics['flux_rms_error_Wb']:.5g} Wb, retour {metrics['returned_J']:.3f} J."
            )
            np.savetxt(
                folder / f"{mode}-{tag}.csv",
                np.column_stack([d[k] for k in ["t_s"] + channels]),
                delimiter=",",
                header="t_s," + ",".join(channels),
            )
            for ax, k in zip(axes.flat, channels):
                ax.plot(d["t_s"], d[k], label=name)
                ax.set(xlabel="t (s)", ylabel=k)
        axes.flat[0].legend()
        fig.savefig(folder / f"{mode}.svg")
        save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=args.resume)
    main(args.directory, args.resume)
