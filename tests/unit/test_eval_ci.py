from __future__ import annotations

from siona_trace.eval.ci_smoke import eval_ci_smoke


def test_eval_ci_smoke_deterministic() -> None:
    res = eval_ci_smoke(seed=42, n_identities=5)
    assert res["tpir"] == 1.0
    assert res["fpir"] == 0.0
