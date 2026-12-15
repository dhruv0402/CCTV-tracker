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
