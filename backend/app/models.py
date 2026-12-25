from datetime import datetime, timezone
from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped as M, mapped_column as col
from .database import Base

now = lambda: datetime.now(timezone.utc)

class Row:
    id: M[int] = col(primary_key=True)
    created_at: M[datetime] = col(default=now)
    def dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

class Handover(Row, Base):
    __tablename__ = "handovers"
    equipment_id: M[str]; shift_name: M[str]; outgoing_operator: M[str]; incoming_operator: M[str]; report: M[str]
    incident_time: M[datetime | None]
    current_temperature: M[float | None]; incident_duration_minutes: M[int | None]
    status: M[str] = col(default="SUBMITTED")

class Investigation(Row, Base):
    __tablename__ = "investigations"
    handover_id: M[int] = col(ForeignKey("handovers.id"))
    status: M[str] = col(default="RUNNING")
    summary: M[str] = col(default="")
    completed_at: M[datetime | None]; error_message: M[str | None]

class Incident(Row, Base):
    __tablename__ = "incidents"
    equipment_id: M[str]
    status: M[str] = col(default="REPORTED")
    updated_at: M[datetime] = col(default=now)
    closed_by: M[str | None]; closed_at: M[datetime | None]

class IncidentTransition(Row, Base):
    __tablename__ = "incident_transitions"
    incident_id: M[int] = col(ForeignKey("incidents.id"))
    from_state: M[str]; to_state: M[str]
    actor: M[str]; actor_role: M[str]
    reason: M[str | None]
    requirements: M[dict | None] = col(JSON)

class IncidentInvestigation(Row, Base):
    __tablename__ = "incident_investigations"
    incident_id: M[int] = col(ForeignKey("incidents.id"))
    investigation_id: M[int] = col(ForeignKey("investigations.id"), unique=True)

class Finding(Row, Base):
    __tablename__ = "findings"
    investigation_id: M[int] = col(ForeignKey("investigations.id"))
    category: M[str]; severity: M[str]; description: M[str]
    evidence: M[dict] = col(JSON); sop_reference: M[str | None]

class Evidence(Row, Base):
    __tablename__ = "evidence"
    investigation_id: M[int] = col(ForeignKey("investigations.id"))
    type: M[str]; source: M[str]; verification_status: M[str]
    content: M[dict] = col(JSON)
    observed_at: M[datetime]; recorded_at: M[datetime] = col(default=now)
    sop_version: M[str | None]

class ToolLog(Row, Base):
    __tablename__ = "agent_tool_logs"
    investigation_id: M[int] = col(ForeignKey("investigations.id"))
    tool_name: M[str]; arguments: M[dict] = col(JSON); result: M[dict] = col(JSON); status: M[str]

class Proposal(Row, Base):
    __tablename__ = "action_proposals"
    investigation_id: M[int] = col(ForeignKey("investigations.id"))
    action_type: M[str] = col(default="CREATE_TASK")
    title: M[str]; description: M[str]
    status: M[str] = col(default="PENDING_APPROVAL")
    reviewed_by: M[str | None]; reviewed_at: M[datetime | None]
    execution_result: M[dict | None] = col(JSON)

class Task(Row, Base):
    __tablename__ = "tasks"
    equipment_id: M[str]; title: M[str]; description: M[str]
    status: M[str] = col(default="OPEN")
    source_proposal_id: M[int | None] = col(ForeignKey("action_proposals.id"), unique=True)

class MonitoringRecord(Row, Base):
    __tablename__ = "monitoring_records"
    equipment_id: M[str]; recorded_at: M[datetime]; metric: M[str]
    value: M[float]; unit: M[str]; status: M[str]
    simulated: M[bool] = col(default=True)

class InspectionRecord(Row, Base):
    __tablename__ = "inspection_records"
    equipment_id: M[str]; inspected_at: M[datetime]; inspector: M[str]
    summary: M[str]; result: M[str]
    simulated: M[bool] = col(default=True)
