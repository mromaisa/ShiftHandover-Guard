from datetime import timedelta
from sqlalchemy import select
from . import models as m

SCENARIOS = (
    {
        "key": "missing-evidence",
        "equipment_id": "DEMO-MISSING-EVIDENCE",
        "title": "Missing evidence",
        "description": "Fictional simulated scenario: complete handover details, but no monitoring or inspection evidence.",
        "report": "Fictional demo handover: Temperature rose to 8 C and cooling was restarted. No post-restart records are available.",
        "current_temperature": 4.6,
        "incident_duration_minutes": 30,
        "incident_time": -60,
        "monitoring": (),
        "inspections": (),
    },
    {
        "key": "verified-recovery",
        "equipment_id": "DEMO-VERIFIED-RECOVERY",
        "title": "Verified recovery",
        "description": "Fictional simulated scenario: post-incident monitoring and inspection evidence satisfy the SOP checks.",
        "report": "Fictional demo handover: Temperature rose to 8 C and cooling was restarted. Monitoring and inspection records are available.",
        "current_temperature": 4.6,
        "incident_duration_minutes": 30,
        "incident_time": -180,
        "monitoring": ((-180, 8.5, "ALARM"), (-60, 4.2, "OK")),
        "inspections": ((-30, "Post-restart check", "PASS"),),
    },
    {
        "key": "missing-duration",
        "equipment_id": "DEMO-MISSING-DURATION",
        "title": "Missing duration",
        "description": "Fictional simulated scenario: evidence is present, but the incident duration was not reported.",
        "report": "Fictional demo handover: Temperature rose to 8 C and cooling was restarted. Duration was not recorded.",
        "current_temperature": 4.6,
        "incident_duration_minutes": None,
        "incident_time": -180,
        "monitoring": ((-180, 8.5, "ALARM"), (-60, 4.2, "OK")),
        "inspections": ((-30, "Post-restart check", "PASS"),),
    },
    {
        "key": "monitoring-contradicts-operator",
        "equipment_id": "DEMO-MONITORING-CONTRADICTION",
        "title": "Monitoring contradicts operator",
        "description": "Fictional simulated scenario: operator reports 4 C, but post-incident monitoring remains above the SOP limit.",
        "report": "Fictional demo handover: Temperature rose to 8 C, cooling was restarted, and operator reports a current temperature of 4 C.",
        "current_temperature": 4.0,
        "incident_duration_minutes": 30,
        "incident_time": -180,
        "monitoring": ((-180, 8.5, "ALARM"), (-60, 7.2, "ALARM")),
        "inspections": ((-30, "Post-restart check", "PASS"),),
    },
)


def seed_scenarios(db):
    current = m.now()
    for spec in SCENARIOS:
        existing = db.scalar(select(m.Handover).where(
            m.Handover.equipment_id == spec["equipment_id"]).order_by(m.Handover.id))
        if existing:
            if existing.incident_time is None:
                existing.incident_time = existing.created_at + timedelta(minutes=spec["incident_time"])
            continue
        db.add(m.Handover(
            equipment_id=spec["equipment_id"],
            shift_name="Demo shift",
            outgoing_operator="Demo operator",
            incoming_operator="Demo incoming operator",
            report=spec["report"],
            incident_time=current + timedelta(minutes=spec["incident_time"]),
            current_temperature=spec["current_temperature"],
            incident_duration_minutes=spec["incident_duration_minutes"],
        ))
        for minutes, value, status in spec["monitoring"]:
            db.add(m.MonitoringRecord(
                equipment_id=spec["equipment_id"],
                recorded_at=current + timedelta(minutes=minutes),
                metric="temperature_c",
                value=value,
                unit="C",
                status=status,
                simulated=True,
            ))
        for minutes, summary, result in spec["inspections"]:
            db.add(m.InspectionRecord(
                equipment_id=spec["equipment_id"],
                inspected_at=current + timedelta(minutes=minutes),
                inspector="Demo technician",
                summary=summary,
                result=result,
                simulated=True,
            ))


def list_scenarios(db):
    out = []
    for spec in SCENARIOS:
        handover = db.scalar(select(m.Handover).where(
            m.Handover.equipment_id == spec["equipment_id"]).order_by(m.Handover.id))
        out.append({
            "key": spec["key"],
            "title": spec["title"],
            "description": spec["description"],
            "equipment_id": spec["equipment_id"],
            "handover_id": handover.id if handover else None,
            "simulated": True,
        })
    return out
