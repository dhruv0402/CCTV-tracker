"""Evaluation report generator (FMR 1e-2 / 1e-3, bootstrap CIs by person, model metadata)."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class BootstrapCI:
    mean: float
    ci_low: float
    ci_high: float


@dataclass(frozen=True)
class EvalReport:
    data_source: str
    model_name: str
    model_licence: str
    thresholds_model_specific: bool
    tmr_at_fmr: dict[str, BootstrapCI]
    unknown_rejection_rate: float
    review_burden: float
    high_candidate_precision: float
    usable_face_rate: float
    ppe_unusable_or_unknown_rate: float
    face_link_precision: float
    inferred_link_precision: float


def bootstrap_ci_by_person(
    scores_by_person: dict[str, list[float]],
    threshold: float,
    *,
    n_boot: int = 200,
    seed: int = 42,
) -> BootstrapCI:
    """Compute mean TMR >= threshold with 95% bootstrap CI resampled by person."""
    persons = list(scores_by_person.keys())
    if not persons:
        return BootstrapCI(0.0, 0.0, 0.0)
    rng = np.random.default_rng(seed)
    means: list[float] = []
    for _ in range(n_boot):
        sampled = rng.choice(persons, size=len(persons), replace=True)
        vals = [s for p in sampled for s in scores_by_person[str(p)]]
        if vals:
            means.append(float(np.mean(np.array(vals) >= threshold)))
    arr = np.array(means, dtype=np.float64)
    return BootstrapCI(
        mean=round(float(arr.mean()), 4),
        ci_low=round(float(np.quantile(arr, 0.025)), 4),
        ci_high=round(float(np.quantile(arr, 0.975)), 4),
    )


def generate_eval_report(
    *,
    data_source: str,
    model_name: str,
    model_licence: str,
    genuine_by_person: dict[str, list[float]],
    impostor_scores: list[float],
    unknown_rejected: int,
    unknown_total: int,
    review_count: int,
    total_sightings: int,
    high_correct: int,
    high_total: int,
    usable_faces: int,
    total_faces: int,
    ppe_safe: int,
    ppe_total: int,
    face_links_correct: int,
    face_links_total: int,
    inferred_links_correct: int,
    inferred_links_total: int,
) -> EvalReport:
    imp = np.array(impostor_scores, dtype=np.float64)
    tmr_at_fmr: dict[str, BootstrapCI] = {}
    for fmr in (1e-2, 1e-3):
        thresh = float(np.quantile(imp, 1.0 - fmr))
        tmr_at_fmr[f"FMR={fmr:.0e}"] = bootstrap_ci_by_person(genuine_by_person, thresh)

    return EvalReport(
        data_source=data_source,
        model_name=model_name,
        model_licence=model_licence,
        thresholds_model_specific=True,
        tmr_at_fmr=tmr_at_fmr,
        unknown_rejection_rate=round(unknown_rejected / max(1, unknown_total), 4),
        review_burden=round(review_count / max(1, total_sightings), 4),
        high_candidate_precision=round(high_correct / max(1, high_total), 4),
        usable_face_rate=round(usable_faces / max(1, total_faces), 4),
        ppe_unusable_or_unknown_rate=round(ppe_safe / max(1, ppe_total), 4),
        face_link_precision=round(face_links_correct / max(1, face_links_total), 4),
        inferred_link_precision=round(inferred_links_correct / max(1, inferred_links_total), 4),
    )
