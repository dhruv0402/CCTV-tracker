# 08 - Simulation and Mock Data Plan (Virtual Factory)

## 1. Why

We cannot test a face-recognition investigation system on real employees without consent, and we should never commit real faces to a repo. A **virtual factory** gives us: repeatable data, an answer key (ground truth) for every movement, scripted incidents with known answers, and the ability to test the whole workflow (enrol -> sight -> review -> case -> evidence -> verdict) before any client site is involved.

## 2. What exists already (so we reuse it, not reinvent it)

NVIDIA's Isaac Sim with the Replicator character extensions generates synthetic multi-camera people-tracking data, and NVIDIA released large synthetic multi-camera datasets (warehouses, hospitals, retail) for tracking and re-identification. Those are built for tracking and ReID with no personal data, so they have no enrolled identities, face recognition, door events or investigation workflow. Our twist is the **identity layer plus the human-verdict workflow on top of a digital twin**. Use their tooling and datasets for the tracking and re-ID parts.

## 3. Four tiers (build in this order)

| Tier | What | Proves | Does NOT prove | Status |
|---|---|---|---|---|
| 1. Mock data | Layout, 60 fictional employees, shifts, ground-truth movement, door events, noisy mock "sightings", 5 scripted incidents | The whole app, API, review queue, case workflow, search, evidence, audit, retention; incident answers | Anything about real recognition accuracy | **Generated** (`sim/generate_world.py`) |
| 2. Top-down render | Time-lapse of the factory day from ground truth; later, per-camera pseudo-views with moving boxes | Topology/journey-linking logic, tracker plumbing, UI floor-plan view | Face recognition | **Time-lapse generated** (`sim/render_topdown.py`) |
| 3. 3D digital twin | Real rendered CCTV-style video per camera with animated characters having distinct synthetic faces, driven by the same ground-truth schedule | Detection, tracking, quality gate, embedding pipeline end to end, camera placement choices, load | True accuracy on real Indian factory faces (domain gap) | To build |
| 4. Consented real mini-pilot | 10-20 volunteers (e.g. classmates) with written consent, 3-4 phone/webcam cameras in a corridor | Honest first accuracy numbers on real faces and real lighting | Scale | To plan |

**Rule:** accuracy numbers from Tiers 1-3 are never reported as real-world accuracy. Only Tier 4 and real client footage produce those.

## 4. Tier 1 file reference (`sim/output/`)

| File | Use |
|---|---|
| `factory_layout.json` | Seed zones, cameras, camera_edges (topology), departments and permissions into the DB |
| `employees.csv`, `visitors.csv` | Seed persons (visitors are NOT enrolled, to test unknown handling) |
| `ground_truth_visits.csv` | The answer key: who was truly where, when; `expected_stored=False` for the excluded restroom camera |
| `door_events.jsonl` | Replay as `DoorEvent`s; tailgating shows up as missing swipes, denied attempts as DENIED |
| `mock_sightings.jsonl` | Replay as `SightingEvent`s to build and demo everything downstream of perception before real CV works |
| `sightings_truth.csv` | True identity per mock sighting; measure review-queue behaviour and candidate correctness |
| `incident_scenarios.json` | Scripted incidents with expected answers (below) |
| `topdown_timelapse.mp4` | Visual walkthrough of the day for demos |

Regenerate with different seeds for variety: `python sim/generate_world.py --seed 11 --employees 120`.

**Scripted incidents (acceptance tests)**
- **INC-001** unauthorised Stores entry by tailgating behind a legitimate swipe: the investigator workflow must surface the tailgater as a face candidate with `flag_conflict` and no matching swipe.
- **INC-002** server room, after hours: DENIED swipe then tailgate behind IT staff.
- **INC-003** a camera aimed at an excluded zone (restrooms): the system must store **zero** sightings.
- **INC-004** an unenrolled visitor tailgates into the QC lab: must appear as UNKNOWN, never as a named person.
- **INC-005** a look-alike pair among employees: must produce REVIEW candidates and wrong-candidate rows that a human rejects; never auto-confirmed.

