"""Bout en bout : de vraies applis lancées dans des processus, derrière le relais.

Demande BAC_ESSAI_APPLIS (dossier <appli>/src et <appli>/site, comme /applis dans l'image) ; sautés sinon.
La CI les lance dans l'image construite (voir .github/workflows/tests.yml).
"""
from __future__ import annotations

import asyncio
import os

import httpx
import pytest

from app import main

pytestmark = pytest.mark.skipif(not os.environ.get("BAC_ESSAI_APPLIS"), reason="applis embarquées absentes")
ANNUAIRE = True       # 0.4.0 : le faux annuaire de l'Anneau écoute (conftest)


def installee(ident: str) -> bool:
    return os.path.isdir(os.path.join(os.environ.get("BAC_ESSAI_APPLIS", ""), ident, "src"))


async def par_le_relais(ident: str, methode: str, chemin: str, cookies: dict | None = None, **kw) -> httpx.Response:
    relais = main.ETAT["relais"][ident]
    transport = httpx.ASGITransport(app=relais)
    async with httpx.AsyncClient(transport=transport, base_url=f"http://192.0.2.50:{relais.appli.port}",
                                 cookies=cookies or {}) as c:
        return await c.request(methode, chemin, **kw)


def cookies_du_bac(client) -> dict:
    return {k: v for k, v in client.cookies.items()}


@pytest.mark.skipif(not installee("douze-points"), reason="Douze points absent")
def test_soiree_douze_points_complete(client):
    ids = client.post("/api/personnes/inventer", json={"nombre": 5, "graine": 9}).json()["ajoutees"]
    client.post("/api/personnes/pieges")
    sid = client.post("/api/scenarios", json={"nom": "Soirée", "applis": ["douze-points"], "personnes": ids,
                                              "reglages": {"douze-points": {"telephones": 4, "chansons": 6}}}).json()["id"]
    r = client.post(f"/api/scenarios/{sid}/jouer", json={"appli": "douze-points"})
    assert r.status_code == 200, r.text
    soiree = r.json()["soiree"]
    assert len(soiree["telephones"]) == 4 and len(soiree["libres"]) == 1 and soiree["chansons"] == 6
    client.post("/api/douze/jouer", json={"avance_rapide": True})
    for _ in range(100):
        etat = client.get("/api/douze").json()
        if not etat["en_cours"]:
            break
        asyncio.run(asyncio.sleep(0.1))
    assert [t["etat"] for t in etat["telephones"]] == ["envoyé"] * 4, etat
    assert all(t["notees"] == 6 and t["jeton"] for t in etat["telephones"])
    assert etat["lien_invites"].endswith("/invite/" + etat["jeton_invite"])
    assert client.get("/api/douze/qr.svg").headers["content-type"].startswith("image/svg")

    # la régie (hôte) voit 4 envois sur 5 ; le 5e prénom attend un vrai iPhone
    detail = asyncio.run(par_le_relais("douze-points", "GET", f"/api/soirees/{soiree['soiree_id']}",
                                       cookies=cookies_du_bac(client))).json()
    assert sorted(p["etat"] for p in detail["participants"]) == ["attendu"] + ["envoye"] * 4
    # un vrai téléphone, sans connexion au Bac à sable, passe par la porte invité
    porte = asyncio.run(par_le_relais("douze-points", "GET", f"/invite/{etat['jeton_invite']}/api/etat"))
    assert porte.status_code == 200 and porte.json()["etat"] == "ouverte"
    # 0.1.3 : Douze points a son faux Immich, l'icône 📷 et « Immortaliser » paraissent sur les téléphones
    assert porte.json()["photos"]["actives"] is True
    client.post("/api/applis/douze-points/arreter")


