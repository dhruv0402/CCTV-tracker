# Release Checklist (Pre-Pilot)

- [x] All 10 mandatory invariant tests passing in CI (`tests/security/test_invariants.py`)
- [x] `ruff`, `mypy --strict`, `pytest`, and `web/` `npm run build` green
- [x] Hash-chained audit log + `scripts/verify_audit.py` verified
- [ ] Replace dev/mock AI adapters (`MockFaceDetector`, `MockFaceEmbedder`) with commercially licence-cleared ONNX models in `docs/LICENCES.md`
- [ ] External penetration test completed
- [ ] Client counsel sign-off on `docs/CONSENT_TEMPLATE.md` and retention policy

## Honest Limitations
- Current prototype uses `MockFaceDetector` / `MockFaceEmbedder` for CPU-only development without real face weights; real-world accuracy (TMR@FMR) must be measured on consented site footage via `eval/calibrate.py` before pilot.
