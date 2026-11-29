"""Scan des dossiers surveillés et calcul des empreintes SHA-512 (hashlib)."""


import fnmatch
import hashlib
from pathlib import Path


MOTIFS_DEFAUT = ("*~", "*.swp", ".DS_Store")


def calculer_empreinte(chemin_fichier):
    """Calcule l'empreinte SHA-512 d'un fichier ou None en cas d'erreur.

    >>> calculer_empreinte(Path("fichier_introuvable_99999.txt")) is None
    True
    """
    sha512_hash = hashlib.sha512()
    try:
        with open(chemin_fichier, "rb") as f:
            while bloc := f.read(4096):
                sha512_hash.update(bloc)
        return sha512_hash.hexdigest()
    except (OSError, IOError):
        return None


def _lire_motifs_ignore(dossier):
    """Charge les motifs par défaut et ceux de .minigitignore à la racine."""
    motifs = list(MOTIFS_DEFAUT)
    fichier_ignore = dossier / ".minigitignore"
    match fichier_ignore.is_file():
        case True:
            try:
                with open(fichier_ignore, "r", encoding="utf-8") as f:
                    for ligne in f:
                        motif = ligne.strip()
                        match bool(motif) and not motif.startswith("#"):
                            case True:
                                motifs.append(motif)
                            case False:
                                pass
            except (OSError, IOError):
                pass
        case False:
            pass
    return motifs


def _est_ignore(chemin_relatif, fichier, motifs, autorisees):
    """Vérifie si un fichier doit etre ignore selon extensions et les motif"""
    match autorisees is None or fichier.suffix.lower() in autorisees:
        case False:
            return True
        case True:
            pass

    for motif in motifs:
        match (
            fnmatch.fnmatch(chemin_relatif, motif)
            or fnmatch.fnmatch(fichier.name, motif)
            or (motif.endswith("/") and chemin_relatif.startswith(motif))
            or (motif.endswith("/*") and chemin_relatif.startswith(motif[:-1]))
        ):
            case True:
                return True
            case False:
                pass

    return False


def fichiers_inaccessibles(dossier_a_surveiller):
    """Renvoie la liste des chemins relatifs des fichiers illisibles.

    >>> fichiers_inaccessibles(Path("dossier_introuvable_99999"))
    []
    """
    dossier = Path(dossier_a_surveiller)
    inaccessibles = []

    match dossier.exists() and dossier.is_dir():
        case False:
            return inaccessibles
        case True:
            pass

    for fichier in dossier.rglob("*"):
        match fichier.is_file():
            case True:
                empreinte = calculer_empreinte(fichier)
                match empreinte is None:
                    case True:
                        inaccessibles.append(fichier.relative_to(dossier).as_posix())
                    case False:
                        pass
            case False:
                pass

    return inaccessibles


def scan(dossier_a_surveiller, extensions_autorisees=None):
    """Scanne un dossier et renvoie {chemin_relatif: empreinte_sha512}.

    >>> scan(Path("dossier_introuvable_99999"))
    {}
    """
    dossier = Path(dossier_a_surveiller)
    resultat = {}
    autorisees = None if extensions_autorisees is None else {e.lower() for e in extensions_autorisees}
    motifs = _lire_motifs_ignore(dossier)

    for fichier in dossier.rglob("*"):
        match fichier.is_file():
            case True:
                chemin_relatif = fichier.relative_to(dossier).as_posix()
                match _est_ignore(chemin_relatif, fichier, motifs, autorisees):
                    case False:
                        empreinte = calculer_empreinte(fichier)
                        match bool(empreinte):
                            case True:
                                resultat[chemin_relatif] = empreinte
                            case False:
                                pass
                    case True:
                        pass
            case False:
                pass

    return resultat
