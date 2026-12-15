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
