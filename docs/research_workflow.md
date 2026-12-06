# Design experiments in the optimisation laboratory

## Gear-ratio experiment

Which ratios reduce cycle consumption while meeting the motor and vehicle limits? First simulate a drive cycle in **4 · Véhicule & WLTC**. In **7 · Optimisation**, set the lower and upper values for **Rapport G**. Under **Balayage à un paramètre**, select that variable, choose the number of samples and click **Évaluer entre les bornes**.

Each sample runs the same evaluation as the Pareto search. The motor, vehicle and drive settings come from tabs 1–5 at launch. The three unswept design variables keep their baseline values. A uniform grid includes both endpoints. Baseline calculations appear as a star, including when the baseline lies outside the selected range. Change the plotted KPI to inspect consumption, acceleration time, winding temperature, torque margin, stator current or flux ratio. Crosses and table diagnostics identify infeasible designs. Undefined ordinates appear as a dash in the table.

Inspect the point with lowest consumption. Does the vehicle meet acceleration, thermal, current, flux and cycle torque requirements at that ratio? Repeat with a different cycle. A grid minimum applies only to the sampled points and selected scenario. This experiment provides a deterministic one-factor response. Interactions between factors and uncertainty distributions require separate studies.

![Gear-ratio experiment in the running application](images/design_sweep.png)

## Saving and replaying a study

**Exporter l’expérience (JSON)…** saves UTF-8 JSON. The versioned record includes the exact SI cycle arrays, demo flags, per-phase motor parameters, inverter and loss settings, vehicle, thermal parameters, insulation class, repetition count, sample grid and every completed outcome. Each row retains feasibility, the combined violation measure and its diagnostic. Undefined or infinite KPIs are JSON `null`. The export identifies partial runs by the completed row count and the `complete` flag.

The record includes Python, NumPy, SciPy and EV-LAB versions, model resolution, constraint constants and a SHA-256 fingerprint of the engineering source modules. Packaged installations without model source files record a null fingerprint. Keep the tested checkout and its pinned requirements with archived experiments.

To replay a saved experiment from an installed checkout:

```python
from evlab.core.sweep import run_sweep
from evlab.io.research import load_sweep_inputs, save_sweep

problem, settings = load_sweep_inputs("balayage.json")
replayed = run_sweep(problem, settings)
save_sweep("balayage_rejoue.json", replayed)
```

Replay evaluates the entire requested grid on the installed model revision. Compare the saved `model`, `software`, `baseline` and `points` objects when investigating a numerical difference. A cancelled run can be compared using its completed prefix. Machine timing is excluded from the scientific result.

## Engineering scope

The workflow uses the analytical Γ induction-machine model, V/f operating envelope, 40 × 30 loss map, imposed-speed longitudinal vehicle model and two-node winding/frame thermal simulation. The thermal calculation integrates each actual interval of a custom cycle. Consumption is electrical energy demand per kilometre in the vehicle model. Battery charge acceptance, pack derating and missed speed targets require a coupled forward simulation. A stationary cycle has undefined Wh/km and is infeasible. The TD5 example with zero stator resistance omits winding copper heating. Demo thermal parameters and inverter coefficients carry through to the result.

## Numerical checks and performance

`tests/test_sweep.py` checks inclusive sampling, direct design evaluation, irregular cycle timing, strict JSON, a complete replay with an averaged inverter, nonfinite outcomes, invalid settings and cancellation. `tests/test_gui_optimisation.py` exercises the workflow through the running application, including chart selection and JSON export.

The Pareto extractor now sorts finite feasible points by both objectives, then keeps each new minimum of consumption. A randomized test checks it against direct pairwise dominance for ties, invalid results and distinct sub-nanounit tradeoffs. Complexity is O(n log n) for sorting and O(n) for scanning.

A synthetic worst-case front of 4,000 mutually nondominated designs took a median **0.803 s** at `1d394db` and **0.00122 s** with the sorted scan (three calls per version, Linux x86-64, Python 3.12.14, Xeon Platinum 8573C). The benchmark times only front extraction. To reproduce from each checkout with the project installed:

```python
from dataclasses import replace
from statistics import median
from timeit import repeat
from evlab.core import optimise as op

base = op.Evaluation(op.Design(3, 0, 0.8, 1), 0, 0, 1, 330, 15, 0, True, "ok", 0)
points = [replace(base, wh_per_km=600-i/100, t_0_50=1+i/100) for i in range(4000)]
assert len(op.non_dominated(points)) == len(points)
print(median(repeat(lambda: op.non_dominated(points), number=1, repeat=3)))
```
