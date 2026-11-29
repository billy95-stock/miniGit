"""Chemins du projet et lecture/écriture de config.json."""

import json
from pathlib import Path

# Dossiers du projet (calculés à partir de l'emplacement de ce fichier,
# comme ça le programme marche peu importe d'où on le lance).
# Ce fichier est dans miniGit/backend/server/ -> on remonte 3 fois.
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
CONFIG_PATH = ROOT_DIR / "config.json"

# Valeurs utilisées si une clé manque dans config.json
DEFAULT_CONFIG = {
    "watched_folders": [],
    "history_dir": "history",
    "check_interval": 10,        # secondes entre deux vérifications
    "stabilization_delay": 60,   # secondes sans modification avant une sauvegarde auto
    "allowed_extensions": [],    # ex : [".txt", ".py"] ; liste vide = tous les fichiers
    "host": "127.0.0.1",
    "port": 8080,
}

# La config utilisée par tout le programme (remplie au démarrage par main.py).
# On ne fait jamais CONFIG = ..., seulement CONFIG.update(...) ou CONFIG[clé] = ...,
# pour que tous les fichiers et le thread de surveillance partagent le même dictionnaire.
CONFIG = {}


def load_config():
    """Lit config.json et complète avec les valeurs par défaut."""
    config = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            config.update(json.load(f))
    except FileNotFoundError:
        print(f"[config] {CONFIG_PATH} introuvable, valeurs par défaut utilisées")
    except json.JSONDecodeError as e:
        print(f"[config] config.json invalide ({e}), valeurs par défaut utilisées")
    return config


def save_config():
    """Réécrit config.json avec la config actuelle."""
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(CONFIG, f, indent=4, ensure_ascii=False)
        f.write("\n")
