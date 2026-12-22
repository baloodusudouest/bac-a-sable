"""Lanceur de carnet dans le Bac à sable.

Usage : python lanceurs/carnet.py <dossier> <port>   (lancé dans le code source de carnet)

Avec un scénario (BAS_SCENARIO) : les personnes du scénario deviennent les fiches du faux iCloud (nom, téléphone,
courriel, naissance, liens de famille en « personnes liées » comme sur l'iPhone) ; la moitié environ a son double
dans le faux Immich, écrit un peu autrement (majuscules, accents), pour que carnet propose des liens à vérifier.
Sans scénario (0.4.0, « plus de données de démo ») : carnet simulé démarre sans aucune fiche.

0.4.0 : le jeton commun simulé (MAISON_JETON, tiré par le Bac à sable) ouvre les portes des autres applis simulées
branchées : Douze points lit /douze-points/personnes et envoie ses soirées sur /evenements/…, la Gazette lit
/gazette/personnes et écrit ses parutions. Les fiches portent l'identifiant « BAS-<id de la personne du Bac à sable> »
(le carnet_id que voient les autres applis). Sillage, Millésime et le kit sont encore en démo : leurs liens avec
carnet restent coupés (Sillage n'est pas lu, Millésime et Immich restent les faux des tests).

0.8.0 (carnet 3.9 et plus, ouverture de Douze points 1.21) : chaque personne inventée qui a une ville reçoit une adresse
inventée (« <n> rue du Bac-à-Sable », sa ville) ; un **faux Nominatim** (aucun réseau) place la ville sur son centre et la
rue à moins de 2 km, toujours au même endroit pour la même adresse ; une fiche « Chez nous » (sans prénom, adresse
inventée à Dijon) est choisie dans Réglages › Ma fiche. Les lieux sont calculés au démarrage : Douze points simulé reçoit
un point par invité et le point de chez nous (zooms et film de l'ouverture). Les copies de vraies fiches n'ont pas
d'adresse (le Bac à sable n'en copie aucune) : aucun lieu.

0.13.0 (carnet 3.27 et plus, fiches « Foyer ») : si le scénario compte un couple (lien « conjoint »), une fiche
« Prénom & Prénom NOM » avec le fixe de la maison (numéro de fiction) est ajoutée au faux iCloud, marquée comme foyer et
reliée aux deux personnes. Un foyer n'est pas une personne : les autres applis simulées ne le voient pas.

Tout passe par les faux services des tests de carnet (MockTransport) : rien ne sort.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys
import threading
from pathlib import Path

import uvicorn

sys.path.insert(0, os.getcwd())

from app import coffre, icloud, liaisons, main  # noqa: E402  (le code de carnet, répertoire courant)
try:                                               # carnet 3.9 et plus : lieux des fiches
    from app import lieux  # noqa: E402
except ImportError:                                # pragma: no cover — carnet plus ancien
    lieux = None
try:                                               # carnet 3.27 et plus : fiches « Foyer »
    from app import foyers  # noqa: E402
except ImportError:                                # pragma: no cover — carnet plus ancien
    foyers = None
from app.carnet import Carnet  # noqa: E402
from tests.faux_icloud import FauxICloud  # noqa: E402
from tests.faux_services import FauxGramps, FauxImmich  # noqa: E402     # carnet 3.23 : l'arbre est Racines (Gramps), lu seulement
from tests.interface import serveur as demo  # noqa: E402
from tests.test_carnet import _config, carte_simple  # noqa: E402

ETIQUETTES = {"frere": "_$!<Brother>!$_", "soeur": "_$!<Sister>!$_", "conjoint": "_$!<Spouse>!$_",
              "parent": "_$!<Parent>!$_", "enfant": "_$!<Child>!$_", "ami": "_$!<Friend>!$_"}


# 0.8.0 : centres approximatifs des villes du générateur de personnes (app/personnes.py, VILLES) ; une ville absente
# d'ici est placée en France par son nom (toujours au même endroit)
CENTRES = {"annecy": (45.899, 6.129), "auch": (43.646, 0.586), "bordeaux": (44.838, -0.579), "brest": (48.390, -4.486),
           "lyon": (45.764, 4.836), "dijon": (47.322, 5.041), "montauban": (44.018, 1.355), "nantes": (47.218, -1.554),
           "colmar": (48.079, 7.358), "paris": (48.857, 2.352), "pau": (43.296, -0.371), "perigueux": (45.184, 0.722),
           "rennes": (48.117, -1.678), "toulouse": (43.605, 1.444), "saint-malo": (48.649, -2.026),
           "bruxelles": (50.850, 4.352), "geneve": (46.204, 6.143), "montreal": (45.502, -73.567)}
HOTE = "BAS-HOTE"
HOTE_ADRESSE = ("3 rue du Bac-à-Sable", "Dijon")
FOYER = "BAS-FOYER"
FOYER_TELEPHONE = "+33 5 36 49 00 01"      # 0.13.0 : tranche réservée par l'ARCEP à la fiction


def _plat(texte: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", texte or "")
    return "".join(ch for ch in t if not unicodedata.combining(ch)).casefold().strip()


def _hasard(texte: str) -> random.Random:
    return random.Random(int(hashlib.sha256(texte.encode("utf-8")).hexdigest()[:12], 16))


def faux_nominatim(params: dict) -> list:
    """Le faux Nominatim du Bac à sable (aucun réseau) : la ville sur son centre (place_rank 16), une rue à moins
    de 2 km du centre (place_rank 30), toujours au même endroit pour la même adresse."""
    ville = _plat(params.get("city", ""))
    if not ville:
        return []
    if ville in CENTRES:
        lat, lon = CENTRES[ville]
    else:
        r = _hasard(ville)
        lat, lon = 43.5 + r.random() * 5.5, -1.0 + r.random() * 7.0
    rue = params.get("street", "")
    if not rue:
        return [{"lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "place_rank": 16}]
    r = _hasard(f"{ville}|{_plat(rue)}")
    d, a = 300 + r.random() * 1700, r.random() * 2 * math.pi
    lat2 = lat + d * math.cos(a) / 111_000
    lon2 = lon + d * math.sin(a) / (111_000 * math.cos(math.radians(lat)))
    return [{"lat": f"{lat2:.6f}", "lon": f"{lon2:.6f}", "place_rank": 30}]


def _rue(p: dict) -> str:
    """0.8.0 : une adresse inventée, stable pour une personne donnée."""
    return f"{_hasard(str(p.get('id'))).randint(1, 60)} rue du Bac-à-Sable"


def _nom(p: dict) -> str:
    return " ".join(x for x in (p.get("prenom", ""), p.get("nom", "")) if x).strip() or "Sans nom"


def _bday(naissance: str) -> str:
    if not naissance:
        return ""
    if naissance.startswith("--"):
        return f"BDAY;X-APPLE-OMIT-YEAR=1604:1604-{naissance[2:]}\r\n"
    if len(naissance) == 4:
        return ""            # année seule : l'iPhone ne sait pas l'écrire, elle n'entre pas dans la fiche
    return f"BDAY:{naissance}\r\n"


def couple(personnes: list[dict]) -> tuple[dict, dict] | None:
    """0.13.0 : le premier couple (lien « conjoint ») du scénario, ou None."""
    par_id = {p["id"]: p for p in personnes}
    for p in personnes:
        for lien in p.get("liens") or []:
            autre = par_id.get(lien.get("vers"))
            if autre and autre is not p and lien.get("relation") == "conjoint" and p.get("prenom") and autre.get("prenom"):
                return p, autre
    return None


def _nom_du_foyer(a: dict, b: dict) -> str:
    if a.get("nom") == b.get("nom"):
        return f"{a['prenom']} & {b['prenom']} {a.get('nom', '')}".strip()
    return f"{_nom(a)} & {_nom(b)}"


def fiches(personnes: list[dict]) -> str:
    par_id = {p["id"]: p for p in personnes}
    vcf = ""
    for p in personnes:
        extra = ""
        if p.get("telephone"):
            extra += f"TEL;type=CELL:{p['telephone']}\r\n"
        if p.get("courriel"):
            extra += f"EMAIL;type=HOME:{p['courriel']}\r\n"
        extra += _bday(p.get("naissance", ""))
        if p.get("ville"):
            extra += f"ADR;type=HOME:;;{_rue(p)};{p['ville']};;;France\r\n"
        for i, lien in enumerate(p.get("liens") or [], start=1):
            autre = par_id.get(lien.get("vers"))
            if autre and lien.get("relation") in ETIQUETTES:
                extra += (f"item{i}.X-ABRELATEDNAMES:{_nom(autre)}\r\n"
                          f"item{i}.X-ABLabel:{ETIQUETTES[lien['relation']]}\r\n")
        if p.get("note"):
            extra += f"NOTE:Bac à sable — {p['note']}\r\n"
        vcf += carte_simple(f"BAS-{p['id']:05d}", _nom(p), extra)
    # 0.13.0 : la fiche du foyer (le fixe de la maison), seulement si carnet sait la marquer
    duo = couple(personnes) if foyers is not None else None
    if duo:
        vcf += carte_simple(FOYER, _nom_du_foyer(*duo), f"TEL;type=HOME:{FOYER_TELEPHONE}\r\n"
                            "NOTE:Bac à sable — fiche « Foyer »\r\n")
    # 0.8.0 : « Chez nous » (sans prénom : jamais un invité), la fiche de Réglages › Ma fiche
    rue, ville = HOTE_ADRESSE
    vcf += (f"BEGIN:VCARD\r\nVERSION:3.0\r\nN:Chez nous;;;;\r\nFN:Chez nous\r\n"
            f"ADR;type=HOME:;;{rue};{ville};;;France\r\nNOTE:Bac à sable — fiche « Ma fiche »\r\n"
            f"UID:{HOTE}\r\nEND:VCARD\r\n")
    return vcf


def doubles_immich(personnes: list[dict], graine: int = 7) -> list[dict]:
    """Un double dans Immich pour une personne sur deux, écrit comme Immich l'aurait appris (« Prénom NOM »)."""
    rng = random.Random(graine)
    res = []
    for p in personnes:
        if rng.random() < 0.5 or not p.get("prenom"):
            continue
        nom = f"{p['prenom']} {p.get('nom', '').upper()}".strip() if rng.random() < 0.5 else _nom(p)
        naissance = p.get("naissance", "")
        res.append({"id": f"im-bas-{p['id']}", "name": nom, "isHidden": False,
                    "birthDate": naissance if len(naissance) == 10 else None})
    return res


