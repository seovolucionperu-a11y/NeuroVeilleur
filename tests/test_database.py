from neuroveilleur.database import Database

def test_doi_duplicate_is_ignored(tmp_path):
    db = Database(tmp_path / "test.sqlite")
    paper = dict(doi="https://doi.org/10.1234/test", title="A paper", abstract="Text", publication_date="2025-01-01", year=2025, authors="A", journal="J", landing_page="url", pdf_url=None)
    assert db.add_paper(paper) is True
    assert db.add_paper(paper) is False
    assert db.count_papers() == 1
