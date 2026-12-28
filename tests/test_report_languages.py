from neuroveilleur.database import Database
from neuroveilleur.reports import thematic_report


def test_thematic_report_has_spanish_framing(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    path = thematic_report(db, "autismo", output_dir=tmp_path, language="es")
    content = path.read_text(encoding="utf-8")
    assert "Informe temático" in content
    assert "Fecha de generación" in content
    assert "No constituye un metaanálisis" in content


def test_thematic_report_has_english_framing(tmp_path):
    db = Database(tmp_path / "db.sqlite")
    path = thematic_report(db, "autism", output_dir=tmp_path, language="en")
    content = path.read_text(encoding="utf-8")
    assert "Thematic report" in content
    assert "Generated on" in content
    assert "It is not a meta-analysis" in content

from neuroveilleur.reports import daily_report


def test_daily_report_is_localized_in_spanish(tmp_path):
    db = Database(tmp_path / "daily.sqlite")
    path = daily_report(db, output_dir=tmp_path, language="es")
    content = path.read_text(encoding="utf-8")
    assert "Vigilancia científica" in content
    assert "Nuevas publicaciones registradas" in content


def test_daily_report_is_localized_in_english(tmp_path):
    db = Database(tmp_path / "daily-en.sqlite")
    path = daily_report(db, output_dir=tmp_path, language="en")
    content = path.read_text(encoding="utf-8")
    assert "Scientific monitoring" in content
    assert "New publications recorded" in content
