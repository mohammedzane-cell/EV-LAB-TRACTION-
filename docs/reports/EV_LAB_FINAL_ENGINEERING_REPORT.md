# EV-LAB Traction
## Consolidated engineering and qualification report

The release candidate follows one identified induction motor from its equivalent circuit to the road. The dashboard exposes the motor curve. The vehicle workspace offers both cycle sizing and achievable-speed simulation. This milestone adds temperature-limited pack current, forward experiment exports and integrity verification for new FEM field recordings.

![Session dashboard with a completed vehicle experiment](../images/visual_dashboard.png)

### Requirements traceability at 7e46f4a

The virtual laboratory, next-generation, signature and visual reports and the current model interfaces establish the following starting scope. The release verification section records the changes.

| Requirement | Baseline classification | Acceptance evidence |
|---|---|---|
| Stator geometry, linear and M-19 steel, double layer | Implemented | FEM case generation and field replay |
| Field sensitivity and refinement | Partial | Compare like cases, signed radial samples and fundamental magnitude |
| Cage geometry, bar currents and end rings in field solver, transient FEM, single layer | Missing | Require validated solver modes and references |
| FEM-derived traction parameters | Blocked | Require slip-frequency linkage data and identification evidence |
| Motor thermal feedback | Missing | Hot-start speed reduction, energy closure, cooling and step refinement |
| Pack feedback and regeneration | Implemented | Current limits, SOC, heat and braking checks |
| Cell balancing and CC-CV | Missing | Require cell-resolved charge and energy accounting |
| V/f, ideal PWM and inverter losses | Implemented | Analytical switching and map tests |
| Dynamic dq, FOC, hysteresis and DC converter | Missing | Require dynamic benchmarks |
| Dashboard, Academy, Living Vehicle and exports | Partial | Session, navigation, playback and export tests |
| Native Windows, Intel and live solver | Externally blocked | Execute on the target environment |

### Engineering scope and evidence

| Workflow | Delivered model and status |
|---|---|
| Identification and machine | Γ equivalent circuit, fitted test parameters, torque, slip and losses. Analytical and software validation. Machine-specific accuracy depends on input test data. |
| Envelope and inverter | V/f and field weakening, current and voltage constraints, losses and efficiency maps. SPWM and SVPWM expose individual switch states and the duration-weighted Clarke vector. Ideal single-period switching and averaged semiconductor losses have separate interpretations. |
| Vehicle and pack | Prescribed speed integrates wheel work and pack demand. Forward mode solves achievable speed with force, SOC, power, DC voltage and friction braking constraints. Software and energy-balance checks. The forward controller uses ideal driver tracking and a quasi-static map. |
| Thermal | Two-node motor heating uses interval losses, duration and cooling parameters. The optional forward pack model uses a lumped temperature and limits current in both directions. Its illustrative parameters require calibration. Motor torque derating from winding temperature remains incomplete. |
| Windings and FEM | Three-phase integral-slot double-layer winding, pitch factors, slot table, sampled MMF and spatial harmonics. FEMM uses editable stator dimensions, smooth rotor, imposed phase currents, linear iron or M-19 steel. Recorded and analytical radial fields are comparable on the same angular grid. Live solver qualification is externally blocked here. |
| Research | Parameter sweeps, deterministic optimization and Pareto comparisons operate on engineering calculations. Record assumptions, input ranges and seeds when comparing designs. |
| Education and 3D | Discovery stations, slip prediction, regeneration experiments, course examples, interactive motor section and cutaway vehicle. Playback uses the shared speed, shaft, power and constraint trajectory. The geometry is illustrative. |
| Reporting | Session PDF and workbook describe the prescribed-cycle study. Forward PDF summarizes the selected constrained run. Forward Excel and CSV contain matching SI interval channels, boundary speeds, SOC, powers, flags and optional pack temperatures. |

### Model interfaces and scientific interpretation

