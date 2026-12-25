import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/ui_endpoints.db"
os.environ.pop("GEMINI_API_KEY", None)
from fastapi.testclient import TestClient
from app.agents.verification import REQUIREMENTS
from app.main import app

c = TestClient(app)
A = "/api/v1"


def ready_investigation():
    scenarios = {s["key"]: s for s in c.get(f"{A}/scenarios").json()}
    started = c.post(f"{A}/handovers/{scenarios['verified-recovery']['handover_id']}/investigate")
    assert started.status_code == 202
    return started.json()


def test_investigation_and_incident_lists():
    body = ready_investigation()
    invs = c.get(f"{A}/investigations").json()
    assert isinstance(invs, list) and invs
    assert any(i["id"] == body["id"] and i["handover_id"] for i in invs)
    incs = c.get(f"{A}/incidents").json()
    assert isinstance(incs, list) and any(i["id"] == body["incident_id"] for i in incs)


def test_findings_and_proposals_endpoints():
    body = ready_investigation()
    findings = c.get(f"{A}/investigations/{body['id']}/findings").json()
    assert isinstance(findings, list) and findings
    assert all(f["investigation_id"] == body["id"] for f in findings)
    assert any(f["category"] == "verification" for f in findings)
    proposals = c.get(f"{A}/investigations/{body['id']}/proposals").json()
    assert isinstance(proposals, list) and proposals
    assert all(p["investigation_id"] == body["id"] for p in proposals)
    detail = c.get(f"{A}/investigations/{body['id']}").json()
    assert [p["id"] for p in proposals] == [p["id"] for p in detail["proposals"]]


def test_verification_endpoint_returns_four_requirement_rows():
    body = ready_investigation()
    rows = c.get(f"{A}/investigations/{body['id']}/verification").json()
    assert [r["requirement"] for r in rows] == list(REQUIREMENTS)
    for r in rows:
        assert r["status"] in ("SATISFIED", "MISSING", "FAILED")
        assert r["detail"]
        assert isinstance(r["evidence_ids"], list)
    assert all(r["status"] == "SATISFIED" for r in rows)
    inc = c.get(f"{A}/incidents/{body['incident_id']}").json()
    by_req = {x["requirement"]: x for x in inc["checklist"]}
    for r in rows:
        assert r["status"] == by_req[r["requirement"]]["status"]
        assert r["evidence_ids"] == by_req[r["requirement"]]["evidence_ids"]


def test_new_sub_endpoints_404_for_unknown_investigation():
    for path in ("findings", "verification", "proposals"):
        assert c.get(f"{A}/investigations/999999/{path}").status_code == 404


def test_logs_endpoint_matches_persisted_tool_logs_in_insertion_order():
    from sqlalchemy import select
    from app.database import Session
    from app import models as m
    body = ready_investigation()
    logs = c.get(f"{A}/investigations/{body['id']}/logs").json()
    with Session() as db:
        persisted = list(db.scalars(
            select(m.ToolLog).where(m.ToolLog.investigation_id == body["id"]).order_by(m.ToolLog.id)
        ))
    assert logs and len(logs) == len(persisted)
    assert [l["id"] for l in logs] == [p.id for p in persisted] == sorted(p.id for p in persisted)
    assert [(l["tool_name"], l["arguments"], l["result"], l["status"]) for l in logs] == [
        (p.tool_name, p.arguments, p.result, p.status) for p in persisted
    ]
    assert all(l["status"] in ("OK", "FAILED") for l in logs)
    assert all(isinstance(l["arguments"], dict) and isinstance(l["result"], dict) for l in logs)
    assert all(set(l) == set(m.ToolLog.__table__.columns.keys()) for l in logs)
