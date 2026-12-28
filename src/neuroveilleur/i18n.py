"""Small, dependency-free interface translation layer (FR/ES/EN)."""
from __future__ import annotations

SUPPORTED_LANGUAGES = {"fr": "Français", "es": "Español", "en": "English"}

_TRANSLATIONS = {
    "Langue :": {"es": "Idioma:", "en": "Language:"},
    "Paramètres de langue": {"es": "Configuración de idioma", "en": "Language settings"},
    "NeuroVeilleur — Veille scientifique": {"es": "NeuroVeilleur — Vigilancia científica", "en": "NeuroVeilleur — Scientific monitoring"},
    "Lancer une collecte": {"es": "Iniciar una recopilación", "en": "Run collection"},
    "OCR des PDF numérisés": {"es": "OCR de PDF escaneados", "en": "OCR scanned PDFs"},
    "Contrôle qualité hebdomadaire": {"es": "Control de calidad semanal", "en": "Weekly quality control"},
    "Récupérer les PDF prioritaires": {"es": "Descargar los PDF prioritarios", "en": "Retrieve priority PDFs"},
    "Exporter CSV/JSON": {"es": "Exportar CSV/JSON", "en": "Export CSV/JSON"},
    "Rapport thématique": {"es": "Informe temático", "en": "Thematic report"},
    "Générer le rapport": {"es": "Generar el informe", "en": "Generate report"},
    "Analyser la sélection": {"es": "Analizar la selección", "en": "Analyze selection"},
    "Voir l’analyse": {"es": "Ver el análisis", "en": "View analysis"},
    "Mots-clés de veille": {"es": "Palabras clave de seguimiento", "en": "Monitoring keywords"},
    "Modèle IA": {"es": "Modelo de IA", "en": "AI model"},
    "Collecte quotidienne automatique": {"es": "Recopilación diaria automática", "en": "Automatic daily collection"},
    "Heure (0–23) :": {"es": "Hora (0–23):", "en": "Hour (0–23):"},
    "Enregistrer": {"es": "Guardar", "en": "Save"},
    "Démarrer avec Windows": {"es": "Iniciar con Windows", "en": "Start with Windows"},
    "Recherche sémantique": {"es": "Búsqueda semántica", "en": "Semantic search"},
    "Indexer la bibliothèque": {"es": "Indexar la biblioteca", "en": "Index library"},
    "Titre": {"es": "Título", "en": "Title"},
    "Date": {"es": "Fecha", "en": "Date"},
    "Priorité /10": {"es": "Prioridad /10", "en": "Priority /10"},
    "Analyse": {"es": "Análisis", "en": "Analysis"},
    "DOI": {"es": "DOI", "en": "DOI"},
    "Prêt": {"es": "Listo", "en": "Ready"},
    "Gestion des mots-clés de veille": {"es": "Gestión de palabras clave", "en": "Monitoring keyword management"},
    "Thème": {"es": "Tema", "en": "Topic"},
    "Mot-clé / expression": {"es": "Palabra clave / expresión", "en": "Keyword / phrase"},
    "Langue": {"es": "Idioma", "en": "Language"},
    "Actif": {"es": "Activo", "en": "Active"},
    "Ajouter": {"es": "Añadir", "en": "Add"},
    "Modifier": {"es": "Modificar", "en": "Edit"},
    "Supprimer": {"es": "Eliminar", "en": "Delete"},
    "Activer / désactiver": {"es": "Activar / desactivar", "en": "Enable / disable"},
    "Fermer": {"es": "Cerrar", "en": "Close"},
    "Annuler": {"es": "Cancelar", "en": "Cancel"},
    "Mot-clé ou expression": {"es": "Palabra clave o expresión", "en": "Keyword or phrase"},
    "Thème / catégorie": {"es": "Tema / categoría", "en": "Topic / category"},
    "Actif pour les prochaines collectes": {"es": "Activo para las próximas recopilaciones", "en": "Active for future collections"},
    "Oui": {"es": "Sí", "en": "Yes"},
    "Non": {"es": "No", "en": "No"},
    "Choisissez la langue de l’interface et celle des analyses.": {"es": "Elija el idioma de la interfaz y el de los análisis.", "en": "Choose the interface language and the analysis language."},
    "Langue de l’interface :": {"es": "Idioma de la interfaz:", "en": "Interface language:"},
    "Langue des analyses et rapports :": {"es": "Idioma de los análisis e informes:", "en": "Analysis and report language:"},
}


