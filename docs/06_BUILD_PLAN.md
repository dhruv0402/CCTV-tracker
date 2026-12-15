# 06 - Build Plan

Work in phases. Each phase ends with a **checkpoint**: the agent stops, summarises what exists, shows test results and screenshots/recordings, and waits for human approval before the next phase. Do not start a phase until the previous checkpoint is approved.

Global rule for every phase: update docs, add tests, keep CI green, emit audit events for sensitive actions, no personal data in logs, no real faces in the repo.

---

## Phase 0 - Scaffold and foundations

Tasks
1. Create monorepo per `02_TRD.md` layout; `uv` workspace; ruff, mypy, pytest, pre-commit (incl. gitleaks); GitHub Actions CI.
2. `core/`: settings, JSON logging with PII scrubber, id generation (ULID), UTC/IST time helpers, error types, Pydantic schemas from `04`.
3. `infra/docker-compose.yml`: postgres+pgvector, nats (JetStream), minio, optional keycloak profile, prometheus.
4. Alembic baseline migration implementing the full schema in `04`.
5. `docs/LICENCES.md`, `data/README.md`, `models/README.md` + `models/fetch.py` skeleton with checksum verification.
6. Makefile/justfile: `up`, `down`, `test`, `lint`, `migrate`, `simulate`, `seed`.

Acceptance: `make up && make migrate && make test` succeeds on a clean machine; DB has all tables; CI green.

## Phase 1 - Perception core and simulation

Tasks
1. Interfaces: `FrameSource`, `FaceDetector`, `FaceQuality`, `FaceEmbedder`, `Tracker`, `BodyEmbedder`, `LivenessChecker`.
2. Implement `FileFrameSource` and `RtspFrameSource` (reconnect/backoff, drop-oldest backpressure).
3. ONNX Runtime detector + embedder adapters (CPU default, GPU provider switch); quality scoring; ByteTrack tracker.
4. Tracklet builder (top-K faces by quality).
5. `scripts/simulate.py`: virtual cameras from video files with camera/zone/topology config.
6. Zone-exclusion enforcement at ingestion.

Acceptance: simulated 2-camera run produces tracklets on the bus; excluded-zone camera produces nothing stored; unit tests for quality gate and tracker; throughput numbers recorded for CPU.

## Phase 2 - Enrolment and identity resolution

Tasks
1. Enrolment service: details, consent, image upload with quality + liveness, template creation, activation rules, visitor expiry, duplicate-face block.
2. Gallery (pgvector), matcher implementing TRD section 5 exactly (two thresholds, margin, aggregation).
3. Sighting writer (Postgres + MinIO thumbnails/clips).
4. Door-event fusion and conflict flag.
5. `eval/calibrate.py` to derive thresholds from target FMR on an evaluation set.

Acceptance: enrol N synthetic/licensed test identities; simulated footage yields HIGH/REVIEW/UNKNOWN as expected; no code path sets `VERIFIED_BY_HUMAN`; calibration report generated.

## Phase 3 - API, auth, RBAC, audit

Tasks
1. FastAPI app, auth provider (argon2id + TOTP), JWT, RBAC dependency, site scoping.
2. All endpoints in `04` for enrolment, review, cases, audit, admin.
3. Audit service with hash chain, DB grants/trigger, `scripts/verify_audit.py`.
4. Case state machine and business rules (separation of duties, scope, expiry, long-window double approval).
5. Evidence export with manifest, hashes, signature.
6. Retention and deletion jobs.

Acceptance: parametrised RBAC test for every cell of the matrix; movement search refused outside approved case; audit tamper test detected; export hashes verify; retention test passes.

## Phase 4 - Web application

Tasks
1. Auth screens + MFA; role-aware navigation.
2. Enrolment wizard with consent step and image quality feedback.
3. Review queue with keyboard shortcuts, blurred-by-default faces, reveal audited.
4. Cases: list, create, approval queue, workspace (scope, search, timeline with badges, evidence tray, notes, verdict panel).
5. Alerts via SSE; audit viewer with chain verify; admin screens (cameras/health, zones/topology, thresholds with versioning, policy).
6. Accessibility pass (keyboard, contrast); Playwright e2e for flows F1, F4, F6.

Acceptance: end-to-end demo in simulation: enrol -> footage -> review -> open case -> approve -> search -> verify sightings -> export -> propose verdict -> sign-off -> audit check. Recorded as a screen capture artifact.

## Phase 5 - Multi-camera linking, alerts, health

Tasks
1. Topology-based journey linker with `link_basis` and confidence; body re-ID as optional supporting evidence.
2. Restricted-zone alert rules and operator flow.
3. Camera health, readiness score, clock-skew detection, metrics and dashboards.
4. Evaluation report: TMR at fixed FMR per camera class, tracklet purity, linking precision/recall, latency.

Acceptance: journeys visibly distinguish inferred vs face-based links; evaluation report generated from `eval/`; alert wording never states fact, only "candidate".

## Phase 6 - Hardening and pilot readiness

Tasks
1. Security review against `05`: dependency/image scans, secret scan, headers, rate limits, log PII scan.
2. Load test to 32 simulated streams (document hardware).
3. Backup/restore drill; deployment runbook; operator and investigator guides; consent/notice templates; signage text.
4. Production model licence checklist; replace dev models behind interfaces if needed.
5. Pilot plan document with consented data collection protocol.

Acceptance: all checklists signed in `docs/RELEASE_CHECKLIST.md`; known limitations documented honestly.

---

## Cross-phase rules

- Never use the words "confirmed identity" for machine output anywhere (code, UI, docs, alerts).
- If a requirement is ambiguous, stop and ask; do not guess on security, privacy or the human-verdict rule.
- Prefer the simplest thing that satisfies the acceptance criteria; list deferred items in `docs/BACKLOG.md`.
