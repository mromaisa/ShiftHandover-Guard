import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/t.db"
os.environ.pop("GEMINI_API_KEY", None)
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)
A = "/api/v1"
BODY = dict(equipment_id="STORAGE-A", shift_name="Night", outgoing_operator="A", incoming_operator="B",
            report="Temperature rose to 8 C. Cooling restarted.")
BOSS = {"reviewer": "supervisor"}

def proposal():
    h = c.post(f"{A}/handovers", json=BODY).json()
    i = c.post(f"{A}/handovers/{h['id']}/investigate").json()
    return c.get(f"{A}/investigations/{i['id']}").json()["proposals"][0]["id"]

def test_approval_and_idempotent_execution():
    url = f"{A}/actions/{proposal()}"
    assert c.post(url + "/execute").status_code == 409
    assert c.post(url + "/approve", json={"reviewer": "x"}).status_code == 403
    assert c.post(url + "/approve", json=BOSS).status_code == 200
    first = c.post(url + "/execute").json()
    assert first["execution_result"] == c.post(url + "/execute").json()["execution_result"]

def test_rejected_cannot_execute():
    url = f"{A}/actions/{proposal()}"
    c.post(url + "/reject", json=BOSS)
    assert c.post(url + "/execute").status_code == 409

def test_evidence_saved_from_report_and_tools():
    h = c.post(f"{A}/handovers", json=BODY | {"current_temperature": 8, "incident_duration_minutes": 30}).json()
    i = c.post(f"{A}/handovers/{h['id']}/investigate").json()
    ev = c.get(f"{A}/investigations/{i['id']}/evidence").json()
    assert {e["source"] for e in ev} == {"operator_report", "sop", "monitoring", "inspection"}
    fields = {"investigation_id", "type", "source", "verification_status",
              "content", "observed_at", "recorded_at", "sop_version"}
    assert all(fields <= e.keys() for e in ev)
    assert all(e["investigation_id"] == i["id"] and e["observed_at"] and e["recorded_at"] for e in ev)
    assert any(e["source"] == "sop" and e["sop_version"] for e in ev)

def test_simulated_monitoring_and_inspection_records_as_evidence():
    h = c.post(f"{A}/handovers", json=BODY).json()
    i = c.post(f"{A}/handovers/{h['id']}/investigate").json()
    ev = c.get(f"{A}/investigations/{i['id']}/evidence").json()
    rec = [e for e in ev if e["type"] in ("monitoring_record", "inspection_record")]
    assert {e["type"] for e in rec} == {"monitoring_record", "inspection_record"}
    assert all(e["verification_status"] == "SIMULATED" and e["content"]["simulated"] is True for e in rec)
    logs = c.get(f"{A}/investigations/{i['id']}/logs").json()
    log = next(l for l in logs if l["tool_name"] == "get_monitoring_inspection_records")
    assert log["status"] == "OK" and log["result"]["simulated"] is True
    assert {r["kind"] for r in log["result"]["records"]} == {"monitoring", "inspection"}
