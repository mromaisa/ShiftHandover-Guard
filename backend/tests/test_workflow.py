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
