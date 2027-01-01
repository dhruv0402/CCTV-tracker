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

## Warehouse mode (default)

See the [warehouse pilot guide](docs/WAREHOUSE_PILOT.md) for the local,
non-biometric incident workspace. The quickstart below is for the legacy
biometric demo only. Do not use either demo with real footage.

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
CAMERA_MODE=biometric_demo SIONA_DEMO_SEED=1 .venv/bin/uvicorn siona_trace.api.app:create_app --factory --host 127.0.0.1 --port 8000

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
