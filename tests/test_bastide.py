"""0.5.0 — Bastide embarquée : catalogue, port, variables, Dockerfile (dépôt privé), lanceur. Sans réseau ; la partie qui
lance vraiment Bastide est dans tests/test_bout_en_bout.py (BAC_ESSAI_APPLIS).
0.6.0 (Bastide 1.3.0) — faux Ollama, faux webhook de réveil de Home Assistant et faux Paperless (lanceurs/bastide_faux.py) :
serveurs HTTP locaux essayés ici avec urllib, comme Bastide les appelle."""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from app.processus import DECALAGE, catalogue
from tests.test_liens import CATALOGUE, gestionnaire

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
sys.path.insert(0, str(RACINE / "lanceurs"))


def test_catalogue_bastide():
    a = catalogue(CATALOGUE)["bastide"]
    assert (a.version, a.port, a.lanceur, a.source) == ("1.11.1", 8122, "demo", "ghcr")
    assert not a.branchee                                  # son jeu d'essai est celui de son dépôt : « encore en démo »
    assert re.fullmatch(r"[0-9a-f]{40}", a.sha) and a.personnes is False and a.sha.startswith("2e51b3b")
    assert a.env == {"BASTIDE_MONTAGE_ATTENDU": "non", "BASTIDE_PREMIERE_INSTALLATION": "oui"}
    assert a.module == "{lanceurs}/bastide.py" and (RACINE / "lanceurs" / "bastide.py").is_file()


def test_commande_de_bastide_passe_par_le_lanceur_d_ici(tmp_path):
    g = gestionnaire(tmp_path)
    commande = g.commande(g.applis["bastide"])
    assert commande[1] == str(g.cfg.lanceurs / "bastide.py") and commande[3] == "9122"


def test_port_de_bastide_libre_et_dans_la_plage():
    applis = catalogue(CATALOGUE)
    ports = [a.port for a in applis.values()]
    assert len(ports) == len(set(ports)) and 8110 <= applis["bastide"].port <= 8122
    locaux = [a.port_local for a in applis.values()]
    assert len(locaux) == len(set(locaux)) and 9104 not in locaux          # ni deux applis, ni le faux annuaire
    assert applis["bastide"].port_local == 8122 + DECALAGE


def test_bastide_environnement_sans_service_ni_vrai_jeton(tmp_path, monkeypatch):
    monkeypatch.setenv("MAISON_JETON", "le-vrai-jeton-de-la-maison")
    g = gestionnaire(tmp_path)
    env = g.environnement(g.applis["bastide"])
    assert env["BASTIDE_MONTAGE_ATTENDU"] == "non" and env["BASTIDE_PREMIERE_INSTALLATION"] == "oui"
    # aucun lien branché : aucune adresse d'appli, de Paperless, de carnet, de Dîme ni de Gmail
    hotes = {k: v for k, v in env.items() if k.endswith("_URL")}
    assert set(hotes) == {"MAISON_ANNEAU_URL"} and hotes["MAISON_ANNEAU_URL"].startswith("http://127.0.0.1:")
    assert not [k for k in env if k.startswith(("BASTIDE_PAPERLESS", "BASTIDE_CARNET", "BASTIDE_DIME", "BASTIDE_GMAIL"))]
    assert "PAPERLESS_URL" not in env and env["MAISON_JETON"] == g.jeton != "le-vrai-jeton-de-la-maison"
    ports = {int(x) for x in env["BAS_PORTS"].split(",")}
    assert ports == {9122, g.port_annuaire}                                 # son port et le faux annuaire seulement
    # 0.6.0 : les faux services (Ollama, Home Assistant, Paperless) sont lancés par le lanceur DANS le processus de Bastide :
    # leurs ports sont ouverts par lui (permis par la garde), aucune adresse n'est posée dans l'environnement
    assert not [k for k in env if k.startswith(("BASTIDE_OLLAMA", "BASTIDE_HA"))]
    assert g.liens.cibles("bastide") == [] and g.liens.cascade("bastide") == []


def test_dockerfile_bastide_depuis_ghcr_sans_git():
    # 0.7.1 : dans l'image, tools/ et le Dockerfile ne sont pas copiés : ce contrôle ne vaut que dans le dépôt (la CI
    # le passe avant de construire). Test resté inaperçu tant que l'image ne se construisait pas (403 de la 0.5.0).
    pytest.importorskip("dockerfile", reason="tools/dockerfile.py absent (dans l'image)")
    import dockerfile
    texte = dockerfile.fabriquer()
    assert (RACINE / "Dockerfile").read_text(encoding="utf-8") == texte
    assert "FROM ghcr.io/baloodusudouest/bastide:1.11.1 AS img-bastide" in texte
    assert "COPY --from=img-bastide /app /applis/bastide/src" in texte
    assert "COPY --from=img-bastide /usr/local/lib/python3.12/site-packages /applis/bastide/site" in texte
    assert "baloodusudouest/bastide.git" not in texte                      # dépôt privé : jamais lu par git sans jeton
    assert "py-bastide" not in texte and "ui-bastide" not in texte
    assert "baloodusudouest/gazette.git#" in texte                         # les autres restent construites depuis git
    assert "EXPOSE 8104 8110-8123" in texte                                # 0.8.0 : Registre sur 8123


