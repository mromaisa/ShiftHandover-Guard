# ShiftHandover Guard — Architecture

**Status:** In development  
**Project type:** Agentic AI operational shift-handover management system  
**Backend:** Python, FastAPI, SQLAlchemy, SQLite  
**LLM provider:** Google Gemini  
**Frontend:** React  
**Testing:** Pytest

---

## 1. Project Overview

ShiftHandover Guard is an AI-assisted operational handover system. It investigates incoming shift reports, identifies missing information and unresolved work, retrieves relevant Standard Operating Procedures (SOPs), evaluates operational risks, and prepares follow-up actions for human review.

The system is designed around a **single LLM-powered orchestrator with specialized tools**. The LLM can decide which permitted tools are relevant to an investigation. The application—not the LLM—executes those tools, enforces business rules, persists results, and controls consequential actions.

The system is decision support. It does not independently certify that an operation is safe or replace qualified personnel, facility procedures, or regulatory requirements.

### Core objectives

- Turn unstructured handover notes into structured, reviewable information.
- Detect missing or ambiguous information.
- Identify unresolved tasks and incidents.
- Retrieve relevant SOP passages and retain source references.
- Apply deterministic validation rules where possible.
- Generate evidence-backed findings and proposed follow-up actions.
- Require explicit human authorization before consequential actions are executed.
- Preserve an auditable record of investigations, tool calls, approvals, and outcomes.

---

## 2. Scope and MVP Scenario

The initial demonstration uses a fictional cold-storage facility.

Example handover:

> The temperature in Storage Unit A increased to 8°C. The cooling system was restarted and maintenance was informed. Everything else is fine.

The system should investigate rather than assume the issue is resolved. It may identify missing information such as the duration of the excursion, a verified current reading, and evidence of a post-restart inspection. It should retrieve the facility's configured temperature-excursion SOP, inspect existing maintenance tasks, and prepare a follow-up proposal if appropriate.

All thresholds and operational requirements must come from explicitly configured facility policies or SOPs. Demonstration data and SOPs must be labelled as fictional examples, not real regulatory guidance.

### MVP capabilities

1. Submit and retrieve handovers.
2. Extract structured facts from free-text reports.
3. Check for missing information.
4. Search a small SOP knowledge base.
5. Inspect existing tasks.
6. Apply deterministic validation rules.
7. Orchestrate permitted tools through Gemini function calling.
8. Persist findings and tool execution logs.
9. Create action proposals.
10. Approve or reject proposals through a human-controlled workflow.
11. Execute approved actions with duplicate-prevention safeguards.

### Out of scope for the MVP

- Live IoT or sensor integrations.
- Autonomous equipment control or maintenance execution.
- Multiple independent LLM agents.
- Voice transcription.
- Complex enterprise identity management.
- Multi-site analytics and production-grade deployment.
- Claims of regulatory compliance or guaranteed operational safety.

---

## 3. High-Level Architecture

```mermaid
flowchart TD
    U[Operator / Supervisor] --> FE[React Frontend]
    FE <--> API[FastAPI REST API]

    API --> HS[Handover Service]
    API --> IS[Investigation Service]
    API --> AS[Approval Service]

    HS --> HR[Handover Repository]
    IS --> AO[Agent Orchestrator]
    AS --> APR[Action Proposal Repository]

    AO <--> LLM[Google Gemini]
    AO --> TR[Tool Registry]

    TR --> SOP[ S OP Search Tool ]
    TR --> MI[Missing Information Tool]
    TR --> TI[Task Inspection Tool]
    TR --> RV[Deterministic Risk Validation Tool]

    SOP --> KB[SOP Knowledge Base]
    MI --> DB[(SQLite Database)]
    TI --> DB
    RV --> DB

    HR --> DB
    APR --> DB
    AO --> DB

    AS --> EX[Controlled Action Executor]
    EX --> DB
```

The architecture separates the user interface, HTTP API, application services, agent orchestration, domain tools, persistence, and action authorization.

### Main layers

