"""Allowlisted tools. Equipment and handover come from the server, never from the model."""
import json, re
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from .. import models as m

KB = Path(__file__).resolve().parents[2] / "knowledge_base"
POLICY = json.loads((KB / "policy.json").read_text())

class NoArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Query(NoArgs):
    query: str = Field(min_length=2, max_length=200)

class Action(NoArgs):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=3, max_length=1000)

def words(s):
    return set(re.findall(r"[a-z]{3,}", s.lower()))

def search_sop(db, h, inv, a: Query):
    head, *sections = (KB / "sop.md").read_text().split("\n## ")
    scored = sorted(((len(words(a.query) & words(s)), s) for s in sections), reverse=True)
    return {"sop": head.lstrip("# ").strip(), "passages": [
        {"section": s.split("\n")[0], "text": s.strip(), "score": n} for n, s in scored[:3] if n]}

def check_missing_information(db, h, inv, a):
    missing = []
    if h.current_temperature is None:
        missing.append("Verified current temperature reading")
    if h.incident_duration_minutes is None:
        missing.append("Duration of the excursion")
    if "restart" in h.report.lower():
        missing.append("Confirm that post-restart inspection evidence is recorded")
    return {"missing": missing}

def get_open_tasks(db, h, inv, a):
    q = select(m.Task).where(m.Task.equipment_id == h.equipment_id, m.Task.status == "OPEN")
    return {"tasks": [{"id": t.id, "title": t.title} for t in db.scalars(q)]}

def validate_temperature(db, h, inv, a):
    t, limit = h.current_temperature, POLICY["max_temp_c"]
    result = "UNKNOWN" if t is None else "ABOVE_LIMIT" if t > limit else "WITHIN_LIMIT"
    return {"result": result, "reading_c": t, "limit_c": limit, "sop": POLICY["sop_code"]}

def prepare_followup_action(db, h, inv, a: Action):
    p = db.scalar(select(m.Proposal).where(m.Proposal.investigation_id == inv.id))
    if not p:
        p = m.Proposal(investigation_id=inv.id, title=a.title, description=a.description)
        db.add(p); db.flush()
    return {"proposal_id": p.id, "status": p.status}

TOOLS = {
    "search_sop": (search_sop, Query, "Search SOP passages (read-only)."),
    "check_missing_information": (check_missing_information, NoArgs, "List missing handover information."),
    "get_open_tasks": (get_open_tasks, NoArgs, "List open tasks for this equipment."),
    "validate_temperature": (validate_temperature, NoArgs, "Deterministic threshold check."),
    "prepare_followup_action": (prepare_followup_action, Action, "Propose a task for human approval."),
}
