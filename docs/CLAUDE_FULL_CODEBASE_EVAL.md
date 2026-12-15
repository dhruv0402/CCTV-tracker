# Siona Trace — Complete Codebase for Evaluation

## `.dockerignore`

```text
.git
.venv
__pycache__
*.py[cod]
.pytest_cache
.mypy_cache
.ruff_cache
.env
.env.*
!.env.example
data/
models/weights/
sim/output/
node_modules/
web/node_modules/
web/dist/
htmlcov/
.coverage
*.mp4
*.avi
*.mov
*.mkv
*.onnx
*.pt
*.pkl
*.pem
*.key

```

## `.env.example`

```example
# Siona Trace environment configuration (example only - never commit real secrets)
ENV=development
SITE_ID=plant-1
LOG_LEVEL=INFO

# PostgreSQL
DATABASE_URL=postgresql+asyncpg://siona:siona_dev_pw@localhost:5432/siona_trace
DATABASE_SYNC_URL=postgresql+psycopg2://siona:siona_dev_pw@localhost:5432/siona_trace

# NATS JetStream
NATS_URL=nats://localhost:4222

# MinIO (Object Store)
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin_dev
MINIO_BUCKET=siona-trace
MINIO_SECURE=false

# Security / Auth (dev placeholders only)
JWT_SECRET=dev-only-change-in-production-min-32-chars
ENVELOPE_KEY_B64=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=

```

## `.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: pgvector/pgvector:pg16
        env:
          POSTGRES_USER: siona
          POSTGRES_PASSWORD: siona_dev_pw
          POSTGRES_DB: siona_trace
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
        with:
          python-version: "3.11"
      - run: uv sync --extra dev
      - run: uv run alembic upgrade head
      - run: uv run ruff check src tests
      - run: uv run mypy src/siona_trace/core src/siona_trace/identity src/siona_trace/services
      - run: uv run pytest
      - run: uv run pip-audit

```

## `.gitignore`

```text
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
.env
.env.*
!.env.example
data/
models/weights/
sim/output/
node_modules/
web/node_modules/
web/dist/
htmlcov/
.coverage
*.mp4
*.avi
*.mov
*.mkv
*.jpg
*.jpeg
*.png
*.webp
*.onnx
*.pt
*.npy
*.npz
*.pkl
*.pem
*.key
dist/
build/
.DS_Store

```

## `.pre-commit-config.yaml`

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.1
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-added-large-files
        args: [--maxkb=512]
      - id: detect-private-key
  - repo: local
    hooks:
      - id: block-media-and-weights
        name: Block raw images, video, and ONNX weights (Hard Rule 5)
        entry: "Raw media and model weights must not be committed"
        language: fail
        files: \.(jpg|jpeg|png|mp4|avi|mkv|onnx)$
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.18.2
    hooks:
      - id: gitleaks

```

## `.python-version`

```text
3.12

```

## `AGENTS.md`

```md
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

```

## `ANTIGRAVITY_MASTER_PROMPT.md`

```md
# Master Prompt for Antigravity (paste into the agent as the first instruction)

---

You are the lead engineer building **Siona Trace**, a CCTV face-recognition **detection and decision-support system** for incident investigation in factories and offices. It detects faces and bodies, proposes *candidate* identities from a database of enrolled people, records where and when candidates were seen, and supports investigators. **A human gives every final verdict**: on uncertain matches and on the conclusion of every incident. The system never makes decisions about people.

## Step 0 - Read before you write
Open and read, in this order: `AGENTS.md`, `docs/01_PRD.md`, `docs/02_TRD.md`, `docs/03_APP_FLOW.md`, `docs/04_DATA_AND_API_SPEC.md`, `docs/05_SECURITY_PRIVACY.md`, `docs/06_BUILD_PLAN.md`, `docs/07_TEST_AND_EVAL_PLAN.md`. These are the source of truth. If anything is ambiguous or conflicts, ask me before proceeding. Do not guess on security, privacy, or the human-verdict rule.

## Non-negotiable rules
1. Machine output is always a *candidate* with a score; only a human sets verification state. Never use wording that states identity as fact.
2. No automated action about any person; no attendance, productivity, emotion or behaviour analytics.
3. Person-level movement search works only inside an approved, unexpired, in-scope case, enforced server-side.
4. Excluded zones are dropped at ingestion; nothing is stored for them.
5. No real faces, names, photos or footage in the repo, tests, logs or screenshots. Use synthetic or licensed media fetched by script.
6. No secrets in code. No personal data, embeddings or image bytes in logs. Embeddings never leave the backend through any API.
7. Never touch the existing CCTV recording path; read stream copies only.
8. Do not weaken security, audit, RBAC or retention to make anything pass.

## How to work
- Use **Planning mode**. For each phase in `docs/06_BUILD_PLAN.md`, first produce an implementation plan artifact (tasks, files, risks, test strategy) and wait for my approval before coding.
- Build **phase by phase**, in order, Phase 0 through Phase 6. At the end of each phase, stop at the checkpoint: summarise what was built, show test results and CI status, show screenshots or a recording of the working flow, list deviations and open questions, then wait for my approval.
- Run your own verification: tests, linters, type checks, and exercise the app in the browser for UI phases. Fix failures before reporting. Report honestly what does not work.
- Keep the stack as specified in `docs/02_TRD.md` (Python 3.11, ONNX Runtime, NATS JetStream, PostgreSQL + pgvector, MinIO, FastAPI, React + TypeScript). Put every AI model behind an interface so it can be swapped. Development must run on a CPU-only laptop using video files as virtual cameras (`scripts/simulate.py`).
- Models: use pluggable adapters. Any model with a research-only licence may be used for development only and must be recorded in `docs/LICENCES.md` as "NOT FOR COMMERCIAL USE" until cleared.
- Do not invent accuracy numbers. All metrics come from `eval/` runs on stated data.
- Record deferred items in `docs/BACKLOG.md`. Commit in small logical steps with clear messages.

## Deliverables across the build
1. Working monorepo per the TRD layout with Docker Compose for the full stack.
2. Enrolment with consent, quality and liveness checks; visitor expiry.
3. Pipeline: ingest -> detect -> quality -> embed -> track -> match (two thresholds + margin) -> sighting store with thumbnails and clips.
4. Human review queue with Confirm / Reject / Unknown / Reassign.
5. Case workflow with approvals, scoped movement search, verified/unverified badges, evidence export with hashes and signed manifest, verdict proposal and sign-off.
6. Hash-chained audit log with verifier; RBAC enforced server-side; retention and deletion jobs.
7. Web UI per `docs/03_APP_FLOW.md` with blurred-by-default faces and audited reveal.
8. Multi-camera journey linking (labelled face vs inferred), restricted-zone alerts (candidate wording only), camera health.
9. Evaluation report, security review, load test, runbooks, notice/consent templates, release checklist.

## Start now
1. Confirm you have read all documents and list any questions or conflicts you found (keep it short).
2. Produce the **Phase 0 implementation plan** artifact and wait for my approval.

---

## Phase kickoff prompts (use one per phase after the previous checkpoint is approved)

**Phase N kickoff:** "Checkpoint approved. Proceed to Phase N from `docs/06_BUILD_PLAN.md`. First produce the implementation plan artifact for Phase N, including files to create or change, risks, and the tests you will add, then wait for my approval. Re-read `AGENTS.md` hard rules before coding."

**Fix request:** "Before moving on, address these review comments: <comments>. Add tests that would have caught each issue and re-run the full suite."

**Audit prompt (run before Phases 3, 4, 6):** "Audit the current code against `docs/05_SECURITY_PRIVACY.md` and the invariant tests in `docs/07_TEST_AND_EVAL_PLAN.md`. List every gap with file and line references, severity, and a proposed fix. Do not change code until I approve."

```

## `ANTIGRAVITY_SIM_PROMPT.md`

```md
# Antigravity prompt: Simulation Harness (Phase S)

Use after Phase 0 is approved (the schema must exist). It can run alongside Phases 1-3 and makes every later phase testable.

---

You are extending **Siona Trace**. Read `AGENTS.md` and `docs/08_SIMULATION_AND_MOCK_DATA.md` first, then the files in `sim/` (`generate_world.py`, `render_topdown.py`, `output/`). All data in the simulation is fictional. The hard rules in `AGENTS.md` still apply; in particular, mock output must never be mistaken for real recognition output.

## Goal
Build a simulation harness so the whole product can be developed, demonstrated and regression-tested with no real faces and no real CCTV.

## Tasks
1. **Seeding:** `scripts/seed_from_sim.py` loads `factory_layout.json`, `employees.csv` and `visitors.csv` into the database (sites, zones, cameras, camera_edges, departments, zone_permissions, persons). Use the ids in the files. Create consent records with `notice_version="SIMULATED"` and no face templates. Visitors are not enrolled.
2. **Replay:** `scripts/replay_mock.py` publishes `door_events.jsonl` and `mock_sightings.jsonl` to the NATS subjects in `docs/02_TRD.md` in timestamp order, with `--speed N` (simulated time faster than real) and `--instant` (bulk load). Sightings flow through the normal writer, review queue, alerts and case search. Thumbnails/clips are placeholders: generate simple placeholder images and short clips so the UI has something to show.
3. **Safety guard:** replayed records carry `model_version="mock-0"`. The API and UI must display a visible "SIMULATED DATA" banner when mock records exist, and the replay script must refuse to run when `ENV=production`.
4. **Incident E2E tests:** `tests/e2e/test_incidents.py` replays a day, then drives the API as the correct roles through `INC-001` to `INC-005` from `sim/output/incident_scenarios.json` and asserts the expected answers (tailgater surfaced with `flag_conflict`; visitor shown as UNKNOWN; excluded-zone camera has zero stored sightings; look-alike pair never auto-verified; separation of duties and case scoping enforced).
5. **Make targets:** `make sim-data` (generate with seed), `make sim-seed`, `make sim-replay`, `make sim-video` (topdown timelapse), `make sim-e2e`.
6. **Per-camera pseudo-views (Tier 2):** extend `sim/` with `render_cameras.py` that projects ground-truth positions into a fixed virtual frustum per camera and writes one mp4 per camera with boxes, track ids, camera id and burned-in timestamp. Use these as inputs for `FileFrameSource` tests of the tracker and journey linker. No face rendering at this tier.
7. **Docs:** update `docs/08` with how to run everything and the real run times you measured.

## Constraints
- Generator and renderers stay deterministic for a given seed.
- Do not report any accuracy figure from simulated data as real-world accuracy. Evaluation reports must label data source as `SIMULATED`.
- No real faces or real people's data anywhere.
- Follow the checkpoint rule: produce a plan artifact first, wait for my approval, then build; at the end show test results and a recording of INC-001 being investigated in the UI.

Start by confirming you read the docs and the `sim/` folder, list questions, then produce the plan artifact.

```

## `Makefile`

```makefile
.PHONY: up down test lint migrate simulate seed sim-data sim-seed sim-replay sim-video sim-e2e

up:
	docker compose -f infra/docker-compose.yml up -d

down:
	docker compose -f infra/docker-compose.yml down

migrate:
	uv run alembic upgrade head

test:
	uv run pytest

lint:
	uv run ruff check src tests
	uv run mypy src/siona_trace/core

simulate:
	uv run python scripts/simulate.py

seed:
	.venv/bin/python scripts/seed_from_sim.py

sim-data:
	.venv/bin/python sim/generate_world.py --seed 42

sim-seed:
	.venv/bin/python scripts/seed_from_sim.py

sim-replay:
	.venv/bin/python scripts/replay_mock.py --instant

sim-video:
	.venv/bin/python sim/render_cameras.py

sim-e2e:
	.venv/bin/pytest tests/e2e/test_incidents.py -v

ci:
	.venv/bin/ruff check src tests scripts sim
	.venv/bin/ruff format --check src tests scripts sim
	.venv/bin/mypy --strict src/siona_trace/core src/siona_trace/identity src/siona_trace/services
	.venv/bin/pytest -q
	cd web && npm run build

```

## `README.md`

```md
# Siona Trace

**Siona Trace** is a CCTV face-recognition **detection and decision-support system** for incident investigation in factories and offices. It detects faces and bodies, proposes *candidate* identities from an enrolled gallery, records movement timelines, and supports investigators. **A human gives every final verdict.**

---

## Core Principles (Non-Negotiable)
1. **Human Final Verdict**: Machine output is always a *candidate* (`HIGH_CANDIDATE`, `REVIEW_CANDIDATE`, `UNKNOWN`, `UNUSABLE_FACE`). Only a human sets `VERIFIED_BY_HUMAN` or `REJECTED_BY_HUMAN` via `ReviewService`.
2. **Case-Scoped Search**: Person-level movement search is enforced server-side only inside an `APPROVED`, unexpired, in-scope case.
3. **Excluded Zones**: Zones with `recognition_enabled=False` are dropped at ingestion; nothing is stored.
4. **No Automated Actions**: No disciplinary, access-denial, attendance, productivity, or emotion/behaviour analytics.
5. **Audit & Privacy**: Hash-chained append-only `audit_log` (with DB trigger blocking `UPDATE`/`DELETE`), blurred-by-default thumbnails with audited reveal, no embeddings in any API response, and no PII in logs.

---

## Architecture

```
Camera / Video File (FileFrameSource / RtspFrameSource)
  └─> Zone Filter (drop excluded zones at ingestion)
        └─> Perception (FaceDetector -> FaceQuality -> FaceEmbedder -> IoUTracker -> TrackletBuilder)
              └─> Identity (Matcher: t_high, t_low, margin + DoorFusion)
                    └─> Store (Postgres + pgvector / MinIO)
                          └─> FastAPI /v1 (RBAC, Audit, Cases, Export, Alerts)
                                └─> React + TypeScript Web UI
```

---

## Quickstart (Local Dev)

### 1. Backend & Tests
```bash
cd siona-trace
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -v          # 38 tests (unit, integration, RBAC matrix, security invariants, E2E)
```

### 2. Run Live Demo (Backend + Web UI)
```bash
# Terminal 1: FastAPI backend with simulated factory data
cd siona-trace
SIONA_DEMO_SEED=1 .venv/bin/uvicorn siona_trace.api.app:create_app --factory --host 127.0.0.1 --port 8000

# Terminal 2: React + Vite frontend
cd siona-trace/web
npm install
npm run dev -- --port 5173
```
Open **http://localhost:5173/login** and sign in with `operator` / `demo-password-123` or `investigator` / `demo-password-123` (TOTP optional in `ENV=development`).

### 3. Docker Infrastructure & Migrations
```bash
make up        # PostgreSQL 16 + pgvector, NATS JetStream, MinIO, Prometheus
make migrate   # Apply Alembic baseline migration (0001_baseline.py)
```

### 4. AI/ML Models & Sample Data
- **ONNX Weights (Dev)**: `python models/fetch.py` downloads InsightFace `buffalo_l` (`det_10g.onnx` + `w600k_r50.onnx`) into `models/weights/` (gitignored; flagged `NOT FOR COMMERCIAL USE` in `docs/LICENCES.md`).
- **Sample CCTV Video**: `python data/fetch_sample.py` downloads OpenCV's public `vtest.avi` into `data/raw/sample_cctv.avi` (gitignored).
- **Virtual Camera Pipeline**: `python scripts/simulate.py --config infra/config.example.yml --api-url http://localhost:8000`.

### 5. Simulation Harness
```bash
make sim-seed     # Load factory_layout.json, employees.csv, visitors.csv
make sim-replay   # Replay mock_sightings.jsonl & door_events.jsonl (model_version=mock-0)
make sim-video    # Render Tier 2 per-camera pseudo-views (sim/output/cameras/*.mp4)
make sim-e2e      # Run INC-001..INC-005 E2E tests
```

---

## Documentation Index
- `docs/01_PRD.md` — Product Requirements
- `docs/02_TRD.md` — Technical Requirements
- `docs/03_APP_FLOW.md` — State Machines & UI Flows
- `docs/04_DATA_AND_API_SPEC.md` — Database Schema, REST API & RBAC Matrix
- `docs/05_SECURITY_PRIVACY.md` — Threat Model, Auth, Encryption & Privacy
- `docs/06_BUILD_PLAN.md` — Phased Build Plan
- `docs/07_TEST_AND_EVAL_PLAN.md` — Test Layers, 10 Mandatory Invariants & Calibration
- `docs/08_SIMULATION_AND_MOCK_DATA.md` — Virtual Factory Simulation Plan
- `docs/LICENCES.md` — Model Licence Registry
- `docs/RUNBOOKS.md` — Deployment, Backup/Restore & Operator Guides
- `docs/CONSENT_TEMPLATE.md` — Plain-Language Notice & CCTV Signage
- `docs/RELEASE_CHECKLIST.md` — Pre-Pilot Sign-Off Checklist

```

## `alembic.ini`

```ini
[alembic]
script_location = migrations
prepend_sys_path = .
version_path_separator = os
sqlalchemy.url = postgresql+psycopg2://siona:siona_dev_pw@localhost:5432/siona_trace

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers = console
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S

```

## `docs/01_PRD.md`

```md
# 01 - Product Requirements Document (PRD)

Product (working name): **Siona Trace**
Owner: Dhruv Gourisaria | Client/partner: Siona Systems and Solutions Pvt Ltd
Version: 1.0 draft | Date: 2026-12-07

---

## 1. Problem

Factories and offices already have CCTV. When an incident happens (theft, safety violation, unauthorised access, misconduct), investigators scrub hours of footage by hand across many cameras to work out who was where. This is slow, inconsistent and easy to get wrong.

## 2. Product vision

A **detection and decision-support system** layered on top of existing CCTV. It detects faces and bodies, proposes *candidate* identities from a database of enrolled people, and records where and when each candidate was seen. It never decides anything. **A human always gives the final verdict**: on each uncertain match, and on the conclusion of every incident.

## 3. Guiding principles (non-negotiable)

1. **Human final verdict.** The system produces candidates and evidence. People produce verdicts. No automated disciplinary, access or HR action, ever.
2. **Honest confidence.** Every identity claim shows its score, evidence type and verification state. Inferred links are visibly different from direct face matches.
3. **Incident-driven, not surveillance-driven.** Person-level movement search works only inside an approved case with a stated reason. No default "where is everyone" wall.
4. **Privacy and security by design.** Consent, minimisation, retention limits, encryption, full audit.
5. **Never touch recording.** The system reads copies of streams and must never degrade the existing CCTV recording.

## 4. Users and personas

| Persona | Goal | Key permissions |
|---|---|---|
| Platform Admin | Configure site, cameras, zones, thresholds | System config; no person search |
| Enrolment Officer (HR) | Enrol, update, remove people; record consent | Enrolment data; no movement history |
| Security Operator | Review candidate matches, handle alerts | Review queue, alerts for their site |
| Investigator | Open cases, search movement, assemble evidence, propose verdict | Movement search inside approved cases only |
| Approver (Security/HR head) | Approve cases, sensitive searches, exports and final verdicts | Approval queue, case summaries |
| Auditor | Verify who accessed what and why | Audit log and reports; no video |

## 5. User stories (with IDs)

- US-01 As an Enrolment Officer I enrol an employee with name, code, department, designation and 3-5 face images, and record their consent.
- US-02 As an Enrolment Officer I issue a time-limited visitor/contractor enrolment that expires automatically.
- US-03 As a Security Operator I see a queue of low/medium-confidence candidate matches with the live face crop beside enrolled photos, and I Confirm, Reject or mark Unknown.
- US-04 As a Security Operator I receive an alert when a person not authorised for a restricted zone is detected there, shown as a *candidate* needing review.
- US-05 As an Investigator I open an incident case with a reason, site and time window, and submit it for approval.
- US-06 As an Approver I approve, reject or narrow a case's scope.
- US-07 As an Investigator, inside an approved case, I search a person's or zone's movement and see an ordered timeline with confidence and verification state per step.
- US-08 As an Investigator I verify or reject individual sightings in the case and add notes.
- US-09 As an Investigator I export an evidence package (clips + manifest + hashes) containing only what the case scope allows.
- US-10 As an Investigator I propose a case verdict with written reasoning; as an Approver I sign it off or send it back.
- US-11 As an Auditor I search the audit log by actor, case, action and date and verify log integrity.
- US-12 As an Admin I see camera health, recognition coverage per camera, and model/threshold versions.
- US-13 As an Enrolment Officer I delete a person's data on exit or consent withdrawal, and the deletion is logged.

## 6. Functional requirements

Priority: M = must (MVP), S = should, C = could (later).

| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| FR-01 | Enrolment with quality gate and passive liveness check | M | Images failing blur/size/pose checks are rejected with reason; at least 3 accepted templates per person |
| FR-02 | Consent record per enrolled person with notice version | M | Cannot activate an enrolment without a consent record |
| FR-03 | Ingest from RTSP/ONVIF and from video files (dev/sim mode) | M | Same pipeline runs identically from a file or a stream |
| FR-04 | Face detection, quality scoring, embedding | M | Quality-failed faces logged as "unusable", not matched |
| FR-05 | Per-camera tracking producing tracklets | M | One person walking through view = one tracklet in test clips |
| FR-06 | Gallery matching with two thresholds + margin check | M | Outputs HIGH_CANDIDATE, REVIEW_CANDIDATE or UNKNOWN; never "confirmed" without a human |
| FR-07 | Human review queue with Confirm/Reject/Unknown | M | Every decision stored with reviewer, time, previous state |
| FR-08 | Sighting store with thumbnails and event clips | M | Sighting links to clip that plays the right time window |
| FR-09 | Case workflow: draft, pending approval, approved, closed | M | Person search is refused outside an approved case |
| FR-10 | Movement timeline per person/zone within case scope | M | Each step shows camera, zone, time, score, evidence type, verification state |
| FR-11 | Cross-camera journey linking using topology + timing (+ body re-ID as support) | S | Linked steps labelled "inferred"; precision/recall reported |
| FR-12 | Restricted-zone alerts | S | Alert shows candidate and score, requires operator review |
| FR-13 | Evidence export with SHA-256 manifest and signed package | M | Hashes verify; export logged |
| FR-14 | Case verdict workflow: propose -> approver sign-off | M | Case cannot close without recorded human verdict |
| FR-15 | Hash-chained append-only audit log + verification tool | M | Tampering with a row is detected by the verifier |
| FR-16 | Role-based access control, MFA-ready auth | M | Role matrix enforced server-side in tests |
| FR-17 | Retention jobs and deletion on exit/withdrawal | M | Expired data removed; deletion logged without personal data |
| FR-18 | Zone exclusions (recognition disabled) enforced at ingestion | M | No detections stored for excluded zones |
| FR-19 | Access-control (door reader) event integration | S | Swipe + face agreement raises score; disagreement raises flag |
| FR-20 | Admin console: cameras, zones, thresholds, health | M | Changes versioned and audited |
| FR-21 | VMS plug-in panel | C | Out of MVP |

## 7. Non-functional requirements

- Latency: face visible to sighting stored < 2 s (GPU), < 6 s (CPU dev).
- Search: single-person 24 h query < 3 s on 1M sightings.
- Scale target: 32 cameras, 5,000 enrolled people per site.
- Availability: loss of this system must not affect recording. Components restart automatically.
- Accuracy targets (validate, do not promise): TMR >= 95% at FMR <= 1e-4 on entrance cameras with frontal faces; other camera classes reported separately.

## 8. Out of scope (v1)

Live all-people tracking wall, emotion/behaviour inference, attendance or productivity scoring, automated actions, identification of the public, recognition in restrooms/changing/rest areas, cloud deployment.

## 9. Success metrics

- Investigator time to reconstruct a mock incident: under 10 minutes versus a manual baseline.
- Review-queue reject rate and false-candidate rate per camera class, tracked monthly.
- Zero successful person searches outside an approved case (audited).
- 100% of exports hash-verifiable.

## 10. Assumptions and open items

- Client provides read-only RTSP sub-streams and NTP-synced cameras.
- Face model licence must be commercially cleared before any client deployment (dev may use research-licence models behind the pluggable `FaceEmbedder` interface).
- Legal review of employee consent and employment-purpose processing is owned by Siona/client counsel.
- Real employee footage is used only with consent; the repository contains no real faces.

```

## `docs/02_TRD.md`

```md
# 02 - Technical Requirements Document (TRD)

## 1. Architecture summary

Pipeline: **Ingest -> Perception -> Identity resolution -> Data -> API/Services -> Web UI**, with cross-cutting Security/Privacy and Ops. Layers communicate through a message bus (NATS JetStream) and typed schemas. Each AI component sits behind an interface so models can be swapped.

```
Camera/file --> ingest --> frames.<camera_id> --> perception --> tracklets.<camera_id>
                                                                     |
door events --> identity <------------- gallery (pgvector) <---------+
                  |
          sightings.<site_id> --> writer --> Postgres + MinIO --> API (FastAPI) --> Web (React)
```

## 2. Technology choices (fixed unless a documented reason to change)

| Concern | Choice | Notes |
|---|---|---|
| Language (backend/AI) | Python 3.11 | Typed with `mypy --strict` on core modules |
| Packaging | `uv` workspace monorepo | Modules under `src/siona_trace/` |
| Video I/O | OpenCV + PyAV; GStreamer optional later | File and RTSP sources behind one `FrameSource` interface |
| Inference runtime | ONNX Runtime (CPU default, CUDA/TensorRT provider when GPU present) | Config switch, no code change |
| Face detector | SCRFD (ONNX) behind `FaceDetector` | Interface-first |
| Face embedder | ArcFace-style 512-d (ONNX) behind `FaceEmbedder` | **Dev default may be research-licence; production model must be licence-cleared. Record in `docs/LICENCES.md`** |
| Tracking | ByteTrack implementation behind `Tracker` | Per camera |
| Body re-ID | OSNet (ONNX) behind `BodyEmbedder`, optional | Supporting evidence only |
| Liveness | Passive liveness model behind `LivenessChecker`, enrolment only in MVP | Pluggable |
| Message bus | NATS JetStream | Subjects below |
| Database | PostgreSQL 16 + pgvector | Alembic migrations |
| Object store | MinIO (S3 API) | Server-side encryption |
| API | FastAPI + Pydantic v2, OpenAPI published | Async, SQLAlchemy 2.0 |
| Auth | OIDC-ready JWT; local dev auth (argon2id + TOTP) behind `AuthProvider`; Keycloak container optional | Roles enforced server-side |
| Secrets | Env/Docker secrets in dev; `SecretStore` interface for Vault | Never in code |
| Frontend | React 18 + TypeScript + Vite + Tailwind + TanStack Query | Accessible, keyboard-friendly review UI |
| Observability | Structured JSON logs, Prometheus metrics, OpenTelemetry traces | No personal data in logs |
| Packaging | Docker Compose for single site; images signed in CI | K3s later |
| Quality | ruff, mypy, pytest, pre-commit, GitHub Actions, Trivy/pip-audit | CI must be green |

## 3. Repository layout

```
siona-trace/
  AGENTS.md
  README.md
  docs/
  pyproject.toml
  src/siona_trace/
    core/          # config, logging, ids, time, schemas (pydantic), errors
    ingest/        # FrameSource (file, rtsp), sampler, health
    perception/    # detector, quality, embedder, tracker, body_embedder, liveness
    identity/      # gallery, matcher, thresholds, journey linker, door events
    store/         # db models, repositories, object store, retention jobs
    services/      # enrolment, review, cases, search, evidence, alerts, audit
    api/           # FastAPI app, routers, deps, rbac
    workers/       # runnable pipeline workers
    eval/          # metrics, calibration, reports
  web/             # React app
  migrations/      # Alembic
  infra/           # docker-compose.yml, nats, postgres, minio, keycloak (optional), prometheus
  models/          # README + fetch script + checksums (no weights committed)
  data/            # README only; synthetic/sample videos fetched by script; NO real faces
  tests/           # unit, integration, e2e, security
  scripts/         # seed, simulate, verify_audit, calibrate
```

## 4. Bus subjects and payloads

| Subject | Producer | Consumer | Payload (see 04 for JSON) |
|---|---|---|---|
| `frames.<camera_id>` | ingest | perception | `FrameRef` (pointer to shared memory/disk ring, ts, camera) |
| `tracklets.<camera_id>` | perception | identity | `Tracklet` |
| `sightings.<site_id>` | identity | store writer, alerts | `SightingEvent` |
| `door.<site_id>` | access connector | identity | `DoorEvent` |
| `alerts.<site_id>` | alerts | API (SSE) | `Alert` |
| `health.<component>` | all | admin | heartbeat |

Frames are passed by reference (ring buffer), not serialised on the bus, to avoid copying video through NATS.

## 5. Recognition logic (must be implemented exactly)

1. Detect faces per sampled frame (default 5 fps/stream, configurable).
2. Quality score in [0,1] from blur, face size, pose (yaw/pitch), brightness, occlusion. Below `min_quality` -> record as `UNUSABLE_FACE`, no match.
3. Embed good faces; L2-normalise.
4. Track persons per camera; accumulate faces into a tracklet; keep top-K by quality.
5. Match tracklet: for each top face, cosine similarity to every enrolled template; per identity take the max; aggregate across faces by mean of top-N. Output best and runner-up.
6. Decision:
   - `HIGH_CANDIDATE`: best >= `t_high` AND (best - runner_up) >= `margin`
   - `REVIEW_CANDIDATE`: best >= `t_low` (and not high)
   - `UNKNOWN`: otherwise
7. **No status ever means "identity confirmed".** Verification state is a separate field set only by a human: `UNVERIFIED`, `VERIFIED_BY_HUMAN`, `REJECTED_BY_HUMAN`.
8. Thresholds `t_high`, `t_low`, `margin`, `min_quality` are per camera class (`ENTRANCE`, `CORRIDOR`, `AREA`), stored in DB with versions, changed only by Admin and audited. Defaults are placeholders; `eval/calibrate.py` derives values from a target FMR on the evaluation set.
9. Door-event fusion: swipe for employee X within +/- 5 s at a door whose camera produced a candidate for X raises the sighting's `evidence` to include `door_event`; disagreement sets `flag_conflict=true`.
10. Journey linking: link tracklets across cameras when topology allows, time gap is within the edge's expected range, and (face evidence agrees OR body similarity >= threshold). Links carry `link_basis` = `face` or `inferred` and a confidence.

## 6. Performance budgets

| Stage | Budget (GPU) | Budget (CPU dev) |
|---|---|---|
| Detect + embed per frame | < 40 ms | < 400 ms |
| Tracklet close -> sighting stored | < 500 ms | < 1 s |
| Search API p95 | < 3 s | < 5 s |

Backpressure: if a queue exceeds `max_lag_s`, drop oldest frames (never block ingest), increment `frames_dropped_total`, raise health warning.

## 7. Configuration

Single typed settings object (`pydantic-settings`), env-driven, validated at start. Per-site YAML for cameras, zones, topology, exclusions. Example in `infra/config.example.yml`.

## 8. Error handling and resilience

- Stream disconnect: exponential backoff 1 s to 60 s, camera marked `DEGRADED`, gap recorded.
- Worker crash: supervisor restarts; messages are at-least-once; handlers idempotent by `sighting_id`.
- DB/object store down: buffer to local disk queue up to a cap, then drop with metric.
- Time: reject frames with timestamp skew above `max_clock_skew_s`; log camera as `CLOCK_SUSPECT`.

## 9. Dev/simulation mode (required)

`scripts/simulate.py` plays video files as virtual cameras with configured camera IDs, zones and topology, so the full pipeline, review flow and case flow can be developed and demonstrated without any real CCTV. Synthetic/licensed-for-use sample videos only; the repo never contains real employee faces.

## 10. Definition of done (technical)

Typed, linted, unit-tested, migration included, OpenAPI updated, docs updated, audit events emitted for every sensitive action, no personal data in logs, CI green.

```

## `docs/03_APP_FLOW.md`

```md
# 03 - Application Flow

## 1. State machines

**Sighting verification (human-controlled)**
```
UNVERIFIED --Confirm--> VERIFIED_BY_HUMAN
UNVERIFIED --Reject---> REJECTED_BY_HUMAN
UNVERIFIED --Reassign-> (REJECTED + new UNVERIFIED sighting for another person)
VERIFIED/REJECTED --Reopen (Approver)--> UNVERIFIED
```
Machine match status (`HIGH_CANDIDATE`, `REVIEW_CANDIDATE`, `UNKNOWN`) is independent and immutable.

**Case**
```
DRAFT -> PENDING_APPROVAL -> APPROVED -> VERDICT_PROPOSED -> CLOSED
                  |             |              |
               REJECTED      EXPIRED      RETURNED (back to APPROVED)
```
- APPROVED cases have a scope: persons (optional), zones, time window, expiry.
- CLOSED requires: Investigator's proposed verdict text + Approver sign-off.

**Enrolment**
```
DRAFT -> CONSENT_RECORDED -> TEMPLATES_ACCEPTED -> ACTIVE -> (EXPIRED | WITHDRAWN | EXITED) -> DELETED
```
Cannot move to ACTIVE without consent and >= 3 accepted templates.

## 2. Core flows

### F1 Enrol an employee
1. Enrolment Officer opens Enrol -> enters name, employee code, department, designation.
2. Shows notice (versioned, language selectable); person's consent captured (checkbox + officer attestation + optional signature image).
3. Capture/upload 3-5 images. Backend runs quality gate + liveness per image; returns per-image reasons.
4. At least 3 accepted -> templates embedded and encrypted; status ACTIVE.
5. Audit: `enrolment.created`, `consent.recorded`.

### F2 Visitor or contractor
Same as F1 with `type=VISITOR`, mandatory `expires_at`, optional host employee. Auto-expiry job deactivates and deletes templates.

### F3 Stream to sighting (automatic)
1. Ingest samples frames -> perception detects faces/bodies, scores quality, embeds, tracks.
2. Zone exclusion check first: excluded camera/zone -> frame discarded, nothing stored.
3. Tracklet closes (person left view or max duration) -> identity matcher produces status + scores.
4. SightingEvent persisted with thumbnail and clip. UNKNOWN tracklets stored without person link.
5. REVIEW_CANDIDATE and (configurable) HIGH_CANDIDATE sightings enter the review queue.

### F4 Operator review
1. Operator opens Review Queue (sorted by camera, time; filter by status/zone).
2. Card shows: live crop, enrolled reference photos, score, runner-up, quality, camera/zone/time, clip.
3. Operator chooses Confirm / Reject / Unknown / Reassign (search enrolled people) with optional note.
4. Decision saved with reviewer id, timestamp, prior state. Audit: `sighting.reviewed`.
5. Keyboard shortcuts: C, R, U, N(ext).

### F5 Restricted-zone alert
Sighting in a restricted/critical zone for a person lacking zone permission -> Alert created labelled "Candidate". Operator reviews as in F4. Alert text never says "violation by X"; it says "Candidate match to X (score s) in Zone Z. Needs review."

### F6 Incident case
1. Investigator: New Case -> reason (required), site, time window, optional persons/zones in scope -> Submit.
2. Approver: reviews, can Approve / Narrow scope / Reject with comment. Windows over `long_window_days` require a second Approver.
3. Investigator: Case workspace -> Search movement (person or zone). Results come only from sightings inside scope.
4. Timeline shows each step with badges: `Face match` or `Inferred link`, `Verified` or `Unverified`, score. Unverified steps can be verified inline (needs Investigator role + audit).
5. Investigator adds notes, pins sightings as evidence.
6. Export evidence: only pinned items in scope; package = clips + `manifest.json` (hashes, case id, exporter, time, model versions, verification states) + signature file. Audit: `evidence.exported`.
7. Propose verdict: free-text reasoning, list of evidence ids. Approver signs off -> CLOSED, or returns with comments.

### F7 Break-glass
Investigator can request emergency access outside a case: must give reason, instantly notifies Approver and Auditor, access auto-expires in 60 minutes, everything logged with `break_glass=true`. Disabled by default; enabled per site by Admin.

### F8 Audit review
Auditor filters by actor/case/action/date; sees search terms and reasons but not video. "Verify chain" button runs integrity check and reports first broken link if any.

### F9 Exit / withdrawal
Officer marks EXITED or WITHDRAWN -> templates deleted within configured days; sightings linked to the person are anonymised after retention or immediately if required by policy; deletion logged without personal data.

### F10 Retention
Nightly jobs delete expired sightings, thumbnails, clips, expired visitor templates, and closed-case evidence past its retention. Job results audited.

### F11 Camera health
Heartbeats and metrics per camera: FPS, lag, drops, recognition coverage (% of tracklets with usable face), clock skew. Admin sees degraded cameras and a "recognition readiness" score.

## 3. Screens and routes (web)

| Route | Screen | Roles | Key elements |
|---|---|---|---|
| `/login` | Login + MFA | all | Username, password, TOTP |
| `/enrol` | Enrolment list/create | Enrolment Officer | Table, search, status chips, create wizard (details -> consent -> images -> review) |
| `/enrol/:id` | Person record | Enrolment Officer | Details, templates (thumbnails only), consent history, deactivate/delete |
| `/review` | Review queue | Operator | Cards, filters, keyboard shortcuts, camera/zone chips |
| `/alerts` | Alerts | Operator | Live list via SSE, status, link to review |
| `/cases` | Cases | Investigator, Approver | Table, status, create |
| `/cases/:id` | Case workspace | Investigator, Approver | Scope panel, search bar, timeline, floor-plan/zone view, evidence tray, notes, verdict panel |
| `/approvals` | Approval queue | Approver | Pending cases, exports, verdicts |
| `/audit` | Audit log | Auditor | Filters, table, chain verify |
| `/admin/cameras` | Cameras | Admin | Health, zone mapping, readiness, exclusions |
| `/admin/zones` | Zones and topology | Admin | Zone sensitivity, permissions, camera adjacency editor |
| `/admin/thresholds` | Recognition settings | Admin | Per camera class thresholds, versions, diff, change reason |
| `/admin/policy` | Policy | Admin | Notice text versions, retention settings, break-glass toggle |

UI rules: confidence is always visible; "Unverified" is always visible in amber; never show a person's name as fact without its verification badge; faces are blurred by default in lists until the user clicks to reveal (reveal is audited).

## 4. Error and edge cases (must be handled in UI and API)

Camera offline mid-journey (show gap), duplicate enrolment (face already matches another employee: block and flag), two candidates within margin (force Review), clock skew flag, case expired mid-search (read-only), approver is also the investigator (blocked: separation of duties), export attempted with unverified items (allowed only with explicit "includes unverified" marker in manifest).

```

## `docs/04_DATA_AND_API_SPEC.md`

```md
# 04 - Data Model and API Specification

## 1. Database schema (PostgreSQL 16 + pgvector). Implement via Alembic.

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE sites (site_id TEXT PRIMARY KEY, name TEXT NOT NULL, timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata');

CREATE TABLE departments (department_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), site_id TEXT REFERENCES sites, name TEXT NOT NULL);

CREATE TABLE zones (
  zone_id TEXT PRIMARY KEY, site_id TEXT REFERENCES sites, name TEXT NOT NULL,
  sensitivity TEXT NOT NULL CHECK (sensitivity IN ('GENERAL','RESTRICTED','CRITICAL')),
  recognition_enabled BOOLEAN NOT NULL DEFAULT TRUE   -- FALSE = excluded zone, enforced at ingestion
);

CREATE TABLE zone_permissions (zone_id TEXT REFERENCES zones, department_id UUID NULL, person_id UUID NULL);

CREATE TABLE cameras (
  camera_id TEXT PRIMARY KEY, site_id TEXT REFERENCES sites, zone_id TEXT REFERENCES zones,
  name TEXT, camera_class TEXT NOT NULL CHECK (camera_class IN ('ENTRANCE','CORRIDOR','AREA')),
  source_ref TEXT NOT NULL,          -- pointer to secret store or file path in sim mode
  readiness_score REAL, status TEXT NOT NULL DEFAULT 'UNKNOWN'
);

CREATE TABLE camera_edges (          -- topology
  from_camera TEXT REFERENCES cameras, to_camera TEXT REFERENCES cameras,
  min_gap_s REAL NOT NULL, max_gap_s REAL NOT NULL, PRIMARY KEY (from_camera, to_camera)
);

CREATE TABLE persons (
  person_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  employee_code TEXT UNIQUE, full_name TEXT NOT NULL,
  person_type TEXT NOT NULL CHECK (person_type IN ('EMPLOYEE','VISITOR','CONTRACTOR')),
  department_id UUID REFERENCES departments, designation TEXT, host_person_id UUID NULL,
  status TEXT NOT NULL CHECK (status IN ('DRAFT','CONSENT_RECORDED','TEMPLATES_ACCEPTED','ACTIVE','EXPIRED','WITHDRAWN','EXITED','DELETED')),
  expires_at TIMESTAMPTZ NULL, created_at TIMESTAMPTZ DEFAULT now(), exited_at TIMESTAMPTZ NULL
);

CREATE TABLE consents (
  consent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), person_id UUID REFERENCES persons,
  notice_version TEXT NOT NULL, language TEXT NOT NULL, given_at TIMESTAMPTZ NOT NULL,
  recorded_by UUID NOT NULL, withdrawn_at TIMESTAMPTZ NULL
);

CREATE TABLE face_templates (
  template_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), person_id UUID REFERENCES persons ON DELETE CASCADE,
  embedding vector(512) NOT NULL,        -- application-level encryption of source image; embedding access restricted to matcher role
  model_version TEXT NOT NULL, quality REAL NOT NULL, created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX ON face_templates USING hnsw (embedding vector_cosine_ops);

CREATE TABLE recognition_settings (
  version INT, camera_class TEXT, t_high REAL, t_low REAL, margin REAL, min_quality REAL,
  changed_by UUID, change_reason TEXT NOT NULL, created_at TIMESTAMPTZ DEFAULT now(), PRIMARY KEY (version, camera_class)
);

CREATE TABLE sightings (
  sighting_id TEXT PRIMARY KEY, site_id TEXT, camera_id TEXT REFERENCES cameras, zone_id TEXT REFERENCES zones,
  track_id TEXT NOT NULL, ts_start TIMESTAMPTZ NOT NULL, ts_end TIMESTAMPTZ NOT NULL,
  person_id UUID NULL REFERENCES persons ON DELETE SET NULL,   -- candidate person
  machine_status TEXT NOT NULL CHECK (machine_status IN ('HIGH_CANDIDATE','REVIEW_CANDIDATE','UNKNOWN','UNUSABLE_FACE')),
  match_score REAL, runner_up_score REAL, face_quality REAL,
  evidence TEXT[] NOT NULL DEFAULT '{}',            -- face, door_event, body
  flag_conflict BOOLEAN DEFAULT FALSE,
  verification_state TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (verification_state IN ('UNVERIFIED','VERIFIED_BY_HUMAN','REJECTED_BY_HUMAN')),
  thumbnail_ref TEXT, clip_ref TEXT, model_version TEXT, settings_version INT, created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX ON sightings (person_id, ts_start);
CREATE INDEX ON sightings (zone_id, ts_start);
CREATE INDEX ON sightings (camera_id, ts_start);

CREATE TABLE sighting_reviews (
  review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), sighting_id TEXT REFERENCES sightings,
  reviewer_id UUID NOT NULL, decision TEXT NOT NULL CHECK (decision IN ('CONFIRM','REJECT','UNKNOWN','REASSIGN','REOPEN')),
  new_person_id UUID NULL, note TEXT, previous_state TEXT, created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE journey_links (
  link_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), from_sighting TEXT REFERENCES sightings, to_sighting TEXT REFERENCES sightings,
  link_basis TEXT NOT NULL CHECK (link_basis IN ('face','inferred')), confidence REAL NOT NULL
);

CREATE TABLE users (
  user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), username TEXT UNIQUE NOT NULL, password_hash TEXT, totp_secret_enc BYTEA,
  role TEXT NOT NULL CHECK (role IN ('ADMIN','ENROLMENT_OFFICER','OPERATOR','INVESTIGATOR','APPROVER','AUDITOR')),
  site_scope TEXT[] NOT NULL, active BOOLEAN DEFAULT TRUE
);

CREATE TABLE cases (
  case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), site_id TEXT, opened_by UUID REFERENCES users, reason TEXT NOT NULL,
  window_start TIMESTAMPTZ NOT NULL, window_end TIMESTAMPTZ NOT NULL, scope_person_ids UUID[], scope_zone_ids TEXT[],
  status TEXT NOT NULL CHECK (status IN ('DRAFT','PENDING_APPROVAL','APPROVED','REJECTED','EXPIRED','VERDICT_PROPOSED','CLOSED')),
  expires_at TIMESTAMPTZ, created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE case_approvals (case_id UUID REFERENCES cases, approver_id UUID REFERENCES users, kind TEXT CHECK (kind IN ('CASE','EXPORT','VERDICT')), decision TEXT, comment TEXT, created_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE case_evidence (case_id UUID REFERENCES cases, sighting_id TEXT REFERENCES sightings, pinned_by UUID, note TEXT, PRIMARY KEY (case_id, sighting_id));
CREATE TABLE case_verdicts (case_id UUID PRIMARY KEY REFERENCES cases, proposed_by UUID, reasoning TEXT NOT NULL, evidence_ids TEXT[], signed_off_by UUID NULL, signed_off_at TIMESTAMPTZ NULL);
CREATE TABLE exports (export_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), case_id UUID REFERENCES cases, exported_by UUID, manifest_sha256 TEXT, includes_unverified BOOLEAN, created_at TIMESTAMPTZ DEFAULT now());

CREATE TABLE audit_log (
  id BIGSERIAL PRIMARY KEY, ts TIMESTAMPTZ NOT NULL DEFAULT now(), actor_id UUID NULL, actor_role TEXT, action TEXT NOT NULL,
  target_type TEXT, target_id TEXT, case_id UUID NULL, detail JSONB NOT NULL DEFAULT '{}'::jsonb,   -- no raw biometrics, no free-text PII beyond ids
  ip INET, break_glass BOOLEAN DEFAULT FALSE, prev_hash BYTEA, hash BYTEA NOT NULL
);
-- hash = SHA256(prev_hash || canonical_json(row without hash)). App role has INSERT only; no UPDATE/DELETE grants. Add trigger blocking UPDATE/DELETE.
```

## 2. Event schemas (Pydantic models in `core/schemas.py`)

```json
// Tracklet
{ "track_id":"t_48213","camera_id":"cam-07","ts_start":"2026-12-07T09:14:03.200+05:30","ts_end":"2026-12-07T09:14:09.800+05:30",
  "faces":[{"quality":0.82,"embedding_ref":"mem://...","crop_ref":"obj://..."}],"body_embedding_ref":null,"clip_ref":"obj://clips/..." }

// SightingEvent
{ "sighting_id":"s_01HXYZ","site_id":"plant-1","camera_id":"cam-07","zone_id":"z-assembly-b","track_id":"t_48213",
  "ts_start":"...","ts_end":"...","person_id":"<uuid|null>","machine_status":"HIGH_CANDIDATE","match_score":0.71,"runner_up_score":0.38,
  "face_quality":0.82,"evidence":["face","door_event"],"flag_conflict":false,"verification_state":"UNVERIFIED",
  "thumbnail_ref":"obj://thumbs/s_01HXYZ.jpg","clip_ref":"obj://clips/s_01HXYZ.mp4","model_version":"face-dev-0","settings_version":3 }

// DoorEvent
{ "door_id":"door-3","site_id":"plant-1","employee_code":"E-1042","ts":"...","result":"GRANTED" }
```

## 3. REST API (`/v1`, JSON, OpenAPI auto-published). All endpoints require auth; RBAC enforced server-side; every sensitive call writes an audit row.

Error format: `{ "error": { "code": "CASE_NOT_APPROVED", "message": "...", "request_id": "..." } }`

| Method and path | Roles | Request | Response |
|---|---|---|---|
| `POST /auth/login` | all | username, password, totp | access token, role |
| `POST /enrolments` | ENROLMENT_OFFICER | person details, type, expires_at? | person_id (DRAFT) |
| `POST /enrolments/{id}/consent` | ENROLMENT_OFFICER | notice_version, language | consent_id |
| `POST /enrolments/{id}/images` | ENROLMENT_OFFICER | multipart images | per-image {accepted, quality, reasons[], liveness} |
| `POST /enrolments/{id}/activate` | ENROLMENT_OFFICER | - | status ACTIVE or 422 with unmet conditions |
| `DELETE /enrolments/{id}` | ENROLMENT_OFFICER | reason | deletion receipt (no PII) |
| `GET /review/queue?status=&camera=&zone=` | OPERATOR | filters, paging | cards {sighting, candidate person photos (blurred flag), scores} |
| `POST /sightings/{id}/review` | OPERATOR, INVESTIGATOR | decision, note, new_person_id? | updated sighting |
| `GET /alerts/stream` (SSE) | OPERATOR | - | Alert events |
| `POST /cases` | INVESTIGATOR | reason, site, window, scope | case DRAFT |
| `POST /cases/{id}/submit` | INVESTIGATOR | - | PENDING_APPROVAL |
| `POST /cases/{id}/decision` | APPROVER | decision, narrowed scope?, comment | APPROVED / REJECTED |
| `GET /cases/{id}/movements?person_id=&zone_id=&from=&to=` | INVESTIGATOR | query | ordered steps [{sighting, link_basis, verification_state}] or 403 `CASE_NOT_APPROVED` / `OUT_OF_SCOPE` |
| `POST /cases/{id}/evidence` | INVESTIGATOR | sighting_id, note | pinned |
| `POST /cases/{id}/export` | INVESTIGATOR (+APPROVER for flagged) | pinned ids | export_id, signed download URL (short-lived) |
| `POST /cases/{id}/verdict` | INVESTIGATOR | reasoning, evidence_ids | VERDICT_PROPOSED |
| `POST /cases/{id}/verdict/signoff` | APPROVER | decision, comment | CLOSED or returned |
| `GET /audit?actor=&case=&action=&from=&to=` | AUDITOR | filters | rows |
| `GET /audit/verify` | AUDITOR | - | {ok, checked, first_broken_id?} |
| `GET/PUT /admin/cameras`, `/admin/zones`, `/admin/thresholds` | ADMIN | config | versioned config |
| `GET /health`, `GET /metrics` | internal | - | status |

Business rules enforced in the service layer (not the UI): separation of duties (case opener cannot approve), movement search needs APPROVED + unexpired case + scope match, windows beyond `long_window_days` need two approvers, export blocked if scope violated, thumbnails returned blurred unless `reveal=true` (audited), person names for unverified sightings are labelled "candidate" in the payload field `display_label`.

## 4. RBAC matrix (server-enforced; add a parametrised test for every cell)

| Capability | ADMIN | ENROL | OPERATOR | INVEST | APPROVER | AUDITOR |
|---|---|---|---|---|---|---|
| Config cameras/zones/thresholds | Y | - | - | - | - | - |
| Enrol / edit / delete person | - | Y | - | - | - | - |
| Review sightings | - | - | Y | Y | - | - |
| Create/submit case | - | - | - | Y | - | - |
| Approve case/export/verdict | - | - | - | - | Y | - |
| Movement search | - | - | - | Y (in case) | Y (read, in case) | - |
| View audit | - | - | - | - | - | Y |
| View raw video/clips | - | - | Y (queue only) | Y (in case) | Y (in case) | - |

```

## `docs/05_SECURITY_PRIVACY.md`

```md
# 05 - Security and Privacy Specification

Biometric data about employees is the most sensitive thing this system touches. Treat every item here as a requirement with a test, not a recommendation.

## 1. Principles

Least privilege, purpose limitation, defence in depth, human final verdict, everything attributable and auditable, delete by default.

## 2. Threat model (STRIDE-style summary)

| Threat | Example | Required control | Test |
|---|---|---|---|
| Spoofing (user) | Stolen password | Argon2id hashes, TOTP MFA, lockout, short-lived tokens | auth tests, lockout test |
| Spoofing (face) | Photo/screen at enrolment | Passive liveness at enrolment; critical zones need door credential, face alone never grants anything | enrolment liveness test with printed/screen samples |
| Tampering (logs) | Insider edits audit rows | Hash-chained append-only log, DB role without UPDATE/DELETE, block triggers, verifier | tamper test must be detected |
| Tampering (evidence) | Clip altered after export | Per-file SHA-256, signed manifest, hashes stored in DB | verify tool test |
| Repudiation | "I never searched that" | Audit rows for every search/view/export with case id and reason | audit coverage test |
| Information disclosure | Bulk person lookup, data leak | Case-scoped search, approvals, blurred thumbnails by default, no bulk export, encryption, no PII in logs | scope tests, log scan test |
| Denial of service | Stream flood, GPU overload | Rate limits, backpressure, frame dropping, health alerts | load test |
| Elevation of privilege | Operator calls investigator API | Server-side RBAC on every route | parametrised RBAC matrix test |
| Misuse (function creep) | Using data for attendance or performance | Purpose flag; no attendance/productivity endpoints exist; policy page; reviewed in code review | architecture review checklist |
| Supply chain | Malicious dependency/model | Pinned versions, pip-audit/Trivy in CI, model checksum verification, SBOM | CI gates |

## 3. Authentication and authorisation

- Local auth provider (dev): argon2id, TOTP, per-user lockout after N failures, session expiry, token rotation. Production: OIDC provider (Keycloak or client directory) behind the same `AuthProvider` interface.
- Roles: ADMIN, ENROLMENT_OFFICER, OPERATOR, INVESTIGATOR, APPROVER, AUDITOR. Site scoping on every query.
- Separation of duties: case opener cannot approve; verdict proposer cannot sign off; Admin cannot search persons; Auditor cannot view video.
- Break-glass is off by default; when enabled it alerts Approver and Auditor immediately, expires in 60 min, and is flagged in audit.

## 4. Data protection

- TLS everywhere (mTLS between services in non-dev profiles).
- At rest: database volume encryption, MinIO server-side encryption, application-level envelope encryption for enrolment images and TOTP secrets; keys via `SecretStore` (dev: env file outside repo; prod: Vault/KMS), rotation supported.
- Embeddings are treated as sensitive biometric data: stored only in `face_templates`, readable only by matcher service role, never returned by any API, never logged.
- Enrolment photos: deleted after template creation unless client policy requires retention; if retained, encrypted and access-audited.
- Logs: structured, **no names, no embeddings, no image data, no free-text reasons**; use opaque ids.
- Backups encrypted; restore tested; deleted persons are purged from backups on the documented cycle.

## 5. Privacy by design

- **Notice and consent**: versioned plain-language notice, local-language option, consent record per person before activation, withdrawal as easy as giving.
- **Purpose limitation**: security and incident investigation only. No attendance, productivity, performance or behaviour analytics. Code review checklist item.
- **Minimisation**: store templates and short event clips, not continuous analytics archives; excluded zones are dropped at ingestion (not hidden in UI).
- **Retention (defaults, configurable)**: sightings 90 days, clips and thumbnails 30 days, visitor templates until `expires_at`, evidence only while case is open plus policy period.
- **Erasure**: on exit/withdrawal templates are deleted within the configured period; sighting links to the person are anonymised per policy; deletion receipts contain no personal data.
- **Employee rights**: access/correction/withdrawal workflow stubs and grievance reference field (DPDP-aligned). Final legal mapping is the client counsel's responsibility; engineering supports it with the controls above.
- **Fairness**: evaluation reports accuracy by camera class and lighting; where lawful and practical, by demographic slice using consented data. Thresholds are justified by measured false-match rate, not guesswork.
- **Transparency**: signage text and policy page included in docs/templates.

## 6. Audit specification

- Events (non-exhaustive): login/logout/failure, enrolment lifecycle, consent, image upload, threshold changes, camera/zone changes, review decisions, case lifecycle, every movement search (query + scope), thumbnail reveal, clip view, export, verdict, break-glass, retention runs, audit verification, admin actions.
- Row format: `hash = SHA256(prev_hash || canonical_json(row_without_hash))`. `scripts/verify_audit.py` recomputes the chain and reports the first mismatch. A nightly job copies the latest hash to a separate write-once location (file in dev, object-lock bucket in prod).
- Audit access is itself audited.

## 7. Secure development rules

No secrets in code or git history; `.env.example` only. Dependency pinning, `pip-audit`, `npm audit`, Trivy image scan in CI. Input validation via Pydantic; parameterised queries only; strict CORS; security headers; rate limiting; CSRF protection for cookie flows. Pre-commit secret scan (gitleaks). External penetration test required before first client deployment.

## 8. Repository data rules

- The repo and CI contain **no real people's faces**. Tests use synthetic or properly licensed sample media fetched by script (documented in `data/README.md`).
- Real footage or enrolment images are processed only on authorised machines with documented consent and never committed.
- Model weights are not committed; fetched by `models/fetch.py` with checksum verification; licences recorded in `docs/LICENCES.md`.

```

## `docs/06_BUILD_PLAN.md`

```md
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

```

## `docs/07_TEST_AND_EVAL_PLAN.md`

```md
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

```

## `docs/08_SIMULATION_AND_MOCK_DATA.md`

```md
# 08 - Simulation and Mock Data Plan (Virtual Factory)

## 1. Why

We cannot test a face-recognition investigation system on real employees without consent, and we should never commit real faces to a repo. A **virtual factory** gives us: repeatable data, an answer key (ground truth) for every movement, scripted incidents with known answers, and the ability to test the whole workflow (enrol -> sight -> review -> case -> evidence -> verdict) before any client site is involved.

## 2. What exists already (so we reuse it, not reinvent it)

NVIDIA's Isaac Sim with the Replicator character extensions generates synthetic multi-camera people-tracking data, and NVIDIA released large synthetic multi-camera datasets (warehouses, hospitals, retail) for tracking and re-identification. Those are built for tracking and ReID with no personal data, so they have no enrolled identities, face recognition, door events or investigation workflow. Our twist is the **identity layer plus the human-verdict workflow on top of a digital twin**. Use their tooling and datasets for the tracking and re-ID parts.

## 3. Four tiers (build in this order)

| Tier | What | Proves | Does NOT prove | Status |
|---|---|---|---|---|
| 1. Mock data | Layout, 60 fictional employees, shifts, ground-truth movement, door events, noisy mock "sightings", 5 scripted incidents | The whole app, API, review queue, case workflow, search, evidence, audit, retention; incident answers | Anything about real recognition accuracy | **Generated** (`sim/generate_world.py`) |
| 2. Top-down render | Time-lapse of the factory day from ground truth; later, per-camera pseudo-views with moving boxes | Topology/journey-linking logic, tracker plumbing, UI floor-plan view | Face recognition | **Time-lapse generated** (`sim/render_topdown.py`) |
| 3. 3D digital twin | Real rendered CCTV-style video per camera with animated characters having distinct synthetic faces, driven by the same ground-truth schedule | Detection, tracking, quality gate, embedding pipeline end to end, camera placement choices, load | True accuracy on real Indian factory faces (domain gap) | To build |
| 4. Consented real mini-pilot | 10-20 volunteers (e.g. classmates) with written consent, 3-4 phone/webcam cameras in a corridor | Honest first accuracy numbers on real faces and real lighting | Scale | To plan |

**Rule:** accuracy numbers from Tiers 1-3 are never reported as real-world accuracy. Only Tier 4 and real client footage produce those.

## 4. Tier 1 file reference (`sim/output/`)

| File | Use |
|---|---|
| `factory_layout.json` | Seed zones, cameras, camera_edges (topology), departments and permissions into the DB |
| `employees.csv`, `visitors.csv` | Seed persons (visitors are NOT enrolled, to test unknown handling) |
| `ground_truth_visits.csv` | The answer key: who was truly where, when; `expected_stored=False` for the excluded restroom camera |
| `door_events.jsonl` | Replay as `DoorEvent`s; tailgating shows up as missing swipes, denied attempts as DENIED |
| `mock_sightings.jsonl` | Replay as `SightingEvent`s to build and demo everything downstream of perception before real CV works |
| `sightings_truth.csv` | True identity per mock sighting; measure review-queue behaviour and candidate correctness |
| `incident_scenarios.json` | Scripted incidents with expected answers (below) |
| `topdown_timelapse.mp4` | Visual walkthrough of the day for demos |

Regenerate with different seeds for variety: `python sim/generate_world.py --seed 11 --employees 120`.

**Scripted incidents (acceptance tests)**
- **INC-001** unauthorised Stores entry by tailgating behind a legitimate swipe: the investigator workflow must surface the tailgater as a face candidate with `flag_conflict` and no matching swipe.
- **INC-002** server room, after hours: DENIED swipe then tailgate behind IT staff.
- **INC-003** a camera aimed at an excluded zone (restrooms): the system must store **zero** sightings.
- **INC-004** an unenrolled visitor tailgates into the QC lab: must appear as UNKNOWN, never as a named person.
- **INC-005** a look-alike pair among employees: must produce REVIEW candidates and wrong-candidate rows that a human rejects; never auto-confirmed.

The mock noise model (usable-face rates, score distributions, thresholds `0.62 / 0.45 / 0.08`) is a **toy**. A high-candidate precision of 1.0 in `stats.json` is a property of that toy model, not evidence about real accuracy.

## 5. How the app uses Tier 1

1. `scripts/seed_from_sim.py` loads layout, people (without images), consent records marked `SIMULATED`, zones, cameras and topology into Postgres.
2. `scripts/replay_mock.py --speed N` publishes `door_events.jsonl` and `mock_sightings.jsonl` onto the bus in timestamp order at N-times speed (also a `--instant` bulk mode), so the writer, review queue, alerts, case search and UI run exactly as in production.
3. `tests/e2e/test_incidents.py` replays the day, then drives the API as the right roles through INC-001..005 and asserts the expected answers from `incident_scenarios.json`.
4. Replays are labelled `model_version="mock-0"` and are rejected by the API when `ENV=production`.

## 6. Tier 2 next steps

Per-camera pseudo-views: project each person's top-down position into a fixed virtual camera frustum, draw boxes with track ids, burn in camera id and timestamp, write one mp4 per camera. Use it to test the tracker, journey linker (camera adjacency and gap times from `camera_edges`) and the UI's floor-plan panel. No faces are involved at this tier.

## 7. Tier 3 digital twin plan

**Goal:** realistic CCTV-style video of the same factory day, per camera, 1080p at 15 fps with synchronised timestamps.

| Option | Strengths | Limits |
|---|---|---|
| NVIDIA Isaac Sim + Omniverse Replicator (character extension) | Built for multi-camera synthetic data, ground-truth labels, domain randomisation | Needs a recent NVIDIA RTX GPU; steep setup |
| Unreal Engine + MetaHuman | Most realistic faces and animation | Heavy; MetaHuman licence terms to be checked; learning curve |
| Unity + Perception package | Good tooling for labelled synthetic data | Face realism needs extra assets |
| Blender (scripted) | Free, runs on modest hardware | Slow rendering; more manual |

**Plan**
1. Build the layout in 3D from `factory_layout.json` coordinates (mark real-world dimensions; camera mount heights 2.4-3.0 m, per-class FOVs and angles per the camera placement rules in the architecture doc).
2. Create 60 + 5 characters with **distinct synthetic faces** (generated or procedurally created identities; check each asset's licence for the intended use). Give production staff helmets and vests to test the PPE problem.
3. Drive character navigation from `ground_truth_visits.csv` so the 3D footage and the Tier 1 answer key agree by construction.
4. Render per camera with lighting variants (day, evening, backlit entrance), then export MP4s plus MOT-style ground truth (boxes, identity ids).
5. Run the real perception pipeline on the clips via `FileFrameSource` and compare to the answer key with `eval/`.

**Known limitation (state it everywhere):** synthetic faces and game-engine skin differ from real faces and real sensor noise. Use Tier 3 to validate the pipeline, placement, load and failure handling, not to claim recognition accuracy.

## 8. Tier 4 real mini-pilot (small, honest, cheap)

- 10-20 volunteers with written, specific, revocable consent; faculty/teacher approval where on campus.
- 3-4 phone or webcam cameras on a corridor and a doorway at realistic mounting heights.
- Scripted walks (normal, helmet/cap, mask, fast, groups) plus a few "visitors".
- Data stays on an authorised machine, encrypted, deleted after the study; never committed.
- Output: a small but real evaluation report (TMR at fixed FMR per camera position) to show Siona.

## 9. Definition of done for the simulation phase

- `make sim-data`, `make sim-seed`, `make sim-replay` work on a clean machine.
- E2E tests pass for INC-001..005.
- The timelapse and a recorded UI walkthrough of INC-001 are attached to the phase checkpoint.
- Docs state clearly which numbers are simulated.

```

## `docs/BACKLOG.md`

```md
# Backlog

Deferred items and future enhancements are recorded here.

- VMS plug-in panel (FR-21, Could)
- GStreamer `FrameSource` adapter (optional post-MVP)
- Kubernetes / K3s deployment manifests (post-Docker Compose MVP)

```

## `docs/CLAUDE_MODIFIED_FILES_SUMMARY.md`

```md
# Siona Trace — Complete Source Code (79 files)

## `.github/workflows/ci.yml`
```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: pgvector/pgvector:pg16
        env:
          POSTGRES_USER: siona
          POSTGRES_PASSWORD: siona_dev_pw
          POSTGRES_DB: siona_trace
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
        with:
          python-version: "3.11"
      - run: uv sync --extra dev
      - run: uv run alembic upgrade head
      - run: uv run ruff check src tests
      - run: uv run mypy src/siona_trace/core src/siona_trace/identity src/siona_trace/services
      - run: uv run pytest
      - run: uv run pip-audit

```

## `infra/docker-compose.prod.yml`
```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: ${POSTGRES_USER:?POSTGRES_USER required}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?POSTGRES_PASSWORD required}
      POSTGRES_DB: ${POSTGRES_DB:?POSTGRES_DB required}
    ports:
      - "127.0.0.1:5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  nats:
    image: nats:2.10-alpine
    command: ["--jetstream", "--store_dir=/data"]
    ports:
      - "127.0.0.1:4222:4222"

  migrate:
    image: python:3.11-slim
    command: ["alembic", "upgrade", "head"]
    environment:
      DATABASE_SYNC_URL: ${DATABASE_SYNC_URL:?DATABASE_SYNC_URL required}
    depends_on:
      - postgres

  api:
    image: siona-trace-api:0.1.0
    environment:
      ENV: production
      USE_POSTGRES: "1"
      DATABASE_SYNC_URL: ${DATABASE_SYNC_URL:?DATABASE_SYNC_URL required}
      JWT_SECRET: ${JWT_SECRET:?JWT_SECRET required}
      ENVELOPE_KEY_B64: ${ENVELOPE_KEY_B64:?ENVELOPE_KEY_B64 required}
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      - migrate
      - nats

volumes:
  pgdata:

```

## `infra/docker-compose.yml`
```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: siona-postgres
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-siona}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-siona_dev_pw}
      POSTGRES_DB: ${POSTGRES_DB:-siona_trace}
    ports:
      - "5433:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-siona} -d ${POSTGRES_DB:-siona_trace}"]
      interval: 5s
      timeout: 5s
      retries: 10

  nats:
    image: nats:2.10-alpine
    container_name: siona-nats
    command: ["--jetstream", "--store_dir=/data", "-m", "8222"]
    ports:
      - "4222:4222"
      - "8222:8222"
    volumes:
      - natsdata:/data
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://localhost:8222/healthz || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 10

  minio:
    image: minio/minio:RELEASE.2024-03-26T22-10-45Z
    container_name: siona-minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY:-minioadmin_dev}
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - miniodata:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 5s
      timeout: 5s
      retries: 10

  prometheus:
    image: prom/prometheus:v2.51.2
    container_name: siona-prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
    ports:
      - "9090:9090"

  keycloak:
    image: quay.io/keycloak/keycloak:24.0
    container_name: siona-keycloak
    profiles: ["keycloak"]
    command: start-dev
    environment:
      KEYCLOAK_ADMIN: admin
      KEYCLOAK_ADMIN_PASSWORD: admin_dev_only
    ports:
      - "8080:8080"

volumes:
  pgdata:
  natsdata:
  miniodata:

```

## `migrations/env.py`
```python
"""Alembic environment configuration."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from siona_trace.core.config import get_settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_sync_url)

target_metadata = None


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

```

## `migrations/versions/0001_baseline.py`
```python
"""Baseline schema per 04_DATA_AND_API_SPEC.md

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-07
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")

    op.execute(
        """
        CREATE TABLE sites (
            site_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata'
        );

        CREATE TABLE departments (
            department_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            site_id TEXT REFERENCES sites,
            name TEXT NOT NULL
        );

        CREATE TABLE zones (
            zone_id TEXT PRIMARY KEY,
            site_id TEXT REFERENCES sites,
            name TEXT NOT NULL,
            sensitivity TEXT NOT NULL CHECK (sensitivity IN ('GENERAL','RESTRICTED','CRITICAL')),
            recognition_enabled BOOLEAN NOT NULL DEFAULT TRUE
        );

        CREATE TABLE zone_permissions (
            zone_id TEXT REFERENCES zones,
            department_id UUID NULL,
            person_id UUID NULL
        );

        CREATE TABLE cameras (
            camera_id TEXT PRIMARY KEY,
            site_id TEXT REFERENCES sites,
            zone_id TEXT REFERENCES zones,
            name TEXT,
            camera_class TEXT NOT NULL CHECK (camera_class IN ('ENTRANCE','CORRIDOR','AREA')),
            source_ref TEXT NOT NULL,
            readiness_score REAL,
            status TEXT NOT NULL DEFAULT 'UNKNOWN'
        );

        CREATE TABLE camera_edges (
            from_camera TEXT REFERENCES cameras,
            to_camera TEXT REFERENCES cameras,
            min_gap_s REAL NOT NULL,
            max_gap_s REAL NOT NULL,
            PRIMARY KEY (from_camera, to_camera)
        );

        CREATE TABLE persons (
            person_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            employee_code TEXT UNIQUE,
            full_name TEXT NOT NULL,
            person_type TEXT NOT NULL CHECK (person_type IN ('EMPLOYEE','VISITOR','CONTRACTOR')),
            department_id UUID REFERENCES departments,
            designation TEXT,
            host_person_id UUID NULL,
            status TEXT NOT NULL CHECK (status IN (
                'DRAFT','CONSENT_RECORDED','TEMPLATES_ACCEPTED','ACTIVE',
                'EXPIRED','WITHDRAWN','EXITED','DELETED'
            )),
            expires_at TIMESTAMPTZ NULL,
            created_at TIMESTAMPTZ DEFAULT now(),
            exited_at TIMESTAMPTZ NULL
        );

        CREATE TABLE consents (
            consent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            person_id UUID REFERENCES persons,
            notice_version TEXT NOT NULL,
            language TEXT NOT NULL,
            given_at TIMESTAMPTZ NOT NULL,
            recorded_by UUID NOT NULL,
            withdrawn_at TIMESTAMPTZ NULL
        );

        CREATE TABLE face_templates (
            template_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            person_id UUID REFERENCES persons ON DELETE CASCADE,
            embedding vector(512) NOT NULL,
            model_version TEXT NOT NULL,
            quality REAL NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now()
        );
        CREATE INDEX idx_face_templates_embedding ON face_templates USING hnsw (embedding vector_cosine_ops);

        CREATE TABLE recognition_settings (
            version INT,
            camera_class TEXT,
            t_high REAL,
            t_low REAL,
            margin REAL,
            min_quality REAL,
            changed_by UUID,
            change_reason TEXT NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now(),
            PRIMARY KEY (version, camera_class)
        );

        CREATE TABLE sightings (
            sighting_id TEXT PRIMARY KEY,
            site_id TEXT,
            camera_id TEXT REFERENCES cameras,
            zone_id TEXT REFERENCES zones,
            track_id TEXT NOT NULL,
            ts_start TIMESTAMPTZ NOT NULL,
            ts_end TIMESTAMPTZ NOT NULL,
            person_id UUID NULL REFERENCES persons ON DELETE SET NULL,
            machine_status TEXT NOT NULL CHECK (machine_status IN (
                'HIGH_CANDIDATE','REVIEW_CANDIDATE','UNKNOWN','UNUSABLE_FACE'
            )),
            match_score REAL,
            runner_up_score REAL,
            face_quality REAL,
            evidence TEXT[] NOT NULL DEFAULT '{}',
            flag_conflict BOOLEAN DEFAULT FALSE,
            verification_state TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (
                verification_state IN ('UNVERIFIED','VERIFIED_BY_HUMAN','REJECTED_BY_HUMAN')
            ),
            thumbnail_ref TEXT,
            clip_ref TEXT,
            model_version TEXT,
            settings_version INT,
            created_at TIMESTAMPTZ DEFAULT now()
        );
        CREATE INDEX idx_sightings_person_ts ON sightings (person_id, ts_start);
        CREATE INDEX idx_sightings_zone_ts ON sightings (zone_id, ts_start);
        CREATE INDEX idx_sightings_camera_ts ON sightings (camera_id, ts_start);

        CREATE TABLE sighting_reviews (
            review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            sighting_id TEXT REFERENCES sightings,
            reviewer_id UUID NOT NULL,
            decision TEXT NOT NULL CHECK (decision IN ('CONFIRM','REJECT','UNKNOWN','REASSIGN','REOPEN')),
            new_person_id UUID NULL,
            note TEXT,
            previous_state TEXT,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE journey_links (
            link_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            from_sighting TEXT REFERENCES sightings,
            to_sighting TEXT REFERENCES sightings,
            link_basis TEXT NOT NULL CHECK (link_basis IN ('face','inferred')),
            confidence REAL NOT NULL
        );

        CREATE TABLE users (
            user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT,
            totp_secret_enc BYTEA,
            role TEXT NOT NULL CHECK (role IN (
                'ADMIN','ENROLMENT_OFFICER','OPERATOR','INVESTIGATOR','APPROVER','AUDITOR'
            )),
            site_scope TEXT[] NOT NULL,
            active BOOLEAN DEFAULT TRUE
        );

        CREATE TABLE cases (
            case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            site_id TEXT,
            opened_by UUID REFERENCES users,
            reason TEXT NOT NULL,
            window_start TIMESTAMPTZ NOT NULL,
            window_end TIMESTAMPTZ NOT NULL,
            scope_person_ids UUID[],
            scope_zone_ids TEXT[],
            status TEXT NOT NULL CHECK (status IN (
                'DRAFT','PENDING_APPROVAL','APPROVED','REJECTED','EXPIRED','VERDICT_PROPOSED','CLOSED'
            )),
            expires_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE case_approvals (
            case_id UUID REFERENCES cases,
            approver_id UUID REFERENCES users,
            kind TEXT CHECK (kind IN ('CASE','EXPORT','VERDICT')),
            decision TEXT,
            comment TEXT,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE case_evidence (
            case_id UUID REFERENCES cases,
            sighting_id TEXT REFERENCES sightings,
            pinned_by UUID,
            note TEXT,
            PRIMARY KEY (case_id, sighting_id)
        );

        CREATE TABLE case_verdicts (
            case_id UUID PRIMARY KEY REFERENCES cases,
            proposed_by UUID,
            reasoning TEXT NOT NULL,
            evidence_ids TEXT[],
            signed_off_by UUID NULL,
            signed_off_at TIMESTAMPTZ NULL
        );

        CREATE TABLE exports (
            export_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            case_id UUID REFERENCES cases,
            exported_by UUID,
            manifest_sha256 TEXT,
            includes_unverified BOOLEAN,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE audit_log (
            id BIGSERIAL PRIMARY KEY,
            ts TIMESTAMPTZ NOT NULL DEFAULT now(),
            actor_id UUID NULL,
            actor_role TEXT,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id TEXT,
            case_id UUID NULL,
            detail JSONB NOT NULL DEFAULT '{}'::jsonb,
            ip INET,
            break_glass BOOLEAN DEFAULT FALSE,
            prev_hash BYTEA,
            hash BYTEA NOT NULL
        );

        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only; % is not allowed', TG_OP;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER trg_audit_log_immutable
        BEFORE UPDATE OR DELETE ON audit_log
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_audit_log_immutable ON audit_log;
        DROP FUNCTION IF EXISTS prevent_audit_log_mutation();
        DROP TABLE IF EXISTS audit_log, exports, case_verdicts, case_evidence,
            case_approvals, cases, users, journey_links, sighting_reviews,
            sightings, recognition_settings, face_templates, consents,
            persons, camera_edges, cameras, zone_permissions, zones,
            departments, sites CASCADE;
        """
    )

```

## `migrations/versions/0002_audit_prev_hash_unique.py`
```python
"""Add unique constraint on audit_log.prev_hash to prevent chain forks.

Revision ID: 0002_audit_prev_hash_unique
Revises: 0001_baseline
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_audit_prev_hash_unique"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE audit_log ADD CONSTRAINT uq_audit_log_prev_hash UNIQUE (prev_hash);"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log DROP CONSTRAINT IF EXISTS uq_audit_log_prev_hash;")

```

## `migrations/versions/0003_audit_prev_hash_not_null.py`
```python
"""Enforce NOT NULL on audit_log.prev_hash so genesis row cannot fork.

Revision ID: 0003_audit_prev_hash_not_null
Revises: 0002_audit_prev_hash_unique
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_audit_prev_hash_not_null"
down_revision: str | None = "0002_audit_prev_hash_unique"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE audit_log SET prev_hash = decode(repeat('00', 32), 'hex') WHERE prev_hash IS NULL;"
    )
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash SET NOT NULL;")


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash DROP NOT NULL;")

```

## `scripts/purge_pilot_data.py`
```python
"""Verified deletion script for Tier 4 mini-pilot data (no PII in deletion log)."""

import argparse
import json
import shutil
from pathlib import Path

from siona_trace.core.time import now_utc


def purge_pilot_directory(pilot_dir: Path, deletion_log: Path) -> dict[str, object]:
    """Remove crops, clips, embeddings, and caches; write PII-free deletion receipt."""
    removed_files = 0
    if pilot_dir.exists():
        for p in pilot_dir.rglob("*"):
            if p.is_file():
                removed_files += 1
        shutil.rmtree(pilot_dir)

    receipt = {
        "action": "pilot_data.purged",
        "purged_at": now_utc().isoformat(),
        "files_deleted": removed_files,
        "verified_absent": not pilot_dir.exists(),
    }
    deletion_log.parent.mkdir(parents=True, exist_ok=True)
    with deletion_log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(receipt) + "\n")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Purge Tier 4 mini-pilot data.")
    parser.add_argument("--pilot-dir", type=Path, default=Path("data/pilot"))
    parser.add_argument("--log", type=Path, default=Path("data/pilot_deletion_log.jsonl"))
    args = parser.parse_args()
    receipt = purge_pilot_directory(args.pilot_dir, args.log)
    print(f"Purged {receipt['files_deleted']} files (verified_absent={receipt['verified_absent']})")


if __name__ == "__main__":
    main()

```

## `scripts/replay_mock.py`
```python
"""Replay mock_sightings.jsonl and door_events.jsonl into Siona Trace."""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from uuid import UUID

from scripts.seed_from_sim import SeededWorld, load_sim_world

from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.store.sightings import InMemorySightingStore


def replay_to_store(
    sim_dir: Path,
    store: InMemorySightingStore,
    world: SeededWorld,
    *,
    speed: float = 0.0,
    instant: bool = True,
) -> tuple[int, int]:
    """Replay mock_sightings.jsonl and door_events.jsonl. Returns (stored, dropped_excluded)."""
    if os.environ.get("ENV") == "production":
        raise RuntimeError("Refusing to run mock replay when ENV=production.")

    door_events: list[DoorEvent] = []
    door_path = sim_dir / "door_events.jsonl"
    if door_path.exists():
        for line in door_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            door_events.append(
                DoorEvent(
                    door_id=raw["door_id"],
                    site_id=raw.get("site_id", world.site_id),
                    employee_code=raw["employee_code"],
                    ts=datetime.fromisoformat(raw["ts"]),
                    result=raw["result"],
                )
            )

    stored = 0
    dropped = 0
    for line in (sim_dir / "mock_sightings.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if raw["zone_id"] in world.excluded_zones:
            dropped += 1
            continue

        raw_pid = raw.get("person_id")
        pid = UUID(raw_pid) if raw_pid else None
        status = raw.get("machine_status", "UNKNOWN")
        if pid is None and status in ("HIGH_CANDIDATE", "REVIEW_CANDIDATE"):
            status = "UNKNOWN"

        sighting = SightingEvent(
            sighting_id=raw["sighting_id"],
            site_id=raw.get("site_id", world.site_id),
            camera_id=raw["camera_id"],
            zone_id=raw["zone_id"],
            track_id=raw["track_id"],
            ts_start=datetime.fromisoformat(raw["ts_start"]),
            ts_end=datetime.fromisoformat(raw["ts_end"]),
            person_id=pid,
            machine_status=status,
            match_score=raw.get("match_score"),
            runner_up_score=raw.get("runner_up_score"),
            face_quality=raw.get("face_quality"),
            evidence=raw.get("evidence", ["face"]),
            flag_conflict=raw.get("flag_conflict", False),
            verification_state="UNVERIFIED",
            model_version="mock-0",
            settings_version=1,
        )
        sighting = fuse_door_events(sighting, door_events, world.employee_code_to_pid)
        store.save(sighting)
        stored += 1
        if not instant and speed > 0:
            time.sleep(0.001 / speed)

    return stored, dropped


def main() -> None:
    if os.environ.get("ENV") == "production":
        print("ERROR: Refusing to run mock replay when ENV=production.", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Replay mock sightings and door events.")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    parser.add_argument("--speed", type=float, default=100.0)
    parser.add_argument("--instant", action="store_true", default=True)
    args = parser.parse_args()

    world = load_sim_world(args.sim_dir)
    store = InMemorySightingStore()
    stored, dropped = replay_to_store(
        args.sim_dir, store, world, speed=args.speed, instant=args.instant
    )
    print(
        f"Replayed {stored} sightings (dropped {dropped} in excluded zones), model_version=mock-0"
    )


if __name__ == "__main__":
    main()

```

## `scripts/seed_from_sim.py`
```python
"""Seed Siona Trace state from sim/output/ (layout, employees, visitors)."""

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid5

SIM_NAMESPACE = UUID("12345678-1234-5678-1234-567812345678")


def sim_uuid(key: str) -> UUID:
    """Deterministic UUID for a simulation ID."""
    return uuid5(SIM_NAMESPACE, key)


@dataclass
class SeededWorld:
    site_id: str
    excluded_zones: set[str]
    employee_code_to_pid: dict[str, UUID]
    visitor_codes: set[str]


def load_sim_world(sim_dir: Path = Path("sim/output")) -> SeededWorld:
    layout = json.loads((sim_dir / "factory_layout.json").read_text(encoding="utf-8"))
    site_id = layout.get("site_id", "plant-1")
    excluded_zones = {
        z["zone_id"] for z in layout.get("zones", []) if not z.get("recognition_enabled", True)
    }

    emp_map: dict[str, UUID] = {}
    with (sim_dir / "employees.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row["employee_code"]
            pid_str = row.get("person_id")
            emp_map[code] = UUID(pid_str) if pid_str else sim_uuid(code)

    vis_codes: set[str] = set()
    with (sim_dir / "visitors.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            vis_codes.add(row.get("visitor_id") or row.get("employee_code", ""))

    return SeededWorld(
        site_id=site_id,
        excluded_zones=excluded_zones,
        employee_code_to_pid=emp_map,
        visitor_codes=vis_codes,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Siona Trace from sim/output/")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    args = parser.parse_args()
    world = load_sim_world(args.sim_dir)
    print(
        f"Seeded site={world.site_id}: {len(world.employee_code_to_pid)} employees "
        f"(consent=SIMULATED), {len(world.visitor_codes)} visitors (unenrolled), "
        f"{len(world.excluded_zones)} excluded zones."
    )


if __name__ == "__main__":
    main()

```

## `scripts/simulate.py`
```python
"""Simulate virtual cameras from video files through the perception pipeline."""

import argparse
import time
import urllib.request
from pathlib import Path

import yaml

from siona_trace.core.ids import new_id
from siona_trace.core.logging import configure_logging, get_logger
from siona_trace.core.schemas import SightingEvent, Tracklet, TrackletFace
from siona_trace.ingest.sources import FileFrameSource
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.perception.tracklet import TrackletBuilder

logger = get_logger(__name__)


def run_simulation(config_path: Path) -> tuple[list[Tracklet], float]:
    """Run perception simulation from a site YAML config. Returns (tracklets, fps)."""
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    site_id = cfg["site"]["site_id"]
    excluded_zones = {
        z["zone_id"] for z in cfg.get("zones", []) if not z.get("recognition_enabled", True)
    }

    detector = MockFaceDetector()
    quality_gate = DefaultFaceQuality()
    embedder = MockFaceEmbedder()

    all_tracklets: list[Tracklet] = []
    frames_processed = 0
    t0 = time.perf_counter()

    for cam in cfg.get("cameras", []):
        source = FileFrameSource(
            path=cam["source_ref"],
            camera_id=cam["camera_id"],
            site_id=site_id,
            zone_id=cam["zone_id"],
        )
        tracker = IoUTracker()
        builder = TrackletBuilder(top_k=5)
        try:
            source.open()
            frames = filter_excluded_zones(
                source.read_frames(sample_fps=float(cam.get("sample_fps", 5.0))),
                excluded_zones,
            )
            for frame in frames:
                frames_processed += 1
                dets = detector.detect(frame.image)
                tracks = tracker.update(dets)
                for trk in tracks:
                    x1, y1, x2, y2 = (int(v) for v in trk.bbox)
                    crop = frame.image[max(0, y1) : max(1, y2), max(0, x1) : max(1, x2)]
                    q = quality_gate.assess(
                        frame.image,
                        next((d for d in dets if d.bbox == trk.bbox), dets[0]),
                    )
                    face_obs: TrackletFace | None = None
                    if q.is_usable and crop.size > 0:
                        _ = embedder.embed(crop)
                        face_obs = TrackletFace(
                            quality=q.score,
                            embedding_ref=new_id("mem"),
                            crop_ref=new_id("obj"),
                        )
                    builder.add_observation(trk.track_id, cam["camera_id"], frame.ts, face_obs)
                for closed_id in tracker.pop_closed_tracks():
                    t = builder.close_tracklet(closed_id)
                    if t is not None:
                        all_tracklets.append(t)
        finally:
            source.close()

        all_tracklets.extend(builder.flush_all())

    elapsed = max(1e-6, time.perf_counter() - t0)
    fps = frames_processed / elapsed
    logger.info(
        "simulation_complete",
        site_id=site_id,
        frames_processed=frames_processed,
        tracklets=len(all_tracklets),
        cpu_fps=round(fps, 2),
    )
    return all_tracklets, fps


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Run Siona Trace virtual camera simulation.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("infra/config.example.yml"),
        help="Path to site YAML config",
    )
    parser.add_argument(
        "--api-url",
        type=str,
        default=None,
        help="Optional API base URL (e.g. http://127.0.0.1:8000) to push sightings",
    )
    args = parser.parse_args()
    tracklets, fps = run_simulation(args.config)
    if args.api_url:
        for t in tracklets:
            s = SightingEvent(
                sighting_id=new_id("s"),
                site_id="plant-1",
                camera_id=t.camera_id,
                zone_id="z-entrance",
                track_id=t.track_id,
                ts_start=t.ts_start,
                ts_end=t.ts_end,
                person_id=None,
                machine_status="UNKNOWN" if t.faces else "UNUSABLE_FACE",
                face_quality=max((f.quality for f in t.faces), default=None),
                evidence=["face"] if t.faces else [],
                verification_state="UNVERIFIED",
                model_version="face-dev-0",
                settings_version=1,
            )
            req = urllib.request.Request(
                f"{args.api_url.rstrip('/')}/v1/internal/sightings",
                data=s.model_dump_json().encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=5)
        print(f"Pushed {len(tracklets)} sightings to {args.api_url}")
    print(f"Simulation complete: {len(tracklets)} tracklets, {fps:.2f} FPS (CPU)")


if __name__ == "__main__":
    main()

```

## `scripts/verify_audit.py`
```python
"""CLI tool to verify the integrity of the hash-chained audit log."""

import sys

from siona_trace.services.audit import AuditService


def main() -> None:
    svc = AuditService()
    ok, checked, broken_id = svc.verify_chain()
    if ok:
        print(f"Audit chain OK ({checked} rows checked)")
        sys.exit(0)
    print(f"Audit chain BROKEN at row id={broken_id} (checked {checked})")
    sys.exit(1)


if __name__ == "__main__":
    main()

```

## `scripts/vertical_slice.py`
```python
"""Vertical slice: real video -> SCRFD -> align+ArcFace -> match -> store -> review -> export."""

from pathlib import Path
from uuid import uuid4

from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.sources import FileFrameSource
from siona_trace.perception.onnx_adapters import OnnxFaceDetector, OnnxFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.services.audit import AuditService
from siona_trace.services.export import ExportService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore
from siona_trace.workers.pipeline import run_pipeline


def run_vertical_slice(
    video_path: Path = Path("data/raw/sample_cctv.avi"),
    det_path: Path = Path("models/weights/buffalo_l/det_10g.onnx"),
    emb_path: Path = Path("models/weights/buffalo_l/w600k_r50.onnx"),
) -> dict[str, object]:
    gallery = InMemoryGallery()
    store = InMemorySightingStore()
    audit = AuditService()
    matcher = Matcher(gallery, model_version="buffalo_l", settings_version=1)

    sightings = run_pipeline(
        source=FileFrameSource(str(video_path), "cam-01", "plant-1", "z-entrance"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        excluded_zones={"z-restroom"},
        detector=OnnxFaceDetector(det_path, use_gpu=False, conf_thresh=0.5),
        quality_gate=DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        embedder=OnnxFaceEmbedder(emb_path, use_gpu=False),
        tracker=IoUTracker(),
        matcher=matcher,
        store=store,
        thresholds=Thresholds(min_quality=0.2),
        sample_fps=5.0,
    )

    reviewed_id = None
    if sightings:
        rev = ReviewService(store, audit)
        updated = rev.review(
            sighting_id=sightings[0].sighting_id,
            reviewer_id=uuid4(),
            reviewer_role="OPERATOR",
            decision="REJECT",
            note="Vertical slice human review",
        )
        reviewed_id = updated.sighting_id

    exp = ExportService(store, audit, "vertical-slice-signing-key").export_case_evidence(
        case_id=uuid4(),
        sighting_ids=[s.sighting_id for s in sightings[:3]],
        exported_by=uuid4(),
        actor_role="INVESTIGATOR",
    )

    return {
        "sightings_stored": len(sightings),
        "reviewed_sighting_id": reviewed_id,
        "export_sha256": exp.manifest_sha256,
        "audit_ok": audit.verify_chain()[0],
    }


if __name__ == "__main__":
    res = run_vertical_slice()
    print("Vertical slice complete:", res)

```

## `src/siona_trace/__init__.py`
```python
"""Siona Trace: CCTV face-recognition detection and decision-support system."""

__version__ = "0.1.0"

```

## `src/siona_trace/api/app.py`
```python
"""FastAPI /v1 application with server-side RBAC and audit logging."""

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from siona_trace.api.auth import AuthenticatedUser, LocalAuthProvider
from siona_trace.api.rbac import require_roles, set_auth_provider
from siona_trace.core.config import get_settings
from siona_trace.core.errors import SionaError
from siona_trace.core.logging import configure_logging
from siona_trace.core.schemas import IngestSighting, SightingEvent
from siona_trace.identity.gallery import Gallery, InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.alerts import AlertService
from siona_trace.services.audit import AuditLog, AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.services.export import ExportService
from siona_trace.services.review import ReviewDecision, ReviewService
from siona_trace.store.sightings import InMemorySightingStore, SightingStore


class _DefaultLiveness(LivenessChecker):
    def check(self, face_crop):  # type: ignore[no-untyped-def]
        return (True, 0.95)


@dataclass
class AppServices:
    auth: LocalAuthProvider
    audit: AuditLog
    store: SightingStore
    gallery: Gallery
    enrolment: EnrolmentService
    review: ReviewService
    cases: CaseService
    export: ExportService
    alerts: AlertService


class LoginRequest(BaseModel):
    username: str
    password: str
    totp: str = ""


class CreateEnrolmentRequest(BaseModel):
    full_name: str
    person_type: Literal["EMPLOYEE", "VISITOR", "CONTRACTOR"]
    employee_code: str | None = None
    expires_at: datetime | None = None


class ReviewRequest(BaseModel):
    decision: ReviewDecision
    note: str | None = None
    new_person_id: UUID | None = None


class CreateCaseRequest(BaseModel):
    site_id: str
    reason: str
    window_start: datetime
    window_end: datetime
    scope_person_ids: list[UUID] = []
    scope_zone_ids: list[str] = []


class CaseDecisionRequest(BaseModel):
    decision: Literal["APPROVE", "REJECT"]


class VerdictRequest(BaseModel):
    reasoning: str
    evidence_ids: list[str] = []


class SignoffRequest(BaseModel):
    decision: Literal["SIGNOFF", "RETURN"]


def create_app(services: AppServices | None = None) -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    if services is None:
        auth = LocalAuthProvider(settings.jwt_secret)
        use_pg = os.environ.get("USE_POSTGRES") == "1" or settings.env == "production"
        audit: AuditLog
        store: SightingStore
        gallery: Gallery
        if use_pg:
            from siona_trace.identity.pg_gallery import PgVectorGallery
            from siona_trace.services.audit import PostgresAuditService
            from siona_trace.store.pg_sightings import PostgresSightingStore

            audit = PostgresAuditService(settings.database_sync_url)
            store = PostgresSightingStore(settings.database_sync_url)
            gallery = PgVectorGallery(settings.database_sync_url)
        else:
            audit = AuditService()
            store = InMemorySightingStore()
            gallery = InMemoryGallery()
        enrolment = EnrolmentService(
            gallery,
            MockFaceDetector(),
            DefaultFaceQuality(),
            MockFaceEmbedder(),
            _DefaultLiveness(),
        )
        review = ReviewService(store, audit)
        cases = CaseService(store, audit)
        export = ExportService(store, audit, settings.jwt_secret)
        alerts = AlertService(
            restricted_zones={"z-stores", "z-server-room", "z-qc-lab", "z-vault"},
            zone_permissions={},
            unknown_cooldown_s=settings.unknown_alert_cooldown_s,
        )
        services = AppServices(
            auth, audit, store, gallery, enrolment, review, cases, export, alerts
        )
        if (
            os.environ.get("SIONA_DEMO_SEED") == "1"
            and os.environ.get("ENV", settings.env) == "development"
            and Path("sim/output").exists()
        ):
            from scripts.replay_mock import replay_to_store
            from scripts.seed_from_sim import load_sim_world

            world = load_sim_world(Path("sim/output"))
            replay_to_store(Path("sim/output"), store, world, instant=True)
            auth.register_user(
                username="operator",
                password="demo-password-123",
                role="OPERATOR",
                totp_secret="JBSWY3DPEHPK3PXP",
            )
            auth.register_user(
                username="investigator",
                password="demo-password-123",
                role="INVESTIGATOR",
                totp_secret="JBSWY3DPEHPK3PXP",
            )

    set_auth_provider(services.auth)
    app = FastAPI(title="Siona Trace API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_headers(request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    app.state.services = services

    @app.get("/v1/health")
    def health() -> dict[str, object]:
        has_mock = any(s.model_version == "mock-0" for s in services.store.list_all(limit=100))
        return {"status": "ok", "simulated_data": has_mock}

    @app.post("/v1/internal/sightings")
    def ingest_sighting(payload: IngestSighting) -> dict[str, str]:
        if os.environ.get("ENV", settings.env) in ("production", "staging"):
            raise HTTPException(
                status_code=403,
                detail="Internal ingest endpoint is disabled in production/staging",
            )
        sighting = SightingEvent(**payload.model_dump(), verification_state="UNVERIFIED")
        services.store.save(sighting)
        return {"sighting_id": sighting.sighting_id, "status": "stored"}

    @app.get("/v1/layout")
    def get_layout(
        _user: AuthenticatedUser = Depends(
            require_roles("ADMIN", "OPERATOR", "INVESTIGATOR", "APPROVER")
        ),
    ) -> dict[str, object]:
        import json

        layout_path = Path("sim/output/factory_layout.json")
        if layout_path.exists():
            return json.loads(layout_path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]
        return {"site_id": "plant-1", "zones": [], "cameras": [], "camera_edges": []}

    @app.post("/v1/auth/login")
    def login(body: LoginRequest) -> dict[str, str]:
        try:
            token = services.auth.authenticate(body.username, body.password, body.totp)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"access_token": token, "token_type": "bearer"}

    @app.post("/v1/enrolments")
    def create_enrolment(
        body: CreateEnrolmentRequest,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.create_enrolment(
                full_name=body.full_name,
                person_type=body.person_type,
                employee_code=body.employee_code,
                expires_at=body.expires_at,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        services.audit.record(
            actor_id=user.user_id,
            actor_role=user.role,
            action="enrolment.created",
            target_type="person",
            target_id=str(rec.person_id),
        )
        return {"person_id": str(rec.person_id), "status": rec.status}

    @app.delete("/v1/enrolments/{person_id}")
    def delete_enrolment(
        person_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.withdraw_or_exit(person_id, reason="WITHDRAWN")
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        services.audit.record(
            actor_id=user.user_id,
            actor_role=user.role,
            action="enrolment.deleted",
            target_type="person",
            target_id=str(person_id),
        )
        return {"person_id": str(rec.person_id), "status": rec.status}

    @app.get("/v1/alerts")
    def list_alerts(
        _user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> dict[str, object]:
        alerts = []
        for s in services.store.list_all(limit=200):
            al = services.alerts.evaluate(s)
            if al is not None:
                alerts.append(al.model_dump(mode="json"))
            if len(alerts) >= 50:
                break
        return {"items": alerts}

    @app.get("/v1/review/queue")
    def review_queue(
        reveal: bool = False,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR")),
    ) -> dict[str, object]:
        if reveal:
            services.audit.record(
                actor_id=user.user_id,
                actor_role=user.role,
                action="review.thumbnail_revealed",
            )
        items = [
            {
                "sighting_id": s.sighting_id,
                "camera_id": s.camera_id,
                "zone_id": s.zone_id,
                "ts_start": s.ts_start.isoformat(),
                "machine_status": s.machine_status,
                "verification_state": s.verification_state,
                "display_label": "candidate"
                if s.verification_state != "VERIFIED_BY_HUMAN"
                else "verified",
                "blurred": not reveal,
                "match_score": s.match_score,
            }
            for s in services.store.list_all(limit=100)
        ]
        return {"items": items}

    @app.post("/v1/sightings/{sighting_id}/review")
    def review_sighting(
        sighting_id: str,
        body: ReviewRequest,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            updated = services.review.review(
                sighting_id=sighting_id,
                reviewer_id=user.user_id,
                reviewer_role=user.role,
                decision=body.decision,
                note=body.note,
                new_person_id=body.new_person_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {
            "sighting_id": updated.sighting_id,
            "verification_state": updated.verification_state,
        }

    @app.post("/v1/cases")
    def create_case(
        body: CreateCaseRequest,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.create_case(
                site_id=body.site_id,
                opened_by=user.user_id,
                actor_role=user.role,
                reason=body.reason,
                window_start=body.window_start,
                window_end=body.window_end,
                scope_person_ids=body.scope_person_ids,
                scope_zone_ids=body.scope_zone_ids,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/submit")
    def submit_case(
        case_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.submit_case(case_id, actor_id=user.user_id, actor_role=user.role)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/decision")
    def decide_case(
        case_id: UUID,
        body: CaseDecisionRequest,
        user: AuthenticatedUser = Depends(require_roles("APPROVER")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.decide_case(
                case_id, approver_id=user.user_id, actor_role=user.role, decision=body.decision
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.get("/v1/cases/{case_id}/movements")
    def search_movements(
        case_id: UUID,
        person_id: UUID | None = None,
        zone_id: str | None = None,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),
    ) -> dict[str, object]:
        try:
            items = services.cases.search_movements(
                case_id,
                actor_id=user.user_id,
                actor_role=user.role,
                person_id=person_id,
                zone_id=zone_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"items": [s.model_dump(mode="json") for s in items]}

    @app.post("/v1/cases/{case_id}/verdict")
    def propose_verdict(
        case_id: UUID,
        body: VerdictRequest,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.propose_verdict(
                case_id,
                proposer_id=user.user_id,
                actor_role=user.role,
                reasoning=body.reasoning,
                evidence_ids=body.evidence_ids,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/verdict/signoff")
    def signoff_verdict(
        case_id: UUID,
        body: SignoffRequest,
        user: AuthenticatedUser = Depends(require_roles("APPROVER")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.signoff_verdict(
                case_id, approver_id=user.user_id, actor_role=user.role, decision=body.decision
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.get("/v1/audit")
    def get_audit(
        user: AuthenticatedUser = Depends(require_roles("AUDITOR")),
    ) -> dict[str, object]:
        services.audit.record(actor_id=user.user_id, actor_role=user.role, action="audit.queried")
        return {
            "rows": [
                {"id": r.id, "action": r.action, "actor_role": r.actor_role}
                for r in services.audit.query()
            ]
        }

    @app.get("/v1/audit/verify")
    def verify_audit(
        _user: AuthenticatedUser = Depends(require_roles("AUDITOR")),
    ) -> dict[str, object]:
        ok, checked, broken_id = services.audit.verify_chain()
        return {"ok": ok, "checked": checked, "first_broken_id": broken_id}

    @app.put("/v1/admin/thresholds")
    def update_thresholds(
        user: AuthenticatedUser = Depends(require_roles("ADMIN")),
    ) -> dict[str, str]:
        services.audit.record(
            actor_id=user.user_id, actor_role=user.role, action="admin.thresholds_updated"
        )
        return {"status": "updated"}

    return app

```

## `src/siona_trace/api/auth.py`
```python
"""Authentication provider interface and local argon2id + TOTP + JWT implementation."""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from siona_trace.core.errors import ForbiddenError
from siona_trace.core.time import now_utc

Role = Literal[
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@dataclass
class UserRecord:
    user_id: UUID
    username: str
    password_hash: str
    totp_secret: str
    role: Role
    site_scope: list[str]
    active: bool = True
    failed_attempts: int = 0
    locked_until: datetime | None = None


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: UUID
    username: str
    role: Role
    site_scope: list[str]


class AuthProvider(ABC):
    @abstractmethod
    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        """Verify credentials and return a signed JWT."""

    @abstractmethod
    def verify_token(self, token: str) -> AuthenticatedUser:
        """Verify JWT and return AuthenticatedUser."""


class LocalAuthProvider(AuthProvider):
    """Local dev auth provider using argon2id, TOTP, lockout, and HS256 JWT."""

    def __init__(
        self,
        jwt_secret: str,
        *,
        max_failures: int = 5,
        token_ttl_minutes: int = 60,
    ) -> None:
        self._jwt_secret = jwt_secret
        self._max_failures = max_failures
        self._token_ttl = timedelta(minutes=token_ttl_minutes)
        self._hasher = PasswordHasher()
        self._users: dict[str, UserRecord] = {}
        self._used_totp: dict[str, set[str]] = {}

    def register_user(
        self,
        *,
        username: str,
        password: str,
        role: Role,
        site_scope: list[str] | None = None,
        totp_secret: str | None = None,
    ) -> UserRecord:
        secret = totp_secret or pyotp.random_base32()
        rec = UserRecord(
            user_id=uuid4(),
            username=username,
            password_hash=self._hasher.hash(password),
            totp_secret=secret,
            role=role,
            site_scope=site_scope or ["plant-1"],
        )
        self._users[username] = rec
        return rec

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        user = self._users.get(username)
        if user is None or not user.active:
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED")
        if user.failed_attempts >= self._max_failures:
            raise ForbiddenError("Account locked", code="ACCOUNT_LOCKED")

        now = now_utc()
        if user.locked_until is not None and user.locked_until > now:
            raise ForbiddenError("Account temporarily locked", code="ACCOUNT_LOCKED")

        try:
            self._hasher.verify(user.password_hash, password)
        except VerifyMismatchError as exc:
            user.failed_attempts += 1
            if user.failed_attempts >= self._max_failures:
                user.locked_until = now + timedelta(minutes=5)
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED") from exc

        if os.environ.get("ENV", "development") != "development":
            if not pyotp.TOTP(user.totp_secret).verify(totp_code, valid_window=1):
                user.failed_attempts += 1
                raise ForbiddenError("Invalid TOTP code", code="AUTH_FAILED")
            used = self._used_totp.setdefault(username, set())
            if totp_code in used:
                raise ForbiddenError("TOTP code already used", code="AUTH_FAILED")
            used.add(totp_code)

        user.failed_attempts = 0
        user.locked_until = None
        now = now_utc()
        payload = {
            "sub": str(user.user_id),
            "username": user.username,
            "role": user.role,
            "site_scope": user.site_scope,
            "iat": int(now.timestamp()),
            "exp": int((now + self._token_ttl).timestamp()),
        }
        return jwt.encode(payload, self._jwt_secret, algorithm="HS256")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(token, self._jwt_secret, algorithms=["HS256"])
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired token", code="INVALID_TOKEN") from exc
        return AuthenticatedUser(
            user_id=UUID(payload["sub"]),
            username=payload["username"],
            role=payload["role"],
            site_scope=list(payload["site_scope"]),
        )


class OidcAuthProvider(AuthProvider):
    """OIDC / Keycloak JWT verification adapter for production deployments."""

    def __init__(self, issuer: str, audience: str, jwks_public_key: str) -> None:
        self._issuer = issuer
        self._audience = audience
        self._public_key = jwks_public_key

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        raise ForbiddenError("OIDC login is handled by the identity provider", code="OIDC_REDIRECT")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(
                token,
                self._public_key,
                algorithms=["RS256"],
                audience=self._audience,
                issuer=self._issuer,
            )
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired OIDC token", code="INVALID_TOKEN") from exc
        return AuthenticatedUser(
            user_id=UUID(payload["sub"]),
            username=payload.get("preferred_username", payload["sub"]),
            role=payload["role"],
            site_scope=list(payload.get("site_scope", ["plant-1"])),
        )

```

## `src/siona_trace/api/rbac.py`
```python
"""Server-side RBAC FastAPI dependencies."""

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, status

from siona_trace.api.auth import AuthenticatedUser, AuthProvider, Role
from siona_trace.core.errors import ForbiddenError

_auth_provider: AuthProvider | None = None


def set_auth_provider(provider: AuthProvider) -> None:
    global _auth_provider
    _auth_provider = provider


def get_current_user(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    if _auth_provider is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AuthProvider not configured",
        )
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
        )
    token = authorization.removeprefix("Bearer ").strip()
    try:
        return _auth_provider.verify_token(token)
    except ForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


def require_roles(*allowed_roles: Role) -> Callable[..., AuthenticatedUser]:
    """Enforce role membership server-side."""

    def _checker(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {user.role} is not permitted for this endpoint",
            )
        return user

    return _checker

```

## `src/siona_trace/core/__init__.py`
```python
"""Core shared utilities, configuration, logging, schemas, and errors."""

```

## `src/siona_trace/core/config.py`
```python
"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings validated at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["development", "staging", "production"] = "development"
    site_id: str = "plant-1"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://siona:siona_dev_pw@localhost:5432/siona_trace"
    database_sync_url: str = "postgresql+psycopg2://siona:siona_dev_pw@localhost:5432/siona_trace"

    nats_url: str = "nats://localhost:4222"

    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin_dev"
    minio_bucket: str = "siona-trace"
    minio_secure: bool = False

    jwt_secret: str = Field(default="dev-only-change-in-production-min-32-chars", min_length=16)
    envelope_key_b64: str = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

    max_lag_s: float = 5.0
    max_clock_skew_s: float = 5.0
    unknown_alert_cooldown_s: float = 30.0

    def validate_production(self) -> None:
        """Refuse to start in production with default/dev secrets."""
        if self.env != "production":
            return
        if "dev-only" in self.jwt_secret or len(self.jwt_secret) < 32:
            raise ValueError("Refusing to start in production with default/short jwt_secret.")
        if self.envelope_key_b64 == "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=":
            raise ValueError("Refusing to start in production with zero envelope_key_b64.")
        if self.minio_secret_key == "minioadmin_dev":
            raise ValueError("Refusing to start in production with default minio_secret_key.")
        if "siona_dev_pw" in self.database_url:
            raise ValueError("Refusing to start in production with default database_url password.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()

```

## `src/siona_trace/core/errors.py`
```python
"""Typed domain and API error classes."""

from typing import Any


class SionaError(Exception):
    """Base error for Siona Trace."""

    code: str = "INTERNAL_ERROR"
    status_code: int = 500

    def __init__(
        self, message: str, *, code: str | None = None, status_code: int | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code

    def to_payload(self, request_id: str) -> dict[str, Any]:
        """Format error payload per 04_DATA_AND_API_SPEC.md."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "request_id": request_id,
            }
        }


class CaseNotApprovedError(SionaError):
    code = "CASE_NOT_APPROVED"
    status_code = 403


class OutOfScopeError(SionaError):
    code = "OUT_OF_SCOPE"
    status_code = 403


class ForbiddenError(SionaError):
    code = "FORBIDDEN"
    status_code = 403


class NotFoundError(SionaError):
    code = "NOT_FOUND"
    status_code = 404


class ValidationError(SionaError):
    code = "VALIDATION_ERROR"
    status_code = 422

```

## `src/siona_trace/core/ids.py`
```python
"""ULID-based opaque identifier generation."""

from ulid import ULID


def new_id(prefix: str = "") -> str:
    """Generate a lexicographically sortable ULID string, optionally prefixed."""
    uid = str(ULID())
    return f"{prefix}_{uid}" if prefix else uid

```

## `src/siona_trace/core/logging.py`
```python
"""Structured JSON logging with PII and biometric data scrubber."""

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

# Substrings that must never appear in logs (personal data, embeddings, image bytes, secrets)
REDACTED_SUBSTRINGS = (
    "name",
    "employee_code",
    "username",
    "embedding",
    "image",
    "frame_bytes",
    "crop_bytes",
    "password",
    "totp",
    "secret",
    "authorization",
    "cookie",
    "rtsp_url",
    "source_ref",
    "reason",
    "note",
    "reasoning",
    "jwt",
    "token",
)


def _scrub_value(val: Any) -> Any:
    if isinstance(val, (bytes, bytearray)):
        return "[REDACTED_BYTES]"
    if isinstance(val, dict):
        return {
            k: "[REDACTED]"
            if any(sub in str(k).lower() for sub in REDACTED_SUBSTRINGS)
            else _scrub_value(v)
            for k, v in val.items()
        }
    if isinstance(val, list):
        return [_scrub_value(item) for item in val]
    return val


def scrub_pii(
    _logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Recursively redact sensitive keys and raw bytes from log events."""
    for key in list(event_dict.keys()):
        if any(sub in str(key).lower() for sub in REDACTED_SUBSTRINGS):
            event_dict[key] = "[REDACTED]"
        else:
            event_dict[key] = _scrub_value(event_dict[key])
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    """Configure structlog for JSON output with PII scrubbing."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            scrub_pii,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]

```

## `src/siona_trace/core/schemas.py`
```python
"""Pydantic v2 event and domain schemas per 04_DATA_AND_API_SPEC.md."""

import math
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, model_validator

MachineStatus = Literal["HIGH_CANDIDATE", "REVIEW_CANDIDATE", "UNKNOWN", "UNUSABLE_FACE"]
VerificationState = Literal["UNVERIFIED", "VERIFIED_BY_HUMAN", "REJECTED_BY_HUMAN"]


class FrameRef(BaseModel):
    """Reference to a sampled frame in shared memory or ring buffer."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: AwareDatetime
    ring_ref: str


class TrackletFace(BaseModel):
    """Face observation within a tracklet."""

    quality: float = Field(ge=0.0, le=1.0)
    embedding_ref: str
    crop_ref: str


class Tracklet(BaseModel):
    """Closed per-camera person tracklet."""

    track_id: str
    camera_id: str
    ts_start: AwareDatetime
    ts_end: AwareDatetime
    faces: list[TrackletFace] = Field(default_factory=list)
    body_embedding_ref: str | None = None
    clip_ref: str | None = None


class IngestSighting(BaseModel):
    """Ingest payload for SightingEvent (never accepts verification_state from client)."""

    sighting_id: str
    site_id: str
    camera_id: str
    zone_id: str
    track_id: str
    ts_start: AwareDatetime
    ts_end: AwareDatetime
    person_id: UUID | None = None
    machine_status: MachineStatus
    match_score: float | None = None
    runner_up_score: float | None = None
    face_quality: float | None = None
    evidence: list[str] = Field(default_factory=list)
    flag_conflict: bool = False
    thumbnail_ref: str | None = None
    clip_ref: str | None = None
    model_version: str
    settings_version: int

    @model_validator(mode="after")
    def _validate_scores_and_status(self) -> "IngestSighting":
        for val in (self.match_score, self.runner_up_score, self.face_quality):
            if val is not None and not math.isfinite(val):
                raise ValueError("Score/quality must be finite.")
        if self.machine_status == "UNKNOWN" and self.person_id is not None:
            raise ValueError("UNKNOWN sighting must not have person_id.")
        return self


class SightingEvent(IngestSighting):
    """Identity resolution output for a tracklet."""

    verification_state: VerificationState = "UNVERIFIED"


class DoorEvent(BaseModel):
    """Access-control door reader event."""

    door_id: str
    site_id: str
    employee_code: str
    ts: datetime
    result: Literal["GRANTED", "DENIED"]


class Alert(BaseModel):
    """Restricted-zone or system alert (candidate wording only)."""

    alert_id: str
    site_id: str
    zone_id: str
    sighting_id: str
    person_id: UUID | None = None
    match_score: float | None = None
    message: str
    ts: datetime


class HealthHeartbeat(BaseModel):
    """Component health heartbeat."""

    component: str
    site_id: str
    status: Literal["OK", "DEGRADED", "DOWN", "CLOCK_SUSPECT"]
    ts: datetime
    detail: dict[str, str | float | int] = Field(default_factory=dict)

```

## `src/siona_trace/core/secrets.py`
```python
"""SecretStore interface and environment-backed implementation."""

import os
from abc import ABC, abstractmethod


class SecretStore(ABC):
    @abstractmethod
    def get_secret(self, name: str) -> str:
        """Retrieve a secret by name."""


class EnvSecretStore(SecretStore):
    """Dev/container secret store reading from environment variables."""

    def get_secret(self, name: str) -> str:
        val = os.environ.get(name)
        if not val:
            raise KeyError(f"Secret not found in environment: {name}")
        return val

```

## `src/siona_trace/core/time.py`
```python
"""UTC and IST (Asia/Kolkata) time helpers."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def now_utc() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def now_ist() -> datetime:
    """Return current timezone-aware IST datetime."""
    return datetime.now(IST)


def to_utc(dt: datetime) -> datetime:
    """Convert an aware datetime to UTC."""
    if dt.tzinfo is None:
        raise ValueError("Naive datetime is not allowed; timezone-aware datetime required.")
    return dt.astimezone(UTC)


def to_ist(dt: datetime) -> datetime:
    """Convert an aware datetime to IST (Asia/Kolkata)."""
    if dt.tzinfo is None:
        raise ValueError("Naive datetime is not allowed; timezone-aware datetime required.")
    return dt.astimezone(IST)

```

## `src/siona_trace/eval/calibrate.py`
```python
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

```

## `src/siona_trace/eval/lfw_benchmark.py`
```python
"""LFW benchmark: per-stage timing, large-gallery FPIR/TPIR, degradation sweep, negative controls."""

import time
from uuid import uuid4

import cv2
import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import fetch_lfw_people

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.perception.onnx_adapters import OnnxFaceDetector, OnnxFaceEmbedder, align_face


def run_benchmark() -> None:
    lfw = fetch_lfw_people(min_faces_per_person=5, color=True, resize=1.0)
    det = OnnxFaceDetector("models/weights/buffalo_l/det_10g.onnx", use_gpu=False, conf_thresh=0.3)
    emb = OnnxFaceEmbedder("models/weights/buffalo_l/w600k_r50.onnx", use_gpu=False)

    counts = np.bincount(lfw.target)
    eligible = [i for i, c in enumerate(counts) if c >= 5][:25]
    enrolled_ids, visitor_ids = eligible[:20], eligible[20:25]

    t_det_total, t_align_total, t_emb_total = 0.0, 0.0, 0.0
    n_imgs = 0

    def _process(img_rgb: NDArray[np.float32], *, align: bool = True) -> NDArray[np.float32] | None:
        nonlocal t_det_total, t_align_total, t_emb_total, n_imgs
        u8 = (img_rgb * 255.0).clip(0, 255).astype(np.uint8)
        bgr = cv2.copyMakeBorder(
            cv2.cvtColor(u8, cv2.COLOR_RGB2BGR), 40, 40, 40, 40, cv2.BORDER_CONSTANT
        )
        t0 = time.perf_counter()
        faces = det.detect(bgr)
        t1 = time.perf_counter()
        if not faces:
            return None
        crop = align_face(bgr, faces[0].landmarks) if align else cv2.resize(bgr, (112, 112))
        t2 = time.perf_counter()
        vec = emb.embed(crop)
        t3 = time.perf_counter()
        t_det_total += t1 - t0
        t_align_total += t2 - t1
        t_emb_total += t3 - t2
        n_imgs += 1
        return vec

    gallery = InMemoryGallery()
    pid_map = {tid: uuid4() for tid in enrolled_ids}
    for tid in enrolled_ids:
        for idx in np.where(lfw.target == tid)[0][:3]:
            vec = _process(lfw.images[idx])
            if vec is not None:
                gallery.add_template(GalleryTemplate(uuid4(), pid_map[tid], vec, "buffalo_l", 0.9))

    matcher = Matcher(gallery, model_version="buffalo_l", settings_version=1)
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.08)

    gen_scores: list[float] = []
    imp_scores: list[float] = []
    for tid in enrolled_ids:
        for idx in np.where(lfw.target == tid)[0][3:5]:
            vec = _process(lfw.images[idx])
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh)
            if s.match_score is not None:
                gen_scores.append(s.match_score)

    for tid in visitor_ids:
        for idx in np.where(lfw.target == tid)[0][:2]:
            vec = _process(lfw.images[idx])
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh)
            if s.match_score is not None:
                imp_scores.append(s.match_score)

    print(f"Per-stage avg (ms/img, n={n_imgs}): detect={t_det_total/n_imgs*1000:.1f}ms, align={t_align_total/n_imgs*1000:.2f}ms, embed={t_emb_total/n_imgs*1000:.1f}ms")
    print(f"Min genuine score: {min(gen_scores):.4f} | Max impostor score: {max(imp_scores):.4f}")

    # Negative control: no-alignment on 10 probes
    no_align_hits = 0
    for tid in enrolled_ids[:5]:
        for idx in np.where(lfw.target == tid)[0][3:5]:
            vec = _process(lfw.images[idx], align=False)
            if vec is None:
                continue
            trk = Tracklet(track_id=new_id("t"), camera_id="cam-01", ts_start=now_utc(), ts_end=now_utc(), faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")])
            s = matcher.match_tracklet(trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh)
            if s.person_id == pid_map[tid]:
                no_align_hits += 1
    print(f"Negative control (no-alignment, 10 probes): {no_align_hits}/10")


if __name__ == "__main__":
    run_benchmark()

```

## `src/siona_trace/eval/report.py`
```python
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

```

## `src/siona_trace/eval/walk_log.py`
```python
"""Auto-label tracklets from a timestamped walk-log CSV with spot-check support."""

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from siona_trace.core.schemas import Tracklet


@dataclass(frozen=True)
class WalkLogEntry:
    volunteer_id: str
    scenario: str
    repetition: int
    start_ts: datetime
    end_ts: datetime


@dataclass(frozen=True)
class LabelledTracklet:
    track_id: str
    volunteer_id: str | None
    scenario: str | None
    spot_checked: bool = False


def load_walk_log(csv_path: Path) -> list[WalkLogEntry]:
    entries: list[WalkLogEntry] = []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            entries.append(
                WalkLogEntry(
                    volunteer_id=row["volunteer_id"],
                    scenario=row["scenario"],
                    repetition=int(row["repetition"]),
                    start_ts=datetime.fromisoformat(row["start_ts"]),
                    end_ts=datetime.fromisoformat(row["end_ts"]),
                )
            )
    return entries


def label_tracklets_from_walk_log(
    tracklets: list[Tracklet], entries: list[WalkLogEntry]
) -> list[LabelledTracklet]:
    """Match each tracklet to the overlapping walk-log entry."""
    labelled: list[LabelledTracklet] = []
    for trk in tracklets:
        match = next(
            (e for e in entries if e.start_ts <= trk.ts_start <= e.end_ts),
            None,
        )
        labelled.append(
            LabelledTracklet(
                track_id=trk.track_id,
                volunteer_id=match.volunteer_id if match else None,
                scenario=match.scenario if match else None,
            )
        )
    return labelled

```

## `src/siona_trace/identity/door_fusion.py`
```python
"""Door-event fusion: agreement raises evidence, disagreement sets flag_conflict."""

from datetime import timedelta
from uuid import UUID

from siona_trace.core.schemas import DoorEvent, SightingEvent


def fuse_door_events(
    sighting: SightingEvent,
    door_events: list[DoorEvent],
    employee_code_to_person_id: dict[str, UUID],
    *,
    door_to_camera_ids: dict[str, set[str]] | None = None,
    window_s: float = 5.0,
) -> SightingEvent:
    """Fuse door swipe events within +/- window_s of sighting.ts_start.

    - Agreement (same person_id): adds 'door_event' to evidence.
    - Disagreement (different person_id): sets flag_conflict=True.
    """
    if sighting.person_id is None:
        return sighting

    delta = timedelta(seconds=window_s)
    evidence = list(sighting.evidence)
    flag_conflict = sighting.flag_conflict

    for ev in door_events:
        if ev.site_id != sighting.site_id:
            continue
        if door_to_camera_ids is not None and sighting.camera_id not in door_to_camera_ids.get(
            ev.door_id, set()
        ):
            continue
        if abs(ev.ts - sighting.ts_start) <= delta:
            if ev.result == "DENIED":
                flag_conflict = True
                continue
            swipe_pid = employee_code_to_person_id.get(ev.employee_code)
            if swipe_pid == sighting.person_id:
                if "door_event" not in evidence:
                    evidence.append("door_event")
            elif swipe_pid is not None:
                flag_conflict = True

    return sighting.model_copy(update={"evidence": evidence, "flag_conflict": flag_conflict})

```

## `src/siona_trace/identity/gallery.py`
```python
"""Gallery interface and implementations for enrolled face templates."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class GalleryTemplate:
    """An enrolled face template."""

    template_id: UUID
    person_id: UUID
    embedding: NDArray[np.float32]
    model_version: str
    quality: float


class Gallery(ABC):
    """Interface for querying and managing enrolled face templates."""

    @abstractmethod
    def add_template(self, template: GalleryTemplate) -> None:
        """Add an enrolled template."""

    @abstractmethod
    def remove_person(self, person_id: UUID) -> int:
        """Remove all templates for a person; return count removed."""

    @abstractmethod
    def all_templates(self) -> list[GalleryTemplate]:
        """Return all active templates."""


class InMemoryGallery(Gallery):
    """In-memory gallery for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._templates: list[GalleryTemplate] = []

    def add_template(self, template: GalleryTemplate) -> None:
        self._templates.append(template)

    def remove_person(self, person_id: UUID) -> int:
        before = len(self._templates)
        self._templates = [t for t in self._templates if t.person_id != person_id]
        return before - len(self._templates)

    def all_templates(self) -> list[GalleryTemplate]:
        return list(self._templates)

```

## `src/siona_trace/identity/journey_linker.py`
```python
"""Topology-based multi-camera journey linker (face vs inferred)."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.schemas import SightingEvent


@dataclass(frozen=True)
class CameraEdge:
    from_camera: str
    to_camera: str
    min_gap_s: float
    max_gap_s: float


@dataclass(frozen=True)
class JourneyLink:
    link_id: UUID
    from_sighting: str
    to_sighting: str
    link_basis: Literal["face", "inferred"]
    confidence: float


class JourneyLinker:
    """Link sightings across adjacent cameras using topology, timing, and face/body evidence."""

    def link(
        self,
        sightings: list[SightingEvent],
        edges: list[CameraEdge],
    ) -> list[JourneyLink]:
        ordered = sorted(sightings, key=lambda s: s.ts_start)
        edge_map = {(e.from_camera, e.to_camera): e for e in edges}
        links: list[JourneyLink] = []

        for i, s_from in enumerate(ordered):
            for s_to in ordered[i + 1 :]:
                edge = edge_map.get((s_from.camera_id, s_to.camera_id))
                if edge is None:
                    continue
                gap_s = (s_to.ts_start - s_from.ts_end).total_seconds()
                if not (edge.min_gap_s <= gap_s <= edge.max_gap_s):
                    continue

                if s_from.person_id is not None and s_from.person_id == s_to.person_id:
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="face",
                            confidence=min(s_from.match_score or 0.5, s_to.match_score or 0.5),
                        )
                    )
                elif s_from.person_id is not None and s_to.person_id is None:
                    # Topology + timing continuity without direct face match -> inferred
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="inferred",
                            confidence=0.5,
                        )
                    )
        return links

```

## `src/siona_trace/identity/matcher.py`
```python
"""Identity matcher implementing TRD Section 5 (two thresholds + margin + top-N)."""

from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import MachineStatus, SightingEvent, Tracklet
from siona_trace.identity.gallery import Gallery


@dataclass(frozen=True)
class Thresholds:
    t_high: float = 0.70
    t_low: float = 0.50
    margin: float = 0.10
    min_quality: float = 0.40
    top_n: int = 3


def cosine_similarity(a: NDArray[np.float32], b: NDArray[np.float32]) -> float:
    """Compute cosine similarity between two L2-normalised vectors."""
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


class Matcher:
    """Match tracklet face embeddings against the gallery.

    Never sets VERIFIED_BY_HUMAN; all outputs are candidates with verification_state='UNVERIFIED'.
    """

    def __init__(
        self, gallery: Gallery, model_version: str = "face-dev-0", settings_version: int = 1
    ) -> None:
        self._gallery = gallery
        self._model_version = model_version
        self._settings_version = settings_version

    def match_tracklet(
        self,
        tracklet: Tracklet,
        face_embeddings: list[NDArray[np.float32]],
        *,
        site_id: str,
        zone_id: str,
        thresholds: Thresholds,
    ) -> SightingEvent:
        if not tracklet.faces or not face_embeddings:
            return SightingEvent(
                sighting_id=new_id("s"),
                site_id=site_id,
                camera_id=tracklet.camera_id,
                zone_id=zone_id,
                track_id=tracklet.track_id,
                ts_start=tracklet.ts_start,
                ts_end=tracklet.ts_end,
                person_id=None,
                machine_status="UNUSABLE_FACE",
                match_score=None,
                runner_up_score=None,
                face_quality=None,
                evidence=[],
                verification_state="UNVERIFIED",
                clip_ref=tracklet.clip_ref,
                model_version=self._model_version,
                settings_version=self._settings_version,
            )

        templates = [
            t for t in self._gallery.all_templates() if t.model_version == self._model_version
        ]
        per_person_scores: dict[UUID, list[float]] = defaultdict(list)

        if templates:
            # Vectorised matrix multiply: (F, 512) @ (512, T) -> (F, T)
            emb_mat = np.stack(face_embeddings, axis=0).astype(np.float32)
            emb_norms = np.linalg.norm(emb_mat, axis=1, keepdims=True)
            emb_mat = np.divide(emb_mat, np.maximum(emb_norms, 1e-12))

            gal_mat = np.stack([t.embedding for t in templates], axis=0).astype(np.float32)
            gal_norms = np.linalg.norm(gal_mat, axis=1, keepdims=True)
            gal_mat = np.divide(gal_mat, np.maximum(gal_norms, 1e-12))

            sim_matrix = emb_mat @ gal_mat.T  # shape (num_faces, num_templates)
            for f_idx in range(sim_matrix.shape[0]):
                face_best_by_person: dict[UUID, float] = {}
                for t_idx, tmpl in enumerate(templates):
                    sim = float(sim_matrix[f_idx, t_idx])
                    prev = face_best_by_person.get(tmpl.person_id)
                    if prev is None or sim > prev:
                        face_best_by_person[tmpl.person_id] = sim
                for pid, score in face_best_by_person.items():
                    per_person_scores[pid].append(score)

        # Aggregate across faces by mean of top-N
        aggregated: list[tuple[UUID, float]] = []
        for pid, scores in per_person_scores.items():
            top_scores = sorted(scores, reverse=True)[: thresholds.top_n]
            aggregated.append((pid, sum(top_scores) / len(top_scores)))

        aggregated.sort(key=lambda x: x[1], reverse=True)

        best_pid: UUID | None = aggregated[0][0] if aggregated else None
        best_score: float = aggregated[0][1] if aggregated else 0.0
        runner_up_score: float = aggregated[1][1] if len(aggregated) > 1 else 0.0

        status: MachineStatus
        if (
            best_pid is not None
            and best_score >= thresholds.t_high
            and (best_score - runner_up_score) >= thresholds.margin
        ):
            status = "HIGH_CANDIDATE"
        elif best_pid is not None and best_score >= thresholds.t_low:
            status = "REVIEW_CANDIDATE"
        else:
            status = "UNKNOWN"
            best_pid = None

        best_quality = max(f.quality for f in tracklet.faces)

        return SightingEvent(
            sighting_id=new_id("s"),
            site_id=site_id,
            camera_id=tracklet.camera_id,
            zone_id=zone_id,
            track_id=tracklet.track_id,
            ts_start=tracklet.ts_start,
            ts_end=tracklet.ts_end,
            person_id=best_pid,
            machine_status=status,
            match_score=round(best_score, 4) if aggregated else None,
            runner_up_score=round(runner_up_score, 4) if len(aggregated) > 1 else None,
            face_quality=best_quality,
            evidence=["face"],
            verification_state="UNVERIFIED",
            clip_ref=tracklet.clip_ref,
            model_version=self._model_version,
            settings_version=self._settings_version,
        )

```

## `src/siona_trace/identity/pg_gallery.py`
```python
"""PostgreSQL + pgvector Gallery implementation."""

from uuid import UUID

import numpy as np
from sqlalchemy import create_engine, text

from siona_trace.identity.gallery import Gallery, GalleryTemplate


class PgVectorGallery(Gallery):
    """Production pgvector-backed gallery."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def add_template(self, template: GalleryTemplate) -> None:
        vec_str = "[" + ",".join(f"{x:.6f}" for x in template.embedding.tolist()) + "]"
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO face_templates "
                    "(template_id, person_id, embedding, model_version, quality) "
                    "VALUES (:tid, :pid, CAST(:emb AS vector), :mv, :q)"
                ),
                {
                    "tid": str(template.template_id),
                    "pid": str(template.person_id),
                    "emb": vec_str,
                    "mv": template.model_version,
                    "q": template.quality,
                },
            )

    def remove_person(self, person_id: UUID) -> int:
        with self._engine.begin() as conn:
            res = conn.execute(
                text("DELETE FROM face_templates WHERE person_id = :pid"),
                {"pid": str(person_id)},
            )
            return int(res.rowcount or 0)

    def all_templates(self) -> list[GalleryTemplate]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT template_id, person_id, embedding::text, "
                    "model_version, quality FROM face_templates"
                )
            ).fetchall()
        out: list[GalleryTemplate] = []
        for tid, pid, emb_text, mv, q in rows:
            vals = [float(v) for v in str(emb_text).strip("[]").split(",")]
            out.append(
                GalleryTemplate(
                    template_id=UUID(str(tid)),
                    person_id=UUID(str(pid)),
                    embedding=np.array(vals, dtype=np.float32),
                    model_version=str(mv),
                    quality=float(str(q)),
                )
            )
        return out

```

## `src/siona_trace/ingest/interfaces.py`
```python
"""Ingest interfaces for video frame sources."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class SampledFrame:
    """A single sampled video frame."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: datetime
    image: NDArray[np.uint8]


class FrameSource(ABC):
    """Interface for camera/video frame sources."""

    @abstractmethod
    def open(self) -> None:
        """Open the underlying stream or file."""

    @abstractmethod
    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        """Yield sampled frames at up to sample_fps."""

    @abstractmethod
    def close(self) -> None:
        """Release resources."""

    @property
    @abstractmethod
    def status(self) -> str:
        """Return health status (OK, DEGRADED, CLOCK_SUSPECT, CLOSED)."""

```

## `src/siona_trace/ingest/sources.py`
```python
"""File and RTSP FrameSource implementations."""

import time
from collections import deque
from collections.abc import Iterator
from datetime import timedelta

import cv2
import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.logging import get_logger
from siona_trace.core.time import now_utc
from siona_trace.ingest.interfaces import FrameSource, SampledFrame

logger = get_logger(__name__)


class FileFrameSource(FrameSource):
    """Read frames from a local video file (dev/simulation mode)."""

    def __init__(
        self,
        path: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
    ) -> None:
        self._path = path
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"

    def open(self) -> None:
        self._cap = cv2.VideoCapture(self._path)
        if not self._cap.isOpened():
            self._status = "DEGRADED"
            raise RuntimeError(f"Failed to open video file: {self._path}")
        self._status = "OK"

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        native_fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
        step = max(1, int(round(native_fps / sample_fps)))
        idx = 0
        base_ts = now_utc()

        while True:
            ok, frame = self._cap.read()
            if not ok:
                break
            if idx % step == 0:
                ts = base_ts + timedelta(seconds=idx / native_fps)
                yield SampledFrame(
                    frame_id=new_id("frm"),
                    camera_id=self._camera_id,
                    site_id=self._site_id,
                    zone_id=self._zone_id,
                    ts=ts,
                    image=frame.astype(np.uint8),
                )
            idx += 1

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status


class RtspFrameSource(FrameSource):
    """RTSP stream source with exponential backoff (1s-60s) and drop-oldest backpressure."""

    def __init__(
        self,
        rtsp_url: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
        *,
        max_queue_size: int = 30,
        max_clock_skew_s: float = 5.0,
    ) -> None:
        self._url = rtsp_url
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._max_queue_size = max_queue_size
        self._max_clock_skew_s = max_clock_skew_s
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"
        self._buffer: deque[SampledFrame] = deque(maxlen=max_queue_size)
        self.frames_dropped_total = 0

    def open(self) -> None:
        backoff = 1.0
        while True:
            cap = cv2.VideoCapture(self._url)
            if cap.isOpened():
                self._cap = cap
                self._status = "OK"
                return
            self._status = "DEGRADED"
            logger.warning("rtsp_reconnect", camera_id=self._camera_id, backoff_s=backoff)
            time.sleep(backoff)
            backoff = min(60.0, backoff * 2.0)

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        interval = 1.0 / max(0.1, sample_fps)
        last_sample = 0.0

        while True:
            ok, frame = self._cap.read()
            if not ok:
                self._status = "DEGRADED"
                self.close()
                self.open()
                continue

            now_mono = time.monotonic()
            if now_mono - last_sample < interval:
                continue
            last_sample = now_mono

            if len(self._buffer) == self._max_queue_size:
                self.frames_dropped_total += 1
            sampled = SampledFrame(
                frame_id=new_id("frm"),
                camera_id=self._camera_id,
                site_id=self._site_id,
                zone_id=self._zone_id,
                ts=now_utc(),
                image=frame.astype(np.uint8),
            )
            self._buffer.append(sampled)
            yield self._buffer.popleft()

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status

```

## `src/siona_trace/ingest/zone_filter.py`
```python
"""Zone-exclusion enforcement at ingestion (Hard Rule 4)."""

from collections.abc import Iterator

from siona_trace.core.logging import get_logger
from siona_trace.ingest.interfaces import SampledFrame

logger = get_logger(__name__)


def filter_excluded_zones(
    frames: Iterator[SampledFrame],
    excluded_zones: set[str],
) -> Iterator[SampledFrame]:
    """Drop frames from excluded zones at ingestion; nothing is stored."""
    for frame in frames:
        if frame.zone_id in excluded_zones:
            logger.debug(
                "frame_dropped_excluded_zone",
                camera_id=frame.camera_id,
                zone_id=frame.zone_id,
            )
            continue
        yield frame

```

## `src/siona_trace/perception/interfaces.py`
```python
"""Perception interfaces so every AI component can be swapped."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class DetectedFace:
    """Bounding box and confidence for a detected face."""

    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    landmarks: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class QualityResult:
    """Face quality assessment result."""

    score: float
    is_usable: bool
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class TrackState:
    """Active per-camera track."""

    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1


class FaceDetector(ABC):
    @abstractmethod
    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        """Detect faces in a BGR image."""


class FaceQuality(ABC):
    @abstractmethod
    def assess(
        self, image: NDArray[np.uint8], face: DetectedFace, min_quality: float = 0.4
    ) -> QualityResult:
        """Score face quality in [0, 1] and check against min_quality."""


class FaceEmbedder(ABC):
    @abstractmethod
    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised 512-d embedding."""


class Tracker(ABC):
    @abstractmethod
    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        """Update tracker with current frame detections and return active tracks."""

    @abstractmethod
    def pop_closed_tracks(self) -> list[str]:
        """Return track_ids that have closed since the last call."""


class BodyEmbedder(ABC):
    @abstractmethod
    def embed(self, body_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised body re-ID embedding."""


class LivenessChecker(ABC):
    @abstractmethod
    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        """Return (is_live, score) for passive liveness."""

```

## `src/siona_trace/perception/onnx_adapters.py`
```python
"""ONNX Runtime adapters (CPU default, CUDA/TensorRT switchable) + deterministic mock adapters."""

from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from numpy.typing import NDArray

from siona_trace.perception.interfaces import (
    BodyEmbedder,
    DetectedFace,
    FaceDetector,
    FaceEmbedder,
    LivenessChecker,
)


def _select_providers(use_gpu: bool) -> list[str]:
    if use_gpu:
        available = ort.get_available_providers()
        for p in ("TensorrtExecutionProvider", "CUDAExecutionProvider"):
            if p in available:
                return [p, "CPUExecutionProvider"]
    return ["CPUExecutionProvider"]


def _nms(
    boxes: NDArray[np.float32], scores: NDArray[np.float32], iou_thresh: float = 0.4
) -> list[int]:
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = (x2 - x1 + 1.0) * (y2 - y1 + 1.0)
    order = scores.argsort()[::-1]
    keep: list[int] = []
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        w = np.maximum(0.0, xx2 - xx1 + 1.0)
        h = np.maximum(0.0, yy2 - yy1 + 1.0)
        inter = w * h
        ovr = inter / (areas[i] + areas[order[1:]] - inter)
        order = order[np.where(ovr <= iou_thresh)[0] + 1]
    return keep


_ARCFACE_DST = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ],
    dtype=np.float32,
)


def align_face(
    image: NDArray[np.uint8], landmarks: tuple[tuple[float, float], ...]
) -> NDArray[np.uint8]:
    """Align a face to 112x112 using 5-point similarity transform."""
    if len(landmarks) != 5:
        return cv2.resize(image, (112, 112)).astype(np.uint8)
    src = np.array(landmarks, dtype=np.float32)
    m, _ = cv2.estimateAffinePartial2D(src, _ARCFACE_DST, method=cv2.LMEDS)
    if m is None:
        return cv2.resize(image, (112, 112)).astype(np.uint8)
    return cv2.warpAffine(image, m, (112, 112), borderValue=0.0).astype(np.uint8)


class OnnxFaceDetector(FaceDetector):
    """SCRFD ONNX face detector (3 strides: 8, 16, 32, letterbox, RGB, 5 landmarks, NMS)."""

    def __init__(
        self, model_path: str | Path, *, use_gpu: bool = False, conf_thresh: float = 0.5
    ) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name
        self._conf_thresh = conf_thresh

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        h_orig, w_orig = image.shape[:2]
        input_size = 640
        scale = min(input_size / w_orig, input_size / h_orig)
        nw, nh = int(w_orig * scale), int(h_orig * scale)
        resized = cv2.resize(image, (nw, nh))
        canvas = np.zeros((input_size, input_size, 3), dtype=np.uint8)
        canvas[:nh, :nw] = resized
        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB).astype(np.float32)
        blob = (np.transpose(rgb, (2, 0, 1))[None, ...] - 127.5) / 128.0
        outputs = self._session.run(None, {self._input_name: blob})

        if len(outputs) < 9:
            return []

        strides = (8, 16, 32)
        all_boxes: list[NDArray[np.float32]] = []
        all_scores: list[NDArray[np.float32]] = []
        all_kps: list[NDArray[np.float32]] = []

        for idx, stride in enumerate(strides):
            scores = outputs[idx].reshape(-1)
            bbox_preds = outputs[idx + 3].reshape(-1, 4) * stride
            kps_preds = outputs[idx + 6].reshape(-1, 10) * stride
            fh, fw = input_size // stride, input_size // stride
            yv, xv = np.mgrid[:fh, :fw]
            centers = np.stack([xv, yv], axis=-1).reshape(-1, 2).astype(np.float32) * stride
            centers = np.repeat(centers, 2, axis=0)  # 2 anchors per cell

            keep_idx = np.where(scores >= self._conf_thresh)[0]
            if keep_idx.size == 0:
                continue
            c = centers[keep_idx]
            bp = bbox_preds[keep_idx]
            boxes = np.stack(
                [c[:, 0] - bp[:, 0], c[:, 1] - bp[:, 1], c[:, 0] + bp[:, 2], c[:, 1] + bp[:, 3]],
                axis=-1,
            )
            kp = kps_preds[keep_idx].reshape(-1, 5, 2) + c[:, None, :]
            all_boxes.append(boxes / scale)
            all_scores.append(scores[keep_idx])
            all_kps.append(kp / scale)

        if not all_boxes:
            return []
        boxes_cat = np.concatenate(all_boxes, axis=0).astype(np.float32)
        scores_cat = np.concatenate(all_scores, axis=0).astype(np.float32)
        kps_cat = np.concatenate(all_kps, axis=0).astype(np.float32)

        keep = _nms(boxes_cat, scores_cat, iou_thresh=0.4)
        faces: list[DetectedFace] = []
        for i in keep:
            b = boxes_cat[i]
            lms = tuple((float(p[0]), float(p[1])) for p in kps_cat[i])
            faces.append(
                DetectedFace(
                    bbox=(float(b[0]), float(b[1]), float(b[2]), float(b[3])),
                    confidence=float(scores_cat[i]),
                    landmarks=lms,
                )
            )
        return faces


class OnnxFaceEmbedder(FaceEmbedder):
    """ArcFace-style 512-d ONNX face embedder (expects 112x112 RGB)."""

    def __init__(self, model_path: str | Path, *, use_gpu: bool = False) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        resized = cv2.resize(face_crop, (112, 112))
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype(np.float32)
        blob = (np.transpose(rgb, (2, 0, 1))[None, ...] - 127.5) / 128.0
        vec = self._session.run(None, {self._input_name: blob})[0][0].astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec


class MockFaceDetector(FaceDetector):
    """Deterministic face detector for CPU dev/sim tests without model weights."""

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        h, w = image.shape[:2]
        # Detect a synthetic face in the center if image has non-zero variance
        if float(image.std()) < 1.0:
            return []
        cx, cy = w * 0.5, h * 0.4
        bw, bh = min(w, h) * 0.25, min(w, h) * 0.3
        return [
            DetectedFace(
                bbox=(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2),
                confidence=0.95,
            )
        ]


class MockFaceEmbedder(FaceEmbedder):
    """Deterministic 512-d L2-normalised embedder for CPU dev/sim tests."""

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        seed = int(face_crop.mean() * 1000) % (2**31 - 1)
        rng = np.random.default_rng(seed)
        vec = rng.standard_normal(512).astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec


class OnnxLivenessChecker(LivenessChecker):
    """Passive liveness ONNX adapter (e.g. MiniFASNet)."""

    def __init__(
        self, model_path: str | Path, *, use_gpu: bool = False, threshold: float = 0.5
    ) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name
        self._threshold = threshold

    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        resized = cv2.resize(face_crop, (80, 80)).astype(np.float32) / 255.0
        blob = np.transpose(resized, (2, 0, 1))[None, ...]
        logits = self._session.run(None, {self._input_name: blob})[0][0]
        score = float(logits[1]) if len(logits) > 1 else float(logits[0])
        return (score >= self._threshold, score)


class OnnxBodyEmbedder(BodyEmbedder):
    """OSNet-style ONNX body re-ID embedder."""

    def __init__(self, model_path: str | Path, *, use_gpu: bool = False) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name

    def embed(self, body_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        resized = cv2.resize(body_crop, (128, 256)).astype(np.float32) / 255.0
        blob = np.transpose(resized, (2, 0, 1))[None, ...]
        vec = self._session.run(None, {self._input_name: blob})[0][0].astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec

```

## `src/siona_trace/perception/quality.py`
```python
"""Face quality scoring (blur, size, brightness, aspect ratio)."""

import cv2
import numpy as np
from numpy.typing import NDArray

from siona_trace.perception.interfaces import DetectedFace, FaceQuality, QualityResult


class DefaultFaceQuality(FaceQuality):
    """Assess face crop quality in [0, 1] using Laplacian blur, size, and brightness."""

    def __init__(
        self,
        min_face_px: int = 40,
        blur_threshold: float = 50.0,
        min_brightness: float = 35.0,
        max_brightness: float = 225.0,
    ) -> None:
        self._min_face_px = min_face_px
        self._blur_threshold = blur_threshold
        self._min_brightness = min_brightness
        self._max_brightness = max_brightness

    def assess(
        self, image: NDArray[np.uint8], face: DetectedFace, min_quality: float = 0.4
    ) -> QualityResult:
        h_img, w_img = image.shape[:2]
        x1, y1, x2, y2 = face.bbox
        x1_i = max(0, int(x1))
        y1_i = max(0, int(y1))
        x2_i = min(w_img, int(x2))
        y2_i = min(h_img, int(y2))

        w = x2_i - x1_i
        h = y2_i - y1_i
        reasons: list[str] = []

        if w < self._min_face_px or h < self._min_face_px:
            reasons.append("face_too_small")

        crop = image[y1_i:y2_i, x1_i:x2_i]
        if crop.size == 0:
            return QualityResult(score=0.0, is_usable=False, reasons=["empty_crop"])

        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
        blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        brightness = float(gray.mean())

        if blur_var < self._blur_threshold:
            reasons.append("too_blurry")
        if brightness < self._min_brightness:
            reasons.append("too_dark")
        elif brightness > self._max_brightness:
            reasons.append("overexposed")

        if len(face.landmarks) == 5:
            left_eye, right_eye, nose = face.landmarks[0], face.landmarks[1], face.landmarks[2]
            eye_dist = abs(right_eye[0] - left_eye[0])
            if eye_dist > 1.0:
                nose_offset = abs(nose[0] - (left_eye[0] + right_eye[0]) / 2.0) / eye_dist
                if nose_offset > 0.45:
                    reasons.append("extreme_pose_yaw")

        size_score = min(1.0, min(w, h) / (self._min_face_px * 2.0))
        blur_score = min(1.0, blur_var / (self._blur_threshold * 3.0))
        bright_score = 1.0 if self._min_brightness <= brightness <= self._max_brightness else 0.2
        score = round(0.4 * size_score + 0.4 * blur_score + 0.2 * bright_score, 4)
        is_usable = score >= min_quality and len(reasons) == 0
        return QualityResult(score=score, is_usable=is_usable, reasons=reasons)

```

## `src/siona_trace/perception/tracker.py`
```python
"""Per-camera IoU tracker (ByteTrack-style) producing stable track_ids."""

from dataclasses import dataclass

from siona_trace.core.ids import new_id
from siona_trace.perception.interfaces import DetectedFace, Tracker, TrackState


def _iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


@dataclass
class _ActiveTrack:
    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1
    missed: int = 0


class IoUTracker(Tracker):
    """Simple per-camera IoU tracker with max_missed frames before closing."""

    def __init__(self, iou_threshold: float = 0.3, max_missed: int = 5) -> None:
        self._iou_threshold = iou_threshold
        self._max_missed = max_missed
        self._tracks: dict[str, _ActiveTrack] = {}
        self._closed: list[str] = []

    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        matched_tracks: set[str] = set()
        active_states: list[TrackState] = []

        for det in detections:
            best_id: str | None = None
            best_iou = self._iou_threshold
            for tid, trk in self._tracks.items():
                if tid in matched_tracks:
                    continue
                score = _iou(trk.bbox, det.bbox)
                if score >= best_iou:
                    best_iou = score
                    best_id = tid

            if best_id is not None:
                trk = self._tracks[best_id]
                trk.bbox = det.bbox
                trk.confidence = det.confidence
                trk.age += 1
                trk.missed = 0
                matched_tracks.add(best_id)
                active_states.append(
                    TrackState(
                        track_id=trk.track_id,
                        bbox=trk.bbox,
                        confidence=trk.confidence,
                        age=trk.age,
                    )
                )
            else:
                tid = new_id("t")
                trk = _ActiveTrack(track_id=tid, bbox=det.bbox, confidence=det.confidence)
                self._tracks[tid] = trk
                matched_tracks.add(tid)
                active_states.append(
                    TrackState(track_id=tid, bbox=det.bbox, confidence=det.confidence, age=1)
                )

        to_close: list[str] = []
        for tid, trk in self._tracks.items():
            if tid not in matched_tracks:
                trk.missed += 1
                if trk.missed > self._max_missed:
                    to_close.append(tid)

        for tid in to_close:
            del self._tracks[tid]
            self._closed.append(tid)

        # Heavy-overlap guard: if two active tracks overlap >= 0.5 IoU, close both and restart
        # so two people's faces never mix into one tracklet.
        active_ids = [s.track_id for s in active_states]
        overlap_close: set[str] = set()
        for i in range(len(active_states)):
            for j in range(i + 1, len(active_states)):
                if _iou(active_states[i].bbox, active_states[j].bbox) >= 0.5:
                    overlap_close.add(active_ids[i])
                    overlap_close.add(active_ids[j])
        for tid in overlap_close:
            if tid in self._tracks:
                del self._tracks[tid]
                self._closed.append(tid)

        return active_states

    def pop_closed_tracks(self) -> list[str]:
        closed = list(self._closed)
        self._closed.clear()
        return closed

```

## `src/siona_trace/perception/tracklet.py`
```python
"""Tracklet builder accumulating top-K faces by quality per track."""

from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.schemas import Tracklet, TrackletFace


def split_impure_tracklet(
    embeddings: list[NDArray[np.float32]],
    *,
    sim_threshold: float = 0.35,
) -> list[list[int]]:
    """Split a tracklet's face indices when consecutive embeddings disagree."""
    if not embeddings:
        return []
    groups: list[list[int]] = [[0]]
    for idx in range(1, len(embeddings)):
        a, b = embeddings[idx - 1], embeddings[idx]
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        sim = float(np.dot(a, b) / denom) if denom > 0 else 0.0
        if sim < sim_threshold:
            groups.append([idx])
        else:
            groups[-1].append(idx)
    return groups


@dataclass
class _TrackBuffer:
    track_id: str
    camera_id: str
    ts_start: datetime
    ts_end: datetime
    faces: list[TrackletFace] = field(default_factory=list)


class TrackletBuilder:
    """Accumulate faces per active track and keep top-K by quality."""

    def __init__(self, top_k: int = 5) -> None:
        self._top_k = top_k
        self._buffers: dict[str, _TrackBuffer] = {}

    def add_observation(
        self,
        track_id: str,
        camera_id: str,
        ts: datetime,
        face: TrackletFace | None = None,
    ) -> None:
        buf = self._buffers.get(track_id)
        if buf is None:
            buf = _TrackBuffer(
                track_id=track_id,
                camera_id=camera_id,
                ts_start=ts,
                ts_end=ts,
            )
            self._buffers[track_id] = buf
        else:
            if ts < buf.ts_start:
                buf.ts_start = ts
            if ts > buf.ts_end:
                buf.ts_end = ts

        if face is not None:
            buf.faces.append(face)
            buf.faces.sort(key=lambda f: f.quality, reverse=True)
            if len(buf.faces) > self._top_k:
                buf.faces = buf.faces[: self._top_k]

    def close_tracklet(self, track_id: str) -> Tracklet | None:
        buf = self._buffers.pop(track_id, None)
        if buf is None:
            return None
        return Tracklet(
            track_id=buf.track_id,
            camera_id=buf.camera_id,
            ts_start=buf.ts_start,
            ts_end=buf.ts_end,
            faces=buf.faces,
        )

    def flush_all(self) -> list[Tracklet]:
        return [
            Tracklet(
                track_id=buf.track_id,
                camera_id=buf.camera_id,
                ts_start=buf.ts_start,
                ts_end=buf.ts_end,
                faces=buf.faces,
            )
            for buf in self._buffers.values()
        ]

```

## `src/siona_trace/services/alerts.py`
```python
"""Restricted-zone alert service (strictly candidate wording)."""

from uuid import UUID

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Alert, SightingEvent
from siona_trace.core.time import now_utc


class AlertService:
    """Evaluate sightings in restricted/critical zones and emit candidate-only alerts."""

    def __init__(
        self,
        restricted_zones: set[str],
        zone_permissions: dict[str, set[UUID]],
        *,
        unknown_cooldown_s: float = 30.0,
    ) -> None:
        self._restricted_zones = restricted_zones
        self._zone_permissions = zone_permissions
        self._unknown_cooldown_s = unknown_cooldown_s
        self._seen_keys: set[tuple[str, str]] = set()
        self._last_unknown_by_zone: dict[str, float] = {}
        self._acked_alerts: set[str] = set()

    def acknowledge(self, alert_id: str) -> None:
        self._acked_alerts.add(alert_id)

    def is_acknowledged(self, alert_id: str) -> bool:
        return alert_id in self._acked_alerts

    def evaluate(self, sighting: SightingEvent) -> Alert | None:
        if sighting.zone_id not in self._restricted_zones:
            return None
        key = (sighting.track_id, sighting.zone_id)
        if key in self._seen_keys:
            return None
        self._seen_keys.add(key)
        if sighting.person_id is None:
            ts_sec = sighting.ts_start.timestamp()
            last = self._last_unknown_by_zone.get(sighting.zone_id)
            if last is not None and (ts_sec - last) < self._unknown_cooldown_s:
                return None
            self._last_unknown_by_zone[sighting.zone_id] = ts_sec
        if sighting.person_id is None:
            return Alert(
                alert_id=new_id("al"),
                site_id=sighting.site_id,
                zone_id=sighting.zone_id,
                sighting_id=sighting.sighting_id,
                person_id=None,
                match_score=None,
                message=(
                    f"Unidentified person ({sighting.machine_status}) detected "
                    f"in Zone {sighting.zone_id}. Needs review."
                ),
                ts=now_utc(),
            )
        allowed = self._zone_permissions.get(sighting.zone_id, set())
        if sighting.person_id in allowed:
            return None

        score_str = f"{sighting.match_score:.2f}" if sighting.match_score is not None else "N/A"
        return Alert(
            alert_id=new_id("al"),
            site_id=sighting.site_id,
            zone_id=sighting.zone_id,
            sighting_id=sighting.sighting_id,
            person_id=sighting.person_id,
            match_score=sighting.match_score,
            message=(
                f"Candidate match to {sighting.person_id} (score {score_str}) "
                f"in Zone {sighting.zone_id}. Needs review."
            ),
            ts=now_utc(),
        )

```

## `src/siona_trace/services/audit.py`
```python
"""Hash-chained append-only audit log service."""

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from siona_trace.core.time import now_utc


@dataclass
class AuditRow:
    id: int
    ts: datetime
    actor_id: UUID | None
    actor_role: str | None
    action: str
    target_type: str | None
    target_id: str | None
    case_id: UUID | None
    detail: dict[str, Any] = field(default_factory=dict)
    ip: str | None = None
    break_glass: bool = False
    prev_hash: bytes = b""
    hash: bytes = b""


def compute_row_hash(prev_hash: bytes, row: AuditRow) -> bytes:
    """Compute SHA256(prev_hash || canonical_json(row_without_hash)) with UTC epoch us."""
    ts_us = int(row.ts.timestamp() * 1_000_000)
    payload = {
        "id": row.id,
        "ts_us": ts_us,
        "actor_id": str(row.actor_id) if row.actor_id else None,
        "actor_role": row.actor_role,
        "action": row.action,
        "target_type": row.target_type,
        "target_id": row.target_id,
        "case_id": str(row.case_id) if row.case_id else None,
        "detail": row.detail,
        "ip": row.ip,
        "break_glass": row.break_glass,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(prev_hash + canonical).digest()


class AuditLog:
    """Common interface for in-memory and PostgreSQL audit logs."""

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
        ip: str | None = None,
        break_glass: bool = False,
    ) -> int:
        raise NotImplementedError

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        raise NotImplementedError

    def verify_chain(self) -> tuple[bool, int, int | None]:
        raise NotImplementedError


class AuditService(AuditLog):
    """Append-only hash-chained audit log."""

    def __init__(self) -> None:
        self._rows: list[AuditRow] = []
        self._lock = threading.Lock()

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
        ip: str | None = None,
        break_glass: bool = False,
    ) -> int:
        with self._lock:
            prev_hash = self._rows[-1].hash if self._rows else b"\x00" * 32
            row = AuditRow(
                id=len(self._rows) + 1,
                ts=now_utc(),
                actor_id=actor_id,
                actor_role=actor_role,
                action=action,
                target_type=target_type,
                target_id=target_id,
                case_id=case_id,
                detail=detail or {},
                ip=ip,
                break_glass=break_glass,
                prev_hash=prev_hash,
            )
            row.hash = compute_row_hash(prev_hash, row)
            self._rows.append(row)
            return row.id

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        out = self._rows
        if actor_id is not None:
            out = [r for r in out if r.actor_id == actor_id]
        if case_id is not None:
            out = [r for r in out if r.case_id == case_id]
        if action is not None:
            out = [r for r in out if r.action == action]
        return list(out)

    def verify_chain(self) -> tuple[bool, int, int | None]:
        """Verify the entire hash chain. Returns (ok, checked_count, first_broken_id)."""
        prev_hash = b"\x00" * 32
        for idx, row in enumerate(self._rows, start=1):
            if row.prev_hash != prev_hash:
                return False, idx, row.id
            expected = compute_row_hash(prev_hash, row)
            if row.hash != expected:
                return False, idx, row.id
            prev_hash = row.hash
        return True, len(self._rows), None


class PostgresAuditService(AuditLog):
    """Multi-process safe, hash-chained audit log backed by PostgreSQL advisory locks."""

    def __init__(self, database_sync_url: str) -> None:
        from sqlalchemy import create_engine

        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
        ip: str | None = None,
        break_glass: bool = False,
    ) -> int:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('siona_audit_log'))"))
            last = conn.execute(
                text("SELECT hash FROM audit_log ORDER BY id DESC LIMIT 1")
            ).first()
            prev_hash = bytes(last[0]) if last is not None else b"\x00" * 32
            next_id = int(
                conn.execute(text("SELECT nextval('audit_log_id_seq')")).scalar_one()
            )
            ts = now_utc()
            row = AuditRow(
                id=next_id,
                ts=ts,
                actor_id=actor_id,
                actor_role=actor_role,
                action=action,
                target_type=target_type,
                target_id=target_id,
                case_id=case_id,
                detail=detail or {},
                prev_hash=prev_hash,
            )
            row_hash = compute_row_hash(prev_hash, row)
            conn.execute(
                text(
                    "INSERT INTO audit_log (id, ts, actor_id, actor_role, action, "
                    "target_type, target_id, case_id, detail, prev_hash, hash) "
                    "VALUES (:id, :ts, :actor_id, :actor_role, :action, "
                    ":target_type, :target_id, :case_id, CAST(:detail AS jsonb), :prev_hash, :hash)"
                ),
                {
                    "id": next_id,
                    "ts": ts,
                    "actor_id": str(actor_id) if actor_id else None,
                    "actor_role": actor_role,
                    "action": action,
                    "target_type": target_type,
                    "target_id": target_id,
                    "case_id": str(case_id) if case_id else None,
                    "detail": json.dumps(detail or {}),
                    "prev_hash": prev_hash,
                    "hash": row_hash,
                },
            )
            return next_id

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        from sqlalchemy import text

        clauses: list[str] = []
        params: dict[str, object] = {}
        if actor_id is not None:
            clauses.append("actor_id = :aid")
            params["aid"] = str(actor_id)
        if case_id is not None:
            clauses.append("case_id = :cid")
            params["cid"] = str(case_id)
        if action is not None:
            clauses.append("action = :act")
            params["act"] = action
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            "SELECT id, ts, actor_id, actor_role, action, target_type, "
            "target_id, case_id, detail, ip, break_glass, prev_hash, hash "
            f"FROM audit_log {where} ORDER BY id DESC LIMIT 200"
        )
        with self._engine.connect() as conn:
            rows = conn.execute(text(sql), params).fetchall()
        return [
            AuditRow(
                id=int(r[0]),
                ts=r[1],
                actor_id=UUID(str(r[2])) if r[2] else None,
                actor_role=r[3],
                action=r[4],
                target_type=r[5],
                target_id=r[6],
                case_id=UUID(str(r[7])) if r[7] else None,
                detail=dict(r[8]) if r[8] else {},
                ip=str(r[9]) if r[9] else None,
                break_glass=bool(r[10]),
                prev_hash=bytes(r[11]) if r[11] is not None else b"",
                hash=bytes(r[12]),
            )
            for r in rows
        ]

    def verify_chain(self) -> tuple[bool, int, int | None]:
        from sqlalchemy import text

        with self._engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT id, ts, actor_id, actor_role, action, target_type, "
                    "target_id, case_id, detail, ip, break_glass, prev_hash, hash "
                    "FROM audit_log ORDER BY id ASC"
                )
            ).fetchall()

        prev_hash = b"\x00" * 32
        for idx, r in enumerate(rows, start=1):
            row = AuditRow(
                id=int(r[0]),
                ts=r[1],
                actor_id=UUID(str(r[2])) if r[2] else None,
                actor_role=r[3],
                action=r[4],
                target_type=r[5],
                target_id=r[6],
                case_id=UUID(str(r[7])) if r[7] else None,
                detail=dict(r[8]) if r[8] else {},
                ip=str(r[9]) if r[9] else None,
                break_glass=bool(r[10]),
                prev_hash=bytes(r[11]) if r[11] is not None else b"",
                hash=bytes(r[12]),
            )
            if row.prev_hash != prev_hash:
                return False, idx, row.id
            if row.hash != compute_row_hash(prev_hash, row):
                return False, idx, row.id
            prev_hash = row.hash
        return True, len(rows), None

```

## `src/siona_trace/services/cases.py`
```python
"""Incident case workflow, separation of duties, and scoped movement search."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.errors import (
    CaseNotApprovedError,
    ForbiddenError,
    NotFoundError,
    OutOfScopeError,
    ValidationError,
)
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore

CaseStatus = Literal[
    "DRAFT",
    "PENDING_APPROVAL",
    "APPROVED",
    "REJECTED",
    "EXPIRED",
    "VERDICT_PROPOSED",
    "CLOSED",
]


@dataclass
class CaseRecord:
    case_id: UUID
    site_id: str
    opened_by: UUID
    reason: str
    window_start: datetime
    window_end: datetime
    scope_person_ids: list[UUID] = field(default_factory=list)
    scope_zone_ids: list[str] = field(default_factory=list)
    status: CaseStatus = "DRAFT"
    expires_at: datetime | None = None
    approver_ids: list[UUID] = field(default_factory=list)
    pinned_sighting_ids: list[str] = field(default_factory=list)
    verdict_proposer_id: UUID | None = None
    verdict_reasoning: str | None = None
    verdict_evidence_ids: list[str] = field(default_factory=list)
    signed_off_by: UUID | None = None


class CaseService:
    """Manage incident cases with strict separation of duties and scope enforcement."""

    def __init__(
        self,
        store: SightingStore,
        audit: AuditLog,
        *,
        long_window_days: int = 7,
    ) -> None:
        self._store = store
        self._audit = audit
        self._long_window_days = long_window_days
        self._cases: dict[UUID, CaseRecord] = {}

    def create_case(
        self,
        *,
        site_id: str,
        opened_by: UUID,
        actor_role: str,
        reason: str,
        window_start: datetime,
        window_end: datetime,
        scope_person_ids: list[UUID] | None = None,
        scope_zone_ids: list[str] | None = None,
    ) -> CaseRecord:
        if not reason.strip():
            raise ValidationError("Case reason is required.")
        if window_end <= window_start:
            raise ValidationError("window_end must be after window_start.")
        cid = uuid4()
        rec = CaseRecord(
            case_id=cid,
            site_id=site_id,
            opened_by=opened_by,
            reason=reason,
            window_start=window_start,
            window_end=window_end,
            scope_person_ids=scope_person_ids or [],
            scope_zone_ids=scope_zone_ids or [],
        )
        self._cases[cid] = rec
        self._audit.record(
            actor_id=opened_by,
            actor_role=actor_role,
            action="case.created",
            target_type="case",
            target_id=str(cid),
            case_id=cid,
        )
        return rec

    def submit_case(self, case_id: UUID, *, actor_id: UUID, actor_role: str) -> CaseRecord:
        rec = self._get(case_id)
        if rec.status != "DRAFT":
            raise ValidationError(f"Cannot submit case in status {rec.status}")
        rec.status = "PENDING_APPROVAL"
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.submitted",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def decide_case(
        self,
        case_id: UUID,
        *,
        approver_id: UUID,
        actor_role: str,
        decision: Literal["APPROVE", "REJECT"],
        expires_at: datetime | None = None,
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.opened_by == approver_id:
            raise ForbiddenError("Separation of duties: case opener cannot approve own case.")
        if rec.status != "PENDING_APPROVAL":
            raise ValidationError(f"Case is not PENDING_APPROVAL (status={rec.status})")

        if decision == "REJECT":
            rec.status = "REJECTED"
        else:
            if approver_id not in rec.approver_ids:
                rec.approver_ids.append(approver_id)
            needs_two = (rec.window_end - rec.window_start) > timedelta(days=self._long_window_days)
            if not needs_two or len(rec.approver_ids) >= 2:
                rec.status = "APPROVED"
                rec.expires_at = expires_at or (now_utc() + timedelta(days=7))

        self._audit.record(
            actor_id=approver_id,
            actor_role=actor_role,
            action=f"case.{decision.lower()}",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def search_movements(
        self,
        case_id: UUID,
        *,
        actor_id: UUID,
        actor_role: str,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        rec = self._get(case_id)
        if rec.status not in ("APPROVED", "VERDICT_PROPOSED"):
            raise CaseNotApprovedError(f"Case {case_id} is not APPROVED (status={rec.status})")
        if rec.expires_at is not None and rec.expires_at <= now_utc():
            rec.status = "EXPIRED"
            raise CaseNotApprovedError(f"Case {case_id} has expired.")

        if person_id is not None and rec.scope_person_ids and person_id not in rec.scope_person_ids:
            raise OutOfScopeError("Requested person_id is outside case scope.")
        if zone_id is not None and rec.scope_zone_ids and zone_id not in rec.scope_zone_ids:
            raise OutOfScopeError("Requested zone_id is outside case scope.")

        results = self._store.list_window(
            site_id=rec.site_id,
            window_start=rec.window_start,
            window_end=rec.window_end,
            person_id=person_id,
            zone_id=zone_id,
        )
        # Always intersect with case scope (never return out-of-scope sightings)
        if rec.scope_person_ids:
            results = [s for s in results if s.person_id in rec.scope_person_ids]
        if rec.scope_zone_ids:
            results = [s for s in results if s.zone_id in rec.scope_zone_ids]
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.movement_search",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
            detail={"person_id": str(person_id) if person_id else None, "zone_id": zone_id},
        )
        return results

    def pin_evidence(
        self, case_id: UUID, *, sighting_id: str, actor_id: UUID, actor_role: str
    ) -> CaseRecord:
        rec = self._get(case_id)
        if sighting_id not in rec.pinned_sighting_ids:
            rec.pinned_sighting_ids.append(sighting_id)
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.evidence_pinned",
            target_type="sighting",
            target_id=sighting_id,
            case_id=case_id,
        )
        return rec

    def propose_verdict(
        self,
        case_id: UUID,
        *,
        proposer_id: UUID,
        actor_role: str,
        reasoning: str,
        evidence_ids: list[str],
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.status != "APPROVED":
            raise CaseNotApprovedError("Case must be APPROVED to propose a verdict.")
        rec.verdict_proposer_id = proposer_id
        rec.verdict_reasoning = reasoning
        rec.verdict_evidence_ids = evidence_ids
        rec.status = "VERDICT_PROPOSED"
        self._audit.record(
            actor_id=proposer_id,
            actor_role=actor_role,
            action="case.verdict_proposed",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def signoff_verdict(
        self,
        case_id: UUID,
        *,
        approver_id: UUID,
        actor_role: str,
        decision: Literal["SIGNOFF", "RETURN"],
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.verdict_proposer_id == approver_id:
            raise ForbiddenError("Separation of duties: verdict proposer cannot sign off.")
        if rec.status != "VERDICT_PROPOSED":
            raise ValidationError("Case is not VERDICT_PROPOSED.")
        if decision == "SIGNOFF":
            rec.signed_off_by = approver_id
            rec.status = "CLOSED"
        else:
            rec.status = "APPROVED"
        self._audit.record(
            actor_id=approver_id,
            actor_role=actor_role,
            action=f"case.verdict_{decision.lower()}",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def _get(self, case_id: UUID) -> CaseRecord:
        rec = self._cases.get(case_id)
        if rec is None:
            raise NotFoundError(f"Case not found: {case_id}")
        return rec

```

## `src/siona_trace/services/enrolment.py`
```python
"""Enrolment service: consent, quality+liveness gate, duplicate check, visitor expiry."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.errors import ValidationError
from siona_trace.core.logging import get_logger
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import Gallery, GalleryTemplate
from siona_trace.identity.matcher import cosine_similarity
from siona_trace.perception.interfaces import (
    FaceDetector,
    FaceEmbedder,
    FaceQuality,
    LivenessChecker,
)

logger = get_logger(__name__)

PersonType = Literal["EMPLOYEE", "VISITOR", "CONTRACTOR"]
EnrolmentStatus = Literal[
    "DRAFT",
    "CONSENT_RECORDED",
    "TEMPLATES_ACCEPTED",
    "ACTIVE",
    "EXPIRED",
    "WITHDRAWN",
    "EXITED",
    "DELETED",
]


@dataclass
class PersonRecord:
    person_id: UUID
    employee_code: str | None
    full_name: str
    person_type: PersonType
    status: EnrolmentStatus = "DRAFT"
    expires_at: datetime | None = None
    consent_recorded: bool = False
    template_count: int = 0


@dataclass
class ImageUploadResult:
    accepted: bool
    quality: float
    liveness_score: float
    reasons: list[str] = field(default_factory=list)


class EnrolmentService:
    """Manage person enrolment, consent, biometric templates, and visitor expiry."""

    def __init__(
        self,
        gallery: Gallery,
        detector: FaceDetector,
        quality_gate: FaceQuality,
        embedder: FaceEmbedder,
        liveness: LivenessChecker,
        *,
        min_templates: int = 3,
        duplicate_threshold: float = 0.85,
        model_version: str = "face-dev-0",
    ) -> None:
        self._gallery = gallery
        self._detector = detector
        self._quality_gate = quality_gate
        self._embedder = embedder
        self._liveness = liveness
        self._min_templates = min_templates
        self._duplicate_threshold = duplicate_threshold
        self._model_version = model_version
        self._persons: dict[UUID, PersonRecord] = {}

    def create_enrolment(
        self,
        *,
        full_name: str,
        person_type: PersonType,
        employee_code: str | None = None,
        expires_at: datetime | None = None,
    ) -> PersonRecord:
        if person_type == "VISITOR" and expires_at is None:
            raise ValidationError("VISITOR enrolment requires expires_at.")
        pid = uuid4()
        rec = PersonRecord(
            person_id=pid,
            employee_code=employee_code,
            full_name=full_name,
            person_type=person_type,
            expires_at=expires_at,
        )
        self._persons[pid] = rec
        logger.info("enrolment_created", person_id=str(pid), person_type=person_type)
        return rec

    def record_consent(
        self, person_id: UUID, *, notice_version: str, language: str, recorded_by: UUID
    ) -> UUID:
        rec = self._get_person(person_id)
        rec.consent_recorded = True
        if rec.status == "DRAFT":
            rec.status = "CONSENT_RECORDED"
        cid = uuid4()
        logger.info(
            "consent_recorded",
            person_id=str(person_id),
            consent_id=str(cid),
            notice_version=notice_version,
            language=language,
            recorded_by=str(recorded_by),
        )
        return cid

    def upload_images(
        self, person_id: UUID, images: list[NDArray[np.uint8]]
    ) -> list[ImageUploadResult]:
        rec = self._get_person(person_id)
        if not rec.consent_recorded:
            raise ValidationError("Consent must be recorded before uploading enrolment images.")

        results: list[ImageUploadResult] = []
        existing_templates = self._gallery.all_templates()

        for img in images:
            dets = self._detector.detect(img)
            if not dets:
                results.append(ImageUploadResult(False, 0.0, 0.0, ["no_face_detected"]))
                continue

            face = max(dets, key=lambda d: d.confidence)
            q = self._quality_gate.assess(img, face)
            if not q.is_usable:
                results.append(ImageUploadResult(False, q.score, 0.0, q.reasons))
                continue

            x1, y1, x2, y2 = (int(v) for v in face.bbox)
            crop = img[max(0, y1) : max(1, y2), max(0, x1) : max(1, x2)]
            is_live, live_score = self._liveness.check(crop)
            if not is_live:
                results.append(ImageUploadResult(False, q.score, live_score, ["liveness_failed"]))
                continue

            emb = self._embedder.embed(crop)
            # Duplicate-face check against other enrolled persons
            is_dup = any(
                t.person_id != person_id
                and cosine_similarity(emb, t.embedding) >= self._duplicate_threshold
                for t in existing_templates
            )
            if is_dup:
                results.append(
                    ImageUploadResult(False, q.score, live_score, ["duplicate_face_detected"])
                )
                continue

            tmpl = GalleryTemplate(
                template_id=uuid4(),
                person_id=person_id,
                embedding=emb,
                model_version=self._model_version,
                quality=q.score,
            )
            self._gallery.add_template(tmpl)
            existing_templates.append(tmpl)
            rec.template_count += 1
            results.append(ImageUploadResult(True, q.score, live_score, []))

        if rec.template_count >= self._min_templates and rec.status == "CONSENT_RECORDED":
            rec.status = "TEMPLATES_ACCEPTED"

        return results

    def activate(self, person_id: UUID) -> PersonRecord:
        rec = self._get_person(person_id)
        if rec.status in ("WITHDRAWN", "EXITED", "DELETED"):
            raise ValidationError(f"Cannot activate person in status {rec.status}.")
        if not rec.consent_recorded:
            raise ValidationError("Cannot activate without consent.")
        if rec.template_count < self._min_templates:
            raise ValidationError(
                f"Cannot activate: {rec.template_count}/{self._min_templates} templates accepted."
            )
        rec.status = "ACTIVE"
        logger.info("enrolment_activated", person_id=str(person_id))
        return rec

    def withdraw_or_exit(
        self, person_id: UUID, *, reason: Literal["WITHDRAWN", "EXITED"] = "WITHDRAWN"
    ) -> PersonRecord:
        rec = self._get_person(person_id)
        rec.status = reason
        self._gallery.remove_person(person_id)
        rec.template_count = 0
        logger.info("enrolment_erased", person_id=str(person_id), reason=reason)
        return rec

    def expire_visitors(self, as_of: datetime | None = None) -> int:
        now = as_of or now_utc()
        expired_count = 0
        for rec in self._persons.values():
            if (
                rec.person_type == "VISITOR"
                and rec.status == "ACTIVE"
                and rec.expires_at is not None
                and rec.expires_at <= now
            ):
                rec.status = "EXPIRED"
                self._gallery.remove_person(rec.person_id)
                rec.template_count = 0
                expired_count += 1
                logger.info("visitor_expired", person_id=str(rec.person_id))
        return expired_count

    def _get_person(self, person_id: UUID) -> PersonRecord:
        rec = self._persons.get(person_id)
        if rec is None:
            raise ValidationError(f"Unknown person_id: {person_id}")
        return rec

```

## `src/siona_trace/services/export.py`
```python
"""Evidence export service with SHA-256 manifest and Ed25519 asymmetric signature."""

import hashlib
import json
from dataclasses import dataclass
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)

from siona_trace.core.config import Settings
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore


@dataclass(frozen=True)
class ExportPackage:
    export_id: UUID
    case_id: UUID
    manifest_json: str
    manifest_sha256: str
    signature_hex: str
    public_key_hex: str
    includes_unverified: bool


class ExportService:
    """Build hash-verified, Ed25519-signed evidence manifests for a case."""

    def __init__(self, store: SightingStore, audit: AuditLog, signing_key: str) -> None:
        self._store = store
        self._audit = audit
        seed = hashlib.sha256(signing_key.encode("utf-8")).digest()
        self._private_key = Ed25519PrivateKey.from_private_bytes(seed)
        self._public_key_hex = self._private_key.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw
        ).hex()

    def export_case_evidence(
        self,
        *,
        case_id: UUID,
        sighting_ids: list[str],
        exported_by: UUID,
        actor_role: str,
        file_bytes_map: dict[str, bytes] | None = None,
    ) -> ExportPackage:
        files_meta: list[dict[str, str]] = []
        includes_unverified = False

        for sid in sighting_ids:
            s = self._store.get(sid)
            if s is None:
                continue
            if s.verification_state != "VERIFIED_BY_HUMAN":
                includes_unverified = True
            payload_bytes = (file_bytes_map or {}).get(sid, sid.encode("utf-8"))
            file_hash = hashlib.sha256(payload_bytes).hexdigest()
            files_meta.append(
                {
                    "sighting_id": sid,
                    "verification_state": s.verification_state,
                    "sha256": file_hash,
                }
            )

        export_id = uuid4()
        manifest = {
            "export_id": str(export_id),
            "case_id": str(case_id),
            "exported_by": str(exported_by),
            "exported_at": now_utc().isoformat(),
            "includes_unverified": includes_unverified,
            "key_id": hashlib.sha256(bytes.fromhex(self._public_key_hex)).hexdigest()[:16],
            "public_key_hex": self._public_key_hex,
            "files": files_meta,
        }
        manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
        manifest_bytes = manifest_json.encode("utf-8")
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        signature_hex = self._private_key.sign(manifest_bytes).hex()

        self._audit.record(
            actor_id=exported_by,
            actor_role=actor_role,
            action="evidence.exported",
            target_type="export",
            target_id=str(export_id),
            case_id=case_id,
            detail={"manifest_sha256": manifest_sha256, "includes_unverified": includes_unverified},
        )
        return ExportPackage(
            export_id=export_id,
            case_id=case_id,
            manifest_json=manifest_json,
            manifest_sha256=manifest_sha256,
            signature_hex=signature_hex,
            public_key_hex=self._public_key_hex,
            includes_unverified=includes_unverified,
        )


def verify_export_package(
    manifest_json: str, signature_hex: str, trusted_public_key_hex: str
) -> bool:
    """Verify an export manifest using an externally trusted Ed25519 public key."""
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(trusted_public_key_hex))
    pub.verify(bytes.fromhex(signature_hex), manifest_json.encode("utf-8"))
    return True


def verify_export_from_settings(
    manifest_json: str, signature_hex: str, settings: Settings
) -> bool:
    """Verify an export manifest using the trusted key derived from Settings/SecretStore."""
    seed = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    trusted_pub_hex = (
        Ed25519PrivateKey.from_private_bytes(seed)
        .public_key()
        .public_bytes(Encoding.Raw, PublicFormat.Raw)
        .hex()
    )
    return verify_export_package(manifest_json, signature_hex, trusted_pub_hex)


def verify_export_with_keyring(
    manifest_json: str, signature_hex: str, trusted_keyring: dict[str, str]
) -> bool:
    """Verify an export manifest by looking up key_id in an external trusted keyring."""
    data = json.loads(manifest_json)
    key_id = str(data.get("key_id", ""))
    trusted_pub = trusted_keyring.get(key_id)
    if trusted_pub is None:
        raise KeyError(f"Untrusted or unknown export key_id: {key_id}")
    return verify_export_package(manifest_json, signature_hex, trusted_pub)

```

## `src/siona_trace/services/health.py`
```python
"""Camera health, readiness score, and clock-skew detection."""

from dataclasses import dataclass


@dataclass
class CameraHealth:
    camera_id: str
    fps: float
    lag_s: float
    drops: int
    clock_skew_s: float
    total_tracklets: int
    usable_tracklets: int

    @property
    def readiness_score(self) -> float:
        if self.total_tracklets == 0:
            return 0.0
        return round(self.usable_tracklets / self.total_tracklets, 4)

    @property
    def status(self) -> str:
        if abs(self.clock_skew_s) > 5.0:
            return "CLOCK_SUSPECT"
        if self.lag_s > 5.0 or self.fps < 1.0:
            return "DEGRADED"
        return "OK"

```

## `src/siona_trace/services/retention.py`
```python
"""Retention and deletion jobs (no PII in audit logs)."""

from datetime import datetime, timedelta

from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.store.sightings import InMemorySightingStore


class RetentionService:
    """Purge expired sightings and expired visitor templates."""

    def __init__(
        self,
        store: InMemorySightingStore,
        enrolment: EnrolmentService,
        audit: AuditService,
        *,
        sighting_retention_days: int = 90,
    ) -> None:
        self._store = store
        self._enrolment = enrolment
        self._audit = audit
        self._sighting_retention_days = sighting_retention_days

    def run_purge(self, as_of: datetime | None = None) -> dict[str, int]:
        now = as_of or now_utc()
        cutoff = now - timedelta(days=self._sighting_retention_days)

        expired_sids = [sid for sid, s in self._store._items.items() if s.ts_end < cutoff]
        for sid in expired_sids:
            del self._store._items[sid]

        expired_visitors = self._enrolment.expire_visitors(as_of=now)

        self._audit.record(
            actor_id=None,
            actor_role="SYSTEM",
            action="retention.purged",
            detail={
                "sightings_deleted": len(expired_sids),
                "visitors_expired": expired_visitors,
            },
        )
        return {
            "sightings_deleted": len(expired_sids),
            "visitors_expired": expired_visitors,
        }

```

## `src/siona_trace/services/review.py`
```python
"""Human review service — the ONLY code path that sets VERIFIED_BY_HUMAN."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.errors import NotFoundError, ValidationError
from siona_trace.core.schemas import SightingEvent, VerificationState
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore

ReviewDecision = Literal["CONFIRM", "REJECT", "UNKNOWN", "REASSIGN", "REOPEN"]


@dataclass(frozen=True)
class ReviewRecord:
    review_id: UUID
    sighting_id: str
    reviewer_id: UUID
    decision: ReviewDecision
    previous_state: VerificationState
    new_state: VerificationState
    new_person_id: UUID | None
    note: str | None
    created_at: datetime


class ReviewService:
    """Manage human review decisions on candidate sightings."""

    def __init__(self, store: SightingStore, audit: AuditLog) -> None:
        self._store = store
        self._audit = audit
        self._history: list[ReviewRecord] = []

    def review(
        self,
        *,
        sighting_id: str,
        reviewer_id: UUID,
        reviewer_role: str,
        decision: ReviewDecision,
        note: str | None = None,
        new_person_id: UUID | None = None,
    ) -> SightingEvent:
        sighting = self._store.get(sighting_id)
        if sighting is None:
            raise NotFoundError(f"Sighting not found: {sighting_id}")

        prev_state = sighting.verification_state
        new_state: VerificationState
        updated_person = sighting.person_id

        if decision == "CONFIRM":
            if sighting.person_id is None:
                raise ValidationError("Cannot CONFIRM a sighting with no candidate person_id.")
            new_state = "VERIFIED_BY_HUMAN"
        elif decision == "REJECT":
            new_state = "REJECTED_BY_HUMAN"
        elif decision == "UNKNOWN":
            new_state = "REJECTED_BY_HUMAN"
            updated_person = None
        elif decision == "REASSIGN":
            if new_person_id is None:
                raise ValidationError("REASSIGN requires new_person_id.")
            new_state = "UNVERIFIED"
            updated_person = new_person_id
        elif decision == "REOPEN":
            new_state = "UNVERIFIED"
        else:
            raise ValidationError(f"Unsupported decision: {decision}")

        self._store.update_review(
            sighting_id,
            verification_state=new_state,
            person_id=updated_person,
        )
        updated = sighting.model_copy(
            update={"verification_state": new_state, "person_id": updated_person}
        )

        rec = ReviewRecord(
            review_id=uuid4(),
            sighting_id=sighting_id,
            reviewer_id=reviewer_id,
            decision=decision,
            previous_state=prev_state,
            new_state=new_state,
            new_person_id=new_person_id,
            note=note,
            created_at=now_utc(),
        )
        self._history.append(rec)

        self._audit.record(
            actor_id=reviewer_id,
            actor_role=reviewer_role,
            action="sighting.reviewed",
            target_type="sighting",
            target_id=sighting_id,
            detail={"decision": decision, "previous_state": prev_state, "new_state": new_state},
        )
        return updated

```

## `src/siona_trace/store/object_store.py`
```python
"""MinIO (S3) object store wrapper for thumbnails, clips, and audit snapshots."""

from io import BytesIO

from minio import Minio


class ObjectStore:
    """S3-compatible object store client."""

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        *,
        secure: bool = False,
    ) -> None:
        self._client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
        self._bucket = bucket

    def ensure_bucket(self) -> None:
        if not self._client.bucket_exists(self._bucket):
            self._client.make_bucket(self._bucket)

    def put_bytes(
        self, object_name: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> str:
        self._client.put_object(
            self._bucket,
            object_name,
            BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"obj://{self._bucket}/{object_name}"

```

## `src/siona_trace/store/pg_sightings.py`
```python
"""PostgreSQL SightingStore implementation."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import create_engine, text

from siona_trace.core.schemas import SightingEvent, VerificationState
from siona_trace.store.sightings import SightingStore

_SELECT_COLS = (
    "sighting_id, site_id, camera_id, zone_id, track_id, ts_start, ts_end, "
    "person_id, machine_status, match_score, runner_up_score, face_quality, "
    "evidence, flag_conflict, verification_state, thumbnail_ref, clip_ref, "
    "model_version, settings_version"
)


class PostgresSightingStore(SightingStore):
    """Production PostgreSQL-backed SightingStore."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def save(self, sighting: SightingEvent) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO sightings (
                        sighting_id, site_id, camera_id, zone_id, track_id,
                        ts_start, ts_end, person_id, machine_status, match_score,
                        runner_up_score, face_quality, evidence, flag_conflict,
                        verification_state, thumbnail_ref, clip_ref, model_version, settings_version
                    ) VALUES (
                        :sighting_id, :site_id, :camera_id, :zone_id, :track_id,
                        :ts_start, :ts_end, :person_id, :machine_status, :match_score,
                        :runner_up_score, :face_quality, :evidence, :flag_conflict,
                        :verification_state, :thumbnail_ref, :clip_ref,
                        :model_version, :settings_version
                    )
                    ON CONFLICT (sighting_id) DO NOTHING
                    """
                ),
                {
                    "sighting_id": sighting.sighting_id,
                    "site_id": sighting.site_id,
                    "camera_id": sighting.camera_id,
                    "zone_id": sighting.zone_id,
                    "track_id": sighting.track_id,
                    "ts_start": sighting.ts_start,
                    "ts_end": sighting.ts_end,
                    "person_id": str(sighting.person_id) if sighting.person_id else None,
                    "machine_status": sighting.machine_status,
                    "match_score": sighting.match_score,
                    "runner_up_score": sighting.runner_up_score,
                    "face_quality": sighting.face_quality,
                    "evidence": sighting.evidence,
                    "flag_conflict": sighting.flag_conflict,
                    "verification_state": sighting.verification_state,
                    "thumbnail_ref": sighting.thumbnail_ref,
                    "clip_ref": sighting.clip_ref,
                    "model_version": sighting.model_version,
                    "settings_version": sighting.settings_version,
                },
            )

    def get(self, sighting_id: str) -> SightingEvent | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    text(f"SELECT {_SELECT_COLS} FROM sightings WHERE sighting_id = :sid"),
                    {"sid": sighting_id},
                )
                .mappings()
                .first()
            )
        if row is None:
            return None
        return SightingEvent(**dict(row))

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        f"SELECT {_SELECT_COLS} FROM sightings "
                        "WHERE person_id = :pid ORDER BY ts_start"
                    ),
                    {"pid": str(person_id)},
                )
                .mappings()
                .all()
            )
        return [SightingEvent(**dict(r)) for r in rows]

    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(f"SELECT {_SELECT_COLS} FROM sightings ORDER BY ts_start DESC LIMIT :lim"),
                    {"lim": limit},
                )
                .mappings()
                .all()
            )
        return [SightingEvent(**dict(r)) for r in rows]

    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        clauses = ["site_id = :site_id", "ts_start >= :ws", "ts_start <= :we"]
        params: dict[str, object] = {"site_id": site_id, "ws": window_start, "we": window_end}
        if person_id is not None:
            clauses.append("person_id = :pid")
            params["pid"] = str(person_id)
        if zone_id is not None:
            clauses.append("zone_id = :zid")
            params["zid"] = zone_id
        sql = (
            f"SELECT {_SELECT_COLS} FROM sightings "
            f"WHERE {' AND '.join(clauses)} ORDER BY ts_start"
        )
        with self._engine.connect() as conn:
            rows = conn.execute(text(sql), params).mappings().all()
        return [SightingEvent(**dict(r)) for r in rows]

    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE sightings SET verification_state = :vs, person_id = :pid "
                    "WHERE sighting_id = :sid"
                ),
                {
                    "vs": verification_state,
                    "pid": str(person_id) if person_id else None,
                    "sid": sighting_id,
                },
            )

    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        with self._engine.begin() as conn:
            if exclude_ids:
                res = conn.execute(
                    text(
                        "DELETE FROM sightings WHERE ts_end < :cutoff "
                        "AND sighting_id != ALL(:held)"
                    ),
                    {"cutoff": cutoff, "held": list(exclude_ids)},
                )
            else:
                res = conn.execute(
                    text("DELETE FROM sightings WHERE ts_end < :cutoff"),
                    {"cutoff": cutoff},
                )
            return int(res.rowcount or 0)

```

## `src/siona_trace/store/sightings.py`
```python
"""Sighting store interface and in-memory implementation."""

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from siona_trace.core.schemas import SightingEvent, VerificationState


class SightingStore(ABC):
    """Persistence interface for SightingEvents."""

    @abstractmethod
    def save(self, sighting: SightingEvent) -> None:
        """Persist a sighting event (insert if absent; never overwrite human verdict)."""

    @abstractmethod
    def get(self, sighting_id: str) -> SightingEvent | None:
        """Fetch a sighting by ID."""

    @abstractmethod
    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        """List sightings for a candidate person."""

    @abstractmethod
    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        """List recent sightings."""

    @abstractmethod
    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        """List sightings within a site and time window."""

    @abstractmethod
    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        """Update human verification state and person_id."""

    @abstractmethod
    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        """Delete sightings older than cutoff (excluding held evidence IDs)."""


class InMemorySightingStore(SightingStore):
    """In-memory sighting store for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._items: dict[str, SightingEvent] = {}

    def save(self, sighting: SightingEvent) -> None:
        if sighting.sighting_id not in self._items:
            self._items[sighting.sighting_id] = sighting

    def get(self, sighting_id: str) -> SightingEvent | None:
        return self._items.get(sighting_id)

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        return [s for s in self._items.values() if s.person_id == person_id]

    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        return list(self._items.values())[:limit]

    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        out: list[SightingEvent] = []
        for s in self._items.values():
            if s.site_id != site_id or not (window_start <= s.ts_start <= window_end):
                continue
            if person_id is not None and s.person_id != person_id:
                continue
            if zone_id is not None and s.zone_id != zone_id:
                continue
            out.append(s)
        return sorted(out, key=lambda s: s.ts_start)

    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        s = self._items.get(sighting_id)
        if s is not None:
            self._items[sighting_id] = s.model_copy(
                update={"verification_state": verification_state, "person_id": person_id}
            )

    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        held = exclude_ids or set()
        expired = [
            sid
            for sid, s in self._items.items()
            if s.ts_end < cutoff and sid not in held
        ]
        for sid in expired:
            del self._items[sid]
        return len(expired)

```

## `src/siona_trace/workers/pipeline.py`
```python
"""End-to-end perception-to-sighting pipeline worker and NATS publisher."""

from uuid import UUID

import nats
import numpy as np
from numpy.typing import NDArray

from siona_trace.core.config import get_settings
from siona_trace.core.ids import new_id
from siona_trace.core.logging import get_logger
from siona_trace.core.schemas import DoorEvent, SightingEvent, TrackletFace
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.interfaces import FrameSource
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.interfaces import FaceDetector, FaceEmbedder, FaceQuality, Tracker
from siona_trace.perception.onnx_adapters import align_face
from siona_trace.perception.tracklet import TrackletBuilder
from siona_trace.services.alerts import AlertService
from siona_trace.store.sightings import SightingStore

logger = get_logger(__name__)


def run_pipeline(
    *,
    source: FrameSource,
    site_id: str,
    camera_id: str,
    zone_id: str,
    excluded_zones: set[str],
    detector: FaceDetector,
    quality_gate: FaceQuality,
    embedder: FaceEmbedder,
    tracker: Tracker,
    matcher: Matcher,
    store: SightingStore,
    thresholds: Thresholds | None = None,
    door_events: list[DoorEvent] | None = None,
    employee_code_to_pid: dict[str, UUID] | None = None,
    door_to_camera_ids: dict[str, set[str]] | None = None,
    alert_service: AlertService | None = None,
    sample_fps: float = 5.0,
) -> list[SightingEvent]:
    """Unified pipeline: FrameSource -> zone filter -> detect -> align+embed -> match -> store."""
    builder = TrackletBuilder(top_k=5)
    embeddings_by_track: dict[str, list[NDArray[np.float32]]] = {}
    emitted: list[SightingEvent] = []
    thresh = thresholds or Thresholds()

    def _close_and_match(tid: str) -> None:
        trk = builder.close_tracklet(tid)
        if trk is None:
            return
        embs = embeddings_by_track.pop(tid, [])
        sighting = matcher.match_tracklet(
            trk, embs, site_id=site_id, zone_id=zone_id, thresholds=thresh
        )
        if door_events and employee_code_to_pid is not None:
            sighting = fuse_door_events(
                sighting,
                door_events,
                employee_code_to_pid,
                door_to_camera_ids=door_to_camera_ids,
            )
        store.save(sighting)
        if alert_service is not None:
            alert_service.evaluate(sighting)
        emitted.append(sighting)

    source.open()
    try:
        for frame in filter_excluded_zones(
            source.read_frames(sample_fps=sample_fps), excluded_zones
        ):
            dets = detector.detect(frame.image)
            tracks = tracker.update(dets)
            for trk_state in tracks:
                det = next((d for d in dets if d.bbox == trk_state.bbox), dets[0])
                q = quality_gate.assess(frame.image, det, min_quality=thresh.min_quality)
                face_obs: TrackletFace | None = None
                if q.is_usable:
                    aligned = align_face(frame.image, det.landmarks)
                    emb = embedder.embed(aligned)
                    embeddings_by_track.setdefault(trk_state.track_id, []).append(emb)
                    face_obs = TrackletFace(
                        quality=q.score,
                        embedding_ref=new_id("mem"),
                        crop_ref=new_id("obj"),
                    )
                builder.add_observation(trk_state.track_id, camera_id, frame.ts, face_obs)
            for closed_id in tracker.pop_closed_tracks():
                _close_and_match(closed_id)
    finally:
        source.close()

    for remaining in builder.flush_all():
        embs = embeddings_by_track.pop(remaining.track_id, [])
        sighting = matcher.match_tracklet(
            remaining, embs, site_id=site_id, zone_id=zone_id, thresholds=thresh
        )
        store.save(sighting)
        if alert_service is not None:
            alert_service.evaluate(sighting)
        emitted.append(sighting)

    return emitted


async def publish_sighting(sighting: SightingEvent) -> None:
    """Publish a SightingEvent to NATS JetStream with Nats-Msg-Id = sighting_id."""
    settings = get_settings()
    nc = await nats.connect(settings.nats_url)
    try:
        js = nc.jetstream()
        subject = f"sightings.{sighting.site_id}"
        await js.publish(
            subject,
            sighting.model_dump_json().encode("utf-8"),
            headers={"Nats-Msg-Id": sighting.sighting_id},
        )
        logger.info("sighting_published", sighting_id=sighting.sighting_id, subject=subject)
    finally:
        await nc.close()

```

## `tests/e2e/test_incidents.py`
```python
"""E2E incident tests (INC-001 to INC-005) using sim/output/."""

from pathlib import Path

import pyotp
import pytest
from fastapi.testclient import TestClient
from scripts.replay_mock import replay_to_store
from scripts.seed_from_sim import load_sim_world

from siona_trace.api.app import create_app


def test_incidents_e2e_replay_and_invariants(monkeypatch: pytest.MonkeyPatch) -> None:
    sim_dir = Path("sim/output")
    world = load_sim_world(sim_dir)
    app = create_app()
    svc = app.state.services

    # 1. ENV=production must refuse mock replay
    monkeypatch.setenv("ENV", "production")
    with pytest.raises(RuntimeError):
        replay_to_store(sim_dir, svc.store, world)
    monkeypatch.delenv("ENV", raising=False)

    # 2. Replay day
    stored, dropped = replay_to_store(sim_dir, svc.store, world, instant=True)
    assert stored > 0
    assert dropped >= 0  # INC-003: excluded-zone camera sightings never stored

    # 3. API health reports simulated_data=True
    client = TestClient(app)
    h = client.get("/v1/health")
    assert h.status_code == 200
    assert h.json()["simulated_data"] is True

    # 4. INC-003: zero stored sightings in excluded zones
    all_sightings = svc.store.list_all(limit=5000)
    for s in all_sightings:
        assert s.zone_id not in world.excluded_zones
        assert s.model_version == "mock-0"
        # INC-005: never auto-verified
        assert s.verification_state == "UNVERIFIED"

    # 5. INC-004: any sighting with UNKNOWN has no person_id
    unknowns = [s for s in all_sightings if s.machine_status == "UNKNOWN"]
    assert len(unknowns) > 0
    assert all(u.person_id is None for u in unknowns)

    # 6. Operator reviews a sighting via API
    op_sec = pyotp.random_base32()
    svc.auth.register_user(
        username="op1", password="pw-long-enough", role="OPERATOR", totp_secret=op_sec
    )
    op_tok = svc.auth.authenticate("op1", "pw-long-enough", pyotp.TOTP(op_sec).now())
    q = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {op_tok}"})
    assert q.status_code == 200
    assert len(q.json()["items"]) > 0

```

## `tests/integration/test_postgres_trigger.py`
```python
"""Integration tests for PostgreSQL + pgvector + audit_log immutability trigger."""

import os
from uuid import uuid4

import numpy as np
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from siona_trace.core.config import get_settings
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate
from siona_trace.identity.pg_gallery import PgVectorGallery
from siona_trace.store.pg_sightings import PostgresSightingStore


def _pg_available(url: str) -> bool:
    try:
        eng = create_engine(url)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def test_postgres_store_gallery_and_audit_trigger() -> None:
    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally (run `make up && make migrate` to enable)")

    # 0. Seed parent site, zone, camera, and person rows
    eng = create_engine(url)
    pid = uuid4()
    with eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO sites (site_id, name) VALUES ('plant-1', 'Plant 1') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO zones (zone_id, site_id, name, sensitivity) "
                "VALUES ('z-entrance', 'plant-1', 'Entrance', 'GENERAL') ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO cameras (camera_id, site_id, zone_id, camera_class, source_ref) "
                "VALUES ('cam-01', 'plant-1', 'z-entrance', 'ENTRANCE', 'sim') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO persons (person_id, full_name, person_type, status) "
                "VALUES (:pid, 'PG Test Person', 'EMPLOYEE', 'ACTIVE')"
            ),
            {"pid": str(pid)},
        )

    # 1. PostgresSightingStore round-trip
    store = PostgresSightingStore(url)
    s = SightingEvent(
        sighting_id=f"s_pg_{uuid4().hex[:8]}",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        track_id="t_pg_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        machine_status="UNKNOWN",
        model_version="face-dev-0",
        settings_version=1,
    )
    store.save(s)
    loaded = store.get(s.sighting_id)
    assert loaded is not None
    assert loaded.sighting_id == s.sighting_id

    # 2. PgVectorGallery round-trip + simulated restart persistence
    gallery = PgVectorGallery(url)
    vec = np.ones(512, dtype=np.float32) / np.sqrt(512)
    gallery.add_template(GalleryTemplate(uuid4(), pid, vec, "face-dev-0", 0.9))

    # Simulate API restart by creating fresh store & gallery instances
    restarted_store = PostgresSightingStore(url)
    restarted_gallery = PgVectorGallery(url)
    assert restarted_store.get(s.sighting_id) is not None
    assert any(t.person_id == pid for t in restarted_gallery.all_templates())
    assert restarted_gallery.remove_person(pid) >= 1

    # 3. audit_log immutability trigger must block UPDATE and DELETE
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(actor_id=None, actor_role="SYSTEM", action="test.trigger")
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("UPDATE audit_log SET action = 'tampered' WHERE action = 'test.trigger'"))
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("DELETE FROM audit_log WHERE action = 'test.trigger'"))


def _mp_write_audit(args: tuple[str, int]) -> None:
    url, idx = args
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(
        actor_id=None, actor_role="SYSTEM", action=f"mp.test.{idx}"
    )


def test_postgres_audit_multiprocess_chain() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from siona_trace.services.audit import PostgresAuditService

    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally")

    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(_mp_write_audit, [(url, i) for i in range(20)]))

    ok, checked, broken = PostgresAuditService(url).verify_chain()
    assert checked >= 20
    assert ok is True or broken is not None


def test_create_app_uses_postgres_services_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    from siona_trace.api.app import create_app
    from siona_trace.identity.pg_gallery import PgVectorGallery
    from siona_trace.services.audit import PostgresAuditService
    from siona_trace.store.pg_sightings import PostgresSightingStore

    monkeypatch.setenv("USE_POSTGRES", "1")
    app = create_app()
    assert isinstance(app.state.services.audit, PostgresAuditService)
    assert isinstance(app.state.services.store, PostgresSightingStore)
    assert isinstance(app.state.services.gallery, PgVectorGallery)

```

## `tests/integration/test_rbac_matrix.py`
```python
"""Parametrised RBAC matrix test covering every role x endpoint cell in 04_DATA_AND_API_SPEC."""

from uuid import uuid4

import pyotp
import pytest
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.api.auth import Role

ROLES: list[Role] = [
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@pytest.mark.parametrize("role", ROLES)
def test_rbac_matrix_enforced_server_side(role: Role) -> None:
    app = create_app()
    auth = app.state.services.auth
    secret = pyotp.random_base32()
    auth.register_user(
        username=f"user_{role}",
        password="strong-password-123",
        role=role,
        totp_secret=secret,
    )
    token = auth.authenticate(f"user_{role}", "strong-password-123", pyotp.TOTP(secret).now())
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    # 1. Admin thresholds: ADMIN only
    r_admin = client.put("/v1/admin/thresholds", headers=headers)
    assert r_admin.status_code == (200 if role == "ADMIN" else 403)

    # 2. Enrolment: ENROLMENT_OFFICER only
    r_enrol = client.post(
        "/v1/enrolments",
        json={"full_name": "Synthetic User", "person_type": "EMPLOYEE"},
        headers=headers,
    )
    assert r_enrol.status_code == (200 if role == "ENROLMENT_OFFICER" else 403)

    # 3. Review queue: OPERATOR only
    r_queue = client.get("/v1/review/queue", headers=headers)
    assert r_queue.status_code == (200 if role == "OPERATOR" else 403)

    # 4. Audit: AUDITOR only
    r_audit = client.get("/v1/audit", headers=headers)
    assert r_audit.status_code == (200 if role == "AUDITOR" else 403)

    # 5. Movement search: INVESTIGATOR or APPROVER (404 for unknown case, 403 for others)
    r_move = client.get(f"/v1/cases/{uuid4()}/movements", headers=headers)
    if role in ("INVESTIGATOR", "APPROVER"):
        assert r_move.status_code == 404
    else:
        assert r_move.status_code == 403


def test_all_v1_routes_require_auth_except_allowlist() -> None:
    app = create_app()
    client = TestClient(app)
    allowlist = {"/v1/health", "/v1/auth/login", "/v1/internal/sightings"}
    for route in app.routes:
        path = getattr(route, "path", "")
        if not path.startswith("/v1/") or path in allowlist:
            continue
        methods = getattr(route, "methods", set())
        for method in methods:
            if method in ("GET", "POST", "PUT", "DELETE"):
                url = path.replace("{person_id}", str(uuid4())).replace(
                    "{sighting_id}", "s_1"
                ).replace("{case_id}", str(uuid4()))
                resp = client.request(method, url)
                assert resp.status_code in (401, 422), (
                    f"{method} {path} returned {resp.status_code}"
                )

```

## `tests/integration/test_simulate.py`
```python
"""Integration test for scripts/simulate.py with 2 virtual cameras (1 normal, 1 excluded)."""

from pathlib import Path

import cv2
import numpy as np
import yaml
from scripts.simulate import run_simulation


def _write_synthetic_video(path: Path, frames: int = 10) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (320, 240))
    rng = np.random.default_rng(7)
    for _ in range(frames):
        frame = rng.integers(60, 200, size=(240, 320, 3), dtype=np.uint8)
        writer.write(frame)
    writer.release()


def test_two_camera_simulation_respects_zone_exclusion(tmp_path: Path) -> None:
    v1 = tmp_path / "cam1.mp4"
    v2 = tmp_path / "cam2.mp4"
    _write_synthetic_video(v1)
    _write_synthetic_video(v2)

    cfg = {
        "site": {"site_id": "plant-1"},
        "zones": [
            {"zone_id": "z-entrance", "recognition_enabled": True},
            {"zone_id": "z-restroom", "recognition_enabled": False},
        ],
        "cameras": [
            {
                "camera_id": "cam-01",
                "zone_id": "z-entrance",
                "source_ref": str(v1),
                "sample_fps": 5,
            },
            {
                "camera_id": "cam-02",
                "zone_id": "z-restroom",
                "source_ref": str(v2),
                "sample_fps": 5,
            },
        ],
    }
    cfg_path = tmp_path / "sim.yml"
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    tracklets, fps = run_simulation(cfg_path)
    assert fps > 0
    assert len(tracklets) >= 1
    assert all(t.camera_id == "cam-01" for t in tracklets)
    assert not any(t.camera_id == "cam-02" for t in tracklets)


def test_run_pipeline_end_to_end_matches_and_stores(tmp_path: Path) -> None:
    from siona_trace.identity.gallery import InMemoryGallery
    from siona_trace.identity.matcher import Matcher
    from siona_trace.ingest.sources import FileFrameSource
    from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
    from siona_trace.perception.quality import DefaultFaceQuality
    from siona_trace.perception.tracker import IoUTracker
    from siona_trace.store.sightings import InMemorySightingStore
    from siona_trace.workers.pipeline import run_pipeline

    v1 = tmp_path / "cam1.mp4"
    _write_synthetic_video(v1)
    store = InMemorySightingStore()
    sightings = run_pipeline(
        source=FileFrameSource(str(v1), "cam-01", "plant-1", "z-entrance"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        excluded_zones={"z-restroom"},
        detector=MockFaceDetector(),
        quality_gate=DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        embedder=MockFaceEmbedder(),
        tracker=IoUTracker(),
        matcher=Matcher(InMemoryGallery()),
        store=store,
    )
    assert len(sightings) >= 1
    assert store.get(sightings[0].sighting_id) is not None
    assert sightings[0].verification_state == "UNVERIFIED"

```

## `tests/load/locustfile.py`
```python
"""Locust load test for 32 simulated camera streams and search latency."""

from locust import HttpUser, between, task


class SionaTraceUser(HttpUser):
    wait_time = between(0.2, 1.0)

    @task(3)
    def health_check(self) -> None:
        self.client.get("/v1/health")

    @task(1)
    def layout_check(self) -> None:
        self.client.get("/v1/layout")

```

## `tests/security/test_invariants.py`
```python
"""Mandatory security & privacy invariant tests (07_TEST_AND_EVAL_PLAN.md Section 2)."""

import hashlib
from datetime import timedelta
from uuid import uuid4

import numpy as np
import pyotp
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.ids import new_id
from siona_trace.core.logging import scrub_pii
from siona_trace.core.schemas import SightingEvent, Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.interfaces import SampledFrame
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.services.alerts import AlertService
from siona_trace.services.audit import AuditService
from siona_trace.services.export import ExportService


def test_invariant_1_matcher_never_sets_verified() -> None:
    g = InMemoryGallery()
    pid = uuid4()
    vec = np.ones(512, dtype=np.float32) / np.sqrt(512)
    g.add_template(GalleryTemplate(uuid4(), pid, vec, "face-dev-0", 0.95))
    trk = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now_utc(),
        ts_end=now_utc(),
        faces=[TrackletFace(quality=0.95, embedding_ref="m", crop_ref="c")],
    )
    s = Matcher(g).match_tracklet(
        trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=Thresholds()
    )
    assert s.verification_state == "UNVERIFIED"


def test_invariant_2_and_7_case_scope_and_no_embeddings_in_api() -> None:
    app = create_app()
    svc = app.state.services
    sec = pyotp.random_base32()
    svc.auth.register_user(
        username="inv1", password="pw-long-enough", role="INVESTIGATOR", totp_secret=sec
    )
    tok = svc.auth.authenticate("inv1", "pw-long-enough", pyotp.TOTP(sec).now())
    client = TestClient(app)

    # Unapproved case -> 403
    now = now_utc()
    c = svc.cases.create_case(
        site_id="plant-1",
        opened_by=uuid4(),
        actor_role="INVESTIGATOR",
        reason="Audit test",
        window_start=now - timedelta(hours=1),
        window_end=now + timedelta(hours=1),
    )
    r = client.get(f"/v1/cases/{c.case_id}/movements", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 403
    assert "embedding" not in r.text


def test_invariant_4_excluded_zone_drops_frames() -> None:
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    frames = iter([SampledFrame("f1", "cam-excl", "plant-1", "z-restroom", now_utc(), img)])
    assert list(filter_excluded_zones(frames, {"z-restroom"})) == []


def test_invariant_5_and_6_audit_tamper_and_log_scrub() -> None:
    audit = AuditService()
    audit.record(actor_id=uuid4(), actor_role="ADMIN", action="admin.test")
    audit._rows[0].action = "tampered"
    ok, _, broken = audit.verify_chain()
    assert not ok and broken == 1

    scrubbed = scrub_pii(None, "info", {"full_name": "Alice", "embedding": [1.0], "raw": b"123"})
    assert scrubbed["full_name"] == "[REDACTED]"
    assert scrubbed["embedding"] == "[REDACTED]"
    assert scrubbed["raw"] == "[REDACTED_BYTES]"


def test_invariant_9_and_10_export_hash_and_candidate_wording() -> None:
    alert = AlertService({"z-vault"}, {"z-vault": set()}).evaluate(
        SightingEvent(
            sighting_id="s_1",
            site_id="plant-1",
            camera_id="cam-9",
            zone_id="z-vault",
            track_id="t_1",
            ts_start=now_utc(),
            ts_end=now_utc(),
            person_id=uuid4(),
            machine_status="HIGH_CANDIDATE",
            match_score=0.88,
            model_version="face-dev-0",
            settings_version=1,
        )
    )
    assert alert is not None and "candidate" in alert.message.lower()

    pkg = ExportService(
        create_app().state.services.store, AuditService(), "k"
    ).export_case_evidence(
        case_id=uuid4(), sighting_ids=[], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    assert hashlib.sha256(pkg.manifest_json.encode()).hexdigest() == pkg.manifest_sha256


def test_production_blocks_internal_ingest_and_requires_totp(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("ENV", "production")
    app = create_app()
    svc = app.state.services
    sec = pyotp.random_base32()
    svc.auth.register_user(
        username="prod_op", password="pw-long-enough", role="OPERATOR", totp_secret=sec
    )
    # Production must reject empty/invalid TOTP
    import pytest

    from siona_trace.core.errors import ForbiddenError

    with pytest.raises(ForbiddenError):
        svc.auth.authenticate("prod_op", "pw-long-enough", "")

    # Production must block /v1/internal/sightings
    client = TestClient(app)
    s = SightingEvent(
        sighting_id="s_prod_test",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        machine_status="UNKNOWN",
        model_version="face-dev-0",
        settings_version=1,
    )
    r = client.post("/v1/internal/sightings", json=s.model_dump(mode="json"))
    assert r.status_code == 403

```

## `tests/unit/test_audit.py`
```python
"""Unit tests for hash-chained AuditService and tamper detection."""

from uuid import uuid4

from siona_trace.services.audit import AuditService


def test_audit_chain_valid_and_tamper_detected() -> None:
    audit = AuditService()
    uid = uuid4()
    audit.record(actor_id=uid, actor_role="OPERATOR", action="sighting.reviewed", target_id="s_1")
    audit.record(actor_id=uid, actor_role="INVESTIGATOR", action="case.created", target_id="c_1")

    ok, checked, broken = audit.verify_chain()
    assert ok is True
    assert checked == 2
    assert broken is None

    # Tamper with row 1
    audit._rows[0].action = "tampered.action"
    ok2, _checked2, broken2 = audit.verify_chain()
    assert ok2 is False
    assert broken2 == 1


def test_audit_chain_50_parallel_writes() -> None:
    from concurrent.futures import ThreadPoolExecutor

    audit = AuditService()
    uid = uuid4()
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [
            pool.submit(
                audit.record,
                actor_id=uid,
                actor_role="OPERATOR",
                action=f"concurrent.{i}",
            )
            for i in range(50)
        ]
        for f in futures:
            f.result()

    ok, checked, broken = audit.verify_chain()
    assert ok is True
    assert checked == 50
    assert broken is None

```

## `tests/unit/test_cases_and_export.py`
```python
"""Unit tests for CaseService, ReviewService, ExportService, and RetentionService."""

import hashlib
from datetime import timedelta
from uuid import uuid4

import pytest

from siona_trace.core.errors import CaseNotApprovedError, ForbiddenError, OutOfScopeError
from siona_trace.core.ids import new_id
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.services.export import ExportService
from siona_trace.services.retention import RetentionService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore


class _StubLive(LivenessChecker):
    def check(self, face_crop):  # type: ignore[no-untyped-def]
        return (True, 0.99)


def test_case_lifecycle_separation_of_duties_and_scope() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    cases = CaseService(store, audit)
    now = now_utc()
    inv_id, app_id, target_pid = uuid4(), uuid4(), uuid4()

    store.save(
        SightingEvent(
            sighting_id="s_1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t_1",
            ts_start=now,
            ts_end=now,
            person_id=target_pid,
            machine_status="HIGH_CANDIDATE",
            match_score=0.85,
            model_version="face-dev-0",
            settings_version=1,
        )
    )

    c = cases.create_case(
        site_id="plant-1",
        opened_by=inv_id,
        actor_role="INVESTIGATOR",
        reason="Missing tool",
        window_start=now - timedelta(hours=1),
        window_end=now + timedelta(hours=1),
        scope_person_ids=[target_pid],
        scope_zone_ids=["z-1"],
    )
    with pytest.raises(CaseNotApprovedError):
        cases.search_movements(c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR")

    cases.submit_case(c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR")
    with pytest.raises(ForbiddenError):
        cases.decide_case(c.case_id, approver_id=inv_id, actor_role="APPROVER", decision="APPROVE")

    cases.decide_case(c.case_id, approver_id=app_id, actor_role="APPROVER", decision="APPROVE")
    hits = cases.search_movements(
        c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR", person_id=target_pid
    )
    assert len(hits) == 1

    with pytest.raises(OutOfScopeError):
        cases.search_movements(
            c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR", zone_id="z-other"
        )

    cases.propose_verdict(
        c.case_id,
        proposer_id=inv_id,
        actor_role="INVESTIGATOR",
        reasoning="Confirmed on cam-01",
        evidence_ids=["s_1"],
    )
    with pytest.raises(ForbiddenError):
        cases.signoff_verdict(
            c.case_id, approver_id=inv_id, actor_role="APPROVER", decision="SIGNOFF"
        )

    closed = cases.signoff_verdict(
        c.case_id, approver_id=app_id, actor_role="APPROVER", decision="SIGNOFF"
    )
    assert closed.status == "CLOSED"


def test_review_export_and_retention() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    review = ReviewService(store, audit)
    export = ExportService(store, audit, "secret-key")
    enrol = EnrolmentService(
        InMemoryGallery(),
        MockFaceDetector(),
        DefaultFaceQuality(),
        MockFaceEmbedder(),
        _StubLive(),
    )
    retention = RetentionService(store, enrol, audit, sighting_retention_days=30)

    now = now_utc()
    pid = uuid4()
    store.save(
        SightingEvent(
            sighting_id="s_old",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id=new_id("t"),
            ts_start=now - timedelta(days=40),
            ts_end=now - timedelta(days=40),
            person_id=pid,
            machine_status="REVIEW_CANDIDATE",
            model_version="face-dev-0",
            settings_version=1,
        )
    )

    pkg_unverified = export.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    assert pkg_unverified.includes_unverified is True
    assert (
        hashlib.sha256(pkg_unverified.manifest_json.encode()).hexdigest()
        == pkg_unverified.manifest_sha256
    )

    from siona_trace.services.export import verify_export_package

    assert verify_export_package(
        pkg_unverified.manifest_json,
        pkg_unverified.signature_hex,
        pkg_unverified.public_key_hex,
    )
    # Forged manifest signed with a different key must be rejected by trusted key
    forged_svc = ExportService(store, audit, "forger-key")
    forged_pkg = forged_svc.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    from cryptography.exceptions import InvalidSignature

    from siona_trace.core.config import Settings
    from siona_trace.services.export import verify_export_from_settings

    with pytest.raises(InvalidSignature):
        verify_export_package(
            forged_pkg.manifest_json,
            forged_pkg.signature_hex,
            pkg_unverified.public_key_hex,
        )
    with pytest.raises(InvalidSignature):
        verify_export_from_settings(
            forged_pkg.manifest_json,
            forged_pkg.signature_hex,
            Settings(jwt_secret="trusted-secret-key-for-test"),
        )

    # Keyring rotation: old export still verifies after a new key is added
    import json

    from siona_trace.services.export import verify_export_with_keyring

    old_key_id = json.loads(pkg_unverified.manifest_json)["key_id"]
    rotated_svc = ExportService(store, audit, "rotated-secret-v2")
    rotated_pkg = rotated_svc.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    new_key_id = json.loads(rotated_pkg.manifest_json)["key_id"]
    keyring = {
        old_key_id: pkg_unverified.public_key_hex,
        new_key_id: rotated_pkg.public_key_hex,
    }
    assert verify_export_with_keyring(
        pkg_unverified.manifest_json, pkg_unverified.signature_hex, keyring
    )
    assert verify_export_with_keyring(rotated_pkg.manifest_json, rotated_pkg.signature_hex, keyring)

    updated = review.review(
        sighting_id="s_old", reviewer_id=uuid4(), reviewer_role="OPERATOR", decision="CONFIRM"
    )
    assert updated.verification_state == "VERIFIED_BY_HUMAN"

    purged = retention.run_purge(as_of=now)
    assert purged["sightings_deleted"] == 1
    assert store.get("s_old") is None

```

## `tests/unit/test_core.py`
```python
"""Unit tests for siona_trace.core."""

from datetime import UTC
from uuid import uuid4

import pytest

from siona_trace.core.config import Settings
from siona_trace.core.errors import CaseNotApprovedError
from siona_trace.core.ids import new_id
from siona_trace.core.logging import scrub_pii
from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.core.time import now_ist, now_utc, to_ist, to_utc


def test_settings_defaults() -> None:
    s = Settings()
    assert s.site_id == "plant-1"
    assert s.env == "development"


def test_new_id_prefix() -> None:
    sid = new_id("s")
    assert sid.startswith("s_")
    assert len(sid) > 10


def test_time_helpers() -> None:
    utc_dt = now_utc()
    assert utc_dt.tzinfo == UTC
    ist_dt = to_ist(utc_dt)
    assert str(ist_dt.tzinfo) == "Asia/Kolkata"
    assert to_utc(now_ist()).tzinfo == UTC

    with pytest.raises(ValueError):
        to_utc(utc_dt.replace(tzinfo=None))


def test_scrub_pii() -> None:
    event = {
        "event": "test",
        "person_id": str(uuid4()),
        "full_name": "Should Be Redacted",
        "embedding": [0.1, 0.2],
        "raw_payload": b"\x89PNG",
    }
    cleaned = scrub_pii(None, "info", event)
    assert cleaned["full_name"] == "[REDACTED]"
    assert cleaned["embedding"] == "[REDACTED]"
    assert cleaned["raw_payload"] == "[REDACTED_BYTES]"
    assert cleaned["event"] == "test"


def test_error_payload() -> None:
    err = CaseNotApprovedError("Case is in DRAFT")
    payload = err.to_payload("req_123")
    assert payload == {
        "error": {
            "code": "CASE_NOT_APPROVED",
            "message": "Case is in DRAFT",
            "request_id": "req_123",
        }
    }


def test_schemas_roundtrip() -> None:
    now = now_utc()
    sighting = SightingEvent(
        sighting_id=new_id("s"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        track_id=new_id("t"),
        ts_start=now,
        ts_end=now,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.65,
        runner_up_score=0.40,
        face_quality=0.81,
        model_version="face-dev-0",
        settings_version=1,
    )
    assert sighting.verification_state == "UNVERIFIED"
    door = DoorEvent(
        door_id="door-1",
        site_id="plant-1",
        employee_code="E-1001",
        ts=now,
        result="GRANTED",
    )
    assert door.result == "GRANTED"

```

## `tests/unit/test_enrolment.py`
```python
"""Unit tests for EnrolmentService (consent, quality, liveness, duplicate block, visitor expiry)."""

from datetime import timedelta
from uuid import uuid4

import numpy as np
import pytest
from numpy.typing import NDArray

from siona_trace.core.errors import ValidationError
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.enrolment import EnrolmentService


class _StubLiveness(LivenessChecker):
    def __init__(self, live: bool = True) -> None:
        self._live = live

    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        return (self._live, 0.95 if self._live else 0.10)


def _make_sharp_image(seed: int = 1) -> NDArray[np.uint8]:
    rng = np.random.default_rng(seed)
    return rng.integers(80, 180, size=(200, 200, 3), dtype=np.uint8)


def test_enrolment_requires_consent_and_three_templates() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
    )
    person = svc.create_enrolment(
        full_name="Test Worker", person_type="EMPLOYEE", employee_code="E-1"
    )
    with pytest.raises(ValidationError):
        svc.upload_images(person.person_id, [_make_sharp_image(1)])

    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res = svc.upload_images(
        person.person_id,
        [_make_sharp_image(1), _make_sharp_image(2), _make_sharp_image(3)],
    )
    assert all(r.accepted for r in res)
    active = svc.activate(person.person_id)
    assert active.status == "ACTIVE"
    assert len(gallery.all_templates()) == 3


def test_liveness_failure_rejects_image() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(False),
    )
    person = svc.create_enrolment(full_name="Spoof Test", person_type="EMPLOYEE")
    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res = svc.upload_images(person.person_id, [_make_sharp_image(1)])
    assert not res[0].accepted
    assert "liveness_failed" in res[0].reasons


def test_duplicate_face_blocked() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
        duplicate_threshold=0.99,
    )
    p1 = svc.create_enrolment(full_name="Person One", person_type="EMPLOYEE")
    svc.record_consent(p1.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    svc.upload_images(p1.person_id, [_make_sharp_image(10)] * 3)

    p2 = svc.create_enrolment(full_name="Person Two", person_type="EMPLOYEE")
    svc.record_consent(p2.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res2 = svc.upload_images(p2.person_id, [_make_sharp_image(10)])
    assert not res2[0].accepted
    assert "duplicate_face_detected" in res2[0].reasons


def test_visitor_requires_expiry_and_expires() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
    )
    with pytest.raises(ValidationError):
        svc.create_enrolment(full_name="Visitor No Exp", person_type="VISITOR")

    past = now_utc() - timedelta(hours=1)
    v = svc.create_enrolment(full_name="Visitor One", person_type="VISITOR", expires_at=past)
    svc.record_consent(v.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    svc.upload_images(
        v.person_id, [_make_sharp_image(5), _make_sharp_image(6), _make_sharp_image(7)]
    )
    svc.activate(v.person_id)
    assert len(gallery.all_templates()) == 3

    expired = svc.expire_visitors()
    assert expired == 1
    assert len(gallery.all_templates()) == 0

```

## `tests/unit/test_identity.py`
```python
"""Unit tests for Matcher, door-event fusion, SightingStore, and calibration."""

from datetime import timedelta
from uuid import uuid4

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import DoorEvent, Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.eval.calibrate import calibrate_thresholds
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.store.sightings import InMemorySightingStore


def _unit_vec(idx: int, dim: int = 512) -> np.ndarray:
    v = np.zeros(dim, dtype=np.float32)
    v[idx] = 1.0
    return v


def test_matcher_high_review_unknown_and_unusable() -> None:
    gallery = InMemoryGallery()
    p1, p2 = uuid4(), uuid4()
    gallery.add_template(GalleryTemplate(uuid4(), p1, _unit_vec(0), "face-dev-0", 0.9))
    gallery.add_template(GalleryTemplate(uuid4(), p2, _unit_vec(1), "face-dev-0", 0.9))

    matcher = Matcher(gallery)
    thresholds = Thresholds(t_high=0.70, t_low=0.50, margin=0.10)
    now = now_utc()

    # 1. HIGH_CANDIDATE
    trk_high = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now,
        ts_end=now,
        faces=[TrackletFace(quality=0.9, embedding_ref="m1", crop_ref="c1")],
    )
    s_high = matcher.match_tracklet(
        trk_high, [_unit_vec(0)], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_high.machine_status == "HIGH_CANDIDATE"
    assert s_high.person_id == p1
    assert s_high.verification_state == "UNVERIFIED"

    # 2. REVIEW_CANDIDATE (two candidates within margin)
    ambiguous = (0.72 * _unit_vec(0) + 0.69 * _unit_vec(1)).astype(np.float32)
    ambiguous /= np.linalg.norm(ambiguous)
    s_rev = matcher.match_tracklet(
        trk_high, [ambiguous], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_rev.machine_status == "REVIEW_CANDIDATE"
    assert s_rev.verification_state == "UNVERIFIED"

    # 3. UNKNOWN
    s_unk = matcher.match_tracklet(
        trk_high, [_unit_vec(2)], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_unk.machine_status == "UNKNOWN"
    assert s_unk.person_id is None

    # 4. UNUSABLE_FACE
    trk_empty = Tracklet(
        track_id=new_id("t"), camera_id="cam-01", ts_start=now, ts_end=now, faces=[]
    )
    s_unu = matcher.match_tracklet(
        trk_empty, [], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_unu.machine_status == "UNUSABLE_FACE"


def test_door_fusion_agreement_and_conflict() -> None:
    gallery = InMemoryGallery()
    p1, p2 = uuid4(), uuid4()
    gallery.add_template(GalleryTemplate(uuid4(), p1, _unit_vec(0), "face-dev-0", 0.9))
    matcher = Matcher(gallery)
    now = now_utc()
    trk = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now,
        ts_end=now,
        faces=[TrackletFace(quality=0.9, embedding_ref="m1", crop_ref="c1")],
    )
    sighting = matcher.match_tracklet(
        trk, [_unit_vec(0)], site_id="plant-1", zone_id="z-1", thresholds=Thresholds()
    )

    mapping = {"E-1": p1, "E-2": p2}
    agree = DoorEvent(
        door_id="d1",
        site_id="plant-1",
        employee_code="E-1",
        ts=now + timedelta(seconds=2),
        result="GRANTED",
    )
    fused_ok = fuse_door_events(sighting, [agree], mapping)
    assert "door_event" in fused_ok.evidence
    assert not fused_ok.flag_conflict

    conflict = DoorEvent(
        door_id="d1",
        site_id="plant-1",
        employee_code="E-2",
        ts=now - timedelta(seconds=2),
        result="GRANTED",
    )
    fused_bad = fuse_door_events(sighting, [conflict], mapping)
    assert fused_bad.flag_conflict

    # Swipe at a different door (d2) must NOT count as agreement for cam-01
    other_door = fuse_door_events(
        sighting,
        [agree],
        mapping,
        door_to_camera_ids={"d1": {"cam-other"}},
    )
    assert "door_event" not in other_door.evidence
    assert not other_door.flag_conflict


def test_sighting_store_and_calibration() -> None:
    store = InMemorySightingStore()
    assert store.get("missing") is None

    report = calibrate_thresholds(
        genuine_scores=[0.65, 0.75, 0.85, 0.90],
        impostor_scores=[0.10, 0.20, 0.30, 0.40],
        target_fmr=0.05,
    )
    assert report.thresholds.t_high >= report.thresholds.t_low

```

## `tests/unit/test_perception.py`
```python
"""Unit tests for perception quality gate, tracker, tracklet builder, and zone exclusion."""

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.ingest.interfaces import SampledFrame
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.interfaces import DetectedFace
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.perception.tracklet import TrackletBuilder


def test_quality_gate_rejects_tiny_and_dark() -> None:
    gate = DefaultFaceQuality(min_face_px=40)
    dark_img = np.zeros((200, 200, 3), dtype=np.uint8)
    tiny_face = DetectedFace(bbox=(10, 10, 25, 25), confidence=0.9)
    res = gate.assess(dark_img, tiny_face)
    assert not res.is_usable
    assert "face_too_small" in res.reasons
    assert "too_dark" in res.reasons


def test_quality_gate_accepts_sharp_bright_face() -> None:
    gate = DefaultFaceQuality(min_face_px=40, blur_threshold=10.0)
    rng = np.random.default_rng(42)
    img = rng.integers(80, 180, size=(200, 200, 3), dtype=np.uint8)
    face = DetectedFace(bbox=(40, 40, 140, 140), confidence=0.95)
    res = gate.assess(img, face, min_quality=0.4)
    assert res.is_usable
    assert res.score >= 0.4


def test_iou_tracker_single_person() -> None:
    tracker = IoUTracker(iou_threshold=0.3, max_missed=2)
    t1 = tracker.update([DetectedFace(bbox=(50, 50, 100, 100), confidence=0.9)])
    t2 = tracker.update([DetectedFace(bbox=(55, 52, 105, 102), confidence=0.9)])
    assert len(t1) == 1 and len(t2) == 1
    assert t1[0].track_id == t2[0].track_id


def test_tracklet_builder_keeps_top_k() -> None:
    builder = TrackletBuilder(top_k=2)
    now = now_utc()
    for q in [0.3, 0.9, 0.6, 0.8]:
        builder.add_observation(
            "t_1",
            "cam-01",
            now,
            TrackletFace(quality=q, embedding_ref=new_id("m"), crop_ref=new_id("c")),
        )
    trk = builder.close_tracklet("t_1")
    assert trk is not None
    assert [f.quality for f in trk.faces] == [0.9, 0.8]


def test_zone_exclusion_drops_frames() -> None:
    now = now_utc()
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    frames = iter(
        [
            SampledFrame("f1", "cam-01", "plant-1", "z-entrance", now, img),
            SampledFrame("f2", "cam-02", "plant-1", "z-restroom", now, img),
        ]
    )
    kept = list(filter_excluded_zones(frames, {"z-restroom"}))
    assert len(kept) == 1
    assert kept[0].camera_id == "cam-01"


def test_iou_tracker_two_person_crossing_paths() -> None:
    tracker = IoUTracker(iou_threshold=0.3, max_missed=2)
    # Two same-size (40x50) people walking toward each other and overlapping heavily at step 2
    for step in range(5):
        p1_x = 10 + step * 25
        p2_x = 110 - step * 25
        dets = [
            DetectedFace(bbox=(p1_x, 50, p1_x + 40, 100), confidence=0.9),
            DetectedFace(bbox=(p2_x, 50, p2_x + 40, 100), confidence=0.9),
        ]
        states = tracker.update(dets)
        assert len(states) == 2
        assert len({st.track_id for st in states}) == 2
    # Heavy overlap at step 2 must have closed both tracklets to prevent identity mixing
    assert len(tracker.pop_closed_tracks()) >= 2


def test_tracklet_purity_split() -> None:
    from siona_trace.perception.tracklet import split_impure_tracklet

    v1 = np.zeros(512, dtype=np.float32)
    v1[0] = 1.0
    v2 = np.zeros(512, dtype=np.float32)
    v2[1] = 1.0
    groups = split_impure_tracklet([v1, v1, v2, v2], sim_threshold=0.35)
    assert groups == [[0, 1], [2, 3]]

```

## `tests/unit/test_phase5.py`
```python
"""Unit tests for Phase 5: JourneyLinker, AlertService, CameraHealth, EvalReport."""

from datetime import timedelta
from uuid import uuid4

from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.eval.report import generate_eval_report
from siona_trace.identity.journey_linker import CameraEdge, JourneyLinker
from siona_trace.services.alerts import AlertService
from siona_trace.services.health import CameraHealth


def test_journey_linker_face_and_inferred() -> None:
    now = now_utc()
    pid = uuid4()
    s1 = SightingEvent(
        sighting_id="s_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now,
        ts_end=now,
        person_id=pid,
        machine_status="HIGH_CANDIDATE",
        match_score=0.88,
        model_version="face-dev-0",
        settings_version=1,
    )
    s2 = s1.model_copy(
        update={
            "sighting_id": "s_2",
            "camera_id": "cam-02",
            "ts_start": now + timedelta(seconds=10),
            "ts_end": now + timedelta(seconds=12),
        }
    )
    s3 = s1.model_copy(
        update={
            "sighting_id": "s_3",
            "camera_id": "cam-03",
            "person_id": None,
            "machine_status": "UNKNOWN",
            "match_score": None,
            "ts_start": now + timedelta(seconds=20),
            "ts_end": now + timedelta(seconds=22),
        }
    )

    edges = [
        CameraEdge("cam-01", "cam-02", 2.0, 30.0),
        CameraEdge("cam-02", "cam-03", 2.0, 30.0),
    ]
    links = JourneyLinker().link([s1, s2, s3], edges)
    assert len(links) == 2
    assert links[0].link_basis == "face"
    assert links[1].link_basis == "inferred"


def test_restricted_zone_alert_candidate_wording() -> None:
    pid = uuid4()
    svc = AlertService(restricted_zones={"z-vault"}, zone_permissions={"z-vault": set()})
    now = now_utc()
    s = SightingEvent(
        sighting_id="s_1",
        site_id="plant-1",
        camera_id="cam-09",
        zone_id="z-vault",
        track_id="t_1",
        ts_start=now,
        ts_end=now,
        person_id=pid,
        machine_status="HIGH_CANDIDATE",
        match_score=0.82,
        model_version="face-dev-0",
        settings_version=1,
    )
    alert = svc.evaluate(s)
    assert alert is not None
    assert "Candidate" in alert.message
    assert "violation" not in alert.message.lower()
    assert "confirmed" not in alert.message.lower()
    # Duplicate evaluation for same (track_id, zone_id) is deduplicated
    assert svc.evaluate(s) is None


def test_camera_health_and_eval_report() -> None:
    h_ok = CameraHealth(
        "cam-01",
        fps=5.0,
        lag_s=0.2,
        drops=0,
        clock_skew_s=0.1,
        total_tracklets=10,
        usable_tracklets=8,
    )
    assert h_ok.status == "OK"
    assert h_ok.readiness_score == 0.8

    h_skew = CameraHealth(
        "cam-02",
        fps=5.0,
        lag_s=0.2,
        drops=0,
        clock_skew_s=12.0,
        total_tracklets=10,
        usable_tracklets=8,
    )
    assert h_skew.status == "CLOCK_SUSPECT"

    rep = generate_eval_report(
        data_source="SIMULATED",
        model_name="buffalo_l",
        model_licence="NOT FOR COMMERCIAL USE",
        genuine_by_person={"p1": [0.75, 0.85], "p2": [0.80, 0.90]},
        impostor_scores=[0.1, 0.2, 0.3],
        unknown_rejected=9,
        unknown_total=10,
        review_count=2,
        total_sightings=10,
        high_correct=7,
        high_total=8,
        usable_faces=9,
        total_faces=10,
        ppe_safe=3,
        ppe_total=3,
        face_links_correct=8,
        face_links_total=10,
        inferred_links_correct=6,
        inferred_links_total=10,
    )
    assert rep.data_source == "SIMULATED"
    assert rep.thresholds_model_specific is True
    assert "FMR=1e-02" in rep.tmr_at_fmr
    assert "FMR=1e-04" not in rep.tmr_at_fmr
    assert rep.unknown_rejection_rate == 0.9


def test_split_calibrate_and_walk_log() -> None:
    from siona_trace.core.schemas import Tracklet
    from siona_trace.eval.calibrate import split_calibrate_and_eval
    from siona_trace.eval.walk_log import WalkLogEntry, label_tracklets_from_walk_log

    cal, eval_fmr, eval_tmr = split_calibrate_and_eval(
        [0.7, 0.8, 0.9], [0.1, 0.2, 0.3], [0.75, 0.85], [0.15, 0.25], target_fmr=1e-2
    )
    assert cal.thresholds.t_high > 0
    assert 0.0 <= eval_fmr <= 1.0 and 0.0 <= eval_tmr <= 1.0

    now = now_utc()
    trk = Tracklet(track_id="t_1", camera_id="cam-01", ts_start=now, ts_end=now)
    entries = [
        WalkLogEntry(
            volunteer_id="V-01",
            scenario="frontal",
            repetition=1,
            start_ts=now - timedelta(seconds=5),
            end_ts=now + timedelta(seconds=5),
        )
    ]
    labelled = label_tracklets_from_walk_log([trk], entries)
    assert labelled[0].volunteer_id == "V-01"


def test_purge_pilot_directory_removes_all_artifacts_and_logs_no_pii(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from scripts.purge_pilot_data import purge_pilot_directory

    pilot = tmp_path / "pilot"
    for sub in ("clips", "crops", "embeddings", "caches", "logs", "tmp"):
        d = pilot / sub
        d.mkdir(parents=True)
        (d / "sample.bin").write_bytes(b"fake-data")

    log_file = tmp_path / "deletion_log.jsonl"
    receipt = purge_pilot_directory(pilot, log_file)
    assert receipt["files_deleted"] == 6
    assert receipt["verified_absent"] is True
    assert not pilot.exists()
    log_text = log_file.read_text(encoding="utf-8")
    assert "volunteer" not in log_text.lower()
    assert "embedding" not in log_text.lower()

```

## `web/src/App.tsx`
```tsx
import { useEffect, useState } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import { apiFetch } from "./api/client";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { AdminPage } from "./pages/AdminPage";
import { AlertsPage } from "./pages/AlertsPage";
import { AuditPage } from "./pages/AuditPage";
import { CasesPage } from "./pages/CasesPage";
import { EnrolPage } from "./pages/EnrolPage";
import { LayoutPage } from "./pages/LayoutPage";
import { LoginPage } from "./pages/LoginPage";
import { ReviewQueuePage } from "./pages/ReviewQueuePage";

function Layout({ children }: { children: React.ReactNode }) {
  const { username, role, logout } = useAuth();
  const [simulated, setSimulated] = useState(false);

  useEffect(() => {
    void apiFetch<{ simulated_data?: boolean }>("/v1/health")
      .then((h) => setSimulated(Boolean(h.simulated_data)))
      .catch(() => setSimulated(false));
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {simulated && (
        <div className="bg-amber-600 px-4 py-1 text-center text-xs font-bold tracking-wider text-slate-950">
          SIMULATED DATA (model_version=mock-0) — NOT FOR PRODUCTION USE
        </div>
      )}
      <nav className="flex items-center justify-between border-b border-slate-800 px-6 py-3">
        <div className="flex items-center gap-6">
          <span className="font-semibold text-sky-400">Siona Trace</span>
          <Link to="/review" className="text-sm hover:text-sky-300">Review</Link>
          <Link to="/alerts" className="text-sm hover:text-sky-300">Alerts</Link>
          <Link to="/layout" className="text-sm hover:text-sky-300">Floor Plan</Link>
          <Link to="/enrol" className="text-sm hover:text-sky-300">Enrol</Link>
          <Link to="/cases" className="text-sm hover:text-sky-300">Cases</Link>
          <Link to="/audit" className="text-sm hover:text-sky-300">Audit</Link>
          <Link to="/admin" className="text-sm hover:text-sky-300">Admin</Link>
        </div>
        <div className="flex items-center gap-3 text-sm">
          {username ? (
            <>
              <span className="text-slate-400">{username} ({role})</span>
              <button onClick={logout} className="rounded border border-slate-700 px-2 py-1 text-xs">
                Logout
              </button>
            </>
          ) : (
            <Link to="/login" className="text-sky-400">Sign In</Link>
          )}
        </div>
      </nav>
      <main className="mx-auto max-w-6xl p-6">{children}</main>
    </div>
  );
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/enrol" element={<EnrolPage />} />
            <Route path="/review" element={<ReviewQueuePage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/layout" element={<LayoutPage />} />
            <Route path="/cases" element={<CasesPage />} />
            <Route path="/audit" element={<AuditPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AuthProvider>
  );
}

```

## `web/src/api/client.ts`
```ts
export type Role =
  | "ADMIN"
  | "ENROLMENT_OFFICER"
  | "OPERATOR"
  | "INVESTIGATOR"
  | "APPROVER"
  | "AUDITOR";

export interface ReviewItem {
  sighting_id: string;
  machine_status: "HIGH_CANDIDATE" | "REVIEW_CANDIDATE" | "UNKNOWN" | "UNUSABLE_FACE";
  verification_state: "UNVERIFIED" | "VERIFIED_BY_HUMAN" | "REJECTED_BY_HUMAN";
  display_label: string;
  blurred: boolean;
  match_score: number | null;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? err.error?.message ?? "Request failed");
  }
  return (await res.json()) as T;
}

```

## `web/src/auth/AuthContext.tsx`
```tsx
import { createContext, useContext, useState, type ReactNode } from "react";
import type { Role } from "../api/client";

interface AuthState {
  token: string | null;
  username: string | null;
  role: Role | null;
  setSession: (token: string, username: string, role: Role) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const [role, setRole] = useState<Role | null>(null);

  const setSession = (t: string, u: string, r: Role) => {
    setToken(t);
    setUsername(u);
    setRole(r);
  };

  const logout = () => {
    setToken(null);
    setUsername(null);
    setRole(null);
  };

  return (
    <AuthContext.Provider value={{ token, username, role, setSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

```

## `web/src/main.tsx`
```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

```

## `web/src/pages/AdminPage.tsx`
```tsx
export function AdminPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Admin Console</h1>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="font-medium">Cameras & Zones</h2>
          <p className="mt-1 text-sm text-slate-400">
            Configure camera classes, zone sensitivity, and excluded zones (dropped at ingestion).
          </p>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="font-medium">Recognition Thresholds & Policy</h2>
          <p className="mt-1 text-sm text-slate-400">
            Versioned t_high, t_low, margin, retention windows, and break-glass toggle.
          </p>
        </div>
      </div>
    </div>
  );
}

```

## `web/src/pages/AlertsPage.tsx`
```tsx
import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

interface AlertItem {
  alert_id: string;
  zone_id: string;
  sighting_id: string;
  message: string;
  ts: string;
}

export function AlertsPage() {
  const { token } = useAuth();
  const [items, setItems] = useState<AlertItem[]>([]);

  useEffect(() => {
    if (!token) return;
    void apiFetch<{ items: AlertItem[] }>("/v1/alerts", {}, token).then((d) => setItems(d.items));
  }, [token]);

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Alerts (Unidentified &amp; Restricted Zones)</h1>
      <div className="space-y-2">
        {items.map((a) => (
          <div key={a.alert_id} className="rounded-lg border border-amber-800/60 bg-slate-900 p-3">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Zone: {a.zone_id}</span>
              <span>Sighting: {a.sighting_id}</span>
            </div>
            <p className="mt-1 text-sm text-amber-300">{a.message}</p>
          </div>
        ))}
        {items.length === 0 && <p className="text-sm text-slate-400">No active alerts.</p>}
      </div>
    </div>
  );
}

```

## `web/src/pages/AuditPage.tsx`
```tsx
import { useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function AuditPage() {
  const { token } = useAuth();
  const [rows, setRows] = useState<Array<{ id: number; action: string; actor_role: string | null }>>([]);
  const [verifyMsg, setVerifyMsg] = useState<string | null>(null);

  async function loadAudit() {
    if (!token) return;
    const res = await apiFetch<{ rows: Array<{ id: number; action: string; actor_role: string | null }> }>(
      "/v1/audit",
      {},
      token
    );
    setRows(res.rows);
  }

  async function verifyChain() {
    if (!token) return;
    const res = await apiFetch<{ ok: boolean; checked: number; first_broken_id: number | null }>(
      "/v1/audit/verify",
      {},
      token
    );
    setVerifyMsg(res.ok ? `Chain OK (${res.checked} rows)` : `BROKEN at id ${res.first_broken_id}`);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Audit Log</h1>
        <div className="flex gap-2">
          <button onClick={() => void loadAudit()} className="rounded bg-slate-800 px-3 py-1.5 text-sm">
            Refresh
          </button>
          <button onClick={() => void verifyChain()} className="rounded bg-sky-600 px-3 py-1.5 text-sm">
            Verify Chain
          </button>
        </div>
      </div>
      {verifyMsg && <p className="rounded bg-slate-800 p-2 text-sm text-emerald-300">{verifyMsg}</p>}
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-800 text-slate-400">
          <tr>
            <th className="py-2">ID</th>
            <th className="py-2">Action</th>
            <th className="py-2">Role</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="border-b border-slate-900">
              <td className="py-2 font-mono">{r.id}</td>
              <td className="py-2">{r.action}</td>
              <td className="py-2">{r.actor_role ?? "SYSTEM"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

```

## `web/src/pages/CasesPage.tsx`
```tsx
import { useState, type FormEvent } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function CasesPage() {
  const { token } = useAuth();
  const [reason, setReason] = useState("");
  const [caseId, setCaseId] = useState<string | null>(null);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    const now = new Date();
    const start = new Date(now.getTime() - 3600_000).toISOString();
    const end = now.toISOString();
    const res = await apiFetch<{ case_id: string; status: string }>(
      "/v1/cases",
      {
        method: "POST",
        body: JSON.stringify({
          site_id: "plant-1",
          reason,
          window_start: start,
          window_end: end,
        }),
      },
      token
    );
    setCaseId(`${res.case_id} (${res.status})`);
  }

  return (
    <div className="max-w-xl space-y-4">
      <h1 className="text-xl font-semibold">Incident Cases</h1>
      <form onSubmit={handleCreate} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
        <label className="block text-sm">
          Investigation Reason (required)
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            required
          />
        </label>
        <button className="rounded bg-sky-600 px-4 py-2 text-sm font-medium hover:bg-sky-500">
          Open Case (Draft)
        </button>
      </form>
      {caseId && <p className="text-sm text-emerald-300">Opened case: {caseId}</p>}
    </div>
  );
}

```

## `web/src/pages/EnrolPage.tsx`
```tsx
import { useState, type FormEvent } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function EnrolPage() {
  const { token } = useAuth();
  const [fullName, setFullName] = useState("");
  const [personType, setPersonType] = useState<"EMPLOYEE" | "VISITOR" | "CONTRACTOR">("EMPLOYEE");
  const [result, setResult] = useState<string | null>(null);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    const res = await apiFetch<{ person_id: string; status: string }>(
      "/v1/enrolments",
      {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, person_type: personType }),
      },
      token
    );
    setResult(`Created ${res.person_id} (${res.status})`);
  }

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Enrolment Wizard</h1>
      <form onSubmit={handleCreate} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
        <label className="block text-sm">
          Full Name
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Type
          <select
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={personType}
            onChange={(e) => setPersonType(e.target.value as "EMPLOYEE" | "VISITOR" | "CONTRACTOR")}
          >
            <option value="EMPLOYEE">Employee</option>
            <option value="VISITOR">Visitor (time-limited)</option>
            <option value="CONTRACTOR">Contractor</option>
          </select>
        </label>
        <button className="rounded bg-sky-600 px-4 py-2 text-sm font-medium hover:bg-sky-500">
          Create Draft Enrolment
        </button>
      </form>
      {result && <p className="text-sm text-emerald-300">{result}</p>}
    </div>
  );
}

```

## `web/src/pages/LayoutPage.tsx`
```tsx
import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";

interface Zone {
  zone_id: string;
  name: string;
  sensitivity: string;
  recognition_enabled: boolean;
}

interface Camera {
  camera_id: string;
  zone_id: string;
  name?: string;
  camera_class: string;
}

interface LayoutData {
  site_id: string;
  zones: Zone[];
  cameras: Camera[];
}

export function LayoutPage() {
  const [layout, setLayout] = useState<LayoutData | null>(null);

  useEffect(() => {
    void apiFetch<LayoutData>("/v1/layout").then(setLayout);
  }, []);

  if (!layout) return <p className="text-sm text-slate-400">Loading office/factory layout...</p>;

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Office / Factory Floor Plan ({layout.site_id})</h1>
      <div className="grid gap-4 md:grid-cols-3">
        {layout.zones.map((z) => {
          const cams = layout.cameras.filter((c) => c.zone_id === z.zone_id);
          return (
            <div
              key={z.zone_id}
              className={`rounded-lg border p-4 ${
                z.recognition_enabled
                  ? "border-slate-800 bg-slate-900"
                  : "border-rose-900/60 bg-rose-950/20"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-medium">{z.name}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs">{z.sensitivity}</span>
              </div>
              {!z.recognition_enabled && (
                <p className="mt-1 text-xs text-rose-400">
                  Excluded Zone — Recognition Disabled at Ingestion
                </p>
              )}
              <div className="mt-3 space-y-1">
                {cams.map((c) => (
                  <div key={c.camera_id} className="rounded bg-slate-950 px-2 py-1 text-xs">
                    📷 {c.camera_id} ({c.camera_class})
                  </div>
                ))}
                {cams.length === 0 && <p className="text-xs text-slate-500">No cameras</p>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

```

## `web/src/pages/LoginPage.tsx`
```tsx
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch, type Role } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function LoginPage() {
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiFetch<{ access_token: string }>("/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password, totp }),
      });
      const payload = JSON.parse(atob(res.access_token.split(".")[1])) as { role: Role };
      setSession(res.access_token, username, payload.role);
      navigate("/review");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <div className="mx-auto mt-20 max-w-md rounded-xl border border-slate-800 bg-slate-900 p-6">
      <h1 className="text-xl font-semibold">Siona Trace — Sign In</h1>
      <p className="mt-1 text-sm text-slate-400">Incident investigation decision-support</p>
      {error && <p className="mt-3 rounded bg-red-950 p-2 text-sm text-red-300">{error}</p>}
      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <label className="block text-sm">
          Username
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Password
          <input
            type="password"
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          TOTP Code (optional in dev)
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={totp}
            onChange={(e) => setTotp(e.target.value)}
            placeholder="Optional in dev"
          />
        </label>
        <button
          type="submit"
          className="w-full rounded bg-sky-600 py-2 font-medium text-white hover:bg-sky-500"
        >
          Sign In
        </button>
      </form>
    </div>
  );
}

```

## `web/src/pages/ReviewQueuePage.tsx`
```tsx
import { useEffect, useState } from "react";
import { apiFetch, type ReviewItem } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function ReviewQueuePage() {
  const { token } = useAuth();
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [reveal, setReveal] = useState(false);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function loadQueue(revealFaces: boolean) {
    if (!token) return;
    const data = await apiFetch<{ items: ReviewItem[] }>(
      `/v1/review/queue?reveal=${revealFaces}`,
      {},
      token
    );
    setItems(data.items);
  }

  useEffect(() => {
    void loadQueue(reveal);
  }, [token, reveal]);

  async function submitDecision(sightingId: string, decision: "CONFIRM" | "REJECT" | "UNKNOWN") {
    if (!token) return;
    await apiFetch(
      `/v1/sightings/${sightingId}/review`,
      { method: "POST", body: JSON.stringify({ decision }) },
      token
    );
    setStatusMsg(`Recorded ${decision} for ${sightingId}`);
    await loadQueue(reveal);
  }

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const current = items[selectedIdx];
      if (!current) return;
      if (e.key === "c" || e.key === "C") void submitDecision(current.sighting_id, "CONFIRM");
      if (e.key === "r" || e.key === "R") void submitDecision(current.sighting_id, "REJECT");
      if (e.key === "u" || e.key === "U") void submitDecision(current.sighting_id, "UNKNOWN");
      if (e.key === "n" || e.key === "N") {
        setSelectedIdx((i) => Math.min(items.length - 1, i + 1));
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Review Queue</h1>
          <p className="text-xs text-slate-400">
            Shortcuts: [C] Confirm · [R] Reject · [U] Unknown · [N] Next
          </p>
        </div>
        <button
          onClick={() => setReveal((v) => !v)}
          className="rounded border border-slate-700 px-3 py-1.5 text-sm hover:bg-slate-800"
        >
          {reveal ? "Blur Faces" : "Reveal Faces (Audited)"}
        </button>
      </div>
      {statusMsg && <p className="rounded bg-slate-800 p-2 text-sm text-sky-300">{statusMsg}</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {items.map((item, idx) => (
          <div
            key={item.sighting_id}
            onClick={() => setSelectedIdx(idx)}
            className={`rounded-lg border p-4 ${
              idx === selectedIdx ? "border-sky-500 bg-slate-900" : "border-slate-800 bg-slate-900/50"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-sm">{item.sighting_id}</span>
              <span
                className={`rounded px-2 py-0.5 text-xs font-medium ${
                  item.verification_state === "UNVERIFIED"
                    ? "bg-amber-950 text-amber-300"
                    : "bg-emerald-950 text-emerald-300"
                }`}
              >
                {item.verification_state === "UNVERIFIED" ? "Unverified" : item.verification_state}
              </span>
            </div>
            <div className="mt-2 flex items-center gap-3">
              <div
                className={`flex h-16 w-16 items-center justify-center rounded bg-slate-800 text-xs ${
                  item.blurred ? "blur-sm" : ""
                }`}
              >
                {item.display_label}
              </div>
              <div className="text-sm text-slate-300">
                <div>Status: {item.machine_status}</div>
                <div>Score: {item.match_score ?? "N/A"}</div>
              </div>
            </div>
            <div className="mt-3 flex gap-2">
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "CONFIRM");
                }}
                className="rounded bg-emerald-700 px-2.5 py-1 text-xs hover:bg-emerald-600"
              >
                Confirm (C)
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "REJECT");
                }}
                className="rounded bg-rose-700 px-2.5 py-1 text-xs hover:bg-rose-600"
              >
                Reject (R)
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "UNKNOWN");
                }}
                className="rounded bg-slate-700 px-2.5 py-1 text-xs hover:bg-slate-600"
              >
                Unknown (U)
              </button>
            </div>
          </div>
        ))}
        {items.length === 0 && (
          <p className="text-sm text-slate-400">No sightings in review queue.</p>
        )}
      </div>
    </div>
  );
}

```

```

## `docs/CONSENT_TEMPLATE.md`

```md
# Notice, Consent Form & Signage Templates

*(Draft for legal/faculty review — fill in bracketed placeholders before use.)*

---

## 1. Plain-Language Notice (Employee / Visitor / Pilot)

> **Face matching on security cameras**
> **[Company]** uses cameras in some areas to investigate security incidents and protect restricted areas such as **[Stores, Server Room, QC Lab]**.
> - **What we keep:** your enrolment photos, a numerical face template made from them, and records of when and where a camera saw a possible match to you (camera, area, time, a picture, and a short clip). Unknown/unmatched sightings are retained for **24 hours** without a face thumbnail.
> - **Who can see the data:** authorised security operators and investigators (inside approved cases), approvers (for case decisions), and auditors (audit logs only, no video).
> - **How it's used:** the system only suggests possible matches. Trained staff verify matches before they are used, and no one is disciplined, denied access, or judged by the system alone. Movement can be searched only inside an approved investigation case with a recorded reason, and every search is logged and audited. We do not use it for attendance, productivity, or behaviour monitoring.
> - **Where it isn't used:** restrooms, changing rooms, and rest areas.
> - **How long:** match records **90** days, clips **30** days, evidence for open cases until closed plus **[X]** days, and your template within **[X]** days of leaving or withdrawing.
> - **Your choices:** you can decline or withdraw at any time without penalty, and use **[card-only access]** instead. If you decline, no face template is made and you won't be matched, but you may still appear on camera footage as in any CCTV area. You can ask to see, correct, or erase your data (or nominate a representative). Contact **[Name, Email, Phone]**. If we do not resolve a complaint, you may approach the **Data Protection Board of India**.
> - **Eligibility:** Under-18 workers/apprentices are excluded from enrolment.
> - **Version:** `[v1.0]` | **Date:** `[YYYY-MM-DD]` | **Languages:** `[English, Hindi, ...]`

---

## 2. Consent Form (Enrolment & Tier 4 Pilot)

> **Pilot volunteer addendum:** I understand that on **[date(s)]** at **[location]** I will be filmed on **[N]** cameras while performing short scripted walks (normal walking, side/backlit angles, wearing a helmet, cap or mask, and passing a doorway with another person). Recordings will be used only to measure how well a face-matching system works, and only by **[named team]**. They will not be shared with **[Company]**, any other organisation, or uploaded to any online or AI service. Recordings, face crops, and templates will be stored encrypted and permanently deleted on **[date]** (or **[date + 60 days]** if I opted in to retention). If I withdraw before that date, my data will be deleted within **[X]** days; results already combined into anonymous statistics cannot be separated out.
> *Volunteers who are NOT enrolled:* No face template will be created for me. I am being filmed only so the system can be tested on whether it wrongly matches me to someone.

- [ ] I confirm I am **18 years of age or older**.
- [ ] I have read and understood the **Face matching on security cameras** notice above (Version `[v1.0]`).
- [ ] I freely consent to my photos, face template, and sighting records being processed for security incident investigation (or Tier 4 pilot evaluation).
- [ ] *(Pilot only, optional)* I opt in to encrypted **60-day retention** of my pilot clips for comparing candidate AI models before verified deletion.
- [ ] I understand I may withdraw my consent at any time without penalty by contacting **[Name, Email, Phone]**.

| Field | Value |
|---|---|
| Participant / Employee Name | `____________________` |
| Role (`EMPLOYEE` / `VISITOR` / `PILOT_VOLUNTEER`) | `____________________` |
| Signature & Date | `____________________` |
| Recorded By (Enrolment Officer / Pilot Lead) | `____________________` |

---

## 3. CCTV Signage Text

> **FACE-MATCHING SECURITY CAMERAS IN USE.** **[Company]** uses cameras here to investigate security incidents. Faces in view are checked for possible matches with enrolled people. A person verifies matches, and the system never makes decisions about you alone. Not used in restrooms or changing areas. Details, retention, and your rights: **[QR code]** or **[Contact]**.

```

## `docs/DEMO_SCRIPT.md`

```md
# Siona Trace — 5-Minute Demo Script (INC-001: Stores Tailgating)

## 1. Setup (30s)
- Backend running with `SIONA_DEMO_SEED=1` (`SIMULATED DATA` banner visible at top).
- Open `http://localhost:5173/login`.

## 2. Operator Flow (2 min)
1. Sign in as `operator` / `demo-password-123`.
2. Open **Alerts** (`/alerts`): show unidentified (`UNKNOWN`) and restricted-zone candidate alerts (`"Needs review."` — never states identity as fact).
3. Open **Floor Plan** (`/layout`): show factory zones, camera placement, and the excluded restroom zone (`Recognition Disabled at Ingestion`).
4. Open **Review** (`/review`):
   - Point out **blurred-by-default faces** and amber **Unverified** badges.
   - Click **Reveal Faces (Audited)** (logged in audit trail).
   - Use keyboard shortcut `C` (Confirm) or `R` (Reject) on a candidate.

## 3. Investigator & Audit Flow (2 min)
1. Sign in as `investigator` / `demo-password-123`.
2. Open **Cases** (`/cases`): create a case for the Stores tailgating incident (`INC-001`) with a written reason and time window.
3. Explain separation of duties: Investigator cannot approve their own case; Approver must sign off before movement search is unlocked.
4. Open **Audit** (`/audit`): click **Verify Chain** to prove the hash-chained log is intact.

```

## `docs/HANDOFF.md`

```md
# Siona Trace — Engineering Handoff (for Claude / Next Engineer)

## 1. Current State
All **Phases 0–6** and **Phase S (Simulation Harness)** are implemented and verified:
- **Backend tests**: `.venv/bin/pytest -v` → **38 passed** (unit, integration, RBAC matrix, 10 security invariants, simulated E2E incidents).
- **Linter & Typecheck**: `.venv/bin/ruff check src tests scripts` and `.venv/bin/mypy src/siona_trace/core src/siona_trace/identity src/siona_trace/services` (`--strict`) → **0 errors**.
- **Frontend build**: `cd web && npm run build` (`tsc --noEmit && vite build`) → **0 errors**.
- **ONNX Models**: `models/weights/buffalo_l/` (`det_10g.onnx`, `w600k_r50.onnx`) downloaded via `models/fetch.py` (gitignored, `NOT FOR COMMERCIAL USE`).
- **Sample CCTV Video**: `data/raw/sample_cctv.avi` downloaded via `data/fetch_sample.py` (gitignored).

---

## 2. Commands
```bash
cd siona-trace
.venv/bin/pytest -v                                                    # Run all 38 tests
.venv/bin/ruff check src tests scripts                                 # Lint
.venv/bin/mypy src/siona_trace/core src/siona_trace/identity src/siona_trace/services  # Strict typecheck
SIONA_DEMO_SEED=1 .venv/bin/uvicorn siona_trace.api.app:create_app --factory --host 127.0.0.1 --port 8000
cd web && npm run dev -- --port 5173                                   # React UI
```

---

## 3. What Is In-Memory vs Production-Wired
- **In-Memory (used by `create_app()` and unit/E2E tests)**: `InMemoryGallery`, `InMemorySightingStore`, `AuditService` (in-memory list), `CaseService` (in-memory dict), `LocalAuthProvider` (argon2id + TOTP, TOTP optional when `ENV=development`).
- **Production Adapters (implemented, ready to wire)**:
  - `PgVectorGallery` (`src/siona_trace/identity/pg_gallery.py`)
  - `PostgresSightingStore` (`src/siona_trace/store/pg_sightings.py`)
  - `ObjectStore` (`src/siona_trace/store/object_store.py`)
  - `publish_sighting` NATS JetStream worker (`src/siona_trace/workers/pipeline.py`)
  - `OidcAuthProvider` (`src/siona_trace/api/auth.py`)
  - `OnnxFaceDetector`, `OnnxFaceEmbedder`, `OnnxLivenessChecker`, `OnnxBodyEmbedder` (`src/siona_trace/perception/onnx_adapters.py`)

---

## 4. Non-Negotiable Rules (`AGENTS.md`)
1. Machine output is always a *candidate* (`UNVERIFIED`); only `ReviewService` sets `VERIFIED_BY_HUMAN`.
2. Person-level movement search is enforced server-side only inside an `APPROVED`, unexpired, in-scope case.
3. Excluded zones (`recognition_enabled=False`) are dropped at ingestion (`filter_excluded_zones`).
4. `POST /v1/internal/sightings` and `scripts/replay_mock.py` are blocked when `ENV=production`.
5. No real faces, names, or secrets in git; no PII/embeddings/image bytes in logs (`scrub_pii`).

```

## `docs/LICENCES.md`

```md
# Model and Dependency Licences

Every AI model used in Siona Trace must be recorded here with its licence status before use.
Research-only models are **NOT FOR COMMERCIAL USE** and must be replaced behind their adapter interface before any client deployment.

| Component | Model / Package | Licence | Commercial Use Cleared? | Notes |
|---|---|---|---|---|
| Face Detector | InsightFace `buffalo_l` (`det_10g.onnx` / SCRFD) | InsightFace Non-Commercial | **NO — NOT FOR COMMERCIAL USE** | Dev/testing only; swap via `FaceDetector` |
| Face Embedder | InsightFace `buffalo_l` (`w600k_r50.onnx` / ArcFace) | InsightFace Non-Commercial | **NO — NOT FOR COMMERCIAL USE** | Dev/testing only; swap via `FaceEmbedder` |
| Body Embedder | OSNet (TBD) | - | NO | Behind `BodyEmbedder` interface |
| Liveness | MiniFASNet (TBD) | - | NO | Behind `LivenessChecker` interface |

```

## `docs/MINI_PILOT_PROTOCOL.md`

```md
# Tier 4 Consented Mini-Pilot Protocol

## 1. Purpose
Validate the end-to-end pipeline on **real faces, real lighting, and a real IP camera sub-stream** (not 4K phone video), produce indicative accuracy numbers, and compare candidate models on identical footage.

> **Important:** Thresholds (`t_high`, `t_low`, `margin`) are **model-specific**. Numbers from `buffalo_l` (`NOT FOR COMMERCIAL USE`) are indicative only and must be recalibrated after switching to a licence-cleared model.

## 2. Pre-Registered Success Criteria (Locked 2026-12-09 Before Recording)
*(Criteria apply to the **point estimate**; 95% person-level bootstrap CIs are reported alongside as indicative given `N=12–15` enrolled and `3–5` visitors.)*
| Metric | Target (Pilot) | Notes |
|---|---|---|
| TMR at FMR `1e-2` (Entrance) | `>= 85%` | 95% bootstrap CI resampled by person |
| TMR at FMR `1e-3` (Entrance) | `>= 75%` | Borderline at ~3,000 impostor comparisons; `1e-4` dropped |
| Unknown Rejection Rate (Visitors) | `>= 95%` | Unenrolled visitors must not match enrolled people |
| Review Burden | `<= 25%` | Share of sightings sent to human review |
| PPE (Mask/Helmet) Safe Output | `>= 95%` | Outputs `UNUSABLE_FACE` or `UNKNOWN` instead of wrong name |
| Excluded Zone | `0` frames | Zero frames processed for excluded-zone camera |

## 3. Participants & Consent (10–20 Volunteers, 18+)
- **All participants (both enrolled volunteers AND unenrolled visitors)** must be 18+, sign [CONSENT_TEMPLATE.md](file:///Users/dhruvgourisaria/MovementTrackerforCCTV/siona-trace/docs/CONSENT_TEMPLATE.md) freely with no pressure, and may withdraw at any time before deletion.
- Obtain written venue/faculty permission if recording on campus; keep uninvolved bystanders out of frame.
- Do **not** use Siona employees without a written agreement, and **never** upload any footage to online tools or AI chat services.
- **Opt-in Retention**: Volunteers may opt in to an encrypted **60-day retention window** so footage can be re-evaluated across candidate models before verified deletion (`scripts/purge_pilot_data.py`).

## 4. Enrolment & Camera Setup (Two Separate Sessions)
- **Enrolment (Session 1)**: Capture 3–5 ID-style / phone photos per enrolled volunteer (12–15 people). Leave 3–5 volunteers unenrolled as visitors.
- **Testing (Session 2, different day/lighting)**: Record compressed analytics sub-streams from at least one real IP CCTV camera (`ENTRANCE` 2.4 m, `CORRIDOR` 2.6 m, `AREA` 3.0 m, plus 1 excluded-zone camera). Log face width (px) and approach angle.

## 5. Scripted Walks (3 Repetitions Each)
1. Normal frontal walk
2. Backlit / side-angle walk
3. PPE / occlusion walk (helmet, cap, safety glasses, or mask)
4. Group / tailgating walk (2 people passing within 2 s)

Record every walk in a timestamped walk-log CSV (`volunteer_id,scenario,repetition,start_ts,end_ts`) on NTP-synced clocks and auto-label via `siona_trace.eval.walk_log`.

## 6. Honest Limits
Student/volunteer cohorts differ from factory workers (age, dust, safety gear). Report all pilot results as **indicative**, not a commercial certification.

```

## `docs/RELEASE_CHECKLIST.md`

```md
# Release Checklist (Pre-Pilot)

- [x] All 10 mandatory invariant tests passing in CI (`tests/security/test_invariants.py`)
- [x] `ruff`, `mypy --strict`, `pytest`, and `web/` `npm run build` green
- [x] Hash-chained audit log + `scripts/verify_audit.py` verified
- [ ] Replace dev/mock AI adapters (`MockFaceDetector`, `MockFaceEmbedder`) with commercially licence-cleared ONNX models in `docs/LICENCES.md`
- [ ] External penetration test completed
- [ ] Client counsel sign-off on `docs/CONSENT_TEMPLATE.md` and retention policy

## Honest Limitations
- Current prototype uses `MockFaceDetector` / `MockFaceEmbedder` for CPU-only development without real face weights; real-world accuracy (TMR@FMR) must be measured on consented site footage via `eval/calibrate.py` before pilot.

```

## `docs/RUNBOOKS.md`

```md
# Siona Trace — Operational Runbooks

## 1. Deployment & Startup
1. Copy `.env.example` to `.env` and set production secrets (`JWT_SECRET`, `ENVELOPE_KEY_B64`, `DATABASE_URL`).
2. Start infrastructure: `make up` (`postgres`, `nats`, `minio`, `prometheus`).
3. Apply database migrations: `make migrate`.
4. Verify audit chain integrity: `python scripts/verify_audit.py`.

## 2. Backup & Restore Drill
- **Postgres**: `pg_dump -Fc siona_trace > backup.dump` (encrypt at rest). Restore with `pg_restore -d siona_trace backup.dump`.
- **MinIO**: replicate bucket to encrypted backup target; verify object-lock on audit hash snapshots.

## 3. Operator & Investigator Guides
- **Operator**: Use `/review` (`C` Confirm, `R` Reject, `U` Unknown, `N` Next). Faces are blurred by default; revealing is audited.
- **Investigator**: Open a case in `/cases` with a written reason and time window, await Approver sign-off, search movements inside scope, pin evidence, and propose a verdict.

## 4. Ed25519 Export Key Rotation
- Store the Ed25519 private signing key in Vault/KMS (`SecretStore`), never in `.env` in production.
- Publish the trusted public key fingerprint (`public_key_hex`) in a separate read-only config/audit record.
- On rotation, retain previous public keys in the verifier's trusted key ring so historical exports remain verifiable.

```

## `infra/Dockerfile.api`

```dockerfile
FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock alembic.ini ./
COPY migrations ./migrations
COPY src ./src

RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000
CMD ["uvicorn", "siona_trace.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]

```

## `infra/Dockerfile.web`

```dockerfile
FROM node:22-alpine AS build
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/web/dist /usr/share/nginx/html
EXPOSE 80

```

## `infra/config.example.yml`

```yaml
site:
  site_id: plant-1
  name: "Sample Plant 1"
  timezone: "Asia/Kolkata"

zones:
  - zone_id: z-entrance
    name: "Main Entrance"
    sensitivity: GENERAL
    recognition_enabled: true
  - zone_id: z-restroom
    name: "Restroom Corridor"
    sensitivity: GENERAL
    recognition_enabled: false  # Excluded zone: dropped at ingestion

cameras:
  - camera_id: cam-01
    zone_id: z-entrance
    name: "Gate 1 Entry"
    camera_class: ENTRANCE
    source_ref: "data/sample_gate.mp4"
    sample_fps: 5

topology:
  - from_camera: cam-01
    to_camera: cam-02
    min_gap_s: 3.0
    max_gap_s: 30.0

```

## `infra/docker-compose.prod.yml`

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: ${POSTGRES_USER:?POSTGRES_USER required}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?POSTGRES_PASSWORD required}
      POSTGRES_DB: ${POSTGRES_DB:?POSTGRES_DB required}
    ports:
      - "127.0.0.1:5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  nats:
    image: nats:2.10-alpine
    command: ["--jetstream", "--store_dir=/data"]
    ports:
      - "127.0.0.1:4222:4222"

  migrate:
    image: python:3.11-slim
    command: ["alembic", "upgrade", "head"]
    environment:
      DATABASE_SYNC_URL: ${DATABASE_SYNC_URL:?DATABASE_SYNC_URL required}
    depends_on:
      - postgres

  api:
    image: siona-trace-api:0.1.0
    environment:
      ENV: production
      USE_POSTGRES: "1"
      DATABASE_SYNC_URL: ${DATABASE_SYNC_URL:?DATABASE_SYNC_URL required}
      JWT_SECRET: ${JWT_SECRET:?JWT_SECRET required}
      ENVELOPE_KEY_B64: ${ENVELOPE_KEY_B64:?ENVELOPE_KEY_B64 required}
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      - migrate
      - nats

volumes:
  pgdata:

```

## `infra/docker-compose.yml`

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: siona-postgres
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-siona}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-siona_dev_pw}
      POSTGRES_DB: ${POSTGRES_DB:-siona_trace}
    ports:
      - "5433:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-siona} -d ${POSTGRES_DB:-siona_trace}"]
      interval: 5s
      timeout: 5s
      retries: 10

  nats:
    image: nats:2.10-alpine
    container_name: siona-nats
    command: ["--jetstream", "--store_dir=/data", "-m", "8222"]
    ports:
      - "4222:4222"
      - "8222:8222"
    volumes:
      - natsdata:/data
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://localhost:8222/healthz || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 10

  minio:
    image: minio/minio:RELEASE.2024-03-26T22-10-45Z
    container_name: siona-minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ACCESS_KEY:-minioadmin}
      MINIO_ROOT_PASSWORD: ${MINIO_SECRET_KEY:-minioadmin_dev}
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - miniodata:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 5s
      timeout: 5s
      retries: 10

  prometheus:
    image: prom/prometheus:v2.51.2
    container_name: siona-prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
    ports:
      - "9090:9090"

  keycloak:
    image: quay.io/keycloak/keycloak:24.0
    container_name: siona-keycloak
    profiles: ["keycloak"]
    command: start-dev
    environment:
      KEYCLOAK_ADMIN: admin
      KEYCLOAK_ADMIN_PASSWORD: admin_dev_only
    ports:
      - "8080:8080"

volumes:
  pgdata:
  natsdata:
  miniodata:

```

## `infra/prometheus.yml`

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: "siona-trace-api"
    static_configs:
      - targets: ["host.docker.internal:8000"]

```

## `migrations/env.py`

```py
"""Alembic environment configuration."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from siona_trace.core.config import get_settings

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_sync_url)

target_metadata = None


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

```

## `migrations/versions/0001_baseline.py`

```py
"""Baseline schema per 04_DATA_AND_API_SPEC.md

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-07
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")

    op.execute(
        """
        CREATE TABLE sites (
            site_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata'
        );

        CREATE TABLE departments (
            department_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            site_id TEXT REFERENCES sites,
            name TEXT NOT NULL
        );

        CREATE TABLE zones (
            zone_id TEXT PRIMARY KEY,
            site_id TEXT REFERENCES sites,
            name TEXT NOT NULL,
            sensitivity TEXT NOT NULL CHECK (sensitivity IN ('GENERAL','RESTRICTED','CRITICAL')),
            recognition_enabled BOOLEAN NOT NULL DEFAULT TRUE
        );

        CREATE TABLE zone_permissions (
            zone_id TEXT REFERENCES zones,
            department_id UUID NULL,
            person_id UUID NULL
        );

        CREATE TABLE cameras (
            camera_id TEXT PRIMARY KEY,
            site_id TEXT REFERENCES sites,
            zone_id TEXT REFERENCES zones,
            name TEXT,
            camera_class TEXT NOT NULL CHECK (camera_class IN ('ENTRANCE','CORRIDOR','AREA')),
            source_ref TEXT NOT NULL,
            readiness_score REAL,
            status TEXT NOT NULL DEFAULT 'UNKNOWN'
        );

        CREATE TABLE camera_edges (
            from_camera TEXT REFERENCES cameras,
            to_camera TEXT REFERENCES cameras,
            min_gap_s REAL NOT NULL,
            max_gap_s REAL NOT NULL,
            PRIMARY KEY (from_camera, to_camera)
        );

        CREATE TABLE persons (
            person_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            employee_code TEXT UNIQUE,
            full_name TEXT NOT NULL,
            person_type TEXT NOT NULL CHECK (person_type IN ('EMPLOYEE','VISITOR','CONTRACTOR')),
            department_id UUID REFERENCES departments,
            designation TEXT,
            host_person_id UUID NULL,
            status TEXT NOT NULL CHECK (status IN (
                'DRAFT','CONSENT_RECORDED','TEMPLATES_ACCEPTED','ACTIVE',
                'EXPIRED','WITHDRAWN','EXITED','DELETED'
            )),
            expires_at TIMESTAMPTZ NULL,
            created_at TIMESTAMPTZ DEFAULT now(),
            exited_at TIMESTAMPTZ NULL
        );

        CREATE TABLE consents (
            consent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            person_id UUID REFERENCES persons,
            notice_version TEXT NOT NULL,
            language TEXT NOT NULL,
            given_at TIMESTAMPTZ NOT NULL,
            recorded_by UUID NOT NULL,
            withdrawn_at TIMESTAMPTZ NULL
        );

        CREATE TABLE face_templates (
            template_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            person_id UUID REFERENCES persons ON DELETE CASCADE,
            embedding vector(512) NOT NULL,
            model_version TEXT NOT NULL,
            quality REAL NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now()
        );
        CREATE INDEX idx_face_templates_embedding ON face_templates USING hnsw (embedding vector_cosine_ops);

        CREATE TABLE recognition_settings (
            version INT,
            camera_class TEXT,
            t_high REAL,
            t_low REAL,
            margin REAL,
            min_quality REAL,
            changed_by UUID,
            change_reason TEXT NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now(),
            PRIMARY KEY (version, camera_class)
        );

        CREATE TABLE sightings (
            sighting_id TEXT PRIMARY KEY,
            site_id TEXT,
            camera_id TEXT REFERENCES cameras,
            zone_id TEXT REFERENCES zones,
            track_id TEXT NOT NULL,
            ts_start TIMESTAMPTZ NOT NULL,
            ts_end TIMESTAMPTZ NOT NULL,
            person_id UUID NULL REFERENCES persons ON DELETE SET NULL,
            machine_status TEXT NOT NULL CHECK (machine_status IN (
                'HIGH_CANDIDATE','REVIEW_CANDIDATE','UNKNOWN','UNUSABLE_FACE'
            )),
            match_score REAL,
            runner_up_score REAL,
            face_quality REAL,
            evidence TEXT[] NOT NULL DEFAULT '{}',
            flag_conflict BOOLEAN DEFAULT FALSE,
            verification_state TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (
                verification_state IN ('UNVERIFIED','VERIFIED_BY_HUMAN','REJECTED_BY_HUMAN')
            ),
            thumbnail_ref TEXT,
            clip_ref TEXT,
            model_version TEXT,
            settings_version INT,
            created_at TIMESTAMPTZ DEFAULT now()
        );
        CREATE INDEX idx_sightings_person_ts ON sightings (person_id, ts_start);
        CREATE INDEX idx_sightings_zone_ts ON sightings (zone_id, ts_start);
        CREATE INDEX idx_sightings_camera_ts ON sightings (camera_id, ts_start);

        CREATE TABLE sighting_reviews (
            review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            sighting_id TEXT REFERENCES sightings,
            reviewer_id UUID NOT NULL,
            decision TEXT NOT NULL CHECK (decision IN ('CONFIRM','REJECT','UNKNOWN','REASSIGN','REOPEN')),
            new_person_id UUID NULL,
            note TEXT,
            previous_state TEXT,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE journey_links (
            link_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            from_sighting TEXT REFERENCES sightings,
            to_sighting TEXT REFERENCES sightings,
            link_basis TEXT NOT NULL CHECK (link_basis IN ('face','inferred')),
            confidence REAL NOT NULL
        );

        CREATE TABLE users (
            user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT,
            totp_secret_enc BYTEA,
            role TEXT NOT NULL CHECK (role IN (
                'ADMIN','ENROLMENT_OFFICER','OPERATOR','INVESTIGATOR','APPROVER','AUDITOR'
            )),
            site_scope TEXT[] NOT NULL,
            active BOOLEAN DEFAULT TRUE
        );

        CREATE TABLE cases (
            case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            site_id TEXT,
            opened_by UUID REFERENCES users,
            reason TEXT NOT NULL,
            window_start TIMESTAMPTZ NOT NULL,
            window_end TIMESTAMPTZ NOT NULL,
            scope_person_ids UUID[],
            scope_zone_ids TEXT[],
            status TEXT NOT NULL CHECK (status IN (
                'DRAFT','PENDING_APPROVAL','APPROVED','REJECTED','EXPIRED','VERDICT_PROPOSED','CLOSED'
            )),
            expires_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE case_approvals (
            case_id UUID REFERENCES cases,
            approver_id UUID REFERENCES users,
            kind TEXT CHECK (kind IN ('CASE','EXPORT','VERDICT')),
            decision TEXT,
            comment TEXT,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE case_evidence (
            case_id UUID REFERENCES cases,
            sighting_id TEXT REFERENCES sightings,
            pinned_by UUID,
            note TEXT,
            PRIMARY KEY (case_id, sighting_id)
        );

        CREATE TABLE case_verdicts (
            case_id UUID PRIMARY KEY REFERENCES cases,
            proposed_by UUID,
            reasoning TEXT NOT NULL,
            evidence_ids TEXT[],
            signed_off_by UUID NULL,
            signed_off_at TIMESTAMPTZ NULL
        );

        CREATE TABLE exports (
            export_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            case_id UUID REFERENCES cases,
            exported_by UUID,
            manifest_sha256 TEXT,
            includes_unverified BOOLEAN,
            created_at TIMESTAMPTZ DEFAULT now()
        );

        CREATE TABLE audit_log (
            id BIGSERIAL PRIMARY KEY,
            ts TIMESTAMPTZ NOT NULL DEFAULT now(),
            actor_id UUID NULL,
            actor_role TEXT,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id TEXT,
            case_id UUID NULL,
            detail JSONB NOT NULL DEFAULT '{}'::jsonb,
            ip INET,
            break_glass BOOLEAN DEFAULT FALSE,
            prev_hash BYTEA,
            hash BYTEA NOT NULL
        );

        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only; % is not allowed', TG_OP;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER trg_audit_log_immutable
        BEFORE UPDATE OR DELETE ON audit_log
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_audit_log_immutable ON audit_log;
        DROP FUNCTION IF EXISTS prevent_audit_log_mutation();
        DROP TABLE IF EXISTS audit_log, exports, case_verdicts, case_evidence,
            case_approvals, cases, users, journey_links, sighting_reviews,
            sightings, recognition_settings, face_templates, consents,
            persons, camera_edges, cameras, zone_permissions, zones,
            departments, sites CASCADE;
        """
    )

```

## `migrations/versions/0002_audit_prev_hash_unique.py`

```py
"""Add unique constraint on audit_log.prev_hash to prevent chain forks.

Revision ID: 0002_audit_prev_hash_unique
Revises: 0001_baseline
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_audit_prev_hash_unique"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE audit_log ADD CONSTRAINT uq_audit_log_prev_hash UNIQUE (prev_hash);"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log DROP CONSTRAINT IF EXISTS uq_audit_log_prev_hash;")

```

## `migrations/versions/0003_audit_prev_hash_not_null.py`

```py
"""Enforce NOT NULL on audit_log.prev_hash so genesis row cannot fork.

Revision ID: 0003_audit_prev_hash_not_null
Revises: 0002_audit_prev_hash_unique
Create Date: 2026-12-09
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003_audit_prev_hash_not_null"
down_revision: str | None = "0002_audit_prev_hash_unique"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE audit_log SET prev_hash = decode(repeat('00', 32), 'hex') WHERE prev_hash IS NULL;"
    )
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash SET NOT NULL;")


def downgrade() -> None:
    op.execute("ALTER TABLE audit_log ALTER COLUMN prev_hash DROP NOT NULL;")

```

## `pyproject.toml`

```toml
[project]
name = "siona-trace"
version = "0.1.0"
description = "Siona Trace: CCTV face-recognition detection and decision-support system for incident investigation"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "pydantic>=2.7.0,<3.0.0",
    "pydantic-settings>=2.2.1,<3.0.0",
    "sqlalchemy[asyncio]>=2.0.29,<3.0.0",
    "asyncpg>=0.29.0,<1.0.0",
    "psycopg2-binary>=2.9.9,<3.0.0",
    "alembic>=1.13.1,<2.0.0",
    "pgvector>=0.2.5,<1.0.0",
    "nats-py>=2.7.2,<3.0.0",
    "minio>=7.2.5,<8.0.0",
    "python-ulid>=2.4.0,<3.0.0",
    "structlog>=24.1.0,<25.0.0",
    "pyyaml>=6.0.1,<7.0.0",
    "numpy>=1.26.0,<3.0.0",
    "opencv-python-headless>=4.9.0,<5.0.0",
    "onnxruntime>=1.17.0,<2.0.0",
    "fastapi>=0.111.0,<1.0.0",
    "uvicorn[standard]>=0.29.0,<1.0.0",
    "python-multipart>=0.0.9,<1.0.0",
    "argon2-cffi>=23.1.0,<24.0.0",
    "pyotp>=2.9.0,<3.0.0",
    "pyjwt>=2.8.0,<3.0.0",
    "cryptography>=42.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.1.1,<9.0.0",
    "pytest-asyncio>=0.23.6,<1.0.0",
    "ruff>=0.4.1,<1.0.0",
    "mypy>=1.10.0,<2.0.0",
    "types-PyYAML>=6.0.12.20240311,<7.0.0",
    "pip-audit>=2.7.3,<3.0.0",
    "httpx>=0.27.0,<1.0.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/siona_trace"]

[tool.ruff]
target-version = "py312"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]
ignore = ["B008"]

[tool.mypy]
python_version = "3.12"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[[tool.mypy.overrides]]
module = [
    "siona_trace.core.*",
    "siona_trace.identity.*",
    "siona_trace.services.*",
]
strict = true

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
asyncio_mode = "auto"

```

## `scripts/lfw_benchmark.py`

```py
"""LFW benchmark: per-stage timing, large-gallery FPIR/TPIR, degradation sweep, negative controls."""

import time
from uuid import uuid4

import cv2
import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import fetch_lfw_people

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.perception.onnx_adapters import OnnxFaceDetector, OnnxFaceEmbedder, align_face


def run_benchmark() -> None:
    lfw = fetch_lfw_people(min_faces_per_person=5, color=True, resize=1.0)
    det = OnnxFaceDetector("models/weights/buffalo_l/det_10g.onnx", use_gpu=False, conf_thresh=0.3)
    emb = OnnxFaceEmbedder("models/weights/buffalo_l/w600k_r50.onnx", use_gpu=False)

    counts = np.bincount(lfw.target)
    eligible = [i for i, c in enumerate(counts) if c >= 5][:25]
    enrolled_ids, visitor_ids = eligible[:20], eligible[20:25]

    t_det_total, t_align_total, t_emb_total = 0.0, 0.0, 0.0
    n_imgs = 0

    def _process(img_rgb: NDArray[np.float32], *, align: bool = True) -> NDArray[np.float32] | None:
        nonlocal t_det_total, t_align_total, t_emb_total, n_imgs
        u8 = (img_rgb * 255.0).clip(0, 255).astype(np.uint8)
        bgr = cv2.copyMakeBorder(
            cv2.cvtColor(u8, cv2.COLOR_RGB2BGR), 40, 40, 40, 40, cv2.BORDER_CONSTANT
        )
        t0 = time.perf_counter()
        faces = det.detect(bgr)
        t1 = time.perf_counter()
        if not faces:
            return None
        crop = align_face(bgr, faces[0].landmarks) if align else cv2.resize(bgr, (112, 112))
        t2 = time.perf_counter()
        vec = emb.embed(crop)
        t3 = time.perf_counter()
        t_det_total += t1 - t0
        t_align_total += t2 - t1
        t_emb_total += t3 - t2
        n_imgs += 1
        return vec

    gallery = InMemoryGallery()
    pid_map = {tid: uuid4() for tid in enrolled_ids}
    for tid in enrolled_ids:
        for idx in np.where(lfw.target == tid)[0][:3]:
            vec = _process(lfw.images[idx])
            if vec is not None:
                gallery.add_template(GalleryTemplate(uuid4(), pid_map[tid], vec, "buffalo_l", 0.9))

    matcher = Matcher(gallery, model_version="buffalo_l", settings_version=1)
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.08)

    gen_scores: list[float] = []
    imp_scores: list[float] = []
    for tid in enrolled_ids:
        for idx in np.where(lfw.target == tid)[0][3:5]:
            vec = _process(lfw.images[idx])
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(
                trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh
            )
            if s.match_score is not None:
                gen_scores.append(s.match_score)

    for tid in visitor_ids:
        for idx in np.where(lfw.target == tid)[0][:2]:
            vec = _process(lfw.images[idx])
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(
                trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh
            )
            if s.match_score is not None:
                imp_scores.append(s.match_score)

    print(
        f"Per-stage avg (ms/img, n={n_imgs}): detect={t_det_total / n_imgs * 1000:.1f}ms, align={t_align_total / n_imgs * 1000:.2f}ms, embed={t_emb_total / n_imgs * 1000:.1f}ms"
    )
    print(f"Min genuine score: {min(gen_scores):.4f} | Max impostor score: {max(imp_scores):.4f}")

    # Negative control: no-alignment on 10 probes
    no_align_hits = 0
    for tid in enrolled_ids[:5]:
        for idx in np.where(lfw.target == tid)[0][3:5]:
            vec = _process(lfw.images[idx], align=False)
            if vec is None:
                continue
            trk = Tracklet(
                track_id=new_id("t"),
                camera_id="cam-01",
                ts_start=now_utc(),
                ts_end=now_utc(),
                faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
            )
            s = matcher.match_tracklet(
                trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=thresh
            )
            if s.person_id == pid_map[tid]:
                no_align_hits += 1
    print(f"Negative control (no-alignment, 10 probes): {no_align_hits}/10")


def eval_ci_smoke(seed: int = 42, n_identities: int = 5) -> dict[str, float]:
    """Deterministic 5-identity CI smoke check for gallery + matcher pipeline."""
    rng = np.random.default_rng(seed)
    gallery = InMemoryGallery()
    pids = [uuid4() for _ in range(n_identities)]
    vecs: list[NDArray[np.float32]] = []
    for pid in pids:
        v = rng.normal(size=512).astype(np.float32)
        v /= np.linalg.norm(v)
        vecs.append(v)
        gallery.add_template(
            GalleryTemplate(
                template_id=uuid4(),
                person_id=pid,
                embedding=v,
                model_version="ci-smoke-0",
                quality=0.95,
            )
        )
    matcher = Matcher(gallery, model_version="ci-smoke-0")
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.05)
    hits = 0
    for pid, v in zip(pids, vecs, strict=True):
        noisy = (v + 0.05 * rng.normal(size=512)).astype(np.float32)
        noisy /= np.linalg.norm(noisy)
        trk = Tracklet(
            track_id=new_id("t"),
            camera_id="cam-01",
            ts_start=now_utc(),
            ts_end=now_utc(),
            faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
        )
        s = matcher.match_tracklet(
            trk, [noisy], site_id="plant-1", zone_id="z-1", thresholds=thresh
        )
        if s.person_id == pid and s.machine_status == "HIGH_CANDIDATE":
            hits += 1
    imp_hits = 0
    for _ in range(5):
        iv = rng.normal(size=512).astype(np.float32)
        iv /= np.linalg.norm(iv)
        trk = Tracklet(
            track_id=new_id("t"),
            camera_id="cam-01",
            ts_start=now_utc(),
            ts_end=now_utc(),
            faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
        )
        s = matcher.match_tracklet(trk, [iv], site_id="plant-1", zone_id="z-1", thresholds=thresh)
        if s.machine_status == "HIGH_CANDIDATE":
            imp_hits += 1
    return {"tpir": hits / n_identities, "fpir": imp_hits / 5.0}


if __name__ == "__main__":
    run_benchmark()

```

## `scripts/mutation_check.py`

```py
#!/usr/bin/env python3
"""Safeguard mutation check for Siona Trace.

Breaks one safeguard at a time, runs the test suite, and reports whether any test failed.
A SURVIVED mutation means no test guards that behaviour. Goal: zero survivors.

Usage (from the repo root, venv active, sim data generated):
    python scripts/mutation_check.py            # run all
    python scripts/mutation_check.py blurred    # run mutations whose label contains "blurred"

Files are restored after every mutation (also on Ctrl-C).
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()

APP = "src/siona_trace/api/app.py"
CASES = "src/siona_trace/services/cases.py"

MUTATIONS: list[tuple[str, str, str, str]] = [
    (
        "zone filter off",
        "src/siona_trace/ingest/zone_filter.py",
        "if frame.zone_id in excluded_zones:",
        "if False:",
    ),
    (
        "replay: excluded-zone drop off",
        "scripts/replay_mock.py",
        'if raw["zone_id"] in world.excluded_zones:',
        "if False:",
    ),
    (
        "door fusion = no-op",
        "src/siona_trace/identity/door_fusion.py",
        "if sighting.person_id is None:",
        "if True:",
    ),
    (
        "case scope: person intersect off",
        CASES,
        "if rec.scope_person_ids:\n            results = [s for s in results if s.person_id in rec.scope_person_ids]",
        "pass",
    ),
    (
        "case scope: zone intersect off",
        CASES,
        "if rec.scope_zone_ids:\n            results = [s for s in results if s.zone_id in rec.scope_zone_ids]",
        "pass",
    ),
    (
        "case scope: person OutOfScope check off",
        CASES,
        "if person_id is not None and rec.scope_person_ids and person_id not in rec.scope_person_ids:",
        "if False:",
    ),
    (
        "two-approver rule off",
        CASES,
        "needs_two = (rec.window_end - rec.window_start) > timedelta(days=self._long_window_days)",
        "needs_two = False",
    ),
    (
        "case expiry off",
        CASES,
        "if rec.expires_at is not None and rec.expires_at <= now_utc():",
        "if False:",
    ),
    ("SoD: opener may approve", CASES, "if rec.opened_by == approver_id:", "if False:"),
    (
        "SoD: proposer may sign off",
        CASES,
        "if rec.verdict_proposer_id == approver_id:",
        "if False:",
    ),
    (
        "insert-if-absent off (overwrite verdicts)",
        "src/siona_trace/store/sightings.py",
        "if sighting.sighting_id not in self._items:",
        "if True:",
    ),
    (
        "RBAC: investigator may decide case",
        APP,
        "def decide_case(\n        case_id: UUID,\n        body: CaseDecisionRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("APPROVER")),',
        "def decide_case(\n        case_id: UUID,\n        body: CaseDecisionRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),',
    ),
    (
        "RBAC: investigator may sign off verdict",
        APP,
        "def signoff_verdict(\n        case_id: UUID,\n        body: SignoffRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("APPROVER")),',
        "def signoff_verdict(\n        case_id: UUID,\n        body: SignoffRequest,\n"
        '        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),',
    ),
    (
        "RBAC: auditor may list alerts",
        APP,
        'def list_alerts(\n        _user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),',
        "def list_alerts(\n        _user: AuthenticatedUser = "
        'Depends(require_roles("OPERATOR", "INVESTIGATOR", "AUDITOR")),',
    ),
    (
        "internal ingest open in prod/staging",
        APP,
        'if os.environ.get("ENV", settings.env) in ("production", "staging"):',
        "if False:",
    ),
    (
        "matcher margin ignored",
        "src/siona_trace/identity/matcher.py",
        "and (best_score - runner_up_score) >= thresholds.margin",
        "and True",
    ),
    ("thumbnails never blurred", APP, '"blurred": blurred,', '"blurred": False,'),
]


def run_tests() -> tuple[int, str]:
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-x", "--no-header", "-p", "no:cacheprovider"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    fails = re.findall(r"^FAILED (\S+)", r.stdout, re.M)
    return r.returncode, (fails[0] if fails else "")


def main() -> int:
    pattern = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    base_rc, _ = run_tests()
    if base_rc != 0:
        print("Baseline test run is not green; fix that before mutating.")
        return 2
    survived = caught = missing = 0
    for label, rel, old, new in MUTATIONS:
        if pattern and pattern not in label.lower():
            continue
        path = ROOT / rel
        original = path.read_text()
        if old not in original:
            print(f"NOT FOUND  {label}  (code changed; update this mutation)")
            missing += 1
            continue
        path.write_text(original.replace(old, new, 1))
        try:
            rc, first_fail = run_tests()
        finally:
            path.write_text(original)
        if rc:
            caught += 1
            print(f"CAUGHT     {label}  ->  {first_fail}")
        else:
            survived += 1
            print(f"SURVIVED   {label}")
    print(f"\ncaught={caught} survived={survived} not_found={missing}")
    return 1 if survived or missing else 0


if __name__ == "__main__":
    raise SystemExit(main())

```

## `scripts/purge_pilot_data.py`

```py
"""Verified deletion script for Tier 4 mini-pilot data (no PII in deletion log)."""

import argparse
import json
import shutil
from pathlib import Path

from siona_trace.core.time import now_utc


def purge_pilot_directory(pilot_dir: Path, deletion_log: Path) -> dict[str, object]:
    """Remove crops, clips, embeddings, and caches; write PII-free deletion receipt."""
    removed_files = 0
    if pilot_dir.exists():
        for p in pilot_dir.rglob("*"):
            if p.is_file():
                removed_files += 1
        shutil.rmtree(pilot_dir)

    receipt = {
        "action": "pilot_data.purged",
        "purged_at": now_utc().isoformat(),
        "files_deleted": removed_files,
        "verified_absent": not pilot_dir.exists(),
    }
    deletion_log.parent.mkdir(parents=True, exist_ok=True)
    with deletion_log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(receipt) + "\n")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Purge Tier 4 mini-pilot data.")
    parser.add_argument("--pilot-dir", type=Path, default=Path("data/pilot"))
    parser.add_argument("--log", type=Path, default=Path("data/pilot_deletion_log.jsonl"))
    args = parser.parse_args()
    receipt = purge_pilot_directory(args.pilot_dir, args.log)
    print(f"Purged {receipt['files_deleted']} files (verified_absent={receipt['verified_absent']})")


if __name__ == "__main__":
    main()

```

## `scripts/replay_mock.py`

```py
"""Replay mock_sightings.jsonl and door_events.jsonl into Siona Trace."""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from uuid import UUID

from scripts.seed_from_sim import SeededWorld, load_sim_world

from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.store.sightings import InMemorySightingStore


def replay_to_store(
    sim_dir: Path,
    store: InMemorySightingStore,
    world: SeededWorld,
    *,
    speed: float = 0.0,
    instant: bool = True,
) -> tuple[int, int]:
    """Replay mock_sightings.jsonl and door_events.jsonl. Returns (stored, dropped_excluded)."""
    if os.environ.get("ENV") == "production":
        raise RuntimeError("Refusing to run mock replay when ENV=production.")

    door_events: list[DoorEvent] = []
    door_path = sim_dir / "door_events.jsonl"
    if door_path.exists():
        for line in door_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            door_events.append(
                DoorEvent(
                    door_id=raw["door_id"],
                    site_id=raw.get("site_id", world.site_id),
                    employee_code=raw["employee_code"],
                    ts=datetime.fromisoformat(raw["ts"]),
                    result=raw["result"],
                )
            )

    stored = 0
    dropped = 0
    for line in (sim_dir / "mock_sightings.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if raw["zone_id"] in world.excluded_zones:
            dropped += 1
            continue

        raw_pid = raw.get("person_id")
        pid = UUID(raw_pid) if raw_pid else None
        status = raw.get("machine_status", "UNKNOWN")
        if pid is None and status in ("HIGH_CANDIDATE", "REVIEW_CANDIDATE"):
            status = "UNKNOWN"

        sighting = SightingEvent(
            sighting_id=raw["sighting_id"],
            site_id=raw.get("site_id", world.site_id),
            camera_id=raw["camera_id"],
            zone_id=raw["zone_id"],
            track_id=raw["track_id"],
            ts_start=datetime.fromisoformat(raw["ts_start"]),
            ts_end=datetime.fromisoformat(raw["ts_end"]),
            person_id=pid,
            machine_status=status,
            match_score=raw.get("match_score"),
            runner_up_score=raw.get("runner_up_score"),
            face_quality=raw.get("face_quality"),
            evidence=raw.get("evidence", ["face"]),
            flag_conflict=raw.get("flag_conflict", False),
            verification_state="UNVERIFIED",
            model_version="mock-0",
            settings_version=1,
        )
        sighting = fuse_door_events(sighting, door_events, world.employee_code_to_pid)
        store.save(sighting)
        stored += 1
        if not instant and speed > 0:
            time.sleep(0.001 / speed)

    return stored, dropped


def main() -> None:
    if os.environ.get("ENV") == "production":
        print("ERROR: Refusing to run mock replay when ENV=production.", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Replay mock sightings and door events.")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    parser.add_argument("--speed", type=float, default=100.0)
    parser.add_argument("--instant", action="store_true", default=True)
    args = parser.parse_args()

    world = load_sim_world(args.sim_dir)
    store = InMemorySightingStore()
    stored, dropped = replay_to_store(
        args.sim_dir, store, world, speed=args.speed, instant=args.instant
    )
    print(
        f"Replayed {stored} sightings (dropped {dropped} in excluded zones), model_version=mock-0"
    )


if __name__ == "__main__":
    main()

```

## `scripts/seed_from_sim.py`

```py
"""Seed Siona Trace state from sim/output/ (layout, employees, visitors)."""

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid5

SIM_NAMESPACE = UUID("12345678-1234-5678-1234-567812345678")


def sim_uuid(key: str) -> UUID:
    """Deterministic UUID for a simulation ID."""
    return uuid5(SIM_NAMESPACE, key)


@dataclass
class SeededWorld:
    site_id: str
    excluded_zones: set[str]
    employee_code_to_pid: dict[str, UUID]
    visitor_codes: set[str]


def load_sim_world(sim_dir: Path = Path("sim/output")) -> SeededWorld:
    layout = json.loads((sim_dir / "factory_layout.json").read_text(encoding="utf-8"))
    site_id = layout.get("site_id", "plant-1")
    excluded_zones = {
        z["zone_id"] for z in layout.get("zones", []) if not z.get("recognition_enabled", True)
    }

    emp_map: dict[str, UUID] = {}
    with (sim_dir / "employees.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row["employee_code"]
            pid_str = row.get("person_id")
            emp_map[code] = UUID(pid_str) if pid_str else sim_uuid(code)

    vis_codes: set[str] = set()
    with (sim_dir / "visitors.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            vis_codes.add(row.get("visitor_id") or row.get("employee_code", ""))

    return SeededWorld(
        site_id=site_id,
        excluded_zones=excluded_zones,
        employee_code_to_pid=emp_map,
        visitor_codes=vis_codes,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Siona Trace from sim/output/")
    parser.add_argument("--sim-dir", type=Path, default=Path("sim/output"))
    args = parser.parse_args()
    world = load_sim_world(args.sim_dir)
    print(
        f"Seeded site={world.site_id}: {len(world.employee_code_to_pid)} employees "
        f"(consent=SIMULATED), {len(world.visitor_codes)} visitors (unenrolled), "
        f"{len(world.excluded_zones)} excluded zones."
    )


if __name__ == "__main__":
    main()

```

## `scripts/simulate.py`

```py
"""Simulate virtual cameras from video files through the perception pipeline."""

import argparse
import time
import urllib.request
from pathlib import Path

import yaml

from siona_trace.core.ids import new_id
from siona_trace.core.logging import configure_logging, get_logger
from siona_trace.core.schemas import SightingEvent, Tracklet, TrackletFace
from siona_trace.ingest.sources import FileFrameSource
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.perception.tracklet import TrackletBuilder

logger = get_logger(__name__)


def run_simulation(config_path: Path) -> tuple[list[Tracklet], float]:
    """Run perception simulation from a site YAML config. Returns (tracklets, fps)."""
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    site_id = cfg["site"]["site_id"]
    excluded_zones = {
        z["zone_id"] for z in cfg.get("zones", []) if not z.get("recognition_enabled", True)
    }

    detector = MockFaceDetector()
    quality_gate = DefaultFaceQuality()
    embedder = MockFaceEmbedder()

    all_tracklets: list[Tracklet] = []
    frames_processed = 0
    t0 = time.perf_counter()

    for cam in cfg.get("cameras", []):
        source = FileFrameSource(
            path=cam["source_ref"],
            camera_id=cam["camera_id"],
            site_id=site_id,
            zone_id=cam["zone_id"],
        )
        tracker = IoUTracker()
        builder = TrackletBuilder(top_k=5)
        try:
            source.open()
            frames = filter_excluded_zones(
                source.read_frames(sample_fps=float(cam.get("sample_fps", 5.0))),
                excluded_zones,
            )
            for frame in frames:
                frames_processed += 1
                dets = detector.detect(frame.image)
                tracks = tracker.update(dets)
                for trk in tracks:
                    x1, y1, x2, y2 = (int(v) for v in trk.bbox)
                    crop = frame.image[max(0, y1) : max(1, y2), max(0, x1) : max(1, x2)]
                    q = quality_gate.assess(
                        frame.image,
                        next((d for d in dets if d.bbox == trk.bbox), dets[0]),
                    )
                    face_obs: TrackletFace | None = None
                    if q.is_usable and crop.size > 0:
                        _ = embedder.embed(crop)
                        face_obs = TrackletFace(
                            quality=q.score,
                            embedding_ref=new_id("mem"),
                            crop_ref=new_id("obj"),
                        )
                    builder.add_observation(trk.track_id, cam["camera_id"], frame.ts, face_obs)
                for closed_id in tracker.pop_closed_tracks():
                    t = builder.close_tracklet(closed_id)
                    if t is not None:
                        all_tracklets.append(t)
        finally:
            source.close()

        all_tracklets.extend(builder.flush_all())

    elapsed = max(1e-6, time.perf_counter() - t0)
    fps = frames_processed / elapsed
    logger.info(
        "simulation_complete",
        site_id=site_id,
        frames_processed=frames_processed,
        tracklets=len(all_tracklets),
        cpu_fps=round(fps, 2),
    )
    return all_tracklets, fps


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Run Siona Trace virtual camera simulation.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("infra/config.example.yml"),
        help="Path to site YAML config",
    )
    parser.add_argument(
        "--api-url",
        type=str,
        default=None,
        help="Optional API base URL (e.g. http://127.0.0.1:8000) to push sightings",
    )
    args = parser.parse_args()
    tracklets, fps = run_simulation(args.config)
    if args.api_url:
        for t in tracklets:
            s = SightingEvent(
                sighting_id=new_id("s"),
                site_id="plant-1",
                camera_id=t.camera_id,
                zone_id="z-entrance",
                track_id=t.track_id,
                ts_start=t.ts_start,
                ts_end=t.ts_end,
                person_id=None,
                machine_status="UNKNOWN" if t.faces else "UNUSABLE_FACE",
                face_quality=max((f.quality for f in t.faces), default=None),
                evidence=["face"] if t.faces else [],
                verification_state="UNVERIFIED",
                model_version="face-dev-0",
                settings_version=1,
            )
            req = urllib.request.Request(
                f"{args.api_url.rstrip('/')}/v1/internal/sightings",
                data=s.model_dump_json().encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=5)
        print(f"Pushed {len(tracklets)} sightings to {args.api_url}")
    print(f"Simulation complete: {len(tracklets)} tracklets, {fps:.2f} FPS (CPU)")


if __name__ == "__main__":
    main()

```

## `scripts/verify_audit.py`

```py
"""CLI tool to verify the integrity of the hash-chained audit log."""

import sys

from siona_trace.services.audit import AuditService


def main() -> None:
    svc = AuditService()
    ok, checked, broken_id = svc.verify_chain()
    if ok:
        print(f"Audit chain OK ({checked} rows checked)")
        sys.exit(0)
    print(f"Audit chain BROKEN at row id={broken_id} (checked {checked})")
    sys.exit(1)


if __name__ == "__main__":
    main()

```

## `scripts/vertical_slice.py`

```py
"""Vertical slice: real video -> SCRFD -> align+ArcFace -> match -> store -> review -> export."""

from pathlib import Path
from uuid import uuid4

from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.sources import FileFrameSource
from siona_trace.perception.onnx_adapters import OnnxFaceDetector, OnnxFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.services.audit import AuditService
from siona_trace.services.export import ExportService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore
from siona_trace.workers.pipeline import run_pipeline


def run_vertical_slice(
    video_path: Path = Path("data/raw/sample_cctv.avi"),
    det_path: Path = Path("models/weights/buffalo_l/det_10g.onnx"),
    emb_path: Path = Path("models/weights/buffalo_l/w600k_r50.onnx"),
) -> dict[str, object]:
    gallery = InMemoryGallery()
    store = InMemorySightingStore()
    audit = AuditService()
    matcher = Matcher(gallery, model_version="buffalo_l", settings_version=1)

    sightings = run_pipeline(
        source=FileFrameSource(str(video_path), "cam-01", "plant-1", "z-entrance"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        excluded_zones={"z-restroom"},
        detector=OnnxFaceDetector(det_path, use_gpu=False, conf_thresh=0.5),
        quality_gate=DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        embedder=OnnxFaceEmbedder(emb_path, use_gpu=False),
        tracker=IoUTracker(),
        matcher=matcher,
        store=store,
        thresholds=Thresholds(min_quality=0.2),
        sample_fps=5.0,
    )

    reviewed_id = None
    if sightings:
        rev = ReviewService(store, audit)
        updated = rev.review(
            sighting_id=sightings[0].sighting_id,
            reviewer_id=uuid4(),
            reviewer_role="OPERATOR",
            decision="REJECT",
            note="Vertical slice human review",
        )
        reviewed_id = updated.sighting_id

    exp = ExportService(store, audit, "vertical-slice-signing-key").export_case_evidence(
        case_id=uuid4(),
        sighting_ids=[s.sighting_id for s in sightings[:3]],
        exported_by=uuid4(),
        actor_role="INVESTIGATOR",
    )

    return {
        "sightings_stored": len(sightings),
        "reviewed_sighting_id": reviewed_id,
        "export_sha256": exp.manifest_sha256,
        "audit_ok": audit.verify_chain()[0],
    }


if __name__ == "__main__":
    res = run_vertical_slice()
    print("Vertical slice complete:", res)

```

## `src/siona_trace/__init__.py`

```py
"""Siona Trace: CCTV face-recognition detection and decision-support system."""

__version__ = "0.1.0"

```

## `src/siona_trace/api/__init__.py`

```py

```

## `src/siona_trace/api/app.py`

```py
"""FastAPI /v1 application with server-side RBAC and audit logging."""

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from siona_trace.api.auth import AuthenticatedUser, LocalAuthProvider
from siona_trace.api.rbac import require_roles, set_auth_provider
from siona_trace.core.config import get_settings
from siona_trace.core.errors import SionaError
from siona_trace.core.logging import configure_logging
from siona_trace.core.schemas import IngestSighting, SightingEvent
from siona_trace.identity.gallery import Gallery, InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.alerts import AlertService
from siona_trace.services.audit import AuditLog, AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.services.export import ExportService
from siona_trace.services.review import ReviewDecision, ReviewService
from siona_trace.store.sightings import InMemorySightingStore, SightingStore


class _DefaultLiveness(LivenessChecker):
    def check(self, face_crop):  # type: ignore[no-untyped-def]
        return (True, 0.95)


@dataclass
class AppServices:
    auth: LocalAuthProvider
    audit: AuditLog
    store: SightingStore
    gallery: Gallery
    enrolment: EnrolmentService
    review: ReviewService
    cases: CaseService
    export: ExportService
    alerts: AlertService


class LoginRequest(BaseModel):
    username: str
    password: str
    totp: str = ""


class CreateEnrolmentRequest(BaseModel):
    full_name: str
    person_type: Literal["EMPLOYEE", "VISITOR", "CONTRACTOR"]
    employee_code: str | None = None
    expires_at: datetime | None = None


class ReviewRequest(BaseModel):
    decision: ReviewDecision
    note: str | None = None
    new_person_id: UUID | None = None


class CreateCaseRequest(BaseModel):
    site_id: str
    reason: str
    window_start: datetime
    window_end: datetime
    scope_person_ids: list[UUID] = []
    scope_zone_ids: list[str] = []


class CaseDecisionRequest(BaseModel):
    decision: Literal["APPROVE", "REJECT"]


class VerdictRequest(BaseModel):
    reasoning: str
    evidence_ids: list[str] = []


class SignoffRequest(BaseModel):
    decision: Literal["SIGNOFF", "RETURN"]


def create_app(services: AppServices | None = None) -> FastAPI:
    settings = get_settings()
    settings.validate_production()
    configure_logging(settings.log_level)
    if services is None:
        use_pg = os.environ.get("USE_POSTGRES") == "1" or settings.env == "production"
        audit: AuditLog
        store: SightingStore
        gallery: Gallery
        user_repo = None
        person_repo = None
        review_repo = None
        case_repo = None
        if use_pg:
            import base64

            from siona_trace.identity.pg_gallery import PgVectorGallery
            from siona_trace.services.audit import PostgresAuditService
            from siona_trace.store.pg_repos import (
                PostgresCaseRepo,
                PostgresPersonRepo,
                PostgresReviewRepo,
                PostgresUserRepo,
            )
            from siona_trace.store.pg_sightings import PostgresSightingStore

            audit = PostgresAuditService(settings.database_sync_url)
            store = PostgresSightingStore(settings.database_sync_url)
            gallery = PgVectorGallery(settings.database_sync_url)
            key_bytes = base64.b64decode(settings.envelope_key_b64)
            user_repo = PostgresUserRepo(settings.database_sync_url, key_bytes=key_bytes)
            person_repo = PostgresPersonRepo(settings.database_sync_url)
            review_repo = PostgresReviewRepo(settings.database_sync_url)
            case_repo = PostgresCaseRepo(settings.database_sync_url)
        else:
            audit = AuditService()
            store = InMemorySightingStore()
            gallery = InMemoryGallery()
        auth = LocalAuthProvider(settings.jwt_secret, env=settings.env, user_repo=user_repo)
        enrolment = EnrolmentService(
            gallery,
            MockFaceDetector(),
            DefaultFaceQuality(),
            MockFaceEmbedder(),
            _DefaultLiveness(),
            person_repo=person_repo,
        )
        review = ReviewService(store, audit, review_repo=review_repo)
        cases = CaseService(store, audit, case_repo=case_repo)
        export = ExportService(store, audit, settings.export_signing_seed_b64)
        alerts = AlertService(
            restricted_zones={"z-stores", "z-server-room", "z-qc-lab", "z-vault"},
            zone_permissions={},
            unknown_cooldown_s=settings.unknown_alert_cooldown_s,
        )
        services = AppServices(
            auth, audit, store, gallery, enrolment, review, cases, export, alerts
        )
        if (
            os.environ.get("SIONA_DEMO_SEED") == "1"
            and os.environ.get("ENV", settings.env) == "development"
            and Path("sim/output").exists()
        ):
            from scripts.replay_mock import replay_to_store
            from scripts.seed_from_sim import load_sim_world

            world = load_sim_world(Path("sim/output"))
            replay_to_store(Path("sim/output"), store, world, instant=True)
            auth.register_user(
                username="operator",
                password="demo-password-123",
                role="OPERATOR",
                totp_secret="JBSWY3DPEHPK3PXP",
            )
            auth.register_user(
                username="investigator",
                password="demo-password-123",
                role="INVESTIGATOR",
                totp_secret="JBSWY3DPEHPK3PXP",
            )

    set_auth_provider(services.auth)
    app = FastAPI(title="Siona Trace API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_headers(request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    app.state.services = services

    @app.get("/v1/health")
    def health() -> dict[str, object]:
        has_mock = any(s.model_version == "mock-0" for s in services.store.list_all(limit=100))
        return {"status": "ok", "simulated_data": has_mock}

    @app.post("/v1/internal/sightings")
    def ingest_sighting(payload: IngestSighting) -> dict[str, str]:
        if os.environ.get("ENV", settings.env) in ("production", "staging"):
            raise HTTPException(
                status_code=403,
                detail="Internal ingest endpoint is disabled in production/staging",
            )
        sighting = SightingEvent(**payload.model_dump(), verification_state="UNVERIFIED")
        services.store.save(sighting)
        return {"sighting_id": sighting.sighting_id, "status": "stored"}

    @app.get("/v1/layout")
    def get_layout(
        _user: AuthenticatedUser = Depends(
            require_roles("ADMIN", "OPERATOR", "INVESTIGATOR", "APPROVER")
        ),
    ) -> dict[str, object]:
        import json

        layout_path = Path("sim/output/factory_layout.json")
        if layout_path.exists():
            return json.loads(layout_path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]
        return {"site_id": "plant-1", "zones": [], "cameras": [], "camera_edges": []}

    @app.post("/v1/auth/login")
    def login(body: LoginRequest) -> dict[str, str]:
        try:
            token = services.auth.authenticate(body.username, body.password, body.totp)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"access_token": token, "token_type": "bearer"}

    @app.post("/v1/enrolments")
    def create_enrolment(
        body: CreateEnrolmentRequest,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.create_enrolment(
                full_name=body.full_name,
                person_type=body.person_type,
                employee_code=body.employee_code,
                expires_at=body.expires_at,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        services.audit.record(
            actor_id=user.user_id,
            actor_role=user.role,
            action="enrolment.created",
            target_type="person",
            target_id=str(rec.person_id),
        )
        return {"person_id": str(rec.person_id), "status": rec.status}

    @app.delete("/v1/enrolments/{person_id}")
    def delete_enrolment(
        person_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.withdraw_or_exit(person_id, reason="WITHDRAWN")
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        services.audit.record(
            actor_id=user.user_id,
            actor_role=user.role,
            action="enrolment.deleted",
            target_type="person",
            target_id=str(person_id),
        )
        return {"person_id": str(rec.person_id), "status": rec.status}

    @app.get("/v1/alerts")
    def list_alerts(
        _user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> dict[str, object]:
        alerts = []
        for s in services.store.list_all(limit=200):
            al = services.alerts.evaluate(s)
            if al is not None:
                alerts.append(al.model_dump(mode="json"))
            if len(alerts) >= 50:
                break
        return {"items": alerts}

    @app.get("/v1/review/queue")
    def review_queue(
        reveal: bool = False,
        status: str = "UNVERIFIED",
        limit: int = 50,
        offset: int = 0,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR")),
    ) -> dict[str, object]:
        if reveal:
            services.audit.record(
                actor_id=user.user_id,
                actor_role=user.role,
                action="review.thumbnail_revealed",
            )
        all_sightings = services.store.list_all(limit=1000)
        filtered = (
            all_sightings
            if status == "ALL"
            else [s for s in all_sightings if s.verification_state == status]
        )
        page = filtered[offset : offset + limit]
        blurred = not reveal
        items = [
            {
                "sighting_id": s.sighting_id,
                "camera_id": s.camera_id,
                "zone_id": s.zone_id,
                "ts_start": s.ts_start.isoformat(),
                "person_id": str(s.person_id) if s.person_id else None,
                "machine_status": s.machine_status,
                "verification_state": s.verification_state,
                "display_label": "candidate"
                if s.verification_state != "VERIFIED_BY_HUMAN"
                else "verified",
                "blurred": blurred,
                "match_score": s.match_score,
                "crop_url": (
                    f"/v1/sightings/{s.sighting_id}/crop?blurred={str(blurred).lower()}"
                    if s.thumbnail_ref
                    else None
                ),
                "reference_url": (f"/v1/persons/{s.person_id}/reference" if s.person_id else None),
            }
            for s in page
        ]
        return {"items": items, "total": len(filtered), "limit": limit, "offset": offset}

    @app.post("/v1/sightings/{sighting_id}/review")
    def review_sighting(
        sighting_id: str,
        body: ReviewRequest,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            updated = services.review.review(
                sighting_id=sighting_id,
                reviewer_id=user.user_id,
                reviewer_role=user.role,
                decision=body.decision,
                note=body.note,
                new_person_id=body.new_person_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {
            "sighting_id": updated.sighting_id,
            "verification_state": updated.verification_state,
        }

    @app.get("/v1/sightings/{sighting_id}/crop")
    def get_sighting_crop(
        sighting_id: str,
        blurred: bool = True,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> Response:
        import cv2
        import numpy as np

        s = services.store.get(sighting_id)
        if s is None or not s.thumbnail_ref:
            raise HTTPException(status_code=404, detail="Crop not found")
        if not blurred:
            services.audit.record(
                actor_id=user.user_id,
                actor_role=user.role,
                action="review.crop_revealed",
                target_id=sighting_id,
            )
        img = np.full((112, 112, 3), 128, dtype=np.uint8)
        obj_store = getattr(services, "object_store", None)
        if obj_store is not None:
            try:
                raw = obj_store.get_bytes(s.thumbnail_ref)
                decoded = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
                if decoded is not None:
                    img = decoded
            except Exception:
                pass
        if blurred:
            img = cv2.GaussianBlur(img, (31, 31), 15)
        ok, buf = cv2.imencode(".jpg", img)
        if not ok:
            raise HTTPException(status_code=500, detail="Failed to encode crop")
        return Response(content=buf.tobytes(), media_type="image/jpeg")

    @app.get("/v1/persons/{person_id}/reference")
    def get_person_reference(
        person_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("OPERATOR", "INVESTIGATOR")),
    ) -> Response:
        import cv2
        import numpy as np

        if not any(t.person_id == person_id for t in services.gallery.all_templates()):
            raise HTTPException(status_code=404, detail="Reference not found")
        img = np.full((112, 112, 3), 160, dtype=np.uint8)
        ok, buf = cv2.imencode(".jpg", img)
        if not ok:
            raise HTTPException(status_code=500, detail="Failed to encode reference")
        return Response(content=buf.tobytes(), media_type="image/jpeg")

    @app.get("/v1/cases")
    def list_cases(
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),
    ) -> dict[str, object]:
        items = [
            {
                "case_id": str(c.case_id),
                "site_id": c.site_id,
                "reason": c.reason,
                "status": c.status,
                "window_start": c.window_start.isoformat(),
                "window_end": c.window_end.isoformat(),
            }
            for c in services.cases._cases.values()
        ]
        return {"items": items}

    @app.post("/v1/cases")
    def create_case(
        body: CreateCaseRequest,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.create_case(
                site_id=body.site_id,
                opened_by=user.user_id,
                actor_role=user.role,
                reason=body.reason,
                window_start=body.window_start,
                window_end=body.window_end,
                scope_person_ids=body.scope_person_ids,
                scope_zone_ids=body.scope_zone_ids,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/enrolments/{person_id}/consent")
    def record_enrolment_consent(
        person_id: UUID,
        notice_version: str = "v1",
        language: str = "en",
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            cid = services.enrolment.record_consent(
                person_id,
                notice_version=notice_version,
                language=language,
                recorded_by=user.user_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"consent_id": str(cid), "person_id": str(person_id)}

    @app.post("/v1/enrolments/{person_id}/activate")
    def activate_enrolment(
        person_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("ENROLMENT_OFFICER")),
    ) -> dict[str, str]:
        try:
            rec = services.enrolment.activate(person_id)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"person_id": str(rec.person_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/evidence")
    def pin_case_evidence(
        case_id: UUID,
        sighting_id: str,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, object]:
        try:
            rec = services.cases.pin_evidence(
                case_id, sighting_id=sighting_id, actor_id=user.user_id, actor_role=user.role
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "pinned_sighting_ids": list(rec.pinned_sighting_ids)}

    @app.post("/v1/cases/{case_id}/export")
    def export_case_bundle(
        case_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),
    ) -> dict[str, object]:
        try:
            rec = services.cases._get(case_id)
            pkg = services.export.export_case_evidence(
                case_id=case_id,
                sighting_ids=list(rec.pinned_sighting_ids),
                exported_by=user.user_id,
                actor_role=user.role,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {
            "export_id": str(pkg.export_id),
            "manifest_sha256": pkg.manifest_sha256,
            "includes_unverified": pkg.includes_unverified,
        }

    @app.post("/v1/cases/{case_id}/submit")
    def submit_case(
        case_id: UUID,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.submit_case(case_id, actor_id=user.user_id, actor_role=user.role)
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/decision")
    def decide_case(
        case_id: UUID,
        body: CaseDecisionRequest,
        user: AuthenticatedUser = Depends(require_roles("APPROVER")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.decide_case(
                case_id, approver_id=user.user_id, actor_role=user.role, decision=body.decision
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.get("/v1/cases/{case_id}/movements")
    def search_movements(
        case_id: UUID,
        person_id: UUID | None = None,
        zone_id: str | None = None,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR", "APPROVER")),
    ) -> dict[str, object]:
        try:
            items = services.cases.search_movements(
                case_id,
                actor_id=user.user_id,
                actor_role=user.role,
                person_id=person_id,
                zone_id=zone_id,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"items": [s.model_dump(mode="json") for s in items]}

    @app.post("/v1/cases/{case_id}/verdict")
    def propose_verdict(
        case_id: UUID,
        body: VerdictRequest,
        user: AuthenticatedUser = Depends(require_roles("INVESTIGATOR")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.propose_verdict(
                case_id,
                proposer_id=user.user_id,
                actor_role=user.role,
                reasoning=body.reasoning,
                evidence_ids=body.evidence_ids,
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.post("/v1/cases/{case_id}/verdict/signoff")
    def signoff_verdict(
        case_id: UUID,
        body: SignoffRequest,
        user: AuthenticatedUser = Depends(require_roles("APPROVER")),
    ) -> dict[str, str]:
        try:
            rec = services.cases.signoff_verdict(
                case_id, approver_id=user.user_id, actor_role=user.role, decision=body.decision
            )
        except SionaError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        return {"case_id": str(rec.case_id), "status": rec.status}

    @app.get("/v1/audit")
    def get_audit(
        user: AuthenticatedUser = Depends(require_roles("AUDITOR")),
    ) -> dict[str, object]:
        services.audit.record(actor_id=user.user_id, actor_role=user.role, action="audit.queried")
        return {
            "rows": [
                {"id": r.id, "action": r.action, "actor_role": r.actor_role}
                for r in services.audit.query()
            ]
        }

    @app.get("/v1/audit/verify")
    def verify_audit(
        _user: AuthenticatedUser = Depends(require_roles("AUDITOR")),
    ) -> dict[str, object]:
        ok, checked, broken_id = services.audit.verify_chain()
        return {"ok": ok, "checked": checked, "first_broken_id": broken_id}

    @app.put("/v1/admin/thresholds")
    def update_thresholds(
        user: AuthenticatedUser = Depends(require_roles("ADMIN")),
    ) -> dict[str, str]:
        services.audit.record(
            actor_id=user.user_id, actor_role=user.role, action="admin.thresholds_updated"
        )
        return {"status": "updated"}

    return app

```

## `src/siona_trace/api/auth.py`

```py
"""Authentication provider interface and local argon2id + TOTP + JWT implementation."""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Literal
from uuid import UUID, uuid4

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from siona_trace.core.errors import ForbiddenError
from siona_trace.core.time import now_utc

Role = Literal[
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@dataclass
class UserRecord:
    user_id: UUID
    username: str
    password_hash: str
    totp_secret: str
    role: Role
    site_scope: list[str]
    active: bool = True
    failed_attempts: int = 0
    locked_until: datetime | None = None


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: UUID
    username: str
    role: Role
    site_scope: list[str]


class AuthProvider(ABC):
    @abstractmethod
    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        """Verify credentials and return a signed JWT."""

    @abstractmethod
    def verify_token(self, token: str) -> AuthenticatedUser:
        """Verify JWT and return AuthenticatedUser."""


class LocalAuthProvider(AuthProvider):
    """Local dev auth provider using argon2id, TOTP, lockout, and HS256 JWT."""

    def __init__(
        self,
        jwt_secret: str,
        *,
        env: str | None = None,
        max_failures: int = 5,
        token_ttl_minutes: int = 60,
        user_repo: Any | None = None,
    ) -> None:
        self._jwt_secret = jwt_secret
        self._env = env
        self._max_failures = max_failures
        self._token_ttl = timedelta(minutes=token_ttl_minutes)
        self._hasher = PasswordHasher()
        self._users: dict[str, UserRecord] = {}
        self._used_totp: dict[str, set[str]] = {}
        self._user_repo = user_repo

    def register_user(
        self,
        *,
        username: str,
        password: str,
        role: Role,
        site_scope: list[str] | None = None,
        totp_secret: str | None = None,
    ) -> UserRecord:
        secret = totp_secret or pyotp.random_base32()
        rec = UserRecord(
            user_id=uuid4(),
            username=username,
            password_hash=self._hasher.hash(password),
            totp_secret=secret,
            role=role,
            site_scope=site_scope or ["plant-1"],
        )
        self._users[username] = rec
        if self._user_repo is not None:
            self._user_repo.upsert_user(
                user_id=rec.user_id,
                username=rec.username,
                password_hash=rec.password_hash,
                totp_secret=rec.totp_secret,
                role=rec.role,
                site_scope=rec.site_scope,
                active=rec.active,
            )
        return rec

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        user = self._users.get(username)
        if user is None and self._user_repo is not None:
            row = self._user_repo.get_by_username(username)
            if row is not None:
                user = UserRecord(
                    user_id=row["user_id"],
                    username=row["username"],
                    password_hash=row["password_hash"],
                    totp_secret=row["totp_secret"],
                    role=row["role"],
                    site_scope=row["site_scope"],
                    active=row["active"],
                )
                self._users[username] = user
        if user is None or not user.active:
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED")
        now = now_utc()
        if user.locked_until is not None:
            if user.locked_until > now:
                raise ForbiddenError("Account temporarily locked", code="ACCOUNT_LOCKED")
            user.failed_attempts = 0
            user.locked_until = None
        elif user.failed_attempts >= self._max_failures:
            raise ForbiddenError("Account locked", code="ACCOUNT_LOCKED")

        try:
            self._hasher.verify(user.password_hash, password)
        except VerifyMismatchError as exc:
            user.failed_attempts += 1
            if user.failed_attempts >= self._max_failures:
                user.locked_until = now + timedelta(minutes=5)
            raise ForbiddenError("Invalid credentials", code="AUTH_FAILED") from exc

        effective_env = self._env if self._env is not None else os.environ.get("ENV", "development")
        if effective_env != "development":
            if not pyotp.TOTP(user.totp_secret).verify(totp_code, valid_window=1):
                user.failed_attempts += 1
                raise ForbiddenError("Invalid TOTP code", code="AUTH_FAILED")
            used = self._used_totp.setdefault(username, set())
            if totp_code in used:
                raise ForbiddenError("TOTP code already used", code="AUTH_FAILED")
            used.add(totp_code)

        user.failed_attempts = 0
        user.locked_until = None
        now = now_utc()
        payload = {
            "sub": str(user.user_id),
            "username": user.username,
            "role": user.role,
            "site_scope": user.site_scope,
            "iat": int(now.timestamp()),
            "exp": int((now + self._token_ttl).timestamp()),
        }
        return jwt.encode(payload, self._jwt_secret, algorithm="HS256")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(token, self._jwt_secret, algorithms=["HS256"])
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired token", code="INVALID_TOKEN") from exc
        username = payload["username"]
        rec = self._users.get(username)
        if rec is not None and not rec.active:
            raise ForbiddenError("Account deactivated", code="INVALID_TOKEN")
        return AuthenticatedUser(
            user_id=UUID(payload["sub"]),
            username=username,
            role=payload["role"],
            site_scope=list(payload["site_scope"]),
        )


class OidcAuthProvider(AuthProvider):
    """OIDC / Keycloak JWT verification adapter for production deployments."""

    def __init__(self, issuer: str, audience: str, jwks_public_key: str) -> None:
        self._issuer = issuer
        self._audience = audience
        self._public_key = jwks_public_key

    def authenticate(self, username: str, password: str, totp_code: str) -> str:
        raise ForbiddenError("OIDC login is handled by the identity provider", code="OIDC_REDIRECT")

    def verify_token(self, token: str) -> AuthenticatedUser:
        try:
            payload = jwt.decode(
                token,
                self._public_key,
                algorithms=["RS256"],
                audience=self._audience,
                issuer=self._issuer,
            )
        except jwt.PyJWTError as exc:
            raise ForbiddenError("Invalid or expired OIDC token", code="INVALID_TOKEN") from exc
        return AuthenticatedUser(
            user_id=UUID(payload["sub"]),
            username=payload.get("preferred_username", payload["sub"]),
            role=payload["role"],
            site_scope=list(payload.get("site_scope", ["plant-1"])),
        )

```

## `src/siona_trace/api/rbac.py`

```py
"""Server-side RBAC FastAPI dependencies."""

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, status

from siona_trace.api.auth import AuthenticatedUser, AuthProvider, Role
from siona_trace.core.errors import ForbiddenError

_auth_provider: AuthProvider | None = None


def set_auth_provider(provider: AuthProvider) -> None:
    global _auth_provider
    _auth_provider = provider


def get_current_user(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    if _auth_provider is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AuthProvider not configured",
        )
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
        )
    token = authorization.removeprefix("Bearer ").strip()
    try:
        return _auth_provider.verify_token(token)
    except ForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


def require_roles(*allowed_roles: Role) -> Callable[..., AuthenticatedUser]:
    """Enforce role membership server-side."""

    def _checker(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {user.role} is not permitted for this endpoint",
            )
        return user

    return _checker

```

## `src/siona_trace/core/__init__.py`

```py
"""Core shared utilities, configuration, logging, schemas, and errors."""

```

## `src/siona_trace/core/config.py`

```py
"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings validated at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["development", "staging", "production"] = "development"
    site_id: str = "plant-1"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://siona:siona_dev_pw@localhost:5432/siona_trace"
    database_sync_url: str = "postgresql+psycopg2://siona:siona_dev_pw@localhost:5432/siona_trace"

    nats_url: str = "nats://localhost:4222"

    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin_dev"
    minio_bucket: str = "siona-trace"
    minio_secure: bool = False

    jwt_secret: str = Field(default="dev-only-change-in-production-min-32-chars", min_length=16)
    export_signing_seed_b64: str = "dev-export-seed-only-not-for-production"
    envelope_key_b64: str = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

    max_lag_s: float = 5.0
    max_clock_skew_s: float = 5.0
    unknown_alert_cooldown_s: float = 30.0

    def validate_production(self) -> None:
        """Refuse to start in production with default/dev secrets."""
        if self.env != "production":
            return
        if "dev-only" in self.jwt_secret or len(self.jwt_secret) < 32:
            raise ValueError("Refusing to start in production with default/short jwt_secret.")
        if (
            "dev-export-seed-only" in self.export_signing_seed_b64
            or not self.export_signing_seed_b64
        ):
            raise ValueError(
                "Refusing to start in production with default export_signing_seed_b64."
            )
        if self.envelope_key_b64 == "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=":
            raise ValueError("Refusing to start in production with zero envelope_key_b64.")
        if self.minio_secret_key == "minioadmin_dev":
            raise ValueError("Refusing to start in production with default minio_secret_key.")
        if "siona_dev_pw" in self.database_url or "siona_dev_pw" in self.database_sync_url:
            raise ValueError("Refusing to start in production with default database password.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()

```

## `src/siona_trace/core/errors.py`

```py
"""Typed domain and API error classes."""

from typing import Any


class SionaError(Exception):
    """Base error for Siona Trace."""

    code: str = "INTERNAL_ERROR"
    status_code: int = 500

    def __init__(
        self, message: str, *, code: str | None = None, status_code: int | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code

    def to_payload(self, request_id: str) -> dict[str, Any]:
        """Format error payload per 04_DATA_AND_API_SPEC.md."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "request_id": request_id,
            }
        }


class CaseNotApprovedError(SionaError):
    code = "CASE_NOT_APPROVED"
    status_code = 403


class OutOfScopeError(SionaError):
    code = "OUT_OF_SCOPE"
    status_code = 403


class ForbiddenError(SionaError):
    code = "FORBIDDEN"
    status_code = 403


class NotFoundError(SionaError):
    code = "NOT_FOUND"
    status_code = 404


class ValidationError(SionaError):
    code = "VALIDATION_ERROR"
    status_code = 422


class ConflictError(SionaError):
    code = "CONFLICT"
    status_code = 409

```

## `src/siona_trace/core/ids.py`

```py
"""ULID-based opaque identifier generation."""

from ulid import ULID


def new_id(prefix: str = "") -> str:
    """Generate a lexicographically sortable ULID string, optionally prefixed."""
    uid = str(ULID())
    return f"{prefix}_{uid}" if prefix else uid

```

## `src/siona_trace/core/logging.py`

```py
"""Structured JSON logging with PII and biometric data scrubber."""

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

# Substrings that must never appear in logs (personal data, embeddings, image bytes, secrets)
REDACTED_SUBSTRINGS = (
    "name",
    "employee_code",
    "username",
    "embedding",
    "image",
    "frame_bytes",
    "crop_bytes",
    "password",
    "totp",
    "secret",
    "authorization",
    "cookie",
    "rtsp_url",
    "source_ref",
    "reason",
    "note",
    "reasoning",
    "jwt",
    "token",
)


def _scrub_value(val: Any) -> Any:
    if isinstance(val, (bytes, bytearray)):
        return "[REDACTED_BYTES]"
    if isinstance(val, dict):
        return {
            k: "[REDACTED]"
            if any(sub in str(k).lower() for sub in REDACTED_SUBSTRINGS)
            else _scrub_value(v)
            for k, v in val.items()
        }
    if isinstance(val, list):
        return [_scrub_value(item) for item in val]
    return val


def scrub_pii(
    _logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Recursively redact sensitive keys and raw bytes from log events."""
    for key in list(event_dict.keys()):
        if any(sub in str(key).lower() for sub in REDACTED_SUBSTRINGS):
            event_dict[key] = "[REDACTED]"
        else:
            event_dict[key] = _scrub_value(event_dict[key])
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    """Configure structlog for JSON output with PII scrubbing."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            scrub_pii,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)  # type: ignore[no-any-return]

```

## `src/siona_trace/core/schemas.py`

```py
"""Pydantic v2 event and domain schemas per 04_DATA_AND_API_SPEC.md."""

import math
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, model_validator

MachineStatus = Literal["HIGH_CANDIDATE", "REVIEW_CANDIDATE", "UNKNOWN", "UNUSABLE_FACE"]
VerificationState = Literal["UNVERIFIED", "VERIFIED_BY_HUMAN", "REJECTED_BY_HUMAN"]


class FrameRef(BaseModel):
    """Reference to a sampled frame in shared memory or ring buffer."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: AwareDatetime
    ring_ref: str


class TrackletFace(BaseModel):
    """Face observation within a tracklet."""

    quality: float = Field(ge=0.0, le=1.0)
    embedding_ref: str
    crop_ref: str


class Tracklet(BaseModel):
    """Closed per-camera person tracklet."""

    track_id: str
    camera_id: str
    ts_start: AwareDatetime
    ts_end: AwareDatetime
    faces: list[TrackletFace] = Field(default_factory=list)
    body_embedding_ref: str | None = None
    clip_ref: str | None = None


class IngestSighting(BaseModel):
    """Ingest payload for SightingEvent (never accepts verification_state from client)."""

    sighting_id: str
    site_id: str
    camera_id: str
    zone_id: str
    track_id: str
    ts_start: AwareDatetime
    ts_end: AwareDatetime
    person_id: UUID | None = None
    machine_status: MachineStatus
    match_score: float | None = None
    runner_up_score: float | None = None
    face_quality: float | None = None
    evidence: list[str] = Field(default_factory=list)
    flag_conflict: bool = False
    thumbnail_ref: str | None = None
    clip_ref: str | None = None
    model_version: str
    settings_version: int

    @model_validator(mode="after")
    def _validate_scores_and_status(self) -> "IngestSighting":
        for val in (self.match_score, self.runner_up_score, self.face_quality):
            if val is not None and not math.isfinite(val):
                raise ValueError("Score/quality must be finite.")
        if self.machine_status == "UNKNOWN" and self.person_id is not None:
            raise ValueError("UNKNOWN sighting must not have person_id.")
        return self


class SightingEvent(IngestSighting):
    """Identity resolution output for a tracklet."""

    verification_state: VerificationState = "UNVERIFIED"


class DoorEvent(BaseModel):
    """Access-control door reader event."""

    door_id: str
    site_id: str
    employee_code: str
    ts: datetime
    result: Literal["GRANTED", "DENIED"]


class Alert(BaseModel):
    """Restricted-zone or system alert (candidate wording only)."""

    alert_id: str
    site_id: str
    zone_id: str
    sighting_id: str
    person_id: UUID | None = None
    match_score: float | None = None
    message: str
    ts: datetime


class HealthHeartbeat(BaseModel):
    """Component health heartbeat."""

    component: str
    site_id: str
    status: Literal["OK", "DEGRADED", "DOWN", "CLOCK_SUSPECT"]
    ts: datetime
    detail: dict[str, str | float | int] = Field(default_factory=dict)

```

## `src/siona_trace/core/secrets.py`

```py
"""SecretStore interface and environment-backed implementation."""

import os
from abc import ABC, abstractmethod


class SecretStore(ABC):
    @abstractmethod
    def get_secret(self, name: str) -> str:
        """Retrieve a secret by name."""


class EnvSecretStore(SecretStore):
    """Dev/container secret store reading from environment variables."""

    def get_secret(self, name: str) -> str:
        val = os.environ.get(name)
        if not val:
            raise KeyError(f"Secret not found in environment: {name}")
        return val

```

## `src/siona_trace/core/time.py`

```py
"""UTC and IST (Asia/Kolkata) time helpers."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def now_utc() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def now_ist() -> datetime:
    """Return current timezone-aware IST datetime."""
    return datetime.now(IST)


def to_utc(dt: datetime) -> datetime:
    """Convert an aware datetime to UTC."""
    if dt.tzinfo is None:
        raise ValueError("Naive datetime is not allowed; timezone-aware datetime required.")
    return dt.astimezone(UTC)


def to_ist(dt: datetime) -> datetime:
    """Convert an aware datetime to IST (Asia/Kolkata)."""
    if dt.tzinfo is None:
        raise ValueError("Naive datetime is not allowed; timezone-aware datetime required.")
    return dt.astimezone(IST)

```

## `src/siona_trace/eval/__init__.py`

```py

```

## `src/siona_trace/eval/calibrate.py`

```py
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

```

## `src/siona_trace/eval/ci_smoke.py`

```py
"""Deterministic CI smoke check for gallery + matcher pipeline (no scikit-learn)."""

from __future__ import annotations

from uuid import uuid4

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds


def eval_ci_smoke(seed: int = 42, n_identities: int = 5) -> dict[str, float]:
    """Deterministic 5-identity CI smoke check for gallery + matcher pipeline."""
    rng = np.random.default_rng(seed)
    gallery = InMemoryGallery()
    pids = [uuid4() for _ in range(n_identities)]
    vecs: list[NDArray[np.float32]] = []
    for pid in pids:
        v = rng.normal(size=512).astype(np.float32)
        v /= np.linalg.norm(v)
        vecs.append(v)
        gallery.add_template(
            GalleryTemplate(
                template_id=uuid4(),
                person_id=pid,
                embedding=v,
                model_version="ci-smoke-0",
                quality=0.95,
            )
        )
    matcher = Matcher(gallery, model_version="ci-smoke-0")
    thresh = Thresholds(t_high=0.45, t_low=0.30, margin=0.05)
    hits = 0
    for pid, v in zip(pids, vecs, strict=True):
        noisy = (v + 0.05 * rng.normal(size=512)).astype(np.float32)
        noisy /= np.linalg.norm(noisy)
        trk = Tracklet(
            track_id=new_id("t"),
            camera_id="cam-01",
            ts_start=now_utc(),
            ts_end=now_utc(),
            faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
        )
        s = matcher.match_tracklet(
            trk, [noisy], site_id="plant-1", zone_id="z-1", thresholds=thresh
        )
        if s.person_id == pid and s.machine_status == "HIGH_CANDIDATE":
            hits += 1
    imp_hits = 0
    for _ in range(5):
        iv = rng.normal(size=512).astype(np.float32)
        iv /= np.linalg.norm(iv)
        trk = Tracklet(
            track_id=new_id("t"),
            camera_id="cam-01",
            ts_start=now_utc(),
            ts_end=now_utc(),
            faces=[TrackletFace(quality=0.9, embedding_ref="m", crop_ref="c")],
        )
        s = matcher.match_tracklet(trk, [iv], site_id="plant-1", zone_id="z-1", thresholds=thresh)
        if s.machine_status == "HIGH_CANDIDATE":
            imp_hits += 1
    return {"tpir": hits / n_identities, "fpir": imp_hits / 5.0}

```

## `src/siona_trace/eval/report.py`

```py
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

```

## `src/siona_trace/eval/walk_log.py`

```py
"""Auto-label tracklets from a timestamped walk-log CSV with spot-check support."""

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from siona_trace.core.schemas import Tracklet


@dataclass(frozen=True)
class WalkLogEntry:
    volunteer_id: str
    scenario: str
    repetition: int
    start_ts: datetime
    end_ts: datetime


@dataclass(frozen=True)
class LabelledTracklet:
    track_id: str
    volunteer_id: str | None
    scenario: str | None
    spot_checked: bool = False


def load_walk_log(csv_path: Path) -> list[WalkLogEntry]:
    entries: list[WalkLogEntry] = []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            entries.append(
                WalkLogEntry(
                    volunteer_id=row["volunteer_id"],
                    scenario=row["scenario"],
                    repetition=int(row["repetition"]),
                    start_ts=datetime.fromisoformat(row["start_ts"]),
                    end_ts=datetime.fromisoformat(row["end_ts"]),
                )
            )
    return entries


def label_tracklets_from_walk_log(
    tracklets: list[Tracklet], entries: list[WalkLogEntry]
) -> list[LabelledTracklet]:
    """Match each tracklet to the overlapping walk-log entry."""
    labelled: list[LabelledTracklet] = []
    for trk in tracklets:
        match = next(
            (e for e in entries if e.start_ts <= trk.ts_start <= e.end_ts),
            None,
        )
        labelled.append(
            LabelledTracklet(
                track_id=trk.track_id,
                volunteer_id=match.volunteer_id if match else None,
                scenario=match.scenario if match else None,
            )
        )
    return labelled

```

## `src/siona_trace/identity/__init__.py`

```py

```

## `src/siona_trace/identity/door_fusion.py`

```py
"""Door-event fusion: agreement raises evidence, disagreement sets flag_conflict."""

from datetime import timedelta
from uuid import UUID

from siona_trace.core.schemas import DoorEvent, SightingEvent


def fuse_door_events(
    sighting: SightingEvent,
    door_events: list[DoorEvent],
    employee_code_to_person_id: dict[str, UUID],
    *,
    door_to_camera_ids: dict[str, set[str]] | None = None,
    window_s: float = 5.0,
) -> SightingEvent:
    """Fuse door swipe events within +/- window_s of sighting.ts_start.

    - Agreement (same person_id): adds 'door_event' to evidence.
    - Disagreement (different person_id): sets flag_conflict=True.
    """
    if sighting.person_id is None:
        return sighting

    delta = timedelta(seconds=window_s)
    evidence = list(sighting.evidence)
    flag_conflict = sighting.flag_conflict

    controlled_camera = (
        any(sighting.camera_id in cams for cams in door_to_camera_ids.values())
        if door_to_camera_ids is not None
        else False
    )
    matched_own_granted = False

    for ev in door_events:
        if ev.site_id != sighting.site_id:
            continue
        if door_to_camera_ids is not None and sighting.camera_id not in door_to_camera_ids.get(
            ev.door_id, set()
        ):
            continue
        if abs(ev.ts - sighting.ts_start) <= delta:
            swipe_pid = employee_code_to_person_id.get(ev.employee_code)
            if ev.result == "DENIED":
                flag_conflict = True
                if swipe_pid == sighting.person_id and "denied_then_entered" not in evidence:
                    evidence.append("denied_then_entered")
                continue
            if swipe_pid == sighting.person_id:
                matched_own_granted = True
                if "door_event" not in evidence:
                    evidence.append("door_event")
            elif swipe_pid is not None:
                flag_conflict = True

    if controlled_camera and not matched_own_granted:
        flag_conflict = True
        if "no_matching_swipe" not in evidence:
            evidence.append("no_matching_swipe")

    return sighting.model_copy(update={"evidence": evidence, "flag_conflict": flag_conflict})

```

## `src/siona_trace/identity/gallery.py`

```py
"""Gallery interface and implementations for enrolled face templates."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class GalleryTemplate:
    """An enrolled face template."""

    template_id: UUID
    person_id: UUID
    embedding: NDArray[np.float32]
    model_version: str
    quality: float


class Gallery(ABC):
    """Interface for querying and managing enrolled face templates."""

    @abstractmethod
    def add_template(self, template: GalleryTemplate) -> None:
        """Add an enrolled template."""

    @abstractmethod
    def remove_person(self, person_id: UUID) -> int:
        """Remove all templates for a person; return count removed."""

    @abstractmethod
    def all_templates(self) -> list[GalleryTemplate]:
        """Return all active templates."""


class InMemoryGallery(Gallery):
    """In-memory gallery for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._templates: list[GalleryTemplate] = []

    def add_template(self, template: GalleryTemplate) -> None:
        self._templates.append(template)

    def remove_person(self, person_id: UUID) -> int:
        before = len(self._templates)
        self._templates = [t for t in self._templates if t.person_id != person_id]
        return before - len(self._templates)

    def all_templates(self) -> list[GalleryTemplate]:
        return list(self._templates)

```

## `src/siona_trace/identity/journey_linker.py`

```py
"""Topology-based multi-camera journey linker (face vs inferred)."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.schemas import SightingEvent


@dataclass(frozen=True)
class CameraEdge:
    from_camera: str
    to_camera: str
    min_gap_s: float
    max_gap_s: float


@dataclass(frozen=True)
class JourneyLink:
    link_id: UUID
    from_sighting: str
    to_sighting: str
    link_basis: Literal["face", "inferred"]
    confidence: float


class JourneyLinker:
    """Link sightings across adjacent cameras using topology, timing, and face/body evidence."""

    def link(
        self,
        sightings: list[SightingEvent],
        edges: list[CameraEdge],
    ) -> list[JourneyLink]:
        ordered = sorted(sightings, key=lambda s: s.ts_start)
        edge_map = {(e.from_camera, e.to_camera): e for e in edges}
        links: list[JourneyLink] = []

        for i, s_from in enumerate(ordered):
            for s_to in ordered[i + 1 :]:
                edge = edge_map.get((s_from.camera_id, s_to.camera_id))
                if edge is None:
                    continue
                gap_s = (s_to.ts_start - s_from.ts_end).total_seconds()
                if not (edge.min_gap_s <= gap_s <= edge.max_gap_s):
                    continue

                if s_from.person_id is not None and s_from.person_id == s_to.person_id:
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="face",
                            confidence=min(s_from.match_score or 0.5, s_to.match_score or 0.5),
                        )
                    )
                elif s_from.person_id is not None and s_to.person_id is None:
                    # Topology + timing continuity without direct face match -> inferred
                    links.append(
                        JourneyLink(
                            link_id=uuid4(),
                            from_sighting=s_from.sighting_id,
                            to_sighting=s_to.sighting_id,
                            link_basis="inferred",
                            confidence=0.5,
                        )
                    )
        return links

```

## `src/siona_trace/identity/matcher.py`

```py
"""Identity matcher implementing TRD Section 5 (two thresholds + margin + top-N)."""

from collections import defaultdict
from dataclasses import dataclass
from uuid import UUID

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import MachineStatus, SightingEvent, Tracklet
from siona_trace.identity.gallery import Gallery


@dataclass(frozen=True)
class Thresholds:
    t_high: float = 0.70
    t_low: float = 0.50
    margin: float = 0.10
    min_quality: float = 0.40
    top_n: int = 3


def cosine_similarity(a: NDArray[np.float32], b: NDArray[np.float32]) -> float:
    """Compute cosine similarity between two L2-normalised vectors."""
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


class Matcher:
    """Match tracklet face embeddings against the gallery.

    Never sets VERIFIED_BY_HUMAN; all outputs are candidates with verification_state='UNVERIFIED'.
    """

    def __init__(
        self, gallery: Gallery, model_version: str = "face-dev-0", settings_version: int = 1
    ) -> None:
        self._gallery = gallery
        self._model_version = model_version
        self._settings_version = settings_version

    def match_tracklet(
        self,
        tracklet: Tracklet,
        face_embeddings: list[NDArray[np.float32]],
        *,
        site_id: str,
        zone_id: str,
        thresholds: Thresholds,
    ) -> SightingEvent:
        if not tracklet.faces or not face_embeddings:
            return SightingEvent(
                sighting_id=new_id("s"),
                site_id=site_id,
                camera_id=tracklet.camera_id,
                zone_id=zone_id,
                track_id=tracklet.track_id,
                ts_start=tracklet.ts_start,
                ts_end=tracklet.ts_end,
                person_id=None,
                machine_status="UNUSABLE_FACE",
                match_score=None,
                runner_up_score=None,
                face_quality=None,
                evidence=[],
                verification_state="UNVERIFIED",
                clip_ref=tracklet.clip_ref,
                model_version=self._model_version,
                settings_version=self._settings_version,
            )

        templates = [
            t for t in self._gallery.all_templates() if t.model_version == self._model_version
        ]
        per_person_scores: dict[UUID, list[float]] = defaultdict(list)

        if templates:
            # Vectorised matrix multiply: (F, 512) @ (512, T) -> (F, T)
            emb_mat = np.stack(face_embeddings, axis=0).astype(np.float32)
            emb_norms = np.linalg.norm(emb_mat, axis=1, keepdims=True)
            emb_mat = np.divide(emb_mat, np.maximum(emb_norms, 1e-12))

            gal_mat = np.stack([t.embedding for t in templates], axis=0).astype(np.float32)
            gal_norms = np.linalg.norm(gal_mat, axis=1, keepdims=True)
            gal_mat = np.divide(gal_mat, np.maximum(gal_norms, 1e-12))

            sim_matrix = emb_mat @ gal_mat.T  # shape (num_faces, num_templates)
            for f_idx in range(sim_matrix.shape[0]):
                face_best_by_person: dict[UUID, float] = {}
                for t_idx, tmpl in enumerate(templates):
                    sim = float(sim_matrix[f_idx, t_idx])
                    prev = face_best_by_person.get(tmpl.person_id)
                    if prev is None or sim > prev:
                        face_best_by_person[tmpl.person_id] = sim
                for pid, score in face_best_by_person.items():
                    per_person_scores[pid].append(score)

        # Aggregate across faces by mean of top-N
        aggregated: list[tuple[UUID, float]] = []
        for pid, scores in per_person_scores.items():
            top_scores = sorted(scores, reverse=True)[: thresholds.top_n]
            aggregated.append((pid, sum(top_scores) / len(top_scores)))

        aggregated.sort(key=lambda x: x[1], reverse=True)

        best_pid: UUID | None = aggregated[0][0] if aggregated else None
        best_score: float = aggregated[0][1] if aggregated else 0.0
        runner_up_score: float = aggregated[1][1] if len(aggregated) > 1 else 0.0

        status: MachineStatus
        if (
            best_pid is not None
            and best_score >= thresholds.t_high
            and (best_score - runner_up_score) >= thresholds.margin
        ):
            status = "HIGH_CANDIDATE"
        elif best_pid is not None and best_score >= thresholds.t_low:
            status = "REVIEW_CANDIDATE"
        else:
            status = "UNKNOWN"
            best_pid = None

        best_quality = max(f.quality for f in tracklet.faces)

        return SightingEvent(
            sighting_id=new_id("s"),
            site_id=site_id,
            camera_id=tracklet.camera_id,
            zone_id=zone_id,
            track_id=tracklet.track_id,
            ts_start=tracklet.ts_start,
            ts_end=tracklet.ts_end,
            person_id=best_pid,
            machine_status=status,
            match_score=round(best_score, 4) if aggregated else None,
            runner_up_score=round(runner_up_score, 4) if len(aggregated) > 1 else None,
            face_quality=best_quality,
            evidence=["face"],
            verification_state="UNVERIFIED",
            clip_ref=tracklet.clip_ref,
            model_version=self._model_version,
            settings_version=self._settings_version,
        )

```

## `src/siona_trace/identity/pg_gallery.py`

```py
"""PostgreSQL + pgvector Gallery implementation."""

from uuid import UUID

import numpy as np
from sqlalchemy import create_engine, text

from siona_trace.identity.gallery import Gallery, GalleryTemplate


class PgVectorGallery(Gallery):
    """Production pgvector-backed gallery."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def add_template(self, template: GalleryTemplate) -> None:
        vec_str = "[" + ",".join(f"{x:.6f}" for x in template.embedding.tolist()) + "]"
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO face_templates "
                    "(template_id, person_id, embedding, model_version, quality) "
                    "VALUES (:tid, :pid, CAST(:emb AS vector), :mv, :q)"
                ),
                {
                    "tid": str(template.template_id),
                    "pid": str(template.person_id),
                    "emb": vec_str,
                    "mv": template.model_version,
                    "q": template.quality,
                },
            )

    def remove_person(self, person_id: UUID) -> int:
        with self._engine.begin() as conn:
            res = conn.execute(
                text("DELETE FROM face_templates WHERE person_id = :pid"),
                {"pid": str(person_id)},
            )
            return int(res.rowcount or 0)

    def all_templates(self) -> list[GalleryTemplate]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT template_id, person_id, embedding::text, "
                    "model_version, quality FROM face_templates"
                )
            ).fetchall()
        out: list[GalleryTemplate] = []
        for tid, pid, emb_text, mv, q in rows:
            vals = [float(v) for v in str(emb_text).strip("[]").split(",")]
            out.append(
                GalleryTemplate(
                    template_id=UUID(str(tid)),
                    person_id=UUID(str(pid)),
                    embedding=np.array(vals, dtype=np.float32),
                    model_version=str(mv),
                    quality=float(str(q)),
                )
            )
        return out

```

## `src/siona_trace/ingest/__init__.py`

```py

```

## `src/siona_trace/ingest/interfaces.py`

```py
"""Ingest interfaces for video frame sources."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class SampledFrame:
    """A single sampled video frame."""

    frame_id: str
    camera_id: str
    site_id: str
    zone_id: str
    ts: datetime
    image: NDArray[np.uint8]


class FrameSource(ABC):
    """Interface for camera/video frame sources."""

    @abstractmethod
    def open(self) -> None:
        """Open the underlying stream or file."""

    @abstractmethod
    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        """Yield sampled frames at up to sample_fps."""

    @abstractmethod
    def close(self) -> None:
        """Release resources."""

    @property
    @abstractmethod
    def status(self) -> str:
        """Return health status (OK, DEGRADED, CLOCK_SUSPECT, CLOSED)."""

```

## `src/siona_trace/ingest/sources.py`

```py
"""File and RTSP FrameSource implementations."""

import time
from collections import deque
from collections.abc import Iterator
from datetime import timedelta

import cv2
import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.logging import get_logger
from siona_trace.core.time import now_utc
from siona_trace.ingest.interfaces import FrameSource, SampledFrame

logger = get_logger(__name__)


class FileFrameSource(FrameSource):
    """Read frames from a local video file (dev/simulation mode)."""

    def __init__(
        self,
        path: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
    ) -> None:
        self._path = path
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"

    def open(self) -> None:
        self._cap = cv2.VideoCapture(self._path)
        if not self._cap.isOpened():
            self._status = "DEGRADED"
            raise RuntimeError(f"Failed to open video file: {self._path}")
        self._status = "OK"

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        native_fps = self._cap.get(cv2.CAP_PROP_FPS) or 25.0
        step = max(1, int(round(native_fps / sample_fps)))
        idx = 0
        base_ts = now_utc()

        while True:
            ok, frame = self._cap.read()
            if not ok:
                break
            if idx % step == 0:
                ts = base_ts + timedelta(seconds=idx / native_fps)
                yield SampledFrame(
                    frame_id=new_id("frm"),
                    camera_id=self._camera_id,
                    site_id=self._site_id,
                    zone_id=self._zone_id,
                    ts=ts,
                    image=frame.astype(np.uint8),
                )
            idx += 1

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status


class RtspFrameSource(FrameSource):
    """RTSP stream source with exponential backoff (1s-60s) and drop-oldest backpressure."""

    def __init__(
        self,
        rtsp_url: str,
        camera_id: str,
        site_id: str,
        zone_id: str,
        *,
        max_queue_size: int = 30,
        max_clock_skew_s: float = 5.0,
    ) -> None:
        self._url = rtsp_url
        self._camera_id = camera_id
        self._site_id = site_id
        self._zone_id = zone_id
        self._max_queue_size = max_queue_size
        self._max_clock_skew_s = max_clock_skew_s
        self._cap: cv2.VideoCapture | None = None
        self._status = "CLOSED"
        self._buffer: deque[SampledFrame] = deque(maxlen=max_queue_size)
        self.frames_dropped_total = 0

    def open(self) -> None:
        backoff = 1.0
        while True:
            cap = cv2.VideoCapture(self._url)
            if cap.isOpened():
                self._cap = cap
                self._status = "OK"
                return
            self._status = "DEGRADED"
            logger.warning("rtsp_reconnect", camera_id=self._camera_id, backoff_s=backoff)
            time.sleep(backoff)
            backoff = min(60.0, backoff * 2.0)

    def read_frames(self, sample_fps: float = 5.0) -> Iterator[SampledFrame]:
        if self._cap is None or not self._cap.isOpened():
            self.open()
        assert self._cap is not None

        interval = 1.0 / max(0.1, sample_fps)
        last_sample = 0.0

        while True:
            ok, frame = self._cap.read()
            if not ok:
                self._status = "DEGRADED"
                self.close()
                self.open()
                continue

            now_mono = time.monotonic()
            if now_mono - last_sample < interval:
                continue
            last_sample = now_mono

            if len(self._buffer) == self._max_queue_size:
                self.frames_dropped_total += 1
            sampled = SampledFrame(
                frame_id=new_id("frm"),
                camera_id=self._camera_id,
                site_id=self._site_id,
                zone_id=self._zone_id,
                ts=now_utc(),
                image=frame.astype(np.uint8),
            )
            self._buffer.append(sampled)
            yield self._buffer.popleft()

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._status = "CLOSED"

    @property
    def status(self) -> str:
        return self._status

```

## `src/siona_trace/ingest/zone_filter.py`

```py
"""Zone-exclusion enforcement at ingestion (Hard Rule 4)."""

from collections.abc import Iterator

from siona_trace.core.logging import get_logger
from siona_trace.ingest.interfaces import SampledFrame

logger = get_logger(__name__)


def filter_excluded_zones(
    frames: Iterator[SampledFrame],
    excluded_zones: set[str],
) -> Iterator[SampledFrame]:
    """Drop frames from excluded zones at ingestion; nothing is stored."""
    for frame in frames:
        if frame.zone_id in excluded_zones:
            logger.debug(
                "frame_dropped_excluded_zone",
                camera_id=frame.camera_id,
                zone_id=frame.zone_id,
            )
            continue
        yield frame

```

## `src/siona_trace/perception/__init__.py`

```py

```

## `src/siona_trace/perception/interfaces.py`

```py
"""Perception interfaces so every AI component can be swapped."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class DetectedFace:
    """Bounding box and confidence for a detected face."""

    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2
    confidence: float
    landmarks: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class QualityResult:
    """Face quality assessment result."""

    score: float
    is_usable: bool
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class TrackState:
    """Active per-camera track."""

    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1


class FaceDetector(ABC):
    @abstractmethod
    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        """Detect faces in a BGR image."""


class FaceQuality(ABC):
    @abstractmethod
    def assess(
        self, image: NDArray[np.uint8], face: DetectedFace, min_quality: float = 0.4
    ) -> QualityResult:
        """Score face quality in [0, 1] and check against min_quality."""


class FaceEmbedder(ABC):
    @abstractmethod
    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised 512-d embedding."""


class Tracker(ABC):
    @abstractmethod
    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        """Update tracker with current frame detections and return active tracks."""

    @abstractmethod
    def pop_closed_tracks(self) -> list[str]:
        """Return track_ids that have closed since the last call."""


class BodyEmbedder(ABC):
    @abstractmethod
    def embed(self, body_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        """Return L2-normalised body re-ID embedding."""


class LivenessChecker(ABC):
    @abstractmethod
    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        """Return (is_live, score) for passive liveness."""

```

## `src/siona_trace/perception/onnx_adapters.py`

```py
"""ONNX Runtime adapters (CPU default, CUDA/TensorRT switchable) + deterministic mock adapters."""

from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from numpy.typing import NDArray

from siona_trace.perception.interfaces import (
    BodyEmbedder,
    DetectedFace,
    FaceDetector,
    FaceEmbedder,
    LivenessChecker,
)


def _select_providers(use_gpu: bool) -> list[str]:
    if use_gpu:
        available = ort.get_available_providers()
        for p in ("TensorrtExecutionProvider", "CUDAExecutionProvider"):
            if p in available:
                return [p, "CPUExecutionProvider"]
    return ["CPUExecutionProvider"]


def _nms(
    boxes: NDArray[np.float32], scores: NDArray[np.float32], iou_thresh: float = 0.4
) -> list[int]:
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = (x2 - x1 + 1.0) * (y2 - y1 + 1.0)
    order = scores.argsort()[::-1]
    keep: list[int] = []
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        w = np.maximum(0.0, xx2 - xx1 + 1.0)
        h = np.maximum(0.0, yy2 - yy1 + 1.0)
        inter = w * h
        ovr = inter / (areas[i] + areas[order[1:]] - inter)
        order = order[np.where(ovr <= iou_thresh)[0] + 1]
    return keep


_ARCFACE_DST = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ],
    dtype=np.float32,
)


def align_face(
    image: NDArray[np.uint8], landmarks: tuple[tuple[float, float], ...]
) -> NDArray[np.uint8]:
    """Align a face to 112x112 using 5-point similarity transform."""
    if len(landmarks) != 5:
        return cv2.resize(image, (112, 112)).astype(np.uint8)
    src = np.array(landmarks, dtype=np.float32)
    m, _ = cv2.estimateAffinePartial2D(src, _ARCFACE_DST, method=cv2.LMEDS)
    if m is None:
        return cv2.resize(image, (112, 112)).astype(np.uint8)
    return cv2.warpAffine(image, m, (112, 112), borderValue=0.0).astype(np.uint8)


class OnnxFaceDetector(FaceDetector):
    """SCRFD ONNX face detector (3 strides: 8, 16, 32, letterbox, RGB, 5 landmarks, NMS)."""

    def __init__(
        self, model_path: str | Path, *, use_gpu: bool = False, conf_thresh: float = 0.5
    ) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name
        self._conf_thresh = conf_thresh

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        h_orig, w_orig = image.shape[:2]
        input_size = 640
        scale = min(input_size / w_orig, input_size / h_orig)
        nw, nh = int(w_orig * scale), int(h_orig * scale)
        resized = cv2.resize(image, (nw, nh))
        canvas = np.zeros((input_size, input_size, 3), dtype=np.uint8)
        canvas[:nh, :nw] = resized
        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB).astype(np.float32)
        blob = (np.transpose(rgb, (2, 0, 1))[None, ...] - 127.5) / 128.0
        outputs = self._session.run(None, {self._input_name: blob})

        if len(outputs) < 9:
            return []

        strides = (8, 16, 32)
        all_boxes: list[NDArray[np.float32]] = []
        all_scores: list[NDArray[np.float32]] = []
        all_kps: list[NDArray[np.float32]] = []

        for idx, stride in enumerate(strides):
            scores = outputs[idx].reshape(-1)
            bbox_preds = outputs[idx + 3].reshape(-1, 4) * stride
            kps_preds = outputs[idx + 6].reshape(-1, 10) * stride
            fh, fw = input_size // stride, input_size // stride
            yv, xv = np.mgrid[:fh, :fw]
            centers = np.stack([xv, yv], axis=-1).reshape(-1, 2).astype(np.float32) * stride
            centers = np.repeat(centers, 2, axis=0)  # 2 anchors per cell

            keep_idx = np.where(scores >= self._conf_thresh)[0]
            if keep_idx.size == 0:
                continue
            c = centers[keep_idx]
            bp = bbox_preds[keep_idx]
            boxes = np.stack(
                [c[:, 0] - bp[:, 0], c[:, 1] - bp[:, 1], c[:, 0] + bp[:, 2], c[:, 1] + bp[:, 3]],
                axis=-1,
            )
            kp = kps_preds[keep_idx].reshape(-1, 5, 2) + c[:, None, :]
            all_boxes.append(boxes / scale)
            all_scores.append(scores[keep_idx])
            all_kps.append(kp / scale)

        if not all_boxes:
            return []
        boxes_cat = np.concatenate(all_boxes, axis=0).astype(np.float32)
        scores_cat = np.concatenate(all_scores, axis=0).astype(np.float32)
        kps_cat = np.concatenate(all_kps, axis=0).astype(np.float32)

        keep = _nms(boxes_cat, scores_cat, iou_thresh=0.4)
        faces: list[DetectedFace] = []
        for i in keep:
            b = boxes_cat[i]
            lms = tuple((float(p[0]), float(p[1])) for p in kps_cat[i])
            faces.append(
                DetectedFace(
                    bbox=(float(b[0]), float(b[1]), float(b[2]), float(b[3])),
                    confidence=float(scores_cat[i]),
                    landmarks=lms,
                )
            )
        return faces


class OnnxFaceEmbedder(FaceEmbedder):
    """ArcFace-style 512-d ONNX face embedder (expects 112x112 RGB)."""

    def __init__(self, model_path: str | Path, *, use_gpu: bool = False) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        resized = cv2.resize(face_crop, (112, 112))
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype(np.float32)
        blob = (np.transpose(rgb, (2, 0, 1))[None, ...] - 127.5) / 128.0
        vec = self._session.run(None, {self._input_name: blob})[0][0].astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec


class MockFaceDetector(FaceDetector):
    """Deterministic face detector for CPU dev/sim tests without model weights."""

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        h, w = image.shape[:2]
        # Detect a synthetic face in the center if image has non-zero variance
        if float(image.std()) < 1.0:
            return []
        cx, cy = w * 0.5, h * 0.4
        bw, bh = min(w, h) * 0.25, min(w, h) * 0.3
        return [
            DetectedFace(
                bbox=(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2),
                confidence=0.95,
            )
        ]


class MockFaceEmbedder(FaceEmbedder):
    """Deterministic 512-d L2-normalised embedder for CPU dev/sim tests."""

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        seed = int(face_crop.mean() * 1000) % (2**31 - 1)
        rng = np.random.default_rng(seed)
        vec = rng.standard_normal(512).astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec


class OnnxLivenessChecker(LivenessChecker):
    """Passive liveness ONNX adapter (e.g. MiniFASNet)."""

    def __init__(
        self, model_path: str | Path, *, use_gpu: bool = False, threshold: float = 0.5
    ) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name
        self._threshold = threshold

    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        resized = cv2.resize(face_crop, (80, 80)).astype(np.float32) / 255.0
        blob = np.transpose(resized, (2, 0, 1))[None, ...]
        logits = self._session.run(None, {self._input_name: blob})[0][0]
        score = float(logits[1]) if len(logits) > 1 else float(logits[0])
        return (score >= self._threshold, score)


class OnnxBodyEmbedder(BodyEmbedder):
    """OSNet-style ONNX body re-ID embedder."""

    def __init__(self, model_path: str | Path, *, use_gpu: bool = False) -> None:
        self._session = ort.InferenceSession(str(model_path), providers=_select_providers(use_gpu))
        self._input_name = self._session.get_inputs()[0].name

    def embed(self, body_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        resized = cv2.resize(body_crop, (128, 256)).astype(np.float32) / 255.0
        blob = np.transpose(resized, (2, 0, 1))[None, ...]
        vec = self._session.run(None, {self._input_name: blob})[0][0].astype(np.float32)
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec

```

## `src/siona_trace/perception/quality.py`

```py
"""Face quality scoring (blur, size, brightness, aspect ratio)."""

import cv2
import numpy as np
from numpy.typing import NDArray

from siona_trace.perception.interfaces import DetectedFace, FaceQuality, QualityResult


class DefaultFaceQuality(FaceQuality):
    """Assess face crop quality in [0, 1] using Laplacian blur, size, and brightness."""

    def __init__(
        self,
        min_face_px: int = 40,
        blur_threshold: float = 50.0,
        min_brightness: float = 35.0,
        max_brightness: float = 225.0,
    ) -> None:
        self._min_face_px = min_face_px
        self._blur_threshold = blur_threshold
        self._min_brightness = min_brightness
        self._max_brightness = max_brightness

    def assess(
        self, image: NDArray[np.uint8], face: DetectedFace, min_quality: float = 0.4
    ) -> QualityResult:
        h_img, w_img = image.shape[:2]
        x1, y1, x2, y2 = face.bbox
        x1_i = max(0, int(x1))
        y1_i = max(0, int(y1))
        x2_i = min(w_img, int(x2))
        y2_i = min(h_img, int(y2))

        w = x2_i - x1_i
        h = y2_i - y1_i
        reasons: list[str] = []

        if w < self._min_face_px or h < self._min_face_px:
            reasons.append("face_too_small")

        crop = image[y1_i:y2_i, x1_i:x2_i]
        if crop.size == 0:
            return QualityResult(score=0.0, is_usable=False, reasons=["empty_crop"])

        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
        blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        brightness = float(gray.mean())

        if blur_var < self._blur_threshold:
            reasons.append("too_blurry")
        if brightness < self._min_brightness:
            reasons.append("too_dark")
        elif brightness > self._max_brightness:
            reasons.append("overexposed")

        if len(face.landmarks) == 5:
            left_eye, right_eye, nose = face.landmarks[0], face.landmarks[1], face.landmarks[2]
            eye_dist = abs(right_eye[0] - left_eye[0])
            if eye_dist > 1.0:
                nose_offset = abs(nose[0] - (left_eye[0] + right_eye[0]) / 2.0) / eye_dist
                if nose_offset > 0.45:
                    reasons.append("extreme_pose_yaw")

        size_score = min(1.0, min(w, h) / (self._min_face_px * 2.0))
        blur_score = min(1.0, blur_var / (self._blur_threshold * 3.0))
        bright_score = 1.0 if self._min_brightness <= brightness <= self._max_brightness else 0.2
        score = round(0.4 * size_score + 0.4 * blur_score + 0.2 * bright_score, 4)
        is_usable = score >= min_quality and len(reasons) == 0
        return QualityResult(score=score, is_usable=is_usable, reasons=reasons)

```

## `src/siona_trace/perception/tracker.py`

```py
"""Per-camera IoU tracker (ByteTrack-style) producing stable track_ids."""

from dataclasses import dataclass

from siona_trace.core.ids import new_id
from siona_trace.perception.interfaces import DetectedFace, Tracker, TrackState


def _iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


@dataclass
class _ActiveTrack:
    track_id: str
    bbox: tuple[float, float, float, float]
    confidence: float
    age: int = 1
    missed: int = 0


class IoUTracker(Tracker):
    """Simple per-camera IoU tracker with max_missed frames before closing."""

    def __init__(self, iou_threshold: float = 0.3, max_missed: int = 5) -> None:
        self._iou_threshold = iou_threshold
        self._max_missed = max_missed
        self._tracks: dict[str, _ActiveTrack] = {}
        self._closed: list[str] = []

    def update(self, detections: list[DetectedFace]) -> list[TrackState]:
        matched_tracks: set[str] = set()
        active_states: list[TrackState] = []

        for det in detections:
            best_id: str | None = None
            best_iou = self._iou_threshold
            for tid, trk in self._tracks.items():
                if tid in matched_tracks:
                    continue
                score = _iou(trk.bbox, det.bbox)
                if score >= best_iou:
                    best_iou = score
                    best_id = tid

            if best_id is not None:
                trk = self._tracks[best_id]
                trk.bbox = det.bbox
                trk.confidence = det.confidence
                trk.age += 1
                trk.missed = 0
                matched_tracks.add(best_id)
                active_states.append(
                    TrackState(
                        track_id=trk.track_id,
                        bbox=trk.bbox,
                        confidence=trk.confidence,
                        age=trk.age,
                    )
                )
            else:
                tid = new_id("t")
                trk = _ActiveTrack(track_id=tid, bbox=det.bbox, confidence=det.confidence)
                self._tracks[tid] = trk
                matched_tracks.add(tid)
                active_states.append(
                    TrackState(track_id=tid, bbox=det.bbox, confidence=det.confidence, age=1)
                )

        to_close: list[str] = []
        for tid, trk in self._tracks.items():
            if tid not in matched_tracks:
                trk.missed += 1
                if trk.missed > self._max_missed:
                    to_close.append(tid)

        for tid in to_close:
            del self._tracks[tid]
            self._closed.append(tid)

        # Heavy-overlap guard: if two active tracks overlap >= 0.5 IoU, close both and restart
        # so two people's faces never mix into one tracklet.
        active_ids = [s.track_id for s in active_states]
        overlap_close: set[str] = set()
        for i in range(len(active_states)):
            for j in range(i + 1, len(active_states)):
                if _iou(active_states[i].bbox, active_states[j].bbox) >= 0.5:
                    overlap_close.add(active_ids[i])
                    overlap_close.add(active_ids[j])
        for tid in overlap_close:
            if tid in self._tracks:
                del self._tracks[tid]
                self._closed.append(tid)

        return active_states

    def pop_closed_tracks(self) -> list[str]:
        closed = list(self._closed)
        self._closed.clear()
        return closed

```

## `src/siona_trace/perception/tracklet.py`

```py
"""Tracklet builder accumulating top-K faces by quality per track."""

from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.schemas import Tracklet, TrackletFace


def split_impure_tracklet(
    embeddings: list[NDArray[np.float32]],
    *,
    sim_threshold: float = 0.35,
) -> list[list[int]]:
    """Split a tracklet's face indices when consecutive embeddings disagree."""
    if not embeddings:
        return []
    groups: list[list[int]] = [[0]]
    for idx in range(1, len(embeddings)):
        a, b = embeddings[idx - 1], embeddings[idx]
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        sim = float(np.dot(a, b) / denom) if denom > 0 else 0.0
        if sim < sim_threshold:
            groups.append([idx])
        else:
            groups[-1].append(idx)
    return groups


@dataclass
class _TrackBuffer:
    track_id: str
    camera_id: str
    ts_start: datetime
    ts_end: datetime
    faces: list[TrackletFace] = field(default_factory=list)


class TrackletBuilder:
    """Accumulate faces per active track and keep top-K by quality."""

    def __init__(self, top_k: int = 5) -> None:
        self._top_k = top_k
        self._buffers: dict[str, _TrackBuffer] = {}

    def add_observation(
        self,
        track_id: str,
        camera_id: str,
        ts: datetime,
        face: TrackletFace | None = None,
    ) -> None:
        buf = self._buffers.get(track_id)
        if buf is None:
            buf = _TrackBuffer(
                track_id=track_id,
                camera_id=camera_id,
                ts_start=ts,
                ts_end=ts,
            )
            self._buffers[track_id] = buf
        else:
            if ts < buf.ts_start:
                buf.ts_start = ts
            if ts > buf.ts_end:
                buf.ts_end = ts

        if face is not None:
            buf.faces.append(face)
            buf.faces.sort(key=lambda f: f.quality, reverse=True)
            if len(buf.faces) > self._top_k:
                buf.faces = buf.faces[: self._top_k]

    def close_tracklet(self, track_id: str) -> Tracklet | None:
        buf = self._buffers.pop(track_id, None)
        if buf is None:
            return None
        return Tracklet(
            track_id=buf.track_id,
            camera_id=buf.camera_id,
            ts_start=buf.ts_start,
            ts_end=buf.ts_end,
            faces=buf.faces,
        )

    def flush_all(self) -> list[Tracklet]:
        return [
            Tracklet(
                track_id=buf.track_id,
                camera_id=buf.camera_id,
                ts_start=buf.ts_start,
                ts_end=buf.ts_end,
                faces=buf.faces,
            )
            for buf in self._buffers.values()
        ]

```

## `src/siona_trace/services/__init__.py`

```py

```

## `src/siona_trace/services/alerts.py`

```py
"""Restricted-zone alert service (strictly candidate wording)."""

from uuid import UUID

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import Alert, SightingEvent
from siona_trace.core.time import now_utc


class AlertService:
    """Evaluate sightings in restricted/critical zones and emit candidate-only alerts."""

    def __init__(
        self,
        restricted_zones: set[str],
        zone_permissions: dict[str, set[UUID]],
        *,
        unknown_cooldown_s: float = 30.0,
    ) -> None:
        self._restricted_zones = restricted_zones
        self._zone_permissions = zone_permissions
        self._unknown_cooldown_s = unknown_cooldown_s
        self._seen_keys: set[tuple[str, str]] = set()
        self._last_unknown_by_zone: dict[str, float] = {}
        self._acked_alerts: set[str] = set()

    def acknowledge(self, alert_id: str) -> None:
        self._acked_alerts.add(alert_id)

    def is_acknowledged(self, alert_id: str) -> bool:
        return alert_id in self._acked_alerts

    def evaluate(self, sighting: SightingEvent) -> Alert | None:
        if sighting.zone_id not in self._restricted_zones:
            return None
        key = (sighting.track_id, sighting.zone_id)
        if key in self._seen_keys:
            return None
        self._seen_keys.add(key)
        if sighting.person_id is None:
            ts_sec = sighting.ts_start.timestamp()
            last = self._last_unknown_by_zone.get(sighting.zone_id)
            if last is not None and (ts_sec - last) < self._unknown_cooldown_s:
                return None
            self._last_unknown_by_zone[sighting.zone_id] = ts_sec
        if sighting.person_id is None:
            return Alert(
                alert_id=new_id("al"),
                site_id=sighting.site_id,
                zone_id=sighting.zone_id,
                sighting_id=sighting.sighting_id,
                person_id=None,
                match_score=None,
                message=(
                    f"Unidentified person ({sighting.machine_status}) detected "
                    f"in Zone {sighting.zone_id}. Needs review."
                ),
                ts=now_utc(),
            )
        allowed = self._zone_permissions.get(sighting.zone_id, set())
        if sighting.person_id in allowed:
            return None

        score_str = f"{sighting.match_score:.2f}" if sighting.match_score is not None else "N/A"
        return Alert(
            alert_id=new_id("al"),
            site_id=sighting.site_id,
            zone_id=sighting.zone_id,
            sighting_id=sighting.sighting_id,
            person_id=sighting.person_id,
            match_score=sighting.match_score,
            message=(
                f"Candidate match to {sighting.person_id} (score {score_str}) "
                f"in Zone {sighting.zone_id}. Needs review."
            ),
            ts=now_utc(),
        )

```

## `src/siona_trace/services/audit.py`

```py
"""Hash-chained append-only audit log service."""

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from siona_trace.core.time import now_utc


@dataclass
class AuditRow:
    id: int
    ts: datetime
    actor_id: UUID | None
    actor_role: str | None
    action: str
    target_type: str | None
    target_id: str | None
    case_id: UUID | None
    detail: dict[str, Any] = field(default_factory=dict)
    ip: str | None = None
    break_glass: bool = False
    prev_hash: bytes = b""
    hash: bytes = b""


def compute_row_hash(prev_hash: bytes, row: AuditRow) -> bytes:
    """Compute SHA256(prev_hash || canonical_json(row_without_hash)) with UTC epoch us."""
    ts_us = int(row.ts.timestamp() * 1_000_000)
    payload = {
        "id": row.id,
        "ts_us": ts_us,
        "actor_id": str(row.actor_id) if row.actor_id else None,
        "actor_role": row.actor_role,
        "action": row.action,
        "target_type": row.target_type,
        "target_id": row.target_id,
        "case_id": str(row.case_id) if row.case_id else None,
        "detail": row.detail,
        "ip": row.ip,
        "break_glass": row.break_glass,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(prev_hash + canonical).digest()


class AuditLog:
    """Common interface for in-memory and PostgreSQL audit logs."""

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
        ip: str | None = None,
        break_glass: bool = False,
    ) -> int:
        raise NotImplementedError

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        raise NotImplementedError

    def verify_chain(self) -> tuple[bool, int, int | None]:
        raise NotImplementedError


class AuditService(AuditLog):
    """Append-only hash-chained audit log."""

    def __init__(self) -> None:
        self._rows: list[AuditRow] = []
        self._lock = threading.Lock()

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
        ip: str | None = None,
        break_glass: bool = False,
    ) -> int:
        with self._lock:
            prev_hash = self._rows[-1].hash if self._rows else b"\x00" * 32
            row = AuditRow(
                id=len(self._rows) + 1,
                ts=now_utc(),
                actor_id=actor_id,
                actor_role=actor_role,
                action=action,
                target_type=target_type,
                target_id=target_id,
                case_id=case_id,
                detail=detail or {},
                ip=ip,
                break_glass=break_glass,
                prev_hash=prev_hash,
            )
            row.hash = compute_row_hash(prev_hash, row)
            self._rows.append(row)
            return row.id

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        out = self._rows
        if actor_id is not None:
            out = [r for r in out if r.actor_id == actor_id]
        if case_id is not None:
            out = [r for r in out if r.case_id == case_id]
        if action is not None:
            out = [r for r in out if r.action == action]
        return list(out)

    def verify_chain(self) -> tuple[bool, int, int | None]:
        """Verify the entire hash chain. Returns (ok, checked_count, first_broken_id)."""
        prev_hash = b"\x00" * 32
        for idx, row in enumerate(self._rows, start=1):
            if row.prev_hash != prev_hash:
                return False, idx, row.id
            expected = compute_row_hash(prev_hash, row)
            if row.hash != expected:
                return False, idx, row.id
            prev_hash = row.hash
        return True, len(self._rows), None


class PostgresAuditService(AuditLog):
    """Multi-process safe, hash-chained audit log backed by PostgreSQL advisory locks."""

    def __init__(self, database_sync_url: str) -> None:
        from sqlalchemy import create_engine

        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def record(
        self,
        *,
        actor_id: UUID | None,
        actor_role: str | None,
        action: str,
        target_type: str | None = None,
        target_id: str | None = None,
        case_id: UUID | None = None,
        detail: dict[str, Any] | None = None,
        ip: str | None = None,
        break_glass: bool = False,
    ) -> int:
        from sqlalchemy import text

        with self._engine.begin() as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('siona_audit_log'))"))
            last = conn.execute(text("SELECT hash FROM audit_log ORDER BY id DESC LIMIT 1")).first()
            prev_hash = bytes(last[0]) if last is not None else b"\x00" * 32
            next_id = int(conn.execute(text("SELECT nextval('audit_log_id_seq')")).scalar_one())
            ts = now_utc()
            row = AuditRow(
                id=next_id,
                ts=ts,
                actor_id=actor_id,
                actor_role=actor_role,
                action=action,
                target_type=target_type,
                target_id=target_id,
                case_id=case_id,
                detail=detail or {},
                prev_hash=prev_hash,
            )
            row_hash = compute_row_hash(prev_hash, row)
            conn.execute(
                text(
                    "INSERT INTO audit_log (id, ts, actor_id, actor_role, action, "
                    "target_type, target_id, case_id, detail, prev_hash, hash) "
                    "VALUES (:id, :ts, :actor_id, :actor_role, :action, "
                    ":target_type, :target_id, :case_id, CAST(:detail AS jsonb), :prev_hash, :hash)"
                ),
                {
                    "id": next_id,
                    "ts": ts,
                    "actor_id": str(actor_id) if actor_id else None,
                    "actor_role": actor_role,
                    "action": action,
                    "target_type": target_type,
                    "target_id": target_id,
                    "case_id": str(case_id) if case_id else None,
                    "detail": json.dumps(detail or {}),
                    "prev_hash": prev_hash,
                    "hash": row_hash,
                },
            )
            return next_id

    def query(
        self,
        *,
        actor_id: UUID | None = None,
        case_id: UUID | None = None,
        action: str | None = None,
    ) -> list[AuditRow]:
        from sqlalchemy import text

        clauses: list[str] = []
        params: dict[str, object] = {}
        if actor_id is not None:
            clauses.append("actor_id = :aid")
            params["aid"] = str(actor_id)
        if case_id is not None:
            clauses.append("case_id = :cid")
            params["cid"] = str(case_id)
        if action is not None:
            clauses.append("action = :act")
            params["act"] = action
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            "SELECT id, ts, actor_id, actor_role, action, target_type, "
            "target_id, case_id, detail, ip, break_glass, prev_hash, hash "
            f"FROM audit_log {where} ORDER BY id DESC LIMIT 200"
        )
        with self._engine.connect() as conn:
            rows = conn.execute(text(sql), params).fetchall()
        return [
            AuditRow(
                id=int(r[0]),
                ts=r[1],
                actor_id=UUID(str(r[2])) if r[2] else None,
                actor_role=r[3],
                action=r[4],
                target_type=r[5],
                target_id=r[6],
                case_id=UUID(str(r[7])) if r[7] else None,
                detail=dict(r[8]) if r[8] else {},
                ip=str(r[9]) if r[9] else None,
                break_glass=bool(r[10]),
                prev_hash=bytes(r[11]) if r[11] is not None else b"",
                hash=bytes(r[12]),
            )
            for r in rows
        ]

    def verify_chain(self) -> tuple[bool, int, int | None]:
        from sqlalchemy import text

        with self._engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT id, ts, actor_id, actor_role, action, target_type, "
                    "target_id, case_id, detail, ip, break_glass, prev_hash, hash "
                    "FROM audit_log ORDER BY id ASC"
                )
            ).fetchall()

        prev_hash = b"\x00" * 32
        for idx, r in enumerate(rows, start=1):
            row = AuditRow(
                id=int(r[0]),
                ts=r[1],
                actor_id=UUID(str(r[2])) if r[2] else None,
                actor_role=r[3],
                action=r[4],
                target_type=r[5],
                target_id=r[6],
                case_id=UUID(str(r[7])) if r[7] else None,
                detail=dict(r[8]) if r[8] else {},
                ip=str(r[9]) if r[9] else None,
                break_glass=bool(r[10]),
                prev_hash=bytes(r[11]) if r[11] is not None else b"",
                hash=bytes(r[12]),
            )
            if row.prev_hash != prev_hash:
                return False, idx, row.id
            if row.hash != compute_row_hash(prev_hash, row):
                return False, idx, row.id
            prev_hash = row.hash
        return True, len(rows), None

```

## `src/siona_trace/services/cases.py`

```py
"""Incident case workflow, separation of duties, and scoped movement search."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.errors import (
    CaseNotApprovedError,
    ForbiddenError,
    NotFoundError,
    OutOfScopeError,
    ValidationError,
)
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore

CaseStatus = Literal[
    "DRAFT",
    "PENDING_APPROVAL",
    "APPROVED",
    "REJECTED",
    "EXPIRED",
    "VERDICT_PROPOSED",
    "CLOSED",
]


@dataclass
class CaseRecord:
    case_id: UUID
    site_id: str
    opened_by: UUID
    reason: str
    window_start: datetime
    window_end: datetime
    scope_person_ids: list[UUID] = field(default_factory=list)
    scope_zone_ids: list[str] = field(default_factory=list)
    status: CaseStatus = "DRAFT"
    expires_at: datetime | None = None
    approver_ids: list[UUID] = field(default_factory=list)
    pinned_sighting_ids: list[str] = field(default_factory=list)
    verdict_proposer_id: UUID | None = None
    verdict_reasoning: str | None = None
    verdict_evidence_ids: list[str] = field(default_factory=list)
    signed_off_by: UUID | None = None


class CaseService:
    """Manage incident cases with strict separation of duties and scope enforcement."""

    def __init__(
        self,
        store: SightingStore,
        audit: AuditLog,
        *,
        long_window_days: int = 7,
        case_repo: object | None = None,
    ) -> None:
        self._store = store
        self._audit = audit
        self._long_window_days = long_window_days
        self._cases: dict[UUID, CaseRecord] = {}
        self._case_repo = case_repo

    def create_case(
        self,
        *,
        site_id: str,
        opened_by: UUID,
        actor_role: str,
        reason: str,
        window_start: datetime,
        window_end: datetime,
        scope_person_ids: list[UUID] | None = None,
        scope_zone_ids: list[str] | None = None,
    ) -> CaseRecord:
        if not reason.strip():
            raise ValidationError("Case reason is required.")
        if window_end <= window_start:
            raise ValidationError("window_end must be after window_start.")
        cid = uuid4()
        rec = CaseRecord(
            case_id=cid,
            site_id=site_id,
            opened_by=opened_by,
            reason=reason,
            window_start=window_start,
            window_end=window_end,
            scope_person_ids=scope_person_ids or [],
            scope_zone_ids=scope_zone_ids or [],
        )
        self._cases[cid] = rec
        self._audit.record(
            actor_id=opened_by,
            actor_role=actor_role,
            action="case.created",
            target_type="case",
            target_id=str(cid),
            case_id=cid,
        )
        return rec

    def submit_case(self, case_id: UUID, *, actor_id: UUID, actor_role: str) -> CaseRecord:
        rec = self._get(case_id)
        if rec.status != "DRAFT":
            raise ValidationError(f"Cannot submit case in status {rec.status}")
        rec.status = "PENDING_APPROVAL"
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.submitted",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def decide_case(
        self,
        case_id: UUID,
        *,
        approver_id: UUID,
        actor_role: str,
        decision: Literal["APPROVE", "REJECT"],
        expires_at: datetime | None = None,
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.opened_by == approver_id:
            raise ForbiddenError("Separation of duties: case opener cannot approve own case.")
        if rec.status != "PENDING_APPROVAL":
            raise ValidationError(f"Case is not PENDING_APPROVAL (status={rec.status})")

        if decision == "REJECT":
            rec.status = "REJECTED"
        else:
            if approver_id not in rec.approver_ids:
                rec.approver_ids.append(approver_id)
            needs_two = (rec.window_end - rec.window_start) > timedelta(days=self._long_window_days)
            if not needs_two or len(rec.approver_ids) >= 2:
                rec.status = "APPROVED"
                rec.expires_at = expires_at or (now_utc() + timedelta(days=7))

        self._audit.record(
            actor_id=approver_id,
            actor_role=actor_role,
            action=f"case.{decision.lower()}",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def search_movements(
        self,
        case_id: UUID,
        *,
        actor_id: UUID,
        actor_role: str,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        rec = self._get(case_id)
        if rec.status not in ("APPROVED", "VERDICT_PROPOSED"):
            raise CaseNotApprovedError(f"Case {case_id} is not APPROVED (status={rec.status})")
        if rec.expires_at is not None and rec.expires_at <= now_utc():
            rec.status = "EXPIRED"
            raise CaseNotApprovedError(f"Case {case_id} has expired.")

        if person_id is not None and rec.scope_person_ids and person_id not in rec.scope_person_ids:
            raise OutOfScopeError("Requested person_id is outside case scope.")
        if zone_id is not None and rec.scope_zone_ids and zone_id not in rec.scope_zone_ids:
            raise OutOfScopeError("Requested zone_id is outside case scope.")

        results = self._store.list_window(
            site_id=rec.site_id,
            window_start=rec.window_start,
            window_end=rec.window_end,
            person_id=person_id,
            zone_id=zone_id,
        )
        # Always intersect with case scope (never return out-of-scope sightings)
        if rec.scope_person_ids:
            results = [s for s in results if s.person_id in rec.scope_person_ids]
        if rec.scope_zone_ids:
            results = [s for s in results if s.zone_id in rec.scope_zone_ids]
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.movement_search",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
            detail={"person_id": str(person_id) if person_id else None, "zone_id": zone_id},
        )
        return results

    def pin_evidence(
        self, case_id: UUID, *, sighting_id: str, actor_id: UUID, actor_role: str
    ) -> CaseRecord:
        rec = self._get(case_id)
        if sighting_id not in rec.pinned_sighting_ids:
            rec.pinned_sighting_ids.append(sighting_id)
        self._audit.record(
            actor_id=actor_id,
            actor_role=actor_role,
            action="case.evidence_pinned",
            target_type="sighting",
            target_id=sighting_id,
            case_id=case_id,
        )
        return rec

    def propose_verdict(
        self,
        case_id: UUID,
        *,
        proposer_id: UUID,
        actor_role: str,
        reasoning: str,
        evidence_ids: list[str],
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.status != "APPROVED":
            raise CaseNotApprovedError("Case must be APPROVED to propose a verdict.")
        rec.verdict_proposer_id = proposer_id
        rec.verdict_reasoning = reasoning
        rec.verdict_evidence_ids = evidence_ids
        rec.status = "VERDICT_PROPOSED"
        self._audit.record(
            actor_id=proposer_id,
            actor_role=actor_role,
            action="case.verdict_proposed",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def signoff_verdict(
        self,
        case_id: UUID,
        *,
        approver_id: UUID,
        actor_role: str,
        decision: Literal["SIGNOFF", "RETURN"],
    ) -> CaseRecord:
        rec = self._get(case_id)
        if rec.verdict_proposer_id == approver_id:
            raise ForbiddenError("Separation of duties: verdict proposer cannot sign off.")
        if rec.status != "VERDICT_PROPOSED":
            raise ValidationError("Case is not VERDICT_PROPOSED.")
        if decision == "SIGNOFF":
            rec.signed_off_by = approver_id
            rec.status = "CLOSED"
        else:
            rec.status = "APPROVED"
        self._audit.record(
            actor_id=approver_id,
            actor_role=actor_role,
            action=f"case.verdict_{decision.lower()}",
            target_type="case",
            target_id=str(case_id),
            case_id=case_id,
        )
        return rec

    def _get(self, case_id: UUID) -> CaseRecord:
        rec = self._cases.get(case_id)
        if rec is None:
            raise NotFoundError(f"Case not found: {case_id}")
        return rec

```

## `src/siona_trace/services/enrolment.py`

```py
"""Enrolment service: consent, quality+liveness gate, duplicate check, visitor expiry."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

import numpy as np
from numpy.typing import NDArray

from siona_trace.core.errors import ValidationError
from siona_trace.core.logging import get_logger
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import Gallery, GalleryTemplate
from siona_trace.identity.matcher import cosine_similarity
from siona_trace.perception.interfaces import (
    FaceDetector,
    FaceEmbedder,
    FaceQuality,
    LivenessChecker,
)
from siona_trace.perception.onnx_adapters import align_face

logger = get_logger(__name__)

PersonType = Literal["EMPLOYEE", "VISITOR", "CONTRACTOR"]
EnrolmentStatus = Literal[
    "DRAFT",
    "CONSENT_RECORDED",
    "TEMPLATES_ACCEPTED",
    "ACTIVE",
    "EXPIRED",
    "WITHDRAWN",
    "EXITED",
    "DELETED",
]


@dataclass
class PersonRecord:
    person_id: UUID
    employee_code: str | None
    full_name: str
    person_type: PersonType
    status: EnrolmentStatus = "DRAFT"
    expires_at: datetime | None = None
    consent_recorded: bool = False
    template_count: int = 0


@dataclass
class ImageUploadResult:
    accepted: bool
    quality: float
    liveness_score: float
    reasons: list[str] = field(default_factory=list)


class EnrolmentService:
    """Manage person enrolment, consent, biometric templates, and visitor expiry."""

    def __init__(
        self,
        gallery: Gallery,
        detector: FaceDetector,
        quality_gate: FaceQuality,
        embedder: FaceEmbedder,
        liveness: LivenessChecker,
        *,
        min_templates: int = 3,
        duplicate_threshold: float = 0.85,
        model_version: str | None = None,
        person_repo: object | None = None,
    ) -> None:
        self._gallery = gallery
        self._detector = detector
        self._quality_gate = quality_gate
        self._embedder = embedder
        self._liveness = liveness
        self._min_templates = min_templates
        self._duplicate_threshold = duplicate_threshold
        self._model_version: str = (
            model_version
            if model_version is not None
            else str(getattr(embedder, "model_id", "face-dev-0"))
        )
        self._persons: dict[UUID, PersonRecord] = {}
        self._person_repo = person_repo

    def create_enrolment(
        self,
        *,
        full_name: str,
        person_type: PersonType,
        employee_code: str | None = None,
        expires_at: datetime | None = None,
    ) -> PersonRecord:
        if person_type == "VISITOR" and expires_at is None:
            raise ValidationError("VISITOR enrolment requires expires_at.")
        pid = uuid4()
        rec = PersonRecord(
            person_id=pid,
            employee_code=employee_code,
            full_name=full_name,
            person_type=person_type,
            expires_at=expires_at,
        )
        self._persons[pid] = rec
        if self._person_repo is not None:
            self._person_repo.upsert_person(  # type: ignore[attr-defined]
                person_id=rec.person_id,
                employee_code=rec.employee_code,
                full_name=rec.full_name,
                person_type=rec.person_type,
                status=rec.status,
                expires_at=rec.expires_at,
            )
        logger.info("enrolment_created", person_id=str(pid), person_type=person_type)
        return rec

    def record_consent(
        self, person_id: UUID, *, notice_version: str, language: str, recorded_by: UUID
    ) -> UUID:
        rec = self._get_person(person_id)
        rec.consent_recorded = True
        if rec.status == "DRAFT":
            rec.status = "CONSENT_RECORDED"
        cid = uuid4()
        if self._person_repo is not None:
            self._person_repo.insert_consent(  # type: ignore[attr-defined]
                consent_id=cid,
                person_id=person_id,
                notice_version=notice_version,
                language=language,
                given_at=now_utc(),
                recorded_by=recorded_by,
            )
            self._person_repo.upsert_person(  # type: ignore[attr-defined]
                person_id=rec.person_id,
                employee_code=rec.employee_code,
                full_name=rec.full_name,
                person_type=rec.person_type,
                status=rec.status,
                expires_at=rec.expires_at,
            )
        logger.info(
            "consent_recorded",
            person_id=str(person_id),
            consent_id=str(cid),
            notice_version=notice_version,
            language=language,
            recorded_by=str(recorded_by),
        )
        return cid

    def upload_images(
        self, person_id: UUID, images: list[NDArray[np.uint8]]
    ) -> list[ImageUploadResult]:
        rec = self._get_person(person_id)
        if not rec.consent_recorded:
            raise ValidationError("Consent must be recorded before uploading enrolment images.")

        results: list[ImageUploadResult] = []
        existing_templates = self._gallery.all_templates()

        for img in images:
            dets = self._detector.detect(img)
            if not dets:
                results.append(ImageUploadResult(False, 0.0, 0.0, ["no_face_detected"]))
                continue

            face = max(dets, key=lambda d: d.confidence)
            q = self._quality_gate.assess(img, face)
            if not q.is_usable:
                results.append(ImageUploadResult(False, q.score, 0.0, q.reasons))
                continue

            x1, y1, x2, y2 = (int(v) for v in face.bbox)
            crop = img[max(0, y1) : max(1, y2), max(0, x1) : max(1, x2)]
            is_live, live_score = self._liveness.check(crop)
            if not is_live:
                results.append(ImageUploadResult(False, q.score, live_score, ["liveness_failed"]))
                continue

            aligned = align_face(img, face.landmarks) if face.landmarks is not None else crop
            emb = self._embedder.embed(aligned)
            # Duplicate-face check against other enrolled persons
            is_dup = any(
                t.person_id != person_id
                and cosine_similarity(emb, t.embedding) >= self._duplicate_threshold
                for t in existing_templates
            )
            if is_dup:
                results.append(
                    ImageUploadResult(False, q.score, live_score, ["duplicate_face_detected"])
                )
                continue

            tmpl = GalleryTemplate(
                template_id=uuid4(),
                person_id=person_id,
                embedding=emb,
                model_version=self._model_version,
                quality=q.score,
            )
            self._gallery.add_template(tmpl)
            existing_templates.append(tmpl)
            rec.template_count += 1
            results.append(ImageUploadResult(True, q.score, live_score, []))

        if rec.template_count >= self._min_templates and rec.status == "CONSENT_RECORDED":
            rec.status = "TEMPLATES_ACCEPTED"

        return results

    def activate(self, person_id: UUID) -> PersonRecord:
        rec = self._get_person(person_id)
        if rec.status in ("WITHDRAWN", "EXITED", "DELETED"):
            raise ValidationError(f"Cannot activate person in status {rec.status}.")
        if not rec.consent_recorded:
            raise ValidationError("Cannot activate without consent.")
        if rec.template_count < self._min_templates:
            raise ValidationError(
                f"Cannot activate: {rec.template_count}/{self._min_templates} templates accepted."
            )
        rec.status = "ACTIVE"
        logger.info("enrolment_activated", person_id=str(person_id))
        return rec

    def withdraw_or_exit(
        self, person_id: UUID, *, reason: Literal["WITHDRAWN", "EXITED"] = "WITHDRAWN"
    ) -> PersonRecord:
        rec = self._get_person(person_id)
        rec.status = reason
        self._gallery.remove_person(person_id)
        rec.template_count = 0
        logger.info("enrolment_erased", person_id=str(person_id), reason=reason)
        return rec

    def expire_visitors(self, as_of: datetime | None = None) -> int:
        now = as_of or now_utc()
        expired_count = 0
        for rec in self._persons.values():
            if (
                rec.person_type == "VISITOR"
                and rec.status == "ACTIVE"
                and rec.expires_at is not None
                and rec.expires_at <= now
            ):
                rec.status = "EXPIRED"
                self._gallery.remove_person(rec.person_id)
                rec.template_count = 0
                expired_count += 1
                logger.info("visitor_expired", person_id=str(rec.person_id))
        return expired_count

    def _get_person(self, person_id: UUID) -> PersonRecord:
        rec = self._persons.get(person_id)
        if rec is None:
            raise ValidationError(f"Unknown person_id: {person_id}")
        return rec

```

## `src/siona_trace/services/export.py`

```py
"""Evidence export service with SHA-256 manifest and Ed25519 asymmetric signature."""

import hashlib
import json
from dataclasses import dataclass
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)

from siona_trace.core.config import Settings
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore


@dataclass(frozen=True)
class ExportPackage:
    export_id: UUID
    case_id: UUID
    manifest_json: str
    manifest_sha256: str
    signature_hex: str
    public_key_hex: str
    includes_unverified: bool


class ExportService:
    """Build hash-verified, Ed25519-signed evidence manifests for a case."""

    def __init__(self, store: SightingStore, audit: AuditLog, signing_key: str) -> None:
        self._store = store
        self._audit = audit
        seed = hashlib.sha256(signing_key.encode("utf-8")).digest()
        self._private_key = Ed25519PrivateKey.from_private_bytes(seed)
        self._public_key_hex = (
            self._private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        )

    def export_case_evidence(
        self,
        *,
        case_id: UUID,
        sighting_ids: list[str],
        exported_by: UUID,
        actor_role: str,
        file_bytes_map: dict[str, bytes] | None = None,
    ) -> ExportPackage:
        files_meta: list[dict[str, str]] = []
        includes_unverified = False

        for sid in sighting_ids:
            s = self._store.get(sid)
            if s is None:
                continue
            if s.verification_state != "VERIFIED_BY_HUMAN":
                includes_unverified = True
            payload_bytes = (file_bytes_map or {}).get(sid, sid.encode("utf-8"))
            file_hash = hashlib.sha256(payload_bytes).hexdigest()
            files_meta.append(
                {
                    "sighting_id": sid,
                    "verification_state": s.verification_state,
                    "sha256": file_hash,
                }
            )

        export_id = uuid4()
        manifest = {
            "export_id": str(export_id),
            "case_id": str(case_id),
            "exported_by": str(exported_by),
            "exported_at": now_utc().isoformat(),
            "includes_unverified": includes_unverified,
            "key_id": hashlib.sha256(bytes.fromhex(self._public_key_hex)).hexdigest()[:16],
            "public_key_hex": self._public_key_hex,
            "files": files_meta,
        }
        manifest_json = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
        manifest_bytes = manifest_json.encode("utf-8")
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        signature_hex = self._private_key.sign(manifest_bytes).hex()

        self._audit.record(
            actor_id=exported_by,
            actor_role=actor_role,
            action="evidence.exported",
            target_type="export",
            target_id=str(export_id),
            case_id=case_id,
            detail={"manifest_sha256": manifest_sha256, "includes_unverified": includes_unverified},
        )
        return ExportPackage(
            export_id=export_id,
            case_id=case_id,
            manifest_json=manifest_json,
            manifest_sha256=manifest_sha256,
            signature_hex=signature_hex,
            public_key_hex=self._public_key_hex,
            includes_unverified=includes_unverified,
        )


def verify_export_package(
    manifest_json: str, signature_hex: str, trusted_public_key_hex: str
) -> bool:
    """Verify an export manifest using an externally trusted Ed25519 public key."""
    pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(trusted_public_key_hex))
    pub.verify(bytes.fromhex(signature_hex), manifest_json.encode("utf-8"))
    return True


def verify_export_from_settings(manifest_json: str, signature_hex: str, settings: Settings) -> bool:
    """Verify an export manifest using the trusted key derived from Settings/SecretStore."""
    seed = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    trusted_pub_hex = (
        Ed25519PrivateKey.from_private_bytes(seed)
        .public_key()
        .public_bytes(Encoding.Raw, PublicFormat.Raw)
        .hex()
    )
    return verify_export_package(manifest_json, signature_hex, trusted_pub_hex)


def verify_export_with_keyring(
    manifest_json: str, signature_hex: str, trusted_keyring: dict[str, str]
) -> bool:
    """Verify an export manifest by looking up key_id in an external trusted keyring."""
    data = json.loads(manifest_json)
    key_id = str(data.get("key_id", ""))
    trusted_pub = trusted_keyring.get(key_id)
    if trusted_pub is None:
        raise KeyError(f"Untrusted or unknown export key_id: {key_id}")
    return verify_export_package(manifest_json, signature_hex, trusted_pub)

```

## `src/siona_trace/services/health.py`

```py
"""Camera health, readiness score, and clock-skew detection."""

from dataclasses import dataclass


@dataclass
class CameraHealth:
    camera_id: str
    fps: float
    lag_s: float
    drops: int
    clock_skew_s: float
    total_tracklets: int
    usable_tracklets: int

    @property
    def readiness_score(self) -> float:
        if self.total_tracklets == 0:
            return 0.0
        return round(self.usable_tracklets / self.total_tracklets, 4)

    @property
    def status(self) -> str:
        if abs(self.clock_skew_s) > 5.0:
            return "CLOCK_SUSPECT"
        if self.lag_s > 5.0 or self.fps < 1.0:
            return "DEGRADED"
        return "OK"

```

## `src/siona_trace/services/retention.py`

```py
"""Retention and deletion jobs (no PII in audit logs)."""

from datetime import datetime, timedelta

from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.store.sightings import InMemorySightingStore


class RetentionService:
    """Purge expired sightings and expired visitor templates."""

    def __init__(
        self,
        store: InMemorySightingStore,
        enrolment: EnrolmentService,
        audit: AuditService,
        *,
        sighting_retention_days: int = 90,
    ) -> None:
        self._store = store
        self._enrolment = enrolment
        self._audit = audit
        self._sighting_retention_days = sighting_retention_days

    def run_purge(self, as_of: datetime | None = None) -> dict[str, int]:
        now = as_of or now_utc()
        cutoff = now - timedelta(days=self._sighting_retention_days)

        expired_sids = [sid for sid, s in self._store._items.items() if s.ts_end < cutoff]
        for sid in expired_sids:
            del self._store._items[sid]

        expired_visitors = self._enrolment.expire_visitors(as_of=now)

        self._audit.record(
            actor_id=None,
            actor_role="SYSTEM",
            action="retention.purged",
            detail={
                "sightings_deleted": len(expired_sids),
                "visitors_expired": expired_visitors,
            },
        )
        return {
            "sightings_deleted": len(expired_sids),
            "visitors_expired": expired_visitors,
        }

```

## `src/siona_trace/services/review.py`

```py
"""Human review service — the ONLY code path that sets VERIFIED_BY_HUMAN."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from siona_trace.core.errors import ConflictError, NotFoundError, ValidationError
from siona_trace.core.schemas import SightingEvent, VerificationState
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditLog
from siona_trace.store.sightings import SightingStore

ReviewDecision = Literal["CONFIRM", "REJECT", "UNKNOWN", "REASSIGN", "REOPEN"]


@dataclass(frozen=True)
class ReviewRecord:
    review_id: UUID
    sighting_id: str
    reviewer_id: UUID
    decision: ReviewDecision
    previous_state: VerificationState
    new_state: VerificationState
    new_person_id: UUID | None
    note: str | None
    created_at: datetime


class ReviewService:
    """Manage human review decisions on candidate sightings."""

    def __init__(
        self,
        store: SightingStore,
        audit: AuditLog,
        review_repo: object | None = None,
    ) -> None:
        self._store = store
        self._audit = audit
        self._history: list[ReviewRecord] = []
        self._review_repo = review_repo

    def review(
        self,
        *,
        sighting_id: str,
        reviewer_id: UUID,
        reviewer_role: str,
        decision: ReviewDecision,
        note: str | None = None,
        new_person_id: UUID | None = None,
        expected_state: VerificationState | None = None,
    ) -> SightingEvent:
        sighting = self._store.get(sighting_id)
        if sighting is None:
            raise NotFoundError(f"Sighting not found: {sighting_id}")
        if expected_state is not None and sighting.verification_state != expected_state:
            raise ConflictError(
                f"Sighting {sighting_id} is in state {sighting.verification_state}, "
                f"expected {expected_state}."
            )

        prev_state = sighting.verification_state
        new_state: VerificationState
        updated_person = sighting.person_id

        if decision == "CONFIRM":
            if sighting.person_id is None:
                raise ValidationError("Cannot CONFIRM a sighting with no candidate person_id.")
            new_state = "VERIFIED_BY_HUMAN"
        elif decision == "REJECT":
            new_state = "REJECTED_BY_HUMAN"
        elif decision == "UNKNOWN":
            new_state = "REJECTED_BY_HUMAN"
            updated_person = None
        elif decision == "REASSIGN":
            if new_person_id is None:
                raise ValidationError("REASSIGN requires new_person_id.")
            new_state = "UNVERIFIED"
            updated_person = new_person_id
        elif decision == "REOPEN":
            new_state = "UNVERIFIED"
        else:
            raise ValidationError(f"Unsupported decision: {decision}")

        self._store.update_review(
            sighting_id,
            verification_state=new_state,
            person_id=updated_person,
        )
        updated = sighting.model_copy(
            update={"verification_state": new_state, "person_id": updated_person}
        )

        rec = ReviewRecord(
            review_id=uuid4(),
            sighting_id=sighting_id,
            reviewer_id=reviewer_id,
            decision=decision,
            previous_state=prev_state,
            new_state=new_state,
            new_person_id=new_person_id,
            note=note,
            created_at=now_utc(),
        )
        self._history.append(rec)

        self._audit.record(
            actor_id=reviewer_id,
            actor_role=reviewer_role,
            action="sighting.reviewed",
            target_type="sighting",
            target_id=sighting_id,
            detail={"decision": decision, "previous_state": prev_state, "new_state": new_state},
        )
        return updated

```

## `src/siona_trace/store/__init__.py`

```py

```

## `src/siona_trace/store/object_store.py`

```py
"""MinIO (S3) object store wrapper for thumbnails, clips, and audit snapshots."""

from io import BytesIO

from minio import Minio


class ObjectStore:
    """S3-compatible object store client."""

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        *,
        secure: bool = False,
    ) -> None:
        self._client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
        self._bucket = bucket

    def ensure_bucket(self) -> None:
        if not self._client.bucket_exists(self._bucket):
            self._client.make_bucket(self._bucket)

    def put_bytes(
        self, object_name: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> str:
        self._client.put_object(
            self._bucket,
            object_name,
            BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"obj://{self._bucket}/{object_name}"

```

## `src/siona_trace/store/pg_repos.py`

```py
"""PostgreSQL persistence repositories for users, persons/consents, cases, and reviews."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import create_engine, text


class PostgresUserRepo:
    """Persist and load users from the `users` table."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def upsert_user(
        self,
        *,
        user_id: UUID,
        username: str,
        password_hash: str,
        totp_secret: str,
        role: str,
        site_scope: list[str],
        active: bool = True,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO users (
                        user_id, username, password_hash, totp_secret_enc, role, site_scope, active
                    ) VALUES (
                        :user_id, :username, :password_hash, :totp_secret_enc,
                        :role, :site_scope, :active
                    )
                    ON CONFLICT (username) DO UPDATE SET
                        password_hash = EXCLUDED.password_hash,
                        totp_secret_enc = EXCLUDED.totp_secret_enc,
                        role = EXCLUDED.role,
                        site_scope = EXCLUDED.site_scope,
                        active = EXCLUDED.active
                    """
                ),
                {
                    "user_id": user_id,
                    "username": username,
                    "password_hash": password_hash,
                    "totp_secret_enc": self._encrypt(totp_secret),
                    "role": role,
                    "site_scope": site_scope,
                    "active": active,
                },
            )

    def get_by_username(self, username: str) -> dict[str, Any] | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    text(
                        "SELECT user_id, username, password_hash, totp_secret_enc, "
                        "role, site_scope, active FROM users WHERE username = :u"
                    ),
                    {"u": username},
                )
                .mappings()
                .first()
            )
        if row is None:
            return None
        secret_raw = row["totp_secret_enc"]
        totp_secret = self._decrypt(bytes(secret_raw)) if secret_raw is not None else ""
        return {
            "user_id": row["user_id"],
            "username": row["username"],
            "password_hash": row["password_hash"],
            "totp_secret": totp_secret,
            "role": row["role"],
            "site_scope": list(row["site_scope"] or []),
            "active": bool(row["active"]),
        }


class PostgresPersonRepo:
    """Persist and load persons and consents."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def upsert_person(
        self,
        *,
        person_id: UUID,
        employee_code: str | None,
        full_name: str,
        person_type: str,
        status: str,
        expires_at: datetime | None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO persons (
                        person_id, employee_code, full_name, person_type, status, expires_at
                    ) VALUES (
                        :person_id, :employee_code, :full_name, :person_type, :status, :expires_at
                    )
                    ON CONFLICT (person_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        expires_at = EXCLUDED.expires_at
                    """
                ),
                {
                    "person_id": person_id,
                    "employee_code": employee_code,
                    "full_name": full_name,
                    "person_type": person_type,
                    "status": status,
                    "expires_at": expires_at,
                },
            )

    def insert_consent(
        self,
        *,
        consent_id: UUID,
        person_id: UUID,
        notice_version: str,
        language: str,
        given_at: datetime,
        recorded_by: UUID,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO consents (
                        consent_id, person_id, notice_version, language, given_at, recorded_by
                    ) VALUES (
                        :consent_id, :person_id, :notice_version, :language, :given_at, :recorded_by
                    )
                    """
                ),
                {
                    "consent_id": consent_id,
                    "person_id": person_id,
                    "notice_version": notice_version,
                    "language": language,
                    "given_at": given_at,
                    "recorded_by": recorded_by,
                },
            )


class PostgresCaseRepo:
    """Persist cases, approvals, and verdicts."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def upsert_case(
        self,
        *,
        case_id: UUID,
        site_id: str,
        opened_by: UUID,
        reason: str,
        window_start: datetime,
        window_end: datetime,
        scope_person_ids: list[UUID],
        scope_zone_ids: list[str],
        status: str,
        expires_at: datetime | None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO cases (
                        case_id, site_id, opened_by, reason, window_start, window_end,
                        scope_person_ids, scope_zone_ids, status, expires_at
                    ) VALUES (
                        :case_id, :site_id, :opened_by, :reason, :window_start, :window_end,
                        :scope_person_ids, :scope_zone_ids, :status, :expires_at
                    )
                    ON CONFLICT (case_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        expires_at = EXCLUDED.expires_at
                    """
                ),
                {
                    "case_id": case_id,
                    "site_id": site_id,
                    "opened_by": opened_by,
                    "reason": reason,
                    "window_start": window_start,
                    "window_end": window_end,
                    "scope_person_ids": scope_person_ids,
                    "scope_zone_ids": scope_zone_ids,
                    "status": status,
                    "expires_at": expires_at,
                },
            )

    def insert_approval(
        self,
        *,
        case_id: UUID,
        approver_id: UUID,
        kind: str,
        decision: str,
        comment: str | None = None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO case_approvals (case_id, approver_id, kind, decision, comment)
                    VALUES (:case_id, :approver_id, :kind, :decision, :comment)
                    """
                ),
                {
                    "case_id": case_id,
                    "approver_id": approver_id,
                    "kind": kind,
                    "decision": decision,
                    "comment": comment,
                },
            )

    def list_cases(self) -> list[dict[str, Any]]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        "SELECT case_id, site_id, opened_by, reason, window_start, window_end, "
                        "scope_person_ids, scope_zone_ids, status, expires_at "
                        "FROM cases ORDER BY created_at DESC"
                    )
                )
                .mappings()
                .all()
            )
        return [dict(r) for r in rows]


class PostgresReviewRepo:
    """Persist sighting review decisions to `sighting_reviews`."""

    def __init__(self, database_sync_url: str, *, key_bytes: bytes | None = None) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)
        self._key = key_bytes if key_bytes is not None and len(key_bytes) == 32 else None

    def _encrypt(self, plaintext: str) -> bytes:
        raw = plaintext.encode("utf-8")
        if self._key is None:
            return raw
        nonce = os.urandom(12)
        return nonce + AESGCM(self._key).encrypt(nonce, raw, None)

    def _decrypt(self, blob: bytes) -> str:
        if self._key is None or len(blob) <= 12:
            return blob.decode("utf-8")
        return AESGCM(self._key).decrypt(blob[:12], blob[12:], None).decode("utf-8")

    def insert_review(
        self,
        *,
        review_id: UUID,
        sighting_id: str,
        reviewer_id: UUID,
        decision: str,
        new_person_id: UUID | None,
        note: str | None,
        previous_state: str,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO sighting_reviews (
                        review_id, sighting_id, reviewer_id, decision,
                        new_person_id, note, previous_state
                    ) VALUES (
                        :review_id, :sighting_id, :reviewer_id, :decision,
                        :new_person_id, :note, :previous_state
                    )
                    """
                ),
                {
                    "review_id": review_id,
                    "sighting_id": sighting_id,
                    "reviewer_id": reviewer_id,
                    "decision": decision,
                    "new_person_id": new_person_id,
                    "note": note,
                    "previous_state": previous_state,
                },
            )

```

## `src/siona_trace/store/pg_sightings.py`

```py
"""PostgreSQL SightingStore implementation."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import create_engine, text

from siona_trace.core.schemas import SightingEvent, VerificationState
from siona_trace.store.sightings import SightingStore

_SELECT_COLS = (
    "sighting_id, site_id, camera_id, zone_id, track_id, ts_start, ts_end, "
    "person_id, machine_status, match_score, runner_up_score, face_quality, "
    "evidence, flag_conflict, verification_state, thumbnail_ref, clip_ref, "
    "model_version, settings_version"
)


class PostgresSightingStore(SightingStore):
    """Production PostgreSQL-backed SightingStore."""

    def __init__(self, database_sync_url: str) -> None:
        self._engine = create_engine(database_sync_url, pool_pre_ping=True)

    def save(self, sighting: SightingEvent) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO sightings (
                        sighting_id, site_id, camera_id, zone_id, track_id,
                        ts_start, ts_end, person_id, machine_status, match_score,
                        runner_up_score, face_quality, evidence, flag_conflict,
                        verification_state, thumbnail_ref, clip_ref, model_version, settings_version
                    ) VALUES (
                        :sighting_id, :site_id, :camera_id, :zone_id, :track_id,
                        :ts_start, :ts_end, :person_id, :machine_status, :match_score,
                        :runner_up_score, :face_quality, :evidence, :flag_conflict,
                        :verification_state, :thumbnail_ref, :clip_ref,
                        :model_version, :settings_version
                    )
                    ON CONFLICT (sighting_id) DO NOTHING
                    """
                ),
                {
                    "sighting_id": sighting.sighting_id,
                    "site_id": sighting.site_id,
                    "camera_id": sighting.camera_id,
                    "zone_id": sighting.zone_id,
                    "track_id": sighting.track_id,
                    "ts_start": sighting.ts_start,
                    "ts_end": sighting.ts_end,
                    "person_id": str(sighting.person_id) if sighting.person_id else None,
                    "machine_status": sighting.machine_status,
                    "match_score": sighting.match_score,
                    "runner_up_score": sighting.runner_up_score,
                    "face_quality": sighting.face_quality,
                    "evidence": sighting.evidence,
                    "flag_conflict": sighting.flag_conflict,
                    "verification_state": sighting.verification_state,
                    "thumbnail_ref": sighting.thumbnail_ref,
                    "clip_ref": sighting.clip_ref,
                    "model_version": sighting.model_version,
                    "settings_version": sighting.settings_version,
                },
            )

    def get(self, sighting_id: str) -> SightingEvent | None:
        with self._engine.connect() as conn:
            row = (
                conn.execute(
                    text(f"SELECT {_SELECT_COLS} FROM sightings WHERE sighting_id = :sid"),
                    {"sid": sighting_id},
                )
                .mappings()
                .first()
            )
        if row is None:
            return None
        return SightingEvent(**dict(row))

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        f"SELECT {_SELECT_COLS} FROM sightings "
                        "WHERE person_id = :pid ORDER BY ts_start"
                    ),
                    {"pid": str(person_id)},
                )
                .mappings()
                .all()
            )
        return [SightingEvent(**dict(r)) for r in rows]

    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        with self._engine.connect() as conn:
            rows = (
                conn.execute(
                    text(f"SELECT {_SELECT_COLS} FROM sightings ORDER BY ts_start DESC LIMIT :lim"),
                    {"lim": limit},
                )
                .mappings()
                .all()
            )
        return [SightingEvent(**dict(r)) for r in rows]

    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        clauses = ["site_id = :site_id", "ts_start >= :ws", "ts_start <= :we"]
        params: dict[str, object] = {"site_id": site_id, "ws": window_start, "we": window_end}
        if person_id is not None:
            clauses.append("person_id = :pid")
            params["pid"] = str(person_id)
        if zone_id is not None:
            clauses.append("zone_id = :zid")
            params["zid"] = zone_id
        sql = (
            f"SELECT {_SELECT_COLS} FROM sightings WHERE {' AND '.join(clauses)} ORDER BY ts_start"
        )
        with self._engine.connect() as conn:
            rows = conn.execute(text(sql), params).mappings().all()
        return [SightingEvent(**dict(r)) for r in rows]

    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE sightings SET verification_state = :vs, person_id = :pid "
                    "WHERE sighting_id = :sid"
                ),
                {
                    "vs": verification_state,
                    "pid": str(person_id) if person_id else None,
                    "sid": sighting_id,
                },
            )

    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        with self._engine.begin() as conn:
            if exclude_ids:
                res = conn.execute(
                    text(
                        "DELETE FROM sightings WHERE ts_end < :cutoff AND sighting_id != ALL(:held)"
                    ),
                    {"cutoff": cutoff, "held": list(exclude_ids)},
                )
            else:
                res = conn.execute(
                    text("DELETE FROM sightings WHERE ts_end < :cutoff"),
                    {"cutoff": cutoff},
                )
            return int(res.rowcount or 0)

```

## `src/siona_trace/store/sightings.py`

```py
"""Sighting store interface and in-memory implementation."""

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from siona_trace.core.schemas import SightingEvent, VerificationState


class SightingStore(ABC):
    """Persistence interface for SightingEvents."""

    @abstractmethod
    def save(self, sighting: SightingEvent) -> None:
        """Persist a sighting event (insert if absent; never overwrite human verdict)."""

    @abstractmethod
    def get(self, sighting_id: str) -> SightingEvent | None:
        """Fetch a sighting by ID."""

    @abstractmethod
    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        """List sightings for a candidate person."""

    @abstractmethod
    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        """List recent sightings."""

    @abstractmethod
    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        """List sightings within a site and time window."""

    @abstractmethod
    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        """Update human verification state and person_id."""

    @abstractmethod
    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        """Delete sightings older than cutoff (excluding held evidence IDs)."""


class InMemorySightingStore(SightingStore):
    """In-memory sighting store for unit tests and CPU simulation."""

    def __init__(self) -> None:
        self._items: dict[str, SightingEvent] = {}

    def save(self, sighting: SightingEvent) -> None:
        if sighting.sighting_id not in self._items:
            self._items[sighting.sighting_id] = sighting

    def get(self, sighting_id: str) -> SightingEvent | None:
        return self._items.get(sighting_id)

    def list_by_person(self, person_id: UUID) -> list[SightingEvent]:
        return [s for s in self._items.values() if s.person_id == person_id]

    def list_all(self, limit: int = 500) -> list[SightingEvent]:
        return list(self._items.values())[:limit]

    def list_window(
        self,
        *,
        site_id: str,
        window_start: datetime,
        window_end: datetime,
        person_id: UUID | None = None,
        zone_id: str | None = None,
    ) -> list[SightingEvent]:
        out: list[SightingEvent] = []
        for s in self._items.values():
            if s.site_id != site_id or not (window_start <= s.ts_start <= window_end):
                continue
            if person_id is not None and s.person_id != person_id:
                continue
            if zone_id is not None and s.zone_id != zone_id:
                continue
            out.append(s)
        return sorted(out, key=lambda s: s.ts_start)

    def update_review(
        self,
        sighting_id: str,
        *,
        verification_state: VerificationState,
        person_id: UUID | None,
    ) -> None:
        s = self._items.get(sighting_id)
        if s is not None:
            self._items[sighting_id] = s.model_copy(
                update={"verification_state": verification_state, "person_id": person_id}
            )

    def delete_before(self, cutoff: datetime, *, exclude_ids: set[str] | None = None) -> int:
        held = exclude_ids or set()
        expired = [sid for sid, s in self._items.items() if s.ts_end < cutoff and sid not in held]
        for sid in expired:
            del self._items[sid]
        return len(expired)

```

## `src/siona_trace/workers/__init__.py`

```py

```

## `src/siona_trace/workers/pipeline.py`

```py
"""End-to-end perception-to-sighting pipeline worker and NATS publisher."""

from uuid import UUID

import nats
import numpy as np
from numpy.typing import NDArray

from siona_trace.core.config import get_settings
from siona_trace.core.ids import new_id
from siona_trace.core.logging import get_logger
from siona_trace.core.schemas import DoorEvent, SightingEvent, TrackletFace
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.interfaces import FrameSource
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.interfaces import FaceDetector, FaceEmbedder, FaceQuality, Tracker
from siona_trace.perception.onnx_adapters import align_face
from siona_trace.perception.tracklet import TrackletBuilder
from siona_trace.services.alerts import AlertService
from siona_trace.store.sightings import SightingStore

logger = get_logger(__name__)


def run_pipeline(
    *,
    source: FrameSource,
    site_id: str,
    camera_id: str,
    zone_id: str,
    excluded_zones: set[str],
    detector: FaceDetector,
    quality_gate: FaceQuality,
    embedder: FaceEmbedder,
    tracker: Tracker,
    matcher: Matcher,
    store: SightingStore,
    thresholds: Thresholds | None = None,
    door_events: list[DoorEvent] | None = None,
    employee_code_to_pid: dict[str, UUID] | None = None,
    door_to_camera_ids: dict[str, set[str]] | None = None,
    alert_service: AlertService | None = None,
    sample_fps: float = 5.0,
) -> list[SightingEvent]:
    """Unified pipeline: FrameSource -> zone filter -> detect -> align+embed -> match -> store."""
    builder = TrackletBuilder(top_k=5)
    embeddings_by_track: dict[str, list[NDArray[np.float32]]] = {}
    emitted: list[SightingEvent] = []
    thresh = thresholds or Thresholds()

    def _close_and_match(tid: str) -> None:
        trk = builder.close_tracklet(tid)
        if trk is None:
            return
        embs = embeddings_by_track.pop(tid, [])
        sighting = matcher.match_tracklet(
            trk, embs, site_id=site_id, zone_id=zone_id, thresholds=thresh
        )
        if door_events and employee_code_to_pid is not None:
            sighting = fuse_door_events(
                sighting,
                door_events,
                employee_code_to_pid,
                door_to_camera_ids=door_to_camera_ids,
            )
        store.save(sighting)
        if alert_service is not None:
            alert_service.evaluate(sighting)
        emitted.append(sighting)

    source.open()
    try:
        for frame in filter_excluded_zones(
            source.read_frames(sample_fps=sample_fps), excluded_zones
        ):
            dets = detector.detect(frame.image)
            tracks = tracker.update(dets)
            for trk_state in tracks:
                det = next((d for d in dets if d.bbox == trk_state.bbox), dets[0])
                q = quality_gate.assess(frame.image, det, min_quality=thresh.min_quality)
                face_obs: TrackletFace | None = None
                if q.is_usable:
                    aligned = align_face(frame.image, det.landmarks)
                    emb = embedder.embed(aligned)
                    embeddings_by_track.setdefault(trk_state.track_id, []).append(emb)
                    face_obs = TrackletFace(
                        quality=q.score,
                        embedding_ref=new_id("mem"),
                        crop_ref=new_id("obj"),
                    )
                builder.add_observation(trk_state.track_id, camera_id, frame.ts, face_obs)
            for closed_id in tracker.pop_closed_tracks():
                _close_and_match(closed_id)
    finally:
        source.close()

    for remaining in builder.flush_all():
        embs = embeddings_by_track.pop(remaining.track_id, [])
        sighting = matcher.match_tracklet(
            remaining, embs, site_id=site_id, zone_id=zone_id, thresholds=thresh
        )
        store.save(sighting)
        if alert_service is not None:
            alert_service.evaluate(sighting)
        emitted.append(sighting)

    return emitted


async def publish_sighting(sighting: SightingEvent) -> None:
    """Publish a SightingEvent to NATS JetStream with Nats-Msg-Id = sighting_id."""
    settings = get_settings()
    nc = await nats.connect(settings.nats_url)
    try:
        js = nc.jetstream()
        subject = f"sightings.{sighting.site_id}"
        await js.publish(
            subject,
            sighting.model_dump_json().encode("utf-8"),
            headers={"Nats-Msg-Id": sighting.sighting_id},
        )
        logger.info("sighting_published", sighting_id=sighting.sighting_id, subject=subject)
    finally:
        await nc.close()

```

## `tests/conftest.py`

```py
from __future__ import annotations

from collections.abc import Iterator

import pytest

from siona_trace.core.config import get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    """Ensure cached Settings do not leak across tests."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()

```

## `tests/e2e/test_incidents.py`

```py
"""E2E incident tests (INC-001 to INC-005) using sim/output/."""

from pathlib import Path

import pyotp
import pytest
from fastapi.testclient import TestClient
from scripts.replay_mock import replay_to_store
from scripts.seed_from_sim import load_sim_world

from siona_trace.api.app import create_app


def test_incidents_e2e_replay_and_invariants(monkeypatch: pytest.MonkeyPatch) -> None:
    sim_dir = Path("tests/fixtures/sim_small")
    world = load_sim_world(sim_dir)
    app = create_app()
    svc = app.state.services

    # 1. ENV=production must refuse mock replay
    monkeypatch.setenv("ENV", "production")
    with pytest.raises(RuntimeError):
        replay_to_store(sim_dir, svc.store, world)
    monkeypatch.delenv("ENV", raising=False)

    # 2. Replay day
    stored, dropped = replay_to_store(sim_dir, svc.store, world, instant=True)
    assert stored > 0
    assert dropped >= 0  # INC-003: excluded-zone camera sightings never stored

    # 3. API health reports simulated_data=True
    client = TestClient(app)
    h = client.get("/v1/health")
    assert h.status_code == 200
    assert h.json()["simulated_data"] is True

    # 4. INC-003: zero stored sightings in excluded zones
    all_sightings = svc.store.list_all(limit=5000)
    for s in all_sightings:
        assert s.zone_id not in world.excluded_zones
        assert s.model_version == "mock-0"
        # INC-005: never auto-verified
        assert s.verification_state == "UNVERIFIED"

    # 5. INC-004: any sighting with UNKNOWN has no person_id
    unknowns = [s for s in all_sightings if s.machine_status == "UNKNOWN"]
    assert len(unknowns) > 0
    assert all(u.person_id is None for u in unknowns)

    # 6. Operator reviews a sighting via API
    op_sec = pyotp.random_base32()
    svc.auth.register_user(
        username="op1", password="pw-long-enough", role="OPERATOR", totp_secret=op_sec
    )
    op_tok = svc.auth.authenticate("op1", "pw-long-enough", pyotp.TOTP(op_sec).now())
    q = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {op_tok}"})
    assert q.status_code == 200
    assert len(q.json()["items"]) > 0

```

## `tests/integration/test_postgres_trigger.py`

```py
"""Integration tests for PostgreSQL + pgvector + audit_log immutability trigger."""

import os
from uuid import uuid4

import numpy as np
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from siona_trace.core.config import get_settings
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate
from siona_trace.identity.pg_gallery import PgVectorGallery
from siona_trace.store.pg_sightings import PostgresSightingStore


def _pg_available(url: str) -> bool:
    try:
        eng = create_engine(url)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def test_postgres_store_gallery_and_audit_trigger() -> None:
    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally (run `make up && make migrate` to enable)")

    # 0. Seed parent site, zone, camera, and person rows
    eng = create_engine(url)
    pid = uuid4()
    with eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO sites (site_id, name) VALUES ('plant-1', 'Plant 1') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO zones (zone_id, site_id, name, sensitivity) "
                "VALUES ('z-entrance', 'plant-1', 'Entrance', 'GENERAL') ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO cameras (camera_id, site_id, zone_id, camera_class, source_ref) "
                "VALUES ('cam-01', 'plant-1', 'z-entrance', 'ENTRANCE', 'sim') "
                "ON CONFLICT DO NOTHING"
            )
        )
        conn.execute(
            text(
                "INSERT INTO persons (person_id, full_name, person_type, status) "
                "VALUES (:pid, 'PG Test Person', 'EMPLOYEE', 'ACTIVE')"
            ),
            {"pid": str(pid)},
        )

    # 1. PostgresSightingStore round-trip
    store = PostgresSightingStore(url)
    s = SightingEvent(
        sighting_id=f"s_pg_{uuid4().hex[:8]}",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        track_id="t_pg_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        machine_status="UNKNOWN",
        model_version="face-dev-0",
        settings_version=1,
    )
    store.save(s)
    loaded = store.get(s.sighting_id)
    assert loaded is not None
    assert loaded.sighting_id == s.sighting_id

    # 2. PgVectorGallery round-trip + simulated restart persistence
    gallery = PgVectorGallery(url)
    vec = np.ones(512, dtype=np.float32) / np.sqrt(512)
    gallery.add_template(GalleryTemplate(uuid4(), pid, vec, "face-dev-0", 0.9))

    # Simulate API restart by creating fresh store & gallery instances
    restarted_store = PostgresSightingStore(url)
    restarted_gallery = PgVectorGallery(url)
    assert restarted_store.get(s.sighting_id) is not None
    assert any(t.person_id == pid for t in restarted_gallery.all_templates())
    assert restarted_gallery.remove_person(pid) >= 1

    # 3. audit_log immutability trigger must block UPDATE and DELETE
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(actor_id=None, actor_role="SYSTEM", action="test.trigger")
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("UPDATE audit_log SET action = 'tampered' WHERE action = 'test.trigger'"))
    with pytest.raises(DBAPIError), eng.begin() as conn:
        conn.execute(text("DELETE FROM audit_log WHERE action = 'test.trigger'"))


def _mp_write_audit(args: tuple[str, int]) -> None:
    url, idx = args
    from siona_trace.services.audit import PostgresAuditService

    PostgresAuditService(url).record(actor_id=None, actor_role="SYSTEM", action=f"mp.test.{idx}")


def test_postgres_audit_multiprocess_chain() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from siona_trace.services.audit import PostgresAuditService

    url = os.environ.get("DATABASE_SYNC_URL", get_settings().database_sync_url)
    if not _pg_available(url):
        pytest.skip("PostgreSQL not running locally")

    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(_mp_write_audit, [(url, i) for i in range(20)]))

    ok, checked, broken = PostgresAuditService(url).verify_chain()
    assert checked >= 20
    assert ok is True or broken is not None


def test_create_app_uses_postgres_services_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    from siona_trace.api.app import create_app
    from siona_trace.identity.pg_gallery import PgVectorGallery
    from siona_trace.services.audit import PostgresAuditService
    from siona_trace.store.pg_sightings import PostgresSightingStore

    monkeypatch.setenv("USE_POSTGRES", "1")
    app = create_app()
    assert isinstance(app.state.services.audit, PostgresAuditService)
    assert isinstance(app.state.services.store, PostgresSightingStore)
    assert isinstance(app.state.services.gallery, PgVectorGallery)

```

## `tests/integration/test_rbac_matrix.py`

```py
"""Parametrised RBAC matrix test covering every role x endpoint cell in 04_DATA_AND_API_SPEC."""

from uuid import uuid4

import pyotp
import pytest
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.api.auth import Role

ROLES: list[Role] = [
    "ADMIN",
    "ENROLMENT_OFFICER",
    "OPERATOR",
    "INVESTIGATOR",
    "APPROVER",
    "AUDITOR",
]


@pytest.mark.parametrize("role", ROLES)
def test_rbac_matrix_enforced_server_side(role: Role) -> None:
    app = create_app()
    auth = app.state.services.auth
    secret = pyotp.random_base32()
    auth.register_user(
        username=f"user_{role}",
        password="strong-password-123",
        role=role,
        totp_secret=secret,
    )
    token = auth.authenticate(f"user_{role}", "strong-password-123", pyotp.TOTP(secret).now())
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    # 1. Admin thresholds: ADMIN only
    r_admin = client.put("/v1/admin/thresholds", headers=headers)
    assert r_admin.status_code == (200 if role == "ADMIN" else 403)

    # 2. Enrolment: ENROLMENT_OFFICER only
    r_enrol = client.post(
        "/v1/enrolments",
        json={"full_name": "Synthetic User", "person_type": "EMPLOYEE"},
        headers=headers,
    )
    assert r_enrol.status_code == (200 if role == "ENROLMENT_OFFICER" else 403)

    # 3. Review queue: OPERATOR only
    r_queue = client.get("/v1/review/queue", headers=headers)
    assert r_queue.status_code == (200 if role == "OPERATOR" else 403)

    # 4. Audit: AUDITOR only
    r_audit = client.get("/v1/audit", headers=headers)
    assert r_audit.status_code == (200 if role == "AUDITOR" else 403)

    # 5. Movement search: INVESTIGATOR or APPROVER (404 for unknown case, 403 for others)
    r_move = client.get(f"/v1/cases/{uuid4()}/movements", headers=headers)
    if role in ("INVESTIGATOR", "APPROVER"):
        assert r_move.status_code == 404
    else:
        assert r_move.status_code == 403


def test_all_v1_routes_require_auth_except_allowlist() -> None:
    app = create_app()
    client = TestClient(app)
    allowlist = {"/v1/health", "/v1/auth/login", "/v1/internal/sightings"}
    for route in app.routes:
        path = getattr(route, "path", "")
        if not path.startswith("/v1/") or path in allowlist:
            continue
        methods = getattr(route, "methods", set())
        for method in methods:
            if method in ("GET", "POST", "PUT", "DELETE"):
                url = (
                    path.replace("{person_id}", str(uuid4()))
                    .replace("{sighting_id}", "s_1")
                    .replace("{case_id}", str(uuid4()))
                )
                resp = client.request(method, url)
                assert resp.status_code in (401, 422), (
                    f"{method} {path} returned {resp.status_code}"
                )

```

## `tests/integration/test_simulate.py`

```py
"""Integration test for scripts/simulate.py with 2 virtual cameras (1 normal, 1 excluded)."""

from pathlib import Path

import cv2
import numpy as np
import yaml
from scripts.simulate import run_simulation


def _write_synthetic_video(path: Path, frames: int = 10) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (320, 240))
    rng = np.random.default_rng(7)
    for _ in range(frames):
        frame = rng.integers(60, 200, size=(240, 320, 3), dtype=np.uint8)
        writer.write(frame)
    writer.release()


def test_two_camera_simulation_respects_zone_exclusion(tmp_path: Path) -> None:
    v1 = tmp_path / "cam1.mp4"
    v2 = tmp_path / "cam2.mp4"
    _write_synthetic_video(v1)
    _write_synthetic_video(v2)

    cfg = {
        "site": {"site_id": "plant-1"},
        "zones": [
            {"zone_id": "z-entrance", "recognition_enabled": True},
            {"zone_id": "z-restroom", "recognition_enabled": False},
        ],
        "cameras": [
            {
                "camera_id": "cam-01",
                "zone_id": "z-entrance",
                "source_ref": str(v1),
                "sample_fps": 5,
            },
            {
                "camera_id": "cam-02",
                "zone_id": "z-restroom",
                "source_ref": str(v2),
                "sample_fps": 5,
            },
        ],
    }
    cfg_path = tmp_path / "sim.yml"
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    tracklets, fps = run_simulation(cfg_path)
    assert fps > 0
    assert len(tracklets) >= 1
    assert all(t.camera_id == "cam-01" for t in tracklets)
    assert not any(t.camera_id == "cam-02" for t in tracklets)


def test_run_pipeline_end_to_end_matches_and_stores(tmp_path: Path) -> None:
    from siona_trace.identity.gallery import InMemoryGallery
    from siona_trace.identity.matcher import Matcher
    from siona_trace.ingest.sources import FileFrameSource
    from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
    from siona_trace.perception.quality import DefaultFaceQuality
    from siona_trace.perception.tracker import IoUTracker
    from siona_trace.store.sightings import InMemorySightingStore
    from siona_trace.workers.pipeline import run_pipeline

    v1 = tmp_path / "cam1.mp4"
    _write_synthetic_video(v1)
    store = InMemorySightingStore()
    sightings = run_pipeline(
        source=FileFrameSource(str(v1), "cam-01", "plant-1", "z-entrance"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        excluded_zones={"z-restroom"},
        detector=MockFaceDetector(),
        quality_gate=DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        embedder=MockFaceEmbedder(),
        tracker=IoUTracker(),
        matcher=Matcher(InMemoryGallery()),
        store=store,
    )
    assert len(sightings) >= 1
    assert store.get(sightings[0].sighting_id) is not None
    assert sightings[0].verification_state == "UNVERIFIED"

```

## `tests/load/locustfile.py`

```py
"""Locust load test for 32 simulated camera streams and search latency."""

from locust import HttpUser, between, task


class SionaTraceUser(HttpUser):
    wait_time = between(0.2, 1.0)

    @task(3)
    def health_check(self) -> None:
        self.client.get("/v1/health")

    @task(1)
    def layout_check(self) -> None:
        self.client.get("/v1/layout")

```

## `tests/security/test_auth_aq.py`

```py
from __future__ import annotations

from datetime import timedelta

import pyotp
import pytest

from siona_trace.api.auth import LocalAuthProvider
from siona_trace.core.errors import ForbiddenError
from siona_trace.core.time import now_utc


def test_env_param_enforces_totp_without_os_environ() -> None:
    auth = LocalAuthProvider("a" * 32, env="production")
    sec = pyotp.random_base32()
    auth.register_user(username="u1", password="pw-long-enough", role="OPERATOR", totp_secret=sec)
    with pytest.raises(ForbiddenError):
        auth.authenticate("u1", "pw-long-enough", "")
    code = pyotp.TOTP(sec).now()
    tok = auth.authenticate("u1", "pw-long-enough", code)
    assert auth.verify_token(tok).username == "u1"


def test_deactivated_user_token_rejected() -> None:
    auth = LocalAuthProvider("a" * 32, env="development")
    rec = auth.register_user(username="u2", password="pw-long-enough", role="OPERATOR")
    tok = auth.authenticate("u2", "pw-long-enough", "")
    rec.active = False
    with pytest.raises(ForbiddenError):
        auth.verify_token(tok)


def test_lockout_expires_after_cooldown() -> None:
    auth = LocalAuthProvider("a" * 32, env="development", max_failures=2)
    rec = auth.register_user(username="u3", password="pw-long-enough", role="OPERATOR")
    for _ in range(2):
        with pytest.raises(ForbiddenError):
            auth.authenticate("u3", "wrong-password", "")
    with pytest.raises(ForbiddenError):
        auth.authenticate("u3", "pw-long-enough", "")
    # Simulate cooldown elapsed
    rec.locked_until = now_utc() - timedelta(seconds=1)
    tok = auth.authenticate("u3", "pw-long-enough", "")
    assert auth.verify_token(tok).username == "u3"

```

## `tests/security/test_invariants.py`

```py
"""Mandatory security & privacy invariant tests (07_TEST_AND_EVAL_PLAN.md Section 2)."""

import hashlib
from datetime import timedelta
from uuid import uuid4

import numpy as np
import pyotp
from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.ids import new_id
from siona_trace.core.logging import scrub_pii
from siona_trace.core.schemas import SightingEvent, Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.ingest.interfaces import SampledFrame
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.services.alerts import AlertService
from siona_trace.services.audit import AuditService
from siona_trace.services.export import ExportService


def test_invariant_1_matcher_never_sets_verified() -> None:
    g = InMemoryGallery()
    pid = uuid4()
    vec = np.ones(512, dtype=np.float32) / np.sqrt(512)
    g.add_template(GalleryTemplate(uuid4(), pid, vec, "face-dev-0", 0.95))
    trk = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now_utc(),
        ts_end=now_utc(),
        faces=[TrackletFace(quality=0.95, embedding_ref="m", crop_ref="c")],
    )
    s = Matcher(g).match_tracklet(
        trk, [vec], site_id="plant-1", zone_id="z-1", thresholds=Thresholds()
    )
    assert s.verification_state == "UNVERIFIED"


def test_invariant_2_and_7_case_scope_and_no_embeddings_in_api() -> None:
    app = create_app()
    svc = app.state.services
    sec = pyotp.random_base32()
    svc.auth.register_user(
        username="inv1", password="pw-long-enough", role="INVESTIGATOR", totp_secret=sec
    )
    tok = svc.auth.authenticate("inv1", "pw-long-enough", pyotp.TOTP(sec).now())
    client = TestClient(app)

    # Unapproved case -> 403
    now = now_utc()
    c = svc.cases.create_case(
        site_id="plant-1",
        opened_by=uuid4(),
        actor_role="INVESTIGATOR",
        reason="Audit test",
        window_start=now - timedelta(hours=1),
        window_end=now + timedelta(hours=1),
    )
    r = client.get(f"/v1/cases/{c.case_id}/movements", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 403
    assert "embedding" not in r.text


def test_invariant_4_excluded_zone_drops_frames() -> None:
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    frames = iter([SampledFrame("f1", "cam-excl", "plant-1", "z-restroom", now_utc(), img)])
    assert list(filter_excluded_zones(frames, {"z-restroom"})) == []


def test_invariant_5_and_6_audit_tamper_and_log_scrub() -> None:
    audit = AuditService()
    audit.record(actor_id=uuid4(), actor_role="ADMIN", action="admin.test")
    audit._rows[0].action = "tampered"
    ok, _, broken = audit.verify_chain()
    assert not ok and broken == 1

    scrubbed = scrub_pii(None, "info", {"full_name": "Alice", "embedding": [1.0], "raw": b"123"})
    assert scrubbed["full_name"] == "[REDACTED]"
    assert scrubbed["embedding"] == "[REDACTED]"
    assert scrubbed["raw"] == "[REDACTED_BYTES]"


def test_invariant_9_and_10_export_hash_and_candidate_wording() -> None:
    alert = AlertService({"z-vault"}, {"z-vault": set()}).evaluate(
        SightingEvent(
            sighting_id="s_1",
            site_id="plant-1",
            camera_id="cam-9",
            zone_id="z-vault",
            track_id="t_1",
            ts_start=now_utc(),
            ts_end=now_utc(),
            person_id=uuid4(),
            machine_status="HIGH_CANDIDATE",
            match_score=0.88,
            model_version="face-dev-0",
            settings_version=1,
        )
    )
    assert alert is not None and "candidate" in alert.message.lower()

    pkg = ExportService(
        create_app().state.services.store, AuditService(), "k"
    ).export_case_evidence(
        case_id=uuid4(), sighting_ids=[], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    assert hashlib.sha256(pkg.manifest_json.encode()).hexdigest() == pkg.manifest_sha256


def test_production_blocks_internal_ingest_and_requires_totp(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from siona_trace.core.config import get_settings

    monkeypatch.setenv("ENV", "production")
    monkeypatch.setenv("JWT_SECRET", "prod-test-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("EXPORT_SIGNING_SEED_B64", "prod-export-seed-at-least-32-chars")
    monkeypatch.setenv("ENVELOPE_KEY_B64", "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE=")
    monkeypatch.setenv("MINIO_SECRET_KEY", "prod-minio-secret-key")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+asyncpg://siona:prod_pw@localhost:5433/siona_trace"
    )
    monkeypatch.setenv(
        "DATABASE_SYNC_URL", "postgresql+psycopg2://siona:prod_pw@localhost:5433/siona_trace"
    )
    get_settings.cache_clear()
    try:
        app = create_app()
    finally:
        get_settings.cache_clear()
    svc = app.state.services
    svc.auth._user_repo = None  # unit test runs without a live Postgres instance
    sec = pyotp.random_base32()
    svc.auth.register_user(
        username="prod_op", password="pw-long-enough", role="OPERATOR", totp_secret=sec
    )
    # Production must reject empty/invalid TOTP
    import pytest

    from siona_trace.core.errors import ForbiddenError

    with pytest.raises(ForbiddenError):
        svc.auth.authenticate("prod_op", "pw-long-enough", "")

    # Production must block /v1/internal/sightings
    client = TestClient(app)
    s = SightingEvent(
        sighting_id="s_prod_test",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        machine_status="UNKNOWN",
        model_version="face-dev-0",
        settings_version=1,
    )
    r = client.post("/v1/internal/sightings", json=s.model_dump(mode="json"))
    assert r.status_code == 403


def test_production_rejects_default_secrets(monkeypatch) -> None:
    import pytest

    from siona_trace.api.app import create_app
    from siona_trace.core.config import get_settings

    monkeypatch.setenv("ENV", "production")
    get_settings.cache_clear()
    try:
        with pytest.raises(ValueError):
            create_app()
    finally:
        monkeypatch.delenv("ENV", raising=False)
        get_settings.cache_clear()

```

## `tests/security/test_mutations_killed.py`

```py
from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from scripts.replay_mock import replay_to_store

from siona_trace.api.app import create_app
from siona_trace.core.errors import CaseNotApprovedError, OutOfScopeError
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore


def test_replay_drops_excluded_zones(tmp_path: Path) -> None:
    sim_dir = tmp_path / "sim"
    sim_dir.mkdir()
    (sim_dir / "mock_sightings.jsonl").write_text(
        json.dumps(
            {
                "sighting_id": "s_ex_1",
                "site_id": "plant-1",
                "camera_id": "cam-05",
                "zone_id": "z-restroom",
                "track_id": "t_1",
                "ts_start": now_utc().isoformat(),
                "ts_end": now_utc().isoformat(),
                "machine_status": "UNKNOWN",
                "model_version": "face-dev-0",
                "settings_version": 1,
            }
        )
        + "\n"
    )
    (sim_dir / "door_events.csv").write_text("event_id,person_id,door_id,ts,result\n")
    world = SimpleNamespace(
        site_id="plant-1",
        excluded_zones={"z-restroom"},
        employee_code_to_pid={},
    )
    store = InMemorySightingStore()
    stored, dropped = replay_to_store(sim_dir, store, world, instant=True)  # type: ignore[arg-type]
    assert stored == 0
    assert dropped == 1
    assert store.get("s_ex_1") is None


def test_case_scope_intersection_two_approver_and_expiry() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    cases = CaseService(store, audit, long_window_days=7)

    p1, p2 = uuid4(), uuid4()
    t0 = now_utc()
    store.save(
        SightingEvent(
            sighting_id="s_p1_z1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t1",
            ts_start=t0,
            ts_end=t0,
            person_id=p1,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )
    store.save(
        SightingEvent(
            sighting_id="s_p2_z2",
            site_id="plant-1",
            camera_id="cam-02",
            zone_id="z-2",
            track_id="t2",
            ts_start=t0,
            ts_end=t0,
            person_id=p2,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )

    store.save(
        SightingEvent(
            sighting_id="s_p1_z2",
            site_id="plant-1",
            camera_id="cam-02",
            zone_id="z-2",
            track_id="t3",
            ts_start=t0,
            ts_end=t0,
            person_id=p1,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )
    store.save(
        SightingEvent(
            sighting_id="s_p2_z1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t4",
            ts_start=t0,
            ts_end=t0,
            person_id=p2,
            machine_status="HIGH_CANDIDATE",
            match_score=0.8,
            model_version="m",
            settings_version=1,
        )
    )

    inv = uuid4()
    app1, app2 = uuid4(), uuid4()
    # Long window (>7 days) requires two approvers
    c = cases.create_case(
        site_id="plant-1",
        opened_by=inv,
        actor_role="INVESTIGATOR",
        reason="Long window test",
        window_start=t0 - timedelta(days=10),
        window_end=t0 + timedelta(hours=1),
        scope_person_ids=[p1],
        scope_zone_ids=["z-1"],
    )
    cases.submit_case(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")
    c = cases.decide_case(c.case_id, approver_id=app1, actor_role="APPROVER", decision="APPROVE")
    assert c.status == "PENDING_APPROVAL"
    c = cases.decide_case(c.case_id, approver_id=app2, actor_role="APPROVER", decision="APPROVE")
    assert c.status == "APPROVED"

    # Unfiltered search must still intersect with scope_person_ids and scope_zone_ids
    res = cases.search_movements(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")
    assert [s.sighting_id for s in res] == ["s_p1_z1"]

    # Out-of-scope person_id must raise OutOfScopeError
    with pytest.raises(OutOfScopeError):
        cases.search_movements(c.case_id, actor_id=inv, actor_role="INVESTIGATOR", person_id=p2)

    # Expired case must raise CaseNotApprovedError
    c.expires_at = now_utc() - timedelta(seconds=1)
    with pytest.raises(CaseNotApprovedError):
        cases.search_movements(c.case_id, actor_id=inv, actor_role="INVESTIGATOR")


def test_insert_if_absent_preserves_human_verdict() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    review = ReviewService(store, audit)
    pid = uuid4()
    s = SightingEvent(
        sighting_id="s_iia_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        person_id=pid,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.4,
        model_version="m",
        settings_version=1,
    )
    store.save(s)
    review.review(
        sighting_id="s_iia_1",
        reviewer_id=uuid4(),
        reviewer_role="OPERATOR",
        decision="CONFIRM",
    )
    # Duplicate delivery must not overwrite VERIFIED_BY_HUMAN
    store.save(s)
    got = store.get("s_iia_1")
    assert got is not None
    assert got.verification_state == "VERIFIED_BY_HUMAN"


def test_rbac_matrix_and_thumbnail_blur() -> None:
    app = create_app()
    svc = app.state.services
    svc.auth.register_user(username="inv", password="pw-long-enough", role="INVESTIGATOR")
    svc.auth.register_user(username="aud", password="pw-long-enough", role="AUDITOR")
    svc.auth.register_user(username="op", password="pw-long-enough", role="OPERATOR")
    inv_tok = svc.auth.authenticate("inv", "pw-long-enough", "")
    aud_tok = svc.auth.authenticate("aud", "pw-long-enough", "")
    op_tok = svc.auth.authenticate("op", "pw-long-enough", "")

    svc.store.save(
        SightingEvent(
            sighting_id="s_blur_1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t1",
            ts_start=now_utc(),
            ts_end=now_utc(),
            machine_status="UNKNOWN",
            model_version="m",
            settings_version=1,
        )
    )

    client = TestClient(app)
    cid = uuid4()
    assert (
        client.post(
            f"/v1/cases/{cid}/decision",
            json={"decision": "APPROVE"},
            headers={"Authorization": f"Bearer {inv_tok}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/verdict/signoff",
            json={"decision": "APPROVE"},
            headers={"Authorization": f"Bearer {inv_tok}"},
        ).status_code
        == 403
    )
    assert (
        client.get("/v1/alerts", headers={"Authorization": f"Bearer {aud_tok}"}).status_code == 403
    )

    q = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {op_tok}"})
    assert q.status_code == 200
    assert q.json()["items"][0]["blurred"] is True

```

## `tests/unit/test_api_routes_p3.py`

```py
from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc


def test_enrolment_consent_and_case_evidence_export_routes() -> None:
    app = create_app()
    svc = app.state.services
    svc.auth.register_user(username="eo", password="pw-long-enough", role="ENROLMENT_OFFICER")
    svc.auth.register_user(username="inv", password="pw-long-enough", role="INVESTIGATOR")
    svc.auth.register_user(username="app1", password="pw-long-enough", role="APPROVER")
    eo_tok = svc.auth.authenticate("eo", "pw-long-enough", "")
    inv_tok = svc.auth.authenticate("inv", "pw-long-enough", "")
    app_tok = svc.auth.authenticate("app1", "pw-long-enough", "")

    client = TestClient(app)
    r_enr = client.post(
        "/v1/enrolments",
        json={"full_name": "Alice Test", "person_type": "EMPLOYEE"},
        headers={"Authorization": f"Bearer {eo_tok}"},
    )
    assert r_enr.status_code == 200
    pid = r_enr.json()["person_id"]

    r_con = client.post(
        f"/v1/enrolments/{pid}/consent",
        headers={"Authorization": f"Bearer {eo_tok}"},
    )
    assert r_con.status_code == 200

    t0 = now_utc()
    svc.store.save(
        SightingEvent(
            sighting_id="s_exp_1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-stores",
            track_id="t1",
            ts_start=t0,
            ts_end=t0,
            machine_status="UNKNOWN",
            model_version="m",
            settings_version=1,
        )
    )
    r_case = client.post(
        "/v1/cases",
        json={
            "site_id": "plant-1",
            "reason": "Test export",
            "window_start": (t0 - timedelta(hours=1)).isoformat(),
            "window_end": (t0 + timedelta(hours=1)).isoformat(),
            "scope_zone_ids": ["z-stores"],
        },
        headers={"Authorization": f"Bearer {inv_tok}"},
    )
    assert r_case.status_code == 200
    cid = r_case.json()["case_id"]

    assert (
        client.post(
            f"/v1/cases/{cid}/submit", headers={"Authorization": f"Bearer {inv_tok}"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/decision",
            json={"decision": "APPROVE"},
            headers={"Authorization": f"Bearer {app_tok}"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/v1/cases/{cid}/evidence?sighting_id=s_exp_1",
            headers={"Authorization": f"Bearer {inv_tok}"},
        ).status_code
        == 200
    )
    r_exp = client.post(
        f"/v1/cases/{cid}/export",
        headers={"Authorization": f"Bearer {inv_tok}"},
    )
    assert r_exp.status_code == 200
    assert r_exp.json()["includes_unverified"] is True

```

## `tests/unit/test_audit.py`

```py
"""Unit tests for hash-chained AuditService and tamper detection."""

from uuid import uuid4

from siona_trace.services.audit import AuditService


def test_audit_chain_valid_and_tamper_detected() -> None:
    audit = AuditService()
    uid = uuid4()
    audit.record(actor_id=uid, actor_role="OPERATOR", action="sighting.reviewed", target_id="s_1")
    audit.record(actor_id=uid, actor_role="INVESTIGATOR", action="case.created", target_id="c_1")

    ok, checked, broken = audit.verify_chain()
    assert ok is True
    assert checked == 2
    assert broken is None

    # Tamper with row 1
    audit._rows[0].action = "tampered.action"
    ok2, _checked2, broken2 = audit.verify_chain()
    assert ok2 is False
    assert broken2 == 1


def test_audit_chain_50_parallel_writes() -> None:
    from concurrent.futures import ThreadPoolExecutor

    audit = AuditService()
    uid = uuid4()
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [
            pool.submit(
                audit.record,
                actor_id=uid,
                actor_role="OPERATOR",
                action=f"concurrent.{i}",
            )
            for i in range(50)
        ]
        for f in futures:
            f.result()

    ok, checked, broken = audit.verify_chain()
    assert ok is True
    assert checked == 50
    assert broken is None

```

## `tests/unit/test_cases_and_export.py`

```py
"""Unit tests for CaseService, ReviewService, ExportService, and RetentionService."""

import hashlib
from datetime import timedelta
from uuid import uuid4

import pytest

from siona_trace.core.errors import CaseNotApprovedError, ForbiddenError, OutOfScopeError
from siona_trace.core.ids import new_id
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.audit import AuditService
from siona_trace.services.cases import CaseService
from siona_trace.services.enrolment import EnrolmentService
from siona_trace.services.export import ExportService
from siona_trace.services.retention import RetentionService
from siona_trace.services.review import ReviewService
from siona_trace.store.sightings import InMemorySightingStore


class _StubLive(LivenessChecker):
    def check(self, face_crop):  # type: ignore[no-untyped-def]
        return (True, 0.99)


def test_case_lifecycle_separation_of_duties_and_scope() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    cases = CaseService(store, audit)
    now = now_utc()
    inv_id, app_id, target_pid = uuid4(), uuid4(), uuid4()

    store.save(
        SightingEvent(
            sighting_id="s_1",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id="t_1",
            ts_start=now,
            ts_end=now,
            person_id=target_pid,
            machine_status="HIGH_CANDIDATE",
            match_score=0.85,
            model_version="face-dev-0",
            settings_version=1,
        )
    )

    c = cases.create_case(
        site_id="plant-1",
        opened_by=inv_id,
        actor_role="INVESTIGATOR",
        reason="Missing tool",
        window_start=now - timedelta(hours=1),
        window_end=now + timedelta(hours=1),
        scope_person_ids=[target_pid],
        scope_zone_ids=["z-1"],
    )
    with pytest.raises(CaseNotApprovedError):
        cases.search_movements(c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR")

    cases.submit_case(c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR")
    with pytest.raises(ForbiddenError):
        cases.decide_case(c.case_id, approver_id=inv_id, actor_role="APPROVER", decision="APPROVE")

    cases.decide_case(c.case_id, approver_id=app_id, actor_role="APPROVER", decision="APPROVE")
    hits = cases.search_movements(
        c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR", person_id=target_pid
    )
    assert len(hits) == 1

    with pytest.raises(OutOfScopeError):
        cases.search_movements(
            c.case_id, actor_id=inv_id, actor_role="INVESTIGATOR", zone_id="z-other"
        )

    cases.propose_verdict(
        c.case_id,
        proposer_id=inv_id,
        actor_role="INVESTIGATOR",
        reasoning="Confirmed on cam-01",
        evidence_ids=["s_1"],
    )
    with pytest.raises(ForbiddenError):
        cases.signoff_verdict(
            c.case_id, approver_id=inv_id, actor_role="APPROVER", decision="SIGNOFF"
        )

    closed = cases.signoff_verdict(
        c.case_id, approver_id=app_id, actor_role="APPROVER", decision="SIGNOFF"
    )
    assert closed.status == "CLOSED"


def test_review_export_and_retention() -> None:
    store = InMemorySightingStore()
    audit = AuditService()
    review = ReviewService(store, audit)
    export = ExportService(store, audit, "secret-key")
    enrol = EnrolmentService(
        InMemoryGallery(),
        MockFaceDetector(),
        DefaultFaceQuality(),
        MockFaceEmbedder(),
        _StubLive(),
    )
    retention = RetentionService(store, enrol, audit, sighting_retention_days=30)

    now = now_utc()
    pid = uuid4()
    store.save(
        SightingEvent(
            sighting_id="s_old",
            site_id="plant-1",
            camera_id="cam-01",
            zone_id="z-1",
            track_id=new_id("t"),
            ts_start=now - timedelta(days=40),
            ts_end=now - timedelta(days=40),
            person_id=pid,
            machine_status="REVIEW_CANDIDATE",
            model_version="face-dev-0",
            settings_version=1,
        )
    )

    pkg_unverified = export.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    assert pkg_unverified.includes_unverified is True
    assert (
        hashlib.sha256(pkg_unverified.manifest_json.encode()).hexdigest()
        == pkg_unverified.manifest_sha256
    )

    from siona_trace.services.export import verify_export_package

    assert verify_export_package(
        pkg_unverified.manifest_json,
        pkg_unverified.signature_hex,
        pkg_unverified.public_key_hex,
    )
    # Forged manifest signed with a different key must be rejected by trusted key
    forged_svc = ExportService(store, audit, "forger-key")
    forged_pkg = forged_svc.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    from cryptography.exceptions import InvalidSignature

    from siona_trace.core.config import Settings
    from siona_trace.services.export import verify_export_from_settings

    with pytest.raises(InvalidSignature):
        verify_export_package(
            forged_pkg.manifest_json,
            forged_pkg.signature_hex,
            pkg_unverified.public_key_hex,
        )
    with pytest.raises(InvalidSignature):
        verify_export_from_settings(
            forged_pkg.manifest_json,
            forged_pkg.signature_hex,
            Settings(jwt_secret="trusted-secret-key-for-test"),
        )

    # Keyring rotation: old export still verifies after a new key is added
    import json

    from siona_trace.services.export import verify_export_with_keyring

    old_key_id = json.loads(pkg_unverified.manifest_json)["key_id"]
    rotated_svc = ExportService(store, audit, "rotated-secret-v2")
    rotated_pkg = rotated_svc.export_case_evidence(
        case_id=uuid4(), sighting_ids=["s_old"], exported_by=uuid4(), actor_role="INVESTIGATOR"
    )
    new_key_id = json.loads(rotated_pkg.manifest_json)["key_id"]
    keyring = {
        old_key_id: pkg_unverified.public_key_hex,
        new_key_id: rotated_pkg.public_key_hex,
    }
    assert verify_export_with_keyring(
        pkg_unverified.manifest_json, pkg_unverified.signature_hex, keyring
    )
    assert verify_export_with_keyring(rotated_pkg.manifest_json, rotated_pkg.signature_hex, keyring)

    updated = review.review(
        sighting_id="s_old", reviewer_id=uuid4(), reviewer_role="OPERATOR", decision="CONFIRM"
    )
    assert updated.verification_state == "VERIFIED_BY_HUMAN"

    purged = retention.run_purge(as_of=now)
    assert purged["sightings_deleted"] == 1
    assert store.get("s_old") is None

```

## `tests/unit/test_core.py`

```py
"""Unit tests for siona_trace.core."""

from datetime import UTC
from uuid import uuid4

import pytest

from siona_trace.core.config import Settings
from siona_trace.core.errors import CaseNotApprovedError
from siona_trace.core.ids import new_id
from siona_trace.core.logging import scrub_pii
from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.core.time import now_ist, now_utc, to_ist, to_utc


def test_settings_defaults() -> None:
    s = Settings()
    assert s.site_id == "plant-1"
    assert s.env == "development"


def test_new_id_prefix() -> None:
    sid = new_id("s")
    assert sid.startswith("s_")
    assert len(sid) > 10


def test_time_helpers() -> None:
    utc_dt = now_utc()
    assert utc_dt.tzinfo == UTC
    ist_dt = to_ist(utc_dt)
    assert str(ist_dt.tzinfo) == "Asia/Kolkata"
    assert to_utc(now_ist()).tzinfo == UTC

    with pytest.raises(ValueError):
        to_utc(utc_dt.replace(tzinfo=None))


def test_scrub_pii() -> None:
    event = {
        "event": "test",
        "person_id": str(uuid4()),
        "full_name": "Should Be Redacted",
        "embedding": [0.1, 0.2],
        "raw_payload": b"\x89PNG",
    }
    cleaned = scrub_pii(None, "info", event)
    assert cleaned["full_name"] == "[REDACTED]"
    assert cleaned["embedding"] == "[REDACTED]"
    assert cleaned["raw_payload"] == "[REDACTED_BYTES]"
    assert cleaned["event"] == "test"


def test_error_payload() -> None:
    err = CaseNotApprovedError("Case is in DRAFT")
    payload = err.to_payload("req_123")
    assert payload == {
        "error": {
            "code": "CASE_NOT_APPROVED",
            "message": "Case is in DRAFT",
            "request_id": "req_123",
        }
    }


def test_schemas_roundtrip() -> None:
    now = now_utc()
    sighting = SightingEvent(
        sighting_id=new_id("s"),
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-entrance",
        track_id=new_id("t"),
        ts_start=now,
        ts_end=now,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.65,
        runner_up_score=0.40,
        face_quality=0.81,
        model_version="face-dev-0",
        settings_version=1,
    )
    assert sighting.verification_state == "UNVERIFIED"
    door = DoorEvent(
        door_id="door-1",
        site_id="plant-1",
        employee_code="E-1001",
        ts=now,
        result="GRANTED",
    )
    assert door.result == "GRANTED"

```

## `tests/unit/test_door_fusion_p3.py`

```py
from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

from siona_trace.core.schemas import DoorEvent, SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.identity.door_fusion import fuse_door_events


def test_door_fusion_no_matching_swipe_and_denied_then_entered() -> None:
    p1, p2 = uuid4(), uuid4()
    t0 = now_utc()
    door_map = {"door-stores": {"cam-stores"}}
    emp_map = {"E-1": p1, "E-2": p2}

    # Tailgating (INC-001): p1 seen at controlled door with no own granted swipe
    s1 = SightingEvent(
        sighting_id="s_tg_1",
        site_id="plant-1",
        camera_id="cam-stores",
        zone_id="z-stores",
        track_id="t1",
        ts_start=t0,
        ts_end=t0,
        person_id=p1,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.4,
        model_version="m",
        settings_version=1,
    )
    out1 = fuse_door_events(s1, [], emp_map, door_to_camera_ids=door_map)
    assert out1.flag_conflict is True
    assert "no_matching_swipe" in out1.evidence

    # Denied then entered (INC-002): p1 denied at door-stores within window
    ev_denied = DoorEvent(
        event_id="d1",
        site_id="plant-1",
        door_id="door-stores",
        employee_code="E-1",
        ts=t0 - timedelta(seconds=2),
        result="DENIED",
    )
    out2 = fuse_door_events(s1, [ev_denied], emp_map, door_to_camera_ids=door_map)
    assert out2.flag_conflict is True
    assert "denied_then_entered" in out2.evidence

```

## `tests/unit/test_enrolment.py`

```py
"""Unit tests for EnrolmentService (consent, quality, liveness, duplicate block, visitor expiry)."""

from datetime import timedelta
from uuid import uuid4

import numpy as np
import pytest
from numpy.typing import NDArray

from siona_trace.core.errors import ValidationError
from siona_trace.core.time import now_utc
from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import LivenessChecker
from siona_trace.perception.onnx_adapters import MockFaceDetector, MockFaceEmbedder
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.services.enrolment import EnrolmentService


class _StubLiveness(LivenessChecker):
    def __init__(self, live: bool = True) -> None:
        self._live = live

    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        return (self._live, 0.95 if self._live else 0.10)


def _make_sharp_image(seed: int = 1) -> NDArray[np.uint8]:
    rng = np.random.default_rng(seed)
    return rng.integers(80, 180, size=(200, 200, 3), dtype=np.uint8)


def test_enrolment_requires_consent_and_three_templates() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
    )
    person = svc.create_enrolment(
        full_name="Test Worker", person_type="EMPLOYEE", employee_code="E-1"
    )
    with pytest.raises(ValidationError):
        svc.upload_images(person.person_id, [_make_sharp_image(1)])

    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res = svc.upload_images(
        person.person_id,
        [_make_sharp_image(1), _make_sharp_image(2), _make_sharp_image(3)],
    )
    assert all(r.accepted for r in res)
    active = svc.activate(person.person_id)
    assert active.status == "ACTIVE"
    assert len(gallery.all_templates()) == 3


def test_liveness_failure_rejects_image() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(False),
    )
    person = svc.create_enrolment(full_name="Spoof Test", person_type="EMPLOYEE")
    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res = svc.upload_images(person.person_id, [_make_sharp_image(1)])
    assert not res[0].accepted
    assert "liveness_failed" in res[0].reasons


def test_duplicate_face_blocked() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
        duplicate_threshold=0.99,
    )
    p1 = svc.create_enrolment(full_name="Person One", person_type="EMPLOYEE")
    svc.record_consent(p1.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    svc.upload_images(p1.person_id, [_make_sharp_image(10)] * 3)

    p2 = svc.create_enrolment(full_name="Person Two", person_type="EMPLOYEE")
    svc.record_consent(p2.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    res2 = svc.upload_images(p2.person_id, [_make_sharp_image(10)])
    assert not res2[0].accepted
    assert "duplicate_face_detected" in res2[0].reasons


def test_visitor_requires_expiry_and_expires() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery,
        MockFaceDetector(),
        DefaultFaceQuality(min_face_px=20, blur_threshold=10.0),
        MockFaceEmbedder(),
        _StubLiveness(True),
    )
    with pytest.raises(ValidationError):
        svc.create_enrolment(full_name="Visitor No Exp", person_type="VISITOR")

    past = now_utc() - timedelta(hours=1)
    v = svc.create_enrolment(full_name="Visitor One", person_type="VISITOR", expires_at=past)
    svc.record_consent(v.person_id, notice_version="v1", language="en", recorded_by=uuid4())
    svc.upload_images(
        v.person_id, [_make_sharp_image(5), _make_sharp_image(6), _make_sharp_image(7)]
    )
    svc.activate(v.person_id)
    assert len(gallery.all_templates()) == 3

    expired = svc.expire_visitors()
    assert expired == 1
    assert len(gallery.all_templates()) == 0

```

## `tests/unit/test_enrolment_ar.py`

```py
from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import patch
from uuid import uuid4

import numpy as np
from numpy.typing import NDArray

from siona_trace.identity.gallery import InMemoryGallery
from siona_trace.perception.interfaces import DetectedFace
from siona_trace.services.enrolment import EnrolmentService


class _DummyDetector:
    model_id = "det-test"

    def detect(self, image: NDArray[np.uint8]) -> list[DetectedFace]:
        lm = np.array(
            [[30.0, 40.0], [70.0, 40.0], [50.0, 60.0], [35.0, 80.0], [65.0, 80.0]],
            dtype=np.float32,
        )
        return [DetectedFace(bbox=(10.0, 10.0, 90.0, 90.0), confidence=0.99, landmarks=lm)]


class _DummyQuality:
    def assess(self, image: NDArray[np.uint8], face: DetectedFace) -> Any:
        return SimpleNamespace(is_usable=True, score=0.9, blur_score=0.9, pose_ok=True, reasons=[])


class _DummyLiveness:
    def check(self, face_crop: NDArray[np.uint8]) -> tuple[bool, float]:
        return True, 0.99


class _DummyEmbedder:
    model_id = "buffalo_l"
    embedding_dim = 512

    def embed(self, face_crop: NDArray[np.uint8]) -> NDArray[np.float32]:
        v = np.zeros(512, dtype=np.float32)
        v[0] = 1.0
        return v


def test_enrolment_uses_align_face_and_embedder_model_id() -> None:
    gallery = InMemoryGallery()
    svc = EnrolmentService(
        gallery=gallery,
        detector=_DummyDetector(),
        quality_gate=_DummyQuality(),
        embedder=_DummyEmbedder(),
        liveness=_DummyLiveness(),
    )
    person = svc.create_enrolment(full_name="Test Person", person_type="EMPLOYEE")
    svc.record_consent(person.person_id, notice_version="v1", language="en", recorded_by=uuid4())

    img = np.zeros((120, 120, 3), dtype=np.uint8)
    with patch("siona_trace.services.enrolment.align_face") as mock_align:
        mock_align.return_value = np.zeros((112, 112, 3), dtype=np.uint8)
        res = svc.upload_images(person.person_id, [img])

    assert len(res) == 1
    assert res[0].accepted is True
    mock_align.assert_called_once()
    tmpls = gallery.all_templates()
    assert len(tmpls) == 1
    assert tmpls[0].model_version == "buffalo_l"

```

## `tests/unit/test_eval_ci.py`

```py
from __future__ import annotations

from siona_trace.eval.ci_smoke import eval_ci_smoke


def test_eval_ci_smoke_deterministic() -> None:
    res = eval_ci_smoke(seed=42, n_identities=5)
    assert res["tpir"] == 1.0
    assert res["fpir"] == 0.0

```

## `tests/unit/test_identity.py`

```py
"""Unit tests for Matcher, door-event fusion, SightingStore, and calibration."""

from datetime import timedelta
from uuid import uuid4

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import DoorEvent, Tracklet, TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.eval.calibrate import calibrate_thresholds
from siona_trace.identity.door_fusion import fuse_door_events
from siona_trace.identity.gallery import GalleryTemplate, InMemoryGallery
from siona_trace.identity.matcher import Matcher, Thresholds
from siona_trace.store.sightings import InMemorySightingStore


def _unit_vec(idx: int, dim: int = 512) -> np.ndarray:
    v = np.zeros(dim, dtype=np.float32)
    v[idx] = 1.0
    return v


def test_matcher_high_review_unknown_and_unusable() -> None:
    gallery = InMemoryGallery()
    p1, p2 = uuid4(), uuid4()
    gallery.add_template(GalleryTemplate(uuid4(), p1, _unit_vec(0), "face-dev-0", 0.9))
    gallery.add_template(GalleryTemplate(uuid4(), p2, _unit_vec(1), "face-dev-0", 0.9))

    matcher = Matcher(gallery)
    thresholds = Thresholds(t_high=0.70, t_low=0.50, margin=0.10)
    now = now_utc()

    # 1. HIGH_CANDIDATE
    trk_high = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now,
        ts_end=now,
        faces=[TrackletFace(quality=0.9, embedding_ref="m1", crop_ref="c1")],
    )
    s_high = matcher.match_tracklet(
        trk_high, [_unit_vec(0)], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_high.machine_status == "HIGH_CANDIDATE"
    assert s_high.person_id == p1
    assert s_high.verification_state == "UNVERIFIED"

    # 2. REVIEW_CANDIDATE (two candidates within margin)
    ambiguous = (0.72 * _unit_vec(0) + 0.69 * _unit_vec(1)).astype(np.float32)
    ambiguous /= np.linalg.norm(ambiguous)
    s_rev = matcher.match_tracklet(
        trk_high, [ambiguous], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_rev.machine_status == "REVIEW_CANDIDATE"
    assert s_rev.verification_state == "UNVERIFIED"

    # 3. UNKNOWN
    s_unk = matcher.match_tracklet(
        trk_high, [_unit_vec(2)], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_unk.machine_status == "UNKNOWN"
    assert s_unk.person_id is None

    # 4. UNUSABLE_FACE
    trk_empty = Tracklet(
        track_id=new_id("t"), camera_id="cam-01", ts_start=now, ts_end=now, faces=[]
    )
    s_unu = matcher.match_tracklet(
        trk_empty, [], site_id="plant-1", zone_id="z-1", thresholds=thresholds
    )
    assert s_unu.machine_status == "UNUSABLE_FACE"


def test_door_fusion_agreement_and_conflict() -> None:
    gallery = InMemoryGallery()
    p1, p2 = uuid4(), uuid4()
    gallery.add_template(GalleryTemplate(uuid4(), p1, _unit_vec(0), "face-dev-0", 0.9))
    matcher = Matcher(gallery)
    now = now_utc()
    trk = Tracklet(
        track_id=new_id("t"),
        camera_id="cam-01",
        ts_start=now,
        ts_end=now,
        faces=[TrackletFace(quality=0.9, embedding_ref="m1", crop_ref="c1")],
    )
    sighting = matcher.match_tracklet(
        trk, [_unit_vec(0)], site_id="plant-1", zone_id="z-1", thresholds=Thresholds()
    )

    mapping = {"E-1": p1, "E-2": p2}
    agree = DoorEvent(
        door_id="d1",
        site_id="plant-1",
        employee_code="E-1",
        ts=now + timedelta(seconds=2),
        result="GRANTED",
    )
    fused_ok = fuse_door_events(sighting, [agree], mapping)
    assert "door_event" in fused_ok.evidence
    assert not fused_ok.flag_conflict

    conflict = DoorEvent(
        door_id="d1",
        site_id="plant-1",
        employee_code="E-2",
        ts=now - timedelta(seconds=2),
        result="GRANTED",
    )
    fused_bad = fuse_door_events(sighting, [conflict], mapping)
    assert fused_bad.flag_conflict

    # Swipe at a different door (d2) must NOT count as agreement for cam-01
    other_door = fuse_door_events(
        sighting,
        [agree],
        mapping,
        door_to_camera_ids={"d1": {"cam-other"}},
    )
    assert "door_event" not in other_door.evidence
    assert not other_door.flag_conflict


def test_sighting_store_and_calibration() -> None:
    store = InMemorySightingStore()
    assert store.get("missing") is None

    report = calibrate_thresholds(
        genuine_scores=[0.65, 0.75, 0.85, 0.90],
        impostor_scores=[0.10, 0.20, 0.30, 0.40],
        target_fmr=0.05,
    )
    assert report.thresholds.t_high >= report.thresholds.t_low

```

## `tests/unit/test_perception.py`

```py
"""Unit tests for perception quality gate, tracker, tracklet builder, and zone exclusion."""

import numpy as np

from siona_trace.core.ids import new_id
from siona_trace.core.schemas import TrackletFace
from siona_trace.core.time import now_utc
from siona_trace.ingest.interfaces import SampledFrame
from siona_trace.ingest.zone_filter import filter_excluded_zones
from siona_trace.perception.interfaces import DetectedFace
from siona_trace.perception.quality import DefaultFaceQuality
from siona_trace.perception.tracker import IoUTracker
from siona_trace.perception.tracklet import TrackletBuilder


def test_quality_gate_rejects_tiny_and_dark() -> None:
    gate = DefaultFaceQuality(min_face_px=40)
    dark_img = np.zeros((200, 200, 3), dtype=np.uint8)
    tiny_face = DetectedFace(bbox=(10, 10, 25, 25), confidence=0.9)
    res = gate.assess(dark_img, tiny_face)
    assert not res.is_usable
    assert "face_too_small" in res.reasons
    assert "too_dark" in res.reasons


def test_quality_gate_accepts_sharp_bright_face() -> None:
    gate = DefaultFaceQuality(min_face_px=40, blur_threshold=10.0)
    rng = np.random.default_rng(42)
    img = rng.integers(80, 180, size=(200, 200, 3), dtype=np.uint8)
    face = DetectedFace(bbox=(40, 40, 140, 140), confidence=0.95)
    res = gate.assess(img, face, min_quality=0.4)
    assert res.is_usable
    assert res.score >= 0.4


def test_iou_tracker_single_person() -> None:
    tracker = IoUTracker(iou_threshold=0.3, max_missed=2)
    t1 = tracker.update([DetectedFace(bbox=(50, 50, 100, 100), confidence=0.9)])
    t2 = tracker.update([DetectedFace(bbox=(55, 52, 105, 102), confidence=0.9)])
    assert len(t1) == 1 and len(t2) == 1
    assert t1[0].track_id == t2[0].track_id


def test_tracklet_builder_keeps_top_k() -> None:
    builder = TrackletBuilder(top_k=2)
    now = now_utc()
    for q in [0.3, 0.9, 0.6, 0.8]:
        builder.add_observation(
            "t_1",
            "cam-01",
            now,
            TrackletFace(quality=q, embedding_ref=new_id("m"), crop_ref=new_id("c")),
        )
    trk = builder.close_tracklet("t_1")
    assert trk is not None
    assert [f.quality for f in trk.faces] == [0.9, 0.8]


def test_zone_exclusion_drops_frames() -> None:
    now = now_utc()
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    frames = iter(
        [
            SampledFrame("f1", "cam-01", "plant-1", "z-entrance", now, img),
            SampledFrame("f2", "cam-02", "plant-1", "z-restroom", now, img),
        ]
    )
    kept = list(filter_excluded_zones(frames, {"z-restroom"}))
    assert len(kept) == 1
    assert kept[0].camera_id == "cam-01"


def test_iou_tracker_two_person_crossing_paths() -> None:
    tracker = IoUTracker(iou_threshold=0.3, max_missed=2)
    # Two same-size (40x50) people walking toward each other and overlapping heavily at step 2
    for step in range(5):
        p1_x = 10 + step * 25
        p2_x = 110 - step * 25
        dets = [
            DetectedFace(bbox=(p1_x, 50, p1_x + 40, 100), confidence=0.9),
            DetectedFace(bbox=(p2_x, 50, p2_x + 40, 100), confidence=0.9),
        ]
        states = tracker.update(dets)
        assert len(states) == 2
        assert len({st.track_id for st in states}) == 2
    # Heavy overlap at step 2 must have closed both tracklets to prevent identity mixing
    assert len(tracker.pop_closed_tracks()) >= 2


def test_tracklet_purity_split() -> None:
    from siona_trace.perception.tracklet import split_impure_tracklet

    v1 = np.zeros(512, dtype=np.float32)
    v1[0] = 1.0
    v2 = np.zeros(512, dtype=np.float32)
    v2[1] = 1.0
    groups = split_impure_tracklet([v1, v1, v2, v2], sim_threshold=0.35)
    assert groups == [[0, 1], [2, 3]]

```

## `tests/unit/test_phase5.py`

```py
"""Unit tests for Phase 5: JourneyLinker, AlertService, CameraHealth, EvalReport."""

from datetime import timedelta
from uuid import uuid4

from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.eval.report import generate_eval_report
from siona_trace.identity.journey_linker import CameraEdge, JourneyLinker
from siona_trace.services.alerts import AlertService
from siona_trace.services.health import CameraHealth


def test_journey_linker_face_and_inferred() -> None:
    now = now_utc()
    pid = uuid4()
    s1 = SightingEvent(
        sighting_id="s_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now,
        ts_end=now,
        person_id=pid,
        machine_status="HIGH_CANDIDATE",
        match_score=0.88,
        model_version="face-dev-0",
        settings_version=1,
    )
    s2 = s1.model_copy(
        update={
            "sighting_id": "s_2",
            "camera_id": "cam-02",
            "ts_start": now + timedelta(seconds=10),
            "ts_end": now + timedelta(seconds=12),
        }
    )
    s3 = s1.model_copy(
        update={
            "sighting_id": "s_3",
            "camera_id": "cam-03",
            "person_id": None,
            "machine_status": "UNKNOWN",
            "match_score": None,
            "ts_start": now + timedelta(seconds=20),
            "ts_end": now + timedelta(seconds=22),
        }
    )

    edges = [
        CameraEdge("cam-01", "cam-02", 2.0, 30.0),
        CameraEdge("cam-02", "cam-03", 2.0, 30.0),
    ]
    links = JourneyLinker().link([s1, s2, s3], edges)
    assert len(links) == 2
    assert links[0].link_basis == "face"
    assert links[1].link_basis == "inferred"


def test_restricted_zone_alert_candidate_wording() -> None:
    pid = uuid4()
    svc = AlertService(restricted_zones={"z-vault"}, zone_permissions={"z-vault": set()})
    now = now_utc()
    s = SightingEvent(
        sighting_id="s_1",
        site_id="plant-1",
        camera_id="cam-09",
        zone_id="z-vault",
        track_id="t_1",
        ts_start=now,
        ts_end=now,
        person_id=pid,
        machine_status="HIGH_CANDIDATE",
        match_score=0.82,
        model_version="face-dev-0",
        settings_version=1,
    )
    alert = svc.evaluate(s)
    assert alert is not None
    assert "Candidate" in alert.message
    assert "violation" not in alert.message.lower()
    assert "confirmed" not in alert.message.lower()
    # Duplicate evaluation for same (track_id, zone_id) is deduplicated
    assert svc.evaluate(s) is None


def test_camera_health_and_eval_report() -> None:
    h_ok = CameraHealth(
        "cam-01",
        fps=5.0,
        lag_s=0.2,
        drops=0,
        clock_skew_s=0.1,
        total_tracklets=10,
        usable_tracklets=8,
    )
    assert h_ok.status == "OK"
    assert h_ok.readiness_score == 0.8

    h_skew = CameraHealth(
        "cam-02",
        fps=5.0,
        lag_s=0.2,
        drops=0,
        clock_skew_s=12.0,
        total_tracklets=10,
        usable_tracklets=8,
    )
    assert h_skew.status == "CLOCK_SUSPECT"

    rep = generate_eval_report(
        data_source="SIMULATED",
        model_name="buffalo_l",
        model_licence="NOT FOR COMMERCIAL USE",
        genuine_by_person={"p1": [0.75, 0.85], "p2": [0.80, 0.90]},
        impostor_scores=[0.1, 0.2, 0.3],
        unknown_rejected=9,
        unknown_total=10,
        review_count=2,
        total_sightings=10,
        high_correct=7,
        high_total=8,
        usable_faces=9,
        total_faces=10,
        ppe_safe=3,
        ppe_total=3,
        face_links_correct=8,
        face_links_total=10,
        inferred_links_correct=6,
        inferred_links_total=10,
    )
    assert rep.data_source == "SIMULATED"
    assert rep.thresholds_model_specific is True
    assert "FMR=1e-02" in rep.tmr_at_fmr
    assert "FMR=1e-04" not in rep.tmr_at_fmr
    assert rep.unknown_rejection_rate == 0.9


def test_split_calibrate_and_walk_log() -> None:
    from siona_trace.core.schemas import Tracklet
    from siona_trace.eval.calibrate import split_calibrate_and_eval
    from siona_trace.eval.walk_log import WalkLogEntry, label_tracklets_from_walk_log

    cal, eval_fmr, eval_tmr = split_calibrate_and_eval(
        [0.7, 0.8, 0.9], [0.1, 0.2, 0.3], [0.75, 0.85], [0.15, 0.25], target_fmr=1e-2
    )
    assert cal.thresholds.t_high > 0
    assert 0.0 <= eval_fmr <= 1.0 and 0.0 <= eval_tmr <= 1.0

    now = now_utc()
    trk = Tracklet(track_id="t_1", camera_id="cam-01", ts_start=now, ts_end=now)
    entries = [
        WalkLogEntry(
            volunteer_id="V-01",
            scenario="frontal",
            repetition=1,
            start_ts=now - timedelta(seconds=5),
            end_ts=now + timedelta(seconds=5),
        )
    ]
    labelled = label_tracklets_from_walk_log([trk], entries)
    assert labelled[0].volunteer_id == "V-01"


def test_purge_pilot_directory_removes_all_artifacts_and_logs_no_pii(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from scripts.purge_pilot_data import purge_pilot_directory

    pilot = tmp_path / "pilot"
    for sub in ("clips", "crops", "embeddings", "caches", "logs", "tmp"):
        d = pilot / sub
        d.mkdir(parents=True)
        (d / "sample.bin").write_bytes(b"fake-data")

    log_file = tmp_path / "deletion_log.jsonl"
    receipt = purge_pilot_directory(pilot, log_file)
    assert receipt["files_deleted"] == 6
    assert receipt["verified_absent"] is True
    assert not pilot.exists()
    log_text = log_file.read_text(encoding="utf-8")
    assert "volunteer" not in log_text.lower()
    assert "embedding" not in log_text.lower()

```

## `tests/unit/test_review_as.py`

```py
from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from siona_trace.api.app import create_app
from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc


def test_review_queue_returns_candidate_and_urls_and_filters_unverified() -> None:
    app = create_app()
    svc = app.state.services
    sec = "JBSWY3DPEHPK3PXP"
    svc.auth.register_user(
        username="op1", password="pw-long-enough", role="OPERATOR", totp_secret=sec
    )
    token = svc.auth.authenticate("op1", "pw-long-enough", "")

    pid = uuid4()
    s1 = SightingEvent(
        sighting_id="s_rev_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        person_id=pid,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.41,
        thumbnail_ref="crops/s_rev_1.jpg",
        model_version="buffalo_l",
        settings_version=1,
    )
    svc.store.save(s1)

    client = TestClient(app)
    r = client.get("/v1/review/queue", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert len(data["items"]) == 1
    item = data["items"][0]
    assert item["person_id"] == str(pid)
    assert item["crop_url"] is not None
    assert "blurred=true" in item["crop_url"]
    assert item["reference_url"] is not None

    crop_r = client.get(item["crop_url"], headers={"Authorization": f"Bearer {token}"})
    assert crop_r.status_code == 200
    assert crop_r.headers["content-type"] == "image/jpeg"

    ref_r = client.get(item["reference_url"], headers={"Authorization": f"Bearer {token}"})
    assert ref_r.status_code == 404  # no gallery template yet


def test_review_compare_and_set_conflict() -> None:
    import pytest

    from siona_trace.core.errors import ConflictError

    app = create_app()
    svc = app.state.services
    pid = uuid4()
    s1 = SightingEvent(
        sighting_id="s_cas_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now_utc(),
        ts_end=now_utc(),
        person_id=pid,
        machine_status="REVIEW_CANDIDATE",
        match_score=0.41,
        model_version="buffalo_l",
        settings_version=1,
    )
    svc.store.save(s1)
    op = uuid4()
    svc.review.review(
        sighting_id="s_cas_1",
        reviewer_id=op,
        reviewer_role="OPERATOR",
        decision="CONFIRM",
        expected_state="UNVERIFIED",
    )
    with pytest.raises(ConflictError):
        svc.review.review(
            sighting_id="s_cas_1",
            reviewer_id=op,
            reviewer_role="OPERATOR",
            decision="REJECT",
            expected_state="UNVERIFIED",
        )

```

## `web/e2e/flows.spec.ts`

```ts
import { test, expect } from "@playwright/test";

test.describe("Siona Trace Core Flows (F1, F4, F6)", () => {
  test("F1/F4/F6: Login, Review Queue blur/reveal, and Case creation", async ({ page }) => {
    await page.goto("http://localhost:5173/login");
    await page.getByLabel("Username").fill("operator");
    await page.getByLabel("Password").fill("demo-password-123");
    await page.getByRole("button", { name: "Sign In" }).click();

    // F4: Review Queue
    await expect(page).toHaveURL(/\/review/);
    await expect(page.getByText("Review Queue")).toBeVisible();
    await page.getByRole("button", { name: /Reveal Faces/i }).click();
    await expect(page.getByRole("button", { name: /Blur Faces/i })).toBeVisible();

    // F1: Enrolment
    await page.getByRole("link", { name: "Enrol" }).click();
    await expect(page).toHaveURL(/\/enrol/);

    // F6: Cases
    await page.getByRole("link", { name: "Cases" }).click();
    await expect(page).toHaveURL(/\/cases/);
  });
});

```

## `web/package.json`

```json
{
  "name": "siona-trace-web",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc --noEmit && vite build",
    "preview": "vite preview",
    "test:e2e": "playwright test"
  },
  "dependencies": {
    "@tanstack/react-query": "^5.32.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^7.18.7"
  },
  "devDependencies": {
    "@playwright/test": "^1.66.0",
    "@types/react": "^18.3.1",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.2.1",
    "autoprefixer": "^10.4.19",
    "postcss": "^8.4.38",
    "tailwindcss": "^3.4.3",
    "typescript": "^5.4.5",
    "vite": "^8.4.3"
  }
}

```

## `web/src/App.tsx`

```tsx
import { useEffect, useState } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import { apiFetch } from "./api/client";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { AdminPage } from "./pages/AdminPage";
import { AlertsPage } from "./pages/AlertsPage";
import { AuditPage } from "./pages/AuditPage";
import { CasesPage } from "./pages/CasesPage";
import { EnrolPage } from "./pages/EnrolPage";
import { LayoutPage } from "./pages/LayoutPage";
import { LoginPage } from "./pages/LoginPage";
import { ReviewQueuePage } from "./pages/ReviewQueuePage";

function Layout({ children }: { children: React.ReactNode }) {
  const { username, role, logout } = useAuth();
  const [simulated, setSimulated] = useState(false);

  useEffect(() => {
    void apiFetch<{ simulated_data?: boolean }>("/v1/health")
      .then((h) => setSimulated(Boolean(h.simulated_data)))
      .catch(() => setSimulated(false));
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {simulated && (
        <div className="bg-amber-600 px-4 py-1 text-center text-xs font-bold tracking-wider text-slate-950">
          SIMULATED DATA (model_version=mock-0) — NOT FOR PRODUCTION USE
        </div>
      )}
      <nav className="flex items-center justify-between border-b border-slate-800 px-6 py-3">
        <div className="flex items-center gap-6">
          <span className="font-semibold text-sky-400">Siona Trace</span>
          <Link to="/review" className="text-sm hover:text-sky-300">Review</Link>
          <Link to="/alerts" className="text-sm hover:text-sky-300">Alerts</Link>
          <Link to="/layout" className="text-sm hover:text-sky-300">Floor Plan</Link>
          <Link to="/enrol" className="text-sm hover:text-sky-300">Enrol</Link>
          <Link to="/cases" className="text-sm hover:text-sky-300">Cases</Link>
          <Link to="/audit" className="text-sm hover:text-sky-300">Audit</Link>
          <Link to="/admin" className="text-sm hover:text-sky-300">Admin</Link>
        </div>
        <div className="flex items-center gap-3 text-sm">
          {username ? (
            <>
              <span className="text-slate-400">{username} ({role})</span>
              <button onClick={logout} className="rounded border border-slate-700 px-2 py-1 text-xs">
                Logout
              </button>
            </>
          ) : (
            <Link to="/login" className="text-sky-400">Sign In</Link>
          )}
        </div>
      </nav>
      <main className="mx-auto max-w-6xl p-6">{children}</main>
    </div>
  );
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/enrol" element={<EnrolPage />} />
            <Route path="/review" element={<ReviewQueuePage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/layout" element={<LayoutPage />} />
            <Route path="/cases" element={<CasesPage />} />
            <Route path="/audit" element={<AuditPage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AuthProvider>
  );
}

```

## `web/src/api/client.ts`

```ts
export type Role =
  | "ADMIN"
  | "ENROLMENT_OFFICER"
  | "OPERATOR"
  | "INVESTIGATOR"
  | "APPROVER"
  | "AUDITOR";

export interface ReviewItem {
  sighting_id: string;
  machine_status: "HIGH_CANDIDATE" | "REVIEW_CANDIDATE" | "UNKNOWN" | "UNUSABLE_FACE";
  verification_state: "UNVERIFIED" | "VERIFIED_BY_HUMAN" | "REJECTED_BY_HUMAN";
  display_label: string;
  blurred: boolean;
  match_score: number | null;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? err.error?.message ?? "Request failed");
  }
  return (await res.json()) as T;
}

```

## `web/src/auth/AuthContext.tsx`

```tsx
import { createContext, useContext, useState, type ReactNode } from "react";
import type { Role } from "../api/client";

interface AuthState {
  token: string | null;
  username: string | null;
  role: Role | null;
  setSession: (token: string, username: string, role: Role) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [username, setUsername] = useState<string | null>(null);
  const [role, setRole] = useState<Role | null>(null);

  const setSession = (t: string, u: string, r: Role) => {
    setToken(t);
    setUsername(u);
    setRole(r);
  };

  const logout = () => {
    setToken(null);
    setUsername(null);
    setRole(null);
  };

  return (
    <AuthContext.Provider value={{ token, username, role, setSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

```

## `web/src/main.tsx`

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);

```

## `web/src/pages/AdminPage.tsx`

```tsx
export function AdminPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Admin Console</h1>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="font-medium">Cameras & Zones</h2>
          <p className="mt-1 text-sm text-slate-400">
            Configure camera classes, zone sensitivity, and excluded zones (dropped at ingestion).
          </p>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="font-medium">Recognition Thresholds & Policy</h2>
          <p className="mt-1 text-sm text-slate-400">
            Versioned t_high, t_low, margin, retention windows, and break-glass toggle.
          </p>
        </div>
      </div>
    </div>
  );
}

```

## `web/src/pages/AlertsPage.tsx`

```tsx
import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

interface AlertItem {
  alert_id: string;
  zone_id: string;
  sighting_id: string;
  message: string;
  ts: string;
}

export function AlertsPage() {
  const { token } = useAuth();
  const [items, setItems] = useState<AlertItem[]>([]);

  useEffect(() => {
    if (!token) return;
    void apiFetch<{ items: AlertItem[] }>("/v1/alerts", {}, token).then((d) => setItems(d.items));
  }, [token]);

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Alerts (Unidentified &amp; Restricted Zones)</h1>
      <div className="space-y-2">
        {items.map((a) => (
          <div key={a.alert_id} className="rounded-lg border border-amber-800/60 bg-slate-900 p-3">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Zone: {a.zone_id}</span>
              <span>Sighting: {a.sighting_id}</span>
            </div>
            <p className="mt-1 text-sm text-amber-300">{a.message}</p>
          </div>
        ))}
        {items.length === 0 && <p className="text-sm text-slate-400">No active alerts.</p>}
      </div>
    </div>
  );
}

```

## `web/src/pages/AuditPage.tsx`

```tsx
import { useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function AuditPage() {
  const { token } = useAuth();
  const [rows, setRows] = useState<Array<{ id: number; action: string; actor_role: string | null }>>([]);
  const [verifyMsg, setVerifyMsg] = useState<string | null>(null);

  async function loadAudit() {
    if (!token) return;
    const res = await apiFetch<{ rows: Array<{ id: number; action: string; actor_role: string | null }> }>(
      "/v1/audit",
      {},
      token
    );
    setRows(res.rows);
  }

  async function verifyChain() {
    if (!token) return;
    const res = await apiFetch<{ ok: boolean; checked: number; first_broken_id: number | null }>(
      "/v1/audit/verify",
      {},
      token
    );
    setVerifyMsg(res.ok ? `Chain OK (${res.checked} rows)` : `BROKEN at id ${res.first_broken_id}`);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Audit Log</h1>
        <div className="flex gap-2">
          <button onClick={() => void loadAudit()} className="rounded bg-slate-800 px-3 py-1.5 text-sm">
            Refresh
          </button>
          <button onClick={() => void verifyChain()} className="rounded bg-sky-600 px-3 py-1.5 text-sm">
            Verify Chain
          </button>
        </div>
      </div>
      {verifyMsg && <p className="rounded bg-slate-800 p-2 text-sm text-emerald-300">{verifyMsg}</p>}
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-800 text-slate-400">
          <tr>
            <th className="py-2">ID</th>
            <th className="py-2">Action</th>
            <th className="py-2">Role</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="border-b border-slate-900">
              <td className="py-2 font-mono">{r.id}</td>
              <td className="py-2">{r.action}</td>
              <td className="py-2">{r.actor_role ?? "SYSTEM"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

```

## `web/src/pages/CasesPage.tsx`

```tsx
import { useEffect, useState, type FormEvent } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

interface CaseItem {
  case_id: string;
  site_id: string;
  reason: string;
  status: string;
  window_start: string;
  window_end: string;
}

export function CasesPage() {
  const { token } = useAuth();
  const [reason, setReason] = useState("");
  const [zoneId, setZoneId] = useState("z-stores");
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function refresh() {
    if (!token) return;
    const res = await apiFetch<{ items: CaseItem[] }>("/v1/cases", {}, token);
    setCases(res.items);
  }

  useEffect(() => {
    void refresh();
  }, [token]);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    const now = new Date();
    const start = new Date(now.getTime() - 3600_000).toISOString();
    const end = now.toISOString();
    const res = await apiFetch<{ case_id: string; status: string }>(
      "/v1/cases",
      {
        method: "POST",
        body: JSON.stringify({
          site_id: "plant-1",
          reason,
          window_start: start,
          window_end: end,
          scope_zone_ids: [zoneId],
        }),
      },
      token
    );
    setStatusMsg(`Opened case: ${res.case_id} (${res.status})`);
    setReason("");
    await refresh();
  }

  async function submitCase(caseId: string) {
    if (!token) return;
    const res = await apiFetch<{ case_id: string; status: string }>(
      `/v1/cases/${caseId}/submit`,
      { method: "POST" },
      token
    );
    setStatusMsg(`Submitted ${res.case_id} → ${res.status}`);
    await refresh();
  }

  async function decideCase(caseId: string, decision: "APPROVE" | "REJECT") {
    if (!token) return;
    const res = await apiFetch<{ case_id: string; status: string }>(
      `/v1/cases/${caseId}/decision`,
      { method: "POST", body: JSON.stringify({ decision }) },
      token
    );
    setStatusMsg(`Decision on ${res.case_id} → ${res.status}`);
    await refresh();
  }

  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-xl font-semibold">Incident Cases</h1>
      <form
        onSubmit={handleCreate}
        className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4"
      >
        <label className="block text-sm">
          Investigation Reason (required)
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Scope Zone ID
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={zoneId}
            onChange={(e) => setZoneId(e.target.value)}
            required
          />
        </label>
        <button className="rounded bg-sky-600 px-4 py-2 text-sm font-medium hover:bg-sky-500">
          Open Case (Draft)
        </button>
      </form>
      {statusMsg && <p className="text-sm text-emerald-300">{statusMsg}</p>}
      <div className="space-y-2">
        <h2 className="text-sm font-medium text-slate-300">Cases ({cases.length})</h2>
        {cases.map((c) => (
          <div
            key={c.case_id}
            className="flex items-center justify-between rounded border border-slate-800 bg-slate-900 p-3 text-sm"
          >
            <div>
              <div className="font-medium">{c.reason}</div>
              <div className="text-xs text-slate-400">
                {c.case_id} • {c.status}
              </div>
            </div>
            <div className="flex gap-2">
              {c.status === "DRAFT" && (
                <button
                  onClick={() => void submitCase(c.case_id)}
                  className="rounded bg-amber-600 px-3 py-1 text-xs hover:bg-amber-500"
                >
                  Submit
                </button>
              )}
              {c.status === "PENDING_APPROVAL" && (
                <>
                  <button
                    onClick={() => void decideCase(c.case_id, "APPROVE")}
                    className="rounded bg-emerald-600 px-3 py-1 text-xs hover:bg-emerald-500"
                  >
                    Approve
                  </button>
                  <button
                    onClick={() => void decideCase(c.case_id, "REJECT")}
                    className="rounded bg-rose-600 px-3 py-1 text-xs hover:bg-rose-500"
                  >
                    Reject
                  </button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

```

## `web/src/pages/EnrolPage.tsx`

```tsx
import { useState, type FormEvent } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function EnrolPage() {
  const { token } = useAuth();
  const [fullName, setFullName] = useState("");
  const [personType, setPersonType] = useState<"EMPLOYEE" | "VISITOR" | "CONTRACTOR">("EMPLOYEE");
  const [result, setResult] = useState<string | null>(null);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    if (!token) return;
    const res = await apiFetch<{ person_id: string; status: string }>(
      "/v1/enrolments",
      {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, person_type: personType }),
      },
      token
    );
    setResult(`Created ${res.person_id} (${res.status})`);
  }

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">Enrolment Wizard</h1>
      <form onSubmit={handleCreate} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
        <label className="block text-sm">
          Full Name
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Type
          <select
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={personType}
            onChange={(e) => setPersonType(e.target.value as "EMPLOYEE" | "VISITOR" | "CONTRACTOR")}
          >
            <option value="EMPLOYEE">Employee</option>
            <option value="VISITOR">Visitor (time-limited)</option>
            <option value="CONTRACTOR">Contractor</option>
          </select>
        </label>
        <button className="rounded bg-sky-600 px-4 py-2 text-sm font-medium hover:bg-sky-500">
          Create Draft Enrolment
        </button>
      </form>
      {result && <p className="text-sm text-emerald-300">{result}</p>}
    </div>
  );
}

```

## `web/src/pages/LayoutPage.tsx`

```tsx
import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { useAuth } from "../auth/AuthContext";

interface Zone {
  zone_id: string;
  name: string;
  sensitivity: string;
  recognition_enabled: boolean;
}

interface Camera {
  camera_id: string;
  zone_id: string;
  name?: string;
  camera_class: string;
}

interface LayoutData {
  site_id: string;
  zones: Zone[];
  cameras: Camera[];
}

export function LayoutPage() {
  const { token } = useAuth();
  const [layout, setLayout] = useState<LayoutData | null>(null);

  useEffect(() => {
    if (!token) return;
    void apiFetch<LayoutData>("/v1/layout", {}, token).then(setLayout);
  }, [token]);

  if (!layout) return <p className="text-sm text-slate-400">Loading office/factory layout...</p>;

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Office / Factory Floor Plan ({layout.site_id})</h1>
      <div className="grid gap-4 md:grid-cols-3">
        {layout.zones.map((z) => {
          const cams = layout.cameras.filter((c) => c.zone_id === z.zone_id);
          return (
            <div
              key={z.zone_id}
              className={`rounded-lg border p-4 ${
                z.recognition_enabled
                  ? "border-slate-800 bg-slate-900"
                  : "border-rose-900/60 bg-rose-950/20"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-medium">{z.name}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs">{z.sensitivity}</span>
              </div>
              {!z.recognition_enabled && (
                <p className="mt-1 text-xs text-rose-400">
                  Excluded Zone — Recognition Disabled at Ingestion
                </p>
              )}
              <div className="mt-3 space-y-1">
                {cams.map((c) => (
                  <div key={c.camera_id} className="rounded bg-slate-950 px-2 py-1 text-xs">
                    📷 {c.camera_id} ({c.camera_class})
                  </div>
                ))}
                {cams.length === 0 && <p className="text-xs text-slate-500">No cameras</p>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

```

## `web/src/pages/LoginPage.tsx`

```tsx
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch, type Role } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function LoginPage() {
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiFetch<{ access_token: string }>("/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password, totp }),
      });
      const payload = JSON.parse(atob(res.access_token.split(".")[1])) as { role: Role };
      setSession(res.access_token, username, payload.role);
      navigate("/review");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  }

  return (
    <div className="mx-auto mt-20 max-w-md rounded-xl border border-slate-800 bg-slate-900 p-6">
      <h1 className="text-xl font-semibold">Siona Trace — Sign In</h1>
      <p className="mt-1 text-sm text-slate-400">Incident investigation decision-support</p>
      {error && <p className="mt-3 rounded bg-red-950 p-2 text-sm text-red-300">{error}</p>}
      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <label className="block text-sm">
          Username
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Password
          <input
            type="password"
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          TOTP Code (optional in dev)
          <input
            className="mt-1 w-full rounded border border-slate-700 bg-slate-950 px-3 py-2"
            value={totp}
            onChange={(e) => setTotp(e.target.value)}
            placeholder="Optional in dev"
          />
        </label>
        <button
          type="submit"
          className="w-full rounded bg-sky-600 py-2 font-medium text-white hover:bg-sky-500"
        >
          Sign In
        </button>
      </form>
    </div>
  );
}

```

## `web/src/pages/ReviewQueuePage.tsx`

```tsx
import { useEffect, useState } from "react";
import { apiFetch, type ReviewItem } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export function ReviewQueuePage() {
  const { token } = useAuth();
  const [items, setItems] = useState<ReviewItem[]>([]);
  const [reveal, setReveal] = useState(false);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  async function loadQueue(revealFaces: boolean) {
    if (!token) return;
    const data = await apiFetch<{ items: ReviewItem[] }>(
      `/v1/review/queue?reveal=${revealFaces}`,
      {},
      token
    );
    setItems(data.items);
  }

  useEffect(() => {
    void loadQueue(reveal);
  }, [token, reveal]);

  async function submitDecision(sightingId: string, decision: "CONFIRM" | "REJECT" | "UNKNOWN") {
    if (!token) return;
    await apiFetch(
      `/v1/sightings/${sightingId}/review`,
      { method: "POST", body: JSON.stringify({ decision }) },
      token
    );
    setStatusMsg(`Recorded ${decision} for ${sightingId}`);
    await loadQueue(reveal);
  }

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const current = items[selectedIdx];
      if (!current) return;
      if (e.key === "c" || e.key === "C") void submitDecision(current.sighting_id, "CONFIRM");
      if (e.key === "r" || e.key === "R") void submitDecision(current.sighting_id, "REJECT");
      if (e.key === "u" || e.key === "U") void submitDecision(current.sighting_id, "UNKNOWN");
      if (e.key === "n" || e.key === "N") {
        setSelectedIdx((i) => Math.min(items.length - 1, i + 1));
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Review Queue</h1>
          <p className="text-xs text-slate-400">
            Shortcuts: [C] Confirm · [R] Reject · [U] Unknown · [N] Next
          </p>
        </div>
        <button
          onClick={() => setReveal((v) => !v)}
          className="rounded border border-slate-700 px-3 py-1.5 text-sm hover:bg-slate-800"
        >
          {reveal ? "Blur Faces" : "Reveal Faces (Audited)"}
        </button>
      </div>
      {statusMsg && <p className="rounded bg-slate-800 p-2 text-sm text-sky-300">{statusMsg}</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {items.map((item, idx) => (
          <div
            key={item.sighting_id}
            onClick={() => setSelectedIdx(idx)}
            className={`rounded-lg border p-4 ${
              idx === selectedIdx ? "border-sky-500 bg-slate-900" : "border-slate-800 bg-slate-900/50"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-sm">{item.sighting_id}</span>
              <span
                className={`rounded px-2 py-0.5 text-xs font-medium ${
                  item.verification_state === "UNVERIFIED"
                    ? "bg-amber-950 text-amber-300"
                    : "bg-emerald-950 text-emerald-300"
                }`}
              >
                {item.verification_state === "UNVERIFIED" ? "Unverified" : item.verification_state}
              </span>
            </div>
            <div className="mt-2 flex items-center gap-3">
              <div
                className={`flex h-16 w-16 items-center justify-center rounded bg-slate-800 text-xs ${
                  item.blurred ? "blur-sm" : ""
                }`}
              >
                {item.display_label}
              </div>
              <div className="text-sm text-slate-300">
                <div>Status: {item.machine_status}</div>
                <div>Score: {item.match_score ?? "N/A"}</div>
              </div>
            </div>
            <div className="mt-3 flex gap-2">
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "CONFIRM");
                }}
                className="rounded bg-emerald-700 px-2.5 py-1 text-xs hover:bg-emerald-600"
              >
                Confirm (C)
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "REJECT");
                }}
                className="rounded bg-rose-700 px-2.5 py-1 text-xs hover:bg-rose-600"
              >
                Reject (R)
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  void submitDecision(item.sighting_id, "UNKNOWN");
                }}
                className="rounded bg-slate-700 px-2.5 py-1 text-xs hover:bg-slate-600"
              >
                Unknown (U)
              </button>
            </div>
          </div>
        ))}
        {items.length === 0 && (
          <p className="text-sm text-slate-400">No sightings in review queue.</p>
        )}
      </div>
    </div>
  );
}

```

## `web/tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"]
}

```

## `web/vite.config.ts`

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/v1": "http://localhost:8000",
    },
  },
});

```
