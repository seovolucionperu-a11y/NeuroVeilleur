from neuroveilleur.database import Database
from neuroveilleur.semantic_search import SemanticSearch, cosine_similarity, MODEL_ID


class FakeEncoder:
    def encode(self, texts):
        vectors = []
        for text in texts:
            t = text.lower()
            vectors.append([1.0 if any(w in t for w in ("autism", "autisme", "autismo")) else 0.0,
                            1.0 if any(w in t for w in ("adhd", "tdah")) else 0.0,
                            1.0 if "memory" in t or "memoria" in t else 0.0])
        return vectors


def add(db, doi, title, abstract, year=2025):
    db.add_paper({"doi": doi, "title": title, "abstract": abstract,
        "publication_date": f"{year}-01-01", "year": year, "authors": "A",
        "journal": "J", "landing_page": "https://example.org", "pdf_url": None})


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == 1
    assert cosine_similarity([1, 0], [0, 1]) == 0


def test_index_and_multilingual_semantic_ranking(tmp_path):
    db = Database(tmp_path / "semantic.sqlite")
    add(db, "10.1/a", "Autism and executive functions", "Autism study")
    add(db, "10.1/b", "ADHD and working memory", "ADHD memory")
    service = SemanticSearch(db, FakeEncoder())
    assert service.index_pending() == 2
    assert service.indexed_count() == 2
    results = service.search("autismo y funciones ejecutivas")
    assert results[0].paper["doi"] == "10.1/a"
    assert results[0].similarity == 1
    assert service.index_pending() == 0


def test_semantic_filters_and_empty_query(tmp_path):
    db = Database(tmp_path / "filters.sqlite")
    add(db, "10.2/a", "Autism paper", "Autism", year=2018)
    service = SemanticSearch(db, FakeEncoder())
    service.index_pending()
    assert service.search("autisme", min_year=2020) == []
    assert service.search("   ") == []
