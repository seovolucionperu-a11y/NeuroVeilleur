from pathlib import Path
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from .config import Settings
from .database import Database
from .collector import Collector
from .reports import daily_report, thematic_report, export_library
from .fulltext_pipeline import FullTextPipeline
from .config import APP_DIR
from .model_manager import ModelManager
from .analysis_engine import LlamaCppBackend, PublicationAnalyzer, save_analysis, latest_analysis, AnalysisError
from .semantic_search import SemanticSearch
from .scheduler import DailyScheduler
from .quality_control import pending_reviews, review_progress, save_review
from .windows_startup import set_startup
from .i18n import SUPPORTED_LANGUAGES, translate, translate_tree
import json

class NeuroVeilleurApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NeuroVeilleur — Veille scientifique")
        self.root.geometry("1000x650")
        self.settings = Settings.load()
        self.db = Database()
        self.model_download_active = False
        self.analysis_active = False
        self._llm_backend = None
        self._semantic_encoder = None
        self.semantic_active = False
        self.scheduler = None
        self._build()
        self.refresh()
        self._start_scheduler()
        self.root.after(1200, self.ensure_model)

    def _build(self):
        header = ttk.Frame(self.root, padding=16); header.pack(fill="x")
        ttk.Label(header, text="NeuroVeilleur", font=("Segoe UI", 22, "bold")).pack(side="left")
        language_bar = ttk.Frame(header)
        language_bar.pack(side="left", padx=(18, 0))
        ttk.Label(language_bar, text="Langue :").pack(side="left")
        self.language_var = tk.StringVar(value=self.settings.language)
        language_box = ttk.Combobox(language_bar, textvariable=self.language_var,
                                    values=tuple(SUPPORTED_LANGUAGES), state="readonly", width=5)
        language_box.pack(side="left", padx=4)
        language_box.bind("<<ComboboxSelected>>", lambda _event: self.change_language())
        ttk.Button(language_bar, text="Paramètres de langue", command=self.language_settings).pack(side="left", padx=4)
        ttk.Button(header, text="Lancer une collecte", command=self.collect).pack(side="right", padx=5)
        ttk.Button(header, text="OCR des PDF numérisés", command=self.run_ocr).pack(side="right", padx=5)
        ttk.Button(header, text="Contrôle qualité hebdomadaire", command=self.quality_control).pack(side="right", padx=5)
        ttk.Button(header, text="Récupérer les PDF prioritaires", command=self.fulltext).pack(side="right", padx=5)
        ttk.Button(header, text="Exporter CSV/JSON", command=self.export_data).pack(side="right", padx=5)
        ttk.Button(header, text="Rapport thématique", command=self.thematic_report).pack(side="right", padx=5)
        ttk.Button(header, text="Générer le rapport", command=self.report).pack(side="right", padx=5)
        ttk.Button(header, text="Analyser la sélection", command=self.analyze_selected).pack(side="right", padx=5)
        ttk.Button(header, text="Voir l’analyse", command=self.show_analysis).pack(side="right", padx=5)
        ttk.Button(header, text="Mots-clés de veille", command=self.manage_keywords).pack(side="right", padx=5)
        ttk.Button(header, text="Modèle IA", command=self.download_model).pack(side="right", padx=5)
        schedule = ttk.Frame(self.root, padding=(16, 4, 16, 0)); schedule.pack(fill="x")
        self.scheduler_enabled_var = tk.BooleanVar(value=self.settings.scheduler_enabled)
        self.daily_hour_var = tk.StringVar(value=str(self.settings.daily_hour))
        self.startup_var = tk.BooleanVar(value=self.settings.start_with_windows)
        ttk.Checkbutton(schedule, text="Collecte quotidienne automatique", variable=self.scheduler_enabled_var,
                        command=self.save_schedule_settings).pack(side="left")
        ttk.Label(schedule, text="Heure (0–23) :").pack(side="left", padx=(16, 4))
        ttk.Spinbox(schedule, from_=0, to=23, width=4, textvariable=self.daily_hour_var,
                    command=self.save_schedule_settings).pack(side="left")
        ttk.Button(schedule, text="Enregistrer", command=self.save_schedule_settings).pack(side="left", padx=6)
        ttk.Checkbutton(schedule, text="Démarrer avec Windows", variable=self.startup_var,
                        command=self.save_startup_setting).pack(side="left", padx=(14, 0))
        self.status = tk.StringVar(value="Prêt")
        ttk.Label(self.root, textvariable=self.status, padding=(16, 0)).pack(anchor="w")
        searchbar = ttk.Frame(self.root, padding=(16, 8, 16, 0)); searchbar.pack(fill="x")
        self.semantic_query = tk.StringVar()
        query_entry = ttk.Entry(searchbar, textvariable=self.semantic_query)
        query_entry.pack(side="left", fill="x", expand=True)
        query_entry.bind("<Return>", lambda _event: self.semantic_search())
        ttk.Button(searchbar, text="Recherche sémantique", command=self.semantic_search).pack(side="left", padx=(8, 0))
        ttk.Button(searchbar, text="Indexer la bibliothèque", command=self.index_semantic).pack(side="left", padx=(8, 0))
        self.model_progress = ttk.Progressbar(self.root, mode="determinate", maximum=100)
        self.model_progress.pack(fill="x", padx=16, pady=(6, 0))
        self.tree = ttk.Treeview(self.root, columns=("title", "date", "score", "status", "doi"), show="headings")
        for col, title, width in [("title", "Titre", 380), ("date", "Date", 100), ("score", "Priorité /10", 100), ("status", "Analyse", 120), ("doi", "DOI", 260)]:
            self.tree.heading(col, text=title); self.tree.column(col, width=width)
        self.tree.heading("#0", text="Titre")
        self.tree.pack(fill="both", expand=True, padx=16, pady=16)
        self.tree.bind("<Double-1>", self.show_selected)
        translate_tree(self.root, self.settings.language)

    def change_language(self):
        language = self.language_var.get()
        if language not in SUPPORTED_LANGUAGES:
            return
        self.settings.language = language
        self.settings.save()
        translate_tree(self.root, language)
        self.root.title(translate_tree_title(language))
        self.status.set({"fr": "Langue de l’interface mise à jour.",
                         "es": "Idioma de la interfaz actualizado.",
                         "en": "Interface language updated."}[language])

    def language_settings(self):
        win = tk.Toplevel(self.root)
        win.title({"fr": "Paramètres linguistiques", "es": "Configuración de idioma",
                   "en": "Language settings"}.get(self.settings.language, "Language settings"))
        win.transient(self.root)
        win.grab_set()
        body = ttk.Frame(win, padding=16)
        body.pack(fill="both", expand=True)
        labels = {
            "fr": ("Choisissez la langue de l’interface et celle des analyses.", "Langue de l’interface :", "Langue des analyses et rapports :", "Enregistrer", "Annuler"),
            "es": ("Elija el idioma de la interfaz y el de los análisis.", "Idioma de la interfaz:", "Idioma de los análisis e informes:", "Guardar", "Cancelar"),
            "en": ("Choose the interface language and the analysis language.", "Interface language:", "Analysis and report language:", "Save", "Cancel"),
        }
        lang = self.settings.language if self.settings.language in labels else "fr"
        intro, ui_label, out_label, save_label, cancel_label = labels[lang]
        ttk.Label(body, text=intro).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        ui_var = tk.StringVar(value=self.settings.language)
        out_var = tk.StringVar(value=self.settings.output_language)
        ttk.Label(body, text=ui_label).grid(row=1, column=0, sticky="w", pady=5)
        ttk.Combobox(body, textvariable=ui_var, values=tuple(SUPPORTED_LANGUAGES), state="readonly", width=8).grid(row=1, column=1, sticky="w")
        ttk.Label(body, text=out_label).grid(row=2, column=0, sticky="w", pady=5)
        ttk.Combobox(body, textvariable=out_var, values=tuple(SUPPORTED_LANGUAGES), state="readonly", width=8).grid(row=2, column=1, sticky="w")
        def save_languages():
            self.settings.language = ui_var.get()
            self.settings.output_language = out_var.get()
            self.settings.save()
            self.language_var.set(self.settings.language)
            translate_tree(self.root, self.settings.language)
            self.root.title(translate_tree_title(self.settings.language))
            win.destroy()
        actions = ttk.Frame(body)
        actions.grid(row=3, column=0, columnspan=2, sticky="e", pady=(14, 0))
        ttk.Button(actions, text=cancel_label, command=win.destroy).pack(side="right", padx=4)
        ttk.Button(actions, text=save_label, command=save_languages).pack(side="right")

    def manage_keywords(self):
        """Open the editable, persistent multilingual watch vocabulary."""
        win = tk.Toplevel(self.root)
        win.title(translate_tree_title(self.settings.language) if self.settings.language == "fr" else translate("Gestion des mots-clés de veille", self.settings.language))
        win.geometry("760x480")
        win.transient(self.root)
        win.grab_set()
        ttk.Label(win, text="Les modifications seront utilisées lors des prochaines collectes. "
                           "Les publications déjà enregistrées ne seront pas supprimées.",
                  wraplength=720).pack(fill="x", padx=12, pady=10)
        frame = ttk.Frame(win, padding=10)
        frame.pack(fill="both", expand=True)
        columns = ("topic", "term", "language", "enabled")
        tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
        for col, label, width in [
            ("topic", "Thème", 260), ("term", "Mot-clé / expression", 280),
            ("language", "Langue", 80), ("enabled", "Actif", 70)
        ]:
            tree.heading(col, text=label)
            tree.column(col, width=width, anchor="w")
        tree.pack(fill="both", expand=True)

        def refresh_keywords():
            tree.delete(*tree.get_children())
            for row in self.db.list_keywords():
                tree.insert("", "end", iid=str(row["id"]),
                            values=(row["topic"], row["term"], row["language"].upper(),
                                    "Oui" if row["enabled"] else "Non"))

        def selected():
            selection = tree.selection()
            if not selection:
                messagebox.showinfo("Mots-clés", "Sélectionnez d'abord un mot-clé.", parent=win)
                return None
            row_id = int(selection[0])
            for row in self.db.list_keywords():
                if row["id"] == row_id:
                    return row
            return None

        def edit_keyword(existing=None):
            form = tk.Toplevel(win)
            form.title(translate("Modifier le mot-clé" if existing else "Ajouter un mot-clé", self.settings.language))
            form.transient(win)
            form.grab_set()
            form.resizable(False, False)
            body = ttk.Frame(form, padding=14)
            body.pack(fill="both", expand=True)
            topic_var = tk.StringVar(value=existing["topic"] if existing else "")
            term_var = tk.StringVar(value=existing["term"] if existing else "")
            lang_var = tk.StringVar(value=existing["language"] if existing else "mul")
            enabled_var = tk.BooleanVar(value=bool(existing["enabled"]) if existing else True)
            ttk.Label(body, text="Thème / catégorie").grid(row=0, column=0, sticky="w", pady=5)
            ttk.Entry(body, textvariable=topic_var, width=48).grid(row=0, column=1, sticky="ew", pady=5)
            ttk.Label(body, text="Mot-clé ou expression").grid(row=1, column=0, sticky="w", pady=5)
            ttk.Entry(body, textvariable=term_var, width=48).grid(row=1, column=1, sticky="ew", pady=5)
            ttk.Label(body, text="Langue").grid(row=2, column=0, sticky="w", pady=5)
            ttk.Combobox(body, textvariable=lang_var, values=("fr", "es", "en", "mul"),
                         state="readonly", width=8).grid(row=2, column=1, sticky="w", pady=5)
            ttk.Checkbutton(body, text="Actif pour les prochaines collectes",
                            variable=enabled_var).grid(row=3, column=1, sticky="w", pady=5)

            def save():
                try:
                    if existing:
                        self.db.update_keyword(existing["id"], topic_var.get(), term_var.get(),
                                               lang_var.get(), enabled_var.get())
                    else:
                        new_id = self.db.add_keyword(topic_var.get(), term_var.get(), lang_var.get())
                        if not enabled_var.get():
                            self.db.update_keyword(new_id, topic_var.get(), term_var.get(),
                                                   lang_var.get(), False)
                    refresh_keywords()
                    form.destroy()
                except Exception as exc:
                    messagebox.showerror("Mot-clé non enregistré",
                                         "Vérifiez les champs et l'absence de doublon.\n" + str(exc),
                                         parent=form)
            actions = ttk.Frame(body)
            actions.grid(row=4, column=0, columnspan=2, sticky="e", pady=(12, 0))
            ttk.Button(actions, text="Annuler", command=form.destroy).pack(side="right", padx=4)
            ttk.Button(actions, text="Enregistrer", command=save).pack(side="right")
            form.wait_visibility()
            form.focus_set()

        def toggle_keyword():
            row = selected()
            if row is None:
                return
            self.db.update_keyword(row["id"], row["topic"], row["term"],
                                   row["language"], not bool(row["enabled"]))
            refresh_keywords()

        def delete_keyword():
            row = selected()
            if row is None:
                return
            if messagebox.askyesno("Supprimer le mot-clé",
                    f"Supprimer « {row['term']} » des prochaines recherches ?\\n"
                    "Les publications déjà collectées seront conservées.", parent=win):
                self.db.delete_keyword(row["id"])
                refresh_keywords()

        buttons = ttk.Frame(win, padding=(10, 0, 10, 12))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Ajouter", command=lambda: edit_keyword()).pack(side="left", padx=3)
        ttk.Button(buttons, text="Modifier", command=lambda: edit_keyword(selected()) if selected() else None).pack(side="left", padx=3)
        ttk.Button(buttons, text="Activer / désactiver", command=toggle_keyword).pack(side="left", padx=3)
        ttk.Button(buttons, text="Supprimer", command=delete_keyword).pack(side="left", padx=3)
        ttk.Button(buttons, text="Fermer", command=win.destroy).pack(side="right", padx=3)
        refresh_keywords()
        translate_tree(win, self.settings.language)

    def _collector_factory(self):
        return Collector(self.db, self.settings.openalex_email, self.settings.relevance_threshold)

    def _start_scheduler(self):
        if not self.settings.scheduler_enabled:
            self.status.set("Collecte automatique désactivée.")
            return
        self.scheduler = DailyScheduler(
            self.db, self._collector_factory, hour=self.settings.daily_hour,
            on_complete=lambda result, ok: self.root.after(0, lambda: self._scheduled_collection_done(result, ok)),
        )
        self.scheduler.start()

    def save_schedule_settings(self):
        try:
            hour = int(self.daily_hour_var.get())
            if not 0 <= hour <= 23:
                raise ValueError
        except ValueError:
            messagebox.showerror("Planification", "L'heure doit être un nombre entier entre 0 et 23.")
            self.daily_hour_var.set(str(self.settings.daily_hour))
            return
        self.settings.daily_hour = hour
        self.settings.scheduler_enabled = bool(self.scheduler_enabled_var.get())
        self.settings.save()
        if self.scheduler:
            self.scheduler.stop()
            self.scheduler = None
        if self.settings.scheduler_enabled:
            self._start_scheduler()
            self.status.set(f"Collecte quotidienne programmée à {hour:02d}:00.")
        else:
            self.status.set("Collecte automatique désactivée.")

    def save_startup_setting(self):
        enabled = bool(self.startup_var.get())
        try:
            set_startup(enabled)
            self.settings.start_with_windows = enabled
            self.settings.save()
            self.status.set("Démarrage avec Windows activé." if enabled else "Démarrage avec Windows désactivé.")
        except Exception as exc:
            self.startup_var.set(False)
            messagebox.showerror("Démarrage Windows", f"Impossible de modifier le démarrage automatique :\n{exc}")

    def _scheduled_collection_done(self, result, success):
        if success:
            self.refresh()
            message = (f"Collecte quotidienne terminée : {result.get('inserted', 0)} nouvelles publications, "
                       f"{result.get('duplicates', 0)} doublons.")
            self.status.set(message)
            try:
                from winotify import Notification
                toast = Notification(app_id="NeuroVeilleur", title="Veille scientifique terminée", msg=message)
                toast.show()
            except Exception:
                messagebox.showinfo("NeuroVeilleur — collecte quotidienne", message)
        else:
            message = f"La collecte automatique a échoué : {result.get('error', 'erreur inconnue')}"
            self.status.set(message)
            try:
                from winotify import Notification
                Notification(app_id="NeuroVeilleur", title="Échec de la veille scientifique", msg=message).show()
            except Exception:
                messagebox.showwarning("NeuroVeilleur — collecte", message)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for row in self.db.recent_papers(300):
            self.tree.insert("", "end", iid=str(row["id"]), values=(row["title"], row["publication_date"] or "—", row["relevance"] if row["relevance"] is not None else "—", row["analysis_status"], row["doi"] or "—"))
        self.status.set(f"{self.db.count_papers()} publications dans la bibliothèque")

    def collect(self):
        self.status.set("Collecte en cours…")
        def run():
            try:
                result = Collector(self.db, self.settings.openalex_email, self.settings.relevance_threshold).collect()
                self.root.after(0, lambda: self._collect_done(result))
            except Exception as exc:
                self.root.after(0, lambda: messagebox.showerror("Erreur de collecte", str(exc)))
                self.root.after(0, lambda: self.status.set("Collecte interrompue"))
        threading.Thread(target=run, daemon=True).start()

    def _collect_done(self, result):
        self.refresh()
        self.status.set(f"Collecte terminée : {result['inserted']} nouvelles publications, {result['duplicates']} doublons.")


    def fulltext(self):
        papers = self.db.papers_requiring_fulltext(self.settings.relevance_threshold, limit=30)
        if not papers:
            messagebox.showinfo("Textes intégraux", "Aucune publication prioritaire en attente de récupération.")
            return
        self.status.set(f"Recherche de PDF en accès ouvert : {len(papers)} publications…")
        def run():
            pipeline = FullTextPipeline(self.db, self.settings.openalex_email)
            counts = {"extracted": 0, "ocr_required": 0, "unavailable": 0, "error": 0}
            for paper in papers:
                result = pipeline.process(paper)
                counts[result["status"]] = counts.get(result["status"], 0) + 1
            self.root.after(0, lambda: self._fulltext_done(counts))
        threading.Thread(target=run, daemon=True).start()

    def _fulltext_done(self, counts):
        self.refresh()
        self.status.set("PDF : {extracted} textes extraits, {ocr_required} OCR nécessaire, {unavailable} indisponibles, {error} erreurs".format(**counts))


    def ensure_model(self):
        manager = ModelManager(APP_DIR / "models")
        if not manager.is_installed():
            self.status.set("Premier démarrage : préparation du modèle IA local (environ 4,68 Go)…")
            self.download_model()
        else:
            self.status.set("Modèle IA local vérifié et disponible.")

    def download_model(self):
        manager = ModelManager(APP_DIR / "models")
        if self.model_download_active:
            self.status.set("Le téléchargement du modèle IA est déjà en cours.")
            return
        if manager.is_installed():
            messagebox.showinfo("Modèle IA", "Le modèle local est déjà installé.")
            return
        self.model_download_active = True
        self.status.set("Téléchargement du modèle IA : environ 4,68 Go. Le téléchargement peut reprendre après interruption…")
        self.model_progress.configure(mode="determinate", maximum=100, value=0)
        def progress(done, total):
            if total:
                percent = min(100, done * 100 / total)
                self.root.after(0, lambda v=percent: self.model_progress.configure(value=v))
                self.root.after(0, lambda d=done, t=total: self.status.set(
                    f"Téléchargement du modèle IA : {d / 1024**3:.2f} / {t / 1024**3:.2f} Go"))
        def run():
            try:
                path = manager.download(progress)
                self.root.after(0, lambda: self._model_done(path))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._model_error(e))
        threading.Thread(target=run, daemon=True).start()

    def _model_done(self, path):
        self.model_download_active = False
        self.model_progress.configure(value=100)
        self.status.set("Modèle IA téléchargé et vérifié. Vous pouvez maintenant analyser les publications sélectionnées.")
        messagebox.showinfo("Modèle IA prêt", f"Modèle téléchargé et vérifié :\n{path}")

    def _model_error(self, error):
        self.model_download_active = False
        self.status.set("Téléchargement du modèle IA interrompu ou impossible.")
        messagebox.showerror("Modèle IA", str(error))


    def _selected_paper(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Analyse IA", "Sélectionnez d’abord une publication dans la bibliothèque.")
            return None
        paper_id = int(selected[0])
        with self.db.connect() as con:
            row = con.execute("SELECT * FROM papers WHERE id=?", (paper_id,)).fetchone()
        return dict(row) if row else None

    def analyze_selected(self):
        paper = self._selected_paper()
        if not paper:
            return
        if self.model_download_active:
            messagebox.showinfo("Analyse IA", "Attendez la fin du téléchargement du modèle.")
            return
        if self.analysis_active:
            messagebox.showinfo("Analyse IA", "Une analyse est déjà en cours.")
            return
        manager = ModelManager(APP_DIR / "models")
        if not manager.is_installed():
            messagebox.showinfo("Analyse IA", "Le modèle local doit d’abord être téléchargé.")
            self.download_model()
            return
        self.analysis_active = True
        self.status.set("Chargement du modèle local et analyse de la publication…")
        def run():
            try:
                if self._llm_backend is None:
                    self._llm_backend = LlamaCppBackend(manager.destination)
                analyzer = PublicationAnalyzer(self._llm_backend)
                full_text = None
                if paper.get("fulltext_path"):
                    text_path = Path(paper["fulltext_path"]).with_suffix(".txt")
                    if text_path.is_file():
                        full_text = text_path.read_text(encoding="utf-8", errors="replace")
                result = analyzer.analyze(title=paper["title"], abstract=paper.get("abstract"), full_text=full_text, output_language=self.settings.output_language)
                save_analysis(self.db, paper["id"], result)
                self.root.after(0, lambda: self._analysis_done(paper["id"], result.evidence_scope))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._analysis_error(e))
        threading.Thread(target=run, daemon=True).start()

    def _analysis_done(self, paper_id, scope):
        self.analysis_active = False
        self.refresh()
        self.status.set(f"Analyse terminée — source : {'texte intégral' if scope == 'full_text' else 'abstract'}.")
        self._show_analysis_for(paper_id)

    def _analysis_error(self, error):
        self.analysis_active = False
        self.status.set("Analyse locale impossible.")
        messagebox.showerror("Analyse IA", f"L’analyse n’a pas pu aboutir :\n{error}\n\nVérifiez que le moteur llama.cpp est installé dans cette version.")

    def show_analysis(self):
        paper = self._selected_paper()
        if paper:
            self._show_analysis_for(paper["id"])

    def _show_analysis_for(self, paper_id):
        stored = latest_analysis(self.db, paper_id)
        if not stored:
            messagebox.showinfo("Analyse IA", "Aucune analyse enregistrée pour cette publication.")
            return
        paper = self.db.get_paper(paper_id)
        title = paper["title"] if paper else "Publication"
        data = stored["analysis"]
        sections = [
            f"{title}", f"Portée : {stored['evidence_scope']}", f"Modèle : {stored['model_id']}",
            f"Pertinence : {data.get('relevance_score', 'non évaluée')}/10",
            f"Justification : {data.get('relevance_rationale', '')}",
            f"Thèmes : {', '.join(data.get('themes', []))}",
            f"Type d’étude : {data.get('study_design', 'non précisé')}",
            f"Population : {data.get('population', 'non précisée')}",
            f"Méthodes : {data.get('methods', 'non précisées')}",
            "Résultats rapportés :\n- " + "\n- ".join(data.get('authors_findings', [])),
            "Limites rapportées :\n- " + "\n- ".join(data.get('limitations_reported', [])),
            f"Qualité méthodologique : {data.get('methodological_quality', {}).get('rating', 'non évaluable')} — {data.get('methodological_quality', {}).get('rationale', '')}",
            "Interprétations de l’IA :\n- " + "\n- ".join(data.get('ai_interpretations', [])),
            "Hypothèses :\n- " + "\n- ".join(data.get('hypotheses', [])),
            "Extraits vérifiés :\n- " + "\n- ".join(data.get('evidence_quotes', [])),
            "Incertitudes :\n- " + "\n- ".join(data.get('uncertainties', [])),
        ]
        window = tk.Toplevel(self.root); window.title(translate("Analyse scientifique — NeuroVeilleur", self.settings.language)); window.geometry("850x700")
        text = tk.Text(window, wrap="word", padx=14, pady=14); text.pack(fill="both", expand=True)
        text.insert("1.0", "\n\n".join(sections)); text.configure(state="disabled")
        translate_tree(window, self.settings.language)

    def _semantic_service(self):
        if self._semantic_encoder is None:
            from .semantic_search import BgeM3Encoder
            self._semantic_encoder = BgeM3Encoder()
        return SemanticSearch(self.db, self._semantic_encoder)

    def index_semantic(self):
        if self.semantic_active:
            return
        self.semantic_active = True
        self.status.set("Chargement local de BGE-M3 et indexation multilingue… Le premier téléchargement peut être volumineux.")
        def run():
            try:
                service = self._semantic_service()
                count = service.index_pending(limit=100000)
                total = service.indexed_count()
                self.root.after(0, lambda: self._semantic_index_done(count, total))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._semantic_error(e))
        threading.Thread(target=run, daemon=True).start()

    def _semantic_index_done(self, count, total):
        self.semantic_active = False
        self.status.set(f"Indexation terminée : {count} nouvelles publications ; {total} au total.")
        messagebox.showinfo("Recherche sémantique", f"Indexation terminée.\nPublications indexées : {total}\nNouvelles dans cette opération : {count}")

    def semantic_search(self):
        query = self.semantic_query.get().strip()
        if not query:
            messagebox.showinfo("Recherche sémantique", "Saisissez une question ou un thème en français, anglais ou espagnol.")
            return
        if self.semantic_active:
            messagebox.showinfo("Recherche sémantique", "Une opération sémantique est déjà en cours.")
            return
        self.semantic_active = True
        self.status.set("Recherche sémantique locale en cours…")
        def run():
            try:
                service = self._semantic_service()
                service.index_pending(limit=100000)
                results = service.search(query, limit=30)
                self.root.after(0, lambda: self._semantic_results(query, results))
            except Exception as exc:
                self.root.after(0, lambda e=exc: self._semantic_error(e))
        threading.Thread(target=run, daemon=True).start()

    def _semantic_results(self, query, results):
        self.semantic_active = False
        self.status.set(f"Recherche terminée : {len(results)} résultats sémantiques.")
        window = tk.Toplevel(self.root); window.title(translate("Recherche sémantique — NeuroVeilleur", self.settings.language)); window.geometry("900x650")
        text = tk.Text(window, wrap="word", padx=14, pady=14); text.pack(fill="both", expand=True)
        text.insert("end", f"Recherche : {query}\nSimilarité sémantique (pas une mesure de qualité scientifique).\n\n")
        for result in results:
            paper = result.paper
            text.insert("end", f"{result.similarity:.3f}  |  {paper.get('year') or 'année inconnue'}  |  {paper['title']}\n")
            text.insert("end", f"{(paper.get('abstract') or 'Résumé indisponible')[:900]}\nDOI : {paper.get('doi') or 'non renseigné'}\n\n")
        if not results:
            text.insert("end", "Aucun résultat indexé. Vérifiez que la bibliothèque contient des publications.")
        text.configure(state="disabled")
        translate_tree(window, self.settings.language)

    def _semantic_error(self, error):
        self.semantic_active = False
        self.status.set("Recherche sémantique indisponible.")
        messagebox.showerror("Recherche sémantique", f"Impossible d'effectuer l'opération :\n{error}")


    def run_ocr(self):
        papers = self.db.papers_requiring_ocr(limit=30)
        if not papers:
            messagebox.showinfo("OCR", "Aucun PDF numérisé en attente d'OCR.")
            return
        self.status.set(f"OCR local en cours sur {len(papers)} PDF…")
        def run():
            pipeline = FullTextPipeline(self.db, self.settings.openalex_email)
            counts = {"extracted_ocr": 0, "ocr_low_text": 0, "ocr_error": 0}
            for paper in papers:
                result = pipeline.process_ocr(paper)
                counts[result["status"]] = counts.get(result["status"], 0) + 1
            self.root.after(0, lambda: self._ocr_done(counts))
        threading.Thread(target=run, daemon=True).start()

    def _ocr_done(self, counts):
        self.refresh()
        self.status.set(f"OCR terminé : {counts['extracted_ocr']} textes récupérés, {counts['ocr_low_text']} faibles, {counts['ocr_error']} erreurs.")
        if counts["ocr_error"]:
            messagebox.showwarning("OCR", "Certaines opérations ont échoué. Vérifiez que Tesseract et les langues français/anglais/espagnol sont installés.")

    def quality_control(self):
        items = pending_reviews(self.db, limit=5)
        progress = review_progress(self.db)
        if not items:
            messagebox.showinfo("Contrôle qualité", f"Aucune analyse récente en attente de vérification.\nContrôles réalisés sur 7 jours : {progress['reviewed']}/5.")
            return
        window = tk.Toplevel(self.root)
        window.title(translate("Contrôle qualité hebdomadaire", self.settings.language))
        window.geometry("850x700")
        state = {"index": 0}
        heading = ttk.Label(window, text=f"Échantillon hebdomadaire — {progress['reviewed']}/5 contrôles réalisés", padding=10)
        heading.pack(anchor="w")
        title = ttk.Label(window, text="", wraplength=800, font=("Segoe UI", 12, "bold"), padding=10)
        title.pack(anchor="w")
        body = tk.Text(window, wrap="word", padx=12, pady=12, height=22)
        body.pack(fill="both", expand=True, padx=10)
        ttk.Label(window, text="Commentaire facultatif (erreur, nuance manquante, citation incorrecte…)").pack(anchor="w", padx=10, pady=(8, 0))
        note = tk.Text(window, height=4, wrap="word")
        note.pack(fill="x", padx=10, pady=6)
        actions = ttk.Frame(window, padding=10)
        actions.pack(fill="x")

        def render():
            item = items[state["index"]]
            title.configure(text=f"{state['index'] + 1}/{len(items)} — {item['title']}\nPortée : {item['evidence_scope']} | Modèle : {item['model_id']}")
            data = item["analysis"]
            body.configure(state="normal")
            body.delete("1.0", "end")
            body.insert("end", f"Pertinence : {data.get('relevance_score')} / 10\nJustification : {data.get('relevance_rationale', '')}\n\n")
            for label, key in [("Résultats des auteurs", "authors_findings"), ("Limites", "limitations_reported"), ("Interprétations IA", "ai_interpretations"), ("Hypothèses", "hypotheses"), ("Extraits de preuve", "evidence_quotes"), ("Incertitudes", "uncertainties")]:
                body.insert("end", label + "\n" + "\n".join("• " + str(x) for x in data.get(key, [])) + "\n\n")
            body.configure(state="disabled")
            note.delete("1.0", "end")

        def save(verdict):
            item = items[state["index"]]
            try:
                save_review(self.db, item["id"], verdict, note.get("1.0", "end"))
            except Exception as exc:
                messagebox.showerror("Contrôle qualité", str(exc), parent=window)
                return
            state["index"] += 1
            if state["index"] >= len(items):
                window.destroy()
                self.status.set("Contrôle qualité hebdomadaire enregistré.")
                messagebox.showinfo("Contrôle qualité", "Échantillon terminé. Les retours sont enregistrés localement.")
            else:
                render()

        ttk.Button(actions, text="Analyse utile / acceptable", command=lambda: save("useful")).pack(side="left", padx=5)
        ttk.Button(actions, text="À revoir / erreur détectée", command=lambda: save("review_needed")).pack(side="left", padx=5)
        ttk.Button(actions, text="Fermer sans évaluer", command=window.destroy).pack(side="right", padx=5)
        render()
        translate_tree(window, self.settings.language)

    def export_data(self):
        fmt = simpledialog.askstring("Export de la bibliothèque", "Format souhaité : CSV ou JSON ?", parent=self.root)
        if not fmt:
            return
        fmt = fmt.strip().lower()
        if fmt not in {"csv", "json"}:
            messagebox.showerror("Export", "Choisissez CSV ou JSON.")
            return
        try:
            path = export_library(self.db, fmt)
            messagebox.showinfo("Export terminé", f"{self.db.count_papers()} publications exportées.\n\nFichier :\n{path}")
        except Exception as exc:
            messagebox.showerror("Erreur d'export", str(exc))

    def thematic_report(self):
        topic = simpledialog.askstring("Rapport thématique", "Thème à examiner (ex. autisme, mémoire de travail, double exceptionnalité) :", parent=self.root)
        if not topic or not topic.strip():
            return
        try:
            path = thematic_report(self.db, topic.strip(), language=self.settings.output_language)
            messagebox.showinfo("Rapport thématique créé", f"Fichier enregistré ici :\n{path}")
        except Exception as exc:
            messagebox.showerror("Erreur", str(exc))

    def report(self):
        try:
            path = daily_report(self.db, language=self.settings.output_language)
            messagebox.showinfo("Rapport créé", f"Rapport enregistré ici :\n{path}")
        except Exception as exc:
            messagebox.showerror("Erreur", str(exc))

    def show_selected(self, _event):
        item = self.tree.focus()
        if not item: return
        self.show_analysis()

def translate_tree_title(language):
    return {"fr": "NeuroVeilleur — Veille scientifique",
            "es": "NeuroVeilleur — Vigilancia científica",
            "en": "NeuroVeilleur — Scientific monitoring"}.get(language, "NeuroVeilleur")


def main():
    root = tk.Tk()
    app = NeuroVeilleurApp(root)
    def close_app():
        if app.scheduler:
            app.scheduler.stop()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", close_app)
    root.mainloop()

if __name__ == "__main__":
    main()