def translate(text: str, language: str) -> str:
    if language not in SUPPORTED_LANGUAGES:
        language = "fr"
    return _TRANSLATIONS.get(text, {}).get(language, text)


def translate_tree(widget, language: str):
    """Translate exact widget captions recursively; unknown text stays untouched."""
    try:
        caption = getattr(widget, "_nv_original_text", None)
        if caption is None:
            caption = widget.cget("text")
            setattr(widget, "_nv_original_text", caption)
        if caption:
            translated = translate(caption, language)
            if translated != widget.cget("text"):
                widget.configure(text=translated)
    except Exception:
        pass
    try:
        for child in widget.winfo_children():
            translate_tree(child, language)
    except Exception:
        pass

# Additional strings used by secondary windows, tables and feedback dialogs.
# Keys are kept in French as the canonical source language.
_TRANSLATIONS.update({
    "Contrôle qualité hebdomadaire": {"es": "Control de calidad semanal", "en": "Weekly quality control"},
    "Titre": {"es": "Título", "en": "Title"},
    "Date": {"es": "Fecha", "en": "Date"},
    "Priorité /10": {"es": "Prioridad /10", "en": "Priority /10"},
    "Analyse": {"es": "Análisis", "en": "Analysis"},
    "Gestion des mots-clés de veille": {"es": "Gestión de palabras clave de seguimiento", "en": "Monitoring keyword management"},
    "Les modifications seront utilisées lors des prochaines collectes. Les publications déjà enregistrées ne seront pas supprimées.": {
        "es": "Los cambios se aplicarán en las próximas recopilaciones. Las publicaciones ya guardadas no se eliminarán.",
        "en": "Changes will apply to future collections. Publications already saved will not be deleted."},
    "Sélectionnez d'abord un mot-clé.": {"es": "Primero seleccione una palabra clave.", "en": "Select a keyword first."},
    "Modifier le mot-clé": {"es": "Editar palabra clave", "en": "Edit keyword"},
    "Ajouter un mot-clé": {"es": "Añadir palabra clave", "en": "Add keyword"},
    "Mot-clé non enregistré": {"es": "Palabra clave no guardada", "en": "Keyword not saved"},
    "Vérifiez les champs et l'absence de doublon.": {"es": "Compruebe los campos y que no haya duplicados.", "en": "Check the fields and make sure there are no duplicates."},
    "Supprimer le mot-clé": {"es": "Eliminar palabra clave", "en": "Delete keyword"},
    "Supprimer « {term} » des prochaines recherches ?\nLes publications déjà collectées seront conservées.": {
        "es": "¿Eliminar « {term} » de las próximas búsquedas?\nLas publicaciones ya recopiladas se conservarán.",
        "en": "Remove “{term}” from future searches?\nPreviously collected publications will be kept."},
    "Planification": {"es": "Programación", "en": "Scheduling"},
    "L'heure doit être un nombre entier entre 0 et 23.": {"es": "La hora debe ser un número entero entre 0 y 23.", "en": "The hour must be a whole number between 0 and 23."},
    "Démarrage Windows": {"es": "Inicio de Windows", "en": "Windows startup"},
    "Impossible de modifier le démarrage automatique :\n{exc}": {"es": "No se pudo modificar el inicio automático:\n{exc}", "en": "Could not change automatic startup:\n{exc}"},
    "Textes intégraux": {"es": "Textos completos", "en": "Full texts"},
    "Aucune publication prioritaire en attente de récupération.": {"es": "No hay publicaciones prioritarias pendientes de descarga.", "en": "No priority publications are waiting to be retrieved."},
    "Le modèle local est déjà installé.": {"es": "El modelo local ya está instalado.", "en": "The local model is already installed."},
    "Modèle IA prêt": {"es": "Modelo de IA listo", "en": "AI model ready"},
    "Modèle téléchargé et vérifié :\n{path}": {"es": "Modelo descargado y verificado:\n{path}", "en": "Model downloaded and verified:\n{path}"},
    "Sélectionnez d’abord une publication dans la bibliothèque.": {"es": "Primero seleccione una publicación de la biblioteca.", "en": "Select a publication in the library first."},
    "Attendez la fin du téléchargement du modèle.": {"es": "Espere a que termine la descarga del modelo.", "en": "Wait for the model download to finish."},
    "Une analyse est déjà en cours.": {"es": "Ya hay un análisis en curso.", "en": "An analysis is already running."},
    "Le modèle local doit d’abord être téléchargé.": {"es": "Primero debe descargarse el modelo local.", "en": "The local model must be downloaded first."},
    "Aucune analyse enregistrée pour cette publication.": {"es": "No hay ningún análisis guardado para esta publicación.", "en": "No analysis is saved for this publication."},
    "Analyse scientifique — NeuroVeilleur": {"es": "Análisis científico — NeuroVeilleur", "en": "Scientific analysis — NeuroVeilleur"},
    "Indexation terminée.\nPublications indexées : {total}\nNouvelles dans cette opération : {count}": {"es": "Indexación terminada.\nPublicaciones indexadas: {total}\nNuevas en esta operación: {count}", "en": "Indexing complete.\nPublications indexed: {total}\nNew in this operation: {count}"},
    "Saisissez une question ou un thème en français, anglais ou espagnol.": {"es": "Escriba una pregunta o un tema en francés, inglés o español.", "en": "Enter a question or topic in French, English or Spanish."},
    "Une opération sémantique est déjà en cours.": {"es": "Ya hay una operación semántica en curso.", "en": "A semantic operation is already running."},
    "Recherche sémantique — NeuroVeilleur": {"es": "Búsqueda semántica — NeuroVeilleur", "en": "Semantic search — NeuroVeilleur"},
    "Aucun PDF numérisé en attente d'OCR.": {"es": "No hay PDF escaneados pendientes de OCR.", "en": "No scanned PDFs are waiting for OCR."},
    "Contrôle qualité": {"es": "Control de calidad", "en": "Quality control"},
    "Aucune analyse récente en attente de vérification.\nContrôles réalisés sur 7 jours : {reviewed}/5.": {"es": "No hay análisis recientes pendientes de revisión.\nControles realizados en 7 días: {reviewed}/5.", "en": "No recent analyses are waiting for review.\nReviews completed in 7 days: {reviewed}/5."},
    "Échantillon hebdomadaire — {reviewed}/5 contrôles réalisés": {"es": "Muestra semanal — {reviewed}/5 controles realizados", "en": "Weekly sample — {reviewed}/5 reviews completed"},
    "Commentaire facultatif (erreur, nuance manquante, citation incorrecte…)": {"es": "Comentario opcional (error, matiz ausente, cita incorrecta…)", "en": "Optional comment (error, missing nuance, incorrect quotation…)"},
    "Analyse utile / acceptable": {"es": "Análisis útil / aceptable", "en": "Useful / acceptable analysis"},
    "À revoir / erreur détectée": {"es": "Revisar / error detectado", "en": "Needs review / error detected"},
    "Fermer sans évaluer": {"es": "Cerrar sin evaluar", "en": "Close without rating"},
    "Échantillon terminé. Les retours sont enregistrés localement.": {"es": "Muestra terminada. Los comentarios se guardaron localmente.", "en": "Sample complete. Feedback has been saved locally."},
    "Export terminé": {"es": "Exportación terminada", "en": "Export complete"},
    "Choisissez CSV ou JSON.": {"es": "Elija CSV o JSON.", "en": "Choose CSV or JSON."},
    "Rapport thématique créé": {"es": "Informe temático creado", "en": "Thematic report created"},
    "Rapport créé": {"es": "Informe creado", "en": "Report created"},
    "Fichier enregistré ici :\n{path}": {"es": "Archivo guardado aquí:\n{path}", "en": "File saved here:\n{path}"},
    "Langue de l’interface mise à jour.": {"es": "Idioma de la interfaz actualizado.", "en": "Interface language updated."},
})


