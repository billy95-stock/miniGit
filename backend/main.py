"""Point d'entrée de miniGit : prépare tout puis lance le serveur web.

Le code du serveur est rangé dans le dossier server/ :
- server/config.py  : chemins du projet et config.json
- server/routes.py  : fonctions de l'API et table des routes
- server/handler.py : réception des requêtes HTTP
"""

import os
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import storage
import versions

from server.config import CONFIG, FRONTEND_DIR, ROOT_DIR, load_config
from server.handler import Handler
from server.routes import HISTORY, scan_folder


def main():
    # On se place à la racine du projet pour que les chemins de config.json
    # (dossier surveillé, history/) soient relatifs au projet
    os.chdir(ROOT_DIR)
    CONFIG.update(load_config())
    storage.init_storage(CONFIG["history_dir"])
    for folder in CONFIG["watched_folders"]:
        Path(folder).mkdir(parents=True, exist_ok=True)
    HISTORY.extend(storage.load_all_metadata())   # versions déjà sauvegardées
    print(f"[history] {len(HISTORY)} version(s) rechargée(s)")

    # Surveillance automatique en arrière-plan (daemon : s'arrête avec le serveur)
    if CONFIG["watched_folders"]:
        watcher = threading.Thread(
            target=versions.watch_loop,
            args=(HISTORY, CONFIG, scan_folder),
            daemon=True,
        )
        watcher.start()

    handler = partial(Handler, directory=str(FRONTEND_DIR))
    server = ThreadingHTTPServer((CONFIG["host"], CONFIG["port"]), handler)

    print(f"Serveur lancé sur http://{CONFIG['host']}:{CONFIG['port']}", flush=True)
    print("Ctrl+C pour arrêter", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt du serveur")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
