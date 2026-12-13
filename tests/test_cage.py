import numpy as np
import pytest

from evlab.io import cage, femm_model as fm


def test_separate_cage_geometry(tmp_path):
    solver = fm.LuaRecorder()
    case = fm.FemCase(material="linear")
    fm._build(solver, case, tmp_path / "cage.fem", cage=cage.Cage(), slip_hz=2.)
    assert solver.text().count('mi_setblockprop("CageAl"') == 28
    assert 'mi_addcircprop("Cage",0,0)' in solver.text()
    assert 'mi_probdef(2.0,' in solver.text()
    with pytest.raises(ValueError):
        cage.Cage(bars=100).centres(case.geometry)


def test_complex_linkage_identification():
    f = np.geomspace(.1, 100, 15)
    z = .004 + .08/(1+2j*np.pi*f*.08/.75)
    fit = cage.identify(f, z)
    assert fit["referred_rotor_ohm"] == pytest.approx(.75)
    assert fit["magnetizing_H"] == pytest.approx(.08)
    assert fit["leakage_H"] == pytest.approx(.004)
    with pytest.raises(ValueError):
        cage.identify(f, z.conj())
