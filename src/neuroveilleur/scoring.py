from .topics import TOPICS

BONUS_CROSS_THEME = 2.0

def score_abstract(title: str, abstract: str | None) -> dict:
    """Transparent lexical triage; deliberately not a scientific-quality score."""
    if not abstract or not abstract.strip():
        return {"score": None, "topics": [], "confidence": "low", "reason": "Abstract absent : pertinence non évaluée."}
    text = f"{title} {abstract}".casefold()
    hits = []
    for topic, terms in TOPICS.items():
        matched = [t for t in terms if t.casefold() in text]
        if matched:
            hits.append((topic, matched))
    if not hits:
        return {"score": 0.0, "topics": [], "confidence": "medium", "reason": "Aucun terme du référentiel repéré ; faux négatifs possibles."}
    # Score is a prioritisation heuristic only; full-text review remains necessary.
    base = min(8.0, 3.0 + 1.25 * len(hits))
    score = min(10.0, base + (BONUS_CROSS_THEME if len(hits) >= 2 else 0.0))
    return {"score": round(score, 1), "topics": [x[0] for x in hits], "confidence": "medium", "reason": "; ".join(f"{name}: {', '.join(terms[:4])}" for name, terms in hits)}
