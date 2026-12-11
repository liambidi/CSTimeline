# -*- coding: utf-8 -*-
"""
Faux serveur Firebase, pour tester le mode en ligne SANS toucher à la vraie base.

Il imite la petite partie de l'API REST de Firebase Realtime Database dont le jeu a besoin :
  - lire une partie          GET    /parties/ABCD.json
  - créer une partie         PUT    /parties/ABCD.json   (avec "if-match: null_etag")
  - modifier une partie      PATCH  /parties/ABCD.json
  - suivre une partie en direct : GET avec l'en-tête "Accept: text/event-stream"
Il applique aussi les mêmes règles que la vraie base : on ne touche qu'à /parties/<CODE>,
avec un code de 4 lettres valide. Tout le reste répond 401.

Il sert enfin index.html, pour ouvrir le jeu dans le navigateur.

Lancement (depuis le dossier du projet) :
    python tests/faux_firebase.py
Puis ouvrir :
    http://127.0.0.1:8765/?firebase=http://127.0.0.1:8765
Bibliothèque standard uniquement : rien à installer.
"""

import hashlib
import json
import queue
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8765
DOSSIER_PROJET = Path(__file__).resolve().parent.parent

# Même alphabet que dans le jeu : 23 lettres, sans O, I ni L.
CHEMIN_PARTIE = re.compile(r"^/parties/([A-HJKMNP-Z]{4})\.json$")

# Toutes les parties, en mémoire : { "ABCD": {...}, ... }. Perdues à l'arrêt du serveur.
PARTIES = {}
# Pour chaque code, la liste des files d'attente des navigateurs qui suivent la partie.
ABONNES = {}
VERROU = threading.Lock()


def maintenant_ms():
    """Heure du serveur en millisecondes, comme {".sv": "timestamp"} chez Firebase."""
    return int(time.time() * 1000)


def resoudre(valeur):
    """Remplace chaque {".sv": "timestamp"} par l'heure du serveur, et vide -> None (comme Firebase)."""
    if isinstance(valeur, dict):
        if valeur == {".sv": "timestamp"}:
            return maintenant_ms()
        propre = {}
        for cle, v in valeur.items():
            v = resoudre(v)
            if v is not None:
                propre[cle] = v
        return propre or None
    if isinstance(valeur, list):
        propre = [resoudre(v) for v in valeur]
        return propre or None
    return valeur


def ecrire_au_chemin(racine, chemin, valeur):
    """Écrit 'valeur' à un chemin du type "joueurs/p_123/vu" dans le dictionnaire 'racine'.
    Une valeur None efface la clé, comme chez Firebase."""
    morceaux = [m for m in chemin.split("/") if m]
    noeud = racine
    for m in morceaux[:-1]:
        if not isinstance(noeud.get(m), dict):
            noeud[m] = {}
        noeud = noeud[m]
    if valeur is None:
        noeud.pop(morceaux[-1], None)
    else:
        noeud[morceaux[-1]] = valeur


def prevenir(code, evenement, donnees):
    """Envoie un événement à tous les navigateurs qui suivent cette partie."""
    for file in ABONNES.get(code, []):
        file.put((evenement, donnees))


