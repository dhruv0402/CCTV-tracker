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
