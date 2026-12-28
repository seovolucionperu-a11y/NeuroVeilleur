import json
from datetime import datetime, timezone
from neuroveilleur.database import Database
from neuroveilleur.quality_control import pending_reviews, review_progress, save_review


def seed(db, title="Étude A"):
    p = dict(doi="10.1234/a", title=title, abstract="Résumé", publication_date="2026-12-20", year=2026, authors="A", journal="J", landing_page="https://doi.org/10.1234/a", pdf_url=None)
    db.add_paper(p)
    paper = db.recent_papers(1)[0]
    payload = {"relevance_score": 8, "relevance_rationale": "Sujet pertinent", "authors_findings": ["Résultat"], "limitations_reported": [], "ai_interpretations": [], "hypotheses": [], "evidence_quotes": [], "uncertainties": []}
    with db.connect() as con:
        con.execute("INSERT INTO paper_analyses(paper_id,model_id,prompt_version,evidence_scope,analysis_json,created_at) VALUES(?,?,?,?,?,?)", (paper["id"], "fake-model", "1", "abstract", json.dumps(payload), datetime.now(timezone.utc).isoformat()))
    return paper["id"]


def test_quality_queue_and_review_persistence(tmp_path):
    db = Database(tmp_path / "qc.sqlite")
    paper_id = seed(db)
    queue = pending_reviews(db)
    assert len(queue) == 1 and queue[0]["analysis"]["relevance_score"] == 8
    save_review(db, paper_id, "review_needed", "Citation à vérifier")
    assert pending_reviews(db) == []
    assert review_progress(db)["reviewed"] == 1
    with db.connect() as con:
        row = con.execute("SELECT verdict,note FROM paper_reviews").fetchone()
    assert tuple(row) == ("review_needed", "Citation à vérifier")


def test_review_rejects_invalid_verdict(tmp_path):
    db = Database(tmp_path / "qc.sqlite")
    paper_id = seed(db)
    import pytest
    with pytest.raises(ValueError):
        save_review(db, paper_id, "maybe")


def test_weekly_quality_control_is_capped_at_five(tmp_path):
    db = Database(tmp_path / "qc.sqlite")
    ids = [seed(db, f"Étude {i}") for i in range(6)]
    for paper_id in ids[:5]:
        save_review(db, paper_id, "useful")
    assert pending_reviews(db, limit=5) == []