@pytest.mark.skipif(not installee("douze-points"), reason="Douze points absent")
def test_douze_points_120_arrivees_faux_home_assistant_et_ecran_tele(client):
    """0.7.0 (Douze points 1.20.0) : les téléphones simulés passent par « Qui es-tu ? » (cartes du sachet et album
    Panini), « soirée démarrée » et les scènes du dévoilement arrivent au faux Home Assistant et se lisent au journal,
    et la page de la soirée donne l'écran télé et la télécommande. Rien ne sort (aucune sortie refusée vers HA)."""
    ids = client.post("/api/personnes/inventer", json={"nombre": 4, "graine": 12}).json()["ajoutees"]
    sid = client.post("/api/scenarios", json={"nom": "Télé", "applis": ["douze-points"], "personnes": ids,
                                              "reglages": {"douze-points": {"telephones": 3, "chansons": 5}}}).json()["id"]
    r = client.post(f"/api/scenarios/{sid}/jouer", json={"appli": "douze-points"})
    assert r.status_code == 200, r.text
    soiree = r.json()["soiree"]
    client.post("/api/douze/jouer", json={"avance_rapide": True})
    for _ in range(150):
        etat = client.get("/api/douze").json()
        if not etat["en_cours"]:
            break
        asyncio.run(asyncio.sleep(0.1))
    assert [t["etat"] for t in etat["telephones"]] == ["envoyé"] * 3, etat
    # « Qui es-tu ? » : la carte de chacun (photo de l'album) est posée
    detail = asyncio.run(par_le_relais("douze-points", "GET", f"/api/soirees/{soiree['soiree_id']}",
                                       cookies=cookies_du_bac(client))).json()
    assert sum(1 for p in detail["participants"] if p.get("arrive")) == 3
    # l'écran télé et la télécommande
    assert etat["lien_tele"].endswith("/#/tele")
    assert etat["lien_telecommande"].endswith(f"/#/soiree/{soiree['soiree_id']}")
    assert client.get("/api/douze/qr-telecommande.svg").headers["content-type"].startswith("image/svg")
    tele = asyncio.run(par_le_relais("douze-points", "GET", "/api/tele", cookies=cookies_du_bac(client)))
    assert tele.status_code == 200 and tele.json()["ecran"] == "veille"
    # dévoilement et clôture : les scènes partent au faux Home Assistant
    assert client.post("/api/douze/cloturer").status_code == 200
    for _ in range(50):
        lignes = client.get("/api/tentatives", params={"sorte": "ecriture"}).json()["lignes"]
        ha = [x["action"] for x in lignes if x.get("service") == "home-assistant.bac-a-sable"]
        if any("scène" in a for a in ha) and any("lampes prêtes" in a for a in ha):
            break
        asyncio.run(asyncio.sleep(0.2))
    print("faux Home Assistant :", ha)
    assert any("soirée démarrée" in a for a in ha), ha
    assert any("scène" in a for a in ha), ha
    assert any("lampes prêtes" in a for a in ha), ha          # 0.16.0 : la mise en place reçoit sa réponse
    refus = client.get("/api/tentatives", params={"sorte": "sortie_refusee"}).json()["lignes"]
    assert not [x for x in refus if x["appli"] == "douze-points"], refus
    client.post("/api/applis/douze-points/arreter")


@pytest.mark.skipif(not (installee("douze-points") and installee("carnet")), reason="Douze points ou carnet absent")
def test_douze_points_122_ouverture_avec_lieux_inventes(client):
    """0.8.0 (Douze points 1.21-1.22, carnet 3.9+) : carnet simulé place chaque invité inventé par le faux Nominatim
    (adresse inventée, jamais le réseau) et donne « Chez nous » (Réglages › Ma fiche) : l'ouverture de la soirée
    simulée a ses lieux, ses groupes et son point d'arrivée ; pas encore de film."""
    ids = client.post("/api/personnes/inventer", json={"nombre": 5, "graine": 21}).json()["ajoutees"]
    sid = client.post("/api/scenarios", json={"nom": "Ouverture", "applis": ["douze-points"], "personnes": ids,
                                              "reglages": {"douze-points": {"telephones": 2, "chansons": 5}}}).json()["id"]
    r = client.post(f"/api/scenarios/{sid}/jouer", json={"appli": "douze-points"})
    assert r.status_code == 200, r.text
    soiree = r.json()["soiree"]
    o = asyncio.run(par_le_relais("douze-points", "GET", f"/api/soirees/{soiree['soiree_id']}/ouverture",
                                  cookies=cookies_du_bac(client)))
    assert o.status_code == 200, o.text
    d = o.json()
    assert d["chez_moi"] and d["chez_moi"]["precision"] == "maison"
    assert abs(d["chez_moi"]["lat"] - 47.32) < 0.05 and abs(d["chez_moi"]["lon"] - 5.04) < 0.05     # Dijon inventé
    assert d["groupes"], d                                    # les invités inventés ont leur lieu
    assert all(g["lieu"]["precision"] == "maison" for g in d["groupes"])
    assert len(d["empreinte"]) == 20 and d["film"]["present"] is False
    assert "Chez nous" not in [g["prenom"] for g in d["invites"]]     # Ma fiche n'est jamais un invité
    refus = client.get("/api/tentatives", params={"sorte": "sortie_refusee"}).json()["lignes"]
    assert not [x for x in refus if x["appli"] in ("carnet", "douze-points")], refus
    client.post("/api/applis/douze-points/arreter")


