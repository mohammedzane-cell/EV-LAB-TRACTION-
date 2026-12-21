# EV-LAB TRACTION
## Consolidated engineering and qualification report

### Professional Signature Edition

**Electric Machines & Electric Mobility Research Studio**

ME3 · École Nationale Polytechnique, Alger

The session dashboard now leads directly to three instruments for drive control, inverter switching and electromagnetic design. A student can step to a load change, examine the same sample in two coordinate frames and inspect its voltage command. A researcher can follow one air-gap sample through a recorded electrical period. The session keeps the source machine distinct from each local experiment.

![Before · 87c674a, original session overview at 1366 × 768](../images/professional_before.png)

![After · installed application at 1366 × 768 with direct routes to the studios](../images/professional_home.png)

**Release boundary.** The [development branch](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/feature/ev-lab-visual-excellence) advances from [87c674a](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/commit/87c674a51c49c28da2bebf005b18f26e4cf9b846). The [qualified application](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/commit/e148d67c0c871c1be92a3524ae4af02d5c4a7aca) is e148d67. The following sections retain earlier results under their own milestones. Current software evidence covers Linux, including Mesa rendering.

### From identification to a controlled load step

**Design review.** The nine numbered workspaces already supported the engineering chain. Reaching FOC, PWM or the FEM designer required knowing which secondary window to open. The new scrollable sidebar groups those investigations by discipline. Ctrl+K finds commands with or without French accents. Ctrl+0 returns to the dashboard, Ctrl+1 through Ctrl+9 preserve the original page order, and F1 keeps the course links. The rail contracts below 1320 logical pixels. F11 releases the screen for inspection.

**Session architecture.** The outer Qt stack holds the dashboard, the original pages and three studios created on first use. Embedded and standalone views use the same instrument classes. The sidebar retains settings, last results and cursor position in memory. Navigation pauses playback. A changed source raises a warning and reloading requires confirmation. Export before reloading or closing. Contextual dialogs still open separate experiments. The vehicle page marks an earlier prescribed run when its inputs differ and protects a gear edit made during computation.

![Light theme · load event with linked speed, torque and current traces](../images/professional_light.png)

**Reproduce the investigation.** Load the demonstration in Identification and choose Identifier. Check the envelope and efficiency map, then use Ctrl+Shift+F. Choose Charge in Événements. Compare the torque demand with q current and actual speed. Select a block to change its four channels or isolate a single plot. Try Inversion and select Retour DC. Event navigation moves to the first qualifying sample, including limits and thermal reduction when present. Negative DC power describes the ideal source in this experiment. Battery acceptance belongs to the vehicle simulation.

**Inspect and export.** Standard pyqtgraph plots support double-click or Ctrl+Enter for individual inspection. Hide named traces temporarily, reset the axes and exit with Escape. Affichage can enlarge axis text. The FOC CSV records the last completed trajectory. Ctrl+Shift+P opens a separate switching experiment. Use MLI within FOC to inspect the held command. Session PDF and Excel, forward-drive exports and the FOC CSV have different scopes.

### Reading current and flux at one instant

![FOC · the estimated frame and the stationary frame share one sample with the analytical machine](../images/professional_vectors.png)

The paired vector instrument calls the existing Clarke transform on the three phase currents. At sample $k$ the plant gives rotor flux magnitude and electrical angle. The observer gives the controller axis $\hat\theta$ including its low-flux hold. Both vectors rotate by the same angle. With $p$ pole pairs,

$$
\psi_r = |\psi_r| e^{j\theta_r}, \qquad
i_d + j i_q = i_s e^{-j\hat\theta}, \qquad
\psi_d + j\psi_q = \psi_r e^{-j\hat\theta}.
$$

$$
T_e = \tfrac32 p\,(L_m/L_r)\,(\psi_d i_q-\psi_q i_d).
$$

A nonzero $\psi_q$ can reveal observer misalignment. The observer axis and mechanical shaft angle are separate quantities. The dashed circle indicates the instantaneous peak current limit. Current in A and flux in Wb have independent scales fixed across the record. Comparing arrow lengths across units has no physical meaning. The numerical readout provides an alternative to colour. No smoothing or new integration occurs during inspection.

**Consistency check.** At indices 0, 3500 and 8200 the rotated currents agree with the stored d and q channels and rotation preserves the modeled flux magnitude. At index 8300 the installed application also reproduced the recorded torque within $10^{-10}$ N·m. This checks reference-frame consistency. The 3D bands represent analytical fundamentals driven by sampled signals. The observer benchmark and thermal assumptions appear in the dynamic model section.

**Scientific boundary.** The Python numerical core and I/O models are unchanged from 87c674a. The FOC plant, switching reconstruction, FEM studies and drive-cycle solver retain separate assumptions and clocks. Selecting a geometry or viewing a field cannot silently replace the identified circuit.

