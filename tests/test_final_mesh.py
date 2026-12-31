from tools.me3_mesh import changes
from evlab.io import femm_model as fm, cage


def test_current_denominator_and_floor():
    assert changes(4, 3) == (1, 25)
    assert changes(0, 1) == (1, None)
    assert changes(-2, -3) == (1, 50)


def test_regional_mesh(tmp_path):
    for layers in (2, 4, 8):
        solver = fm.LuaRecorder()
        case = fm.FemCase(material="linear", gap_layers=layers)
        fm._build(
            solver,
            case,
            tmp_path / "model.fem",
            cage=cage.Cage(),
            slip_hz=0.1,
            refine=True,
        )
        assert solver.text().count(f'mi_setblockprop("CageAl",0,{3 / layers},') == 28