The GUI sends configuration and session data to model workers. The core returns numerical arrays independently of the plotting and file formats. The selected forward interval supplies the plot cursor, 3D replay and exports. The battery terminal convention uses positive current for discharge. With open-circuit voltage U and series resistance R, terminal power is I(U − IR) and pack heating is I²R. Integrating terminal power against the actual interval durations yields terminal energy. Chemical depletion also includes the resistive heating.

Forward wheel work supplies the kinetic energy change, drag, grade and rolling work. The integrated drag term uses the cubic-velocity average for a linear speed ramp. The solver tests available motor torque, DC voltage and pack limits at trial forces. Target and attained velocities remain independently observable. The calibrated accuracy of generating-mode losses, adhesion and braking distances remains open.

Select **Protection thermique du pack** before starting a forward run. During each step, both current ratings are multiplied by the bounded fraction (55 − T)/15 between 40 and 55 °C. The battery and SOC constraints can reduce them further. The diagnostic marks a reduced current window even when driver demand fits inside it. With constant interval current and ambient temperature, the exact lumped update is

$$T_{k+1}=T_\infty+(T_k-T_\infty)e^{-G\Delta t/C},\qquad T_\infty=T_a+I^2R/G.$$

Default values are 25 °C initial and ambient, 40 kJ/K thermal capacitance and 6 W/K conductance. The feedback uses the temperature at the start of each step. The solver leaves electrical resistance fixed. The cutoff test starts at 55 °C, verifies zero initial current, checks every temperature against the analytic solution, then verifies current recovery. This educational pack protection does not resolve cell imbalance, hotspots, hysteresis or ageing.

In the illustrated hot-start experiment, the initial pack temperature was 54 °C. At 9 s the vehicle attained 20.4 km/h against 51.8 km/h requested. The exported interval records motor, pack and thermal-window flags.

![Hot-start experiment with a constrained speed trajectory](../images/final_pack_thermal.png)

### Electromagnetic evidence

The 2-D magnetostatic model samples radial flux density at the middle of the air gap. Balanced phase currents excite the two winding layers. The winding fundamental follows from the phase-weighted slot conductors. Comparison uses the same mechanical-angle reference and reports field magnitude and phase. The smooth rotor omits induced cage currents, preventing a direct FEM torque prediction or validated replacement for the traction map. Recorded field viewers identify solved and symmetry-derived frames.

The FEM dialog exposes gap and slot depth in millimetres. The geometry constructor checks positive finite dimensions, rotor radius, remaining yoke thickness at the rectangular slot corner and tooth separation at the lip and bore. A 0.85 mm gap and 20 mm depth reached the solver input in the UI test. A 38 mm depth failed before solver execution.

New recordings store a SHA-256 digest of the radial-field CSV alongside the case and sample metadata. Readers verify it before parsing the sample array. This detects accidental finite-valued changes that pass shape and finiteness checks. Older recordings use the original grid, timing, excitation and frame checks. The digest covers the CSV and provides no independent solver authentication.

![Motor section with labeled parts](../images/lab3d/visual_motor.png)

### Evolution and final changelog

1. **Virtual Laboratory** established identification, operating envelope, loss map, longitudinal cycle, thermal model, winding design, optimization and reports.
2. **Next Generation** corrected interval drag work and pack accounting, improved thermal integration and winding-field phase, preserved FEM recordings and added reproducible sweeps and prediction exercises.
3. **Signature Experience** added achieved-speed dynamics, operating-limit inspection, interval CSV and synchronized Living Vehicle playback.
4. **Visual Excellence** added original vehicle geometry, studio lighting, assembly animation, dashboard motor inspection, visitor discovery and a synchronized PWM instrument.
5. **Final consolidation** added the Excel and PDF forward exporters, optional pack thermal feedback and field integrity checks. All run on the existing Python and Qt stack.

![Vehicle cutaway showing traction components](../images/lab3d/visual_cutaway.png)

