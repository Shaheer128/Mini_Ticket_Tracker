"""FastAPI entrypoint for the Mini Ticket Tracker."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi import status as http_status  # alias: neeche `status` naam query param ke liye free rahe

from app import db
from app.schemas import Priority, Status, TicketCreate, TicketOut, TicketUpdate

# `.env` se variables (jaise DB_PATH) load karo.
load_dotenv()

# DB file ka default path; `.env` mein DB_PATH na ho to "tickets.db".
DEFAULT_DB_PATH = Path(os.getenv("DB_PATH", "tickets.db"))


def create_app(db_path: Path | None = None) -> FastAPI:
    """Create a FastAPI app configured with the given SQLite database path (isolated for pytest)."""
    # Tests db_path dete hain (tmp_path), warna default use hoga.
    resolved_db = db_path or DEFAULT_DB_PATH
    if db_path is not None:
        db.init_db(resolved_db)

    # Server start par table banao (yield se pehle ka code startup par chalta hai).
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        db.init_db(resolved_db)
        yield

    application = FastAPI(title="Mini Ticket Tracker API", version="0.1.0", lifespan=lifespan)

    # App-wide setting: har endpoint isi se DB path leta hai.
    application.state.db_path = resolved_db

    # 1) Health check
    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    # 2) Tickets ki list. Optional filters: /tickets?status=open&priority=high
    #    Galat value (jaise status=abc) par FastAPI khud 422 deta hai.
    @application.get("/tickets", response_model=list[TicketOut])
    def get_tickets(status: Status | None = None, priority: Priority | None = None) -> list[dict]:
        return db.list_tickets(application.state.db_path, status, priority)

    # 3) Nayi ticket -> 201 Created
    @application.post("/tickets", response_model=TicketOut, status_code=http_status.HTTP_201_CREATED)
    def post_ticket(payload: TicketCreate) -> dict:
        # Sirf spaces wala title ("   ") yahan pakda jata hai.
        if not payload.title.strip():
            raise HTTPException(
                status_code=http_status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Title cannot be blank whitespace.",
            )
        return db.create_ticket(
            application.state.db_path,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
        )

    # 4) Ticket update (status aur/ya priority); ID na mile to 404
    @application.patch("/tickets/{ticket_id}", response_model=TicketOut)
    def patch_ticket(ticket_id: int, payload: TicketUpdate) -> dict:
        updated = db.update_ticket(
            application.state.db_path, ticket_id, payload.status, payload.priority
        )
        if updated is None:
            raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Ticket not found")
        return updated

    # 5) Ticket delete -> 204 No Content; ID na mile to 404
    @application.delete("/tickets/{ticket_id}", status_code=http_status.HTTP_204_NO_CONTENT)
    def delete_ticket(ticket_id: int) -> None:
        if not db.delete_ticket(application.state.db_path, ticket_id):
            raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    return application


# `uvicorn app.main:app --reload` isi instance ko load karta hai.
app = create_app()