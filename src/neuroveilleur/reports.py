"""Auditable reports and portable exports for the local literature library."""
from __future__ import annotations
import csv
import json
from datetime import date, datetime
from pathlib import Path
from .config import APP_DIR


def _paper_rows(database, *, topic: str | None = None):
    with database.connect() as con:
        rows = con.execute("""SELECT p.*, a.model_id, a.prompt_version, a.evidence_scope,
            a.analysis_json, a.created_at AS analysis_created_at
            FROM papers p LEFT JOIN paper_analyses a ON a.id=(
                SELECT MAX(a2.id) FROM paper_analyses a2 WHERE a2.paper_id=p.id)
            ORDER BY COALESCE(p.publication_date, '') DESC, p.id DESC""").fetchall()
    output = []
    needle = (topic or "").strip().casefold()
    for row in rows:
        item = dict(row)
        if item.get("analysis_json"):
            try:
                item["analysis"] = json.loads(item["analysis_json"])
            except (TypeError, json.JSONDecodeError):
                item["analysis"] = None
        else:
            item["analysis"] = None
        if needle:
            analysis = item.get("analysis") or {}
            searchable = " ".join([item.get("title") or "", item.get("abstract") or ""] +
                                  [str(x) for x in analysis.get("themes", [])])
            if needle not in searchable.casefold():
                continue
        output.append(item)
    return output


def export_library(database, fmt: str, output_dir: Path | None = None) -> Path:
    """Export all indexed publications with latest analysis and provenance."""
    if fmt not in {"csv", "json"}:
        raise ValueError("Format d'export non pris en charge : CSV ou JSON.")
    output_dir = output_dir or APP_DIR / "exports"
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rows = _paper_rows(database)
    path = output_dir / f"neuroveilleur-bibliotheque-{stamp}.{fmt}"
    if fmt == "json":
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    else:
        # Flatten nested analysis as JSON to retain all information without losing columns.
        fields = ["id", "doi", "title", "abstract", "publication_date", "year", "authors", "journal",
                  "landing_page", "pdf_url", "source", "collected_at", "relevance", "relevance_reason",
                  "evidence_level", "analysis_status", "fulltext_path", "fulltext_status", "fulltext_chars",
                  "fulltext_pages", "fulltext_error", "model_id", "prompt_version", "evidence_scope",
                  "analysis_created_at", "analysis"]
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                row["analysis"] = json.dumps(row.get("analysis"), ensure_ascii=False) if row.get("analysis") is not None else ""
                writer.writerow(row)
    return path


