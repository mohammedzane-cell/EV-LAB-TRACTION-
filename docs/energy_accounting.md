# Driving-cycle work and pack energy

Tab 4 solves a prescribed speed trace. **Demande du cycle** reports the electrical work per kilometre needed to follow that trace with the selected motor, transmission and auxiliaries. **Énergie nette aux bornes** reports the integrated terminal energy delivered by the configured pack. Open **Bilan du pack** to inspect the two quantities alongside Joule losses, accepted charge, refused regeneration and unserved discharge. Positive signed energy means depletion. The returned and drawn rows are positive magnitudes.

## Work over a speed interval

The trace supplies time and speed at each interval boundary. Linear interpolation gives constant acceleration and midpoint speed for the shaft-speed sample. With air density ρ, drag area CxS and endpoints v₀ and v₁, integrating the cubic drag power gives

```
E_drag = (ρ CxS / 2) Δt (v₀ + v₁)(v₀² + v₁²) / 4
```

Sizing and cycle simulation both use the corresponding work per metre as the interval drag force. Standstill produces zero work. A 10 s ramp from rest to 15 m/s, 15 s at 15 m/s, then 18 s to 4 m/s with the demo vehicle dissipates **28,680.48 J** in air resistance. The old midpoint rule yielded 25,299.54 J. Adding samples along either ramp preserves the corrected drag work. Motor losses, gear operating points and feasibility margins are still evaluated once per interval. Provide enough samples to resolve changes in torque and speed.

## Pack, DC bus and energy limits

The pack is a series-resistance equivalent circuit with tabulated OCV and explicit Coulomb counting. Time intervals may have different durations. The numerically stable low-current root is `I = 2 P / (Voc + sqrt(Voc² − 4 R P))`. This keeps small charge and discharge currents representable. Nominal pack energy integrates the piecewise-linear OCV at its actual knots, including constant endpoint extensions.

The table integrates each step power in watts against its duration in seconds and divides by 3600. Its identities are

```
cycle request = net terminal energy + unserved discharge − refused charge
net terminal energy = drawn − returned
chemical energy = net terminal energy + pack Joule losses
```

Chemical energy uses step-start OCV. Coarse sampling can bias SOC and chemical energy when OCV varies rapidly. The demo OCV and current limits remain assumptions. A binding pack limit records an electrical mismatch. It does not solve for achieved speed, torque or additional friction braking. The power chart draws interval-average demand and a second terminal trace when the pack limits it. A small pack may supply very little energy while the requested Wh/km stays high.

For **moyen IGBT/diode**, tab 3 selects sinusoidal or space-vector modulation. Tab 4 uses that choice for the DC feasibility check. Required DC voltage is `2√2 Vphase,rms` for SPWM or `√6 Vphase,rms` for SVPWM. The linear loss model retains its SVPWM assumption. Negative voltage margin signals an infeasible map operating voltage. This averaged check excludes switching ripple and DC-link capacitance.

## Reproduce the checks

```sh
python -m pytest tests/test_battery.py tests/test_vehicle.py tests/test_gui_vehicle.py tests/test_gui_characteristics.py
```

Regression cases cover the analytical drag integral under resampling, signed currents at small power or resistance, closely spaced OCV knots, accounting on nonuniform limited steps, SPWM propagation through a real map and the pack-limited plot and readouts. The pack SOC tests also compare against an adaptive ODE integration. These are numerical and analytical checks using demo parameters. Experimental calibration and vehicle-level measured validation remain open.

On Linux x86-64 with Python 3.12.14 and the pinned dependencies, the median pack trajectory time was **146.5 ms** at `1d394db` and **38.6 ms** after this change. The benchmark uses a demo pack, SOC 0.8 and 3,600 one-second steps alternating +8 kW and −5 kW. It runs one warmup and seven repetitions of two calls, timing only `battery.simulate`. Both produced final SOC 0.563136711143 and chemical energy 1552.76577227 Wh. The faster loop reuses validated OCV interpolation arrays. Timings are workload- and machine-specific.
