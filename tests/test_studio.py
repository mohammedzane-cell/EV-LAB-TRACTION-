import numpy as np
import pytest

from evlab.io import femm_model as fm
from evlab.io.field_mesh import extract, FieldMesh


def test_centroid_phasors_topology_and_groups(tmp_path):
    class Link:
        def mo_smooth(self, mode):
            assert mode == "off"

        def mo_numnodes(self):
            return 4

        def mo_numelements(self):
            return 2

        def mo_getnode(self, i):
            return [(0, 0), (1, 0), (1, 1), (0, 1)][i-1]

        def mo_getelement(self, i):
            return [(1, 2, 3, 2/3, 1/3, .5, 1), (1, 3, 4, 1/3, 2/3, .5, 4)][i-1]

        def mo_getpointvalues(self, x, y):
            return [x, 3+4j if x > y else -2j, y, 0, 0, 2, 1, 10, 20]

    model = tmp_path / "example.fem"
    model.write_bytes(b"fixture")
    mesh = extract(Link(), model, 2., {})
    mesh.save(tmp_path / "mesh.npz")
    loaded = FieldMesh.load(tmp_path / "mesh.npz")
    assert loaded.elements.tolist() == [[0, 1, 2], [0, 2, 3]]
    assert loaded.groups.tolist() == [1, 4]
    assert loaded.component("Bx", "Module") == pytest.approx([5, 2])
    assert loaded.component("Bx", "Phase") == pytest.approx([53.130102, -90])
    mesh.elements[0, 1] = 0
    with pytest.raises(ValueError):
        mesh.__post_init__()


def test_72_slot_vertices_used_by_femm(tmp_path):
    case = fm.FemCase(winding=fm.wd.Winding(72, 8, 3, 7), geometry=fm.StatorGeometry(slot_width=4.))
    recorder = fm.LuaRecorder()
    fm._build(recorder, case, tmp_path / "72.fem")
    assert recorder.text().count('mi_setblockprop("Cu"') == 144
    for vertices in fm.slot_sections(case):
        assert "mi_addsegment" + fm.lua_args(*vertices[3], *vertices[6]) in recorder.lines


def test_studio_edits_selection_comparison_and_recorded_probe(qtbot):
    from evlab.gui.fem_view import FemDialog

    source = FemDialog(None, fm.wd.Winding(72, 8, 3, 7))
    qtbot.addWidget(source)
    studio = source.open_studio()
    studio.pin()
    studio.controls["gap"].setValue(.8)
    studio.enable_cage.setChecked(True)
    studio.redraw()
    assert len(studio.figure.axes) == 2
    studio.select(studio.tree.topLevelItem(1).child(2))
    assert "Barre 3" in studio.probe.text()
    studio.controls["slot_width"].setValue(9)
    studio.redraw()
    assert not studio.figure.axes
    studio.controls["slot_width"].setValue(4)
    studio.enable_cage.setChecked(False)
    studio.redraw()
    studio.mode.setCurrentIndex(1)
    studio.sample(np.pi)
    assert "Bᵣ" in studio.probe.text()
    studio.compare()
    assert "0 T à phase" in studio.status.text()
    studio.mode.setCurrentIndex(0)
    studio.apply_case()
    assert source.case().geometry.gap == .8


def test_mesh_line_preserves_jump_and_fit_view(qtbot, tmp_path):
    from types import SimpleNamespace
    from evlab.gui.fem_view import FemDialog
    import json

    source = FemDialog(None, fm.wd.Winding(36, 4, 3, 7))
    qtbot.addWidget(source)
    studio = source.open_studio()
    mesh = FieldMesh(np.array([[0,0], [1,0], [1,1], [0,1]]),
                     np.array([[0,1,2], [0,2,3]]), np.array([1,4]),
                     np.array([[1j]*7, [3j]*7]), {"schema": 1, "Hz": 2.})
    path = tmp_path / "field.npz"
    mesh.save(path)
    studio.load(path)
    studio.line.setChecked(True)
    for x in (.75, .25):
        studio.inspect(SimpleNamespace(inaxes=studio.ax, xdata=x, ydata=.5, button=1))
    assert set(studio.profile_line.get_ydata()) == {1., 3.}
    freq = np.geomspace(.1, 50, 10)
    response = .004 + .08/(1+2j*np.pi*freq*.08/.75)
    path = tmp_path / "sweep.json"
    path.write_text(json.dumps({"samples": [
        dict(slip_Hz=f, real_H=z.real, imag_H=z.imag) for f, z in zip(freq, response)]}))
    studio.load(path)
    assert "0.75 Ω" in studio.status.text()


