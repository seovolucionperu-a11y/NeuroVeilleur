from pathlib import Path
import sqlite3
from contextlib import contextmanager
from .config import APP_DIR

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS papers (
 id INTEGER PRIMARY KEY, doi TEXT UNIQUE, title TEXT NOT NULL, abstract TEXT,
 publication_date TEXT, year INTEGER, authors TEXT, journal TEXT, landing_page TEXT,
 pdf_url TEXT, source TEXT NOT NULL DEFAULT 'OpenAlex', collected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 relevance REAL, relevance_reason TEXT, evidence_level TEXT, analysis_status TEXT NOT NULL DEFAULT 'pending',
 fulltext_path TEXT, user_feedback TEXT, fulltext_status TEXT NOT NULL DEFAULT 'not_requested',
 fulltext_chars INTEGER, fulltext_pages INTEGER, fulltext_error TEXT
);
CREATE TABLE IF NOT EXISTS paper_analyses (
 id INTEGER PRIMARY KEY, paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
 model_id TEXT NOT NULL, prompt_version TEXT NOT NULL, evidence_scope TEXT NOT NULL,
 analysis_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analysis_paper ON paper_analyses(paper_id, id);
CREATE TABLE IF NOT EXISTS topics (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS keyword_terms (
 id INTEGER PRIMARY KEY,
 topic TEXT NOT NULL,
 term TEXT NOT NULL COLLATE NOCASE,
 language TEXT NOT NULL DEFAULT 'mul',
 enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(topic, term)
);
CREATE INDEX IF NOT EXISTS idx_keyword_enabled ON keyword_terms(enabled, topic);
CREATE TABLE IF NOT EXISTS paper_topics (
 paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
 topic_id INTEGER NOT NULL REFERENCES topics(id), score REAL NOT NULL,
 PRIMARY KEY(paper_id, topic_id));
CREATE TABLE IF NOT EXISTS runs (
 id INTEGER PRIMARY KEY, started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 finished_at TEXT, status TEXT NOT NULL, details TEXT);
CREATE INDEX IF NOT EXISTS idx_papers_year ON papers(year);
CREATE INDEX IF NOT EXISTS idx_papers_relevance ON papers(relevance);
CREATE TABLE IF NOT EXISTS semantic_vectors (
 paper_id INTEGER PRIMARY KEY REFERENCES papers(id) ON DELETE CASCADE,
 model_id TEXT NOT NULL, dimensions INTEGER NOT NULL, vector_json TEXT NOT NULL,
 source_chars INTEGER NOT NULL, indexed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_semantic_model ON semantic_vectors(model_id);
CREATE TABLE IF NOT EXISTS paper_reviews (
 id INTEGER PRIMARY KEY, paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
 verdict TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', reviewed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reviews_date ON paper_reviews(reviewed_at);
"""

class Database:
    def __init__(self, path: Path | None = None):
        self.path = path or APP_DIR / "neuroveilleur.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as con:
            con.executescript(SCHEMA)
            # Forward-compatible schema upgrades for existing user databases.
            columns = {row[1] for row in con.execute("PRAGMA table_info(papers)")}
            upgrades = {"fulltext_status": "TEXT NOT NULL DEFAULT 'not_requested'", "fulltext_chars": "INTEGER", "fulltext_pages": "INTEGER", "fulltext_error": "TEXT"}
            for name, declaration in upgrades.items():
                if name not in columns:
                    con.execute(f"ALTER TABLE papers ADD COLUMN {name} {declaration}")
            # Seed the editable multilingual vocabulary only when the table is empty.
            if con.execute("SELECT COUNT(*) FROM keyword_terms").fetchone()[0] == 0:
                from .topics import TOPICS, infer_language
                for topic, terms in TOPICS.items():
                    for term in terms:
                        con.execute(
                            "INSERT OR IGNORE INTO keyword_terms(topic,term,language,enabled) VALUES(?,?,?,1)",
                            (topic, term, infer_language(term)),
                        )

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def add_paper(self, paper: dict) -> bool:
        with self.connect() as con:
            cur = con.execute("""INSERT OR IGNORE INTO papers
                (doi,title,abstract,publication_date,year,authors,journal,landing_page,pdf_url)
                VALUES (:doi,:title,:abstract,:publication_date,:year,:authors,:journal,:landing_page,:pdf_url)""", paper)
            return cur.rowcount == 1

    def get_paper(self, paper_id: int):
        with self.connect() as con:
            row = con.execute("SELECT * FROM papers WHERE id=?", (paper_id,)).fetchone()
        return row

    def count_papers(self) -> int:
        with self.connect() as con:
            return con.execute("SELECT COUNT(*) FROM papers").fetchone()[0]

    def recent_papers(self, limit=100):
        with self.connect() as con:
            return con.execute("SELECT * FROM papers ORDER BY publication_date DESC LIMIT ?", (limit,)).fetchall()

    def papers_requiring_ocr(self, limit: int = 30):
        with self.connect() as con:
            return con.execute("SELECT * FROM papers WHERE fulltext_status='ocr_required' AND fulltext_path IS NOT NULL ORDER BY relevance DESC LIMIT ?", (limit,)).fetchall()

    def papers_requiring_fulltext(self, threshold: float = 6.0, limit: int = 50):
        with self.connect() as con:
            return con.execute("SELECT * FROM papers WHERE relevance >= ? AND fulltext_status IN ('not_requested','retry') ORDER BY relevance DESC LIMIT ?", (threshold, limit)).fetchall()

    def update_fulltext(self, paper_id: int, *, status: str, path=None, chars=None, pages=None, error=None):
        with self.connect() as con:
            con.execute("UPDATE papers SET fulltext_status=?, fulltext_path=COALESCE(?,fulltext_path), fulltext_chars=?, fulltext_pages=?, fulltext_error=? WHERE id=?", (status, str(path) if path else None, chars, pages, error, paper_id))


    def list_keywords(self, include_disabled: bool = True):
        query = "SELECT id, topic, term, language, enabled FROM keyword_terms"
        if not include_disabled:
            query += " WHERE enabled=1"
        query += " ORDER BY topic COLLATE NOCASE, term COLLATE NOCASE"
        with self.connect() as con:
            return con.execute(query).fetchall()

    def add_keyword(self, topic: str, term: str, language: str = "mul") -> int:
        topic, term, language = topic.strip(), term.strip(), language.strip().lower()
        if not topic or not term:
            raise ValueError("Le thème et le mot-clé sont obligatoires.")
        if language not in {"fr", "es", "en", "mul"}:
            raise ValueError("Langue invalide : utiliser fr, es, en ou mul.")
        with self.connect() as con:
            cur = con.execute(
                "INSERT INTO keyword_terms(topic,term,language,enabled) VALUES(?,?,?,1)",
                (topic, term, language),
            )
            return int(cur.lastrowid)

    def update_keyword(self, keyword_id: int, topic: str, term: str, language: str, enabled: bool):
        topic, term, language = topic.strip(), term.strip(), language.strip().lower()
        if not topic or not term:
            raise ValueError("Le thème et le mot-clé sont obligatoires.")
        if language not in {"fr", "es", "en", "mul"}:
            raise ValueError("Langue invalide : utiliser fr, es, en ou mul.")
        with self.connect() as con:
            cur = con.execute(
                """UPDATE keyword_terms SET topic=?,term=?,language=?,enabled=?,updated_at=CURRENT_TIMESTAMP
                   WHERE id=?""",
                (topic, term, language, int(bool(enabled)), keyword_id),
            )
            return cur.rowcount == 1

    def delete_keyword(self, keyword_id: int):
        with self.connect() as con:
            cur = con.execute("DELETE FROM keyword_terms WHERE id=?", (keyword_id,))
            return cur.rowcount == 1

    def query_terms(self):
        with self.connect() as con:
            return [row[0] for row in con.execute(
                "SELECT DISTINCT term FROM keyword_terms WHERE enabled=1 ORDER BY term COLLATE NOCASE"
            ).fetchall()]