def translate_tree(widget, language: str):
    """Translate widget captions and Treeview headings, preserving source labels."""
    try:
        caption = getattr(widget, "_nv_original_text", None)
        if caption is None:
            caption = widget.cget("text")
            setattr(widget, "_nv_original_text", caption)
        if caption:
            translated = translate(caption, language)
            if translated != widget.cget("text"):
                widget.configure(text=translated)
    except Exception:
        pass
    # ttk.Treeview headings are not child Label widgets and need explicit handling.
    try:
        if widget.winfo_class() == "Treeview":
            for column in widget["columns"]:
                original = widget.heading(column, "text")
                key = f"_nv_heading_{column}"
                source = getattr(widget, key, original)
                setattr(widget, key, source)
                widget.heading(column, text=translate(source, language))
    except Exception:
        pass
    try:
        for child in widget.winfo_children():
            translate_tree(child, language)
    except Exception:
        pass


# Additional interface and dialog strings audited in application v1.5.0.
_TRANSLATIONS.update({
    "Paramètres linguistiques": {"es": "Configuración de idioma", "en": "Language settings"},
    "Gestion des mots-clés de veille": {"es": "Gestión de palabras clave de seguimiento", "en": "Monitoring keyword management"},
    "Les modifications seront utilisées lors des prochaines collectes. Les publications déjà enregistrées ne seront pas supprimées.": {"es": "Los cambios se aplicarán en las próximas recopilaciones. Las publicaciones ya guardadas no se eliminarán.", "en": "Changes will apply to future collections. Publications already saved will not be deleted."},
    "Mots-clés": {"es": "Palabras clave", "en": "Keywords"},
    "Sélectionnez d'abord un mot-clé.": {"es": "Primero seleccione una palabra clave.", "en": "Select a keyword first."},
    "Modifier le mot-clé": {"es": "Editar palabra clave", "en": "Edit keyword"},
    "Ajouter un mot-clé": {"es": "Añadir palabra clave", "en": "Add keyword"},
    "Mot-clé non enregistré": {"es": "Palabra clave no guardada", "en": "Keyword not saved"},
    "Vérifiez les champs et l'absence de doublon.": {"es": "Compruebe los campos y que no haya duplicados.", "en": "Check the fields and make sure there are no duplicates."},
    "Supprimer le mot-clé": {"es": "Eliminar palabra clave", "en": "Delete keyword"},
    "Thème / catégorie": {"es": "Tema / categoría", "en": "Topic / category"},
    "Mot-clé ou expression": {"es": "Palabra clave o expresión", "en": "Keyword or phrase"},
    "Actif pour les prochaines collectes": {"es": "Activo para las próximas recopilaciones", "en": "Active for future collections"},
    "Planification": {"es": "Programación", "en": "Scheduling"},
    "L'heure doit être un nombre entier entre 0 et 23.": {"es": "La hora debe ser un número entero entre 0 y 23.", "en": "The hour must be a whole number between 0 and 23."},
    "Démarrage Windows": {"es": "Inicio de Windows", "en": "Windows startup"},
    "Textes intégraux": {"es": "Textos completos", "en": "Full texts"},
    "Aucune publication prioritaire en attente de récupération.": {"es": "No hay publicaciones prioritarias pendientes de descarga.", "en": "No priority publications are waiting to be retrieved."},
    "Le modèle local est déjà installé.": {"es": "El modelo local ya está instalado.", "en": "The local model is already installed."},
    "Modèle IA prêt": {"es": "Modelo de IA listo", "en": "AI model ready"},
    "Sélectionnez d’abord une publication dans la bibliothèque.": {"es": "Primero seleccione una publicación de la biblioteca.", "en": "Select a publication in the library first."},
    "Attendez la fin du téléchargement du modèle.": {"es": "Espere a que termine la descarga del modelo.", "en": "Wait for the model download to finish."},
    "Une analyse est déjà en cours.": {"es": "Ya hay un análisis en curso.", "en": "An analysis is already running."},
    "Le modèle local doit d’abord être téléchargé.": {"es": "Primero debe descargarse el modelo local.", "en": "The local model must be downloaded first."},
    "Aucune analyse enregistrée pour cette publication.": {"es": "No hay ningún análisis guardado para esta publicación.", "en": "No analysis is saved for this publication."},
    "Analyse scientifique — NeuroVeilleur": {"es": "Análisis científico — NeuroVeilleur", "en": "Scientific analysis — NeuroVeilleur"},
    "Saisissez une question ou un thème en français, anglais ou espagnol.": {"es": "Escriba una pregunta o un tema en francés, inglés o español.", "en": "Enter a question or topic in French, English or Spanish."},
    "Une opération sémantique est déjà en cours.": {"es": "Ya hay una operación semántica en curso.", "en": "A semantic operation is already running."},
    "Recherche sémantique — NeuroVeilleur": {"es": "Búsqueda semántica — NeuroVeilleur", "en": "Semantic search — NeuroVeilleur"},
    "Aucun PDF numérisé en attente d'OCR.": {"es": "No hay PDF escaneados pendientes de OCR.", "en": "No scanned PDFs are waiting for OCR."},
    "Contrôle qualité": {"es": "Control de calidad", "en": "Quality control"},
    "Contrôle qualité hebdomadaire": {"es": "Control de calidad semanal", "en": "Weekly quality control"},
    "Commentaire facultatif (erreur, nuance manquante, citation incorrecte…)": {"es": "Comentario opcional (error, matiz ausente, cita incorrecta…)", "en": "Optional comment (error, missing nuance, incorrect quotation…)"},
    "Analyse utile / acceptable": {"es": "Análisis útil / aceptable", "en": "Useful / acceptable analysis"},
    "À revoir / erreur détectée": {"es": "Revisar / error detectado", "en": "Needs review / error detected"},
    "Fermer sans évaluer": {"es": "Cerrar sin evaluar", "en": "Close without rating"},
    "Échantillon terminé. Les retours sont enregistrés localement.": {"es": "Muestra terminada. Los comentarios se guardaron localmente.", "en": "Sample complete. Feedback has been saved locally."},
    "Export de la bibliothèque": {"es": "Exportar biblioteca", "en": "Library export"},
    "Format souhaité : CSV ou JSON ?": {"es": "Formato deseado: ¿CSV o JSON?", "en": "Desired format: CSV or JSON?"},
    "Export": {"es": "Exportación", "en": "Export"},
    "Choisissez CSV ou JSON.": {"es": "Elija CSV o JSON.", "en": "Choose CSV or JSON."},
    "Export terminé": {"es": "Exportación terminada", "en": "Export complete"},
    "Rapport thématique": {"es": "Informe temático", "en": "Thematic report"},
    "Thème à examiner (ex. autisme, mémoire de travail, double exceptionnalité) :": {"es": "Tema que se examinará (p. ej., autismo, memoria de trabajo, doble excepcionalidad):", "en": "Topic to examine (e.g. autism, working memory, twice-exceptionality):"},
    "Rapport thématique créé": {"es": "Informe temático creado", "en": "Thematic report created"},
    "Rapport créé": {"es": "Informe creado", "en": "Report created"},
    "Erreur d'export": {"es": "Error de exportación", "en": "Export error"},
    "Erreur de collecte": {"es": "Error de recopilación", "en": "Collection error"},
    "Erreur": {"es": "Error", "en": "Error"},
})
