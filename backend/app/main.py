import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import inspect, select, text, update
from sqlalchemy.exc import IntegrityError
from . import models as m
from .agents.orchestrator import investigate
from .agents.verification import REQUIREMENTS
from .database import Base, Session, engine, get_db
from .incidents import attach_investigation, incident_detail, incident_for_investigation, transition_incident
from .scenarios import list_scenarios, seed_scenarios

Base.metadata.create_all(engine)
with engine.begin() as conn:
    if "incident_time" not in {c["name"] for c in inspect(conn).get_columns("handovers")}:
        conn.execute(text("ALTER TABLE handovers ADD COLUMN incident_time DATETIME"))
with Session() as s:
    if not s.scalar(select(m.Task)):
        s.add(m.Task(equipment_id="STORAGE-A", title="Check door seal (fictional)", description="Demo seed"))
    now = m.now()
    if not s.scalar(select(m.MonitoringRecord)):
        s.add_all([
            m.MonitoringRecord(equipment_id="STORAGE-A", recorded_at=now - timedelta(hours=3),
                               metric="temperature_c", value=4.2, unit="C", status="OK", simulated=True),
            m.MonitoringRecord(equipment_id="STORAGE-A", recorded_at=now - timedelta(hours=1, minutes=40),
                               metric="temperature_c", value=8.1, unit="C", status="ALARM", simulated=True),
            m.MonitoringRecord(equipment_id="STORAGE-A", recorded_at=now - timedelta(minutes=40),
                               metric="temperature_c", value=4.6, unit="C", status="OK", simulated=True),
        ])
    if not s.scalar(select(m.InspectionRecord)):
        s.add_all([
            m.InspectionRecord(equipment_id="STORAGE-A", inspected_at=now - timedelta(hours=2),
                               inspector="Demo technician",
                               summary="Simulated pre-shift inspection: door seal and cooling unit checked.",
                               result="PASS", simulated=True),
            m.InspectionRecord(equipment_id="STORAGE-A", inspected_at=now - timedelta(minutes=25),
                               inspector="Demo technician",
                               summary="Simulated post-restart check: cooling running, temperature trending down.",
                               result="OBSERVATION", simulated=True),
        ])
    seed_scenarios(s)
    s.commit()
app = FastAPI(title="ShiftHandover Guard")
API = "/api/v1"
app.mount("/js", StaticFiles(directory=Path(__file__).resolve().parents[2] / "frontend" / "js"), name="js")

class HandoverIn(BaseModel):
    equipment_id: str = Field(min_length=1, max_length=50)
    shift_name: str = Field(min_length=1, max_length=50)
    outgoing_operator: str = Field(min_length=1, max_length=80)
    incoming_operator: str = Field(min_length=1, max_length=80)
    report: str = Field(min_length=5, max_length=5000)
    incident_time: datetime | None = None
    current_temperature: float | None = Field(None, ge=-80, le=80)
    incident_duration_minutes: int | None = Field(None, ge=0)

class Review(BaseModel):
    reviewer: str
    title: str | None = Field(None, min_length=3, max_length=120)
    description: str | None = Field(None, min_length=3, max_length=1000)

class StartInvestigation(BaseModel):
    incident_id: int | None = None

class TransitionIn(BaseModel):
    to_state: str
    actor: str = Field(min_length=1, max_length=80)
    reason: str | None = Field(None, max_length=500)

def need(db, model, id):
    row = db.get(model, id)
    if not row:
        raise HTTPException(404, "Not found")
    return row

def rows(db, model, *where):
    return [r.dict() for r in db.scalars(select(model).where(*where).order_by(model.id))]

@app.get("/")
def ui():
    return FileResponse(Path(__file__).resolve().parents[2] / "frontend" / "index.html")

@app.get("/health")
def health():
    return {"status": "ok", "mode": "gemini" if os.getenv("GEMINI_API_KEY") else "offline"}

@app.get(API + "/scenarios")
def scenarios(db=Depends(get_db)):
    return list_scenarios(db)

@app.post(API + "/handovers", status_code=201)
def submit(body: HandoverIn, db=Depends(get_db)):
    data = body.model_dump()
    if data["incident_time"] is not None:
        incident_time = data["incident_time"]
        if incident_time.tzinfo is None:
            incident_time = incident_time.replace(tzinfo=timezone.utc)
        data["incident_time"] = incident_time.astimezone(timezone.utc)
    h = m.Handover(**data)
    db.add(h); db.commit()
    return h.dict()

@app.get(API + "/handovers")
def handovers(db=Depends(get_db)):
    return rows(db, m.Handover)

@app.get(API + "/handovers/{id}")
def handover(id: int, db=Depends(get_db)):
    return need(db, m.Handover, id).dict()

