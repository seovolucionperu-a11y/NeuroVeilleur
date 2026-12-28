import json
import pytest
from neuroveilleur.analysis_engine import PublicationAnalyzer, AnalysisError, AnalysisResult, save_analysis, latest_analysis
from neuroveilleur.database import Database

SOURCE = "This randomized controlled trial included 120 adults and found improved executive function after training."

class FakeBackend:
    def __init__(self, payload): self.payload = payload
    def complete(self, prompt): return json.dumps(self.payload)

def payload(quote=None):
    return {"relevance_score": 8.0, "relevance_rationale": "Executive functions are studied.",
      "themes": ["executive functions"], "study_design": "randomized controlled trial",
      "population": "120 adults", "methods": "training intervention",
      "authors_findings": ["Improved executive function"], "limitations_reported": [],
      "methodological_quality": {"rating": "moderate", "rationale": "Abstract gives limited details."},
      "ai_interpretations": ["The topic is directly relevant."], "hypotheses": [],
      "evidence_quotes": [quote] if quote else [], "uncertainties": []}

def test_analyzer_marks_abstract_scope():
    result = PublicationAnalyzer(FakeBackend(payload(SOURCE))).analyze(title="Trial", abstract=SOURCE)
    assert result.evidence_scope == "abstract"
    assert result.data["relevance_score"] == 8

def test_rejects_fabricated_quote():
    with pytest.raises(AnalysisError, match="mot pour mot"):
        PublicationAnalyzer(FakeBackend(payload("A fabricated quotation not in source."))).analyze(title="Trial", abstract=SOURCE)

def test_rejects_invalid_score():
    bad = payload(SOURCE); bad["relevance_score"] = 14
    with pytest.raises(AnalysisError, match="hors limites"):
        PublicationAnalyzer(FakeBackend(bad)).analyze(title="Trial", abstract=SOURCE)

def test_persists_provenance_and_analysis(tmp_path):
    db = Database(tmp_path / "test.sqlite")
    db.add_paper({"doi":"10.1234/a", "title":"Trial", "abstract":SOURCE,
      "publication_date":"2026-01-01", "year":2026, "authors":"A", "journal":"J",
      "landing_page":"https://example.org", "pdf_url":None})
    with db.connect() as con: paper_id = con.execute("SELECT id FROM papers").fetchone()[0]
    result = PublicationAnalyzer(FakeBackend(payload(SOURCE))).analyze(title="Trial", abstract=SOURCE)
    save_analysis(db, paper_id, result)
    stored = latest_analysis(db, paper_id)
    assert stored["evidence_scope"] == "abstract"
    assert stored["analysis"]["relevance_score"] == 8


def test_persist_analysis_updates_ai_relevance(tmp_path):
    db = Database(tmp_path / "relevance.sqlite")
    db.add_paper({"doi":"10.1234/b", "title":"Trial", "abstract":SOURCE,
      "publication_date":"2026-01-01", "year":2026, "authors":"A", "journal":"J",
      "landing_page":"https://example.org", "pdf_url":None})
    with db.connect() as con: paper_id = con.execute("SELECT id FROM papers").fetchone()[0]
    result = PublicationAnalyzer(FakeBackend(payload(SOURCE))).analyze(title="Trial", abstract=SOURCE)
    save_analysis(db, paper_id, result)
    paper = db.get_paper(paper_id)
    assert paper["relevance"] == 8.0
    assert paper["evidence_level"] == "abstract"
    assert paper["analysis_status"] == "analyzed"

class PromptCaptureBackend(FakeBackend):
    def __init__(self, payload):
        super().__init__(payload)
        self.prompt = ""
    def complete(self, prompt):
        self.prompt = prompt
        return json.dumps(self.payload)

@pytest.mark.parametrize(("language", "expected"), [("fr", "French"), ("es", "Spanish"), ("en", "English")])
def test_analysis_prompt_uses_selected_output_language(language, expected):
    backend = PromptCaptureBackend(payload(SOURCE))
    PublicationAnalyzer(backend).analyze(title="Trial", abstract=SOURCE, output_language=language)
    assert f"in {expected}" in backend.prompt
    assert "Keep evidence_quotes verbatim" in backend.prompt
