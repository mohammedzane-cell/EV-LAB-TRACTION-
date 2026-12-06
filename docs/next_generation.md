# Next-generation engineering milestone

The implementation starts at 1d394db on feature/ev-lab-virtual-lab. This revision contains the course branch and the nine-laboratory desktop app. At inspection, main contained a README. The pinned Python 3.12 baseline produced 736 passes and 10 skips in Linux offscreen Qt.

| Workflow | Status | Evidence and scope |
|---|---|---|
| Battery, vehicle and DC link | Implemented and validated | Pack-terminal demand, delivered energy, losses and refused regeneration are separately observable. The prescribed trajectory can still be infeasible. See [energy accounting](energy_accounting.md). |
| Thermal integration | Implemented and validated | Actual interval lengths drive heating and ageing. A matrix exponential and discrete heat balance check the two integrators. See [thermal validation](thermal_validation.md). |
| Power electronics | Implemented and validated | Tab 3 explores SPWM and centered SVPWM switching states and phase voltage for one held reference. Tests check volt-seconds through all sectors. Loss maps still use period-averaged device losses. |
| Winding and FEM | Implemented and validated for analytical calculations and cache replay | Corrected spatial phase and exact reference fundamental. Cache imports validate solver metadata. See [winding and FEM](fem_update.md). Live external solves require FEMM. |
| Research | Implemented and validated | A deterministic one-factor sweep exposes constraints and exports a replayable configuration. Pareto extraction preserves precise tradeoffs. See [research workflow and benchmark](research_workflow.md). |
| Academy | Implemented and validated for the French slip lab | Compare two operating points on the identified motor, inspect the curve and export computed readings. See [guided experiments](academy_update.md). |
| Dashboard | Implemented and partially validated | Live motor curve, vehicle configuration, navigation and last five cycle summaries. History lasts for the current session. See [application capture](images/session_dashboard.png). |
| Lab 3D | Implemented and partially validated | Original vehicle panels, glass, lamps, transparent and cutaway modes, exploded geometry and quality presets. Linux Mesa OpenGL passed rendering, picking, rotation, visibility and cutaway checks. Geometry illustrates the drivetrain. [Exterior](images/lab3d/7_vehicle_exterior.png) · [Cutaway](images/lab3d/8_vehicle_cutaway.png) |
| Distribution | Implemented and partially validated | Wheel includes demo inputs and recorded fields. PyInstaller spec includes the QML scene. Native Windows build and integrated Intel GPU qualification remain pending. |

## Remaining work

- **Planned** — Couple pack voltage and power limits back into achievable torque, braking and vehicle speed. Add separate rotor, inverter and pack thermal states with measured network parameters.
- **Planned** — Dynamic dq current and speed control, flux estimation, field weakening under voltage saturation, current harmonics and THD. The present PWM inspector holds its vector for one ideal carrier period.
- **Planned** — Project-wide save and restore, a graphical driving-cycle editor, broader uncertainty studies, English and Arabic localization, and a grounded optional engineering assistant.
- **Experimental** — Demonstration battery, semiconductor, cooling and geometric parameters. Sensitivity studies can explore these assumptions. Experimental qualification needs traceable datasets.
- **Blocked here** — Manufacturer or bench validation, live FEMM, official WLTC reference traces and Windows hardware measurements. Remaining release checks include deployment on a clean Windows machine and measuring frame times at each graphics preset.

## Verification of the combined branch

- Python 3.12.14, pinned dependencies, Linux offscreen Qt, single-threaded OpenBLAS. Full suite: **797 passed, 10 skipped, 0 failed** in 1338.57 seconds. Three skips require official WLTC files, six require pyfemm or a live FEMM installation, and one requires Xvfb on the test path.
- The separate Xvfb/Mesa OpenGL run passed all ten render and interaction checks. Switching from the bare chassis to the exterior changed 41.9% of sampled pixels. Opening the cutaway changed 34.1%.
- A clean target-directory wheel installation passed all **12 startup checks** including simulation, two-process optimization, field recording discovery and PDF/XLSX generation.