def thematic_report(database, topic: str, output_dir: Path | None = None, language: str = "fr") -> Path:
    """Create a cautious thematic synthesis from stored analyses, not new AI claims."""
    topic = topic.strip()
    if not topic:
        raise ValueError("Indiquez un thème pour produire le rapport.")
    rows = _paper_rows(database, topic=topic)
    output_dir = output_dir or APP_DIR / "reports"
    output_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    labels = {
        "fr": {"report": "Rapport thématique", "date": "Date de génération", "count": "Publications correspondantes", "notice": "Ce document rassemble les éléments déjà enregistrés dans la bibliothèque. Il ne constitue pas une méta-analyse. Les interprétations de l'IA ne sont pas des résultats rapportés par les auteurs. Le score de pertinence n'est pas une mesure de qualité méthodologique.", "none": "Aucune publication ne correspond au thème dans les titres, résumés ou thèmes des analyses enregistrées.", "findings": "Résultats rapportés par les auteurs", "interpretations": "Interprétations de l'IA (à distinguer des résultats)", "hypotheses": "Hypothèses exploratoires", "limits": "Limites et incertitudes", "date_field": "Date", "authors": "Auteurs", "journal": "Revue", "source": "Source analysée", "relevance": "Pertinence", "quality": "Qualité méthodologique estimée", "no_findings": "Aucun résultat structuré enregistré.", "no_interpretations": "Aucune interprétation enregistrée.", "no_hypotheses": "Aucune hypothèse enregistrée.", "no_limits": "Aucune limite structurée enregistrée.", "title_missing": "Titre indisponible", "not_specified": "non précisée", "not_reported": "non renseignés", "not_available": "non disponible", "not_evaluated": "non évaluée", "not_registered": "non renseignée", "no_analysis": "aucune analyse enregistrée"},
        "es": {"report": "Informe temático", "date": "Fecha de generación", "count": "Publicaciones correspondientes", "notice": "Este documento reúne información ya registrada en la biblioteca. No constituye un metaanálisis. Las interpretaciones de la IA no son resultados comunicados por los autores. La puntuación de pertinencia no mide la calidad metodológica.", "none": "Ninguna publicación corresponde al tema en los títulos, resúmenes o temas de los análisis registrados.", "findings": "Resultados comunicados por los autores", "interpretations": "Interpretaciones de la IA (distintas de los resultados)", "hypotheses": "Hipótesis exploratorias", "limits": "Limitaciones e incertidumbres", "date_field": "Fecha", "authors": "Autores", "journal": "Revista", "source": "Fuente analizada", "relevance": "Pertinencia", "quality": "Calidad metodológica estimada", "no_findings": "No hay resultados estructurados registrados.", "no_interpretations": "No hay interpretaciones registradas.", "no_hypotheses": "No hay hipótesis registradas.", "no_limits": "No hay limitaciones estructuradas registradas.", "title_missing": "Título no disponible", "not_specified": "no especificada", "not_reported": "no informados", "not_available": "no disponible", "not_evaluated": "no evaluada", "not_registered": "no informada", "no_analysis": "sin análisis registrado"},
        "en": {"report": "Thematic report", "date": "Generated on", "count": "Matching publications", "notice": "This document brings together information already stored in the library. It is not a meta-analysis. AI interpretations are not findings reported by the authors. Relevance score is not a measure of methodological quality.", "none": "No publications match this topic in the titles, abstracts or themes of stored analyses.", "findings": "Findings reported by the authors", "interpretations": "AI interpretations (distinct from findings)", "hypotheses": "Exploratory hypotheses", "limits": "Limitations and uncertainties", "date_field": "Date", "authors": "Authors", "journal": "Journal", "source": "Source analyzed", "relevance": "Relevance", "quality": "Estimated methodological quality", "no_findings": "No structured findings recorded.", "no_interpretations": "No interpretations recorded.", "no_hypotheses": "No hypotheses recorded.", "no_limits": "No structured limitations recorded.", "title_missing": "Title unavailable", "not_specified": "not specified", "not_reported": "not reported", "not_available": "not available", "not_evaluated": "not evaluated", "not_registered": "not reported", "no_analysis": "no analysis recorded"},
    }
    text = labels.get(language, labels["fr"])
    lines = [f"# {text['report']} — {topic}", "", f"{text['date']} : {today}",
             f"{text['count']} : **{len(rows)}**", "", f"> {text['notice']}", ""]
    if not rows:
        lines += [text["none"]]
    for row in rows:
        analysis = row.get("analysis") or {}
        quality = analysis.get("methodological_quality") or {}
        lines += [f"## {row.get('title') or text['title_missing']}",
                  f"- {text['date_field']}: {row.get('publication_date') or text['not_specified']} ; {('year' if language == 'en' else 'año' if language == 'es' else 'année')}: {row.get('year') or text['not_specified']}",
                  f"- {text['authors']}: {row.get('authors') or text['not_reported']} ; {text['journal'].lower()}: {row.get('journal') or text['not_reported']}",
                  f"- DOI: {row.get('doi') or text['not_available']}",
                  f"- {text['source']}: {row.get('evidence_scope') or text['no_analysis']} ; model: {row.get('model_id') or '—'}",
                  f"- {text['relevance']}: {row.get('relevance') if row.get('relevance') is not None else text['not_evaluated']} / 10",
                  f"- {text['quality']}: {quality.get('rating') or text['not_evaluated']} — {quality.get('rationale') or text['not_registered']}", "",
                  f"**{text['findings']}**"]
        lines += [f"- {x}" for x in analysis.get("authors_findings", [])] or [f"- {text['no_findings']}"]
        lines += ["", f"**{text['interpretations']}**"]
        lines += [f"- {x}" for x in analysis.get("ai_interpretations", [])] or [f"- {text['no_interpretations']}"]
        lines += ["", f"**{text['hypotheses']}**"]
        lines += [f"- {x}" for x in analysis.get("hypotheses", [])] or [f"- {text['no_hypotheses']}"]
        lines += ["", f"**{text['limits']}**"]
        limits = analysis.get("limitations_reported", []) + analysis.get("uncertainties", [])
        lines += [f"- {x}" for x in limits] or [f"- {text['no_limits']}"]
        lines += [""]
    path = output_dir / f"rapport-thematique-{''.join(c.lower() if c.isalnum() else '-' for c in topic).strip('-')[:48]}-{today}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def daily_report(database, output_dir: Path | None = None, language: str = "fr"):
    output_dir = output_dir or APP_DIR / "reports"
    output_dir.mkdir(parents=True, exist_ok=True)
    with database.connect() as con:
        rows = con.execute("SELECT title, publication_date, authors, journal, doi, relevance, relevance_reason, evidence_level FROM papers WHERE date(collected_at)=date('now') ORDER BY relevance DESC").fetchall()
    daily_labels = {
        "fr": ("Veille scientifique", "Publications nouvelles enregistrées", "Le score indique une priorité de lecture, pas la qualité méthodologique de l'étude."),
        "es": ("Vigilancia científica", "Nuevas publicaciones registradas", "La puntuación indica una prioridad de lectura, no la calidad metodológica del estudio."),
        "en": ("Scientific monitoring", "New publications recorded", "The score indicates reading priority, not the methodological quality of the study."),
    }
    title, count_label, notice = daily_labels.get(language, daily_labels["fr"])
    lines = [f"# {title} — {date.today().isoformat()}", "", f"{count_label}: **{len(rows)}**", "", f"> {notice}", ""]
    for row in rows:
        if language == "es":
            lines += [f"## {row['title']}", f"- Fecha: {row['publication_date'] or 'no especificada'}", f"- Autores: {row['authors'] or 'no informados'}",
                      f"- Revista: {row['journal'] or 'no informada'}", f"- DOI: {row['doi'] or 'no disponible'}",
                      f"- Prioridad: {row['relevance'] if row['relevance'] is not None else 'no evaluada'} / 10",
                      f"- Nivel documental: {row['evidence_level'] or 'por revisar'}", f"- Motivo: {row['relevance_reason'] or '—'}", ""]
        elif language == "en":
            lines += [f"## {row['title']}", f"- Date: {row['publication_date'] or 'not specified'}", f"- Authors: {row['authors'] or 'not reported'}",
                      f"- Journal: {row['journal'] or 'not reported'}", f"- DOI: {row['doi'] or 'not available'}",
                      f"- Priority: {row['relevance'] if row['relevance'] is not None else 'not evaluated'} / 10",
                      f"- Evidence level: {row['evidence_level'] or 'to review'}", f"- Rationale: {row['relevance_reason'] or '—'}", ""]
        else:
            lines += [f"## {row['title']}", f"- Date : {row['publication_date'] or 'non précisée'}", f"- Auteurs : {row['authors'] or 'non renseignés'}",
                      f"- Revue : {row['journal'] or 'non renseignée'}", f"- DOI : {row['doi'] or 'non disponible'}",
                      f"- Priorité : {row['relevance'] if row['relevance'] is not None else 'non évaluée'} / 10",
                      f"- Niveau documentaire : {row['evidence_level'] or 'à examiner'}", f"- Motif : {row['relevance_reason'] or '—'}", ""]
    path = output_dir / f"veille-{date.today().isoformat()}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
