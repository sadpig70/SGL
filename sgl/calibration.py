"""ConfidenceCalibrator — confidence calibration (DESIGN: Calibration).

Reference section 6: uncalibrated confidence is meaningless and dangerous. When
ECE>=0.05 or samples are insufficient, value=None + fallback='force_human'.
A monotonic isotonic-regression approximation (PAV, pool-adjacent-violators) is
implemented with the standard library only.
"""
from __future__ import annotations

from .models import Calibrated, CalibrationSet

MIN_SAMPLES = 20
ECE_THRESHOLD = 0.05
N_BINS = 10


def _pav(scores: list, labels: list) -> list:
    """Pool Adjacent Violators — returns monotonic isotonic-regression fits.

    Produces a monotonically increasing fit for the ascending-sorted input scores.
    """
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    y = [float(labels[i]) for i in order]
    # PAV merge
    blocks = [[v, 1.0] for v in y]   # [mean, weight]
    merged = []
    for mean, weight in blocks:
        merged.append([mean, weight])
        while len(merged) > 1 and merged[-2][0] > merged[-1][0]:
            m2, w2 = merged.pop()
            m1, w1 = merged.pop()
            nw = w1 + w2
            merged.append([(m1 * w1 + m2 * w2) / nw, nw])
    # Expand the fitted values
    fitted_sorted = []
    for mean, weight in merged:
        fitted_sorted.extend([mean] * int(weight))
    # Restore original order
    fitted = [0.0] * len(y)
    for idx, pos in enumerate(order):
        fitted[pos] = fitted_sorted[idx]
    return fitted


def _interp_fit(raw_score: float, scores: list, fitted: list) -> float:
    """Linearly interpolate raw_score over the sorted (scores, fitted) pairs."""
    pairs = sorted(zip(scores, fitted))
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    if raw_score <= xs[0]:
        return ys[0]
    if raw_score >= xs[-1]:
        return ys[-1]
    for k in range(1, len(xs)):
        if raw_score <= xs[k]:
            x0, x1 = xs[k - 1], xs[k]
            y0, y1 = ys[k - 1], ys[k]
            if x1 == x0:
                return y1
            return y0 + (y1 - y0) * (raw_score - x0) / (x1 - x0)
    return ys[-1]


def expected_calibration_error(history: CalibrationSet) -> float:
    """Compute ECE from a reliability diagram (N_BINS equal-width bins)."""
    if history.size == 0:
        return 1.0
    bins_conf = [0.0] * N_BINS
    bins_acc = [0.0] * N_BINS
    bins_cnt = [0] * N_BINS
    for s, l in zip(history.scores, history.labels):
        b = min(N_BINS - 1, int(s * N_BINS))
        bins_conf[b] += s
        bins_acc[b] += l
        bins_cnt[b] += 1
    ece = 0.0
    n = history.size
    for b in range(N_BINS):
        if bins_cnt[b] == 0:
            continue
        avg_conf = bins_conf[b] / bins_cnt[b]
        avg_acc = bins_acc[b] / bins_cnt[b]
        ece += (bins_cnt[b] / n) * abs(avg_conf - avg_acc)
    return ece


def calibrate_confidence(raw_score: float, history: CalibrationSet) -> Calibrated:
    """Calibrate the raw model score to match the actual hit rate (section 6).

    Not calibratable (insufficient data or ECE over threshold) -> value=None,
    fallback='force_human'.
    """
    # acceptance_criteria:
    #   - the calibration curve is learned from past human approvals/rejections
    #   - a calibrated value is assigned only when ECE < 0.05
    #   - otherwise confidence=None and human approval is forced
    if history.size < MIN_SAMPLES:
        return Calibrated(value=None, method=None, fallback="force_human",
                          ece=None)
    ece = expected_calibration_error(history)
    if ece >= ECE_THRESHOLD:
        return Calibrated(value=None, method=None, fallback="force_human", ece=ece)
    fitted = _pav(history.scores, history.labels)
    calibrated = _interp_fit(raw_score, history.scores, fitted)
    return Calibrated(value=round(calibrated, 4), method="isotonic-v1",
                      fallback=None, ece=round(ece, 4))
