"""FEMM planar harmonic elements. Preserve phasors and unsmoothed element values."""
from dataclasses import dataclass
import hashlib
import json

import numpy as np

CHANNELS = {"A": (0, "Wb/m"), "Bx": (1, "T"), "By": (2, "T"),
            "Hx": (5, "A/m"), "Hy": (6, "A/m"), "Je": (7, "MA/m²"), "Js": (8, "MA/m²")}
REGIONS = {1: "Air", 2: "Cu", 3: "Fer", 4: "Al"}


@dataclass
class FieldMesh:
    nodes: np.ndarray
    elements: np.ndarray
    groups: np.ndarray
    values: np.ndarray
    metadata: dict

    def __post_init__(self):
        n = len(self.elements)
        if (not n or self.nodes.shape != (len(self.nodes), 2) or self.elements.shape != (n, 3)
                or self.groups.shape != (n,) or self.values.shape != (n, len(CHANNELS))
                or self.elements.dtype.kind not in "iu" or self.elements.min() < 0
                or self.elements.max() >= len(self.nodes) or not np.isin(self.groups, list(REGIONS)).all()
                or not np.isfinite(self.nodes).all() or not np.isfinite(self.values).all()):
            raise ValueError("Maillage ou champs incompatibles")
        a, b, c = self.nodes[self.elements].transpose(1, 0, 2)
        u, v = b-a, c-a
        if np.any(np.abs(u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]) < 1e-14):
            raise ValueError("Triangle dégénéré")

    def component(self, name, part, angle_deg=0.):
        """Peak phasors, positive-time convention. Phase of zero is undefined."""
        z = self.values[:, list(CHANNELS).index(name)]
        if part == "Instantané":
            return np.real(z*np.exp(1j*np.deg2rad(angle_deg)))
        if part == "Phase":
            return np.where(abs(z) > 0, np.angle(z, deg=True), np.nan)
        return {"Module": np.abs, "Réel": np.real, "Imaginaire": np.imag}[part](z)

    def save(self, path):
        np.savez_compressed(path, nodes=self.nodes, elements=self.elements, groups=self.groups,
                            values=self.values, metadata=json.dumps(self.metadata, allow_nan=False))

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            meta = json.loads(str(data["metadata"]))
            if not isinstance(meta, dict) or meta.get("schema") != 1 or not 0 < float(meta.get("Hz", 0)):
                raise ValueError("Métadonnées FEM absentes")
            return cls(data["nodes"], data["elements"], data["groups"], data["values"], meta)


def extract(femm, model, hz, settings):
    """Read native 1-based topology and point values at each element centroid."""
    femm.mo_smooth("off")
    nodes = np.asarray([femm.mo_getnode(i+1) for i in range(int(femm.mo_numnodes()))], float)
    n = int(femm.mo_numelements())
    connectivity = np.empty((n, 3), int)
    groups = np.empty(n, int)
    values = np.empty((n, len(CHANNELS)), complex)
    for k in range(n):
        row = femm.mo_getelement(k+1)
        connectivity[k] = np.asarray(row[:3], int) - 1
        groups[k] = row[6]
        sample = femm.mo_getpointvalues(row[3], row[4])
        values[k] = [sample[index] for index, _ in CHANNELS.values()]
    return FieldMesh(nodes, connectivity, groups, values,
                     {"schema": 1, "Hz": hz, "settings": settings,
                      "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest()})
