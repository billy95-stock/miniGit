"""Routes de l'API : chaque fonction api_... renvoie (données, code HTTP)."""

from pathlib import Path

import scanner
import storage
import versions

from server.config import CONFIG, save_config

# Liste des versions, partagée avec le thread de surveillance
# (rechargée depuis history/ au démarrage par main.py)
HISTORY = []


class ApiError(Exception):
    """Erreur renvoyée au front sous la forme {"error": message}."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


class FileDownload:
    """Réponse "fichier à télécharger" au lieu de JSON (ex : le zip d'une version)."""

    def __init__(self, content, filename, content_type="application/octet-stream"):
        self.content = content          # les octets du fichier
        self.filename = filename        # nom proposé au téléchargement
        self.content_type = content_type


# ---------------------------------------------------------------------------
# Petites fonctions utilisées par les routes
# ---------------------------------------------------------------------------

def main_folder():
    if not CONFIG["watched_folders"]:
        raise ApiError(400, "Aucun dossier surveillé dans config.json")
    return CONFIG["watched_folders"][0]


def scan_folder(folder):
    """scanner.scan() avec le filtre d'extensions de config.json.

    On relit CONFIG à chaque appel : si le filtre change, il s'applique tout de suite.
    """
    extensions = CONFIG["allowed_extensions"] or None   # liste vide -> None = tous les fichiers
    return scanner.scan(folder, extensions)


def get_version(number):
    for version in HISTORY:
        if version["number"] == number:
            return version
    raise ApiError(404, f"Version {number} introuvable")


# ---------------------------------------------------------------------------
# Fonctions de l'API
# ---------------------------------------------------------------------------

def api_get_config(body):
    return CONFIG, 200


def api_set_config(body):
    """Modifie check_interval et/ou stabilization_delay depuis le front."""
    for key in ("check_interval", "stabilization_delay"):
        if key in body:
            value = body[key]
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ApiError(400, f"{key} doit être un entier >= 1")
            CONFIG[key] = value
    save_config()
    return CONFIG, 200


def api_folders(body):
    folders = [{"path": f, "exists": Path(f).is_dir()} for f in CONFIG["watched_folders"]]
    return folders, 200


def api_status(body):
    """Changements pas encore sauvegardés depuis la dernière version."""
    last_state = HISTORY[-1]["files"] if HISTORY else {}
    return versions.compare(last_state, scan_folder(main_folder())), 200


def api_unreadable(body):
    """Fichiers du dossier surveillé qu'on ne peut pas lire (donc pas sauvegardés)."""
    return scanner.fichiers_inaccessibles(main_folder()), 200


def api_list_versions(body):
    return versions.list_versions(HISTORY), 200


def api_save(body):
    """Sauvegarde manuelle."""
    main_folder()  # vérifie qu'il y a bien un dossier surveillé
    version = versions.save_now(HISTORY, CONFIG, scan_folder)
    if version is None:
        return {"version": None, "message": "Aucun changement à sauvegarder"}, 200
    return {"version": versions.list_versions([version])[0]}, 201


def api_version_files(body, number):
    version = get_version(int(number))
    files = [{"path": path, "hash": h} for path, h in sorted(version["files"].items())]
    return files, 200


def api_file_content(body, number):
    """Contenu d'un fichier dans une ancienne version (?path=... dans l'URL)."""
    version = get_version(int(number))
    path = body.get("path")
    if path not in version["files"]:
        raise ApiError(404, f"Le fichier {path} n'existe pas dans la version {number}")

    try:
        data = storage.read_file(version["files"][path])
    except FileNotFoundError:
        raise ApiError(404, "La copie de ce fichier est introuvable dans history/")

    try:
        content = data.decode("utf-8")
    except UnicodeDecodeError:
        content = "(fichier binaire, impossible à afficher)"
    return {"path": path, "content": content}, 200


def api_zip(body, number):
    """Télécharge une version complète en .zip."""
    version = get_version(int(number))
    try:
        content = storage.export_zip(version)
    except FileNotFoundError as e:
        raise ApiError(500, str(e))
    return FileDownload(content, f"version_{version['number']:03d}.zip", "application/zip"), 200


def api_storage_size(body):
    """Place prise par history/ sur le disque."""
    octets = storage.taille_historique()
    return {"bytes": octets, "text": storage.format_taille(octets)}, 200


def api_restore(body, number):
    """Restaure une version dans le dossier d'origine ou dans body["target"]."""
    version = get_version(int(number))
    target = body.get("target") or main_folder()   # vide = dossier d'origine
    try:
        versions.restore(HISTORY, version["number"], target, storage.read_file)
    except FileNotFoundError as e:
        raise ApiError(500, str(e))
    return {"message": f"Version {number} restaurée"}, 200


# (méthode, motif de l'URL, fonction). Les (\d+) sont passés en paramètres.
ROUTES = [
    ("GET",  r"/api/config",                    api_get_config),
    ("POST", r"/api/config",                    api_set_config),
    ("GET",  r"/api/folders",                   api_folders),
    ("GET",  r"/api/status",                    api_status),
    ("GET",  r"/api/unreadable",                api_unreadable),
    ("GET",  r"/api/versions",                  api_list_versions),
    ("POST", r"/api/versions",                  api_save),
    ("GET",  r"/api/versions/(\d+)/files",      api_version_files),
    ("GET",  r"/api/versions/(\d+)/file",       api_file_content),
    ("GET",  r"/api/versions/(\d+)/zip",        api_zip),
    ("GET",  r"/api/storage",                   api_storage_size),
    ("POST", r"/api/versions/(\d+)/restore",    api_restore),
]
