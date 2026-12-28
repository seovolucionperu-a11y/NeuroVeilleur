from datetime import date
from .openalex import OpenAlexClient
from .scoring import score_abstract

class Collector:
    def __init__(self, database, email="info@umanchay.com", threshold=6.0, client=None):
        self.db, self.threshold = database, threshold
        self.client = client or OpenAlexClient(email=email)

    def collect(self, from_year=None, per_query=100):
        from_year = from_year or date.today().year - 1
        stats = {"seen": 0, "inserted": 0, "duplicates": 0, "high_priority": 0}
        for term in self.db.query_terms():
            for work in self.client.search(term, from_year, per_page=per_query):
                stats["seen"] += 1
                paper = self.client.normalize(work)
                result = score_abstract(paper["title"], paper["abstract"])
                inserted = self.db.add_paper(paper)
                if not inserted:
                    stats["duplicates"] += 1
                    continue
                stats["inserted"] += 1
                if result["score"] is not None and result["score"] >= self.threshold:
                    stats["high_priority"] += 1
                # Analysis metadata persisted separately to keep bibliographic ingestion auditable.
                with self.db.connect() as con:
                    con.execute("UPDATE papers SET relevance=?, relevance_reason=?, evidence_level=?, analysis_status=? WHERE doi IS ?",
                                (result["score"], result["reason"], "abstract_only" if paper["abstract"] else "no_abstract", "triaged", paper["doi"]))
        return stats