@pytest.mark.skipif(not installee("douze-points"), reason="Douze points absent")
def test_relais_garde_les_cookies(client):
    client.post("/api/applis/douze-points/demarrer")
    # sans connexion au Bac à sable : refus (sauf porte invité)
    assert asyncio.run(par_le_relais("douze-points", "GET", "/api/soirees")).status_code == 401
    vrais = {**cookies_du_bac(client), "maison_session": "VRAI-COOKIE", "carnet_session": "AUTRE"}
    r = asyncio.run(par_le_relais("douze-points", "GET", "/api/soirees", cookies=vrais))
    assert r.status_code == 200, r.text
    assert "set-cookie" not in r.headers                 # rien n'est posé sur le navigateur
    # la connexion de l'appli simulée est faite par le relais, son cookie reste chez lui
    assert "douze-points_session" in main.ETAT["relais"]["douze-points"].session
    # « Se déconnecter » dans l'appli simulée ne touche pas aux cookies du navigateur
    r = asyncio.run(par_le_relais("douze-points", "POST", "/api/deconnexion", cookies=vrais))
    assert "set-cookie" not in r.headers
    # et la requête suivante se reconnecte seule
    assert asyncio.run(par_le_relais("douze-points", "GET", "/api/soirees", cookies=vrais)).status_code == 200
    # 0.1.5 : depuis une page invité (/invite/…), Douze points ne voit pas l'hôte : pas de boutons Revenir / Suivant
    hote = asyncio.run(par_le_relais("douze-points", "GET", "/api/session", cookies=vrais)).json()
    invite = asyncio.run(par_le_relais("douze-points", "GET", "/api/session", cookies=vrais,
                                       headers={"referer": "http://192.0.2.50:8114/invite/abc"})).json()
    assert hote["connecte"] is True and invite["connecte"] is False
    client.post("/api/applis/douze-points/arreter")


@pytest.mark.skipif(not installee("carnet"), reason="carnet absent")
def test_carnet_avec_les_personnes_du_scenario(client):
    ids = client.post("/api/personnes/inventer", json={"nombre": 12, "graine": 5, "variete": 90}).json()["ajoutees"]
    pieges = client.post("/api/personnes/pieges").json()["ajoutees"]
    sid = client.post("/api/scenarios", json={"nom": "Contacts", "applis": ["carnet"],
                                              "personnes": ids + pieges}).json()["id"]
    r = client.post(f"/api/scenarios/{sid}/jouer", json={"appli": "carnet"})
    assert r.status_code == 200, r.text
    contacts = asyncio.run(par_le_relais("carnet", "GET", "/api/contacts", cookies=cookies_du_bac(client)))
    assert contacts.status_code == 200, contacts.text
    texte = contacts.text.casefold()          # carnet écrit les noms de famille en capitales
    assert "vandenbroucke" in texte and "ågren" in texte
    gens = {p["id"]: p for p in client.get("/api/personnes").json()["personnes"]}
    assert all(gens[i]["nom"].casefold() in texte for i in ids if gens[i]["nom"])
    assert len(contacts.json()) == len(ids) + len(pieges) + 2  # « Chez nous » (Ma fiche) et, 0.13.0, le foyer du couple
    assert any(x["uid"] == "BAS-FOYER" for x in contacts.json())
    page = asyncio.run(par_le_relais("carnet", "GET", "/", cookies=cookies_du_bac(client)))
    # l'interface n'est pas bâtie hors de l'image : on vérifie seulement que la réponse passe le relais
    assert page.status_code in (200, 404)
    # rien n'est sorti : le journal n'a aucune sortie refusée vers un vrai service pendant la lecture
    journal = client.get("/api/tentatives", params={"appli": "carnet"}).json()
    assert all(x["sorte"] != "sortie_refusee" or x["vers"].startswith("127.") for x in journal["lignes"])
    client.post("/api/applis/carnet/vider")
    assert not main.ETAT["gestionnaire"].dossier("carnet").exists()


TOUTES = ["anneau", "carnet", "chambre-noire", "comptoir", "douze-points", "gazette", "kit-urgence",
          "scriptorium", "sillage", "bastide", "registre"]


@pytest.mark.parametrize("ident", TOUTES)
def test_chaque_appli_demarre_et_s_ouvre_par_le_relais(client, ident):
    """Test de fumée de l'image : chaque appli embarquée démarre, et le relais s'y connecte seul."""
    if not installee(ident):
        pytest.skip(f"{ident} absente")
    r = client.post(f"/api/applis/{ident}/demarrer")
    assert r.status_code == 200, r.text
    session = asyncio.run(par_le_relais(ident, "GET", "/api/session", cookies=cookies_du_bac(client)))
    assert session.status_code == 200 and session.json().get("connecte") is True, session.text
    page = asyncio.run(par_le_relais(ident, "GET", "/", cookies=cookies_du_bac(client)))
    if page.status_code == 200 and "text/html" in page.headers.get("content-type", ""):
        assert "bac-a-sable-bandeau" in page.text               # le bandeau
        assert "bac-a-sable-filigrane" in page.text             # le filigrane (0.1.2)
    journal = client.get("/api/tentatives", params={"appli": ident}).json()["lignes"]
    fuites = [x for x in journal if x["sorte"] == "sortie_refusee"]
    client.post(f"/api/applis/{ident}/arreter")
    # une sortie refusée n'est pas une fuite (la garde a tenu), mais on la veut visible dans le rapport
    print(ident, "sorties refusées :", [x.get("vers") for x in fuites])


