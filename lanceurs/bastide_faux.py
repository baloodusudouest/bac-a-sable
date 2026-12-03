"""Faux services de Bastide dans le Bac à sable (0.6.0) : IA du PC (Ollama), webhook de réveil de Home Assistant et
Paperless, tous INVENTÉS, en HTTP local (bibliothèque standard seulement), lancés DANS le processus de Bastide.

Pourquoi des serveurs et pas de faux transports : Bastide parle à ces services par ses vrais clients HTTP (urllib) ; ainsi
l'essai passe par le vrai code de lecture, de réveil et de connexion. La garde du Bac à sable laisse passer un port que
le processus a ouvert lui-même (bind) et refuse tout le reste : aucune sortie, aucune autre adresse que 127.0.0.1.

- FauxOllama : GET /api/tags (modèle qwen2.5:7b) et POST /api/chat. La réponse est TOUJOURS cohérente avec le texte reçu :
  pour le document de démonstration, les valeurs inventées de ce document (recopiées telles qu'il les écrit) ; pour tout
  autre texte, des chaînes vides (« la valeur ne figure pas ») : jamais une valeur qui ne soit pas dans le texte.
- FauxHA : POST /api/webhook/<identifiant> accepte le réveil et ne fait rien (le faux Ollama répond déjà).
- FauxPaperless : un seul document de démonstration (offre de prêt INVENTÉE, banque et emprunteurs inventés), lisible
  par le jeton de démonstration ; liste, détail (texte), téléchargement (un petit PDF fabriqué ici), étiquettes et types
  (vides), envoi et modification acceptés sans rien faire (rien n'est rangé en simulation).
"""
from __future__ import annotations

import json
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODELE = "qwen2.5:7b"
JETON_DEMO = "jeton-de-demonstration"          # le faux Paperless n'en connaît pas d'autre ; ce n'est pas un secret
IDENTIFIANT_WEBHOOK = "reveil-pc-demonstration"
DOCUMENT_ID = 1
TITRE_DOCUMENT = "Offre de prêt (démonstration)"

# Offre INVENTÉE : banque, emprunteurs, adresse, dossier n'existent pas. Un seul prêt, 150 000 € à 1,85 % sur 240 mois
# (mensualité 748,22 €, comme le jeu d'essai de Bastide à un taux près). Le taux est écrit « en toutes lettres » exprès :
# les règles de Bastide ne le trouvent pas, c'est l'IA (ici le faux Ollama) qui le propose, en orange.
TEXTE_DOCUMENT = """BANQUE DE DÉMONSTRATION DU SUD — OFFRE DE PRÊT IMMOBILIER
Emprunteurs : Personne Inventée et Autre Personne Inventée
Objet : acquisition d’un appartement, 12 rue des Exemples, 00000 Villeneuve-Modèle

Montant du prêt : 150 000,00 €
Le prêt portera intérêt au pourcentage annuel de 1,85 % (hors assurance).
Durée : 240 mois
Date de première échéance : 05/03/2024
Mensualité hors assurance : 748,22 €
Cotisation d’assurance mensuelle : 31,25 €
Taux annuel effectif global (TAEG) : 2,31 %

Fait à Villeneuve-Modèle, le 1er février 2024. Document de démonstration, entièrement inventé.
"""

# Ce que le faux Ollama « lit » dans ce document, recopié exactement comme le document l'écrit.
VALEURS_DOCUMENT = {
    "capital": "150 000,00 €", "taux": "1,85 %", "duree_mois": "240 mois", "date_debut": "05/03/2024",
    "assurance_mensuelle": "31,25 €", "date_deblocage": "", "mensualite": "748,22 €",
}
MARQUE_DOCUMENT = "Document de démonstration, entièrement inventé"


def _normaliser(texte: str) -> str:
    """Espaces insécables ramenés à l'espace ordinaire (le texte vient d'un OCR)."""
    return re.sub(r"[  ]", " ", texte or "")


