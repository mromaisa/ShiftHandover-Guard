import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/incidents.db"
os.environ.pop("GEMINI_API_KEY", None)
from datetime import timedelta
from sqlalchemy import select
from fastapi.testclient import TestClient
from app import models as m
from app.agents.verification import REQUIREMENTS
from app.database import Session
from app.main import app

c = TestClient(app)
A = "/api/v1"
BOSS = "supervisor"


def submit(equipment="STORAGE-A", temp=4.6, duration=30, incident_time="default"):
    body = {"equipment_id": equipment, "shift_name": "Night", "outgoing_operator": "A",
            "incoming_operator": "B", "report": "Temperature rose to 8 C. Cooling restarted."}
    if incident_time == "default":
        incident_time = m.now() - timedelta(minutes=240)
    if incident_time is not None:
        body["incident_time"] = incident_time.isoformat() if hasattr(incident_time, "isoformat") else incident_time
    if temp is not None:
        body["current_temperature"] = temp
    if duration is not None:
        body["incident_duration_minutes"] = duration
    return c.post(f"{A}/handovers", json=body).json()


def start(equipment="STORAGE-A", incident_id=None, **kw):
    h = submit(equipment, **kw)
    body = {"incident_id": incident_id} if incident_id is not None else None
    r = c.post(f"{A}/handovers/{h['id']}/investigate", json=body) if body else \
        c.post(f"{A}/handovers/{h['id']}/investigate")
    assert r.status_code == 202
    return r.json()


def act(incident_id, to_state, actor="operator", reason=None):
    return c.post(f"{A}/incidents/{incident_id}/transition",
                  json={"to_state": to_state, "actor": actor, "reason": reason})


def get_incident(incident_id):
    return c.get(f"{A}/incidents/{incident_id}").json()


def seed(equipment, inspections=()):
    now = m.now()
    with Session() as s:
        s.add_all([
            m.MonitoringRecord(equipment_id=equipment, recorded_at=now - timedelta(minutes=180),
                               metric="temperature_c", value=8.5, unit="C", status="ALARM", simulated=True),
            m.MonitoringRecord(equipment_id=equipment, recorded_at=now - timedelta(minutes=60),
                               metric="temperature_c", value=4.2, unit="C", status="OK", simulated=True),
        ])
        for minutes, result in inspections:
            s.add(m.InspectionRecord(equipment_id=equipment, inspected_at=now + timedelta(minutes=minutes),
                                     inspector="Tech", summary="Check", result=result, simulated=True))
        s.commit()


def test_transitions_history_and_multiple_investigations():
    first = start(temp=8.0)
    iid = first["incident_id"]
    d = get_incident(iid)
    assert d["status"] == "BLOCKED"
    assert d["investigation_ids"] == [first["id"]]
    assert [(h["from_state"], h["to_state"]) for h in d["history"]] == [
        ("REPORTED", "INVESTIGATING"), ("INVESTIGATING", "BLOCKED")]
    assert d["history"][0]["actor"] == "system"
    assert d["history"][-1]["actor_role"] == "system"

    assert act(iid, "REPORTED").status_code == 409
    assert act(iid, "READY_FOR_REVIEW").status_code == 409
    assert act(iid, "INVESTIGATING").status_code == 200
    assert act(iid, "READY_FOR_REVIEW").status_code == 200

    second = start(incident_id=iid)
    assert second["incident_id"] == iid
    d = get_incident(iid)
    assert d["status"] == "READY_FOR_REVIEW"
    assert d["investigation_ids"] == [first["id"], second["id"]]
    assert len(d["history"]) == 6
    assert [(h["from_state"], h["to_state"]) for h in d["history"][-2:]] == [
        ("READY_FOR_REVIEW", "INVESTIGATING"), ("INVESTIGATING", "READY_FOR_REVIEW")]


def test_close_requires_reviewer_and_ready_state_with_recheck_snapshot():
    iid = start()["incident_id"]
    assert get_incident(iid)["status"] == "READY_FOR_REVIEW"
    before = get_incident(iid)

    denied = act(iid, "CLOSED", actor="operator")
    assert denied.status_code == 403
    assert get_incident(iid)["status"] == "READY_FOR_REVIEW"
    assert len(get_incident(iid)["history"]) == len(before["history"])

    closed = act(iid, "CLOSED", actor=BOSS, reason="Requirements rechecked")
    assert closed.status_code == 200
    d = closed.json()
    assert d["status"] == "CLOSED"
    assert d["closed_by"] == BOSS and d["closed_at"]
    last = d["history"][-1]
    assert (last["from_state"], last["to_state"]) == ("READY_FOR_REVIEW", "CLOSED")
    assert last["actor_role"] == "reviewer"
    assert last["reason"] == "Requirements rechecked"
    assert last["requirements"]["sop_version"]
    assert {r["status"] for r in last["requirements"]["requirements"].values()} == {"SATISFIED"}

    assert act(iid, "INVESTIGATING", actor=BOSS).status_code == 409
    assert get_incident(iid)["status"] == "CLOSED"


