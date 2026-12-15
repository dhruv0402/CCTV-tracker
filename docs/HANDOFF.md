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
