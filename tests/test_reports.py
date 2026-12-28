import csv
import json
from neuroveilleur.database import Database
from neuroveilleur.analysis_engine import AnalysisResult, save_analysis
from neuroveilleur.reports import export_library, thematic_report


def add_paper(db, title="Autism and working memory", abstract="A study about autistic cognition."):
    db.add_paper({"doi": "10.1234/example", "title": title, "abstract": abstract,
                  "publication_date": "2026-01-01", "year": 2026, "authors": "A. Author",
                  "journal": "Journal of Tests", "landing_page": "https://example.org", "pdf_url": None})
    with db.connect() as con:
        return con.execute("SELECT id FROM papers WHERE doi=?", ("10.1234/example",)).fetchone()[0]


def test_export_json_contains_publication_and_analysis(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    paper_id = add_paper(db)
    data = {"relevance_score": 8, "relevance_rationale": "Direct topic match", "themes": ["autism"],
            "methodological_quality": {"rating": "moderate", "rationale": "Limited details"},
            "authors_findings": ["Authors report a group difference."], "ai_interpretations": [],
            "hypotheses": [], "limitations_reported": [], "uncertainties": [], "evidence_quotes": []}
    save_analysis(db, paper_id, AnalysisResult(data, "abstract", "test-model"))
    path = export_library(db, "json", tmp_path / "exports")
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert rows[0]["analysis"]["themes"] == ["autism"]
    assert rows[0]["evidence_scope"] == "abstract"


def test_export_csv_has_utf8_and_analysis_column(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    add_paper(db, title="Autisme et mémoire")
    path = export_library(db, "csv", tmp_path / "exports")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["title"] == "Autisme et mémoire"
    assert "analysis" in rows[0]


def test_thematic_report_separates_findings_and_ai_interpretation(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    paper_id = add_paper(db)
    data = {"relevance_score": 8, "themes": ["autism"],
            "methodological_quality": {"rating": "moderate", "rationale": "Small sample"},
            "authors_findings": ["Finding from authors"], "ai_interpretations": ["Cautious AI interpretation"],
            "hypotheses": ["Exploratory hypothesis"], "limitations_reported": ["Small sample"],
            "uncertainties": ["No long-term follow-up"], "evidence_quotes": []}
    save_analysis(db, paper_id, AnalysisResult(data, "abstract", "test-model"))
    path = thematic_report(db, "autism", tmp_path / "reports")
    content = path.read_text(encoding="utf-8")
    assert "Finding from authors" in content
    assert "Cautious AI interpretation" in content
    assert "Exploratory hypothesis" in content
    assert "ne constitue pas une méta-analyse" in content


def test_thematic_report_requires_topic(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    try:
        thematic_report(db, "  ", tmp_path / "reports")
    except ValueError as exc:
        assert "thème" in str(exc)
    else:
        raise AssertionError("Expected a missing-topic error")
