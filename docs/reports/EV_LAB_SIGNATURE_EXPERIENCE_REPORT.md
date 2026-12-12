---
title: EV-LAB Traction
subtitle: Signature experience · Engineering and qualification report
---

## Executive summary

The engineering question for this milestone is whether a configured vehicle can follow a requested speed trace. The original backward calculation estimates the energy demanded by that trace. A forward experiment must integrate the available wheel force and carry the achieved speed and battery state into the following interval. Both answers belong in the laboratory.

## Baseline and handover

The fetched next-generation branch resolved to `a2f1317`. A separate worktree and branch protect that revision. The repository inventory contained 248 tracked files, including Qt widgets and QML, Python models, CSV inputs, solver recordings, packaging, course material and tests.

The [virtual laboratory report](../virtual_lab_report.md) established the one-motor chain and the limits of its example data. The [gap analysis](../engineering_gap_analysis.md), [model assumptions](../assumptions.md) and [data notes](../data_notes.md) distinguish identified, calculated and illustrative quantities. The UI inventory, redesign acceptance report and [design system](../ui_design_system.md) establish French labels, SI model interfaces, theme tokens, keyboard navigation and modest screen sizes. The [next-generation report](../next_generation.md) records the battery accounting, thermal integration, switch-period viewer and the prescribed-speed limitation. The FEM, research and Academy handovers document the recorded fields, deterministic sweeps and slip experiment that remain available.

## Qualification basis

Baseline reproduction used Python 3.12 on Linux, the pinned requirements and offscreen Qt. The full baseline suite passed 797 tests in 1109.23 seconds, with ten skips. Three require official WLTC traces, six require pyfemm or a live solver, and one requires Xvfb in the test path. Running the separate Mesa OpenGL check with Xvfb passed all ten rendering and interaction checks. The installed baseline wheel passed all twelve startup checks.

The final regression selection follows the request for fewer tests. The baseline full-suite count belongs to the starting revision. Analytical checks, software integration, renderer qualification and empirical validation are distinct evidence.

## Installation and execution

Use a fresh Python 3.12 environment. From the checkout run:

```sh
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m evlab
```

Use `python -m evlab --smoke build/smoke` to exercise packaged resources and export paths. For the benchmark run `PYTHONPATH=src OPENBLAS_NUM_THREADS=1 python tools/benchmark_forward.py` on Linux. It reuses an 80 × 60 efficiency map and times five warm runs of a synthetic 60-second request, with a 5 A discharge limit. Initialization, plotting and file writes are outside the timed region.

## Release and validation boundaries

- Windows 10/11, integrated Intel GPUs and a clean Windows installer remain **blocked** for direct qualification here. Linux software rendering is a separate target.
- Live FEMM and experimental validation remain **blocked** by the absent solver and reference measurements. Existing FEM recordings retain their provenance.
- Dynamic dq control, measured thermal derating, tire adhesion, lateral dynamics, pack ageing, complete project persistence, and multilingual audience modes remain **not started** in this milestone.
- The application still uses its existing offline Python, Qt and numerical stack. No paid service, external training data, proprietary UI or imported vehicle asset is required. New graphics and captures derive from repository code. Repository-wide redistribution licensing remains an owner decision.

## What changed for the driver

In workspace 4 choose **Dynamique directe · limites**. The displayed gear ratio is used for the run. Reduce the series count to 110 and launch the demonstration again. The dashed orange curve is the request and the continuous cyan curve is the simulation. The interval slider exposes the achieved endpoint, SOC and average power. **Limite suivante** advances to changes in active constraints. The 3D action opens the same interval at its midpoint. The dashed line, numerical labels and explicit cause text keep the distinction available independently of colour.

The existing **Cycle imposé** path still estimates demand, suggests gearing and supplies the thermal analysis and session reports. The new direct path has its own CSV export. Each row preserves boundary speeds and SOC, time, shaft torque and power, pack voltage and current, inverter and pack losses, auxiliary load, friction braking and limit flags. A temporary file and atomic replacement protect an existing export if writing fails.

![Constrained drive instrument, synthetic cycle and 110 series cells](../images/signature_drive.png)

## Engineering model and operating range

The initial speed equals the first target sample. A one-step tracking driver requests the force needed to reach the next interpolated sample. Durations are positive and irregular input intervals are split at one second by default. For a moving interval of duration h, the trial wheel force in N satisfies

$$F = m(v_1-v_0)/h + mg(C_{rr}\cos\theta + \sin\theta)
 + \rho C_d A(v_0^2+v_1^2)/4.$$

Multiplying by mean speed and duration gives the kinetic increment and road work for linear speed within the interval. The solver takes the positive quadratic root when traction is limited. Reverse motion is excluded. At rest a holding brake can oppose grade. The drivetrain uses the existing direction-dependent gear efficiency and the identified machine's shaft envelope. The map interpolates losses and voltage over adjacent valid cells, with the first speed column used below its minimum. Generating losses use the motoring map at the magnitude of torque.

