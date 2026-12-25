# ShiftHandover Guard: progress tracker

## Instructions for AI assistants
1. Read this file and `architecture.md` before changing code. The architecture wins on conflicts; report them.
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

## Deviations from architecture
- Models, routes and tools are merged into fewer files; no repository or service layers yet.
- No migrations, per-tool timeouts or re-check of execution failures (FAILED state unused).
- No supplemental-information records.

## Next tasks
- [ ] Install, run pytest, fix failures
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
