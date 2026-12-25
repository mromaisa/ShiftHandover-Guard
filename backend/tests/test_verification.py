import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/verify.db"
os.environ.pop("GEMINI_API_KEY", None)
from datetime import timedelta
from fastapi.testclient import TestClient
from app import models as m
from app.agents import orchestrator
from app.agents.orchestrator import Assessment
from app.database import Session
from app.main import app

c = TestClient(app)
A = "/api/v1"
BOSS = {"reviewer": "supervisor"}
SAT = {r: "SATISFIED" for r in
       ("incident_details", "temperature_checked", "recovery_reading", "inspection_record")}


def submit(equipment, report="Temperature rose to 8 C. Cooling restarted.", temp=4.0, duration=30,
           incident_time="default"):
    body = {"equipment_id": equipment, "shift_name": "Night", "outgoing_operator": "A",
            "incoming_operator": "B", "report": report}
    if incident_time == "default":
        incident_time = m.now() - timedelta(minutes=200)
    if incident_time is not None:
        body["incident_time"] = incident_time.isoformat() if hasattr(incident_time, "isoformat") else incident_time
    if temp is not None:
        body["current_temperature"] = temp
    if duration is not None:
        body["incident_duration_minutes"] = duration
    return c.post(f"{A}/handovers", json=body).json()


def investigate(equipment, **kw):
    h = submit(equipment, **kw)
    i = c.post(f"{A}/handovers/{h['id']}/investigate").json()
    d = c.get(f"{A}/investigations/{i['id']}").json()
    assert d["status"] == "COMPLETED"
    return d


def vmap(d):
    return {r["requirement"]: r for r in d["verification"]}


def evidence(d):
    return {e["id"]: e for e in c.get(f"{A}/investigations/{d['id']}/evidence").json()}


def seed(equipment, temps=(), inspections=()):
    now = m.now()
    with Session() as s:
        for minutes, value, status in temps:
            s.add(m.MonitoringRecord(equipment_id=equipment,
                                     recorded_at=now + timedelta(minutes=minutes),
                                     metric="temperature_c", value=value, unit="C",
                                     status=status, simulated=True))
        for minutes, inspector, summary, result in inspections:
            s.add(m.InspectionRecord(equipment_id=equipment,
                                     inspected_at=now + timedelta(minutes=minutes),
                                     inspector=inspector, summary=summary, result=result,
                                     simulated=True))
        s.commit()


def test_seeded_records_verify_all_satisfied():
    d = investigate("STORAGE-A", temp=4.6, duration=30)
    v = vmap(d)
    assert {k: v[k]["status"] for k in v} == SAT
    ev = evidence(d)
    for r in v.values():
        assert r["evidence_ids"]
        assert all(eid in ev for eid in r["evidence_ids"])
    assert any(ev[eid]["type"] == "handover_report"
               for eid in v["incident_details"]["evidence_ids"])
    assert any(ev[eid]["type"] == "reported_incident_duration"
               for eid in v["incident_details"]["evidence_ids"])
    assert any(ev[eid]["type"] == "temperature_validation"
               for eid in v["temperature_checked"]["evidence_ids"])
    assert any(ev[eid]["type"] == "sop_passage"
               for eid in v["temperature_checked"]["evidence_ids"])
    assert all(ev[eid]["type"] == "monitoring_record"
               for eid in v["recovery_reading"]["evidence_ids"])
    assert all(ev[eid]["type"] == "inspection_record"
               for eid in v["inspection_record"]["evidence_ids"])


def test_above_limit_temperature_failed_and_missing_duration():
    d = investigate("VERIFY-TEMP-1", temp=8.0, duration=None)
    v = vmap(d)
    assert v["temperature_checked"]["status"] == "FAILED"
    assert v["incident_details"]["status"] == "MISSING"
    ev = evidence(d)
    assert any(ev[eid]["type"] == "temperature_validation"
               for eid in v["temperature_checked"]["evidence_ids"])
    assert any(ev[eid]["type"] == "handover_report"
               for eid in v["incident_details"]["evidence_ids"])


def test_operator_report_cannot_prove_recovery_or_inspection():
    d = investigate("VERIFY-REPORT-1",
                    report="Temperature rose to 8 C, recovered to 4 C and maintenance inspected it.",
                    temp=4.0, duration=20)
    v = vmap(d)
    assert v["incident_details"]["status"] == "SATISFIED"
    assert v["temperature_checked"]["status"] == "SATISFIED"
    assert v["recovery_reading"]["status"] == "MISSING"
    assert v["inspection_record"]["status"] == "MISSING"
    assert v["recovery_reading"]["evidence_ids"] == []
    assert v["inspection_record"]["evidence_ids"] == []
    ev = evidence(d)
    for req in ("recovery_reading", "inspection_record"):
        for eid in v[req]["evidence_ids"]:
            assert ev[eid]["source"] != "operator_report"


def test_task_creation_is_not_an_inspection():
    equip = "VERIFY-TASK-1"
    d = investigate(equip, temp=None, duration=None)
    v = vmap(d)
    assert v["inspection_record"]["status"] == "MISSING"
    p = d["proposals"][0]
    assert c.post(f"{A}/actions/{p['id']}/approve", json=BOSS).status_code == 200
    ex = c.post(f"{A}/actions/{p['id']}/execute")
    assert ex.status_code == 200
    assert ex.json()["execution_result"]["task_id"]

    d2 = investigate(equip, report="Temperature rose to 8 C. A task was created.",
                     temp=None, duration=None)
    v2 = vmap(d2)
    assert v2["inspection_record"]["status"] == "MISSING"
    ev = evidence(d2)
    assert any(e["type"] == "open_task" for e in ev.values())
    assert all(ev[eid]["type"] != "open_task"
               for eid in v2["inspection_record"]["evidence_ids"])
    assert not any(e["type"] == "inspection_record" for e in ev.values())