def test_reviewer_cannot_close_from_investigating():
    iid = start()["incident_id"]
    assert act(iid, "INVESTIGATING").status_code == 200
    before = get_incident(iid)
    assert before["status"] == "INVESTIGATING"
    r = act(iid, "CLOSED", actor=BOSS)
    assert r.status_code == 409
    d = get_incident(iid)
    assert d["status"] == "INVESTIGATING"
    assert len(d["history"]) == len(before["history"])


def test_close_rechecks_current_requirements_after_ready():
    equipment = "INC-RECHECK-1"
    seed(equipment, inspections=[(-30, "PASS")])
    iid = start(equipment, temp=4.6, duration=30)["incident_id"]
    assert get_incident(iid)["status"] == "READY_FOR_REVIEW"
    before = get_incident(iid)

    with Session() as s:
        s.add(m.InspectionRecord(equipment_id=equipment, inspected_at=m.now() + timedelta(minutes=5),
                                 inspector="Tech", summary="Post-ready recheck", result="FAIL",
                                 simulated=True))
        s.commit()

    r = act(iid, "CLOSED", actor=BOSS)
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert "inspection_record" in detail["unsatisfied"]
    assert detail["requirements"]["inspection_record"]["status"] == "FAILED"
    d = get_incident(iid)
    assert d["status"] == "READY_FOR_REVIEW"
    assert len(d["history"]) == len(before["history"])
    assert d["closed_by"] is None


def test_cannot_attach_investigation_to_closed_or_other_equipment_incident():
    iid = start()["incident_id"]
    assert get_incident(iid)["status"] == "READY_FOR_REVIEW"
    assert act(iid, "CLOSED", actor=BOSS).status_code == 200
    h = submit()
    r = c.post(f"{A}/handovers/{h['id']}/investigate", json={"incident_id": iid})
    assert r.status_code == 409

    other = start("INC-OTHER-1")
    h2 = submit()
    r = c.post(f"{A}/handovers/{h2['id']}/investigate", json={"incident_id": other["incident_id"]})
    assert r.status_code == 409


def test_close_recalculates_all_requirements_on_server():
    equipment = "INC-RECALC-ALL-1"
    seed(equipment, inspections=[(-30, "PASS")])
    iid = start(equipment, temp=4.6, duration=30)["incident_id"]
    assert get_incident(iid)["status"] == "READY_FOR_REVIEW"
    before = get_incident(iid)

    with Session() as s:
        handover = s.scalar(select(m.Handover).where(
            m.Handover.equipment_id == equipment).order_by(m.Handover.id.desc()))
        handover.current_temperature = 8.0
        handover.incident_duration_minutes = None
        s.add(m.MonitoringRecord(
            equipment_id=equipment, recorded_at=m.now() - timedelta(minutes=10),
            metric="temperature_c", value=7.5, unit="C", status="ALARM", simulated=True))
        s.add(m.InspectionRecord(
            equipment_id=equipment, inspected_at=m.now() - timedelta(minutes=5),
            inspector="Tech", summary="Post-ready recheck", result="FAIL", simulated=True))
        s.commit()

    r = act(iid, "CLOSED", actor=BOSS)
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert set(detail["requirements"]) == set(REQUIREMENTS)
    expected = {
        "incident_details": "MISSING",
        "temperature_checked": "FAILED",
        "recovery_reading": "FAILED",
        "inspection_record": "FAILED",
    }
    assert {k: v["status"] for k, v in detail["requirements"].items()} == expected
    assert set(detail["unsatisfied"]) == set(REQUIREMENTS)

    d = get_incident(iid)
    assert d["status"] == "READY_FOR_REVIEW"
    assert d["closed_by"] is None
    assert len(d["history"]) == len(before["history"])
    assert {item["requirement"]: item["status"] for item in d["checklist"]} == expected
