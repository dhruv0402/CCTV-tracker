"""Unit tests for Phase 5: JourneyLinker, AlertService, CameraHealth, EvalReport."""

from datetime import timedelta
from uuid import uuid4

from siona_trace.core.schemas import SightingEvent
from siona_trace.core.time import now_utc
from siona_trace.eval.report import generate_eval_report
from siona_trace.identity.journey_linker import CameraEdge, JourneyLinker
from siona_trace.services.alerts import AlertService
from siona_trace.services.health import CameraHealth


def test_journey_linker_face_and_inferred() -> None:
    now = now_utc()
    pid = uuid4()
    s1 = SightingEvent(
        sighting_id="s_1",
        site_id="plant-1",
        camera_id="cam-01",
        zone_id="z-1",
        track_id="t_1",
        ts_start=now,
        ts_end=now,
        person_id=pid,
        machine_status="HIGH_CANDIDATE",
        match_score=0.88,
        model_version="face-dev-0",
        settings_version=1,
    )
    s2 = s1.model_copy(
        update={
            "sighting_id": "s_2",
            "camera_id": "cam-02",
            "ts_start": now + timedelta(seconds=10),
            "ts_end": now + timedelta(seconds=12),
        }
    )
    s3 = s1.model_copy(
        update={
            "sighting_id": "s_3",
            "camera_id": "cam-03",
            "person_id": None,
            "machine_status": "UNKNOWN",
            "match_score": None,
            "ts_start": now + timedelta(seconds=20),
            "ts_end": now + timedelta(seconds=22),
        }
    )

    edges = [
        CameraEdge("cam-01", "cam-02", 2.0, 30.0),
        CameraEdge("cam-02", "cam-03", 2.0, 30.0),
    ]
    links = JourneyLinker().link([s1, s2, s3], edges)
    assert len(links) == 2
    assert links[0].link_basis == "face"
    assert links[1].link_basis == "inferred"


def test_restricted_zone_alert_candidate_wording() -> None:
    pid = uuid4()
    svc = AlertService(restricted_zones={"z-vault"}, zone_permissions={"z-vault": set()})
    now = now_utc()
    s = SightingEvent(
        sighting_id="s_1",
        site_id="plant-1",
        camera_id="cam-09",
        zone_id="z-vault",
        track_id="t_1",
        ts_start=now,
        ts_end=now,
        person_id=pid,
        machine_status="HIGH_CANDIDATE",
        match_score=0.82,
        model_version="face-dev-0",
        settings_version=1,
    )
    alert = svc.evaluate(s)
    assert alert is not None
    assert "Candidate" in alert.message
    assert "violation" not in alert.message.lower()
    assert "confirmed" not in alert.message.lower()
    # Duplicate evaluation for same (track_id, zone_id) is deduplicated
    assert svc.evaluate(s) is None


def test_camera_health_and_eval_report() -> None:
    h_ok = CameraHealth(
        "cam-01",
        fps=5.0,
        lag_s=0.2,
        drops=0,
        clock_skew_s=0.1,
        total_tracklets=10,
        usable_tracklets=8,
    )
    assert h_ok.status == "OK"
    assert h_ok.readiness_score == 0.8

    h_skew = CameraHealth(
        "cam-02",
        fps=5.0,
        lag_s=0.2,
        drops=0,
        clock_skew_s=12.0,
        total_tracklets=10,
        usable_tracklets=8,
    )
    assert h_skew.status == "CLOCK_SUSPECT"

    rep = generate_eval_report(
        data_source="SIMULATED",
        model_name="buffalo_l",
        model_licence="NOT FOR COMMERCIAL USE",
        genuine_by_person={"p1": [0.75, 0.85], "p2": [0.80, 0.90]},
        impostor_scores=[0.1, 0.2, 0.3],
        unknown_rejected=9,
        unknown_total=10,
        review_count=2,
        total_sightings=10,
        high_correct=7,
        high_total=8,
        usable_faces=9,
        total_faces=10,
        ppe_safe=3,
        ppe_total=3,
        face_links_correct=8,
        face_links_total=10,
        inferred_links_correct=6,
        inferred_links_total=10,
    )
    assert rep.data_source == "SIMULATED"
    assert rep.thresholds_model_specific is True
    assert "FMR=1e-02" in rep.tmr_at_fmr
    assert "FMR=1e-04" not in rep.tmr_at_fmr
    assert rep.unknown_rejection_rate == 0.9


def test_split_calibrate_and_walk_log() -> None:
    from siona_trace.core.schemas import Tracklet
    from siona_trace.eval.calibrate import split_calibrate_and_eval
    from siona_trace.eval.walk_log import WalkLogEntry, label_tracklets_from_walk_log

    cal, eval_fmr, eval_tmr = split_calibrate_and_eval(
        [0.7, 0.8, 0.9], [0.1, 0.2, 0.3], [0.75, 0.85], [0.15, 0.25], target_fmr=1e-2
    )
    assert cal.thresholds.t_high > 0
    assert 0.0 <= eval_fmr <= 1.0 and 0.0 <= eval_tmr <= 1.0

    now = now_utc()
    trk = Tracklet(track_id="t_1", camera_id="cam-01", ts_start=now, ts_end=now)
    entries = [
        WalkLogEntry(
            volunteer_id="V-01",
            scenario="frontal",
            repetition=1,
            start_ts=now - timedelta(seconds=5),
            end_ts=now + timedelta(seconds=5),
        )
    ]
    labelled = label_tracklets_from_walk_log([trk], entries)
    assert labelled[0].volunteer_id == "V-01"


def test_purge_pilot_directory_removes_all_artifacts_and_logs_no_pii(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from scripts.purge_pilot_data import purge_pilot_directory

    pilot = tmp_path / "pilot"
    for sub in ("clips", "crops", "embeddings", "caches", "logs", "tmp"):
        d = pilot / sub
        d.mkdir(parents=True)
        (d / "sample.bin").write_bytes(b"fake-data")

    log_file = tmp_path / "deletion_log.jsonl"
    receipt = purge_pilot_directory(pilot, log_file)
    assert receipt["files_deleted"] == 6
    assert receipt["verified_absent"] is True
    assert not pilot.exists()
    log_text = log_file.read_text(encoding="utf-8")
    assert "volunteer" not in log_text.lower()
    assert "embedding" not in log_text.lower()
