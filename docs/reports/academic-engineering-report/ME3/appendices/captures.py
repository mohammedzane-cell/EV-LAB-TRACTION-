from PySide6.QtWidgets import QApplication
from evlab.gui import theme
from evlab.core.session import Session
from evlab.gui.tab_identification import IdentificationTab
from pathlib import Path
import time

app = QApplication([])
theme.apply(app, "light")
p = IdentificationTab(Session())
lab = p.open_me3()
lab.resize(1240, 780)


def snap(name):
    for i in range(3):
        app.processEvents()
    lab.canvas.draw()
    lab.grab().save(
        str(Path(__file__).resolve().parents[1] / "figures") + "/" + name + ".png"
    )
    print(name, lab.status.text()[:90], flush=True)


snap("cercle")
lab.preset.setCurrentIndex(2)
lab.optimum()
lab.params["low"].setValue(180)
lab.params["high"].setValue(560)
lab.delta.setChecked(True)
for i in [1, 2, 3, 4, 5]:
    lab.tabs.setCurrentIndex(i)
    if i == 2:
        lab.select(5)
    if i == 3:
        lab.wound.setChecked(True)
        lab.delta.setChecked(True)
        lab.optimum()
        lab.params["low"].setValue(90)
    lab.draw()
    if i == 4:
        lab.solve_ute()
    if i == 5:
        lab.bench.calculate()
        while lab.worker:
            app.processEvents()
            time.sleep(0.01)
    snap(["", "influence", "quadrants", "depart", "ute", "tp3"][i])
    if i == 5:
        import numpy as np

        for key, values in lab.series.items():
            np.savetxt(
                Path(__file__).resolve().parent / ("tp3-" + key.split()[0] + ".csv"),
                np.column_stack(list(values.values())),
                delimiter=",",
                header=",".join(values),
            )
lab.close()
from evlab.gui.fem_view import FemDialog
from evlab.gui.em_studio import Studio
from evlab.core.winding import Winding
from evlab.core.session import td5_ex1

source = FemDialog(None, Winding(36, 4, 3, 7), td5_ex1())
studio = Studio(source)
studio.enable_cage.setChecked(True)
lab = studio.open_transfer()
lab.resize(1240, 780)
lab.demo()
snap("transfert")
lab.launch()
while lab.worker:
    app.processEvents()
    time.sleep(0.01)
snap("comparatif")
lab.close()
studio.close()
source.close()