The mock noise model (usable-face rates, score distributions, thresholds `0.62 / 0.45 / 0.08`) is a **toy**. A high-candidate precision of 1.0 in `stats.json` is a property of that toy model, not evidence about real accuracy.

## 5. How the app uses Tier 1

1. `scripts/seed_from_sim.py` loads layout, people (without images), consent records marked `SIMULATED`, zones, cameras and topology into Postgres.
2. `scripts/replay_mock.py --speed N` publishes `door_events.jsonl` and `mock_sightings.jsonl` onto the bus in timestamp order at N-times speed (also a `--instant` bulk mode), so the writer, review queue, alerts, case search and UI run exactly as in production.
3. `tests/e2e/test_incidents.py` replays the day, then drives the API as the right roles through INC-001..005 and asserts the expected answers from `incident_scenarios.json`.
4. Replays are labelled `model_version="mock-0"` and are rejected by the API when `ENV=production`.

## 6. Tier 2 next steps

Per-camera pseudo-views: project each person's top-down position into a fixed virtual camera frustum, draw boxes with track ids, burn in camera id and timestamp, write one mp4 per camera. Use it to test the tracker, journey linker (camera adjacency and gap times from `camera_edges`) and the UI's floor-plan panel. No faces are involved at this tier.

## 7. Tier 3 digital twin plan

**Goal:** realistic CCTV-style video of the same factory day, per camera, 1080p at 15 fps with synchronised timestamps.

| Option | Strengths | Limits |
|---|---|---|
| NVIDIA Isaac Sim + Omniverse Replicator (character extension) | Built for multi-camera synthetic data, ground-truth labels, domain randomisation | Needs a recent NVIDIA RTX GPU; steep setup |
| Unreal Engine + MetaHuman | Most realistic faces and animation | Heavy; MetaHuman licence terms to be checked; learning curve |
| Unity + Perception package | Good tooling for labelled synthetic data | Face realism needs extra assets |
| Blender (scripted) | Free, runs on modest hardware | Slow rendering; more manual |

**Plan**
1. Build the layout in 3D from `factory_layout.json` coordinates (mark real-world dimensions; camera mount heights 2.4-3.0 m, per-class FOVs and angles per the camera placement rules in the architecture doc).
2. Create 60 + 5 characters with **distinct synthetic faces** (generated or procedurally created identities; check each asset's licence for the intended use). Give production staff helmets and vests to test the PPE problem.
3. Drive character navigation from `ground_truth_visits.csv` so the 3D footage and the Tier 1 answer key agree by construction.
4. Render per camera with lighting variants (day, evening, backlit entrance), then export MP4s plus MOT-style ground truth (boxes, identity ids).
5. Run the real perception pipeline on the clips via `FileFrameSource` and compare to the answer key with `eval/`.

**Known limitation (state it everywhere):** synthetic faces and game-engine skin differ from real faces and real sensor noise. Use Tier 3 to validate the pipeline, placement, load and failure handling, not to claim recognition accuracy.

## 8. Tier 4 real mini-pilot (small, honest, cheap)

- 10-20 volunteers with written, specific, revocable consent; faculty/teacher approval where on campus.
- 3-4 phone or webcam cameras on a corridor and a doorway at realistic mounting heights.
- Scripted walks (normal, helmet/cap, mask, fast, groups) plus a few "visitors".
- Data stays on an authorised machine, encrypted, deleted after the study; never committed.
- Output: a small but real evaluation report (TMR at fixed FMR per camera position) to show Siona.

## 9. Definition of done for the simulation phase

- `make sim-data`, `make sim-seed`, `make sim-replay` work on a clean machine.
- E2E tests pass for INC-001..005.
- The timelapse and a recorded UI walkthrough of INC-001 are attached to the phase checkpoint.
- Docs state clearly which numbers are simulated.
