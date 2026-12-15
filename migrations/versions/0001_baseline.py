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
