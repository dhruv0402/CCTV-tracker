"""Door-event fusion: agreement raises evidence, disagreement sets flag_conflict."""

from datetime import timedelta
from uuid import UUID

from siona_trace.core.schemas import DoorEvent, SightingEvent


def fuse_door_events(
    sighting: SightingEvent,
    door_events: list[DoorEvent],
    employee_code_to_person_id: dict[str, UUID],
    *,
    door_to_camera_ids: dict[str, set[str]] | None = None,
    window_s: float = 5.0,
) -> SightingEvent:
    """Fuse door swipe events within +/- window_s of sighting.ts_start.

    - Agreement (same person_id): adds 'door_event' to evidence.
    - Disagreement (different person_id): sets flag_conflict=True.
    """
    if sighting.person_id is None:
        return sighting

    delta = timedelta(seconds=window_s)
    evidence = list(sighting.evidence)
    flag_conflict = sighting.flag_conflict

    controlled_camera = (
        any(sighting.camera_id in cams for cams in door_to_camera_ids.values())
        if door_to_camera_ids is not None
        else False
    )
    matched_own_granted = False

    for ev in door_events:
        if ev.site_id != sighting.site_id:
            continue
        if door_to_camera_ids is not None and sighting.camera_id not in door_to_camera_ids.get(
            ev.door_id, set()
        ):
            continue
        if abs(ev.ts - sighting.ts_start) <= delta:
            swipe_pid = employee_code_to_person_id.get(ev.employee_code)
            if ev.result == "DENIED":
                flag_conflict = True
                if swipe_pid == sighting.person_id and "denied_then_entered" not in evidence:
                    evidence.append("denied_then_entered")
                continue
            if swipe_pid == sighting.person_id:
                matched_own_granted = True
                if "door_event" not in evidence:
                    evidence.append("door_event")
            elif swipe_pid is not None:
                flag_conflict = True

    if controlled_camera and not matched_own_granted:
        flag_conflict = True
        if "no_matching_swipe" not in evidence:
            evidence.append("no_matching_swipe")

    return sighting.model_copy(update={"evidence": evidence, "flag_conflict": flag_conflict})
