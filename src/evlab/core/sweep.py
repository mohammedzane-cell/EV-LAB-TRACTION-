"""Deterministic one-factor design experiments on the same models as tab 7."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable

import numpy as np

from evlab.core import optimise as op


@dataclass(frozen=True)
class SweepSettings:
    """Uniform inclusive samples in one design variable's native units (boost in V)."""

    variable: str
    low: float
    high: float
    samples: int

    def __post_init__(self) -> None:
        if self.variable not in op.VARIABLES:
            raise ValueError(f"unknown design variable: {self.variable!r}")
        if type(self.samples) is not int or self.samples < 2:
            raise ValueError("a sweep requires at least two samples")
        limits = {self.variable: (self.low, self.high)}
        limits.setdefault("gear_ratio", (1.0, 1.0))
        op.Bounds(**limits)  # share the optimiser's finite/physical domain checks
        if self.low == self.high:
            raise ValueError("the lower and upper sweep limits must differ")


@dataclass(frozen=True)
class SweepResult:
    """Inputs and evaluated rows, including a separate unmodified baseline."""

    problem: op.Problem
    settings: SweepSettings
    baseline: op.Evaluation
    points: tuple[op.Evaluation, ...]


def run_sweep(problem: op.Problem, settings: SweepSettings, *,
              progress: Callable[[int], None] | None = None,
              cancelled: Callable[[], bool] | None = None) -> SweepResult:
    """Evaluate consumption (Wh/km), acceleration time (s) and constraints at each sampled design.

    Other variables stay at the current problem's baseline. Infeasible points keep
    their diagnostics. On cancellation return every completed row in sampling order.
    """
    baseline = op.evaluate(problem, problem.baseline())
    points = []
    for value in np.linspace(settings.low, settings.high, settings.samples):
        if cancelled is not None and cancelled():
            break
        design = replace(baseline.design, **{settings.variable: float(value)})
        points.append(baseline if design == baseline.design else op.evaluate(problem, design))
        if progress is not None:
            progress(len(points))
    return SweepResult(problem, settings, baseline, tuple(points))
