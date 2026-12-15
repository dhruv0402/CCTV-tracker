# 07 - Test and Evaluation Plan

## 1. Test layers

| Layer | Scope | Tooling |
|---|---|---|
| Unit | quality scoring, matcher logic, state machines, hash chain, RBAC helpers | pytest, hypothesis for state machines |
| Integration | pipeline with NATS/Postgres/MinIO in Docker, enrolment -> sighting -> review | pytest + docker compose |
| API contract | OpenAPI schema validation, error codes, pagination | schemathesis |
| RBAC | every role x endpoint cell in `04` matrix | parametrised pytest |
| Security | audit tamper detection, log PII scan, scope bypass attempts, rate limit, JWT misuse | pytest + custom scanners, bandit, gitleaks |
| E2E UI | flows F1, F4, F6 | Playwright |
| Load | 32 simulated streams, search latency at 1M sightings | locust + simulate.py |
| Resilience | kill workers, drop NATS/DB, camera disconnects | chaos scripts |

## 2. Mandatory invariant tests (must never regress)

1. No code path sets `verification_state='VERIFIED_BY_HUMAN'` except the review service called by an authorised user.
2. Movement search without an APPROVED, unexpired, in-scope case returns 403.
3. Case opener cannot approve their own case; proposer cannot sign off own verdict.
4. Excluded-zone frames produce no sightings, thumbnails or clips.
5. Audit chain verifier fails when any row is modified or deleted.
6. Logs contain no names, embeddings or image bytes (scanner over captured logs).
7. Embeddings never appear in any API response.
8. Expired visitor templates are removed by the retention job.
9. Export manifest hashes match files; changing a file fails verification.
10. Alert and UI strings for machine matches contain "candidate" wording, never a definitive identity claim.

## 3. Recognition evaluation

**Datasets**
- Development: public face-verification benchmarks for sanity checking only (respect licences; do not commit).
- Project: a consented, labelled set recorded on real camera classes (entrance, corridor, area) with variation in lighting, helmets/masks, distance. Stored outside the repo; metadata in `eval/datasets/README.md`.

**Metrics (reported per camera class)**
- True match rate at fixed false match rates (1e-2, 1e-3, 1e-4).
- Unknown rejection rate: visitors incorrectly assigned to an enrolled person.
- Top-1 identification rate with margin check on/off.
- Tracklet purity and fragmentation.
- Cross-camera linking precision/recall, split by `face` versus `inferred`.
- Quality-gate coverage: share of tracklets with at least one usable face.
- Latency percentiles and throughput per stream (CPU and GPU).
- Review burden: share of sightings sent to human review at chosen thresholds.

**Calibration procedure (`eval/calibrate.py`)**
1. Build genuine and impostor score distributions per camera class.
2. Choose `t_low` for target review recall; choose `t_high` for target FMR; choose `margin` from runner-up gap distribution.
3. Write a versioned recognition_settings row with change reason and the evaluation report id.
4. Re-run on every model change; block release if TMR at target FMR drops by more than a configured tolerance.

## 4. Human-in-the-loop quality tracking

Review decisions become labelled data. Report monthly: confirm/reject rate per camera, per threshold version, and drift in score distributions. Disagreement between two reviewers on the same sighting (sampled audit) is tracked as a quality signal.

## 5. Acceptance checklist before any client pilot

- All invariant tests green in CI.
- Evaluation report on client-like footage attached with honest failure analysis.
- Security review (`05`) completed; external penetration test scheduled.
- Model licences cleared for commercial use.
- Consent notice, signage and retention policy approved by client counsel.
