# ShiftHandover Guard: progress tracker

## Instructions for AI assistants
1. Read this file before changing code. The architecture wins on conflicts; report them.
2. Pick the first unchecked item under "Next tasks" unless the user says otherwise.
3. Mark something `[x]` only after running it. Record the command and result in the log.
4. After each session update status, next tasks and the log. Never write secrets here.
5. Keep these rules: the model cannot approve or execute; reports are immutable; SOP and report text are untrusted.

## Run
    cd backend
    pip install -r requirements.txt
    pytest
    uvicorn app.main:app --reload    # open http://127.0.0.1:8000
Set GEMINI_API_KEY as an environment variable for Gemini mode (.env is not auto-loaded). Without it, a fixed rule-based offline mode runs. The UI needs internet to load React.

## Status (written, NOT yet run: verify everything)
| Phase | State |
|---|---|
| 1. Backend foundation | Written |
| 2. Handover analysis | Written; facts only in Gemini mode |
| 3. Agent tools | Written; keyword SOP search |
| 4. Orchestration | Written; live Gemini untested |
| 5. Persistence | Written |
| 6. Human approval | Written; reviewer name only, no authentication |
| 7. React frontend | Written; single HTML file |
| 8. Testing and demo | 2 workflow tests; demo pending |
| UI Phase 1 (shell, Overview, 6 procedure pages) | Written; new GETs tested |
| UI Phase 2 (agent run replay) | Written; logs 1:1 verified |
| UI Phase 3 (agent investigation visualization) | Verified; replay 1:1 with persisted logs |
| UI Phase 4 (demo experience and final polish) | Verified; 30 pytest passed; E2E workflow check passed |

## Deviations from architecture
- Models, routes and tools are merged into fewer files; no repository or service layers yet.
- No migrations, per-tool timeouts or re-check of execution failures (FAILED state unused).
- No supplemental-information records.

## Next tasks
- [ ] Try UI Phase 1 acceptance in browser (8 routes, 4-row verification, verbatim close error)
- [ ] Walk through the demo in the browser (offline mode)
- [ ] Test with a real Gemini key
- [ ] Add mocked Gemini tests: invalid tool, bad arguments, tool error, max rounds, invalid final output
- [ ] Add tool, rule and validation unit tests
- [ ] Add per-tool timeouts and the FAILED execution state
- [ ] Split into repositories and services
- [ ] Demo video and README

## Decisions
- Backend default model: gemini-3.8-flash (override with GEMINI_MODEL).
- Offline mode exists for demos and tests only.

## Session log
- 2026-12-25: Initial MVP written. No code executed.
- 2026-12-25: Added Evidence table and `/investigations/{id}/evidence`; report/tool evidence saved. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 3 passed.
- 2026-12-25: Added simulated monitoring/inspection records (seeded for STORAGE-A, labelled simulated) and read-only `get_monitoring_inspection_records` tool used in Gemini and offline modes; saved as SIMULATED evidence. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 4 passed.
- 2026-12-25: Added deterministic verification engine (incident details, temperature vs SOP, post-incident recovery reading, inspection record; SATISFIED/MISSING/FAILED with evidence IDs), persisted as verification findings and exposed in investigation response; operator report/tasks cannot prove recovery or inspection. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 10 passed.
- 2026-12-25: Added persistent incidents linked across investigations, one transition function with append-only history, reviewer-only closure from READY_FOR_REVIEW after fresh requirement recheck; `POST /incidents/{id}/transition`, `GET /incidents/{id}`. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 15 passed.
- 2026-12-25: Added 4 seeded fictional/simulated scenarios (`GET /scenarios`), deterministic outcome transitions with incident checklist/reasons, and minimal scenario/checklist/reviewer Close UI. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 21 passed.
- 2026-12-25: Added nullable `incident_time` to handovers/seeds, engine-owned monitoring/inspection evidence collection on every verification, strict post-incident recovery/inspection checks, and fresh close recalculation persisted even on rejection. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 25 passed.
- 2026-12-25: Added UI_Plan.md: 3-phase frontend plan, per-step pages/routes (Overview, Intake, Run, Facts, Verification, Review, Closure, Demos), 5 new read-only GETs, demo reset dropped. No code changed; 25 passed.
- 2026-12-25: UI Phase 2: added js/replay.js step player (play/pause/next/prev, current-step arguments/result JSON, clickable insert-order list; ToolLog has no timestamps so no times shown) and Run.js now polls while RUNNING then renders Replay from the same /logs rows (1:1, nothing fabricated). `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 29 passed; temp-server check: /js/replay.js 200, 6 log rows in insert order.
- 2026-12-25: UI Phase 2 task 1: added frontend/js/styles.css design tokens dark/orange theme, components, stepper/timeline, responsive breakpoints; index.html links it instead of inline CSS. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 29 passed; check / 200, /js/styles.css 200.
- 2026-12-25: UI Phase 2 task 2: added shared Card, PrimaryButton, SecondaryButton, SectionHeader, PageHeader, MetricCard, EmptyState, LoadingState, ErrorState, ProgressIndicator, EvidenceCard, ChecklistItem in ui.js; Banner/Checklist/DemoButton use them. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 3: redesigned shell in ui.js (brand bar, icon nav, route context chip, Demo Mode badge from /health, footer disclaimer); app.js passes investigation/incident context. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 4: Overview hero + Start Demo Investigation, 4 API-derived metric cards (investigations, pending proposals, open incidents, completed), recent list with equipment/incident via existing GETs, system status from /health. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 5: redesigned Intake with PageHeader, Card, placeholders/hints, client validation matching backend limits, busy state and error/success feedback; submission endpoints unchanged. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 6: Run page uses PageHeader (id/handover/incident/status/summary), derived Facts→Verification→Review→Closure stepper from API state, incident status fetch, polling and Replay unchanged. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 7: Replay now renders /logs rows as clickable execution-order timeline with tool name, status badge, current-step arguments/result JSON; Prev/Play/Pause/Next kept, no timestamps added. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 8: Facts groups findings in EvidenceCards with SOP refs/related evidence; evidence cards show provenance chips (reported/retrieved/simulated/human-confirmed), source, status, observed time and JSON content. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 9: Verification shows overall SATISFIED/MISSING/FAILED banner and 4-requirement checklist with evidence IDs, loading/empty/error states; unresolved never styled as passed. `node --check` OK; pytest → 29 passed.
- 2026-12-25: UI Phase 2 task 10: Review shows summary, reviewer field, AI proposal cards (pending label, edit/approve/reject/create-task using existing endpoints), verification checklist and supporting evidence. `node --check` OK; pytest → 29 passed.
- 2026-12-26: UI Phase 3: verified existing replay.js/Run.js polling; added `/logs` 1:1 insertion-order test; live temp-server check `/js/replay.js` 200, 6 logs match DB by id. `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 30 passed; `node --check` OK.
- 2026-12-26: UI Phase 4: added demo.js Demo Mode banner/indicator, scenario cards with simulated labels/Investigate, one-click STORAGE-A demo via POST /handovers, Overview/Closure/a11y/responsive polish. `node --check` OK; `PYTHONPATH=. .venv_shiftguard/bin/pytest -q` → 30 passed; E2E TestClient check: 4 scenarios, STORAGE-A 4/4 SATISFIED, 5 simulated evidence rows, 6 logs, reviewer CLOSED, blocked close 409, assets 200.
