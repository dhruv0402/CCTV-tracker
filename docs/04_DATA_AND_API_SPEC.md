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

The default warehouse profile exposes only the non-biometric routes documented in
[Warehouse investigation workspace](WAREHOUSE_PILOT.md). The table below also
describes legacy development-only routes; their presence here does not mean
they are registered in warehouse mode. Use the running OpenAPI document for the
selected profile.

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

Case access is checked server-side: case listing is limited to the caller’s assigned sites, creation requires access to the requested site, and every operation on an existing case requires both an allowed role and access to the case’s site (403 otherwise). Site access is separate from case approval and evidence scope.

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