def reponse_ollama(corps: dict) -> dict:
    """Ce que le faux Ollama répond à un POST /api/chat : un objet conforme au schéma `format` demandé."""
    texte = _normaliser(next((m.get("content", "") for m in corps.get("messages", []) if m.get("role") == "user"), ""))
    schema = corps.get("format") or {}
    lu = VALEURS_DOCUMENT if MARQUE_DOCUMENT in texte else {}

    def objet(sch: dict) -> dict:
        return {cle: lu.get(cle, "") for cle in (sch.get("properties") or {})}

    prets = (schema.get("properties") or {}).get("prets")
    if isinstance(prets, dict):                                    # offre de prêt : un objet par prêt
        return {"prets": [objet(prets.get("items") or {})] if lu else []}
    return objet(schema)


# ---------------------------------------------------------------- un petit PDF fabriqué ici (aperçu du document)

def _echapper_pdf(ligne: str) -> bytes:
    brut = _normaliser(ligne).replace("’", "'").replace("—", "-")
    brut = brut.encode("cp1252", errors="replace")
    return brut.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def pdf_document(titre: str, texte: str) -> bytes:
    """Une page A4 de texte (Helvetica), sans bibliothèque : de quoi montrer un aperçu, rien de plus."""
    lignes = [titre, ""] + texte.splitlines()
    flux = b"BT /F1 11 Tf 14 TL 56 790 Td\n" + b"".join(b"(" + _echapper_pdf(x) + b") '\n" for x in lignes) + b"ET"
    objets = [b"<< /Type /Catalog /Pages 2 0 R >>",
              b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
              b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
              b"/Resources << /Font << /F1 5 0 R >> >> >>",
              b"<< /Length %d >>\nstream\n" % len(flux) + flux + b"\nendstream",
              b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    sortie, positions = b"%PDF-1.4\n", []
    for n, o in enumerate(objets, 1):
        positions.append(len(sortie))
        sortie += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    debut = len(sortie)
    sortie += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objets) + 1)
    sortie += b"".join(b"%010d 00000 n \n" % p for p in positions)
    sortie += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objets) + 1, debut)
    return sortie


# ---------------------------------------------------------------- serveurs

class _Gestionnaire(BaseHTTPRequestHandler):
    """Un gestionnaire HTTP aux méthodes `repondre(methode, chemin, requete, corps)` du serveur → (code, en-têtes, octets)."""
    protocol_version = "HTTP/1.1"

    def log_message(self, *a, **k):          # pas de bruit : le journal du Bac à sable a déjà les écritures
        pass

    def _servir(self, methode: str) -> None:
        longueur = int(self.headers.get("Content-Length") or 0)
        corps = self.rfile.read(longueur) if longueur else b""
        parts = urllib.parse.urlsplit(self.path)
        try:
            code, entetes, octets = self.server.repondre(methode, parts.path, urllib.parse.parse_qs(parts.query),
                                                         dict(self.headers), corps)
        except Exception as exc:            # noqa: BLE001 — un faux service ne plante jamais le processus de l'appli
            code, entetes = 500, {}
            octets = json.dumps({"detail": f"faux service : {type(exc).__name__}"}).encode()
        self.send_response(code)
        entetes = {"Content-Type": "application/json", **entetes}
        for k, v in entetes.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(octets)))
        self.end_headers()
        self.wfile.write(octets)

    def do_GET(self):  # noqa: N802
        self._servir("GET")

    def do_POST(self):  # noqa: N802
        self._servir("POST")

    def do_PATCH(self):  # noqa: N802
        self._servir("PATCH")


def _json(code: int, corps=None, entetes: dict | None = None):
    return code, entetes or {}, (json.dumps(corps, ensure_ascii=False).encode() if corps is not None else b"")


class FauxService(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), _Gestionnaire)       # port libre choisi par le système, 127.0.0.1 seulement
        self.appels: list[tuple[str, str]] = []
        self._fil: threading.Thread | None = None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"

    def demarrer(self) -> "FauxService":
        self._fil = threading.Thread(target=self.serve_forever, name=type(self).__name__, daemon=True)
        self._fil.start()
        return self

    def arreter(self) -> None:
        self.shutdown()
        self.server_close()

    def repondre(self, methode, chemin, requete, entetes, corps):
        self.appels.append((methode, chemin))
        return self.servir(methode, chemin, requete, entetes, corps)

    def servir(self, methode, chemin, requete, entetes, corps):          # pragma: no cover — redéfini
        return _json(404, {"detail": "pas trouvé"})


