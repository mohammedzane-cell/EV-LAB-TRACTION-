# EV-LAB Traction | Visual excellence

**Engineering release record · Linux qualification build**

[Development branch](https://github.com/mohammedzane-cell/EV-LAB-TRACTION-/tree/feature/ev-lab-visual-excellence) · Implementation revision **d495ad9c3a2aa6057576ea017b2653b7c2a850b5**

## Scope and continuity

This iteration connects three ways to understand traction. Visitors can follow the power path of a bus, students can inspect individual inverter states, and engineers can relate motor operating points to the torque curve. The 3D changes improve visual inspection while preserving the playback interface.

Branch point `feature/ev-lab-signature-experience` at `46e82cec81aab994f7b8d91a827405a4efa3d1cc`. The next-generation handover and signature report established the nine-workspace architecture, reproducible sweeps, precomputed FEM data, Academy trials, forward constraints and prescribed-cycle reporting. This iteration retains those paths. Session PDF and workbook still cover the prescribed cycle. Use forward CSV for achieved speed. The full historic test count belongs to earlier revisions.

## Vehicle inspection · partially validated

The new procedural shell follows curved cross sections. Glazing, pillars, lamps, trim and wheel detail make orientation easier to see. A lower three-quarter viewpoint shows both axles. ACES tone mapping, clear coat, studio reflections and a circular platform separate paint and glass. The silhouette is illustrative. It does not set drag, mass, packaging clearances or cell count.

![Signature exterior](../images/lab3d/before_vehicle.png)

![Visual excellence exterior](../images/lab3d/visual_vehicle.png)

In workspace 4 run a forward simulation and jump to a limit. Open the interval in workspace 9. Compare the requested and achieved traces before changing the shell view. The trace and its legend share a visibility container. The original simulation provides angles and diagnostics. The lighting has no physical input to the solver.

![Open body and visible powertrain](../images/lab3d/visual_cutaway.png)

## Machine inspection · partially validated

Use the motor section and select a part for its explanation. Animate the assembly separation or inspect a fixed position manually. The field of view widens in step with separation to keep both end shields on screen. The 950 ms transition represents a change of view. Shaft motion continues to use the existing playback model. Raised ribs, a machined rim and fasteners follow the cut plane. The section preserves rotating parts. Mesh integrity checks detected coincident edges in an early rim design. The revised rim seats into the shield and clears the ribs.

![Signature motor section](../images/lab3d/before_motor.png)

![Updated motor section](../images/lab3d/visual_motor.png)

![Assembly separation](../images/lab3d/visual_exploded.png)

## Operating points and visual language

The session view highlights a selected point in copper against the cyan motoring branch. Inspect standstill, maximum available torque and synchronism. The equivalent circuit supplies torque at slip 1, the smaller of breakdown slip and 1, and slip 0 respectively. Speed in rpm is mechanical angular velocity times 60 divided by 2π. No interpolated peak search or parameter fitting is required. Empty history and cycle metrics stay hidden until results exist. Shared chart styling separates numerical tick typography, axis lines and grid contrast in both themes.

![Session after a completed drive cycle](../images/visual_dashboard.png)

## Switching investigation · implemented and validated analytically

Open the PWM instrument in workspace 3. Set 180 V RMS, 10 kHz, 32 degrees and a 600 V link. Compare SPWM with SVPWM. Predict whether changing modulation changes the mean vector inside both linear ranges. Move the interval control and observe the ABC upper commands, time cursors, orange instantaneous vector and cyan period mean.

For phase-to-neutral voltages in volts the amplitude-invariant Clarke projection is α = (2A − B − C)/3 and β = (B − C)/√3. The mean weights each state by its interval duration divided by the switching period. The analytical expectation is a vector of length √2 times the RMS phase command at the chosen angle. Tests compare both coordinates, step through every interval, and reduce the bus to 100 V to check that invalid results clear. This ideal single period omits dead time and semiconductor transients. The existing average loss model remains separate.

![Switching interval instrument](../images/visual_pwm.png)

## Visitor discovery · implemented and tested in Qt

Open Parcours découverte in Cours. Explore the 1859 rechargeable lead battery and the 1899 speed record, then trace conversion to torque and consider a bus braking with limited charge acceptance. Answer before reading the explanation. Follow the station link into vehicle or inverter analysis and return to revisit the choice. Try the existing regeneration experiment to distinguish energy returned to the pack from mechanical energy removed. Answers persist within the open session. The new material is in French.

![Urban bus investigation](../images/academy_discovery.png)

## Validation protocol and cost

Reproduced the signature baseline before editing on Linux, Python 3.12 and PySide6 6.12. The focused selection covered forward dynamics, cycle KPIs, course prediction and export, lesson pages and architecture. It passed 72 tests in 16.64 s. The installed wheel passed 12/12 checks and the Xvfb OpenGL harness passed 10/10. This was a focused baseline. The complete historical suite was not rerun.

The release wheel passed **12/12** checks from an isolated installation, including 201 course examples, optimization, PDF and workbook exports. The packaged studio probe matched the source byte for byte. Mesa OpenGL passed **10/10** again after adjusting the camera. An earlier frame cropped the separated shields despite passing the pixel check. Visual review led to widening the field of view with separation. The layout check also revealed stale legend bounds. The final layout releases empty rows and positions the active legend with its plot.

The final focused run passed **58 of 58** in 538.84 s with no failures or skips. Both theme launches, theme persistence, dashboard layouts at 1100 × 650 and 1600 × 900, visitor navigation, the PWM interval controls, disassembly and the forward model were included.

The final focused selection uses test_gui_layout (external legends), test_gui_dashboard, test_gui_cours (visitor discovery), test_visual_instruments, test_scene3d, test_forward, test_gui_theme and test_inverter. The baseline and release selections differ. Their counts are not additive. No tests were removed or relaxed.

### Implementation history

- `2ccd205` — visitor discovery and navigation.
- `ff90c3f` — switching vectors and synchronized plots.
- `e3c5cbd` — vehicle and motor geometry, assembly motion, lighting, packaged probe and tests.
- `d495ad9` — dashboard, chart styling, legend correction and layout tests.

The linked branch adds the report and README after the tested revision. To retrieve its documentation commit use `git log -1 -- docs/reports/EV_LAB_VISUAL_EXCELLENCE_REPORT.md`.

### Geometry benchmark

The procedural vehicle assembly went from 14,428 to 38,228 triangles. A warm call followed by five timed single builds of `powertrain_parts` with the demo quadricycle, demo pack and illustrative 36-slot four-pole geometry gave median wall times of 1.704 s on signature and 1.260 s here. Concurrent jobs varied during the runs. These measurements do not establish a speedup. The render harness checks pixel differences, selection, visibility, rotation and disassembly. It does not establish frame rate or interactive latency on a physical GPU.

## Installation and provenance

Use Python 3.12 with a fresh virtual environment in the checkout. Install with `python -m pip install .`, then run `python -m evlab`. Run `python -m evlab --smoke smoke-output` from outside the checkout to check the installation. For a rendering check from source use `python tools/lab3d_render_check.py --out frames` with a graphics display. On Linux use Xvfb, xcb and the OpenGL RHI. Use the low graphics preset to omit the environment map and MSAA. High enables shadow casting. The existing non-3D path remains available.

No new runtime dependency or external vehicle model. The procedural shell, diagrams and analytic soft boxes are original project work. The packaged KTX probe occupies 1,048,436 bytes. To regenerate it run `python tools/studio_probe.py`, bake studio.hdr with Qt's pyside6-balsam and use the tool's compact_probe function on the resulting KTX. Qt and existing library licensing obligations remain unchanged. All captures here are Qt widget grabs or rendered framebuffers from the application.

## Qualification boundaries and next work

- **Partially validated** — dashboard, shared chart styles, machine and vehicle rendering. Coverage is limited to selected sizes and virtual Linux graphics. Other engineering modules retain their existing interfaces.
- **Experimental** — showroom materials and packaging geometry. There is no CAD accuracy, spatial field solution or measured surface appearance claim.
- **Incomplete** — extend the cooling and cable routing, battery internals, motor end turns and camera transitions. Add synchronized FOC, balancing and converter investigations only with supporting numerical outputs.
- **Incomplete** — close the forward thermal feedback loop. Specify temperature-dependent current limits, test hysteresis and timestep convergence, then verify the energy ledger before exposing derating. Existing thermal results do not establish this coupling.
- **Blocked here** — Windows 10/11 and Intel graphics performance, installer qualification, live FEMM and experimental correlation require the target systems or reference data. Cached FEM examples exercise file loading only. No digital twin or bench qualification is claimed.

Prioritize hardware frame-time and memory traces for all presets, then thermal feedback and comparison with measured traces. Run the entire regression suite before a general release.