| Layer | Responsibility |
|---|---|
| React frontend | Handover submission, investigation review, approval interface |
| FastAPI API | HTTP routing, request validation, dependency management |
| Services | Application workflow and business coordination |
| Agent orchestrator | LLM interaction, tool-call loop, investigation lifecycle |
| Tool layer | Narrow, allowlisted operations available to the agent |
| Repositories | Database reads and writes |
| Database | Durable application state and audit records |
| Action executor | Executes only validated and authorized proposals |

---

## 4. Technology Stack

| Component | Technology | Use |
|---|---|---|
| Frontend | React | Operator and supervisor interface |
| Backend | Python + FastAPI | REST API and application services |
| LLM | Google Gemini via `google-genai` | Structured extraction, reasoning, function calling |
| Database | SQLite | MVP persistence |
| ORM | SQLAlchemy 2.x | Database models and queries |
| Validation | Pydantic 2.x | Request, response, and structured-output validation |
| SOP retrieval | Keyword / TF-IDF initially | Retrieve relevant procedure passages |
| Testing | Pytest + HTTPX | Unit, API, and workflow tests |

SQLite is selected to reduce setup overhead for the prototype. The data-access layer should avoid unnecessary SQLite-specific assumptions so PostgreSQL can be adopted later. Schema changes should be managed through migrations as the project evolves.

---

## 5. Backend Project Structure

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   ├── api/
│   │   ├── handovers.py
│   │   ├── investigations.py
│   │   ├── approvals.py
│   │   └── tasks.py
│   ├── models/
│   │   ├── handover.py
│   │   ├── investigation.py
│   │   ├── finding.py
│   │   ├── sop.py
│   │   ├── task.py
│   │   ├── action_proposal.py
│   │   └── agent_tool_log.py
│   ├── schemas/
│   ├── repositories/
│   ├── services/
│   └── agents/
│       ├── orchestrator.py
│       ├── prompts.py
│       ├── tool_registry.py
│       └── tools/
│           ├── sop_search.py
│           ├── missing_info.py
│           ├── task_inspector.py
│           └── risk_validator.py
├── knowledge_base/
├── tests/
├── requirements.txt
└── .env.example

