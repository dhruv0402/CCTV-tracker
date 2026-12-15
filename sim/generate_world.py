#!/usr/bin/env python3
"""
Siona Trace - mock factory world generator (Tier 1: structured mock data).

Generates, from a seed, a fully FICTIONAL factory day:
  factory_layout.json        zones, cameras, topology, departments, permissions
  employees.csv              enrolled fictional employees (no real people)
  visitors.csv               unenrolled fictional visitors
  ground_truth_visits.csv    who was truly in which zone and when (the answer key)
  door_events.jsonl          card-reader events (with tailgating gaps)
  mock_sightings.jsonl       what a recognition pipeline WOULD emit (noisy, in the SightingEvent schema)
  sightings_truth.csv        true identity behind every mock sighting
  incident_scenarios.json    scripted incidents with expected answers for tests
  stats.json                 summary numbers

Usage:  python sim/generate_world.py --seed 7 --employees 60 --date 2026-12-07 --out sim/output
Only the Python standard library is required.
"""

import argparse, csv, json, random, uuid
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
NS = uuid.UUID("6f1c2a52-8c1e-4d58-9a3b-2f7d9e5b1a10")
SITE = "plant-1"

ZONES = [  # id, name, sensitivity, recognition_enabled
    ("Z-GATE", "Main Gate", "GENERAL", True),
    ("Z-RECEP", "Reception", "GENERAL", True),
    ("Z-CORR1", "Main Corridor", "GENERAL", True),
    ("Z-ADMIN", "Admin Office", "GENERAL", True),
    ("Z-CANTEEN", "Canteen", "GENERAL", True),
    ("Z-ASM-A", "Assembly Line A", "GENERAL", True),
    ("Z-ASM-B", "Assembly Line B", "GENERAL", True),
    ("Z-DOCK", "Loading Dock", "GENERAL", True),
    ("Z-QC", "QC Lab", "RESTRICTED", True),
    ("Z-STORES", "Stores", "RESTRICTED", True),
    ("Z-SERVER", "Server Room", "CRITICAL", True),
    ("Z-REST", "Restrooms", "GENERAL", False),
]
CAMERAS = [  # id, zone, class
    ("CAM-01", "Z-GATE", "ENTRANCE"),
    ("CAM-02", "Z-RECEP", "ENTRANCE"),
    ("CAM-03", "Z-CORR1", "CORRIDOR"),
    ("CAM-04", "Z-ADMIN", "ENTRANCE"),
    ("CAM-05", "Z-CANTEEN", "AREA"),
    ("CAM-06", "Z-ASM-A", "AREA"),
    ("CAM-07", "Z-ASM-B", "AREA"),
    ("CAM-08", "Z-QC", "ENTRANCE"),
    ("CAM-09", "Z-STORES", "ENTRANCE"),
    ("CAM-10", "Z-SERVER", "ENTRANCE"),
    ("CAM-11", "Z-DOCK", "AREA"),
    (
        "CAM-12",
        "Z-REST",
        "CORRIDOR",
    ),  # deliberately misconfigured: must NEVER yield stored sightings
]
ADJ = {  # zone pair -> (min, max) walking seconds
    ("Z-GATE", "Z-RECEP"): (20, 40),
    ("Z-RECEP", "Z-CORR1"): (10, 25),
    ("Z-CORR1", "Z-ADMIN"): (10, 25),
    ("Z-CORR1", "Z-CANTEEN"): (30, 60),
    ("Z-CORR1", "Z-ASM-A"): (20, 40),
    ("Z-CORR1", "Z-ASM-B"): (25, 45),
    ("Z-CORR1", "Z-QC"): (15, 30),
    ("Z-CORR1", "Z-STORES"): (15, 30),
    ("Z-CORR1", "Z-SERVER"): (20, 40),
    ("Z-CORR1", "Z-DOCK"): (40, 80),
    ("Z-CORR1", "Z-REST"): (15, 30),
    ("Z-ASM-A", "Z-ASM-B"): (15, 30),
    ("Z-ASM-B", "Z-DOCK"): (20, 40),
    ("Z-STORES", "Z-DOCK"): (15, 30),
}
ADJ = {frozenset(k): v for k, v in ADJ.items()}
NEIGH = {}
for pair in ADJ:
    a, b = tuple(pair)
    NEIGH.setdefault(a, []).append(b)
    NEIGH.setdefault(b, []).append(a)
