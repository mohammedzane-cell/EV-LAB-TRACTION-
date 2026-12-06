# Winding and FEM comparison

The winding lab uses a three-phase, integral-slot, double-layer stator. Its animated MMF is the sampled staircase from Ampère's law. The peak position and reconstructed fundamental now use the physical angle of the first sample (half a grid interval). The former plots and peak angles had a constant offset of half a mechanical sample.

The FEM window compares the stored or freshly solved radial field to the fundamental of that same winding. For signed phase conductors $n_s$ at slot axes $θ_s$ and $p$ pole pairs, the complex peak winding coefficient is

$$C = \frac{1}{jπp}\sum_s n_s e^{-jpθ_s}.$$

This follows by integrating the derivative of the MMF staircase, whose jump at each slot equals the signed conductors. The reference at any sample angle is the real part of the sum of the current-weighted phase coefficients times $e^{jpθ}$. The air-gap conversion applies $μ_0/(k_c g)$ with the existing FEMM polarity convention. Its amplitude and phase are independent of the FEM sample count. The field rotation estimate needs time steps shorter than half an electrical period and a resolved fundamental. The viewer omits the speed estimate when those conditions fail.

The analytical winding assumes conductors concentrated on their slot axes. The FEMM model is 2-D magnetostatic, with demo geometry, imposed currents and a smooth rotor. A discrepancy can come from geometry, permeability and saturation. No measured machine fields are supplied.

## Validation

- Least-squares projection of the sampled MMF onto sine and cosine at the physical sample angles.
- Exact independent integration of the winding staircase over each slot interval, for three pitches.
- Fine-grid numerical quadrature compared with the FEM analytical overlay on 7-, 72- and 719-point air-gap grids, and a two-frame temporal aliasing test.
- The existing solver-adapter tests, bundled precomputed cases, winding tab and FEM dialog are exercised without a FEMM installation. Live FEMM validation requires a separate environment.

## Preserving FEM recordings

A second solve can share the same display label as an older recording even when the frequency, geometry or sampling settings differ. Each complete solve is written to staging, checked, then published in one directory rename. Subsequent solves retain the older directory and get a distinct name. Exact-case lookup prefers the most recent readable recording. Both original bundled recordings remain readable. The viewer reports a save failure alongside the completed solve.

Import verifies the frame count, air-gap sample grid, field finiteness, frame times, imposed phase currents and declared image filenames. A recording may contain radial field samples without a spatial PNG. The viewer clears the old spatial map when switching to such a recording.

## Reproducing the comparison benchmark

On Linux with the pinned Python 3.12 stack, evaluating the analytical overlay for the first bundled 12-frame recording used 9.501 ms CPU per call at `1d394db` and 1.517 ms at `ed5f2ca`. Generating the default 72-frame winding animation measured 2.928 ms and 3.521 ms respectively in the same run. These are computation-only measurements, excluding the Qt renderer and solver. Run the same command in both checkouts to repeat the comparison.

```bash
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python - <<'PY'
from statistics import median
from time import process_time
from timeit import Timer
from evlab.io import femm_model as fm
from evlab.core import winding as wd
result = fm.load_cache(fm.cached_runs()[0])
for fn in (lambda: fm.analytic_fields(result), lambda: wd.rotating_field(result.case.winding)):
    fn()
    print(median(Timer(fn, timer=process_time).repeat(repeat=5, number=10)) * 100, "ms CPU/call")
PY
```
