"""0.5.0 — Bastide embarquée : catalogue, port, variables, Dockerfile (dépôt privé), lanceur. Sans réseau ; la partie qui
lance vraiment Bastide est dans tests/test_bout_en_bout.py (BAC_ESSAI_APPLIS)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

from app.processus import DECALAGE, catalogue
from tests.test_liens import CATALOGUE, gestionnaire

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))


def test_catalogue_bastide():
    a = catalogue(CATALOGUE)["bastide"]
    assert (a.version, a.port, a.lanceur, a.source) == ("1.0.0", 8122, "demo", "ghcr")
    assert not a.branchee                                  # son jeu d'essai est celui de son dépôt : « encore en démo »
    assert re.fullmatch(r"[0-9a-f]{40}", a.sha) and a.personnes is False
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
    assert g.liens.cibles("bastide") == [] and g.liens.cascade("bastide") == []


def test_dockerfile_bastide_depuis_ghcr_sans_git():
    import dockerfile
    texte = dockerfile.fabriquer()
    assert (RACINE / "Dockerfile").read_text(encoding="utf-8") == texte
    assert "FROM ghcr.io/baloodusudouest/bastide:1.0.0 AS img-bastide" in texte
    assert "COPY --from=img-bastide /app /applis/bastide/src" in texte
    assert "COPY --from=img-bastide /usr/local/lib/python3.12/site-packages /applis/bastide/site" in texte
    assert "baloodusudouest/bastide.git" not in texte                      # dépôt privé : jamais lu par git sans jeton
    assert "py-bastide" not in texte and "ui-bastide" not in texte
    assert "baloodusudouest/gazette.git#" in texte                         # les autres restent construites depuis git
    assert "EXPOSE 8104 8110-8122" in texte
