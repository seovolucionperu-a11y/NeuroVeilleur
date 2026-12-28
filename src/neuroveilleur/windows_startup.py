"""Gestion facultative du lancement avec la session Windows."""
from __future__ import annotations

import os
import sys

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "NeuroVeilleur"


def startup_command() -> str:
    """Commande à enregistrer pour une application PyInstaller ou en développement."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "run_app.py"))
    return f'"{sys.executable}" "{script}"'


def set_startup(enabled: bool) -> None:
    """Active/désactive le démarrage utilisateur (HKCU), sans droits administrateur."""
    if sys.platform != "win32":
        raise OSError("Le démarrage automatique est disponible uniquement sous Windows.")
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass


def is_startup_enabled() -> bool:
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, VALUE_NAME)
            return True
    except FileNotFoundError:
        return False
