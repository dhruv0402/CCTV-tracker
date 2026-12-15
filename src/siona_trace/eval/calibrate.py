"""Threshold calibration from genuine and impostor score distributions."""

from dataclasses import dataclass

import numpy as np

from siona_trace.identity.matcher import Thresholds


@dataclass(frozen=True)
class CalibrationReport:
    thresholds: Thresholds
    target_fmr: float
    measured_fmr: float
    measured_tmr: float


def calibrate_thresholds(
    genuine_scores: list[float],
    impostor_scores: list[float],
    *,
    target_fmr: float = 1e-3,
    review_quantile: float = 0.05,
    margin: float = 0.10,
) -> CalibrationReport:
    """Derive t_high from target FMR on impostor_scores and t_low from genuine_scores."""
    if not genuine_scores or not impostor_scores:
        raise ValueError("Both genuine_scores and impostor_scores must be non-empty.")

    imp = np.array(impostor_scores, dtype=np.float64)
    gen = np.array(genuine_scores, dtype=np.float64)

    t_high = float(np.quantile(imp, 1.0 - target_fmr))
    t_low = min(t_high - 0.05, float(np.quantile(gen, review_quantile)))
    t_low = max(0.0, t_low)

    measured_fmr = float(np.mean(imp >= t_high))
    measured_tmr = float(np.mean(gen >= t_high))

    return CalibrationReport(
        thresholds=Thresholds(
            t_high=round(t_high, 4),
            t_low=round(t_low, 4),
            margin=margin,
        ),
        target_fmr=target_fmr,
        measured_fmr=round(measured_fmr, 6),
        measured_tmr=round(measured_tmr, 4),
    )


def split_calibrate_and_eval(
    cal_genuine: list[float],
    cal_impostor: list[float],
    eval_genuine: list[float],
    eval_impostor: list[float],
    *,
    target_fmr: float = 1e-2,
) -> tuple[CalibrationReport, float, float]:
    """Calibrate thresholds on split A (cal_*), then measure FMR/TMR on split B (eval_*)."""
    cal_report = calibrate_thresholds(cal_genuine, cal_impostor, target_fmr=target_fmr)
    t_high = cal_report.thresholds.t_high
    eval_fmr = float(np.mean(np.array(eval_impostor) >= t_high))
    eval_tmr = float(np.mean(np.array(eval_genuine) >= t_high))
    return cal_report, round(eval_fmr, 6), round(eval_tmr, 4)


def calibrate_identification_fpir(
    genuine_scores: list[float],
    impostor_scores: list[float],
    *,
    gallery_size: int,
    target_fpir: float = 1e-2,
) -> tuple[float, float, float]:
    """Identification-mode calibration: derive t_high for target FPIR at gallery_size."""
    min_samples = int(10 / target_fpir)
    if len(impostor_scores) < min_samples:
        raise ValueError(
            f"Need at least {min_samples} impostor scores for FPIR={target_fpir}, "
            f"got {len(impostor_scores)}."
        )
    pairwise_fmr = target_fpir / max(1, gallery_size)
    imp = np.array(impostor_scores, dtype=np.float64)
    gen = np.array(genuine_scores, dtype=np.float64)
    t_high = float(np.quantile(imp, 1.0 - pairwise_fmr))
    tpir = float(np.mean(gen >= t_high))
    fpir = float(1.0 - (1.0 - float(np.mean(imp >= t_high))) ** gallery_size)
    return round(t_high, 4), round(fpir, 6), round(tpir, 4)
