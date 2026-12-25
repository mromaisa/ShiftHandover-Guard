import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/scenarios.db"
os.environ.pop("GEMINI_API_KEY", None)
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app import models as m
from app.agents.verification import REQUIREMENTS
from app.database import Session
from app.main import app
from app.scenarios import SCENARIOS, seed_scenarios

c = TestClient(app)
A = "/api/v1"
BOSS = "supervisor"

EXPECTED = {
    "missing-evidence": ("BLOCKED", {"recovery_reading": "MISSING", "inspection_record": "MISSING"}),
    "verified-recovery": ("READY_FOR_REVIEW", {}),
    "missing-duration": ("BLOCKED", {"incident_details": "MISSING"}),
    "monitoring-contradicts-operator": ("BLOCKED", {"recovery_reading": "FAILED"}),
}


def scenarios():
    return {s["key"]: s for s in c.get(f"{A}/scenarios").json()}


def run_scenario(key):
    h = scenarios()[key]["handover_id"]
    started = c.post(f"{A}/handovers/{h}/investigate")
    assert started.status_code == 202
    body = started.json()
    inv = c.get(f"{A}/investigations/{body['id']}").json()
    inc = c.get(f"{A}/incidents/{body['incident_id']}").json()
    return inv, inc


def checklist(inc):
    return {item["requirement"]: item for item in inc["checklist"]}


def test_four_seeded_scenarios_are_labelled_and_idempotent():
    seeded = scenarios()
    assert set(seeded) == {s["key"] for s in SCENARIOS}
    assert all(s["simulated"] and s["handover_id"] for s in seeded.values())
    assert all("fictional" in s["description"].lower() and "simulated" in s["description"].lower()
               for s in seeded.values())
    equipment = [s["equipment_id"] for s in SCENARIOS]
    with Session() as s:
        before = s.scalar(select(func.count()).select_from(m.Handover)
                          .where(m.Handover.equipment_id.in_(equipment)))
        seed_scenarios(s)
        s.commit()
        after = s.scalar(select(func.count()).select_from(m.Handover)
                         .where(m.Handover.equipment_id.in_(equipment)))
    assert before == after == 4


@pytest.mark.parametrize("key", list(EXPECTED))
def test_seeded_scenario_outcome_and_reasons(key):
    expected_state, expected_unmet = EXPECTED[key]
    inv, inc = run_scenario(key)
    assert inv["status"] == "COMPLETED"
    assert inc["status"] == expected_state
    items = checklist(inc)
    assert set(items) == set(REQUIREMENTS)
    for req, item in items.items():
        assert item["status"] == expected_unmet.get(req, "SATISFIED")
        assert item["detail"]
    if expected_unmet:
        assert len(inc["reasons"]) == len(expected_unmet)
        for req in expected_unmet:
            assert any(r.startswith(req + ":") for r in inc["reasons"])
    else:
        assert inc["reasons"] == []
    last = inc["history"][-1]
    assert (last["from_state"], last["to_state"]) == ("INVESTIGATING", expected_state)
    assert last["actor"] == "system" and last["actor_role"] == "system"
    if key == "monitoring-contradicts-operator":
        reason = " ".join(inc["reasons"])
        assert "7.2" in reason and "4.0" in reason and "contradicts" in reason


def test_reviewer_closes_ready_scenario_but_not_blocked():
    _, ready = run_scenario("verified-recovery")
    denied = c.post(f"{A}/incidents/{ready['id']}/transition",
                    json={"to_state": "CLOSED", "actor": "operator"})
    assert denied.status_code == 403
    assert c.get(f"{A}/incidents/{ready['id']}").json()["status"] == "READY_FOR_REVIEW"

    closed = c.post(f"{A}/incidents/{ready['id']}/transition",
                    json={"to_state": "CLOSED", "actor": BOSS, "reason": "Checklist reviewed"})
    assert closed.status_code == 200
    body = closed.json()
    assert body["status"] == "CLOSED" and body["closed_by"] == BOSS
    assert {x["status"] for x in body["checklist"]} == {"SATISFIED"}

    _, blocked = run_scenario("missing-evidence")
    refused = c.post(f"{A}/incidents/{blocked['id']}/transition",
                     json={"to_state": "CLOSED", "actor": BOSS})
    assert refused.status_code == 409
    assert c.get(f"{A}/incidents/{blocked['id']}").json()["status"] == "BLOCKED"
