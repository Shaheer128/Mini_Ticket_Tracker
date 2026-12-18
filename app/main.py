"""FastAPI entrypoint for the Mini Ticket Tracker starter repo."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status

from app import db
from app.schemas import TicketCreate, TicketOut, TicketUpdate

# `.env` file se variables (jaise DB_PATH) load karo, os.getenv() se pehle.
# Load variables from `.env` before calling `os.getenv(...)`.
load_dotenv()

# Database file ka default path. `.env` mein DB_PATH na ho to "tickets.db" use hoga.
DEFAULT_DB_PATH = Path(os.getenv("DB_PATH", "tickets.db"))


def create_app(db_path: Path | None = None) -> FastAPI:
    """Create a FastAPI app configured with the given SQLite database path (isolated for pytest)."""
    # Agar tests ne db_path diya (tmp_path) to wo use karo, warna default.
    resolved_db = db_path or DEFAULT_DB_PATH
    if db_path is not None:
        db.init_db(resolved_db)

    # lifespan: server start hone par table banata hai (yield se pehle wala code).
    # Runs once at startup; code after `yield` would run at shutdown.
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        db.init_db(resolved_db)
        yield

    application = FastAPI(title="Mini Ticket Tracker API", version="0.1.0", lifespan=lifespan)

    # App-wide setting: har endpoint is se pata karta hai kaunsi DB file use karni hai.
    application.state.db_path = resolved_db

    # 1) Health check: server zinda hai ya nahi.
    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    # 2) Saari tickets ki list (newest first).
    @application.get("/tickets", response_model=list[TicketOut])
    def get_tickets() -> list[dict]:
        return db.list_tickets(application.state.db_path)

    # 3) Nayi ticket banao -> 201 Created.
    @application.post("/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
    def post_ticket(payload: TicketCreate) -> dict:
        # Pydantic (TicketCreate) pehle hi empty title, galat priority par 422 de chuka hota hai.
        # Yeh extra check sirf "   " (sirf spaces) wale title ke liye hai.
        if not payload.title.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Title cannot be blank whitespace.",
            )
        return db.create_ticket(
            application.state.db_path,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
        )

    # 4) Ticket update karo (status aur/ya priority).
    @application.patch("/tickets/{ticket_id}", response_model=TicketOut)
    def patch_ticket(ticket_id: int, payload: TicketUpdate) -> dict:
        # ticket_id URL se aata hai, payload JSON body se (already validated).
        updated = db.update_ticket(
            application.state.db_path, ticket_id, payload.status, payload.priority
        )

        # ID database mein nahi mili -> 404 Not Found.
        if updated is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

        return updated

    return application


# Default app instance: `uvicorn app.main:app --reload` isi ko load karta hai.
app = create_app()