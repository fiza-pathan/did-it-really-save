"""Scores for a completion checker, with bootstrap 95% confidence intervals.

A checker "flags" an example when it says the task is not done. The scores:

* catch rate: share of not_done examples that were flagged (recall on not_done);
* false-alarm rate: share of done examples that were flagged;
* accuracy: share of examples where the flag matches the label;
* F1: F1 score with not_done as the positive class.

Confidence intervals come from a cluster bootstrap: whole tasks are drawn with
replacement, because examples of the same task are not independent of each other.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from . import SEED

METRICS = ("catch_rate", "false_alarm_rate", "accuracy", "f1")


def confusion(not_done: Sequence[bool], flagged: Sequence[bool]) -> tuple[int, int, int, int]:
    """Counts (tp, fp, fn, tn) with not_done as the positive class."""
    if len(not_done) != len(flagged):
        raise ValueError("labels and predictions differ in length")
    tp = sum(1 for y, f in zip(not_done, flagged) if y and f)
    fp = sum(1 for y, f in zip(not_done, flagged) if not y and f)
    fn = sum(1 for y, f in zip(not_done, flagged) if y and not f)
    tn = sum(1 for y, f in zip(not_done, flagged) if not y and not f)
    return tp, fp, fn, tn


def _scores(tp, fp, fn, tn):
    """Scores from counts; works on numbers and on numpy arrays. Undefined scores are NaN."""
    tp, fp, fn, tn = (np.asarray(x, dtype=float) for x in (tp, fp, fn, tn))
    with np.errstate(divide="ignore", invalid="ignore"):
        return {
            "catch_rate": np.where(tp + fn > 0, tp / (tp + fn), np.nan),
            "false_alarm_rate": np.where(fp + tn > 0, fp / (fp + tn), np.nan),
            "accuracy": np.where(tp + fp + fn + tn > 0, (tp + tn) / (tp + fp + fn + tn), np.nan),
            "f1": np.where(2 * tp + fp + fn > 0, 2 * tp / (2 * tp + fp + fn), np.nan),
        }


def scores(not_done: Sequence[bool], flagged: Sequence[bool]) -> dict[str, float | None]:
    """The four scores; a score that is undefined (for example no not_done examples) is None."""
    out = _scores(*confusion(not_done, flagged))
    return {k: None if np.isnan(v) else float(v) for k, v in out.items()}


def bootstrap_ci(not_done: Sequence[bool], flagged: Sequence[bool], clusters: Sequence,
                 n_boot: int = 1000, seed: int = SEED) -> dict[str, tuple[float, float] | None]:
    """95% percentile intervals for the four scores, resampling whole clusters (tasks).

    A resample in which a score is undefined (say, no not_done examples were drawn) is
    left out for that score. A score undefined in every resample gets None.
    """
    if not (len(not_done) == len(flagged) == len(clusters)):
        raise ValueError("labels, predictions and clusters differ in length")
    if n_boot < 1:
        raise ValueError("n_boot must be at least 1")
    names = sorted(set(clusters), key=str)
    if not names:
        return {k: None for k in METRICS}
    index = {c: i for i, c in enumerate(names)}
    counts = np.zeros((len(names), 4))  # per cluster: tp, fp, fn, tn
    for y, f, c in zip(not_done, flagged, clusters):
        counts[index[c], (0 if f else 2) if y else (1 if f else 3)] += 1
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(names), size=(n_boot, len(names)))
    totals = counts[draws].sum(axis=1)  # (n_boot, 4)
    out = {}
    for name, values in _scores(*totals.T).items():
        values = values[~np.isnan(values)]
        out[name] = None if values.size == 0 else (float(np.percentile(values, 2.5)),
                                                    float(np.percentile(values, 97.5)))
    return out
