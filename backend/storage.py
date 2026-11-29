
import shutil
from pathlib import Path
import json
import zipfile
import io

HISTORY_DIR = Path(__file__).resolve().parent.parent / "history"


def init_storage(history_dir="history"):
    """Crée le dossier d'historique s'il n'existe pas."""
    global HISTORY_DIR

    project_root = Path(__file__).resolve().parent.parent
    HISTORY_DIR = project_root / history_dir

    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    return HISTORY_DIR

def snapshot_dir(number):
    """Chemin du dossier d'un snapshot : history/snapshot_001, snapshot_002..."""
    return HISTORY_DIR / f"snapshot_{number:03d}"


def create_snapshot(number, source_dir, changes):
    """Copie les fichiers ajoutés et modifiés dans un snapshot.

    Les chemins de changes sont relatifs au dossier surveillé (ex : "sous/b.txt").
    """
    files_dir = snapshot_dir(number) / "files"
    files_dir.mkdir(parents=True, exist_ok=True)

    for file_path in changes["added"] + changes["modified"]:
        source = Path(source_dir) / file_path
        if source.is_file():
            destination = files_dir / file_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

    return snapshot_dir(number)


def save_metadata(version):
    """Enregistre les informations d'une version dans un fichier JSON."""
    dossier = snapshot_dir(version["number"])
    dossier.mkdir(parents=True, exist_ok=True)

    with open(dossier / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(version, f, indent=4, ensure_ascii=False)


def load_metadata(number):
    """Charge les informations d'une version depuis un fichier JSON."""
    with open(snapshot_dir(number) / "metadata.json", "r", encoding="utf-8") as f:
        return json.load(f)


def load_all_metadata():
    """Charge toutes les versions sauvegardées, triées par numéro."""
    versions = []

    for dossier in HISTORY_DIR.glob("snapshot_*"):
        fichier = dossier / "metadata.json"

        if fichier.is_file():
            with open(fichier, "r", encoding="utf-8") as f:
                versions.append(json.load(f))

    versions.sort(key=lambda version: version["number"])
    return versions


def read_file(sha):
    """Renvoie le contenu (bytes) d'un fichier sauvegardé à partir de son empreinte SHA-256.

    Un snapshot ne contient que les fichiers ajoutés ou modifiés : on cherche
    la version où un fichier avec cette empreinte a été copié.
    """
    for version in load_all_metadata():
        for path in version["changes"]["added"] + version["changes"]["modified"]:
            if version["files"].get(path) == sha:
                copie = snapshot_dir(version["number"]) / "files" / path

                if copie.is_file():
                    return copie.read_bytes()

    raise FileNotFoundError(f"Aucune copie trouvée pour l'empreinte {sha}")


def export_zip(version):
    """Exporte tous les fichiers d'une version dans une archive ZIP."""
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, sha in version["files"].items():
            contenu = read_file(sha)
            archive.writestr(path, contenu)

    return buffer.getvalue()

def taille_historique():
    """Renvoie la taille totale de l'historique en octets."""
    total = 0

    if HISTORY_DIR.exists():
        for fichier in HISTORY_DIR.rglob("*"):
            if fichier.is_file():
                total += fichier.stat().st_size

    return total


def format_taille(octets):
    """Convertit une taille en octets en texte lisible.

    >>> format_taille(500)
    '500 o'
    >>> format_taille(2048)
    '2.0 Ko'
    >>> format_taille(5 * 1024 * 1024)
    '5.0 Mo'
    """
    if octets < 1024:
        return f"{octets} o"
    elif octets < 1024 * 1024:
        return f"{octets / 1024:.1f} Ko"
    else:
        return f"{octets / (1024 * 1024):.1f} Mo"