def test_failed_recovery_and_inspection():
    equip = "VERIFY-FAIL-1"
    seed(equip,
         temps=[(-180, 9.0, "ALARM"), (-120, 7.0, "OK")],
         inspections=[(-60, "Tech", "Post-restart check", "FAIL")])
    d = investigate(equip, temp=7.0, duration=15)
    v = vmap(d)
    assert v["recovery_reading"]["status"] == "FAILED"
    assert v["inspection_record"]["status"] == "FAILED"
    ev = evidence(d)
    assert ev[v["recovery_reading"]["evidence_ids"][0]]["type"] == "monitoring_record"
    assert ev[v["inspection_record"]["evidence_ids"][0]]["type"] == "inspection_record"


def test_recovery_satisfied_and_pre_incident_inspection_missing():
    equip = "VERIFY-PRE-1"
    seed(equip,
         temps=[(-180, 8.5, "ALARM"), (-60, 4.5, "OK")],
         inspections=[(-240, "Tech", "Pre-shift check", "PASS")])
    d = investigate(equip, temp=4.5, duration=10)
    v = vmap(d)
    assert v["recovery_reading"]["status"] == "SATISFIED"
    assert v["inspection_record"]["status"] == "MISSING"


def fake_model(monkeypatch, summary="Incident resolved. Temperature recovered and inspection passed."):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    calls = []

    def run(db, handover, investigation):
        calls.append(investigation.id)
        return Assessment(summary=summary,
                          extracted_facts=["Incident resolved", "Inspection passed"],
                          uncertainties=[])

    monkeypatch.setattr(orchestrator, "gemini", run)
    return calls


def test_engine_collects_records_without_model_tools(monkeypatch):
    equip = "VERIFY-NOTOOLS-1"
    seed(equip,
         temps=[(-180, 8.5, "ALARM"), (-60, 4.2, "OK")],
         inspections=[(-30, "Tech", "Post-restart check", "PASS")])
    calls = fake_model(monkeypatch)
    d = investigate(equip, incident_time=m.now() - timedelta(minutes=120))
    assert calls == [d["id"]]
    assert c.get(f"{A}/investigations/{d['id']}/logs").json() == []
    v = vmap(d)
    assert v["recovery_reading"]["status"] == "SATISFIED"
    assert v["inspection_record"]["status"] == "SATISFIED"
    ev = evidence(d)
    assert sum(e["type"] == "monitoring_record" for e in ev.values()) == 2
    assert sum(e["type"] == "inspection_record" for e in ev.values()) == 1
    assert all(ev[eid]["type"] == "monitoring_record"
               for eid in v["recovery_reading"]["evidence_ids"])
    assert all(ev[eid]["type"] == "inspection_record"
               for eid in v["inspection_record"]["evidence_ids"])


def test_recovery_and_inspection_must_be_after_incident_time():
    equip = "VERIFY-TIME-1"
    seed(equip,
         temps=[(-180, 4.0, "OK")],
         inspections=[(-120, "Tech", "Pre-incident check", "PASS")])
    incident_time = m.now() - timedelta(minutes=90)
    d = investigate(equip, temp=4.5, duration=10, incident_time=incident_time)
    h = c.get(f"{A}/handovers/{d['handover_id']}").json()
    assert h["incident_time"] is not None
    v = vmap(d)
    assert v["recovery_reading"]["status"] == "MISSING"
    assert v["inspection_record"]["status"] == "MISSING"

    seed(equip,
         temps=[(-60, 4.2, "OK")],
         inspections=[(-30, "Tech", "Post-incident check", "PASS")])
    d2 = investigate(equip, temp=4.5, duration=10,
                     incident_time=m.now() - timedelta(minutes=90))
    v2 = vmap(d2)
    assert v2["recovery_reading"]["status"] == "SATISFIED"
    assert v2["inspection_record"]["status"] == "SATISFIED"


def test_operator_values_and_fake_model_claim_do_not_satisfy(monkeypatch):
    equip = "VERIFY-CLAIM-1"
    seed(equip,
         temps=[(-180, 4.0, "OK")],
         inspections=[(-120, "Tech", "Pre-incident check", "PASS")])
    calls = fake_model(monkeypatch)
    d = investigate(
        equip,
        report="Temperature rose to 8 C, recovered to 4 C, maintenance inspected it, incident resolved.",
        temp=4.0, duration=20, incident_time=m.now() - timedelta(minutes=90))
    assert calls == [d["id"]]
    v = vmap(d)
    assert v["incident_details"]["status"] == "SATISFIED"
    assert v["temperature_checked"]["status"] == "SATISFIED"
    assert v["recovery_reading"]["status"] == "MISSING"
    assert v["inspection_record"]["status"] == "MISSING"
    assert v["recovery_reading"]["evidence_ids"] == []
    assert v["inspection_record"]["evidence_ids"] == []
    assert any(f["category"] == "extracted_fact" and "resolved" in f["description"].lower()
               for f in d["findings"])
