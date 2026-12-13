# EV-LAB Traction
## Consolidated engineering and qualification report

The release candidate follows one identified induction motor from its equivalent circuit to the road. The dashboard exposes the motor curve. The vehicle workspace offers both cycle sizing and achievable-speed simulation. This milestone adds temperature-limited pack current, forward experiment exports and integrity verification for new FEM field recordings.

![Session dashboard with a completed vehicle experiment](../images/visual_dashboard.png)

### Electromagnetic Studio

The branch advanced from 0576bcf through 78fb8e9 (geometry and field data) to implementation **9a863c6e822b7935c581234ecf0919de03d9421c** (studio, controls and tests). The documentation commit that follows contains this report and release evidence.

| Baseline gap | Studio outcome | Status |
|---|---|---|
| FEM dialog and recorded frames | Preserve magnetostatic solver, replay and the original winding entry point | Implemented and validated in software |
| Geometry entered without a live section | Shared slot vertices, layer assignment, tree selection, clearance validation, dimensions and linked A/B views | Implemented and validated for 36/4 and 72/8 geometry |
| Previously CLI-only cage sweep | Configure bars, bridge, material, ring ratio, mesh, and slip range. Run ten points and inspect the complex fit | Experimental, native solve awaits qualification |
| Sampled radial field and static magnitude images | Synchronized ring and chart cursor, largest spatial harmonics, comparison at matched electrical phase | Implemented and validated with recordings |
| Element data absent | First harmonic solution exports topology, domains and unsmoothed field phasors | Implemented, awaiting live FEMM qualification |
| Native element viewport | Flat triangle values, real B arrows, four phasor views, point and line sampling | Validated with analytical fixtures, external validation pending |
| Comparative research | Synchronized design sections, shared scale and signed field differences. Existing CLI handles gap refinement | Partially implemented. Fitted-parameter sensitivity remains a separate study |
| Guided education | Predict the direction of the gap effect and test it against Carter’s approximation | Partially implemented. No new Academy lesson record |
| Lab 3D | The existing motor anatomy uses its own illustrative dimensions and rotor-bar rules | Individual FEM-to-3D selection and field extrusion not implemented |
| Native graphics and solver | Linux Qt and Mesa checks plus Windows procedure | Windows, Intel hardware and live FEMM externally blocked |

![Earlier FEM dialog with magnitude frame and air-gap plot](../images/06b_fem.png)

![New design view, 72 slots, eight poles and 44 illustrative bar domains](../images/studio_72.png)

**Design workflow.** Open Bobinage, choose either winding, then open the FEM dialog and Studio électromagnétique. The dialog supplies phase peak current, turns and material. The 72-slot default reduces slot width from 6 to 4 mm to maintain tooth clearance. The section and FEMM builder share opening, lip, body and layer split vertices. Circular bar centers come from Cage.centres. Select a winding region or bar on the section or through the tree. Two consecutive clicks measure Euclidean distance in mm. The drawing shows engineering regions. Small arcs and outlines use display approximations. The existing 3D motor remains illustrative.

**Investigation.** Pin the initial section A. Predict the direction of the fundamental change as the gap grows. Change only the gap, then compare the Carter estimates with fixed ampere-turns. The analytical estimate uses the actual winding phasors, slot pitch and opening. Zoom either section to compare the tooth clearance. Applying the candidate updates the static FEM case in the dialog. The study pitch is local to FEM, with no automatic change to the traction circuit. A harmonic cage configuration uses linear iron and its own execution path.

![Native replay of the bundled 18 A M-19 recording](../images/studio_36.png)

**Recorded fields.** The illustrated first frame has 720 angular samples and a 0.9668 T order-two peak. Click the ring or chart to select the nearest recorded angle. Pin an archive using Comparer and choose another with matching frame count, angular sample count and pole count. The display overlays the reference, plots the signed difference B minus A, reports spatial RMS and uses a common symmetric ring scale. The comparison is at equal electrical phase. Changing gap changes the mid-gap sampling radius. Compare one factor at a time for causal interpretation. The bins are one-sided peak amplitudes with DC and Nyquist handled separately. High orders can alias if angular resolution is insufficient.

**Element workflow.** On Windows with pyfemm, the harmonic worker generates a fresh experiment folder. To repeat with the default CLI frequencies use the following command. The GUI uses ten geometrically spaced frequencies across its specified bounds. Retain the actual frequencies in sweep.json for comparisons.

```text
python -m evlab.io.cage study --layers 3 --capture
```

