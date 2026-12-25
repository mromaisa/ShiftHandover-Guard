"""Deterministic verification engine. Application-run; not an LLM tool."""
from datetime import timezone
from sqlalchemy import select
from .. import models as m
from .tools import POLICY, SOP_VERSION

REQUIREMENTS = ("incident_details", "temperature_checked", "recovery_reading", "inspection_record")
SEVERITY = {"SATISFIED": "info", "MISSING": "medium", "FAILED": "high"}


def _uniq(ids):
    return list(dict.fromkeys(ids))


def _utc(value):
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _monitoring_content(r):
    return {"kind": "monitoring", "id": r.id, "equipment_id": r.equipment_id,
            "observed_at": r.recorded_at.isoformat(), "metric": r.metric,
            "value": r.value, "unit": r.unit, "status": r.status,
            "simulated": r.simulated}


def _inspection_content(r):
    return {"kind": "inspection", "id": r.id, "equipment_id": r.equipment_id,
            "observed_at": r.inspected_at.isoformat(), "inspector": r.inspector,
            "summary": r.summary, "result": r.result, "simulated": r.simulated}


def _record_evidence_id(db, inv, record, kind):
    content = _monitoring_content(record) if kind == "monitoring" else _inspection_content(record)
    expected_status = "SIMULATED" if record.simulated else "UNVERIFIED"
    existing = db.scalars(select(m.Evidence).where(
        m.Evidence.investigation_id == inv.id, m.Evidence.type == f"{kind}_record",
        m.Evidence.source == kind, m.Evidence.verification_status == expected_status)).all()
    for e in existing:
        if e.content.get("kind") == content["kind"] and e.content.get("id") == content["id"]:
            return e.id
    ts = m.now()
    observed = record.recorded_at if kind == "monitoring" else record.inspected_at
    ev = m.Evidence(investigation_id=inv.id, type=f"{kind}_record", source=kind,
                    verification_status=expected_status,
                    content=content, observed_at=observed, recorded_at=ts)
    db.add(ev)
    db.flush()
    return ev.id


def _ensure_report_evidence(db, h, inv, type_, content, observed_at):
    existing = db.scalars(select(m.Evidence).where(
        m.Evidence.investigation_id == inv.id, m.Evidence.type == type_,
        m.Evidence.source == "operator_report")).first()
    if existing:
        return existing.id
    ts = m.now()
    ev = m.Evidence(investigation_id=inv.id, type=type_, source="operator_report",
                    verification_status="UNVERIFIED", content=content,
                    observed_at=observed_at or ts, recorded_at=ts)
    db.add(ev)
    db.flush()
    return ev.id


def _ensure_validation_evidence(db, inv, result, reading, limit, observed_at):
    existing = db.scalars(select(m.Evidence).where(
        m.Evidence.investigation_id == inv.id,
        m.Evidence.type == "temperature_validation")).first()
    if existing:
        return existing.id
    ts = m.now()
    ev = m.Evidence(investigation_id=inv.id, type="temperature_validation", source="monitoring",
                    verification_status="VERIFIED",
                    content={"result": result, "reading_c": reading, "limit_c": limit,
                             "sop": POLICY["sop_code"]},
                    observed_at=observed_at or ts, recorded_at=ts, sop_version=SOP_VERSION)
    db.add(ev)
    db.flush()
    return ev.id


def _collect_records(db, inv, equipment_id):
    monitoring = list(db.scalars(select(m.MonitoringRecord).where(
        m.MonitoringRecord.equipment_id == equipment_id).order_by(
        m.MonitoringRecord.recorded_at, m.MonitoringRecord.id)))
    inspections = list(db.scalars(select(m.InspectionRecord).where(
        m.InspectionRecord.equipment_id == equipment_id).order_by(
        m.InspectionRecord.inspected_at, m.InspectionRecord.id)))
    for r in monitoring:
        _record_evidence_id(db, inv, r, "monitoring")
    for r in inspections:
        _record_evidence_id(db, inv, r, "inspection")
    return monitoring, inspections


def _result(status, evidence_ids, detail):
    return {"status": status, "evidence_ids": _uniq(evidence_ids), "detail": detail}


