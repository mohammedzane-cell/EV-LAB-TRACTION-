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