Open sweep.json for linkage samples, fitted real and imaginary responses, residual and conditioning. Open field.npz for the first frequency. Native input groups identify air, copper, iron and aluminium. Input-model SHA-256, dimensions, winding, conductivity and frequency accompany the array data. The stored complex columns are A, Bx, By, Hx, Hy, Je and Js in Wb/m, T, A/m and MA/m² as appropriate. FEMM node indices are converted to zero-based connectivity. Field components are unsmoothed values evaluated at element centroids. Each triangle uses its own value throughout. The line probe samples 401 points between two clicks. Only the display of vector arrows is thinned to at most 500 samples. Angles are in degrees and phase at zero amplitude is undefined. Values exactly on a material interface depend on triangle ownership. No nodal smoothing, flux-line reconstruction or integrated rotor-bar current is claimed. Legacy PNG frames contain no topology.

**Windows study.** Run `python tools/qualify_cage.py --solve study3` from the checkout using a Python environment with the wheel and pyfemm installed. Use a new output folder. To recheck the existing files, omit the solve option. The checker enforces matching model hashes, first-frame mesh and frequency, four material groups, identical physical settings, ten samples per mesh, strictly increasing element counts and the two-percent fit and convergence gates below. A temporary analytical fixture exercised the checker and a changed model hash triggered rejection. This verifies the acceptance logic separately from the live solver. The finite-element model and solver version should also be inspected independently.

**Acceptance.** The 72-slot generator test checks 144 copper regions and all layer dividers against recorded geometry commands. A two-triangle fixture checks indexing, material IDs, magnitude and phase of 3 + 4j, rejection of zero-area elements and preservation of a 1-to-3 jump along a probe. A Qt test exercises the analytical sweep fit and the geometry-to-dialog path. For live acceptance, repeat with three gap densities. Compare element counts with FEMM, confirm material assignments and check ten interior centroid phasors across all four groups against unsmoothed FEMM readings at the saved coordinates. Proposed numerical agreement is relative error below 0.1% for resolved nonzero components. Verify native material group semantics and units before interpreting a field. Execution time and memory on production meshes remain open.

**Interaction measurements.** Three warm synchronous redraws at a 1380 × 860 Qt dialog size gave median times of 128.8 ms for the 72-slot section and 256.7 ms for the recorded view on the Linux host. The editor coalesces dimension events for 100 ms. These timings cover drawing and exclude human response, solver time and live COM extraction.


### Studio qualification at 9a863c6

**827 passed, nine skipped, zero failures across 836 distinct cases.** After interruption, the first 370 outcomes were mapped from pytest progress to the same collection order. The resumed command excluded those cases and ran the remaining 466, including the new studio tests. Six skips require pyfemm and three require external WLTC data. Eight warnings originate in Matplotlib’s use of a deprecated Qt high-DPI flag. See [initial progress](qualification/studio-first.txt), [reconstructed case list](qualification/studio-first.tsv), [resumed log](qualification/studio-end.txt) and [resumed JUnit](qualification/studio-end.xml).

The same application revision passed [12 installed-wheel checks](qualification/studio-wheel.txt) and [10 Mesa interaction checks](qualification/studio-render.json). Eight framebuffer reads ranged from 13.271 to 35.663 ms. The wheel SHA-256 was 2716d45caa02f6b9922c1a47b13729bd3467f81ddb9e8c5ca2402deef95e2196. The external qualification utility at 8afb549 adds the Windows acceptance checks described above. The application revision was unchanged by this utility and the final documentation commit.

### Baseline qualification at 0576bcf

**823 unique passes, nine skips and zero failures** across 832 cases. The complete regression run took 1,534.48 s and included 820 passes and nine skips. The supplemental run on the updated solver and motor code passed 42 cases with five skips in 5.48 s. Matching JUnit class and test names identified 44 overlapping cases and three additional passes for the cage geometry, analytical fit and two-resistance copper correction. Six unique skips require FEMM and three require external WLTC inputs. [Full log](qualification/pytest.txt), [JUnit](qualification/pytest.xml), [supplement](qualification/supplemental.txt) and [supplemental JUnit](qualification/supplemental.xml).

The installed wheel at 9d19f54 passed [12/12 smoke checks](qualification/installed-wheel.txt) and [10/10 Mesa checks](qualification/mesa-render.json). Its SHA-256 is e81b723e2f85dcf97e10b288617108bdf108aef8763035d526e72bca3acc4509. Eight framebuffer reads took 7.16 to 30.67 ms each on Xvfb. These measurements include readback after rendering settles. Real-time frame rate and Intel performance remain open.

The existing branch advanced from 7e46f4a through 00a4ada (requirements and field refinement), ded1ef4 (forward motor protection), 9d19f54 (experimental harmonic sweep) and fe1ada2 (additional copper and capture checks). The following documentation commit contains the consolidated evidence.

