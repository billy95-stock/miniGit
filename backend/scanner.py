"""Scan des dossiers surveillés et calcul des empreintes SHA-256 (hashlib). À implémenter."""


import hashlib
from pathlib import Path


def calculer_empreinte(chemin_fichier):
    sha256_hash = hashlib.sha256()
    try:
        with open(chemin_fichier, "rb") as f:
            for bloc in iter(lambda: f.read(4096), b""):
                sha256_hash.update(bloc)
        return sha256_hash.hexdigest()
    except (OSError, IOError):
        return None


def scan(dossier_a_surveiller):
    dossier = Path(dossier_a_surveiller)
    resultat = {}

    for fichier in dossier.rglob("*"):
        match fichier.is_file():
            case True:
                empreinte = calculer_empreinte(fichier)
                match bool(empreinte):
                    case True:
                        chemin_relatif = fichier.relative_to(dossier).as_posix()
                        resultat[chemin_relatif] = empreinte

    return resultat
