"""Lancer depuis la racine avec PYTHONPATH=src."""

from pathlib import Path
import json
import numpy as np
from evlab.io import cage, transfer as t, femm_model as fm
from evlab.core.session import td5_ex1

out = Path(__file__).resolve().parent
m = td5_ex1()
case = fm.FemCase(material="linear")
rotor = cage.Cage()
study = t.preview(m, case, rotor, t.fixture(m, case, rotor))
record = study.record()
for mode, speed in [("load", 1000), ("brake", 1000), ("speed", 2400)]:
    runs = t.compare(study, mode, speed)
    record[mode] = {name: pair[0] for name, pair in runs.items()}
    for key, v in record[mode].items():
        print(
            mode,
            key,
            *[
                round(v[k] or 0, 6)
                for k in (
                    "rise_s",
                    "flux_rms_error_Wb",
                    "load_deviation_rpm",
                    "returned_J",
                    "weakening_s",
                )
            ],
            flush=True,
        )
    d = [r.data for _, r in runs.values()]
    channels = ["rpm", "torque_Nm", "flux_error_Wb", "returned_J"]
    np.savez_compressed(
        out / (mode + ".npz"),
        t_s=d[0]["t_s"],
        **{k: np.array([r[k] for r in d]) for k in channels},
    )
    (out / "comparaison.json").write_text(
        json.dumps(record, indent=2, allow_nan=False, ensure_ascii=False)
    )
