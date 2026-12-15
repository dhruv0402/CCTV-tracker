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
