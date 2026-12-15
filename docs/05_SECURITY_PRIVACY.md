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
