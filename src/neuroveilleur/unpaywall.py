"""Unpaywall lookup for legally available open-access locations."""
from __future__ import annotations
import requests

BASE = "https://api.unpaywall.org/v2/"

class UnpaywallClient:
    def __init__(self, email: str = "info@umanchay.com", session=None, timeout: int = 25):
        self.email = email
        self.session = session or requests.Session()
        self.timeout = timeout

    def find_pdf(self, doi: str) -> dict | None:
        if not doi:
            return None
        doi = doi.removeprefix("https://doi.org/").removeprefix("http://doi.org/")
        response = self.session.get(f"{BASE}{doi}", params={"email": self.email}, timeout=self.timeout)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        data = response.json()
        locations = data.get("oa_locations") or []
        # Prefer an explicitly supplied PDF URL, then the best OA location.
        locations.sort(key=lambda x: (bool(x.get("is_best")), bool(x.get("url_for_pdf"))), reverse=True)
        for loc in locations:
            url = loc.get("url_for_pdf")
            if url and url.startswith("https://"):
                return {"pdf_url": url, "landing_page": loc.get("url") or data.get("doi_url"),
                        "oa_status": data.get("oa_status"), "host_type": loc.get("host_type"),
                        "license": loc.get("license"), "version": loc.get("version")}
        return None