### Following the air-gap probe

![Studio FEMM · recorded circular samples, analytical reference and linked 3D location](../images/professional_gap.png)

**Ctrl+Shift+M** opens the design studio. Choose Entrefer FEM and select Point 120. Change Image while following the marker in the section, curve and optional 3D view. Point is one-based. A click selects the nearest angular sample on the circle. The label identifies recorded or in-session data, frames derived by symmetry and missing solve provenance. The orange Carter curve is analytical. Only the sampled ring carries numerical field values in this view.

Pin A and select B to read the local difference $B_{r,B}-B_{r,A}$ in tesla and the spatial RMS across the circle. The comparison requires matching frame counts, sample counts, pole counts and angular coordinates within $10^{-10}$ rad at the selected frame. It compares equal phase indices on the prescribed electrical grid. If radii differ, each sample lies at its own design’s mid-gap. No adjustment aligns different geometries. A separate archived probe check read +0.0132873 T at 90.250° and radius 64.750 mm.

**Solver recovery.** The asynchronous static FEMM job previously returned two values to a handler expecting three. The job now reports the result, archive location and any save warning together. Tests injected a known recording at the solver boundary, exercised successful and denied cache writes and verified continued access to the result. This tests delivery and recovery. A live solve still needs FEMM and pyfemm.

**Lab 3D.** Keyboard selection identifies a motor or vehicle part. Group isolation preserves individual visibility choices. Orthographic projection helps compare alignment without perspective. The scene uses the existing procedural geometry and quality controls. Non-3D inspection remains available. The mechanical housing, vehicle body and end turns are illustrative. A planar field extrusion cannot resolve axial end effects.

### Release qualification and limits

**Regression ledger.** Each row describes its own execution or comparison. Test identity uses the JUnit class and case name.

| Evidence | Passed | Skipped | Failed |
|---|---:|---:|---:|
| Published baseline at 87c674a | 846 | 9 | 0 |
| One full run at d336774, 749.60 s | 844 | 9 | 6 |
| Targeted recheck at e148d67, 47.26 s | 15 | 0 | 0 |
| Latest result per unique case | 850 | 9 | 0 |

Three failures exposed course buttons indexed by the new visual order. The other three concerned the Help menu, platform label and desktop title. Restoring those contracts fixed all six. The recheck covered them and nine related cases. The final row replaces only rechecked outcomes. No second full run was performed. Six skips require pyfemm or FEMM and three require official class 1 or 3 WLTC data. Matplotlib emitted 16 Qt deprecation warnings in the full run and eight in the recheck.

All 855 prior case outcomes match after correction. Four new cases cover linked views, stale inputs, keyboard access, recording probes and result delivery. No historical tests changed. An inventory of the nine original tabs retained all 233 named entries including aliases, with 18 tooltip extensions and four additions. Seven course links and all nine menu commands remain. Affichage gained three actions. This inventory checks exposed properties and does not cover every dialog permutation.

[Full log](qualification/professional-suite.txt) · [Full JUnit](qualification/professional-suite.xml) · [Recheck](qualification/professional-recheck.txt) · [Recheck JUnit](qualification/professional-recheck.xml) · [Comparison and wheel digest](qualification/professional-summary.json)

**Installed package.** Python 3.12.14, PySide6 6.12.0, NumPy 2.4.6 and pyqtgraph 0.14.0 on Linux. The wheel was installed outside the checkout. All 78 Python, QML and stylesheet files matched the source by digest. Dependency checks passed. The [12 startup checks](qualification/professional-smoke.txt) exercised demo data, two archives, an envelope, a cycle, multiprocessing optimization, 201 course calculations, PDF and workbook exports.

**Graphics.** Xvfb with Qt xcb and Mesa OpenGL passed [10 desktop checks](qualification/professional-ui.json), [three checks at 150%](qualification/professional-scaled.json), [nine control checks](qualification/professional-foc.json) and [nine electromagnetic checks](qualification/professional-em.json). Eight standard and five scaled layouts had no reported geometry issues. The captures include 1100 × 650, 1366 × 768 and 1920 × 1080 at standard scale, with the two smaller sizes also exercised at 150%. Visual inspection covered both themes. The original overview used Qt offscreen. The new images come from the installed application.

### Performance and release status

![Lab 3D · battery selected by part name through the transparent vehicle](../images/professional_vehicle.png)

The standard check measured **1.309 s** from window construction through the first event processing after imports. The median of five warm dashboard-to-FOC round trips was **131.44 ms**. Process peak resident memory reached **769,148 KiB** including 3D views and captures. The shorter 150% pass recorded 1.358 s, 149.39 ms and 427,220 KiB respectively. Its smaller workload precludes a scaling comparison. The electromagnetic mesh took a median 37.955 ms for 38,824 triangles in Eco and 66.997 ms for 134,860 triangles in Normal. These are build times. Frame rate and Intel performance remain unmeasured.