@pytest.mark.parametrize("z,width", [(36, 6.), (72, 4.)])
def test_active_stack_uses_solver_profiles_and_perforated_rotor(z, width):
    from evlab.gui.em_geometry import machine
    from evlab.io.cage import Cage

    g = fm.StatorGeometry(slot_width=width, stack=187., gap=.75)
    case = fm.FemCase(fm.wd.Winding(z, z//9, 3, 7), g, material="linear")
    cage = Cage(bars=44)
    parts = {p.key: p for p in machine(case, cage)}
    for i, (xy, side) in enumerate(zip(fm.slot_sections(case), fm.wd.slot_table(case.winding))):
        for key, corners in (("top", [2, 3, 6, 7]), ("bottom", [3, 4, 5, 6])):
            part = parts[f"{key}_{i}"]
            assert part.material == "phase_"+getattr(side, key)[0]
            np.testing.assert_allclose(part.mesh.positions[:4, :2]*1000, np.asarray(xy)[corners])
            assert part.mesh.volume()*1e9 == pytest.approx(width*g.slot_depth*g.stack/2)
    for i, centre in enumerate(cage.centres(g)):
        low, high = parts[f"bar_{i}"].mesh.bounds()
        np.testing.assert_allclose((high+low)[:2]*500, centre, atol=1e-10)
        assert (high-low)[2]*1000 == pytest.approx(g.stack)
    rotor = parts["rotor"].mesh.volume()+sum(parts[f"bar_{i}"].mesh.volume() for i in range(cage.bars))
    assert rotor*1e9 == pytest.approx(np.pi*g.r_rotor**2*g.stack, rel=.00006)
    cut = {p.key: p for p in machine(case, cage, z//4)}
    assert "top_0" not in cut and "bar_0" in cut
    assert cut["stator"].mesh.volume() == pytest.approx(.75*parts["stator"].mesh.volume())


def test_field_extrusion_ownership_phase_and_missing_metadata():
    from evlab.gui.em_geometry import field_surface
    from evlab.gui.em_inspector import mesh_model

    m = FieldMesh(np.array([[0.,0], [1,0], [1,1], [0,1]]),
                  np.array([[0,1,2], [0,2,3]]), np.array([1,4]),
                  np.array([[3+4j]*7, [0j]*7]), {"schema": 1, "Hz": 2.})
    assert m.component("Bx", "Instantané", 90) == pytest.approx([-4, 0])
    assert np.isnan(m.component("Bx", "Phase")[1])
    v, ids, wire = field_surface(m, 75., True)
    assert v.shape == (12, 3, 3)  # shared diagonal must not become an extruded wall
    assert ids.tolist()[:4] == [0, 1, 0, 1]
    assert set(v[:, :, 2].ravel()) == {-75., 75.}
    np.testing.assert_equal(v[:2, :, :2], m.nodes[m.elements])
    np.testing.assert_equal(wire[:, ::2, :2], m.nodes[m.elements])
    with pytest.raises(ValueError, match="Géométrie"):
        mesh_model(m)


def test_linked_inspection_and_static_apply(qtbot):
    from evlab.gui.fem_view import FemDialog
    from types import SimpleNamespace

    source = FemDialog(None, fm.wd.Winding(36, 4, 3, 7))
    qtbot.addWidget(source)
    studio = source.open_studio()
    studio.controls["stack"].setValue(135)
    studio.show_3d.setChecked(True)
    panel = studio.inspector
    assert panel.data[:2] == studio.design()
    if not panel.available:
        assert "indisponible" in panel.note.text()
    studio.inspect(SimpleNamespace(inaxes=studio.ax, xdata=80., ydata=0., button=1))
    assert "Basse" in studio.probe.text()
    panel.component.emit("top_2")
    assert "Encoche 3" in studio.probe.text()
    studio.controls["slot_width"].setValue(15)
    studio.redraw()
    assert panel.isHidden()
    studio.controls["slot_width"].setValue(6)
    studio.redraw()
    studio.apply_case()
    assert source.case().geometry.stack == 135
