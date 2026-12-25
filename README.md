# ShiftHandover Guard (MVP)

Needs Python 3.10+.

    cd backend
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

Open http://127.0.0.1:8000 (internet is needed to load React).
Run tests with `pytest` (or `python -m pytest`) inside `backend/`.

For Gemini mode, set the GEMINI_API_KEY environment variable before starting.
Without it, fixed offline rules are used instead of AI.

See PROGRESS.md for status and known gaps.
