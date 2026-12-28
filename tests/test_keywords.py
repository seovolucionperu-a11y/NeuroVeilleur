from neuroveilleur.database import Database
from neuroveilleur.collector import Collector

class FakeClient:
    def __init__(self):
        self.queries = []
    def search(self, query, from_year, per_page=100):
        self.queries.append(query)
        return []
    def normalize(self, work):
        raise AssertionError("No records expected")

def test_default_multilingual_keywords_seeded(tmp_path):
    db = Database(tmp_path / "test.sqlite")
    rows = db.list_keywords()
    assert len(rows) >= 25
    assert {r["language"] for r in rows} >= {"fr", "es", "en"}

def test_add_edit_disable_delete_keyword(tmp_path):
    db = Database(tmp_path / "test.sqlite")
    keyword_id = db.add_keyword("Synesthésies", "synesthesia", "en")
    assert "synesthesia" in db.query_terms()
    assert db.update_keyword(keyword_id, "Synesthésies", "sensory cross-activation", "en", False)
    assert "sensory cross-activation" not in db.query_terms()
    assert db.update_keyword(keyword_id, "Synesthésies", "sensory cross-activation", "en", True)
    assert "sensory cross-activation" in db.query_terms()
    assert db.delete_keyword(keyword_id)
    assert "sensory cross-activation" not in db.query_terms()

def test_collector_uses_current_database_vocabulary(tmp_path):
    db = Database(tmp_path / "test.sqlite")
    db.add_keyword("Nouveau thème", "new research term", "en")
    client = FakeClient()
    result = Collector(db, client=client).collect(from_year=2020)
    assert "new research term" in client.queries
    assert result["seen"] == 0

def test_keyword_duplicates_rejected_within_topic(tmp_path):
    db = Database(tmp_path / "test.sqlite")
    db.add_keyword("Test", "duplicate", "en")
    import sqlite3, pytest
    with pytest.raises(sqlite3.IntegrityError):
        db.add_keyword("Test", "DUPLICATE", "en")
