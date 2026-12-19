"""Local learning prototype for synthetic business-support tickets."""
from contextlib import contextmanager, asynccontextmanager
from pathlib import Path
import os
import sqlite3
from typing import Literal
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

Category = Literal["website", "delivery", "account", "other"]
Status = Literal["open", "resolved"]
EXAMPLES = {
 "website": ["website not loading", "broken home page link", "contact form fails", "product image missing on web page", "mobile layout does not fit", "website menu is outdated", "cannot submit website form"],
 "delivery": ["delivery order delayed", "restaurant delivery status wrong", "menu not syncing to delivery app", "courier pickup problem", "delivery order not received", "incorrect item in delivery order", "customer delivery address issue"],
 "account": ["cannot sign in to merchant portal", "account password reset", "account verification pending", "profile email update", "merchant account onboarding status", "login verification issue", "user access permission denied"],
 "other": ["general business question", "request opening hours", "office supplies needed", "schedule staff meeting", "need a general report", "feedback on customer service", "update store holiday hours"],
}
TEXT = [s for values in EXAMPLES.values() for s in values]
LABELS = [label for label, values in EXAMPLES.items() for _ in values]
MODEL = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression(random_state=42, max_iter=300))
MODEL.fit(TEXT, LABELS)

def suggest_category(description: str) -> dict:
    probs = MODEL.predict_proba([description])[0]
    index = int(probs.argmax())
    return {"category": str(MODEL.classes_[index]), "model_score": round(float(probs[index]), 3), "requires_human_review": True}

class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=8, max_length=1000)
    category: Category
class SuggestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    description: str = Field(min_length=8, max_length=1000)
class Suggestion(BaseModel):
    category: Category
    model_score: float = Field(ge=0, le=1)
    requires_human_review: bool
class Ticket(BaseModel):
    id: int
    title: str
    description: str
    category: Category
    status: Status
class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Status

@contextmanager
def connection(db_path: str):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def create_app(db_path: str | None = None) -> FastAPI:
    db_path = db_path or os.environ.get("OPSDESK_DB", str(Path(__file__).with_name("opsdesk.db")))
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with connection(db_path) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
                category TEXT NOT NULL CHECK(category IN ('website','delivery','account','other')),
                status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','resolved')))""")
        yield
    app = FastAPI(title="OpsDesk Local Portfolio API", version="1.0.0", lifespan=lifespan)
    app.mount("/static", StaticFiles(directory=Path(__file__).with_name("static")), name="static")
    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(Path(__file__).with_name("static") / "index.html")
    @app.get("/health")
    def health():
        with connection(db_path) as con:
            con.execute("SELECT 1")
        return {"status": "ok"}
    @app.post("/api/suggest", response_model=Suggestion)
    def suggest(body: SuggestRequest):
        return suggest_category(body.description)
    @app.post("/api/tickets", response_model=Ticket, status_code=201)
    def create_ticket(body: TicketCreate):
        with connection(db_path) as con:
            cursor = con.execute("INSERT INTO tickets (title,description,category) VALUES (?,?,?)", (body.title, body.description, body.category))
            row = con.execute("SELECT * FROM tickets WHERE id=?", (cursor.lastrowid,)).fetchone()
        return dict(row)
    @app.get("/api/tickets", response_model=list[Ticket])
    def list_tickets(status: Status | None = None, limit: int = Query(100, ge=1, le=200)):
        with connection(db_path) as con:
            if status:
                rows = con.execute("SELECT * FROM tickets WHERE status=? ORDER BY id DESC LIMIT ?", (status, limit)).fetchall()
            else:
                rows = con.execute("SELECT * FROM tickets ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]
    @app.patch("/api/tickets/{ticket_id}", response_model=Ticket)
    def update_ticket(ticket_id: int, body: StatusUpdate):
        with connection(db_path) as con:
            cursor = con.execute("UPDATE tickets SET status=? WHERE id=?", (body.status, ticket_id))
            if cursor.rowcount == 0:
                raise HTTPException(404, "Ticket not found")
            row = con.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
        return dict(row)
    return app

app = create_app()
