# Warehouse investigation workspace

This is a **local synthetic prototype**, not a customer-certified or production-ready service. The default API accepts only non-biometric camera-event metadata. The API does not connect to a recorder or ingest frames or clips, does not perform redaction, and does not expose identity or media export endpoints. The old biometric workflow is a separate, explicit development-only demo.

## Run the local demo

1. At the repository root, run `uv sync --frozen --extra dev`.
2. Start the synthetic API: `uv run python scripts/run_warehouse_demo.py`.
3. In a second terminal: `cd web && npm ci && npm run dev`. Open the printed localhost URL. Do not bind either server to a public interface.
4. Use the one-run password printed by the API. Sign in as `demo-investigator`, open a case for site `plant-1` and zone `loading-bay` using the suggested window, and submit it.
5. Log out. Sign in as `demo-approver`, approve the case, and view the camera event timeline. The events are generated metadata, not footage. The demo stores all changes in memory.

The mode is advertised in `GET /v1/health`. Signed-in clients fetch their access from `GET /v1/auth/me`; the browser keeps the short-lived token in memory. The default warehouse routes include role- and site-checked `POST /v1/camera-events` and an approved-case-only `GET /v1/cases/{case_id}/timeline`. Only a site-scoped admin can record events. The payload accepts a camera ID, site, zone, offset-aware start/end and a motion or recorder-marker type. Unknown fields are rejected. The timeline does not expose stored identities, biometric scores or media references. Both actions are audited. Never enter names or identifiers for people in a case reason.

## Local package-candidate search

The [security and investment review](WAREHOUSE_VALIDATION.md) documents an
offline scanner and optional metadata-only import. This is a candidate generator
for a fixed-camera lab, not a verified package classification or a production integration.

## Before a customer pilot

- Validate one exact recorder/firmware combination and read-only historical retrieval. Keep the recorder unchanged; use locally approved sample material first.
- Persist case state and validated evidence across restarts. Define retention and deletion, backup/restore, and an explicit incident closure workflow.
- Design redacted clip review and a verifiable export from real clip bytes before accepting footage. Use only approved licenses and verify redaction with representative test footage.
- Put the on-premises application behind HTTPS, with customer identity-provider MFA, centrally managed session revocation and rate limiting, network segmentation, and secrets management. Local MFA, lockouts and replay protection are not a distributed production authentication service.
- Test isolation, access changes, exports and recovery on a multi-user staging deployment. Obtain independent application/security testing and sign-off from the customer’s privacy and security teams. Do not enable biometrics as part of this pilot.

No stage promises an unhackable system.
