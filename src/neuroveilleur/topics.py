"""Default editable multilingual discovery vocabulary."""
TOPICS = {
 "Hautes capacités / giftedness": ["high ability", "giftedness", "intellectual giftedness", "altas capacidades", "altas capacidades intelectuales", "haut potentiel", "douance"],
 "Autisme / autism": ["autism", "autistic", "autismo", "autisme", "autism spectrum"],
 "TDAH / ADHD": ["ADHD", "attention deficit hyperactivity disorder", "TDAH", "trastorno por déficit de atención"],
 "Dyslexie et apprentissages": ["dyslexia", "dyslexie", "dislexia", "learning disabilities", "specific learning disorder"],
 "Fonctions cognitives": ["working memory", "executive function", "cognitive load", "memoria de trabajo", "mémoire de travail", "funciones ejecutivas"],
 "Masquage et épuisement": ["masking", "camouflaging", "autistic burnout", "burnout autistique", "agotamiento autista", "late diagnosis"],
 "Double et multiple exceptionnalité": ["twice exceptional", "2e", "multiple exceptionalities", "doble excepcionalidad", "doublement exceptionnel"],
}

def infer_language(term: str) -> str:
    t = term.casefold()
    if any(ch in t for ch in "àâçéèêëîïôùûüÿœæ"):
        return "fr"
    if any(token in t for token in ("altas capacidades", "autismo", "trastorno", "memoria", "funciones", "agotamiento")):
        return "es"
    if any(token in t for token in ("gifted", "autism", "adhd", "dyslex", "working memory", "executive", "masking", "burnout", "exceptional")):
        return "en"
    return "mul"

def query_terms():
    return sorted({term for terms in TOPICS.values() for term in terms})