### Performance and reproducibility

Linux, Python 3.12, one OpenBLAS thread. Five timed repetitions of the 60-second benchmark after warmup gave medians of **0.918 ms backward** and **18.644 ms forward** without thermal feedback. Forward peak speed reached 12.8 m/s against a 16 m/s target, with RMS error 4.320 m/s. Process peak RSS including scientific-library imports was **95,560 KiB**. Reproduce with tools/benchmark_forward.py. GUI memory and integrated-GPU frame timing need separate measurement.

### Installation and Windows acceptance

Use a clean writable checkout and 64-bit Python 3.12. On Windows run the following from its root in Command Prompt.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install --no-deps .
.venv\Scripts\python -m evlab
```

With the pinned environment active, run packaging/qualify_windows.ps1 from PowerShell. It builds a wheel, installs into a new target directory and records the Windows build, GPU driver, wheel digest, smoke outputs and real renderer frames. This procedure awaits execution on Windows. Run packaging/build_windows.bat on Windows to build the one-folder distribution. Copy the entire dist/EVLab folder to a fresh Windows user account. Launch EVLab.exe and then run its --smoke option with a writable output directory. Inspect smoke.log, the course PDF and workbook. Record OS build, graphics driver, resolution, DPI and graphics preset. On integrated Intel hardware exercise picking, separation, cutaway, forward replay and fallback. Measure frame time and peak memory during the same scenario on each preset. For live FEMM qualification use a Python installation with pyfemm and FEMM 4.2. Solve a small case twice at distinct gap resolutions and retain geometry, currents, radial fields, solver logs and mesh convergence results. The frozen build excludes pyfemm. Native Windows, Intel graphics, live FEMM and comparison with measured vehicle data require external qualification.

### Release verification

**818 passed, 9 skipped, 0 failures** in 1,316.06 seconds for the complete collected suite on Linux. Six skips require the optional FEMM integration. Three require the official WLTC class 1 or class 3 input files. The synthetic demonstration cycle was exercised by the installed application. [Test-by-test results](qualification/pytest.xml) and [pytest summary with skip reasons](qualification/pytest.txt).


The release started at visual-excellence revision 32df30f. The installed Linux wheel contains the software at 902655a. Implementation history includes 1c5f031 (forward reports), 133ca81 (thermal feedback), 029b39d (field integrity), ed9f602 (editable hot-start temperature), 902655a (FEM geometry) and 0aa7b8e (Windows qualification script). All commits extend the existing visual-excellence branch.

The isolated wheel installation passed 12/12 checks including demo and cached data, multiprocessing optimization, course computations and scientific exports. The same installed wheel passed 10/10 OpenGL checks using Mesa on Xvfb, including picking, rotation, explosion, hiding, vehicle exterior and cutaway. The wheel SHA-256 was 0bad41105967e8cd69bb3fc39e11a1d43f1b8c3788af38b86aa44b721d1cee3f. The accompanying [wheel log](qualification/installed-wheel.txt) and [render log](qualification/mesa-render.json) preserve these observations.

The earlier next-generation milestone reported 797 passed and 10 skipped. Signature and visual-excellence used focused selections. Their counts describe different revisions. The regression command for this release is `python -m pytest -ra --junitxml=results.xml` from the checkout with the pinned dependencies.

### Supporting engineering records

- [Virtual laboratory design](../virtual_lab_report.md) and [physical assumptions](../assumptions.md)
- [Next-generation engineering results](../next_generation.md), [interval energy accounting](../energy_accounting.md) and [thermal integration](../thermal_validation.md)
- [Winding and FEM analysis](../fem_update.md) and [research workflow](../research_workflow.md)
- [Signature experience](EV_LAB_SIGNATURE_EXPERIENCE_REPORT.md) and [visual excellence](EV_LAB_VISUAL_EXCELLENCE_REPORT.md)
