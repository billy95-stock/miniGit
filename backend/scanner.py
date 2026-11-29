"""Scan des dossiers surveillés et calcul des empreintes SHA-512 (hashlib)."""


import hashlib
from pathlib import Path


def calculer_empreinte(chemin_fichier):
    sha512_hash = hashlib.sha512()
    try:
        with open(chemin_fichier, "rb") as f:
            while bloc := f.read(4096):
                sha512_hash.update(bloc)
        return sha512_hash.hexdigest()
    except (OSError, IOError):
        return None


def scan(dossier_a_surveiller, extensions_autorisees=None):
    dossier = Path(dossier_a_surveiller)
    resultat = {}
    autorisees = None if extensions_autorisees is None else {e.lower() for e in extensions_autorisees}

    for fichier in dossier.rglob("*"):
        match fichier.is_file():
            case True:
                chemin_relatif = fichier.relative_to(dossier).as_posix()
                match autorisees is None or fichier.suffix.lower() in autorisees:
                    case True:
                        empreinte = calculer_empreinte(fichier)
                        match bool(empreinte):
                            case True:
                                resultat[chemin_relatif] = empreinte
                            case False:
                                pass
                    case False:
                        pass
            case False:
                pass

    return resultat