| Final scope | Qualification |
|---|---|
| Harmonic spectrum comparison and analytical circuit fit | Complete and validated on analytical references |
| Cage generation and native sweep | Implemented, awaiting external solver qualification |
| Motor and battery temperature protection | Partially implemented, verified numerical approximations |
| FEM-to-traction replacement | Blocked pending independent parameter validation |
| Desktop, visualization, Academy and exports | Partially implemented, software checks passed on Linux |
| Windows installation and Intel rendering | Procedures implemented, awaiting external qualification |
| Single-layer winding, transient FEM, dynamic dq and FOC, converter and cell balancing | Not implemented |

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
| Thermal | Two-node motor heating uses interval losses, duration and cooling parameters. The optional forward pack model uses a lumped temperature and limits current in both directions. Its illustrative parameters require calibration. Optional forward motor feedback is partially validated below. |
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

### Motor protection and achievable speed

In workspace 4 choose **Dynamique directe**, enable **Thermique moteur**, set the initial temperature and run the experiment. Inspect the achieved trace beside the request, step through a constraint and export the interval table. Temperature options are independent for the pack and motor. The PDF gives event counts and CSV and Excel preserve winding and rotor temperatures and copper heat sources.

The forward model uses two independent conductor nodes with constant 25 °C ambient. Illustrative winding and rotor capacitances are 3500 and 5000 J/K and conductances are 6 and 4 W/K, respectively. Each uses the same exponential update as the pack with its own corrected copper power. The map supplies currents and losses at each candidate operating point. The ratio for each conductor is

$$r=(234.5+T)/(234.5+T_{ref}),\qquad P_{new}=P_{map}+(r_s-1)P_{Cu,s}+(r_r-1)P_{Cu,r}.$$

Temperatures are in degrees Celsius. The stator reference follows the map or identification temperature with a 20 °C fallback. The rotor uses a copper-equivalent law referenced to 20 °C. This approximation freezes currents during the resistance correction. Slip, voltage demand, iron loss and the breakdown envelope retain their mapped values. The example TD5 motor sets stator resistance to zero. Its winding therefore cools passively. A regression with 0.25 Ω stator resistance checks both heat sources and the exact terminal-power increment from 20 to 80 °C.

The hotter node reduces the allowable phase RMS current linearly from the drive limit at 120 °C to zero at 155 °C. A trip holds until both nodes cool to 135 °C. The force search then admits feasible torque again. Tests cover analytical cooling, restart, the electrical work ledger and step refinement. This is a partially validated teaching approximation. Calibration requires actual resistances, temperature limits, rotor material and heat-transfer data.

![Forward experiment starting at 140 °C](../images/motor_feedback.png)

The 60 s demo ramp uses target knots (seconds, m/s) at (0,0), (10,16), (40,16), (60,0), an 80 by 60 torque-speed grid, default quadricycle and demo pack at 80% SOC. Results from the same solver follow.

| Start | Step, s | Speed at 9 s, km/h | Distance, m | End rotor, °C |
|---|---:|---:|---:|---:|
| Feedback off | 1 | 45.34 | 709.29 | — |
| 25 °C | 1 | 45.34 | 709.29 | 30.89 |
| 140 °C | 1 | 16.19 | 519.11 | 138.55 |
| 140 °C | 0.5 | 16.20 | 519.40 | 138.56 |
| 140 °C | 0.25 | 16.21 | 519.52 | 138.60 |
| 155 °C | 1 | 0 | 0 | 148.91 |

Distance at 140 °C changed by 0.405 m between the coarsest and finest steps. At 1 s, median runtime over five repeats after warmup was 8.89 ms disabled, 9.45 ms cold and 34.30 ms hot, including repeated force searches. These are Linux host timings.

### Electromagnetic architecture and external acceptance

The existing magnetostatic workspace resolves instantaneous imposed currents. For two saved cases differing only in increasing gap layers, run the following in a source installation.

```text
python tools/compare_fem.py coarse fine > comparison.json
```

This records input hashes, relative field L2 change on aligned grids, fundamental amplitude change and mean spatial peak amplitudes by mechanical order. The one-sided Fourier transform retains the original DC and Nyquist scaling. A test with 0.9 T and 1 T second-order waves recovers 10% change. A mesh study needs actual independent solutions.

The optional harmonic research command follows David Meeker's [FEMM induction motor example](https://www.femm.info/wiki/InductionMotorExample) and the [FEMM manual](https://www.femm.info/wiki/Manual). The generated 2-D locked-rotor geometry reuses the double-layer stator. It adds 28 circular aluminium bars of 3 mm radius beneath a 1 mm bridge with a common parallel circuit and zero net external current. Iron has constant relative permeability 4000. Bar conductivity is 34.45 MS/m divided by one plus a user-supplied equivalent ring/bar resistance ratio. A zero ratio assumes ideal end connections. This lumped sensitivity approximation omits axial currents in the rings and their leakage reactance.

