"""Lanceur de Registre dans le Bac à sable (0.8.0, « la maison branchée »).

Usage : python lanceurs/registre.py <dossier> <port>   (lancé dans le code source de Registre)

Registre est le seul maître des séjours de la maison d'hôtes : il annonce chaque séjour (un lit : chambre, dates,
invités, état) à la Gazette, à Sillage et à carnet (PUT /registre/sejours/{id}, jeton commun). Dans le Bac à sable :
- **Gazette et carnet** simulés reçoivent les annonces (liens branchés : REGISTRE_GAZETTE_URL, REGISTRE_CARNET_URL,
  vers 127.0.0.1, jeton commun simulé MAISON_JETON) ; carnet simulé donne aussi les personnes de « Nouveau séjour » ;
- **Sillage** est encore en démo : lien coupé, ses annonces restent dans un faux abonné (rien n'est envoyé) ;
- **Home Assistant** est le faux des tests de Registre (calendriers des chambres, jetons de la carte d'accès) : rien
  ne part, la garde coupe le réseau de toute façon ;
- **chambres** inventées (bleue, verte, jaune) ;
- **séjours** : au premier démarrage, avec les personnes **inventées** du scénario (jamais une copie de vraie fiche),
  par leur nom : deux dans la chambre bleue (en cours), un dans la verte (dans 5 jours), un dans la jaune (dans
  15 jours). Sans personne inventée : aucun séjour. La liste de « Nouveau séjour » (lue dans carnet simulé) est
  filtrée de même : seules les personnes inventées du scénario y paraissent.
- variable de lien absente : le lanceur s'arrête (jamais de repli sur l'annuaire de la vraie maison).
"""
from __future__ import annotations

import json
import os
import sys
from datetime import timedelta
from pathlib import Path

import uvicorn

sys.path.insert(0, os.getcwd())

from app import dates, maison, main  # noqa: E402  (le code de Registre, répertoire courant)
from app.abonnes import AbonneAppli  # noqa: E402
from app.carnet import Carnet  # noqa: E402
from app.config import Config  # noqa: E402
from tests.faux_abonne import FauxAbonne  # noqa: E402
from tests.faux_ha import FauxHA  # noqa: E402

ORIGINES_PERMISES = ("inventee", "piege")
CHAMBRES = [
    {"cle": "bleue", "nom": "Chambre bleue", "lits": 2, "calendrier": "calendar.chambre_bleue", "tableau": "h/bleue"},
    {"cle": "verte", "nom": "Chambre verte", "lits": 2, "calendrier": "calendar.chambre_verte", "tableau": "h/verte"},
    {"cle": "jaune", "nom": "Chambre jaune", "lits": 1, "calendrier": "calendar.chambre_jaune", "tableau": "h/jaune"},
]
# (chambre, arrivée, départ) en jours depuis aujourd'hui
PLAN = [("bleue", -1, 2), ("bleue", -1, 2), ("verte", 5, 8), ("jaune", 15, 18)]


def lien(variable: str) -> str:
    """Une variable de lien manquante fait échouer le lanceur, sans repli sur l'adresse de la vraie maison."""
    valeur = os.environ.get(variable, "").strip().rstrip("/")
    if not valeur.startswith("http://127.0.0.1:"):
        raise SystemExit(f"Bac à sable : {variable} manque ou ne vise pas 127.0.0.1 : Registre ne démarre pas.")
    return valeur


def _nom(p: dict) -> str:
    return " ".join(x for x in (p.get("prenom", ""), p.get("nom", "")) if x).strip()


def inventees(scenario: dict | None) -> list[dict]:
    """Les personnes inventées (et pièges) du scénario qui ont un nom. Copies de vraies fiches : jamais."""
    return [p for p in (scenario or {}).get("personnes_detail") or []
            if p.get("origine") in ORIGINES_PERMISES and _nom(p)]


def sejours_prevus(scenario: dict | None) -> list[tuple[str, int, int, str]]:
    """(chambre, arrivée, départ, nom) des séjours à créer, d'après le scénario."""
    gens = inventees(scenario)
    return [(ch, a, d, _nom(p)) for (ch, a, d), p in zip(PLAN, gens)]


class CarnetFiltre(Carnet):
    """Le client carnet de Registre, dont la liste de « Nouveau séjour » ne garde que les personnes inventées."""

    def __init__(self, permis: set[str], *args, **kw):
        super().__init__(*args, **kw)
        self.permis = permis

    def personnes(self) -> list[dict]:
        return [p for p in super().personnes() if (p.get("nom") or "").strip().casefold() in self.permis]


def preparer(dossier: Path, scenario: dict | None) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "chambres.json").write_text(json.dumps(CHAMBRES, ensure_ascii=False), encoding="utf-8")
    carnet_url, gazette_url = lien("REGISTRE_CARNET_URL"), lien("REGISTRE_GAZETTE_URL")
    cfg = Config(password=os.environ["BAS_MOT_DE_PASSE"], data=dossier,
                 static=Path(main.__file__).parent / "static", code_hote="code-bac-a-sable",
                 nom_hote="Hôte du Bac à sable", nom_maitre="Maître du Bac à sable", carnet_url=carnet_url,
                 gazette_url=gazette_url, lien_invite_base="http://ha.bac-a-sable",
                 wifi_ssid="Wifi-bac-a-sable", wifi_mdp="mot de passe inventé")
    jeton = maison.jeton_a_envoyer
    permis = {_nom(p).casefold() for p in inventees(scenario)}
    sillage = FauxAbonne("sillage", relie=False)            # Sillage encore en démo : lien coupé
    applis = [AbonneAppli("gazette", "Gazette", lambda: gazette_url, jeton),
              sillage,
              AbonneAppli("carnet", "carnet", lambda: carnet_url, jeton)]
    main.ETAT.clear()
    main.assembler(cfg, ha=FauxHA(), abonnes_applis=applis,
                   carnet=CarnetFiltre(permis, lambda: carnet_url, jeton))
    reg = main.ETAT["registre"]
    if reg.liste():
        return
    a = dates.aujourdhui()
    for chambre, arrivee, depart, nom in sejours_prevus(scenario):
        s = reg.creer(chambre, (a + timedelta(days=arrivee)).isoformat(), (a + timedelta(days=depart)).isoformat(),
                      [{"nom": nom}], "maitre")
        if arrivee <= 0:
            reg.noter_arrivee(s["id"], "carte_ha")
    main.ETAT["reglages"].changer({"maison": "La maison du Bac à sable"})


if __name__ == "__main__":
    dossier, port = Path(sys.argv[1]), int(sys.argv[2])
    chemin = Path(os.environ.get("BAS_SCENARIO", ""))
    scenario = json.loads(chemin.read_text(encoding="utf-8")) if chemin.is_file() else None
    preparer(dossier, scenario)
    uvicorn.run(main.app, host="127.0.0.1", port=port, log_level="warning")
