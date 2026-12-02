# StudyFlow — Smart Study & Exam Management API

A local backend capstone by Rahul Thakur for engineering students to track subjects, exam dates, syllabus completion and downloadable preparation reports. This is the internship edition (v1.0), not a hosted production service. Swagger UI is the demonstration interface. No paid services, credit card or external API credentials are required.

## Start on Windows (Python 3.11 installed)

1. Double-click `setup.bat` (creates a virtual environment, installs dependencies and seeds sample data).
2. Double-click `run.bat`. Open http://127.0.0.1:8000/docs . Keep the terminal open; Ctrl+C stops the server.

Equivalent PowerShell commands:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Five-minute demo in Swagger UI

1. Expand **POST /auth/login**, click Try it out, enter `{"email":"demo@example.test","password":"StudyFlowDemo123!"}`, then Execute. Copy the `access_token` value. This is a public sample account, never use it for private data.
2. Click **Authorize**, paste the token and authorize.
3. Execute GET /subjects, GET /subjects/{sid}/topics and GET /progress to inspect seeded study data.
4. PATCH /topics/{tid} with `{"completed":true}` and inspect updated progress.
5. Execute POST /reports, check GET /reports/{jid} until completed, then download through GET /reports/{jid}/download.

## Five implemented program concepts (no swaps)

| Concept | Code location |
|---|---|
| API endpoints | `app/main.py`, `app/schemas.py` |
| Database | `app/db.py`, `app/service.py` |
| Authentication | `app/auth.py`, `app/main.py` |
| Background jobs | `app/jobs.py` |
| PDF reporting | `app/pdf.py`, report routes in `app/main.py` |

## Test

Run `test.bat` or `python -m pytest -q`. The review run completed with 9 passing tests in Python 3.13.5; repeat on your own Windows/Python 3.11 machine before final submission.

## Configuration and safety

The default SQLite database is stored in `data/`; generated PDFs are stored locally. Set `STUDYFLOW_DB` and optionally `STUDYFLOW_JWT_SECRET` in the shell. Never commit secrets. `.gitignore` excludes environment files, databases, reports, virtual environments and generated artifacts. This is a local demo bound to 127.0.0.1, not a production deployment.

## Capstone submission

Author: **Rahul Thakur**. Overview: [My 10x Solution - Rahul Thakur](My%2010x%20Solution%20-%20Rahul%20Thakur.md). Submit the public repository URL and overview document through the FlyRank portal; do not upload the source ZIP.
