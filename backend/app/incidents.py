import os
from fastapi import HTTPException
from sqlalchemy import select
from . import models as m
from .agents.tools import SOP_VERSION
from .agents.verification import REQUIREMENTS, run_verification

STATES = ("REPORTED", "INVESTIGATING", "BLOCKED", "READY_FOR_REVIEW", "CLOSED")
TRANSITIONS = {
    "REPORTED": ("INVESTIGATING", "BLOCKED"),
    "INVESTIGATING": ("BLOCKED", "READY_FOR_REVIEW"),
    "BLOCKED": ("INVESTIGATING",),
    "READY_FOR_REVIEW": ("INVESTIGATING", "CLOSED"),
    "CLOSED": (),
}


def _reviewers():
    return {r.strip() for r in os.getenv("REVIEWERS", "supervisor").split(",") if r.strip()}


def attach_investigation(db, handover, investigation_id, incident_id=None):
    if incident_id is None:
        incident = m.Incident(equipment_id=handover.equipment_id)
        db.add(incident)
        db.flush()
    else:
        incident = db.get(m.Incident, incident_id)
        if not incident:
            raise HTTPException(404, "Incident not found")
        if incident.equipment_id != handover.equipment_id:
            raise HTTPException(409, "Incident belongs to different equipment")
        if incident.status == "CLOSED":
            raise HTTPException(409, "Incident is closed")
    db.add(m.IncidentInvestigation(incident_id=incident.id, investigation_id=investigation_id))
    if incident.status != "INVESTIGATING":
        transition_incident(db, incident.id, "INVESTIGATING", actor="system",
                            actor_role="system", reason="Investigation started")
    return incident


def incident_for_investigation(db, investigation_id):
    link = db.scalar(select(m.IncidentInvestigation).where(
        m.IncidentInvestigation.investigation_id == investigation_id))
    return db.get(m.Incident, link.incident_id) if link else None


def _recheck(db, incident):
    link = db.scalar(select(m.IncidentInvestigation).where(
        m.IncidentInvestigation.incident_id == incident.id)
        .order_by(m.IncidentInvestigation.investigation_id.desc()))
    if not link:
        raise HTTPException(409, "Incident has no investigation to recheck")
    investigation = db.get(m.Investigation, link.investigation_id)
    handover = db.get(m.Handover, investigation.handover_id) if investigation else None
    if not handover:
        raise HTTPException(409, "Linked investigation or handover is missing")
    results = run_verification(db, handover, investigation)
    return {req: results[req] for req in REQUIREMENTS}


def _checklist(results):
    return [{
        "requirement": req,
        "status": results[req]["status"],
        "detail": results[req]["detail"],
        "evidence_ids": results[req].get("evidence_ids", []),
    } for req in REQUIREMENTS if req in results]


def _reasons(checklist):
    return [f"{item['requirement']}: {item['detail']}"
            for item in checklist if item["status"] != "SATISFIED"]


def record_verification_outcome(db, investigation_id, results):
    link = db.scalar(select(m.IncidentInvestigation).where(
        m.IncidentInvestigation.investigation_id == investigation_id))
    incident = db.get(m.Incident, link.incident_id) if link else None
    if not incident or incident.status != "INVESTIGATING":
        return
    checklist = _checklist(results)
    reasons = _reasons(checklist)
    if reasons:
        transition_incident(db, incident.id, "BLOCKED", actor="system",
                            actor_role="system", reason="Blocked: " + "; ".join(reasons))
    else:
        transition_incident(db, incident.id, "READY_FOR_REVIEW", actor="system",
                            actor_role="system", reason="All deterministic requirements satisfied")


def transition_incident(db, incident_id, to_state, *, actor, actor_role="operator", reason=None):
    if not actor or not actor.strip():
        raise HTTPException(422, "Actor is required")
    incident = db.get(m.Incident, incident_id)
    if not incident:
        raise HTTPException(404, "Incident not found")
    if to_state not in STATES:
        raise HTTPException(422, "Unknown incident state")
    if to_state == "CLOSED":
        if actor not in _reviewers():
            raise HTTPException(403, "Reviewer not authorized")
        actor_role = "reviewer"
    if to_state not in TRANSITIONS[incident.status]:
        raise HTTPException(409, f"Cannot transition from {incident.status} to {to_state}")

    snapshot = None
    if to_state == "CLOSED":
        requirements = _recheck(db, incident)
        unsatisfied = [req for req, r in requirements.items() if r["status"] != "SATISFIED"]
        if unsatisfied:
            checklist = _checklist(requirements)
            reasons = _reasons(checklist)
            db.commit()
            raise HTTPException(409, {
                "message": "Requirements not satisfied",
                "unsatisfied": unsatisfied,
                "requirements": requirements,
                "checklist": checklist,
                "reasons": reasons,
            })
        snapshot = {"sop_version": SOP_VERSION, "requirements": requirements}

    previous = incident.status
    incident.status = to_state
    incident.updated_at = m.now()
    if to_state == "CLOSED":
        incident.closed_by = actor
        incident.closed_at = incident.updated_at
    db.add(m.IncidentTransition(
        incident_id=incident.id, from_state=previous, to_state=to_state,
        actor=actor, actor_role=actor_role, reason=reason, requirements=snapshot))
    db.flush()
    return incident


def incident_detail(db, incident_id):
    incident = db.get(m.Incident, incident_id)
    if not incident:
        raise HTTPException(404, "Incident not found")
    history = [r.dict() for r in db.scalars(select(m.IncidentTransition).where(
        m.IncidentTransition.incident_id == incident_id).order_by(m.IncidentTransition.id))]
    investigation_ids = list(db.scalars(select(m.IncidentInvestigation.investigation_id).where(
        m.IncidentInvestigation.incident_id == incident_id).order_by(
        m.IncidentInvestigation.investigation_id)))
    results = {}
    if investigation_ids:
        findings = db.scalars(select(m.Finding).where(
            m.Finding.investigation_id == investigation_ids[-1],
            m.Finding.category == "verification").order_by(m.Finding.id))
        results = {f.evidence["requirement"]: f.evidence for f in findings
                   if "requirement" in f.evidence}
    checklist = _checklist(results)
    return incident.dict() | {
        "history": history,
        "investigation_ids": investigation_ids,
        "checklist": checklist,
        "reasons": _reasons(checklist),
    }
