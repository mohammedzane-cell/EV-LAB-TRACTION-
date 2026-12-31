import pytest

from evlab.core.session import Session, td5_ex1
from evlab.core.winding import Winding
from evlab.gui.em_studio import Studio
from evlab.gui.fem_view import FemDialog
from evlab.gui.tab_identification import IdentificationTab


def test_circle_visible_and_signed_selection(qtbot):
    session = Session()
    saved = session.motor
    parent = IdentificationTab(session)
    qtbot.addWidget(parent)
    lab = parent.open_me3()
    for i in (0, 4):
        lab.tabs.setCurrentIndex(i)
        lab.canvas.draw()
        ax = lab.markers[0][0]
        for point in (lab.locus.zero, lab.locus.locked, lab.locus.infinite):
            assert ax.viewLim.contains(*point)
    lab.select(5)
    assert lab.g.value() == pytest.approx(-0.099435, abs=1.0e-6)
    assert "−" in " ".join(lab.series)
    lab.tabs.setCurrentIndex(5)
    lab.bench.calculate()
    qtbot.waitUntil(lambda: lab.worker is None, timeout=20000)
    assert "Ajusté" in lab.series
    lab.bench.tables.widget(1).item(0, 0).setText("abc")
    assert lab.bench.result is None
    lab.close()
    assert session.motor == saved


def test_studio_preview_restore(qtbot):
    source = FemDialog(None, Winding(36, 4, 3, 7), td5_ex1())
    qtbot.addWidget(source)
    studio = Studio(source)
    assert studio.open_transfer() is None
    studio.enable_cage.setChecked(True)
    lab = studio.open_transfer()
    lab.demo()
    assert lab.apply.isEnabled() and lab.plan.candidate.motor.is_demo
    lab.restore()
    assert not lab.apply.isEnabled() and lab.plan is None
    assert source.motor == td5_ex1()
    lab.close()
    studio.close()