frontend/
README.md
architecture.md
```

The API layer should not contain raw database queries or LLM prompts. Services coordinate application workflows. Repositories encapsulate persistence. Agent tools expose narrow operations and should call appropriate services or repositories rather than bypassing application rules.

---

## 6. Data Model

The initial database contains the following entities.

### 6.1 Handover

Represents a submitted shift report.

Suggested fields:

- `id`
- `equipment_id`
- `shift_name`
- `outgoing_operator`
- `incoming_operator`
- `report`
- `current_temperature` (nullable)
- `incident_duration_minutes` (nullable)
- `status`
- `created_at`
- `updated_at`

A handover stores the original submitted information. Extracted or inferred information should not silently overwrite the original report.

### 6.2 Investigation

Represents one investigation attempt for a handover.

Suggested fields:

- `id`
- `handover_id` (foreign key)
- `status`
- `summary`
- `started_at`
- `completed_at`
- `error_message` (nullable)

A handover can have multiple investigations, allowing re-investigation after new information is supplied while preserving previous results.

### 6.3 Finding

Represents an issue or observation produced during an investigation.

Suggested fields:

- `id`
- `investigation_id` (foreign key)
- `category`
- `severity`
- `description`
- `evidence` (JSON)
- `sop_reference` (nullable)
- `created_at`

Findings should distinguish reported facts, retrieved evidence, deterministic validation results, and model-generated interpretations. Each finding should retain source references where available.

### 6.4 SOP

Represents a versioned operational procedure.

Suggested fields:

- `id`
- `code`
- `title`
- `content`
- `version`
- `source`
- `active`
- `created_at`

SOP retrieval should return relevant passages, not merely document titles. Findings should retain the SOP code, version, and passage used as evidence.

### 6.5 Task

Represents an existing or approved follow-up task.

Suggested fields:

- `id`
- `equipment_id`
- `title`
- `description`
- `status`
- `source_proposal_id` (nullable, unique where applicable)
- `created_at`
- `updated_at`

Task inspection is read-only for the agent. New tasks are created only through the controlled action-execution path.

### 6.6 ActionProposal

Represents an action suggested by an investigation.

Suggested fields:

- `id`
- `investigation_id` (foreign key)
- `action_type`
- `title`
- `description`
- `payload` (JSON)
- `status`
- `reviewed_by` (nullable)
- `reviewed_at` (nullable)
- `execution_result` (nullable JSON)
- `created_at`
- `updated_at`

An action proposal is not an executed action. Approval and execution must be recorded explicitly.

### 6.7 AgentToolLog

Records each tool request and its outcome.

Suggested fields:

- `id`
- `investigation_id` (foreign key)
- `tool_name`
- `arguments` (JSON)
- `result` (JSON, with sensitive information appropriately excluded)
- `status`
- `error_message` (nullable)
- `created_at`

Tool logs support debugging, transparency, and the investigation timeline.

### Entity relationships

```mermaid
erDiagram
    HANDOVER ||--o{ INVESTIGATION : has
    INVESTIGATION ||--o{ FINDING : produces
    INVESTIGATION ||--o{ ACTION_PROPOSAL : prepares
    INVESTIGATION ||--o{ AGENT_TOOL_LOG : records
    ACTION_PROPOSAL ||--o| TASK : creates

    HANDOVER {
        int id PK
        string equipment_id
        string shift_name
        text report
        string status
    }

    INVESTIGATION {
        int id PK
        int handover_id FK
        string status
        text summary
    }

    FINDING {
        int id PK
        int investigation_id FK
        string category
        string severity
        json evidence
    }

    SOP {
        int id PK
        string code
        string version
        text content
    }

    ACTION_PROPOSAL {
        int id PK
        int investigation_id FK
        string action_type
        json payload
        string status
    }

    AGENT_TOOL_LOG {
        int id PK
        int investigation_id FK
        string tool_name
        json arguments
        json result
    }

    TASK {
        int id PK
        string equipment_id
        string status
        int source_proposal_id FK
    }
```

---

## 7. Agent Architecture

### 7.1 Single orchestrator

The project uses one LLM-powered orchestrator. It receives an investigation goal, handover context, and descriptions of permitted tools.

The model can request one or more tools based on the available context. The backend validates each request, executes the corresponding Python function, records the result, and returns the result to Gemini for further reasoning.

This is a tool-using agent, not a collection of independent agents exchanging generated messages.

### 7.2 Agent execution loop

```mermaid
flowchart TD
    A[Start investigation] --> B[Load handover and context]
    B --> C[Send context and tool definitions to Gemini]
    C --> D{Gemini requests a tool?}
    D -- Yes --> E[Validate tool name and arguments]
    E --> F[Execute allowlisted Python tool]
    F --> G[Persist tool request and result]
    G --> H[Return result to Gemini]
    H --> C
    D -- No --> I[Validate structured final assessment]
    I --> J[Persist findings and proposals]
    J --> K[Complete investigation]
    E -- Invalid --> L[Reject tool request and log failure]
    L --> H
    C --> M{Iteration or time limit reached?}
    M -- Yes --> N[Stop safely and mark incomplete]
```

The orchestrator must enforce:

- A maximum number of tool-call rounds.
- Tool-name allowlisting.
- Argument validation.
- Per-tool timeouts and error handling.
- Structured output validation.
- Investigation state transitions.
- Logging of tool calls and results.
- Safe termination when limits are reached.

The model must not receive direct database credentials or unrestricted access to Python, the filesystem, shell commands, or arbitrary network operations.

### 7.3 Specialized tools

| Tool | Responsibility | Access |
|---|---|---|
| `search_sop` | Retrieve relevant SOP passages | Read-only |
| `check_missing_information` | Identify absent or ambiguous required information | Read-only |
| `get_open_tasks` | Find unresolved tasks for relevant equipment | Read-only |
| `validate_temperature` | Apply configured threshold and policy checks | Read-only |
| `prepare_followup_action` | Prepare a structured action proposal | Proposal creation only |

Tool descriptions should clearly specify their purpose, parameters, return format, and restrictions.

Deterministic operations should remain in Python. For example, a numeric threshold comparison should not rely on the LLM's arithmetic.

### 7.4 Investigation output

The orchestrator should produce a validated structured assessment containing:

- Extracted facts.
- Missing information.
- Unresolved tasks.
- Relevant SOP references and passages.
- Risk observations and their supporting evidence.
- Recommended follow-up actions.
- Uncertainties and items requiring human review.

The final assessment must distinguish facts supplied by the operator from retrieved evidence and model-generated interpretation.

---

## 8. SOP Knowledge Base

The initial knowledge base contains a small set of fictional, versioned SOP documents relevant to the cold-storage demonstration.

Initial retrieval can use keyword matching or TF-IDF. Semantic embeddings and vector search can be considered later if the initial retrieval method is insufficient.

A retrieval result should contain:

- SOP identifier and version.
- Matching passage.
- Relevance score or matching rationale.
- Source location or section.

The retrieved passage is supplied to the orchestrator as reference material. The LLM should not invent SOP requirements or treat arbitrary document content as executable instructions.

SOP content is data, not trusted system instructions. Retrieved documents must not be allowed to override the agent's system prompt, tool permissions, or application policies.

---

## 9. Human-in-the-Loop Action Workflow

The agent may prepare actions but cannot authorize them.

### Action lifecycle

```mermaid
stateDiagram-v2
    [*] --> PENDING_APPROVAL
    PENDING_APPROVAL --> APPROVED
    PENDING_APPROVAL --> REJECTED
    APPROVED --> EXECUTED
    APPROVED --> FAILED
    REJECTED --> [*]
    EXECUTED --> [*]
    FAILED --> [*]
```

### Approval rules

1. The orchestrator creates a proposal with a `PENDING_APPROVAL` status.
2. The frontend presents the proposal, evidence, and reason for recommendation.
3. An authorized human can approve, edit, or reject it.
4. The backend independently verifies the proposal is pending and the reviewer is authorized.
5. The system records the decision and reviewer.
6. Execution occurs only after approval and validation.
7. Execution is idempotent: retrying must not create duplicate tasks.
8. The execution result is persisted.

Approval and execution are separate operations. The LLM cannot call an approval or unrestricted execution tool.

For the prototype, authentication and reviewer identity may be simplified, but the approval boundary must still be enforced by backend logic. A production deployment would require authenticated users, role-based authorization, and stronger audit controls.

---

## 10. API Design

Proposed REST endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/v1/handovers` | Submit handover |
| `GET` | `/api/v1/handovers` | List handovers |
| `GET` | `/api/v1/handovers/{id}` | Retrieve handover |
| `POST` | `/api/v1/handovers/{id}/investigate` | Start investigation |
| `GET` | `/api/v1/investigations/{id}` | Retrieve investigation |
| `GET` | `/api/v1/investigations/{id}/logs` | Retrieve agent tool trace |
| `GET` | `/api/v1/actions/pending` | List pending proposals |
| `POST` | `/api/v1/actions/{id}/approve` | Approve proposal |
| `POST` | `/api/v1/actions/{id}/reject` | Reject proposal |
| `POST` | `/api/v1/actions/{id}/execute` | Execute approved proposal |
| `GET` | `/health` | Health check |

Long-running investigations should not block an HTTP request indefinitely. The MVP can use a background execution mechanism, with investigation status persisted so the frontend can poll for progress. A production system may use a durable job queue.

---

## 11. Frontend Architecture

The React frontend has three primary workflow screens.

### 11.1 Handover submission

- Equipment and shift information.
- Outgoing and incoming operator fields.
- Structured measurements where available.
- Free-text report.
- Submission confirmation.

### 11.2 Investigation report

- Investigation status.
- Extracted facts.
- Missing information.
- Unresolved tasks.
- Risk observations.
- SOP evidence.
- Agent execution timeline.
- Recommended follow-up actions.

### 11.3 Supervisor review

- Proposed action and rationale.
- Supporting evidence.
- Edit, approve, and reject controls.
- Execution status and result.

The interface should clearly distinguish reported facts, AI interpretations, deterministic validation results, and human decisions.

---

## 12. Reliability, Security, and Guardrails

| Risk | Mitigation |
|---|---|
| Invalid model output | Pydantic structured-output validation |
| Unknown tool requested | Allowlisted tool registry |
| Invalid tool arguments | Schema validation before execution |
| Endless tool calls | Maximum iteration and time limits |
| Tool failure | Exception handling and persisted failure logs |
| Unsupported conclusions | Evidence references and uncertainty fields |
| Prompt injection in reports or SOPs | Treat user and retrieved content as untrusted data |
| Duplicate action execution | Idempotency and unique proposal-to-task association |
| Unauthorized action | Backend approval and permission checks |
| Incorrect clearance | Deterministic rules and required human sign-off |
| Lost investigation history | Persisted investigation and tool logs |

Additional principles:

- Never expose API keys in frontend code or source control.
- Load Gemini credentials from backend environment configuration.
- Do not log secrets or unnecessary sensitive personal information.
- Use parameterized ORM queries.
- Validate all incoming API requests.
- Keep the original handover report immutable after submission; record corrections or supplemental information separately.
- Do not claim that an LLM-generated risk label is a certified safety assessment.

---

## 13. Testing Strategy

### Unit tests

Test individual components independently:

- Handover schema validation.
- Repository operations.
- Missing-information checks.
- SOP retrieval.
- Task inspection.
- Deterministic risk rules.
- Proposal state transitions.
- Idempotent task creation.

### Agent tests

Mock Gemini responses to test:

- Valid tool-call requests.
- Multiple sequential tool calls.
- Invalid tool names.
- Invalid arguments.
- Tool execution errors.
- Maximum iteration handling.
- Invalid final structured output.

### Integration tests

Test the complete workflow:

1. Submit a handover.
2. Start an investigation.
3. Verify the orchestrator uses the relevant tools.
4. Confirm findings and tool logs are persisted.
5. Confirm an action proposal is created.
6. Reject a proposal and verify no task is created.
7. Approve another proposal.
8. Execute it and verify exactly one task is created.
9. Retry execution and verify no duplicate task is created.

The MVP should include at least one complete successful scenario and tests for rejection and failure paths.

---

## 14. Implementation Roadmap

| Phase | Deliverable | Status |
|---|---|---|
| 1. Backend foundation | FastAPI, SQLAlchemy, SQLite, handover CRUD, initial models | In progress |
| 2. Handover analysis | Gemini structured extraction and missing-information assessment | Planned |
| 3. Agent tools | SOP search, task inspection, deterministic validation | Planned |
| 4. Orchestration | Gemini function calling, tool registry, execution loop | Planned |
| 5. Investigation persistence | Findings, investigation records, tool logs | Planned |
| 6. Human approval | Proposal review, authorization, controlled execution | Planned |
| 7. React frontend | Submission, investigation, supervisor review screens | Planned |
| 8. Testing and demo | End-to-end workflow, documentation, demonstration video | Planned |

---

## 15. Definition of Done for the MVP

The project is ready for demonstration when a reviewer can:

1. Submit an operational handover.
2. See the handover saved in the database.
3. Start an investigation.
4. Observe Gemini request relevant tools.
5. See actual tool results and retrieved SOP evidence.
6. Review missing information and risk observations.
7. Inspect the generated action proposal.
8. Approve or reject the proposal.
9. Verify that only an approved proposal can create a follow-up task.
10. Inspect the persisted investigation and action history.

A successful demonstration should show one complete scenario from handover submission through investigation and human-authorized task creation.

---

## 16. Future Extensions

Possible extensions beyond the MVP include:

- PostgreSQL migration.
- Semantic SOP retrieval using embeddings.
- Multiple facilities and configurable operational policies.
- Authentication and role-based access control.
- Integration with maintenance-management systems.
- Sensor and IoT data ingestion.
- Durable background job processing.
- Investigation replay and re-evaluation.
- More advanced audit and monitoring capabilities.

These are future possibilities, not dependencies for the initial prototype.

---

## 17. Core Architectural Principle

**ShiftHandover Guard separates AI reasoning from application authority.**

Gemini interprets handover information and requests permitted tools. Python executes validated operations. Deterministic business logic enforces rules. The database preserves evidence and decisions. A human authorizes consequential actions.

This separation is the foundation of the system's agentic workflow, reliability, and auditability.