@pytest.mark.skipif(not installee("bastide"), reason="Bastide absente")
def test_bastide_jeu_d_essai_et_services_absents(client):
    """0.5.0 : Bastide démarre avec son jeu d'essai (2 biens inventés), sans carnet, Gmail ni Dîme, et sans qu'aucune
    sortie ne parte. 0.6.0 : Paperless est relié, mais au faux Paperless d'ici (un document inventé)."""
    r = client.post("/api/applis/bastide/demarrer")
    assert r.status_code == 200, r.text
    cookies = cookies_du_bac(client)
    biens = asyncio.run(par_le_relais("bastide", "GET", "/api/biens", cookies=cookies))
    assert biens.status_code == 200, biens.text
    corps = biens.json()
    liste = corps if isinstance(corps, list) else corps.get("biens", corps)
    assert len(liste) == 2
    info = asyncio.run(par_le_relais("bastide", "GET", "/api/reglages/info", cookies=cookies)).json()
    assert info["services"] == {"paperless": True, "carnet": False, "gmail": False, "dime": False}
    assert info["donnees_montees"] is True                      # la marque du volume est posée (première installation)
    sante = asyncio.run(par_le_relais("bastide", "GET", "/health", cookies=cookies)).json()
    assert sante["ok"] is True
    journal = client.get("/api/tentatives", params={"appli": "bastide"}).json()["lignes"]
    assert [x for x in journal if x["sorte"] == "sortie_refusee"] == []
    client.post("/api/applis/bastide/arreter")


@pytest.mark.skipif(not installee("bastide"), reason="Bastide absente")
def test_bastide_lecture_de_demonstration_avec_le_faux_ollama(client):
    """0.6.0 (Bastide 1.3.0) : « Lire » la pièce de démonstration aboutit (statut ok) : le texte vient du faux Paperless, le
    taux est proposé par le faux Ollama (les règles ne le trouvent pas), le réveil passe par le faux webhook ; rien ne sort."""
    assert client.post("/api/applis/bastide/demarrer").status_code == 200
    cookies = cookies_du_bac(client)

    def appel(methode, chemin, **kw):
        return asyncio.run(par_le_relais("bastide", methode, chemin, cookies=cookies, **kw))

    documents = appel("GET", "/api/biens/1/documents")
    assert documents.status_code == 200, documents.text
    pieces = [p for r in documents.json().get("rubriques", []) for p in r.get("pieces", [])] \
        if isinstance(documents.json(), dict) and "rubriques" in documents.json() else None
    piece = next((p for p in (pieces or []) if "démonstration" in p.get("titre", "")), None)
    assert piece is not None, documents.text[:400]
    r = appel("POST", "/api/biens/1/lectures", json={"piece_id": piece["id"], "type": "offre_pret"})
    assert r.status_code == 202, r.text
    lecture_id = r.json()["id"]
    detail = {}
    for _ in range(100):
        detail = appel("GET", f"/api/lectures/{lecture_id}").json()
        if detail["statut"] != "en_cours":
            break
        asyncio.run(asyncio.sleep(0.2))
    assert detail["statut"] == "ok", detail
    assert detail["moteur"] == "regles+ia" and detail["modele"] == "qwen2.5:7b"
    assert detail["resultats"]["ia"]["etat"] == "ok"                       # le faux Ollama a répondu
    lignes = {c["cle"]: c for c in detail["resultats"]["champs"]}
    assert lignes["capital"]["valeur"] == 15000000 and lignes["duree_mois"]["valeur"] == 240
    assert lignes["taux"]["valeur"] == "0.0185" and lignes["taux"]["moteur"] == "ia"   # venu de l'IA, après la garde
    assert lignes["taux"]["pastille"] == "orange"
    # rien ne sort : seules des adresses 127.0.0.1 ont été jointes
    journal = client.get("/api/tentatives", params={"appli": "bastide"}).json()["lignes"]
    assert [x for x in journal if x["sorte"] == "sortie_refusee"] == []
    client.post("/api/applis/bastide/arreter")
