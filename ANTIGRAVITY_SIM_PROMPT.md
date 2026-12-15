# Antigravity prompt: Simulation Harness (Phase S)

Use after Phase 0 is approved (the schema must exist). It can run alongside Phases 1-3 and makes every later phase testable.

---

You are extending **Siona Trace**. Read `AGENTS.md` and `docs/08_SIMULATION_AND_MOCK_DATA.md` first, then the files in `sim/` (`generate_world.py`, `render_topdown.py`, `output/`). All data in the simulation is fictional. The hard rules in `AGENTS.md` still apply; in particular, mock output must never be mistaken for real recognition output.

## Goal
Build a simulation harness so the whole product can be developed, demonstrated and regression-tested with no real faces and no real CCTV.

## Tasks
1. **Seeding:** `scripts/seed_from_sim.py` loads `factory_layout.json`, `employees.csv` and `visitors.csv` into the database (sites, zones, cameras, camera_edges, departments, zone_permissions, persons). Use the ids in the files. Create consent records with `notice_version="SIMULATED"` and no face templates. Visitors are not enrolled.
2. **Replay:** `scripts/replay_mock.py` publishes `door_events.jsonl` and `mock_sightings.jsonl` to the NATS subjects in `docs/02_TRD.md` in timestamp order, with `--speed N` (simulated time faster than real) and `--instant` (bulk load). Sightings flow through the normal writer, review queue, alerts and case search. Thumbnails/clips are placeholders: generate simple placeholder images and short clips so the UI has something to show.
3. **Safety guard:** replayed records carry `model_version="mock-0"`. The API and UI must display a visible "SIMULATED DATA" banner when mock records exist, and the replay script must refuse to run when `ENV=production`.
4. **Incident E2E tests:** `tests/e2e/test_incidents.py` replays a day, then drives the API as the correct roles through `INC-001` to `INC-005` from `sim/output/incident_scenarios.json` and asserts the expected answers (tailgater surfaced with `flag_conflict`; visitor shown as UNKNOWN; excluded-zone camera has zero stored sightings; look-alike pair never auto-verified; separation of duties and case scoping enforced).
5. **Make targets:** `make sim-data` (generate with seed), `make sim-seed`, `make sim-replay`, `make sim-video` (topdown timelapse), `make sim-e2e`.
6. **Per-camera pseudo-views (Tier 2):** extend `sim/` with `render_cameras.py` that projects ground-truth positions into a fixed virtual frustum per camera and writes one mp4 per camera with boxes, track ids, camera id and burned-in timestamp. Use these as inputs for `FileFrameSource` tests of the tracker and journey linker. No face rendering at this tier.
7. **Docs:** update `docs/08` with how to run everything and the real run times you measured.

## Constraints
- Generator and renderers stay deterministic for a given seed.
- Do not report any accuracy figure from simulated data as real-world accuracy. Evaluation reports must label data source as `SIMULATED`.
- No real faces or real people's data anywhere.
- Follow the checkpoint rule: produce a plan artifact first, wait for my approval, then build; at the end show test results and a recording of INC-001 being investigated in the UI.

Start by confirming you read the docs and the `sim/` folder, list questions, then produce the plan artifact.