- **Implemented and validated in the test environment.** Direct studio access, source warnings, linked vector and event inspection, archive probes, keyboard selection, projection changes, visibility restoration and installed-wheel checks. Earlier scientific qualifications below remain scoped to their stated models and references.
- **Partially validated.** Layout, navigation, focus and accessibility were sampled on Linux. Native assistive technology and all driver and display combinations remain untested.
- **Experimental.** Thermal proxies, harmonic cage identification and 2D-derived extrusion retain the limitations documented below.
- **Incomplete.** The French interface remains primary. Some plotting actions and scientific decimal points follow upstream conventions. Full English localization, persistent studio project files and a global text-size selector are outside this build.
- **Externally blocked.** Native Windows and Intel GPU checks, live FEMM qualification, missing official cycles and experimental motor or vehicle measurements require external resources.

Run the installation procedure below, then use **python -m evlab --smoke build/smoke** and **python tools/signature_check.py --out build/inspection** on a graphics desktop. Record the driver, scaling and renderer on Windows before distribution. This edition adds original Qt drawings and application captures. It introduces no new dependency, external asset or licensing obligation.

### Dynamic induction motor and rotor field orientation

**Release scope.** The existing [visual-excellence branch](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/feature/ev-lab-visual-excellence) advanced from 8dd9083, including the requested d045347 reference. Commit 89e6f61 introduced the plant and controller. Commit 604162f added separate energy checks, benchmarks and sampled protection. [0542f7a](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/commit/0542f7a71df452b166dbbf90b7aa6a971c58253e) integrated the interface, switching inspector, analytical animation and CSV export. All use existing dependencies and procedural assets.

**First investigation.** Open Studio FOC from Rendement or Labo 3D. The initial run applies and removes a 12 N·m load. Select PI vitesse. At 0.8 s the speed falls, the regulator calls for more q current and torque rises. Click a trace or drag the slider. All four plots, signal values, the optional machine and the held PWM vector follow that sample. Use Début, Lecture and Pause to replay. The time multiplier affects display only. Editing controls leaves the last result and its export intact until a new run succeeds.

![Load pulse on the shared TD5 motor, with the speed PI selected](../images/foc_load.png)

**Model boundary and provenance.** The Studio snapshots the session motor, available drive current setting and inverter controls. Studies do not overwrite identification, traction maps or FEMM results. The nominal TD5 Ex 1 inputs are course data. The star phase values are 230 V RMS, 50 Hz, two pole pairs, zero stator resistance, 2 Ω referred rotor resistance, 46 Ω magnetising and 4 Ω leakage reactance. A different identified motor changes these inputs. All controls in the Studio are local to that experiment.

- Divide the two reactances by rated electrical angular frequency. Assign fraction a of total leakage to the stator and the rest to the referred rotor. Then $L_s=L_m+aL_\ell$, $L_r=L_m+(1-a)L_\ell$, $k=L_m/L_r$ and $L_\sigma=L_s-k^2L_r$. Default a = 0 preserves the TP3 Γ series placement with the iron shunt open. A nonzero split changes the approximation. The terminals layout with nonzero stator resistance is also approximate. Neither the split nor the inertia and viscous friction follow uniquely from the Γ data.
- TD5 gives $L_m=146.42$ mH, $L_\sigma=11.71$ mH and $T_r=L_r/R'_2=79.58$ ms. The default inertia, friction, 600 V ideal bus and 20 A RMS limit are assumptions. Rated peak flux uses $\sqrt{2}V_{ph}/\omega_n$. The model neglects core loss, saturation, harmonics of winding distribution in the plant, skin effect, spatial saliency and encoder imperfections.
- Winding resistance follows the existing copper law only with a known temperature reference. Referred rotor resistance assumes 20 °C and a copper-law proxy. The existing demonstration winding and frame capacitances and thermal resistances receive stator and rotor copper losses respectively. The frame temperature is a proxy for the rotor. Use the hotter node for a linear current reduction from 110 to 155 °C by default. Reaching cutoff stops the calculation. TD5 has no stator Joule heating. This thermal response needs calibration.

**Plant and frames.** Balanced peak vectors use $x_\alpha+jx_\beta=2(x_a+x_b e^{j2\pi/3}+x_c e^{-j2\pi/3})/3$. The inverse takes the real projections on those three axes. Park rotation multiplies by $e^{-j\hat\theta}$, with the inverse using the opposite sign. The plant integrates stationary flux linkages. Its currents, encoder speed and the estimated rotor frame yield the synchronous d and q channels. Mechanical angle and encoder speed use radians and rad/s. Electrical speed contains the pole-pair factor p.

