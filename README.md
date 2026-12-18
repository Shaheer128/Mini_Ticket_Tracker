# Mini Task/Ticket Tracker

A small ticket tracker built with FastAPI, SQLite, Pydantic, Streamlit and pytest.

## Features
- FastAPI + SQLite backend: create, list, update (status/priority) and delete tickets
- Filter `GET /tickets` by `status` and/or `priority`
- Pydantic validation: empty title or invalid priority/status returns 422
- Streamlit UI: create tickets, view them with formatted timestamps, update status, delete
- pytest suite using `tmp_path` (tests never touch the real `tickets.db`)

## Install
```bash
python -m venv .venv
source .venv/bin/activate        # Windows CMD: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```

## Run the API
```bash
uvicorn app.main:app --reload
```
Swagger docs: http://127.0.0.1:8000/docs

## Run the UI (second terminal, activate `.venv` first)
```bash
streamlit run ui/streamlit_app.py
```
UI: http://localhost:8501

## Run tests
```bash
pytest -v
```

## API Endpoints
| Method | Path | Description |
|---|---|---|
| GET | /health | Health check |
| GET | /tickets | List tickets (optional `?status=` and `?priority=`) |
| POST | /tickets | Create a ticket (201) |
| PATCH | /tickets/{id} | Update status and/or priority (404 if missing) |
| DELETE | /tickets/{id} | Delete a ticket (204, 404 if missing) |

## Notes
- `.env`, `.venv/` and `*.db` are ignored by Git.
- Timestamps are stored in UTC.