class Gestionnaire(BaseHTTPRequestHandler):
    # Pas de journal à chaque requête : la console resterait illisible.
    def log_message(self, *args):
        pass

    # ---------- outils ----------

    def entetes_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type, if-match, x-firebase-etag")
        self.send_header("Access-Control-Expose-Headers", "etag")

    def repondre_json(self, statut, valeur, etag=None):
        corps = json.dumps(valeur).encode("utf-8")
        self.send_response(statut)
        self.entetes_cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        if etag:
            self.send_header("ETag", etag)
        self.end_headers()
        self.wfile.write(corps)

    def refuser(self):
        self.repondre_json(401, {"error": "Permission denied"})

    def lire_corps(self):
        taille = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(taille) or b"null")

    def code_demande(self):
        """Renvoie le code de partie si le chemin est autorisé, sinon None."""
        chemin = self.path.split("?")[0]
        trouve = CHEMIN_PARTIE.match(chemin)
        return trouve.group(1) if trouve else None

    @staticmethod
    def etag_de(valeur):
        return "null_etag" if valeur is None else hashlib.md5(json.dumps(valeur, sort_keys=True).encode()).hexdigest()

    # ---------- méthodes HTTP ----------

    def do_OPTIONS(self):
        self.send_response(200)
        self.entetes_cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        chemin = self.path.split("?")[0]
        if chemin in ("/", "/index.html"):
            return self.servir_index()
        code = self.code_demande()
        if not code:
            return self.refuser()
        if "text/event-stream" in (self.headers.get("Accept") or ""):
            return self.suivre(code)
        with VERROU:
            valeur = PARTIES.get(code)
        etag = self.etag_de(valeur) if self.headers.get("X-Firebase-ETag") == "true" else None
        self.repondre_json(200, valeur, etag)

    def do_PUT(self):
        code = self.code_demande()
        if not code:
            return self.refuser()
        valeur = resoudre(self.lire_corps())
        with VERROU:
            attendu = self.headers.get("if-match")
            if attendu and attendu != self.etag_de(PARTIES.get(code)):
                return self.repondre_json(412, {"error": "ETag mismatch"}, self.etag_de(PARTIES.get(code)))
            if valeur is None:
                PARTIES.pop(code, None)
            else:
                PARTIES[code] = valeur
            prevenir(code, "put", {"path": "/", "data": valeur})
        self.repondre_json(200, valeur)

    def do_PATCH(self):
        code = self.code_demande()
        if not code:
            return self.refuser()
        corps = self.lire_corps()
        if not isinstance(corps, dict):
            return self.repondre_json(400, {"error": "PATCH attend un objet"})
        resolu = {cle: resoudre(v) for cle, v in corps.items()}
        with VERROU:
            partie = PARTIES.setdefault(code, {})
            for cle, v in resolu.items():
                ecrire_au_chemin(partie, cle, v)
            if not partie:
                PARTIES.pop(code, None)
            prevenir(code, "patch", {"path": "/", "data": resolu})
        self.repondre_json(200, resolu)

    def do_DELETE(self):
        code = self.code_demande()
        if not code:
            return self.refuser()
        with VERROU:
            PARTIES.pop(code, None)
            prevenir(code, "put", {"path": "/", "data": None})
        self.repondre_json(200, None)

    # ---------- flux en direct (Server-Sent Events) ----------

    def suivre(self, code):
        file = queue.Queue()
        with VERROU:
            ABONNES.setdefault(code, []).append(file)
            depart = PARTIES.get(code)
        self.send_response(200)
        self.entetes_cors()
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            self.envoyer_evenement("put", {"path": "/", "data": depart})
            while True:
                try:
                    evenement, donnees = file.get(timeout=20)
                except queue.Empty:
                    evenement, donnees = "keep-alive", None
                self.envoyer_evenement(evenement, donnees)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # le navigateur a fermé l'onglet ou s'est déconnecté
        finally:
            with VERROU:
                ABONNES[code].remove(file)

    def envoyer_evenement(self, evenement, donnees):
        texte = f"event: {evenement}\ndata: {json.dumps(donnees)}\n\n"
        self.wfile.write(texte.encode("utf-8"))
        self.wfile.flush()

    # ---------- page du jeu ----------

    def servir_index(self):
        corps = (DOSSIER_PROJET / "index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        # Envoi par morceaux de 16 Ko : sur certains PC Windows, un envoi d'un seul bloc
        # de plus de ~128 Ko reste bloqué (constaté le 2026-12-11).
        for debut in range(0, len(corps), 16384):
            self.wfile.write(corps[debut:debut + 16384])


if __name__ == "__main__":
    serveur = ThreadingHTTPServer(("127.0.0.1", PORT), Gestionnaire)
    serveur.daemon_threads = True
    print(f"Faux Firebase prêt : http://127.0.0.1:{PORT}/?firebase=http://127.0.0.1:{PORT}")
    print("Ctrl+C pour arrêter.")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
