import sys
import pytest
from neuroveilleur import windows_startup as ws


def test_startup_command_uses_frozen_executable(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Program Files\NeuroVeilleur\NeuroVeilleur.exe")
    assert ws.startup_command() == '"C:\\Program Files\\NeuroVeilleur\\NeuroVeilleur.exe"'


def test_startup_command_quotes_python_and_script(monkeypatch):
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Python\python.exe")
    command = ws.startup_command()
    assert command.startswith('"C:\\Python\\python.exe" "')
    assert command.endswith('run_app.py"')


def test_registry_operations_are_windows_only(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(OSError):
        ws.set_startup(True)
    assert ws.is_startup_enabled() is False
