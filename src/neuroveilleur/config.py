"""Validated, crash-resistant local settings for NeuroVeilleur."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile
from typing import Any

APP_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "NeuroVeilleur"
SUPPORTED_LANGUAGES = {"fr", "es", "en"}


@dataclass
class Settings:
    openalex_email: str = "info@umanchay.com"
    daily_hour: int = 8
    scheduler_enabled: bool = True
    start_with_windows: bool = False
    relevance_threshold: float = 6.0
    lookback_years: int = 10
    max_results_per_topic: int = 100
    language: str = "fr"
    output_language: str = "fr"

    def normalize(self) -> "Settings":
        """Repair invalid or obsolete values without preventing application startup."""
        if not isinstance(self.language, str) or self.language not in SUPPORTED_LANGUAGES:
            self.language = "fr"
        if not isinstance(self.output_language, str) or self.output_language not in SUPPORTED_LANGUAGES:
            self.output_language = self.language
        try:
            hour = int(self.daily_hour)
            self.daily_hour = hour if 0 <= hour <= 23 else 8
        except (TypeError, ValueError):
            self.daily_hour = 8
        try:
            threshold = float(self.relevance_threshold)
            self.relevance_threshold = threshold if 0.0 <= threshold <= 10.0 else 6.0
        except (TypeError, ValueError):
            self.relevance_threshold = 6.0
        try:
            years = int(self.lookback_years)
            self.lookback_years = years if 1 <= years <= 50 else 10
        except (TypeError, ValueError):
            self.lookback_years = 10
        try:
            limit = int(self.max_results_per_topic)
            self.max_results_per_topic = limit if 1 <= limit <= 5000 else 100
        except (TypeError, ValueError):
            self.max_results_per_topic = 100
        self.scheduler_enabled = self._as_bool(self.scheduler_enabled, True)
        self.start_with_windows = self._as_bool(self.start_with_windows, False)
        if not isinstance(self.openalex_email, str) or not self.openalex_email.strip():
            self.openalex_email = "info@umanchay.com"
        return self

    @staticmethod
    def _as_bool(value: Any, default: bool) -> bool:
        if isinstance(value, bool):
            return value
        if value in (0, 1):
            return bool(value)
        return default

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        path = Path(path or APP_DIR / "config.json")
        if not path.exists():
            initial_language = "fr"
            if os.name == "nt":
                try:
                    import winreg
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Umanchay\NeuroVeilleur") as key:
                        candidate, _ = winreg.QueryValueEx(key, "Language")
                    if candidate in SUPPORTED_LANGUAGES:
                        initial_language = candidate
                except (OSError, ImportError):
                    pass
            obj = cls(language=initial_language, output_language=initial_language).normalize()
            obj.save(path)
            return obj

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("La configuration doit être un objet JSON.")
            allowed = cls.__dataclass_fields__.keys()
            # Older configurations without output_language inherit the UI language.
            if "output_language" not in data:
                data["output_language"] = data.get("language", "fr")
            return cls(**{key: value for key, value in data.items() if key in allowed}).normalize()
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            # Preserve the damaged file for diagnosis; never overwrite it silently.
            backup = path.with_name(path.name + ".invalid")
            try:
                if not backup.exists():
                    path.replace(backup)
                else:
                    path.unlink(missing_ok=True)
            except OSError:
                pass
            obj = cls().normalize()
            obj.save(path)
            return obj

    def save(self, path: Path | None = None) -> None:
        path = Path(path or APP_DIR / "config.json")
        self.normalize()
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.__dict__, indent=2, ensure_ascii=False)
        # Write beside the destination and atomically replace it to avoid truncated
        # JSON if Windows shuts down or the process exits during a save.
        fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, path)
        finally:
            try:
                os.unlink(temp_name)
            except FileNotFoundError:
                pass