@app.post(API + "/handovers/{id}/investigate", status_code=202)
def start(id: int, bg: BackgroundTasks, body: StartInvestigation | None = None, db=Depends(get_db)):
    h = need(db, m.Handover, id)
    inv = m.Investigation(handover_id=id)
    db.add(inv); db.flush()
    incident = attach_investigation(db, h, inv.id, body.incident_id if body else None)
    db.commit()
    bg.add_task(investigate, inv.id)
    return inv.dict() | {"incident_id": incident.id}

@app.get(API + "/investigations/{id}")
def investigation(id: int, db=Depends(get_db)):
    inv = need(db, m.Investigation, id)
    findings = rows(db, m.Finding, m.Finding.investigation_id == id)
    verification = [f["evidence"] for f in findings if f["category"] == "verification"]
    incident = incident_for_investigation(db, id)
    return inv.dict() | {
        "incident_id": incident.id if incident else None,
        "findings": findings,
        "proposals": rows(db, m.Proposal, m.Proposal.investigation_id == id),
        "verification": verification}

@app.get(API + "/investigations")
def investigations(db=Depends(get_db)):
    return rows(db, m.Investigation)

@app.get(API + "/investigations/{id}/findings")
def findings(id: int, db=Depends(get_db)):
    need(db, m.Investigation, id)
    return rows(db, m.Finding, m.Finding.investigation_id == id)

@app.get(API + "/investigations/{id}/verification")
def verification(id: int, db=Depends(get_db)):
    need(db, m.Investigation, id)
    stored = db.scalars(select(m.Finding).where(
        m.Finding.investigation_id == id, m.Finding.category == "verification").order_by(m.Finding.id))
    results = {f.evidence["requirement"]: f.evidence for f in stored if "requirement" in f.evidence}
    return [{"requirement": req, **results[req]} for req in REQUIREMENTS if req in results]

@app.get(API + "/investigations/{id}/proposals")
def proposals(id: int, db=Depends(get_db)):
    need(db, m.Investigation, id)
    return rows(db, m.Proposal, m.Proposal.investigation_id == id)

@app.get(API + "/incidents")
def incidents(db=Depends(get_db)):
    return rows(db, m.Incident)

@app.get(API + "/incidents/{id}")
def incident(id: int, db=Depends(get_db)):
    return incident_detail(db, id)

@app.post(API + "/incidents/{id}/transition")
def transition(id: int, body: TransitionIn, db=Depends(get_db)):
    transition_incident(db, id, body.to_state, actor=body.actor, reason=body.reason)
    db.commit()
    return incident_detail(db, id)

@app.get(API + "/investigations/{id}/logs")
def logs(id: int, db=Depends(get_db)):
    need(db, m.Investigation, id)
    return rows(db, m.ToolLog, m.ToolLog.investigation_id == id)

@app.get(API + "/investigations/{id}/evidence")
def evidence(id: int, db=Depends(get_db)):
    need(db, m.Investigation, id)
    return rows(db, m.Evidence, m.Evidence.investigation_id == id)

@app.get(API + "/actions/pending")
def pending(db=Depends(get_db)):
    return rows(db, m.Proposal, m.Proposal.status == "PENDING_APPROVAL")

def decide(db, id, body: Review, status):
    # Prototype only: a reviewer name is not authentication.
    if body.reviewer not in os.getenv("REVIEWERS", "supervisor").split(","):
        raise HTTPException(403, "Reviewer not authorized")
    need(db, m.Proposal, id)
    changes = body.model_dump(exclude={"reviewer"}, exclude_none=True)
    done = db.execute(update(m.Proposal).where(m.Proposal.id == id, m.Proposal.status == "PENDING_APPROVAL")
                      .values(status=status, reviewed_by=body.reviewer, reviewed_at=m.now(), **changes))
    if not done.rowcount:
        raise HTTPException(409, "Proposal is not pending")
    db.commit()
    db.expire_all()
    return db.get(m.Proposal, id).dict()

@app.post(API + "/actions/{id}/approve")
def approve(id: int, body: Review, db=Depends(get_db)):
    return decide(db, id, body, "APPROVED")

@app.post(API + "/actions/{id}/reject")
def reject(id: int, body: Review, db=Depends(get_db)):
    return decide(db, id, body, "REJECTED")

@app.post(API + "/actions/{id}/execute")
def execute(id: int, db=Depends(get_db)):
    p = need(db, m.Proposal, id)
    if p.status == "EXECUTED":
        return p.dict()
    if p.status != "APPROVED":
        raise HTTPException(409, "Proposal is not approved")
    inv = db.get(m.Investigation, p.investigation_id)
    h = db.get(m.Handover, inv.handover_id)
    try:
        task = m.Task(equipment_id=h.equipment_id, title=p.title, description=p.description, source_proposal_id=id)
        db.add(task); db.flush()
        p.status, p.execution_result = "EXECUTED", {"task_id": task.id}
        db.commit()
    except IntegrityError:  # a concurrent request created the task first
        db.rollback()
    db.refresh(p)
    return p.dict()