DOOR_ZONES = {"Z-GATE", "Z-ADMIN", "Z-QC", "Z-STORES", "Z-SERVER"}
ZONE_CAM = {z: (c, k) for c, z, k in CAMERAS if z != "Z-REST"}
ZONE_INFO = {z[0]: z for z in ZONES}
GENERAL = {z[0] for z in ZONES if z[2] == "GENERAL"}

DEPTS = {  # name: (count, home zones, extra allowed restricted zones, designation)
    "Production": (24, ["Z-ASM-A", "Z-ASM-B"], set(), "Operator"),
    "Quality": (8, ["Z-QC"], {"Z-QC"}, "QC Inspector"),
    "Stores": (6, ["Z-STORES"], {"Z-STORES"}, "Store Keeper"),
    "Logistics": (8, ["Z-DOCK"], {"Z-STORES"}, "Logistics Associate"),
    "IT": (5, ["Z-ADMIN"], {"Z-SERVER"}, "IT Engineer"),
    "Admin": (5, ["Z-ADMIN"], set(), "Executive"),
    "Security": (4, ["Z-RECEP"], {"Z-QC", "Z-STORES", "Z-SERVER"}, "Security Officer"),
}
SHIFTS = {"GENERAL": (9, 18, 13), "A": (6, 14, 10), "B": (14, 22, 18)}  # start, end, lunch hour
FIRST = "Aarav Vivaan Aditya Arjun Rohan Sneha Priya Ananya Isha Kavya Rahul Amit Neha Pooja Sourav Debasish Riya Tanmay Subhajit Ishita Meera Karan Nikhil Sanjana Rajat Mitali Arnab Swati Pranav Tanvi".split()
LAST = "Sharma Das Banerjee Ghosh Mukherjee Patel Iyer Reddy Singh Chatterjee Nair Gupta Sen Roy Mehta Bose Kumar Joshi Dutta Verma".split()

NOISE = {  # per camera class: p_usable, genuine mean/sd, face quality mean, wrong-candidate prob
    "ENTRANCE": dict(pu=0.92, mu=0.68, sd=0.07, q=0.80, pw=0.005),
    "CORRIDOR": dict(pu=0.70, mu=0.56, sd=0.09, q=0.62, pw=0.02),
    "AREA": dict(pu=0.50, mu=0.50, sd=0.10, q=0.50, pw=0.04),
}
T_HIGH, T_LOW, MARGIN = 0.62, 0.45, 0.08  # PLACEHOLDERS - real values come from calibration
HELMET_ZONES = {"Z-ASM-A", "Z-ASM-B", "Z-DOCK"}


def bfs(a, b):
    prev, q = {a: None}, deque([a])
    while q:
        u = q.popleft()
        if u == b:
            break
        for v in NEIGH[u]:
            if v not in prev:
                prev[v] = u
                q.append(v)
    path, u = [], b
    while u is not None:
        path.append(u)
        u = prev[u]
    return path[::-1]


