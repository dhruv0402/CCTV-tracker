# Tier 4 Consented Mini-Pilot Protocol

## 1. Purpose
Validate the end-to-end pipeline on **real faces, real lighting, and a real IP camera sub-stream** (not 4K phone video), produce indicative accuracy numbers, and compare candidate models on identical footage.

> **Important:** Thresholds (`t_high`, `t_low`, `margin`) are **model-specific**. Numbers from `buffalo_l` (`NOT FOR COMMERCIAL USE`) are indicative only and must be recalibrated after switching to a licence-cleared model.

## 2. Pre-Registered Success Criteria (Locked 2026-12-09 Before Recording)
*(Criteria apply to the **point estimate**; 95% person-level bootstrap CIs are reported alongside as indicative given `N=12–15` enrolled and `3–5` visitors.)*
| Metric | Target (Pilot) | Notes |
|---|---|---|
| TMR at FMR `1e-2` (Entrance) | `>= 85%` | 95% bootstrap CI resampled by person |
| TMR at FMR `1e-3` (Entrance) | `>= 75%` | Borderline at ~3,000 impostor comparisons; `1e-4` dropped |
| Unknown Rejection Rate (Visitors) | `>= 95%` | Unenrolled visitors must not match enrolled people |
| Review Burden | `<= 25%` | Share of sightings sent to human review |
| PPE (Mask/Helmet) Safe Output | `>= 95%` | Outputs `UNUSABLE_FACE` or `UNKNOWN` instead of wrong name |
| Excluded Zone | `0` frames | Zero frames processed for excluded-zone camera |

## 3. Participants & Consent (10–20 Volunteers, 18+)
- **All participants (both enrolled volunteers AND unenrolled visitors)** must be 18+, sign [CONSENT_TEMPLATE.md](file:///Users/dhruvgourisaria/MovementTrackerforCCTV/siona-trace/docs/CONSENT_TEMPLATE.md) freely with no pressure, and may withdraw at any time before deletion.
- Obtain written venue/faculty permission if recording on campus; keep uninvolved bystanders out of frame.
- Do **not** use Siona employees without a written agreement, and **never** upload any footage to online tools or AI chat services.
- **Opt-in Retention**: Volunteers may opt in to an encrypted **60-day retention window** so footage can be re-evaluated across candidate models before verified deletion (`scripts/purge_pilot_data.py`).

## 4. Enrolment & Camera Setup (Two Separate Sessions)
- **Enrolment (Session 1)**: Capture 3–5 ID-style / phone photos per enrolled volunteer (12–15 people). Leave 3–5 volunteers unenrolled as visitors.
- **Testing (Session 2, different day/lighting)**: Record compressed analytics sub-streams from at least one real IP CCTV camera (`ENTRANCE` 2.4 m, `CORRIDOR` 2.6 m, `AREA` 3.0 m, plus 1 excluded-zone camera). Log face width (px) and approach angle.

## 5. Scripted Walks (3 Repetitions Each)
1. Normal frontal walk
2. Backlit / side-angle walk
3. PPE / occlusion walk (helmet, cap, safety glasses, or mask)
4. Group / tailgating walk (2 people passing within 2 s)

Record every walk in a timestamped walk-log CSV (`volunteer_id,scenario,repetition,start_ts,end_ts`) on NTP-synced clocks and auto-label via `siona_trace.eval.walk_log`.

## 6. Honest Limits
Student/volunteer cohorts differ from factory workers (age, dust, safety gear). Report all pilot results as **indicative**, not a commercial certification.
