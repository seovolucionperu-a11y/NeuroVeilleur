from datetime import date
import time
import requests

BASE = "https://api.openalex.org/works"

class OpenAlexClient:
    def __init__(self, email="info@umanchay.com", session=None, timeout=30):
        self.email, self.session, self.timeout = email, session or requests.Session(), timeout

    def search(self, query: str, from_year: int, per_page: int = 100):
        params = {"search": query, "filter": f"from_publication_date:{from_year}-01-01,to_publication_date:{date.today().isoformat()}",
                  "per-page": min(max(per_page, 1), 100), "mailto": self.email, "select": "id,doi,title,publication_date,authorships,primary_location,abstract_inverted_index,biblio"}
        response = self.session.get(BASE, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json().get("results", [])

    @staticmethod
    def reconstruct_abstract(index):
        if not index:
            return None
        words = [None] * (max(pos for positions in index.values() for pos in positions) + 1)
        for word, positions in index.items():
            for pos in positions:
                words[pos] = word
        return " ".join(w for w in words if w)

    def normalize(self, work):
        authors = [a.get("author", {}).get("display_name", "") for a in work.get("authorships", [])]
        loc = work.get("primary_location") or {}
        source = loc.get("source") or {}
        doi = work.get("doi")
        if doi:
            doi = doi.removeprefix("https://doi.org/").removeprefix("http://doi.org/")
        return {"doi": doi, "title": work.get("title") or "Titre indisponible",
                "abstract": self.reconstruct_abstract(work.get("abstract_inverted_index")),
                "publication_date": work.get("publication_date"),
                "year": int(work["publication_date"][:4]) if work.get("publication_date") else None,
                "authors": "; ".join(authors), "journal": source.get("display_name"),
                "landing_page": work.get("doi") or work.get("id"), "pdf_url": loc.get("pdf_url")}
