"""Réception des requêtes HTTP : fichiers du front ou routes /api/..."""

import json
import re
from http.server import SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from server.routes import ROUTES, ApiError, FileDownload


class Handler(SimpleHTTPRequestHandler):
    """Sert les fichiers du dossier frontend/ et les routes /api/..."""

    def do_GET(self):
        if self.path.startswith("/api/"):
            self.handle_api("GET")
        else:
            super().do_GET()   # fichiers du front (index.html, app.js...)

    def do_POST(self):
        if self.path.startswith("/api/"):
            self.handle_api("POST")
        else:
            self.send_json({"error": "Route inconnue"}, 404)

    def handle_api(self, method):
        url = urlparse(self.path)
        path = url.path
        try:
            for route_method, pattern, func in ROUTES:
                match = re.fullmatch(pattern, path)
                if match and route_method == method:
                    # body = corps JSON + paramètres de l'URL (?path=...)
                    body = self.read_body()
                    for key, values in parse_qs(url.query).items():
                        body[key] = values[0]
                    data, status = func(body, *match.groups())
                    if isinstance(data, FileDownload):
                        self.send_file(data, status)
                    else:
                        self.send_json(data, status)
                    return
            raise ApiError(404, "Route inconnue")
        except ApiError as e:
            self.send_json({"error": e.message}, e.status)
        except Exception as e:
            print(f"[api] erreur sur {method} {path} : {e!r}")
            self.send_json({"error": "Erreur interne du serveur"}, 500)

    def read_body(self):
        """Lit le corps JSON d'une requête POST ({} s'il n'y en a pas)."""
        length = int(self.headers.get("Content-Length") or 0)
        if length == 0:
            return {}
        try:
            body = json.loads(self.rfile.read(length))
        except json.JSONDecodeError:
            raise ApiError(400, "Corps de requête JSON invalide")
        if not isinstance(body, dict):
            raise ApiError(400, "Le corps de la requête doit être un objet JSON")
        return body

    def send_json(self, data, status=200):
        content = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_file(self, download, status=200):
        """Envoie un fichier à télécharger (Content-Disposition: attachment)."""
        self.send_response(status)
        self.send_header("Content-Type", download.content_type)
        self.send_header("Content-Disposition", f'attachment; filename="{download.filename}"')
        self.send_header("Content-Length", str(len(download.content)))
        self.end_headers()
        self.wfile.write(download.content)
