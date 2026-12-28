"""Weekly human quality-control queue for AI-generated publication analyses."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
import json


def pending_reviews(database, *, limit: int = 5, now: datetime | None = None):
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=7)).isoformat()
    with database.connect() as con:
        reviewed = con.execute("SELECT COUNT(*) FROM paper_reviews WHERE reviewed_at>=?", (since,)).fetchone()[0]
        remaining = max(0, min(limit, 5 - reviewed))
        if remaining == 0:
            return []
        rows = con.execute("""SELECT p.id, p.title, p.doi, a.analysis_json, a.evidence_scope,
            a.model_id, a.created_at FROM paper_analyses a JOIN papers p ON p.id=a.paper_id
            WHERE a.id=(SELECT MAX(a2.id) FROM paper_analyses a2 WHERE a2.paper_id=a.paper_id)
            AND p.user_feedback IS NULL AND a.created_at>=?
            ORDER BY a.created_at ASC LIMIT ?""", (since, remaining)).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["analysis"] = json.loads(item.pop("analysis_json"))
        result.append(item)
    return result


def review_progress(database, *, now: datetime | None = None):
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=7)).isoformat()
    with database.connect() as con:
        done = con.execute("SELECT COUNT(*) FROM paper_reviews WHERE reviewed_at>=?", (since,)).fetchone()[0]
    pending = pending_reviews(database, limit=5, now=now)
    return {"reviewed": done, "pending": len(pending), "target": 5}


def save_review(database, paper_id: int, verdict: str, note: str = ""):
    if verdict not in {"useful", "review_needed"}:
        raise ValueError("Le verdict doit être 'useful' ou 'review_needed'.")
    note = (note or "").strip()[:2000]
    payload = json.dumps({"verdict": verdict, "note": note}, ensure_ascii=False)
    with database.connect() as con:
        exists = con.execute("SELECT 1 FROM paper_analyses WHERE paper_id=?", (paper_id,)).fetchone()
        if not exists:
            raise ValueError("Aucune analyse à contrôler pour cette publication.")
        reviewed_at = datetime.now(timezone.utc).isoformat()
        con.execute("UPDATE papers SET user_feedback=? WHERE id=?", (payload, paper_id))
        con.execute("INSERT INTO paper_reviews(paper_id,verdict,note,reviewed_at) VALUES (?,?,?,?)",
                    (paper_id, verdict, note, reviewed_at))