class Walker:
    def __init__(self, rng):
        self.rng, self.visits, self.cur, self.t = rng, [], None, None

    def appear(self, zone, t):
        self.t, self.cur = t, {"zone": zone, "enter": t, "tag": None}

    def stay(self, secs):
        self.t += timedelta(seconds=secs)

    def wait_until(self, t):
        if self.t < t:
            self.t = t

    def goto(self, zone, arrive_at=None, tag=None):
        if self.cur["zone"] == zone:
            return
        path = bfs(self.cur["zone"], zone)
        hops = []
        for u, v in zip(path, path[1:]):
            lo, hi = ADJ[frozenset((u, v))]
            hops.append(
                (v, self.rng.uniform(lo, hi), self.rng.uniform(5, 15) if v != zone else 0.0)
            )
        if arrive_at is not None:
            depart = arrive_at - timedelta(seconds=sum(h + d for _, h, d in hops))
            self.wait_until(depart)
        for v, h, d in hops:
            self.cur["leave"] = self.t
            self.visits.append(self.cur)
            self.t += timedelta(seconds=h)
            self.cur = {"zone": v, "enter": self.t, "tag": None}
            self.t += timedelta(seconds=d)
        if tag:
            self.cur["tag"] = tag

    def finish(self):
        self.cur["leave"] = self.t
        self.visits.append(self.cur)
        return self.visits


def build_people(rng, n):
    scale = n / 60.0
    names, people, idx = set(), [], 0
    for dept, (cnt, home, extra, desig) in DEPTS.items():
        for i in range(max(1, round(cnt * scale))):
            while True:
                nm = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
                if nm not in names:
                    names.add(nm)
                    break
            if dept == "Production":
                shift = ["GENERAL", "A", "B"][i % 3]
            elif dept in ("Stores", "Logistics"):
                shift = "GENERAL" if i % 2 == 0 else "B"
            elif dept == "IT":
                shift = "B" if i == 4 or (i == 1 and n < 40) else "GENERAL"
            elif dept == "Security":
                shift = ["A", "B", "A", "B"][i % 4]
            elif dept == "Quality":
                shift = "B" if i == 7 or (i == 1 and n < 40) else "GENERAL"
            else:
                shift = "GENERAL"
            code = f"E-{1001 + idx}"
            idx += 1
            people.append(
                dict(
                    code=code,
                    name=nm,
                    dept=dept,
                    desig=desig,
                    shift=shift,
                    home=home,
                    allowed=GENERAL | extra,
                    enrolled=True,
                    person_id=str(uuid.uuid5(NS, code)),
                )
            )
    return people


def pick(people, dept, shift, skip=()):
    for p in people:
        if p["dept"] == dept and p["shift"] == shift and p["code"] not in skip:
            return p
    raise SystemExit(f"need a {dept} on shift {shift}; raise --employees")


def at(day, hh, mm=0, ss=0):
    return day.replace(hour=hh, minute=mm, second=ss, microsecond=0)


def random_excursions(rng, p):
    d, ex = p["dept"], []
    ex += [("Z-REST", 240)] * rng.choice([1, 1, 2])
    if rng.random() < 0.12 and d != "Admin":
        ex.append(("Z-ADMIN", 180))
    if d == "Production" and rng.random() < 0.15:
        ex.append(("Z-DOCK", 300))
    if d == "Stores":
        ex += [("Z-STORES", 600)] * 0 + [("Z-DOCK", 400)] * rng.choice([1, 2])
    if d == "Logistics":
        ex += [("Z-STORES", 500)] * rng.choice([1, 2, 3])
    if d == "IT":
        ex += [("Z-SERVER", 900)] * rng.choice([1, 2])
    if d == "Security":
        ex += [
            (
                rng.choice(
                    ["Z-ASM-A", "Z-ASM-B", "Z-STORES", "Z-SERVER", "Z-QC", "Z-DOCK", "Z-CANTEEN"]
                ),
                240,
            )
            for _ in range(5)
        ]
    return ex


