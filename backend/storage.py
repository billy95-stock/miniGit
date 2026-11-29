
import shutil
from pathlib import Path
import json
import zipfile
import io

HISTORY_DIR = Path(__file__).resolve().parent.parent / "history"


def init_storage(history_dir="history"):
    """
    Crée le dossier d'historique s'il n'existe pas.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     dossier = init_storage(tmp)
    ...     dossier.exists()
    True
    """
    global HISTORY_DIR

    HISTORY_DIR = Path(history_dir).resolve()
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    return HISTORY_DIR


def snapshot_dir(number):
    """
    Renvoie le chemin du dossier d'un snapshot.

    >>> snapshot_dir(1).name
    'snapshot_001'
    >>> snapshot_dir(12).name
    'snapshot_012'
    """
    return HISTORY_DIR / f"snapshot_{number:03d}"


def create_snapshot(number, source_dir, changes):
    """
    Copie les fichiers ajoutés et modifiés dans un snapshot.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     source = Path(tmp) / "source"
    ...     source.mkdir()
    ...     _ = (source / "a.txt").write_text("bonjour")
    ...     _ = init_storage(Path(tmp) / "history")
    ...     changements = {"added": ["a.txt"], "modified": []}
    ...     dossier = create_snapshot(1, source, changements)
    ...     (dossier / "files" / "a.txt").read_text()
    'bonjour'
    """
    dossier = snapshot_dir(number)
    files_dir = dossier / "files"
    files_dir.mkdir(parents=True, exist_ok=True)

    for file_path in changes.get("added", []) + changes.get("modified", []):
        source = Path(source_dir) / file_path

        if source.is_file():
            destination = files_dir / file_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

    return dossier


def save_metadata(version):
    """
    Enregistre les informations d'une version dans un fichier JSON.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     _ = init_storage(tmp)
    ...     version = {"number": 1, "files": {}}
    ...     _ = save_metadata(version)
    ...     (snapshot_dir(1) / "metadata.json").is_file()
    True
    """
    dossier = snapshot_dir(version["number"])
    dossier.mkdir(parents=True, exist_ok=True)

    fichier = dossier / "metadata.json"

    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(version, f, indent=4, ensure_ascii=False)


def load_metadata(number):
    """
    Charge les informations d'une version depuis un fichier JSON.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     _ = init_storage(tmp)
    ...     version = {"number": 1, "files": {}}
    ...     _ = save_metadata(version)
    ...     load_metadata(1)["number"]
    1
    """
    fichier = snapshot_dir(number) / "metadata.json"

    with open(fichier, "r", encoding="utf-8") as f:
        return json.load(f)


def load_all_metadata():
    """
    Charge toutes les versions sauvegardées dans l'ordre.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     _ = init_storage(tmp)
    ...     _ = save_metadata({"number": 2, "files": {}})
    ...     _ = save_metadata({"number": 1, "files": {}})
    ...     [v["number"] for v in load_all_metadata()]
    [1, 2]
    """
    versions = []

    for dossier in HISTORY_DIR.glob("snapshot_*"):
        fichier = dossier / "metadata.json"

        if fichier.is_file():
            with open(fichier, "r", encoding="utf-8") as f:
                versions.append(json.load(f))

    versions.sort(key=lambda version: version["number"])

    return versions


def read_file(sha):
    """
    Renvoie le contenu d'un fichier à partir de son SHA-256.

    >>> import tempfile
    >>> import hashlib
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     _ = init_storage(tmp)
    ...     contenu = b"bonjour"
    ...     empreinte = hashlib.sha256(contenu).hexdigest()
    ...     dossier = snapshot_dir(1) / "files"
    ...     dossier.mkdir(parents=True)
    ...     _ = (dossier / "a.txt").write_bytes(contenu)
    ...     version = {"number": 1, "files": {"a.txt": empreinte}}
    ...     _ = save_metadata(version)
    ...     read_file(empreinte)
    b'bonjour'
    """
    for version in load_all_metadata():
        files = version.get("files", {})

        for path, empreinte in files.items():
            if empreinte == sha:
                copie = (
                    snapshot_dir(version["number"])
                    / "files"
                    / path
                )

                if copie.is_file():
                    return copie.read_bytes()

    raise FileNotFoundError(
        f"Aucune copie trouvée pour l'empreinte {sha}"
    )


def export_zip(version):
    """
    Exporte tous les fichiers d'une version dans une archive ZIP.

    >>> import tempfile
    >>> import hashlib
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     _ = init_storage(tmp)
    ...     contenu = b"bonjour"
    ...     empreinte = hashlib.sha256(contenu).hexdigest()
    ...     dossier = snapshot_dir(1) / "files"
    ...     dossier.mkdir(parents=True)
    ...     _ = (dossier / "a.txt").write_bytes(contenu)
    ...     version = {"number": 1, "files": {"a.txt": empreinte}}
    ...     _ = save_metadata(version)
    ...     archive = zipfile.ZipFile(io.BytesIO(export_zip(version)))
    ...     archive.read("a.txt")
    b'bonjour'
    """
    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer, "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:

        for path, sha in version.get("files", {}).items():
            contenu = read_file(sha)
            archive.writestr(path, contenu)

    return buffer.getvalue()


def taille_historique():
    """
    Renvoie la taille totale de l'historique en octets.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as tmp:
    ...     dossier = init_storage(tmp)
    ...     _ = (dossier / "test.txt").write_bytes(b"bonjour")
    ...     taille_historique()
    7
    """
    total = 0

    if HISTORY_DIR.exists():
        for fichier in HISTORY_DIR.rglob("*"):
            if fichier.is_file():
                total += fichier.stat().st_size

    return total


def format_taille(octets):
    """
    Convertit une taille en octets en texte lisible.

    >>> format_taille(500)
    '500 o'
    >>> format_taille(1024)
    '1.0 Ko'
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