def marquer_foyer(c: Carnet, personnes: list[dict]) -> None:
    """0.13.0 : la fiche BAS-FOYER devient un foyer relié au couple (une seule fois : la base est gardée)."""
    duo = couple(personnes) if foyers is not None else None
    if not duo:
        return
    foyers.marquer(c, FOYER)
    for p in duo:
        uid = f"BAS-{p['id']:05d}"
        if uid not in foyers.carte(c).get(FOYER, []):
            foyers.ajouter(c, FOYER, uid)


def preparer(dossier: Path, scenario: dict) -> Carnet:
    personnes = scenario.get("personnes_detail") or []
    ic = FauxICloud(fiches(personnes))
    immich = FauxImmich()
    immich.personnes = doubles_immich(personnes)
    immich.photos = {x["id"]: [f"{x['id']}-a", f"{x['id']}-b"] for x in immich.personnes}
    services = {"icloud": ic, "immich": immich, "arbre": FauxGramps(),
                "synology": FauxICloud("", utilisateur="carnet", mot_de_passe="syno")}
    plus = {"ma_fiche": HOTE} if lieux is not None else {}
    cfg = _config(dossier, password=os.environ["BAS_MOT_DE_PASSE"], static=Path(main.__file__).parent / "static",
                  millesime_jeton="demo", **plus)
    c = Carnet(cfg, {k: v.transport() for k, v in services.items()} | {"millesime": demo.faux_millesime()})
    with c.ecriture():
        icloud.relire(c, "Bac à sable")
    marquer_foyer(c, personnes)
    liaisons.donnees(c)
    if lieux is not None:                           # 0.8.0 : Ma fiche et lieux, par le faux Nominatim
        fichier = getattr(c, "reglages_fichier", None)
        if fichier is not None and fichier.tout().get("ma_fiche") != HOTE:
            from app import reglages
            fichier.changer({"ma_fiche": HOTE})
            reglages._appliquer(c)
        lieux.calculer(c, appeler=faux_nominatim, attendre=lambda s: None)
    c.transports["logos"] = demo.faux_logos()
    main.LIRE_ANNEAU = demo.faux_anneau()
    return c


if __name__ == "__main__":
    dossier, port = Path(sys.argv[1]), int(sys.argv[2])
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = Path(os.environ.get("BAS_SCENARIO", ""))
    scenario = json.loads(chemin.read_text(encoding="utf-8")) if chemin.is_file() else None
    carnet = preparer(dossier, scenario or {"personnes_detail": []})
    # 0.4.0 : Sillage est encore en démo (lien coupé) : carnet ne le lit pas
    coffre.LIRE_SILLAGE = lambda c, immich_id: None
    main.ETAT["carnet"] = carnet
    threading.excepthook = lambda a: None
    uvicorn.run(main.app, host="127.0.0.1", port=port, log_level="warning")