# ---------------------------------------------------------------- 0.6.0 : faux services de la lecture (Bastide 1.3.0)

@pytest.fixture
def faux():
    import bastide_faux
    services = bastide_faux.demarrer_tous()
    yield bastide_faux, services
    for x in services.values():
        x.arreter()


def _appel(url, methode="GET", corps=None, entetes=None):
    requete = urllib.request.Request(url, data=corps, method=methode, headers=entetes or {})
    try:
        with urllib.request.urlopen(requete, timeout=5) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def _chat(f, services, texte, schema):
    corps = json.dumps({"model": f.MODELE, "stream": False, "format": schema,
                        "messages": [{"role": "system", "content": "consigne"}, {"role": "user", "content": texte}]}).encode()
    code, _, octets = _appel(services["ollama"].url + "/api/chat", "POST", corps)
    assert code == 200
    return json.loads(json.loads(octets)["message"]["content"])


SCHEMA_PRETS = {"type": "object", "required": ["prets"], "properties": {"prets": {"type": "array", "items": {
    "type": "object", "properties": {c: {"type": "string"} for c in
                                     ("capital", "taux", "duree_mois", "date_debut", "assurance_mensuelle",
                                      "date_deblocage", "mensualite")}}}}}


def test_les_faux_services_n_ecoutent_qu_en_local(faux):
    f, services = faux
    for x in services.values():
        assert x.server_address[0] == "127.0.0.1" and x.url.startswith("http://127.0.0.1:")
    assert len({x.server_address[1] for x in services.values()}) == 3


def test_faux_ollama_tags_et_modele_inconnu(faux):
    f, services = faux
    code, _, octets = _appel(services["ollama"].url + "/api/tags")
    assert code == 200 and [m["name"] for m in json.loads(octets)["models"]] == ["qwen2.5:7b"]
    corps = json.dumps({"model": "autre:1b", "messages": []}).encode()
    assert _appel(services["ollama"].url + "/api/chat", "POST", corps)[0] == 404


def test_faux_ollama_repond_selon_le_texte_recu_et_n_invente_rien(faux):
    f, services = faux
    r = _chat(f, services, f.TEXTE_DOCUMENT, SCHEMA_PRETS)
    assert len(r["prets"]) == 1 and r["prets"][0]["taux"] == "1,85 %" and r["prets"][0]["capital"] == "150 000,00 €"
    for valeur in r["prets"][0].values():                      # chaque valeur rendue est dans le texte (garde de Bastide)
        assert valeur == "" or valeur in f.TEXTE_DOCUMENT
    assert r["prets"][0]["date_deblocage"] == ""               # absente du document : chaîne vide
    # un autre texte : aucune valeur (jamais d'invention), mais un objet conforme au schéma
    assert _chat(f, services, "Un autre document, sans rapport avec la démonstration.", SCHEMA_PRETS) == {"prets": []}
    simple = {"type": "object", "properties": {"annee": {"type": "string"}, "interets": {"type": "string"}}}
    assert _chat(f, services, "Autre texte.", simple) == {"annee": "", "interets": ""}


def test_faux_webhook_de_reveil_accepte_et_ne_fait_rien(faux):
    f, services = faux
    ha = services["ha"]
    assert _appel(f"{ha.url}/api/webhook/{f.IDENTIFIANT_WEBHOOK}", "POST", b"")[0] == 200
    assert _appel(f"{ha.url}/api/webhook/inconnu", "POST", b"")[0] == 404
    assert ha.appels == [("POST", f"/api/webhook/{f.IDENTIFIANT_WEBHOOK}"), ("POST", "/api/webhook/inconnu")]
    assert services["ollama"].appels == []                     # le faux réveil ne touche à rien d'autre


def test_faux_paperless_document_de_demonstration_lisible(faux):
    f, services = faux
    base = services["paperless"].url
    ok = {"Authorization": f"Token {f.JETON_DEMO}", "Accept": "application/json; version=10"}
    assert _appel(base + "/api/documents/1/")[0] == 401                                     # sans jeton
    assert _appel(base + "/api/documents/1/", entetes={"Authorization": "Token autre"})[0] == 401
    code, tetes, octets = _appel(base + "/api/documents/1/", entetes=ok)
    doc = json.loads(octets)
    assert code == 200 and doc["content"] == f.TEXTE_DOCUMENT and tetes["X-Version"] == "3.5.1"
    assert _appel(base + "/api/documents/2/", entetes=ok)[0] == 404
    assert json.loads(_appel(base + "/api/documents/?page_size=1&fields=id", entetes=ok)[2])["count"] == 1
    code, tetes, pdf = _appel(base + "/api/documents/1/download/?original=true", entetes=ok)
    assert code == 200 and pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF") and tetes["Content-Type"] == "application/pdf"
    assert json.loads(_appel(base + "/api/tags/", entetes=ok)[2])["count"] == 0


def test_document_de_demonstration_entierement_invente():
    import bastide_faux as f
    texte = f.TEXTE_DOCUMENT
    assert "inventé" in texte and "00000" in texte
    # aucune adresse IP, aucun courriel, aucun numéro de téléphone, aucun IBAN
    assert not re.search(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|@|\bFR\d{2}\b|\b0[1-9](?:[ .]?\d{2}){4}\b", texte)
    for valeur in f.VALEURS_DOCUMENT.values():
        assert valeur == "" or valeur in texte
