from neuroveilleur.i18n import SUPPORTED_LANGUAGES, translate
from neuroveilleur.config import Settings


def test_supported_languages_are_french_spanish_english():
    assert set(SUPPORTED_LANGUAGES) == {"fr", "es", "en"}


def test_main_controls_have_translations():
    assert translate("Lancer une collecte", "es") == "Iniciar una recopilación"
    assert translate("Lancer une collecte", "en") == "Run collection"
    assert translate("Lancer une collecte", "fr") == "Lancer une collecte"


def test_unknown_language_falls_back_to_french():
    assert translate("Lancer une collecte", "de") == "Lancer une collecte"


def test_settings_include_separate_output_language(tmp_path):
    path = tmp_path / "config.json"
    settings = Settings(language="es", output_language="en")
    settings.save(path)
    loaded = Settings.load(path)
    assert loaded.language == "es"
    assert loaded.output_language == "en"


def test_legacy_settings_inherit_interface_language_for_output(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"language":"es"}', encoding="utf-8")
    loaded = Settings.load(path)
    assert loaded.language == "es"
    assert loaded.output_language == "es"


def test_secondary_windows_are_localized_in_all_languages():
    assert translate("Gestion des mots-clés de veille", "es") == "Gestión de palabras clave de seguimiento"
    assert translate("Gestion des mots-clés de veille", "en") == "Monitoring keyword management"
    assert translate("Analyse scientifique — NeuroVeilleur", "es") == "Análisis científico — NeuroVeilleur"
    assert translate("Analyse scientifique — NeuroVeilleur", "en") == "Scientific analysis — NeuroVeilleur"


def test_dynamic_messages_preserve_interpolated_values():
    template = translate("Modèle téléchargé et vérifié :\n{path}", "en")
    assert "{path}" in template
    assert "Model downloaded and verified" in template


def test_keyword_and_quality_controls_are_translated():
    assert translate("Ajouter", "es") == "Añadir"
    assert translate("Ajouter", "en") == "Add"
    assert translate("Actif pour les prochaines collectes", "es").startswith("Activo")
    assert translate("Actif pour les prochaines collectes", "en").startswith("Active")
    assert translate("Contrôle qualité hebdomadaire", "es") == "Control de calidad semanal"
    assert translate("Contrôle qualité hebdomadaire", "en") == "Weekly quality control"

def test_export_and_thematic_dialogs_are_translated():
    assert translate("Format souhaité : CSV ou JSON ?", "es").startswith("Formato")
    assert translate("Format souhaité : CSV ou JSON ?", "en").startswith("Desired format")
    assert translate("Rapport thématique créé", "es") == "Informe temático creado"
    assert translate("Rapport thématique créé", "en") == "Thematic report created"