$$
i_s=(\psi_s-k\psi_r)/L_\sigma,\qquad i_r=\psi_r/L_r-ki_s
$$
$$
\dot\psi_s=v_s-R_s i_s,\qquad \dot\psi_r=-R'_2i_r+jp\Omega\psi_r
$$
$$
T_e=\tfrac32 p k\,\operatorname{Im}(\psi_r^* i_s),\quad
J\dot\Omega=T_e-T_L-B\Omega,\quad \dot\theta_m=\Omega
$$

A positive signed load subtracts torque. The plant uses implicit midpoint substeps under a held stationary voltage. A complex two-equation solve at the trial midpoint speed is coupled to a scalar mechanical iteration. Nonconvergence raises a diagnostic. Temperatures integrate explicitly with midpoint losses. Resistances update at the controller rate. The trace starts at rest, with unenergised windings. Simulation duration rounds to the nearest control period.

**Energy and regeneration.** The averaged lossless bridge uses $P_{dc}=\tfrac32\operatorname{Re}(v_s i_s^*)$. Magnetic energy is $\tfrac34(L_\sigma |i_s|^2+|\psi_r|^2/L_r)$ and kinetic energy is $J\Omega^2/2$. Integrate midpoint electrical input less both copper losses and electromagnetic work to check magnetic energy. Compare electromagnetic work less viscous and external load work with kinetic energy. Positive and negative input energy are accumulated separately at the substeps. The plotted power is sampled at command boundaries. Its discrete sum need not equal midpoint integration. Negative DC power returns to a reversible ideal source. No battery acceptance, DC capacitor, switching ripple or device loss is inferred.

![Braking during reversal. The signed power is negative before mechanical speed crosses zero.](../images/foc_brake.png)

**Observer and control law.** The observer uses measured stator current and simulated encoder speed at consecutive controller boundaries, averaged over the sample. Its midpoint update solves
$\dot{\hat\psi}_r=(L_m i_s-\hat\psi_r)/\hat T_r+jp\Omega\hat\psi_r$.
The estimated resistance is the user ratio times the nominal or temperature-corrected value. The rotating axis follows the estimated angle. Below 3% rated flux, hold the last axis and suppress torque and slip. True flux and torque are logged for evaluation only. In orientation, $\omega_{sl}=L_m i_q/(\hat T_r|\hat\psi_r|)$ and $\omega_e=p\Omega+\omega_{sl}$.

