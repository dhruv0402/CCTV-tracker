# AGENTS.md - Rules for any AI coding agent working in this repo

This file is the standing rulebook. If your tool uses a different rules location (for example a GEMINI.md or a workspace rules folder), copy this content there unchanged.

## What this project is
Siona Trace: a CCTV face-recognition **detection and decision-support** system for incident investigation. It proposes candidates and records evidence. **A human gives every final verdict.** Read `docs/01_PRD.md` to `docs/07_TEST_AND_EVAL_PLAN.md` before writing code.

## Hard rules (never break, never "work around")
1. The system never states a machine match as fact. Machine output is a *candidate* with a score. Verification state is set only by a human through the review service.
2. No automated action about a person (discipline, access denial, HR flags). Do not build such features.
3. Person-level movement search only inside an APPROVED, unexpired, in-scope case. Enforce server-side.
4. Zone exclusions are enforced at ingestion: excluded zones store nothing.
5. No real people's faces, names, photos or footage in the repo, tests, fixtures, logs or screenshots. Use synthetic or properly licensed media fetched by script.
6. No secrets in code or git history. Use `.env.example` only.
7. No personal data, embeddings or image bytes in logs, errors or metrics.
8. Embeddings are never returned by any API.
9. Never degrade or write to the existing CCTV recording path; read copies of streams only.
10. Do not add attendance, productivity, emotion or behaviour analytics.
11. Do not disable or weaken security, audit, RBAC or retention to make a test pass.

## Engineering standards
- Python 3.11, typed (`mypy --strict` for `core`, `identity`, `services`), `ruff` clean, tests with `pytest`.
- Frontend: React + TypeScript strict, accessible, keyboard-friendly review UI.
- Every AI component sits behind an interface (`FaceDetector`, `FaceEmbedder`, `Tracker`, `BodyEmbedder`, `LivenessChecker`, `FrameSource`) so models can be swapped.
- Database changes only via Alembic migrations. API changes update OpenAPI and `docs/04`.
- Every sensitive action emits an audit event. Add a test for it.
- Pin dependencies; run `pip-audit` / `npm audit` in CI.
- Dev models may have research-only licences; record every model and licence in `docs/LICENCES.md` and flag it "NOT FOR COMMERCIAL USE" until cleared.
- Small, reviewable commits with clear messages. Keep CI green.

## Working style
- Follow `docs/06_BUILD_PLAN.md` phase by phase. Stop at each checkpoint and wait for human approval.
- If a requirement is ambiguous or conflicts with a hard rule, stop and ask. Do not guess on security, privacy or the human-verdict rule.
- Show evidence: test output, coverage, screenshots or recordings of working flows.
- Record deferred work in `docs/BACKLOG.md`; do not silently skip requirements.
- Be honest about limitations and measured accuracy. Never invent metrics.