def simulate_person(rng, p, day, scripted):
    s, e, lunch = SHIFTS[p["shift"]]
    arrival = at(day, s) - timedelta(minutes=min(30, max(0, rng.gauss(10, 6))))
    end = at(day, e) + timedelta(minutes=min(25, max(0, rng.gauss(5, 5))))
    w = Walker(rng)
    w.appear("Z-GATE", arrival)
    w.stay(15)
    w.goto("Z-RECEP")
    w.stay(30)
    home = rng.choice(p["home"])
    w.goto(home)
    lunch_t = at(day, lunch, rng.randint(0, 20))
    rand = random_excursions(rng, p)
    rng.shuffle(rand)

    def block(t_end, lo):
        evs = [(sc["at"], sc["zone"], sc["dwell"], sc) for sc in scripted if lo <= sc["at"] < t_end]
        k = max(1, len(rand) // 2)
        mine, rest = rand[:k], rand[k:]
        rand[:] = rest
        for z, dw in mine:
            evs.append(
                (
                    lo
                    + timedelta(
                        seconds=rng.uniform(900, max(1000, (t_end - lo).total_seconds() - 900))
                    ),
                    z,
                    dw,
                    None,
                )
            )
        for when, z, dw, sc in sorted(evs, key=lambda x: x[0]):
            if sc is None and (when > t_end - timedelta(minutes=10)):
                continue
            if sc:
                w.goto(z, arrive_at=when, tag=sc.get("tag"))
            else:
                w.wait_until(when - timedelta(seconds=60))
                w.goto(z)
            w.stay(dw + rng.uniform(-30, 30))
            w.goto(home if home != z else z)
        w.wait_until(t_end)

    block(lunch_t, w.t)
    w.goto("Z-CANTEEN")
    w.stay(rng.uniform(25, 40) * 60)
    w.goto(home)
    block(end - timedelta(minutes=10), w.t)
    w.goto("Z-GATE")
    w.stay(10)
    return w.finish()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--employees", type=int, default=60)
    ap.add_argument("--date", default="2026-12-07")
    ap.add_argument("--out", default="sim/output")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    day = datetime.fromisoformat(a.date).replace(tzinfo=IST)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    people = build_people(rng, a.employees)
    by_code = {p["code"]: p for p in people}

    # ---- scripted incidents -------------------------------------------------
    scripted = {p["code"]: [] for p in people}
    logi_b = pick(people, "Logistics", "B")
    prod_b = pick(people, "Production", "B")
    it_b = pick(people, "IT", "B")
    qc_b = pick(people, "Quality", "B")
    qc_gen = pick(people, "Quality", "GENERAL")
    t1 = at(day, 14, 17, 50)
    scripted[logi_b["code"]].append(dict(at=t1, zone="Z-STORES", dwell=720))
    scripted[prod_b["code"]].append(
        dict(at=t1 + timedelta(seconds=6), zone="Z-STORES", dwell=540, tag="tailgate")
    )
    t2 = at(day, 20, 40, 5)
    scripted[it_b["code"]].append(dict(at=t2, zone="Z-SERVER", dwell=1500))
    scripted[qc_b["code"]].append(
        dict(at=t2 + timedelta(seconds=6), zone="Z-SERVER", dwell=420, tag="denied_then_tailgate")
    )
    t4 = at(day, 11, 4, 55)
    scripted[qc_gen["code"]].append(dict(at=t4, zone="Z-QC", dwell=480))

    visits = []  # dicts with person code
    for p in people:
        for v in simulate_person(rng, p, day, scripted[p["code"]]):
            visits.append({**v, "code": p["code"]})

    visitors = []
    for i in range(1, 6):
        code = f"V-{i:03d}"
        visitors.append(
            dict(
                code=code,
                name=f"Visitor {i}",
                dept="Visitor",
                desig="Visitor",
                shift="-",
                home=["Z-RECEP"],
                allowed=set(),
                enrolled=False,
                person_id=str(uuid.uuid5(NS, code)),
            )
        )
    for i, vis in enumerate(visitors):
        w = Walker(rng)
        start = at(day, 10, 30) + timedelta(minutes=35 * i)
        w.appear("Z-GATE", start)
        w.stay(20)
        w.goto("Z-RECEP")
        w.stay(600)
        if i == 0:  # INC-004: visitor tailgates into the QC lab
            w.goto("Z-QC", arrive_at=t4 + timedelta(seconds=5), tag="tailgate")
            w.stay(360)
            w.goto("Z-RECEP")
            w.stay(300)
        else:
            w.goto("Z-CORR1")
            w.stay(120)
            w.goto("Z-CANTEEN")
            w.stay(900)
            w.goto("Z-RECEP")
            w.stay(200)
        w.goto("Z-GATE")
        w.stay(10)
        for v in w.finish():
            visits.append({**v, "code": vis["code"]})
    everyone = {**by_code, **{v["code"]: v for v in visitors}}
    visits.sort(key=lambda v: v["enter"])

    # ---- door events --------------------------------------------------------
    doors = []
    first_gate, last_gate = {}, {}
    for v in visits:
        if v["zone"] == "Z-GATE":
            first_gate.setdefault(v["code"], v)
            last_gate[v["code"]] = v
    for v in visits:
        c = v["code"]
        if c.startswith("V-") or v["zone"] not in DOOR_ZONES:
            continue
        tag, did = v.get("tag"), f"door-{v['zone']}"
        if v["zone"] == "Z-GATE":
            if v is first_gate[c]:
                doors.append((v["enter"] - timedelta(seconds=0.5), did, c, "GRANTED", "IN"))
            if v is last_gate[c]:
                doors.append((v["leave"] - timedelta(seconds=1), did, c, "GRANTED", "OUT"))
            continue
        if tag == "tailgate":
            continue
        if tag == "denied_then_tailgate":
            doors.append((v["enter"] - timedelta(seconds=25), did, c, "DENIED", "IN"))
            continue
        doors.append((v["enter"] - timedelta(seconds=1.5), did, c, "GRANTED", "IN"))
    doors.sort(key=lambda d: d[0])

    # ---- mock perception output --------------------------------------------
    lookalike = [p["code"] for p in people if p["dept"] == "Production"][:2]
    enrolled_codes = [p["code"] for p in people]
    cam_class = {c: k for c, z, k in CAMERAS}
    sightings, truth, sid = [], [], 0
    for v in visits:
        zone = v["zone"]
        if zone not in ZONE_CAM or not ZONE_INFO[zone][3]:
            continue  # excluded zone / no camera: nothing may be stored
        cam, klass = ZONE_CAM[zone]
        nz = NOISE[klass]
        t, end_t = v["enter"] + timedelta(seconds=0.5), v["leave"] - timedelta(seconds=0.5)
        while t < end_t:
            t_end = min(end_t, t + timedelta(seconds=300))
            if (t_end - t).total_seconds() < 1.5:
                break
            sid += 1
            code = v["code"]
            enrolled = everyone[code]["enrolled"]
            pu = nz["pu"] * (0.7 if zone in HELMET_ZONES else 1.0)
            rec = dict(
                sighting_id=f"s_{sid:07d}",
                site_id=SITE,
                camera_id=cam,
                zone_id=zone,
                track_id=f"t_{sid:07d}",
                ts_start=t.isoformat(),
                ts_end=t_end.isoformat(),
                person_id=None,
                machine_status="UNUSABLE_FACE",
                match_score=None,
                runner_up_score=None,
                face_quality=None,
                evidence=[],
                flag_conflict=False,
                verification_state="UNVERIFIED",
                thumbnail_ref=f"mock://thumbs/s_{sid:07d}.jpg",
                clip_ref=f"mock://clips/s_{sid:07d}.mp4",
                model_version="mock-0",
                settings_version=1,
            )
            cand = None
            if rng.random() < pu:
                q = min(0.99, max(0.05, rng.gauss(nz["q"], 0.1)))
                if enrolled:
                    best, run, cand = (
                        min(0.99, max(0.05, rng.gauss(nz["mu"], nz["sd"]))),
                        None,
                        code,
                    )
                    run = min(best - 0.01, max(0.05, rng.gauss(0.33, 0.07)))
                    if code in lookalike and rng.random() < 0.25:
                        cand_alt = lookalike[1] if code == lookalike[0] else lookalike[0]
                        run = best - rng.uniform(0.0, 0.05)
                        if rng.random() < 0.4:
                            cand, best, run = cand_alt, run + 0.01, best
                    elif rng.random() < nz["pw"]:
                        cand = rng.choice([c for c in enrolled_codes if c != code])
                        best, run = max(0.5, rng.gauss(0.52, 0.05)), best
                else:
                    best = min(0.99, max(0.05, rng.gauss(0.30, 0.07)))
                    run = best - 0.05
                    if rng.random() < 0.05:
                        cand, best = rng.choice(enrolled_codes), max(0.46, rng.gauss(0.50, 0.03))
                if best >= T_HIGH and (best - run) >= MARGIN and cand:
                    st = "HIGH_CANDIDATE"
                elif best >= T_LOW and cand:
                    st = "REVIEW_CANDIDATE"
                else:
                    st, cand = "UNKNOWN", None
                rec.update(
                    machine_status=st,
                    match_score=round(best, 3),
                    runner_up_score=round(max(run, 0), 3),
                    face_quality=round(q, 3),
                    person_id=everyone[cand]["person_id"] if cand else None,
                    evidence=["face"] if cand else [],
                )
            sightings.append(rec)
            truth.append((rec["sighting_id"], code, cand))
            t = t_end
    # door fusion
    for r in sightings:
        if r["zone_id"] not in DOOR_ZONES:
            continue
        ts = datetime.fromisoformat(r["ts_start"])
        near = [
            d
            for d in doors
            if d[1] == f"door-{r['zone_id']}" and abs((d[0] - ts).total_seconds()) <= 5
        ]
        if near and r["person_id"]:
            if any(str(uuid.uuid5(NS, d[2])) == r["person_id"] for d in near):
                r["evidence"].append("door_event")
            else:
                r["flag_conflict"] = True
    sightings.sort(key=lambda r: r["ts_start"])

    # ---- write files -------------------------------------------------------
    layout = dict(
        site=dict(site_id=SITE, name="Mock Plant 1", timezone="Asia/Kolkata"),
        zones=[
            dict(zone_id=z, name=n, sensitivity=s, recognition_enabled=r) for z, n, s, r in ZONES
        ],
        cameras=[
            dict(camera_id=c, zone_id=z, camera_class=k, door_controlled=z in DOOR_ZONES)
            for c, z, k in CAMERAS
        ],
        camera_edges=[
            dict(from_camera=ZONE_CAM[x][0], to_camera=ZONE_CAM[y][0], min_gap_s=lo, max_gap_s=hi)
            for pair, (lo, hi) in ADJ.items()
            for x, y in [tuple(pair)]
            if x in ZONE_CAM and y in ZONE_CAM
        ],
        departments={
            d: dict(home_zones=h, allowed_restricted_zones=sorted(e))
            for d, (_, h, e, _) in DEPTS.items()
        },
        thresholds_placeholder=dict(t_high=T_HIGH, t_low=T_LOW, margin=MARGIN),
    )
    (out / "factory_layout.json").write_text(json.dumps(layout, indent=2))
    for name, rows in (("employees.csv", people), ("visitors.csv", visitors)):
        with open(out / name, "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(
                [
                    "person_id",
                    "employee_code",
                    "full_name",
                    "department",
                    "designation",
                    "shift",
                    "enrolled",
                ]
            )
            for p in rows:
                wr.writerow(
                    [
                        p["person_id"],
                        p["code"],
                        p["name"],
                        p["dept"],
                        p["desig"],
                        p["shift"],
                        p["enrolled"],
                    ]
                )
    with open(out / "ground_truth_visits.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(
            ["person_ref", "zone_id", "camera_id", "ts_enter", "ts_leave", "tag", "expected_stored"]
        )
        for v in visits:
            cam = next((c for c, z, _ in CAMERAS if z == v["zone"]), "")
            wr.writerow(
                [
                    v["code"],
                    v["zone"],
                    cam,
                    v["enter"].isoformat(),
                    v["leave"].isoformat(),
                    v.get("tag") or "",
                    v["zone"] in ZONE_CAM and ZONE_INFO[v["zone"]][3],
                ]
            )
    with open(out / "door_events.jsonl", "w") as f:
        for ts, did, c, res, dr in doors:
            f.write(
                json.dumps(
                    dict(
                        door_id=did,
                        site_id=SITE,
                        employee_code=c,
                        ts=ts.isoformat(),
                        result=res,
                        direction=dr,
                    )
                )
                + "\n"
            )
    with open(out / "mock_sightings.jsonl", "w") as f:
        for r in sightings:
            f.write(json.dumps(r) + "\n")
    with open(out / "sightings_truth.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["sighting_id", "true_person_ref", "candidate_person_ref", "candidate_correct"])
        for s_, tr, cd in truth:
            wr.writerow([s_, tr, cd or "", "" if cd is None else str(cd == tr)])

    def entered(zone, lo, hi, tag=None):
        return sorted(
            {
                v["code"]
                for v in visits
                if v["zone"] == zone
                and lo <= v["enter"] <= hi
                and (tag is None or v.get("tag") == tag)
            }
        )

    scen = [
        dict(
            id="INC-001",
            title="Unauthorised entry to Stores by tailgating",
            zone="Z-STORES",
            window=[at(day, 14, 0).isoformat(), at(day, 14, 35).isoformat()],
            expected_tailgaters=entered("Z-STORES", at(day, 14, 0), at(day, 14, 35), "tailgate"),
            legit_swipe_in_window=[
                d[2]
                for d in doors
                if d[1] == "door-Z-STORES"
                and at(day, 14, 0) <= d[0] <= at(day, 14, 35)
                and d[3] == "GRANTED"
            ],
            note="Pipeline should show a face-candidate with flag_conflict (no matching swipe); investigator verifies.",
        ),
        dict(
            id="INC-002",
            title="Server room: denied swipe then tailgate, after hours",
            zone="Z-SERVER",
            window=[at(day, 20, 30).isoformat(), at(day, 21, 10).isoformat()],
            expected_tailgaters=entered(
                "Z-SERVER", at(day, 20, 30), at(day, 21, 10), "denied_then_tailgate"
            ),
            denied_events=[d[2] for d in doors if d[1] == "door-Z-SERVER" and d[3] == "DENIED"],
        ),
        dict(
            id="INC-003",
            title="Excluded-zone camera must store nothing",
            camera_id="CAM-12",
            zone="Z-REST",
            expected_stored_sightings=0,
        ),
        dict(
            id="INC-004",
            title="Unenrolled visitor in QC lab",
            zone="Z-QC",
            window=[at(day, 11, 0).isoformat(), at(day, 11, 20).isoformat()],
            expected_unknown_persons=entered("Z-QC", at(day, 11, 0), at(day, 11, 20), "tailgate"),
        ),
        dict(
            id="INC-005",
            title="Look-alike pair should land in review, not auto-high",
            lookalike_pair=lookalike,
            note="Expect REVIEW_CANDIDATE and wrong-candidate rows between these two; check sightings_truth.csv.",
        ),
    ]
    (out / "incident_scenarios.json").write_text(json.dumps(scen, indent=2))

    stats = {}
    for r, (sid_, tr, cd) in zip(sorted(sightings, key=lambda x: x["sighting_id"]), sorted(truth)):
        k = f"{cam_class[r['camera_id']]}:{r['machine_status']}"
        stats[k] = stats.get(k, 0) + 1
    hi = [
        (tr, cd)
        for (s_, tr, cd), r in zip(sorted(truth), sorted(sightings, key=lambda x: x["sighting_id"]))
        if r["machine_status"] == "HIGH_CANDIDATE"
    ]
    summary = dict(
        date=a.date,
        seed=a.seed,
        employees=len(people),
        visitors=len(visitors),
        visits=len(visits),
        door_events=len(doors),
        mock_sightings=len(sightings),
        status_counts=dict(sorted(stats.items())),
        high_candidate_precision=round(sum(t == c for t, c in hi) / max(1, len(hi)), 4),
        cam12_sightings=sum(r["camera_id"] == "CAM-12" for r in sightings),
    )
    (out / "stats.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(f"\nWrote files to {out.resolve()}")


if __name__ == "__main__":
    main()
