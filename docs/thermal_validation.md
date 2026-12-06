# Thermal integration on a custom cycle

The loss map supplies stator copper and frame heating in watts, one value per driving interval. Tab 5 and report recomputation now use the duration of each interval in seconds. The CSV importer maintains its one-second grid and retains a final partial interval, including traces shorter than one second. Interior changes faster than that import grid can still be lost. The core solver accepts the original irregular grid directly.

The two-node network uses lumped heat capacities and thermal resistances. Backward Euler updates both nodes together at each boundary. RK45 restarts when the applied losses change so that a short pulse cannot be stepped over. The insulation-life estimate weights the end-of-step ageing rate by elapsed time. It uses the empirical ten-kelvin rule at mean winding temperature. It does not predict local hot spots.

For the analytical regression, a 150 kW winding heat pulse of 20 ms deposits 3 kJ between two longer intervals. A matrix exponential supplies an independent RK45 reference. The backward Euler test balances stored heat against applied heat and heat rejected to ambient in every interval. Additional cases check repeated cycles, uneven-interval ageing, subsecond CSV duration, invalid durations and compatibility with scalar time steps.

Run the regression tests with `python -m pytest tests/test_cycles.py tests/test_thermal.py tests/test_gui_thermal.py tests/test_excel.py tests/test_report.py`. The thermal parameter values remain illustrative until measured cooling and heating traces are available.
