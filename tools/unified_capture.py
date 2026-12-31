"""Capture real workspaces in a disposable session. Run the 3D pass separately on Windows."""
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, QSettings, QThreadPool, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from evlab.gui.main_window import MainWindow


def wait(condition, timeout=180):
    until = time.monotonic() + timeout
    while not condition():
        QApplication.processEvents()
        time.sleep(.025)
        if time.monotonic() >= until:
            raise TimeoutError(condition)


def main():
    output = Path(sys.argv[1])
    output.mkdir(exist_ok=True, parents=True)
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, tempfile.mkdtemp())
    app = QApplication([])
    start = time.perf_counter()
    w = MainWindow(theme_name="light")
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    w.resize(1536, 864)
    w.show_dashboard()
    w.show()

    def shot(name, widget=w):
        QTest.qWait(350)
        image = widget.grab()
        assert not image.isNull() and image.save(str(output / (name + ".png")))
        print(name, image.size(), round(time.perf_counter()-start, 2), flush=True)

    try:
        ident, env, loss, vehicle, thermal, wind, opt, course, lab = [w.tabs.widget(i) for i in range(9)]
        wait(lambda: env.envelope is not None)
        if "--3d" in sys.argv:
            wind.spin_z.setValue(72)
            wind.spin_poles.setValue(8)
            wind.spin_y.setValue(7)
            w.navigate("geometry")
            studio = w.studios["fem"].instrument
            studio.enable_cage.setChecked(True)
            studio.controls["bars"].setValue(44)
            studio.redraw()
            studio.show_3d.setChecked(True)
            panel = studio.inspector
            assert panel and panel.available, studio.status.text()
            panel.cut.setValue(15)
            studio.select(studio.tree.topLevelItem(0).child(22))
            assert panel.bridge.selected == "top_22"
            QTest.qWait(1200)
            shot("studio_cut")
            panel.copper.setChecked(True)
            panel.opening.setValue(100)
            panel.ortho.setChecked(True)
            QTest.qWait(650)
            shot("studio_exploded")
            w.navigate("machine")
            lab.select("rotor_bars")
            assert lab.part_picker.currentData() == "rotor_bars"
            QTest.qWait(650)
            shot("machine")
            w.navigate("drive")
            QTest.qWait(650)
            shot("drive")
            return

        if "--chain" in sys.argv:
            w.navigate("id")
            ident.load_demo()
            ident.radios["both"].setChecked(True)
            ident.identify()
            wait(lambda: ident.result is not None)
            shot("01_identification")
            w.navigate("envelope")
            wait(lambda: env.envelope is not None and env.btn_compute.isEnabled())
            shot("02_enveloppe")
            w.navigate("efficiency")
            loss.map_failed.connect(lambda message: print("Erreur", message, flush=True))
            if loss.emap is None and loss.btn_compute.isEnabled():
                assert loss.compute()
            wait(lambda: loss.emap is not None)
            shot("03_rendement")
            w.navigate("vehicle")
            wait(lambda: vehicle.result is not None)
            shot("04_vehicule")
            w.navigate("battery")
            shot("batterie")
            w.navigate("balance")
            shot("pack_energy")
            w.navigate("thermal")
            wait(lambda: thermal.result is not None)
            shot("05_thermique")
            vehicle.forward.motor_heat.setChecked(True)
            vehicle.forward.motor_start.setValue(140)
            w.navigate("forward")
            wait(lambda: vehicle.forward.result is not None)
            vehicle.forward.next_limit.click()
            from evlab.gui.forward_panel import write_report
            write_report(output / "cycle.csv", vehicle.forward.result)
            shot("motor_feedback")
            w.navigate("optim")
            opt.spin_points.setValue(3)
            opt.spin_pop.setValue(3)
            opt.spin_budget.setValue(300)
            opt.spin_workers.setValue(1)
            assert opt.run()
            wait(lambda: opt.result is not None)
            opt.select(min(opt.result.front, key=lambda e: e.wh_per_km))
            shot("07_optimisation")
            w.navigate("sweep")
            shot("balayage")
            w.navigate("winding")
            shot("06_bobinage")
            w.navigate("course")
            wait(lambda: course.ex is not None)
            shot("cours")
            return

        shot("accueil")
        w.navigate("circle")
        me = w.lab_me3
        me.select(2)
        w.navigate("construction")
        shot("cercle")
        me.detail.setCurrentIndex(2)
        shot("caracteristiques")
        me.detail.setCurrentIndex(4)
        shot("donnees")
        w.navigate("ute")
        me.solve_ute()
        shot("ute")
        w.navigate("start")
        me.wound.setChecked(True)
        me.delta.setChecked(True)
        me.optimum()
        assert me.params["rh"].value() > 0
        me.results.setChecked(True)
        me.draw()
        assert len(me.series) == 5, me.status.text()
        shot("depart")
        w.navigate("brake")
        me.select(5)
        shot("quadrants")
        w.navigate("tp3")
        me.bench.calculate()
        wait(lambda: me.worker is None)
        assert me.bench.result
        shot("tp3")
        w.navigate("pwm")
        pwm = w.studios["pwm"].instrument
        pwm.voltage.setValue(180)
        pwm.angle.setValue(20)
        shot("visual_pwm")
        w.navigate("foc")
        foc = w.studios["foc"].instrument
        wait(lambda: foc.worker is None)
        assert foc.result, foc.status.text()
        foc.bar.setValue(int(np.argmin(abs(foc.result.data["t_s"]-.83))))
        w.navigate("vectors")
        shot("professional_vectors")
        w.navigate("flux")
        shot("flux")
        foc.pin_button.click()
        foc.fields["observer_ratio"].setValue(1.15)
        foc.start()
        wait(lambda: foc.worker is None)
        assert foc.result is not foc.reference
        shot("comparaison_foc")
        w.navigate("geometry")
        page = w.studios["fem"]
        studio = page.instrument
        assert page.solver.result is None and studio.record is None
        shot("femm")
        w.navigate("solver")
        solver = page.solver
        i = next(i for i in range(solver.combo_cache.count()) if "7.07A" in solver.combo_cache.itemData(i).name)
        solver.combo_cache.setCurrentIndex(i)
        solver.btn_cache.click()
        shot("06b_fem")
        w.navigate("gap")
        studio.probe_index.setValue(70)
        assert studio.record.case.current < 8
        shot("professional_gap")
        w.navigate("geometry")
        studio.enable_cage.setChecked(True)
        studio.redraw()
        transfer = studio.open_transfer()
        transfer.resize(1350, 860)
        transfer.demo()
        transfer.launch()
        wait(lambda: transfer.worker is None)
        assert transfer.runs
        shot("comparatif", transfer)
        transfer.close()
    finally:
        QThreadPool.globalInstance().waitForDone()
        w.close()
        app.processEvents()
        w.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)


if __name__ == "__main__":
    main()