- The d reference ramps over 40% of the preflux interval. The q reference follows the limited torque request divided by $1.5pk|\hat\psi_r|$. In torque mode this is flux-based torque regulation through the q-current loop, without a torque sensor. Zero slew selects a step. Speed mode uses an acceleration-limited reference, viscous and inertial feedforward and a PI with conditional integration at the torque limit. The acceleration setting limits the reference slope.
- Independent current PIs use $R_s i+k(L_m i_d-|\hat\psi_r|)/\hat T_r+j\omega_e(L_\sigma i+k|\hat\psi_r|)$ feedforward. Back-calculation adds 0.25 times the saturated minus requested voltage each sample. The stationary command advances by half a sample of electrical angle for the hold.
- Initial tuning uses $\omega_i=2\pi\min(250,f_c/40)$ and $\omega_n=\min(2\pi\,8,\omega_i/20)$ in rad/s. Current gains are $K_p=L_\sigma\omega_i$, $K_i=(R_s+k^2R'_2)\omega_i$. Speed gains are $K_p=\max(0,1.9J\omega_n-B)$ and $K_i=J\omega_n^2$. These are starting gains based on the transient RL pole and a damped mechanical loop. The speed PI runs at the same sample rate with lower bandwidth. Manual gains can destabilise the drive.
- The peak voltage circle is $V_{dc}/2$ for SPWM or $V_{dc}/\sqrt3$ for SVPWM. The direct axis has priority in a 95% current command circle. A measured sample beyond the full thermal limit ends the trace at that sample. Gross divergence aborts the run. Field weakening reduces the nominal request toward $0.83V_{max}/|\omega_e|$ with additional flux decay feedback. At elevated speed a motoring q-current search reserves 4% voltage using estimated slip. Regeneration retains vector saturation. These engineering margins cannot guarantee physical flux or intersample current under parameter error. MLI reconstructs one ideal switching period using the selected held command and the existing inverter routine.

**Observer experiment.** Set the rotor proxy to 120 °C and compare enabled and disabled resistance correction. At 0.4 s the uncorrected estimate lags the simulated rotor angle. The flux exceeds its nominal target even while speed ultimately tracks. The controller cannot use the simulated true flux to conceal this error.

![Thermal reduction and deliberate rotor resistance mismatch, with linked electrical angles and 3D currents](../images/foc_observer.png)

**Display and data.** The 3D mode reuses the Studio mesh for four or eight poles, with the matching winding when available or the representative 36/4 or 72/8 winding. It uses illustrative dimensions and bar counts. The yellow marker and cage rotate with mechanical angle. The inner band shows the signed rotor-flux fundamental referred to the phase-A spatial axis. The outer band uses the winding MMF phasors times actual phase currents. Slot sides use their winding signs and phase currents. Cyan indicates positive and copper negative. Intensities are normalised to nominal flux or the configured peak current and clipped for display only. These are analytical projections, independent of FEMM. Fast playback can alias, so use slow replay and the cursor. Other pole counts retain the numerical plots. Software-only graphics retain the 2D workspace.

CSV begins with a comment containing JSON settings, gains, units and metrics, then named columns and sampled data. Read with a CSV reader that skips the first line. The hardware-independent solver runs on a cancellable worker. The UI bounds runs to 150,000 controller intervals and 600,000 integration steps.


**Pre-test acceptance targets.** Use the shared TD5 Ex 1 course machine, 600 V SVPWM, 20 A RMS limit, 10 kHz control, two midpoint steps per command, 20 °C starts, J = 0.08 kg m² and B = 0.012 N m s/rad. Establish flux for 0.25 s, ramp at 400 rad/s² to 1000 rpm, then observe to 1.6 s. Require 10–90% rise within 0.18–0.26 s (ideal ramp 0.209 s), overshoot below 5%, 2% settling by 0.65 s absolute, final speed error below 1%, flux vector RMS error below 1% of nominal and settled current error below 0.5 A peak-vector RMS. A 12 N m disturbance from 0.8 to 1.1 s should stay within 10% speed deviation and recover within 2% by 1.3 s. These are teaching targets for the specified ramp and bandwidths, not manufacturer specifications.

Require no voltage or current command outside its circle, actual nominal current below the 20 A RMS-equivalent ceiling, signed energy closure within 0.1% of gross electrical exchange and less than 1 rpm peak trajectory change on halving the integration step at fixed control period. Compare torque at 4% slip with the compatible steady Γ circuit within 0.1%. Verify negative DC energy flow on braking and tracking within 2% after reversal. No hardware qualification is implied.

**Numerical results.** The [installed-wheel benchmark](qualification/foc-benchmark.json) met the stated targets. Rise time and settling time measure the first command after preflux, before any load or reversal event. Settling requires at least 20 ms of observations inside the band. Final error averages the last 50 ms of that first interval. Rise and overshoot use the final requested level, including the ramp. Missing crossings are left undefined.

| Check | Observed on TD5 |
|---|---|
| Nominal speed ramp | Rise 209.6 ms, settling 256.5 ms after preflux or 0.5065 s absolute, overshoot 0.216%, end error below 0.001 rpm |
| Current and voltage | Peak 15.408 A versus 28.284 A limit, 239.745 V versus 346.410 V peak. Current vector RMS tracking error 0.256 A overall and 0.0000142 A after 0.65 s |
| Current-model flux | Nominal RMS vector error 0.475 mWb, approximately 0.046% of nominal. Hot rotor with correction 0.402 mWb, without correction 128.034 mWb |
| Mechanical disturbance | Peak deviation 10.808 rpm. Error below 0.002 rpm from 1.3 s to the end |
| Torque step | 8 N·m requested, 7.984 N·m final. Rise 1.1 ms, overshoot 6.91%, settling 11.7 ms. Shaft speed is free in this mode |
| Braking and reversal | Braking returned 351.73 J to the ideal bus. Separate reversal reached −999.9998 rpm |
| Field weakening | 2400 rpm reached. Peak 333.814 V and 22.621 A. SPWM and SVPWM tests also exercise a 1900 rpm step, vector saturation and PWM reconstruction |
| Energy | Nominal gross draw 695.428 J and return 0.992 J. Maximum magnetic and mechanical balance residuals below 6 × 10⁻¹² and 4.1 × 10⁻⁷ J respectively |
| Integration refinement | 50 to 25 µs plant step at 100 µs control period changed speed by at most 0.000672 rpm. Observer RMS error rose to 0.594 mWb because the measured-current interpolation remains at the controller rate |
| Fixed speed | At +4% slip the dynamic torque was 20.0880 versus 20.0778 N·m. At −4% it was −20.0676 versus −20.0778 N·m. Both relative differences were 0.051% |

The fixed-speed bench uses one second of 50 Hz excitation, 50 µs midpoint steps and a sinusoidal stator integration constant to avoid a DC offset with zero stator resistance. The initial rotor flux is zero. Since the ideal stator places the applied voltage directly on the magnetising branch, removing the iron shunt does not change the TD5 torque. No equivalence of total current or loss is claimed. A nominal 16,001-sample simulation took 0.460 s on this Linux host, and the refined run took 0.627 s. These single measurements exclude rendering and file output. They do not establish real-time performance.

**Qualification at the dynamic FOC milestone.** **846 passed, nine skipped, zero failures** in 1,008.81 s. The single full pytest run covered all 840 cases from 8dd9083 and 15 additional cases. Six skips require pyfemm and three require the official WLTC class 1 or class 3 inputs. [Run log](qualification/foc-suite.txt) · [JUnit results](qualification/foc-suite.xml).

- Implemented and validated in software for the cases above — dynamic plant, encoder-based observer, cascaded PI loops, thermal current command reduction, sampled overcurrent trip, five operating scenarios and linked numerical export.
- Implemented and partially validated — manual tuning for arbitrary session motors, optional temperature correction, voltage reserve heuristic, analytical spatial display and switching inspection. Gain margins, protection response and motor-specific temperatures need independent validation.
- Outside this model — sensorless control, closed battery and DC-link dynamics, switching transients, direct torque sensing, transient FEM, and coupling to the road-load solver. The existing drive-cycle and FEMM workflows remain available independently.
- Externally blocked — native Windows and Intel qualification, live FEMM and physical drive measurements. The controller is a simulation experiment and has no hardware command path.

The Linux wheel passed [12 startup checks](qualification/foc-smoke.txt), [nine FOC graphics and interaction checks](qualification/foc-render.json) and [nine existing Studio checks](qualification/foc-studio.json). The three screenshots above are captures of that installation. The wheel SHA-256 was `bcf7fb65741dce28138e5f96643c37c9ca689fc2bb8bdc75b6c6a8a9ecebea69`. Reproduce with the pinned environment and installed package. On headless Linux use the Xvfb graphics prefix in the next section.

```text
python tools/foc_benchmark.py
python tools/foc_render_check.py --out foc-frames
python -m pytest tests/test_foc.py tests/test_gui_foc.py
```

### Unified 3D electromagnetic inspection

[Development branch](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/feature/ev-lab-visual-excellence) · [starting point d045347](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/commit/d045347c8c47b0560ac0e83c37090922ef9f28e5) · [tested implementation 0955d2e](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/commit/0955d2eefbdc378689640ffb5b04ab2c1ac00594)

**Before.** The designer shared slot vertices with FEMM. The motor in traction playback used typical dimensions, an enlarged gap and its own bar-count rule. There was no link between an element in a recorded solution and the motor display.

![Before, the 72-slot designer at d045347](../images/studio_72.png)

**After.** Open Labo 3D → Machine FEM / 2D + 3D, or open Studio from the winding tab and enable Labo 3D. Edit dimensions, choose a material and enable the cage for the linear harmonic case. Switch to Section, select one layer or a bar, and verify the highlighted region, coordinates and phase signs. Use Isométrie to remove stator pitches or separate the assembly. The inspector pauses traction playback when launched from Lab 3D. The electrical cycle advances recorded frames or locked-rotor phase. It never commands mechanical speed.

![After, 72 slots and eight poles with 44 bars, 75-degree opening and phase colours](../images/studio_cut.png)

![Orthographic section after clicking the first aluminium bar in the 3D view](../images/studio_section.png)

![Full axial separation, with copper colour selected](../images/studio_exploded.png)

**Geometry and design decisions.** Commit 16f83a4 adds the geometry adapter and phasor sampling. Commit 0955d2e connects the existing Qt Quick 3D bridge, QML scene, Studio, probes and qualification tooling. No additional dependency, external asset or licensing change. The traction animation remains available with its original illustrative anatomy and thermal interpretation.

- The source is the FEM case and optional cage. Slot i has mechanical angle 2πi/Z. The top side returns to the bottom of slot (i+y) modulo Z with reversed sign. Keys top_i, bottom_i and bar_i are zero-based. The interface numbers components from one. The winding table supplies both phases and signs.
- FEMM and the plot use millimetres. The solid builder converts once to metres for the existing scene contract. The bridge converts back to display millimetres. The shaft axis is z with active faces at ±L/2. The planar mesh retains its original x and y. Slot corners and circular bar centres come directly from the solver builder. Rotor radius is bore radius minus gap. Circular faces are polygonal approximations.
- A repeated triangulated tooth pitch, closed layer prisms and a perforated rotor replace the illustrative machine in this inspection mode. The stator cut removes whole pitches up to half the circumference. The front section hides external mechanics. The sliders are visual inspection aids. They do not edit a solved machine.
- Shaft stubs, bearings, cooling fins, housing, lamination marks, bar connections and coil returns are illustrative. The central rotor remains iron in the solver. The coil paths show connectivity, without manufacturing clearance checks. Neither the stack display nor the end rings imply an axial solution or computed ring losses.

**Two kinds of field evidence.** The installed wheel supplies the original FEMM 4.2 demonstration archive m19_18A_10sp_y7_12im. Frame one is a directly solved magnetostatic snapshot. A mouse pick near 90° selected θ = 90.250°, r = 64.750 mm, radial flux density +0.0132873 T. The coloured band consists of widened sample glyphs centred at the mid-gap radius. No volume or off-circle values are inferred from this recording.

![Recorded radial samples, linked section, curve and 3D probe](../images/studio_gap.png)

Harmonic field.npz files supply the original triangles and unsmoothed complex centroid samples. The geometry is taken from the embedded settings, independently of editor controls. The inspector checks supported winding, cage, linear material and outer radius. Missing or incompatible geometry leaves 2D analysis available. This compatibility check does not authenticate the model hash. Verify the original model with the qualification command below.

Plan and extrusion share the 2D colour scale, units, range and triangle ownership. In Instantané the displayed value is Re(X exp(jθ)), with X a peak phasor and θ electrical angle. A 180° advance reverses the sign. Undefined phase is marked separately. Plan displays a small depth offset to avoid coplanar rendering artefacts. Extrusion repeats values on the end faces and joins boundary edges over L. It assumes invariance along z. The wire overlay shows the front triangulation. Probes use x and y on the original mesh. No flux trajectories are reconstructed because nodal vector potential is absent.

![Rendering fixture only, analytic disk at 225 electrical degrees. This is not a FEMM solution.](../images/studio_analytic.png)

The analytic test disk has 3,900 triangles with Bx = (x + jy)/100 T at centroids for coordinates in mm. It tests data transfer, colour, phase and probe mapping only. At 45° the projected framebuffer RGB was (50,100,142) against the analytical palette reference (50,99,141). The difference includes finite triangle sampling and pixel quantization. The 225° array passed the sign-reversal check.

**Qualification.** **831 passed, nine skipped, zero failures** in 1,067.65 seconds on Linux. All 840 collected cases ran in one pytest invocation. The baseline recorded 827 passes and nine skips. Four additional cases passed, covering the two winding layouts, element ownership and phase, and linked GUI inspection. Six skips require pyfemm and three require the official WLTC class 1 or 3 inputs. Eight warnings concern a deprecated Qt display flag in Matplotlib. [Pytest results and skip reasons](qualification/uni-pytest.txt) · [JUnit results](qualification/uni-pytest.xml).

| Capability | Status and evidence |
|---|---|
| Solver-aligned 36/4 and 72/8 inspection | Implemented and validated in software. Layer corners, phase roles, copper volume, bar centres, stack length, rotor volume closure and section fraction tested. |
| Component picking, projection and recorded radial probing | Implemented and validated on Linux xcb with Mesa OpenGL. [Nine Studio checks](qualification/uni-render.json) and [ten playback checks](qualification/uni-lab.json) passed. |
| Harmonic plane, mesh and extrusion | Partially validated with analytical fixtures. Native element export and operating interpretation remain experimental. |
| Low-detail geometry and graceful fallback | Implemented and tested on Linux. Native Windows and integrated Intel graphics qualification blocked pending hardware. |
| Live FEMM, external measurements | Blocked here. No fresh native solve or experimental comparison. Flux-line and axial field solutions are outside the available data. |

[Installed wheel smoke checks](qualification/uni-smoke.txt) passed 12/12 from a clean target outside the checkout. Wheel SHA-256 was `f3b71e015bce6897c2e32ff5e1aa24454f4cd61ac27be1034b023de408d5c9bf`. The five new captures above come from this installation.

**Performance.** Five uncached 72/8 builds per setting with 44 bars and a 15-pitch opening gave median Python mesh construction times of 32.772 ms for 38,824 triangles in Éco and 58.327 ms for 134,860 triangles in Normal. These are host observations during regression, excluding the GPU and event loop. The six-entry cache retains reusable solids. Electrical phase updates reuse the topology and update the colour data in a batched overlay. Above 100,000 elements the inspector reduces mechanical detail while retaining all field faces. Large imports and topology construction still run synchronously. Production-mesh latency, memory and target-device frame rate remain unqualified.

**Reproduce.** With dependencies and a display available, run these commands from the checkout. For a wheel check use a separate environment with the wheel installed, with no source path override. On Linux under Xvfb prefix the graphics commands with `xvfb-run -a env QT_QPA_PLATFORM=xcb QSG_RHI_BACKEND=opengl`. On Windows use native Qt graphics. The last command requires FEMM 4.2, pyfemm and a fresh study directory.

```text
python -m pytest -ra
python -m evlab --smoke check-output
python tools/studio_render_check.py --out studio-frames
python tools/lab3d_render_check.py --out playback-frames
python tools/qualify_cage.py --solve study3
```

### Electromagnetic Studio at the previous milestone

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
| Lab 3D | The existing motor anatomy uses its own illustrative dimensions and rotor-bar rules | Addressed by the linked inspector above at 0955d2e |
| Native graphics and solver | Linux Qt and Mesa checks plus Windows procedure | Windows, Intel hardware and live FEMM externally blocked |

![Earlier FEM dialog with magnitude frame and air-gap plot](../images/06b_fem.png)

**Design workflow.** Open Bobinage, choose either winding, then open the FEM dialog and Studio électromagnétique. The dialog supplies phase peak current, turns and material. The 72-slot default reduces slot width from 6 to 4 mm to maintain tooth clearance. The section and FEMM builder share opening, lip, body and layer split vertices. Circular bar centers come from Cage.centres. Select a winding region or bar on the section or through the tree. Two consecutive clicks measure Euclidean distance in mm. The drawing shows engineering regions. Small arcs and outlines use display approximations. The traction playback motor remains illustrative.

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
| Single-layer winding, transient FEM, converter and cell balancing | Not implemented |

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
| Dynamic dq and FOC | Missing at 7e46f4a | Implemented in the dynamic FOC milestone above |
| Hysteresis and DC converter | Missing | Require dynamic benchmarks |
| Dashboard, Academy, Living Vehicle and exports | Partial | Session, navigation, playback and export tests |
| Native Windows, Intel and live solver | Externally blocked | Execute on the target environment |

### Engineering scope and evidence

| Workflow | Delivered model and status |
|---|---|
| Identification and machine | Γ equivalent circuit, fitted test parameters, torque, slip and losses. Analytical and software validation. Machine-specific accuracy depends on input test data. |
| Dynamic control | Rotor-oriented induction motor, current-model flux estimate, cascaded PI, speed and torque modes. Software benchmarks above. |
| Envelope and inverter | V/f and field weakening, current and voltage constraints, losses and efficiency maps. SPWM and SVPWM expose individual switch states and the duration-weighted Clarke vector. Ideal single-period switching and averaged semiconductor losses have separate interpretations. |
| Vehicle and pack | Prescribed speed integrates wheel work and pack demand. Forward mode solves achievable speed with force, SOC, power, DC voltage and friction braking constraints. Software and energy-balance checks. The forward controller uses ideal driver tracking and a quasi-static map. |
| Thermal | Two-node motor heating uses interval losses, duration and cooling parameters. The optional forward pack model uses a lumped temperature and limits current in both directions. Its illustrative parameters require calibration. Optional forward motor feedback is partially validated below. |
| Windings and FEM | Three-phase integral-slot double-layer winding, pitch factors, slot table, sampled MMF and spatial harmonics. FEMM uses editable stator dimensions, smooth rotor, imposed phase currents, linear iron or M-19 steel. Recorded and analytical radial fields are comparable on the same angular grid. Live solver qualification is externally blocked here. |
| Research | Parameter sweeps, deterministic optimization and Pareto comparisons operate on engineering calculations. Record assumptions, input ranges and seeds when comparing designs. |
| Education and 3D | Discovery stations, slip prediction, regeneration experiments, course examples, interactive motor section and cutaway vehicle. Playback uses the shared speed, shaft, power and constraint trajectory. Playback geometry is illustrative. The separate FEM inspector uses the active case. |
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
6. **Engineering Intelligence** added motor thermal feedback, harmonic cage studies, slot geometry, mesh export and the electromagnetic designer.
7. **Unified Studio** linked that designer to the Lab 3D renderer and added sectional picking, paired probes, electrical phase and 2D-derived extrusion.
8. **Dynamic RFOC** added flux and mechanical dynamics, an encoder-based observer, sampled current and speed control, interactive tuning, signed energy diagnostics, held-vector PWM inspection and linked analytical 3D replay.
9. **Professional Signature Edition** added linked vector and field probes and corrected solver completion (4e0991c), integrated the three studios, session warnings, navigation and keyboard inspection (d336774), then restored the desktop and course contracts (e148d67).

![Vehicle cutaway showing traction components](../images/lab3d/visual_cutaway.png)

### Performance and reproducibility

Linux, Python 3.12, one OpenBLAS thread. Five timed repetitions of the 60-second benchmark after warmup gave medians of **0.918 ms backward** and **18.644 ms forward** without thermal feedback. Forward peak speed reached 12.8 m/s against a 16 m/s target, with RMS error 4.320 m/s. Process peak RSS including scientific-library imports was **95,560 KiB**. Reproduce with tools/benchmark_forward.py. The Professional Signature Edition section records GUI memory. Integrated-GPU frame timing remains unmeasured.

### Installation and Windows acceptance

Use a clean writable checkout and 64-bit Python 3.12. On Windows run the following from its root in Command Prompt.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install --no-deps .
.venv\Scripts\python -m pip check
.venv\Scripts\python -m evlab --smoke build/smoke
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
