import json
from pathlib import Path

from neuroveilleur.config import Settings


def test_legacy_config_inherits_interface_language_for_reports(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"language":"es"}', encoding="utf-8")
    settings = Settings.load(path)
    assert settings.language == "es"
    assert settings.output_language == "es"


def test_invalid_values_are_normalized(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({
        "language": "de", "output_language": "xx", "daily_hour": 88,
        "relevance_threshold": 99, "lookback_years": -4,
        "max_results_per_topic": 0, "scheduler_enabled": "yes",
        "start_with_windows": 1,
    }), encoding="utf-8")
    settings = Settings.load(path)
    assert settings.language == "fr"
    assert settings.output_language == "fr"
    assert settings.daily_hour == 8
    assert settings.relevance_threshold == 6.0
    assert settings.lookback_years == 10
    assert settings.max_results_per_topic == 100
    assert settings.scheduler_enabled is True
    assert settings.start_with_windows is True


def test_corrupt_config_is_preserved_and_defaults_are_recreated(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{not valid json', encoding="utf-8")
    settings = Settings.load(path)
    assert settings.language == "fr"
    assert path.exists()
    assert (tmp_path / "config.json.invalid").read_text(encoding="utf-8") == '{not valid json'
    assert json.loads(path.read_text(encoding="utf-8"))["language"] == "fr"


def test_save_is_valid_json_and_leaves_no_temporary_files(tmp_path):
    path = tmp_path / "nested" / "config.json"
    settings = Settings(language="en", output_language="es", daily_hour=23)
    settings.save(path)
    loaded = Settings.load(path)
    assert loaded.language == "en"
    assert loaded.output_language == "es"
    assert loaded.daily_hour == 23
    assert list(path.parent.glob("*.tmp")) == []


def test_normalization_rejects_non_string_language_values():
    settings = Settings(language=[], output_language={})
    settings.normalize()
    assert settings.language == "fr"
    assert settings.output_language == "fr"