For pack discharge current I in amperes and terminal power P in watts,

$$P=I(V_{oc}-RI),\qquad SOC_1=SOC_0-Ih/Q.$$

The admissible current interval respects cell current limits, charge headroom and the stable branch of the power parabola. The available terminal voltage must cover the linear PWM requirement. The driver searches for feasible motor force by 24 bisections after a rejected request. Friction brakes supply the balance when generation is unavailable or would draw power. The trial flags describe constraints encountered during the search. They need not identify a unique active boundary.

**Experimental** — The model is quasi-static electrically and dynamic longitudinally. It assumes an ideal tracking driver and unrestricted friction braking. Discontinuities in map feasibility can make the search conservative. The map's inverter losses retain its configured DC voltage. The model has no tire slip, reverse motion, independent regenerative map, sensor feedback or thermal torque derating. Near an early stop the distance uses the moving fraction while the displayed speed interpolates over the interval.

## One timeline for analysis and the Living Vehicle

A Qt-free ForwardResult links requested and achieved cycles, the actual drive and pack trajectories, interval losses, braking and flags. A worker computes it off the GUI thread. Editing inputs invalidates the forward display. Lab 3D consumes the achieved trajectory, integrates wheel and motor angles, and plots the corresponding target beside simulated speed. A separate source selector returns to the prescribed drive. The new workflow uses existing procedural geometry and the established graphical presets.

![Living Vehicle with engineering cutaway and synchronized measurements](../images/signature_vehicle.png)

## Academy and engineering interpretation

In workspace 8 open the slip workshop and choose **Freiner et restituer de l’énergie**. Predict terminal power direction, reveal the calculated operating points and explain the result. Negative torque can coexist with electrical absorption when losses exceed the recovered mechanical power. The regression checks the TD5 examples at slips of -0.5% and -5%. Changing an input resets the trial. JSON stores the prediction, calculated result and learner explanation with the existing numerical evidence.

![Prediction, observation and explanation using the machine circuit](../images/08_defi_puissance.png)

## Results and regression analysis

- **Implemented and validated** — Numerical regression of the constrained ramp, discharge current ceiling, work balance, depleted launch, friction-only braking, CSV round trip and wheel angle. A 16 m/s request produced a peak 12.8 m/s and 4.320 m/s RMS tracking error on the 5 A benchmark. These are synthetic results.
- **Implemented and validated** — Guided slip prediction and JSON evidence. The focused run passed 72 tests with zero failures or skips, including course pages, architecture and a prescribed-mode GUI regression. Reproduce with the test modules test_forward, test_cours_pages and test_architecture plus test_class_ratio_and_kpis_come_from_core and test_prediction_precedes_observation_and_exports_the_same_trial.
- **Implemented and partially validated** — Desktop mode switching, constraint navigation, 3D inspection, and packaging. The running application was exercised on Linux xcb under Xvfb and OpenGL. Captures show real output. The full baseline suite was not repeated after development.
- **Performance** — The original backward simulation with pack accounting took 1.381 ms median. The updated checkout measured 1.038 ms backward and 22.077 ms forward on the same benchmark. These are host timings subject to scheduling variation. No speedup is inferred.
- **Incomplete** — General project restoration, forward PDF/XLSX reporting, full audience-specific navigation and complete rendering qualification. The new research evidence consists of interval CSV, deterministic benchmark inputs and the existing sweep system.

## Continuation priorities

1. Compare against measured acceleration, coast-down, braking and pack traces. Quantify map-resolution and time-step sensitivity and handle stop events explicitly.
2. Add a calibrated generating map, pack-voltage-dependent inverter losses, finite brake force and feedback from measured thermal limits.
3. Extend session snapshots, PDF and Excel to include forward state and model provenance. Qualify desktop layout, graphics presets and deployment on Windows with integrated hardware.

## Git history and distribution checks

Branch `feature/ev-lab-signature-experience` descends from `a2f1317`. The implementation commits in chronological order are

- b0d493e — Track achievable speed under motor, DC-link and pack limits and export interval evidence
- 251e98f — Record learner predictions and compare them with computed terminal power
- 67effc9 — Inspect constrained motion across the vehicle instrument and synchronized 3D cutaway

The rebuilt wheel installed into a clean target directory and passed 12/12 startup checks, including the synthetic drive, two-process optimization, recorded fields, course, PDF and workbook exports. A final status-bar wording adjustment was exercised in the source application. At 360.5 s on the illustrated 110-cell run the actual 3D frame showed 9.967 m/s against 16.667 m/s, a terminal voltage of 444.42 V and motor and voltage constraints.