class FauxOllama(FauxService):
    """IA du PC : /api/tags et /api/chat (voir `reponse_ollama`)."""

    def __init__(self):
        super().__init__()
        self.chats: list[dict] = []

    def servir(self, methode, chemin, requete, entetes, corps):
        if methode == "GET" and chemin == "/api/tags":
            return _json(200, {"models": [{"name": MODELE}]})
        if methode == "POST" and chemin == "/api/chat":
            demande = json.loads(corps or b"{}")
            self.chats.append({"model": demande.get("model"), "format": demande.get("format")})
            if demande.get("model") != MODELE:
                return _json(404, {"error": f"model '{demande.get('model')}' not found"})
            contenu = json.dumps(reponse_ollama(demande), ensure_ascii=False)
            return _json(200, {"model": MODELE, "message": {"role": "assistant", "content": contenu}, "done": True})
        return _json(404, {"error": "not found"})


class FauxHA(FauxService):
    """Home Assistant : le webhook de réveil accepte et ne fait rien."""

    def servir(self, methode, chemin, requete, entetes, corps):
        if methode == "POST" and chemin == f"/api/webhook/{IDENTIFIANT_WEBHOOK}":
            return 200, {}, b""
        return _json(404, {"detail": "pas trouvé"})


class FauxPaperless(FauxService):
    """Paperless : un document de démonstration lisible par le jeton de démonstration."""

    def _document(self) -> dict:
        return {"id": DOCUMENT_ID, "title": TITRE_DOCUMENT, "content": TEXTE_DOCUMENT, "tags": [], "document_type": None,
                "owner": 3, "created": "2024-02-01", "added": "2026-12-01T09:00:00", "modified": "2026-12-01T09:00:00",
                "original_file_name": "offre-de-pret-demonstration.pdf", "duplicate_documents": []}

    @staticmethod
    def _page(liste: list) -> dict:
        return {"count": len(liste), "next": None, "previous": None, "results": liste}

    def servir(self, methode, chemin, requete, entetes, corps):
        if entetes.get("Authorization") != f"Token {JETON_DEMO}":
            return _json(401, {"detail": "Jeton non valide."})
        tetes = {"X-Version": "3.5.1", "X-Api-Version": "10"}
        if chemin == "/api/documents/" and methode == "GET":
            liste = [self._document()]
            titre = (requete.get("title__icontains") or [""])[0].lower()
            if titre and titre not in TITRE_DOCUMENT.lower():
                liste = []
            if requete.get("tags__id__all"):
                liste = []
            return _json(200, self._page(liste), tetes)
        if chemin == "/api/documents/post_document/" and methode == "POST":
            return _json(200, "tache-de-demonstration", tetes)            # accepté, rien n'est rangé
        m = re.fullmatch(r"/api/documents/(\d+)/(download/)?", chemin)
        if m:
            if int(m.group(1)) != DOCUMENT_ID:
                return _json(404, {"detail": "Pas trouvé."}, tetes)
            if m.group(2):
                return 200, {**tetes, "Content-Type": "application/pdf",
                             "Content-Disposition": 'attachment; filename="offre-de-pret-demonstration.pdf"'}, \
                    pdf_document(TITRE_DOCUMENT, TEXTE_DOCUMENT)
            return _json(200, self._document(), tetes)                   # GET et PATCH (rien n'est modifié)
        if chemin in ("/api/tags/", "/api/document_types/"):
            if methode == "POST":
                return _json(201, {"id": 1, **json.loads(corps or b"{}")}, tetes)
            return _json(200, self._page([]), tetes)
        return _json(404, {"detail": "Pas trouvé."}, tetes)


def demarrer_tous() -> dict:
    """Lance les trois faux services (ports libres, 127.0.0.1). Rend {nom: serveur} ; `.url` donne l'adresse."""
    return {"ollama": FauxOllama().demarrer(), "ha": FauxHA().demarrer(), "paperless": FauxPaperless().demarrer()}
