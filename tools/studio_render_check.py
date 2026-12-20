"""Exercise the installed Studio on a real RHI. The analytic test disk is never FEMM evidence."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
from scipy.spatial import Delaunay
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from evlab.core.winding import Winding
from evlab.gui import theme
from evlab.gui.em_geometry import machine
from evlab.gui.fem_view import FemDialog
from evlab.io import femm_model as fm
from evlab.io.cage import Cage
from evlab.io.field_mesh import FieldMesh


def analytic_disk(path):
    """Bx = (x + jy)/100 T at centroids, x,y in mm, for display qualification only."""
    a = np.arange(100)*np.pi/50
    rings = np.arange(5, 101, 5)[:, None, None]*np.column_stack((np.cos(a), np.sin(a)))
    nodes = np.vstack([[0., 0.], rings.reshape(-1, 2)])
    tri = Delaunay(nodes).simplices
    x, y = nodes[tri].mean(axis=1).T
    data = np.zeros((len(x), 7), complex)
    data[:, 1] = (x+1j*y)/100
    settings = dict(case=fm._case_dict(fm.FemCase(material="linear")), cage=asdict(Cage()))
    mesh = FieldMesh(nodes, tri, np.full(len(x), 3), data, dict(schema=1, Hz=2., settings=settings))
    mesh.save(path)


def run(out):
    app = QApplication.instance() or QApplication([])
    theme.apply(app, "dark")
    out.mkdir(parents=True, exist_ok=True)
    source = FemDialog(None, Winding(72, 8, 3, 7))
    studio = source.open_studio()
    studio.resize(1530, 890)
    studio.enable_cage.setChecked(True)
    studio.controls["bars"].setValue(44)
    case, cage = studio.design()
    report = {"platform": app.platformName(), "checks": {}}
    for detail in (False, True):
        times = []
        for _ in range(5):
            start = perf_counter()
            parts = machine.__wrapped__(case, cage, 15, detail)
            times.append(1000*(perf_counter()-start))
        report["normal" if detail else "eco"] = dict(triangles=sum(p.mesh.n_triangles for p in parts),
                                                    median_build_ms=round(median(times), 3))
    studio.show_3d.setChecked(True)
    panel = studio.inspector
    if not panel or not panel.available:
        raise RuntimeError("Qt Quick 3D unavailable")
    checks = report["checks"]

    def capture(name):
        QTest.qWait(450)
        if not studio.grab().save(str(out/f"{name}.png")):
            raise OSError(name)

    def project(x, y, z):
        v = panel.view.rootObject().project(float(x), float(y), float(z))
        return QPoint(round(v.x()), round(v.y()))

    def click(x, y, z=75):
        QTest.qWait(300)
        QTest.mouseClick(panel.view, Qt.LeftButton, Qt.NoModifier, project(x, y, z))
        QTest.qWait(150)

    panel.cut.setValue(15)
    studio.select(studio.tree.topLevelItem(0).child(22))
    checks["tree_to_scene"] = panel.bridge.selected == "top_22"
    capture("studio_cut")
    panel.copper.setChecked(True)
    panel.opening.setValue(100)
    panel.ortho.setChecked(True)
    capture("studio_exploded")
    checks["explode"] = panel.bridge.explode == 1.
    panel.copper.setChecked(False)
    panel.camera.setCurrentIndex(3)
    click(79.5, 0)
    checks["layer"] = panel.bridge.selected == "bottom_0" and "Basse" in studio.probe.text()
    click(60.5, 0)
    checks["bar"] = panel.bridge.selected == "bar_0" and "Barre 1" in studio.probe.text()
    capture("studio_section")
    studio.record = fm.load_cache(next(p for p in fm.cached_runs() if p.name == "m19_18A_10sp_y7_12im"))
    studio.mode.setCurrentIndex(1)
    click(0, 64.75, 75.1)
    checks["archive_probe"] = bool(panel.bridge.probe and abs(panel.bridge.probe[0]) < 1 and
                                   "Bᵣ" in studio.probe.text())
    report["recorded_probe"] = studio.probe.text()
    capture("studio_gap")
    with TemporaryDirectory() as folder:
        path = Path(folder)/"analytic-disk.npz"
        analytic_disk(path)
        studio.load(path)
        studio.channel.setCurrentText("Bx")
        studio.part.setCurrentText("Instantané")
        studio.angle.setValue(45)
        click(55, 32, 75.015)
        checks["mesh_probe"] = "Élément" in studio.probe.text() and len(panel.bridge.probe) == 3
        image = panel.view.grabFramebuffer()
        point = project(-20, 30, 75.015)
        colour = image.pixelColor(point*image.devicePixelRatio())
        actual = np.array(colour.getRgb()[:3])
        expected = studio.artist.to_rgba((-20-30)/np.sqrt(2)/100, bytes=True)[:3]
        report["analytic_palette"] = [actual.tolist(), list(map(int, expected))]
        checks["palette"] = bool(np.max(abs(actual-expected)) < 12)
        panel.camera.setCurrentIndex(0)
        panel.field_mode.setCurrentIndex(1)
        studio.edges.setChecked(True)
        old = studio.field.copy()
        studio.angle.setValue(225)
        QTest.qWait(400)
        checks["phase"] = bool(np.allclose(old, -studio.field))
        checks["extruded_wire"] = set(panel.bridge.overlay) == {"surface", "wire"} and "Extrusion 2D" in panel.note.text()
        capture("studio_analytic")
    studio.close()
    app.processEvents()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    result = run(parser.parse_args().out)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if all(result["checks"].values()) else 1)