def verify_handover(db, handover, investigation):
    """Evaluate the four requirements against source records and SOP policy."""
    h, inv = handover, investigation
    limit = POLICY["max_temp_c"]
    out = {}
    monitoring, inspections = _collect_records(db, inv, h.equipment_id)

    report_text = (h.report or "").strip()
    report_id = _ensure_report_evidence(
        db, h, inv, "handover_report",
        {"text": h.report, "equipment_id": h.equipment_id, "shift_name": h.shift_name},
        h.created_at)
    dur = h.incident_duration_minutes
    dur_ids = []
    if dur is not None:
        dur_ids.append(_ensure_report_evidence(
            db, h, inv, "reported_incident_duration", {"duration_minutes": dur}, h.created_at))
    ids = [report_id] + dur_ids
    if not report_text:
        out["incident_details"] = _result("MISSING", ids, "Incident report text is missing.")
    elif dur is None:
        out["incident_details"] = _result("MISSING", ids, "Incident duration is missing.")
    elif dur < 0:
        out["incident_details"] = _result("FAILED", ids, "Incident duration is invalid.")
    else:
        out["incident_details"] = _result(
            "SATISFIED", ids, f"Incident details recorded with duration {dur} minutes.")

    t = h.current_temperature
    if t is None:
        out["temperature_checked"] = _result("MISSING", [], "Current temperature reading is missing.")
    else:
        within = t <= limit
        result = "WITHIN_LIMIT" if within else "ABOVE_LIMIT"
        temp_id = _ensure_report_evidence(
            db, h, inv, "reported_temperature", {"reading_c": t}, h.created_at)
        val_id = _ensure_validation_evidence(db, inv, result, t, limit, h.created_at)
        sop_ids = [e.id for e in db.scalars(select(m.Evidence).where(
            m.Evidence.investigation_id == inv.id,
            m.Evidence.type == "sop_passage").order_by(m.Evidence.id))]
        status = "SATISFIED" if within else "FAILED"
        detail = (f"Temperature {t} C is {'within' if within else 'above'} the SOP limit of {limit} C "
                  f"({POLICY['sop_code']}).")
        out["temperature_checked"] = _result(status, [val_id, temp_id] + sop_ids, detail)

    temps = [r for r in monitoring if "temp" in (r.metric or "").lower()]
    incident_time = _utc(h.incident_time)
    if incident_time is None:
        out["recovery_reading"] = _result(
            "MISSING", [], "Incident time is missing; recovery cannot be verified.")
    else:
        after = [r for r in temps if _utc(r.recorded_at) > incident_time]
        if not after:
            out["recovery_reading"] = _result(
                "MISSING", [], "No monitoring reading taken after the incident time.")
        else:
            latest = after[-1]
            ev_id = _record_evidence_id(db, inv, latest, "monitoring")
            if latest.value is not None and latest.value <= limit:
                out["recovery_reading"] = _result(
                    "SATISFIED", [ev_id],
                    f"Post-incident monitoring reading {latest.value} C is within the SOP limit of {limit} C.")
            else:
                detail = (f"Post-incident monitoring reading {latest.value} C is above the SOP limit "
                          f"of {limit} C.")
                if (h.current_temperature is not None and h.current_temperature <= limit
                        and latest.value is not None and latest.value > h.current_temperature):
                    detail += (f" This contradicts the operator-reported temperature of "
                               f"{h.current_temperature} C.")
                out["recovery_reading"] = _result("FAILED", [ev_id], detail)

    if incident_time is None:
        out["inspection_record"] = _result(
            "MISSING", [], "Incident time is missing; inspection cannot be verified.")
    else:
        applicable = [r for r in inspections if _utc(r.inspected_at) > incident_time]
        if not applicable:
            out["inspection_record"] = _result(
                "MISSING", [], "No inspection record found after the incident time.")
        else:
            latest = applicable[-1]
            ev_id = _record_evidence_id(db, inv, latest, "inspection")
            if (latest.result or "").strip().upper() in ("FAIL", "FAILED"):
                out["inspection_record"] = _result(
                    "FAILED", [ev_id], f"Inspection record result is {latest.result}.")
            else:
                out["inspection_record"] = _result(
                    "SATISFIED", [ev_id], f"Inspection record result is {latest.result}.")

    return {k: out[k] for k in REQUIREMENTS}


def run_verification(db, handover, investigation):
    """Evaluate and persist one deterministic verification finding per requirement."""
    results = verify_handover(db, handover, investigation)
    old = db.scalars(select(m.Finding).where(
        m.Finding.investigation_id == investigation.id,
        m.Finding.category == "verification")).all()
    for f in old:
        db.delete(f)
    db.flush()
    for req in REQUIREMENTS:
        r = results[req]
        db.add(m.Finding(
            investigation_id=investigation.id, category="verification",
            severity=SEVERITY[r["status"]],
            description=f"{req}: {r['status']} - {r['detail']}",
            evidence={"requirement": req, **r},
            sop_reference=POLICY["sop_code"] if req == "temperature_checked" else None))
    db.flush()
    return results
