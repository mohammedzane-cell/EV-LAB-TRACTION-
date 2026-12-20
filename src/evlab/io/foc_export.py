"""Single trace with immutable experiment settings in a versioned comment header."""
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np

from evlab.core.foc import Result


def export_trace(path, result: Result):
    cfg = result.settings
    metadata = dict(schema="evlab.rfoc.1", settings=asdict(cfg),
                    gains=asdict(cfg.gains or cfg.tuning()), metrics=result.metrics(),
                    conventions="Peak alpha-beta/dq. Positive DC power drawn. Angles in rad. Ideal averaged VSI.")
    header = json.dumps(metadata, ensure_ascii=False, allow_nan=False)
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        stream.write("# "+header+"\n"+",".join(result.data)+"\n")
        np.savetxt(stream, np.column_stack(tuple(result.data.values())), delimiter=",", fmt="%.12g")