The native command drives three balanced peak phasors at ten slip frequencies from 0.1 to 64 Hz, saves FEM inputs and phase-A flux linkage per ampere, then fits positive parameters using complex nonlinear least squares.

$$L(f_s)=L_\ell+M/(1+j2\pi f_s M/R'_r).$$

Here leakage is lumped on the stator side. Analytical verification recovers 4 mH leakage, 80 mH magnetizing inductance and 0.75 Ω referred rotor resistance. Conjugated input, intersecting bars and unbracketed peaks are rejected. Fit residual and Jacobian conditioning are diagnostics. The solver path awaits external execution. Field-derived traction coupling remains blocked by circuit convention, geometry correspondence and lack of measured linkage evidence. The fitted quantities stay in a research file. The active Γ circuit receives no automatic parameter changes. The model does not solve time-domain motion.

**Windows qualification checklist**

1. Install the pinned Python environment, FEMM 4.2 and pyfemm. Record actual package versions and machine identity. Run the existing wheel and graphics checks. Require 12 successful smoke checks and 10 successful renderer checks. Record Intel driver and frame times on all presets.
2. Run the following commands from a fresh working directory. Preserve model files, answers, sweep JSON and fit JSON for each density.

```text
python -m evlab.io.cage mesh3 --layers 3
python -m evlab.io.cage mesh6 --layers 6
python -m evlab.io.cage mesh12 --layers 12
```

3. Inspect the cage cross section and the assignment of bar circuits. Require ten finite samples per run, positive increasing mesh counts at corresponding frequencies, a bracketed imaginary peak, positive fitted parameters and agreement with the prescribed peak phase current within 10 microamps. Confirm mesh-dependent changes directly in FEMM.
4. Proposed screening gates are less than 2% relative complex fit residual and less than 2% change in each parameter between the finest two meshes. For the separate magnetostatic sweep require less than 1% change in fundamental and less than 2% relative field L2 change. Investigate deviations before using any fit. These are proposed acceptance tolerances, pending physical reference data.
5. Verify the documented hot start, trip and recovery, inspect exported SI columns and compare Excel against CSV. Run the distribution on a second Windows machine. Archive failures and native performance evidence alongside the raw data.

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

### Previous qualification at 7e46f4a

**818 passed, 9 skipped, 0 failures** in 1,316.06 seconds for the complete collected suite on Linux. Six skips require the optional FEMM integration. Three require the official WLTC class 1 or class 3 input files. The synthetic demonstration cycle was exercised by the installed application. [Test-by-test results](qualification/baseline-pytest.xml) and [pytest summary with skip reasons](qualification/baseline-pytest.txt).


The previous release started at visual-excellence revision 32df30f. The installed Linux wheel contains the software at 902655a. Implementation history includes 1c5f031 (forward reports), 133ca81 (thermal feedback), 029b39d (field integrity), ed9f602 (editable hot-start temperature), 902655a (FEM geometry) and 0aa7b8e (Windows qualification script). All commits extend the existing visual-excellence branch.

The isolated wheel installation passed 12/12 checks including demo and cached data, multiprocessing optimization, course computations and scientific exports. The same installed wheel passed 10/10 OpenGL checks using Mesa on Xvfb, including picking, rotation, explosion, hiding, vehicle exterior and cutaway. The wheel SHA-256 was 0bad41105967e8cd69bb3fc39e11a1d43f1b8c3788af38b86aa44b721d1cee3f. The accompanying [wheel log](qualification/baseline-installed-wheel.txt) and [render log](qualification/baseline-mesa-render.json) preserve these observations.

The earlier next-generation milestone reported 797 passed and 10 skipped. Signature and visual-excellence used focused selections. Their counts describe different revisions. The regression command for this release is `python -m pytest -ra --junitxml=results.xml` from the checkout with the pinned dependencies.

### Supporting engineering records

- [Virtual laboratory design](../virtual_lab_report.md) and [physical assumptions](../assumptions.md)
- [Next-generation engineering results](../next_generation.md), [interval energy accounting](../energy_accounting.md) and [thermal integration](../thermal_validation.md)
- [Winding and FEM analysis](../fem_update.md) and [research workflow](../research_workflow.md)
- [Signature experience](EV_LAB_SIGNATURE_EXPERIENCE_REPORT.md) and [visual excellence](EV_LAB_VISUAL_EXCELLENCE_REPORT.md)
