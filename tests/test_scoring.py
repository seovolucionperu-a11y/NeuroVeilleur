from neuroveilleur.scoring import score_abstract

def test_missing_abstract_is_not_scored():
    result = score_abstract("Autism and cognition", None)
    assert result["score"] is None
    assert result["confidence"] == "low"

def test_cross_theme_bonus_and_topics():
    result = score_abstract("Autism and ADHD", "This study examines autism, ADHD and working memory.")
    assert len(result["topics"]) >= 2
    assert result["score"] >= 6

def test_unrelated_abstract_has_zero():
    result = score_abstract("Volcanic activity", "A study of lava flows and geological formations.")
    assert result["score"] == 0
