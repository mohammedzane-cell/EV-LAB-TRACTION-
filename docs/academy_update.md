# Academy · Induction motor slip experiments

Open **8 · Cours → Expérimenter le glissement**. The course selects the laboratory sheet and opens a modeless comparison window. Both points read the identified motor in the current session. Publishing a new motor updates the supply details, the curve, and both operating points. The French introduction links to discovery, engineering study and research reading paths.

| Procedure | Change | Record |
| --- | --- | --- |
| Synchronism and starting | Compare zero slip with a locked rotor at rated voltage and frequency. | Describe why current flows at synchronism and why mechanical power vanishes at standstill. |
| Maximum torque | Hold A fixed and move B along the curve. | Compare the observed maximum and rotor copper losses against the analytical breakdown slip in the course. |
| Generation | Move B from zero to negative slip at fixed supply. | Check the signs of torque and absorbed electrical power and close the power balance. |

A and B each accept slip from −20% to 100%. Wheel zoom and drag pan are available on the torque plot. Precise SI values, the full motor definition, circuit layout, source, units and schema version are included in the JSON export. The PDF course export includes the procedure and the active motor's reference values.

![Live induction motor slip comparison in the desktop application](images/08_atelier_glissement.png)

## Reproduce a result

The screenshot shows the reference motor at 50 Hz and 230 V RMS per phase. The points at 5% and 50% slip produce approximately 25.008 N·m and 126.29 N·m. The latter equals the analytical maximum for this motor. Its stator resistance is zero in the course model, which explains the zero stator copper loss in the table. The screenshot was captured from the running Qt application on Linux with the offscreen platform.

To recompute either exported point with the same installed model:

```python
import json
from pathlib import Path
from evlab.core.circuit import operating_point
from evlab.core.session import MotorParams

experiment = json.loads(Path("glissement.json").read_text(encoding="utf-8"))
motor = MotorParams(**experiment["motor"])
result = operating_point(motor, experiment["points"]["B"]["slip"])
print(result.torque)
```

## Fidelity and validation

This analytical experiment uses the linear, balanced, steady-state Γ circuit. Mechanical power is the internal conversion before friction and ventilation. The electrical sign is positive into the motor. Determining energy accepted by the pack requires the inverter and vehicle/battery models. Starting-current transients, magnetic saturation and a protective current limit are outside this exercise.

The course-tab integration test opens the experiment through its button, checks the synchronism and locked-rotor boundaries, compares the reference peak with the closed form, changes the session motor, and reconstructs both points from their JSON file. The test also checks the signed power balance and a failed save. Experimental machine measurements, Windows hardware and classroom learner outcomes remain unverified.

```bash
python -m pytest tests/test_gui_cours.py::test_lab_compares_slips_from_course_and_reproduces_export
```
