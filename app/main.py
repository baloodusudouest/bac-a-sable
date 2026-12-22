"""Bac à sable : les vraies applis maison, lancées à la demande sur une fausse maison, pour les essayer sans rien
écrire chez les vrais services.

Routes : /health (publique), /api/session, /api/connexion, /api/deconnexion,
/api/applis (état, démarrer, arrêter, vider), /api/personnes (inventer, pièges, copier depuis carnet, épingler,
effacer), /api/scenarios (créer, jouer, effacer), /api/douze (soirée simulée, téléphones), /api/journal,
/api/autotest, /api/reglages, /api/synthese, /api/maison/services (fiches « Connexion », contrat 3),
0.11.0 (charte 0.17.0) : /api/tentatives (ce que les applis simulées ont tenté ; ancienne route /api/journal), /api/journal…
(le Journal commun du socle), /api/etat, /api/changelog, /api/restaurer, /api/maison/a-traiter (contrat 4),
0.4.0 : /api/liens (liens entre applis simulées), /api/maison/remise-a-zero (aperçu et remise à zéro de toute la
maison simulée), /api/douze/cloturer ; /externe/sauvegarde (jeton commun, pour l'Anneau), puis l'interface.
Les applis simulées sont servies par le relais, chacune sur son port (app/relais.py) ; le faux annuaire de l'Anneau
écoute en 127.0.0.1 seulement (app/annuaire.py).
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import platform
import re
import shutil
import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from importlib.metadata import version as version_paquet
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from . import __version__, annuaire, autotest, base, douze, journal as historique, liens, maison, personnes
from .auth import COMMUN, DUREE, Sessions, en_https
from .config import APPLI, Config, charger
from .processus import Gestionnaire, catalogue
from .relais import Relais, servir

ETAT: dict = {}
PUBLIQUES = ("/api/connexion", "/api/session")
journal = logging.getLogger("bac-a-sable")

REGLAGES_DEFAUTS = {
    "douze_tempo": 4.0,          # secondes entre deux notes d'un téléphone simulé
    "douze_telephones": 6,       # téléphones simulés par défaut (les autres prénoms restent aux vrais iPhone)
    "douze_chansons": 12,
}
REGLAGES_VARIABLES: dict[str, str] = {}
# 0.11.0 (charte § 3.9) : le Bac à sable n'a AUCUN réglage d'usage secret. L'adresse de carnet et le jeton commun vivent dans la
# stack (Config), jamais dans reglages.json ni dans une réponse de l'API. La liste est explicite, même vide : un futur réglage
# secret y entrerait, et test_secrets_jamais_dans_l_api le vérifie.
REGLAGES_SECRETS: tuple[str, ...] = ()
# Libellés du Journal et de l'écran Réglages : une seule table (rendue par GET /api/reglages, « noms »)
REGLAGES_LIBELLES: dict = {"douze_tempo": "Secondes entre deux notes d'un téléphone",
                           "douze_telephones": "Téléphones simulés", "douze_chansons": "Chansons"}
# Bornes de l'écran (les mêmes que celles des champs) : refusées par le serveur, avec le champ en cause, avant toute écriture
REGLAGES_BORNES: dict = {"douze_tempo": (0, 120), "douze_telephones": (0, 60), "douze_chansons": (1, 26)}
EXCLUS_SAUVEGARDE: tuple[str, ...] = tuple(k for k in REGLAGES_SECRETS if not maison.est_secret(k))
JOUR = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TACHE_DONNEES = "ecriture-du-dossier"
PERIODE_DONNEES_S = 3600
ID_TUILE_DONNEES = "donnees"
AVANCE_COPIES_JOURS = 5     # une copie de vraie fiche est signalée dans « À traiter » 5 jours avant d'être effacée


def cfg() -> Config:
    return ETAT["cfg"]


def g() -> Gestionnaire:
    return ETAT["gestionnaire"]


def _lire_generation(c: Config) -> int:
    try:
        return int((c.data / "session_generation").read_text().strip())
    except (OSError, ValueError):
        return 0


def _essai_ecriture(dossier: Path) -> str:
    """Écrit un fichier d'essai puis l'efface. « ok » ; « ecriture » : l'écriture est refusée (volume plein, en lecture
    seule, parti) ; « effacement » : l'écriture passe mais le fichier d'essai ne s'efface pas (le dossier reste utilisable)."""
    essai = dossier / ".essai-ecriture"
    try:
        essai.write_text("ok")
    except OSError:
        return "ecriture"
    try:
        essai.unlink()
    except OSError:
        return "effacement"
    return "ok"


def _inscriptible(dossier: Path) -> bool:
    resultat = _essai_ecriture(dossier)
    if resultat == "effacement":
        journal.warning("le dossier de données accepte l'écriture mais pas l'effacement du fichier d'essai")
    return resultat != "ecriture"


def verifier_donnees() -> bool:
    """Essaie d'écrire dans le dossier de données (fichier d'essai créé puis retiré) et garde le résultat dans ETAT.
    Au démarrage, puis toutes les heures (tâche « ecriture-du-dossier »). Un refus devient une tuile « À traiter », ET le
    tour échoue (OSError) : la tâche passe en erreur dans /health. Un fichier d'essai qui ne s'efface pas n'est pas un
    refus d'écriture (avertissement seulement)."""
    c = ETAT.get("cfg")
    if c is None:
        return False
    avant = ETAT.get("donnees_ecriture")
    ok = _inscriptible(c.data)
    ETAT["donnees_ecriture"] = ok
    if avant is not ok and "a_traiter" in ETAT:
        ETAT["a_traiter"].oublier()          # l'« À traiter » se recalcule à la prochaine lecture
    if not ok:
        journal.warning("le dossier de données refuse l'écriture")
        raise OSError("le dossier de données refuse l'écriture")
    return ok


async def surveiller_donnees(dormir=asyncio.sleep, tours: int | None = None) -> None:
    """Boucle d'une heure (tâche régulière du registre TACHES) ; `dormir` et `tours` servent aux tests."""
    fait = 0
    while tours is None or fait < tours:
        await dormir(PERIODE_DONNEES_S)
        try:
            async with maison.TACHES.tour_async(TACHE_DONNEES):
                await asyncio.to_thread(verifier_donnees)
        except Exception as exc:                                  # noqa: BLE001 — la boucle ne meurt pas
            journal.warning("essai d'écriture du dossier de données raté (%s)", maison.message_erreur(exc))
        fait += 1


def exiger_ecriture(quoi: str = "") -> None:
    """Le Bac à sable n'écrit chez AUCUN vrai service (la coupure l'empêche) : il n'a donc pas de mode lecture seule, et
    cette garde, que le Journal commun demande pour ses annuleurs, ne refuse jamais."""
    return None


# ---------------------------------------------------------------- Journal commun (charte § 11)
# Une ligne par chose faite, en phrase du quotidien. Origines : « ecran » (un geste de l'écran), « automatique » (la purge
# des copies de vraies fiches), « externe » (jamais ici). Jamais de nom de personne réelle dans une ligne ni dans `avant`.

def _noter(quoi: str, phrase: str, origine: str = "ecran", service: str | None = None, avant: dict | None = None,
           apres: dict | None = None, annulable: bool = False, detail: str | None = None):
    """Écrit au Journal ; rend le numéro de la ligne (None si le Journal est absent ou en panne : une panne du Journal
    n'empêche jamais le geste, il est déjà fait)."""
    j = ETAT.get("journal")
    if j is None:
        return None
    try:
        return j.ecrire(quoi, phrase, origine, service, avant=avant, apres=apres, annulable=annulable, detail=detail)
    except Exception as exc:                                       # noqa: BLE001
        journal.warning("geste fait, mais non noté au Journal (%s)", maison.message_erreur(exc))
        return None


def _borner(valeurs: dict) -> tuple[dict, dict]:
    """UN SEUL contrôle de bornes, APRÈS conversion (« 9999 » en texte compte comme 9999) : rend (valeurs converties, refus
    {clé: phrase}). Partagé par PUT /api/reglages, la restauration et l'annuleur du Journal."""
    propres, refus = {}, {}
    for cle, v in (valeurs or {}).items():
        if cle not in REGLAGES_BORNES or cle not in REGLAGES_DEFAUTS:
            propres[cle] = v
            continue
        bas, haut = REGLAGES_BORNES[cle]
        try:
            n = maison._meme_type(v, REGLAGES_DEFAUTS[cle])
        except (TypeError, ValueError):
            refus[cle] = f"{_libelle_reglage(cle)} : un nombre entre {bas} et {haut}."
            continue
        if bas <= n <= haut:
            propres[cle] = n
        else:
            refus[cle] = f"{_libelle_reglage(cle)} : entre {bas} et {haut}."
    return propres, refus


def _libelle_reglage(cle: str) -> str:
    return REGLAGES_LIBELLES.get(cle, "Un réglage")


def _noter_reglages(avant: dict, apres: dict, debut: str = "Réglage modifié") -> None:
    """Une ligne annulable pour les réglages ordinaires ; une ligne sans AUCUNE valeur, non annulable, pour un secret."""
    changes = [k for k in apres if apres[k] != avant.get(k)]
    ordinaires = [k for k in changes if k not in REGLAGES_SECRETS]
    secrets = [k for k in changes if k in REGLAGES_SECRETS]
    if ordinaires:
        noms = ", ".join(_libelle_reglage(k) for k in ordinaires)
        _noter("reglage", f"{debut} : {noms}", "ecran", avant={k: avant.get(k) for k in ordinaires},
               apres={k: apres[k] for k in ordinaires}, annulable=True)
    if secrets:
        noms = ", ".join(_libelle_reglage(k) for k in secrets)
        _noter("reglage-secret", f"{debut} : {noms}", "ecran")


def _defaire_reglage(avant, apres) -> None:
    """Annuleur : remet l'ancienne valeur seulement si la valeur actuelle est encore celle d'après (vérifié et écrit sous le
    même verrou)."""
    nouveau, refus = _borner(avant or {})
    if refus:
        raise historique.PlusAnnulable("L'ancienne valeur n'est plus permise : rien n'a été remis.")
    try:
        ETAT["reglages"].changer_si(apres or {}, nouveau)
    except maison.ValeurChangee as exc:
        raise historique.PlusAnnulable("Ce réglage a changé depuis : rien n'a été remis.") from exc


APPLIS_RETIREES = ("millesime", "transhumance", "ephemeride")     # fondues dans Chambre noire 1.0.0 (18/12/2026)


def _applis_connues(liste) -> list[str]:
    """Les applis d'un scénario qui sont encore au catalogue (une appli retirée n'y reste jamais, à la lecture comme au rejeu)."""
    return [a for a in (liste or []) if isinstance(a, str) and a in g().applis]


def _net(s: dict) -> dict:
    """Le scénario tel que l'écran et le rejeu le voient : applis inconnues et leurs réglages retirés."""
    applis = _applis_connues(s.get("applis"))
    reglages = s.get("reglages") if isinstance(s.get("reglages"), dict) else {}
    return {**s, "applis": applis, "reglages": {k: v for k, v in reglages.items() if k in applis}}


CLE_NOM_SUPPRIME = "nom-scenario-supprime:"       # table meta : noms des scénarios supprimés, le temps de les annuler


def _oublier_noms_supprimes(cx, jours: int) -> None:
    """Les noms gardés pour l'annulation sont effacés après la même durée que les copies de vraies fiches."""
    limite = datetime.now().astimezone() - timedelta(days=jours)
    for r in cx.execute("SELECT cle, valeur FROM meta WHERE cle LIKE ?", (CLE_NOM_SUPPRIME + "%",)).fetchall():
        if datetime.fromisoformat(json.loads(r["valeur"])["le"]) < limite:
            cx.execute("DELETE FROM meta WHERE cle=?", (r["cle"],))


def _defaire_scenario_supprime(avant, apres) -> None:
    """Annuleur d'un scénario supprimé : le remet (même numéro, applis encore au catalogue, NON épinglé) seulement si rien n'a
    pris sa place depuis. Une personne ne revient dans le scénario que si elle est encore la MÊME (empreinte gardée dans
    `avant` : numéro, création, origine, identifiant carnet) : jamais une autre fiche qui aurait repris son numéro."""
    s = (avant or {}).get("scenario")
    if not isinstance(s, dict) or not isinstance(s.get("id"), int):
        raise historique.PlusAnnulable("Cette ligne ne peut plus être annulée.")
    empreintes = (avant or {}).get("empreintes") if isinstance((avant or {}).get("empreintes"), dict) else {}
    s = _net(s)
    if not s["applis"]:
        raise historique.PlusAnnulable("Aucune de ses applis n'existe plus : rien n'a été remis.")
    with base.base(cfg().data) as cx:
        if base.lire_scenario(cx, s["id"]) is not None:
            raise historique.PlusAnnulable("Un scénario porte déjà ce numéro : rien n'a été remis.")
        presentes = {p["id"]: p for p in base.personnes(cx)}
        memes = [pid for pid in s.get("personnes") or []
                 if pid in presentes and empreintes.get(str(pid)) == base.empreinte_personne(presentes[pid])]
        garde = base.meta_lire(cx, f"{CLE_NOM_SUPPRIME}{s['id']}")
        # « nom » dans `avant` : lignes écrites avant la 0.12.0 ; sans nom gardé (plus de 30 jours) : son numéro
        nom = json.loads(garde)["nom"] if garde else s.get("nom") or f"Scénario n°{s['id']}"
        cx.execute("DELETE FROM meta WHERE cle=?", (f"{CLE_NOM_SUPPRIME}{s['id']}",))
        cx.execute("INSERT INTO scenario(id, nom, applis, personnes, reglages, epingle, cree_le, joue_le) VALUES(?,?,?,?,?,?,?,?)",
                   (s["id"], nom, json.dumps(s["applis"]), json.dumps(memes),
                    json.dumps(s.get("reglages") or {}, ensure_ascii=False), 0,
                    s.get("cree_le") or base.maintenant(), s.get("joue_le")))


def _migrations_0_11(data: Path) -> None:
    """Une seule fois : les applis retirées sortent des scénarios existants, et leurs dossiers de données (dans le dossier du
    Bac à sable SEULEMENT) sont effacés."""
    with base.base(data) as cx:
        if base.meta_lire(cx, "scenarios-sans-applis-retirees") is None:
            for r in cx.execute("SELECT id, applis, reglages FROM scenario").fetchall():
                s = _net({"applis": json.loads(r["applis"]), "reglages": json.loads(r["reglages"])})
                cx.execute("UPDATE scenario SET applis=?, reglages=? WHERE id=?",
                           (json.dumps(s["applis"]), json.dumps(s["reglages"], ensure_ascii=False), r["id"]))
            base.meta_ecrire(cx, "scenarios-sans-applis-retirees", base.maintenant())
        fait = base.meta_lire(cx, "dossiers-applis-retirees") is not None
    if fait:
        return
    racine = (data / "applis").resolve()
    effaces = []
    for ident in APPLIS_RETIREES:
        chemin = data / "applis" / ident
        if chemin.is_symlink():
            chemin.unlink()                       # le lien, jamais ce qu'il vise
        elif chemin.is_dir() and chemin.resolve().parent == racine:
            shutil.rmtree(chemin, ignore_errors=True)
        else:
            continue
        effaces.append(ident)
    with base.base(data) as cx:
        base.meta_ecrire(cx, "dossiers-applis-retirees", base.maintenant())
    if effaces and ETAT.get("journal"):
        _noter("applis-retirees", "Données simulées des applis retirées effacées (Chambre noire les a absorbées)", "automatique")


async def _purger_copies() -> None:
    """Chaque heure : les copies de vraies fiches de plus de 30 jours (ni épinglées, ni dans un scénario épinglé)
    sont effacées pour de bon."""
    while True:
        try:
            with base.base(cfg().data) as cx:
                _oublier_noms_supprimes(cx, cfg().duree_copies_jours)
                vieilles = base.copies_perimees(cx, cfg().duree_copies_jours)
                if vieilles:
                    base.effacer_personnes(cx, vieilles)
            if vieilles:
                base.compacter(cfg().data)
                journal.warning("%d copie(s) de vraies fiches effacée(s) (plus de %d jours)", len(vieilles),
                                cfg().duree_copies_jours)
                n = len(vieilles)
                _noter("purge-copies", f"{n} copie{'s' if n > 1 else ''} de vraie{'s' if n > 1 else ''} fiche{'s' if n > 1 else ''} "
                       f"effacée{'s' if n > 1 else ''} (gardée{'s' if n > 1 else ''} {cfg().duree_copies_jours} jours)",
                       "automatique", service="carnet")
                A_TRAITER.oublier()
        except Exception:  # noqa: BLE001 — la purge ne doit jamais arrêter l'appli
            journal.exception("purge des copies")
        await asyncio.sleep(3600)


def _faire_autotest() -> dict:
    resultat = autotest.lancer(cfg()) if cfg().autotest else {
        "ok": True, "le": base.maintenant(), "message": "Autotest coupé (essais).", "essais": []}
    # 0.4.0 (conseil) : adresses des liens toutes en 127.0.0.1, jeton simulé différent du vrai, toujours vérifiés
    liens_ok, liens_message = autotest.verifier_liens(g())
    resultat = {**resultat, "liens": {"ok": liens_ok, "message": liens_message}}
    if not liens_ok:
        resultat.update(ok=False, message=f"{liens_message} Applis bloquées.")
    ETAT["autotest"] = resultat
    g().bloque = "" if resultat["ok"] else resultat["message"]
    return resultat


@asynccontextmanager
async def cycle(app: FastAPI):
    c = ETAT.get("cfg") or charger()
    c.data.mkdir(parents=True, exist_ok=True)
    base.preparer(c.data)
    # Le Journal s'ouvre d'abord ; si sa base ne s'ouvre pas, l'appli démarre quand même (Journal absent, routes en 503).
    ETAT["journal"] = app.state.journal = None
    try:
        ETAT["journal"] = app.state.journal = historique.Journal(c.data / "journal.db")
        ETAT["journal"].annuleur("reglage", _defaire_reglage)
        ETAT["journal"].annuleur("scenario-supprime", _defaire_scenario_supprime)
    except (OSError, sqlite3.Error) as exc:
        journal.warning("Journal indisponible (%s)", maison.message_erreur(exc))
    reglages = maison.Reglages(c.data / "reglages.json", REGLAGES_DEFAUTS, REGLAGES_VARIABLES, REGLAGES_SECRETS)
    gestion = Gestionnaire(c, catalogue(c.catalogue), liens.charger(c.catalogue))
    sessions = Sessions(APPLI, c.password, _lire_generation(c))
    ETAT.update(cfg=c, reglages=reglages, sessions=sessions, gestionnaire=gestion, demarrage=time.monotonic())
    ETAT["a_traiter"] = A_TRAITER
    _migrations_0_11(c.data)
    ETAT.setdefault("lire_anneau", None)
    # le dossier de données s'essaie d'abord (au démarrage puis toutes les heures) ; un refus fait échouer le tour, jamais le démarrage
    maison.TACHES.declarer(TACHE_DONNEES, PERIODE_DONNEES_S)
    try:
        with maison.TACHES.tour(TACHE_DONNEES):
            verifier_donnees()
    except OSError:
        pass                                  # déjà dit : ETAT["donnees_ecriture"] vaut False, la tâche est en erreur
    relais = {a: Relais(gestion, a, lambda cookies: ETAT["sessions"].connecte(cookies)) for a in gestion.applis}
    ETAT["relais"] = relais
    ETAT["regie"] = douze.Regie(relais["douze-points"]) if "douze-points" in relais else None
    await asyncio.to_thread(_faire_autotest)
    taches = [asyncio.create_task(gestion.veiller()), asyncio.create_task(_purger_copies()),
              asyncio.create_task(surveiller_donnees())]
    if ETAT["journal"] is not None:
        taches.append(asyncio.create_task(ETAT["journal"].planifier_purge()))
        # 0.12.0 : copie de nuit du Journal. bac-a-sable.db reste hors copie : elle peut tenir des copies de vraies fiches,
        # que la purge efface pour de bon (une copie de nuit les garderait).
        taches.append(asyncio.create_task(maison.planifier_copie(APPLI, [c.data / "journal.db"], c.data / "copies",
                                                                 maison.heure_copie(APPLI))))
    if c.annuaire:
        taches.append(await annuaire.servir(annuaire.FauxAnnuaire(gestion), gestion.port_annuaire))
    if c.relais:
        taches += await servir(list(relais.values()))
    # 0.1.1 : une ligne claire dans le journal du conteneur (Portainer)
    ports = sorted(a.port for a in gestion.applis.values())
    logging.getLogger("uvicorn.error").warning(
        "Bac à sable %s prêt : écran sur le port %s (http), applis simulées sur %s à %s ; autotest : %s",
        __version__, gestion.cfg_port_bac, ports[0], ports[-1], ETAT["autotest"]["message"])
    try:
        yield
    finally:
        if ETAT.get("regie"):
            await ETAT["regie"].arreter()
        await gestion.tout_arreter()
        for t in taches:
            t.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await t


app = FastAPI(title=APPLI, version=__version__, lifespan=cycle, docs_url=None, redoc_url=None)


@app.middleware("http")
async def garde(request: Request, appel):
    chemin = request.url.path
    if chemin.startswith("/api/"):
        if chemin not in PUBLIQUES and not ETAT["sessions"].connecte(request.cookies):
            return JSONResponse({"detail": "Connexion nécessaire."}, status_code=401)
        # 0.11.0 : toute écriture venue d'un autre site est refusée, quelle que soit la route
        if request.method not in ("GET", "HEAD", "OPTIONS") and chemin != "/api/connexion":
            try:
                _origine_permise(request)
            except HTTPException as exc:
                return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    reponse = await appel(request)
    if chemin.startswith(("/api/", "/externe/")):
        reponse.headers["Cache-Control"] = "no-store"
    return reponse


def _origine_permise(request: Request) -> None:
    """Origin / Sec-Fetch-Site ne doivent pas montrer un autre site (sans exiger de JSON : le middleware l'applique à toute
    écriture sous /api/)."""
    # Sec-Fetch-Site est posé par le navigateur lui-même : fiable même derrière Tailscale Serve ou un relais qui réécrit
    # Host. Sans lui (vieux navigateur, programme), on compare Origin et Host.
    site = request.headers.get("sec-fetch-site")
    if site:
        if site not in ("same-origin", "none"):
            raise HTTPException(403, "Demande venue d'un autre site : refusée.")
        return
    origine = request.headers.get("origin")
    if origine:
        hote = origine.split("://", 1)[-1].split("/", 1)[0]
        if hote != request.headers.get("host"):
            raise HTTPException(403, "Demande venue d'un autre site : refusée.")


# ================================================================ fiches « Connexion » (0.2.0, contrat 3, socle 0.11.0)
# GET /api/maison/services et POST /api/maison/services/{id}/verifier (session ou ANNEAU_CLE) : écran commun
# $lib/services/Services.svelte, et fiche « État » de l'Anneau (bandeau « Simulé » : simule=True).
# Une fiche par VRAI lien du Bac à sable : carnet seulement (copie de vraies fiches). Les applis embarquées
# (Douze points, carnet simulé…) ne joignent que des faux services, elles n'ont pas de fiche ici.
# Essai léger : relire la liste des fiches de carnet (lecture, rien n'est gardé ni écrit).

def _essai_carnet():
    fiches = personnes.lire_carnet(cfg().carnet_url, cfg().carnet_jeton, ETAT.get("transport_carnet"))
    return True, f"{len(fiches)} fiches lisibles."


SERVICES = maison.Services(APPLI, simule=True)
SERVICES.ajouter(
    "carnet", "carnet", genre="maison", cible="carnet",
    lit="Les vraies fiches de carnet (nom, prénom, naissance, genre), en lecture seule, pour en copier quelques-unes "
        "dans les personnes du Bac à sable. Le Bac à sable lui-même peut joindre carnet, sans jamais transmettre cet "
        "accès aux applis simulées.",
    ecrit="Rien.", regle=lambda: bool(cfg().carnet_url and cfg().carnet_jeton),
    reglage="BAC_CARNET_URL et MAISON_JETON", essai=_essai_carnet)
# Monté APRÈS la garde : le dernier middleware ajouté passe en premier.
maison.monter_services(app, SERVICES, lambda r: "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies))


def _session_ok(r) -> bool:
    return "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies)


@app.middleware("http")
async def _meme_origine_des_fiches(request: Request, appel):
    """« Vérifier » d'une fiche (POST /api/maison/services/{id}/verifier) passe par la route du socle, montée avant la garde :
    le contrôle de même origine est refait ici. L'Anneau appelle depuis son serveur, sans en-tête de navigateur : rien à refuser."""
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.url.path.startswith(maison.CHEMIN_SERVICES + "/"):
        try:
            _origine_permise(request)
        except HTTPException as exc:
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    return await appel(request)


# ================================================================ « À traiter » lu par l'Anneau (contrat 4)
# Ce qui attend une décision du propriétaire, avec le MÊME calcul que l'écran (GET /api/maison/a-traiter). Les ids sont ceux des tuiles de l'écran.

def _copies_bientot_effacees() -> int:
    """Copies de vraies fiches que la purge effacera dans moins de 5 jours, sauf si le propriétaire les épingle."""
    if "cfg" not in ETAT:
        return 0
    try:
        with base.base(cfg().data) as cx:
            return len(base.copies_perimees(cx, max(0, cfg().duree_copies_jours - AVANCE_COPIES_JOURS)))
    except sqlite3.Error:
        return 0


def _tuiles_a_traiter() -> list[dict]:
    """Quatre sortes de choses : la coupure non prouvée (rien ne démarre), une appli en erreur, des copies de vraies fiches
    sur le point d'être effacées (les épingler ou les laisser partir), le dossier de données qui refuse l'écriture (jamais
    acceptable). Le nombre de copies ne compte que ce qui a une échéance."""
    tuiles = []
    if ETAT.get("autotest") and not ETAT["autotest"].get("ok", True):
        tuiles.append({"id": "coupure", "nom": "Coupure non prouvée", "nombre": 1})
    if "gestionnaire" in ETAT:
        en_erreur = sum(1 for a in g().applis if g().etat(a).get("etat") == "erreur")
        tuiles.append({"id": "applis-en-erreur", "nom": "Applis en erreur", "nombre": en_erreur})
    tuiles.append({"id": "copies", "nom": "Copies à garder ou laisser partir", "nombre": _copies_bientot_effacees()})
    if not ETAT.get("donnees_ecriture", True):
        tuiles.append({"id": ID_TUILE_DONNEES, "nom": "Dossier de données", "nombre": 1})
    return tuiles


A_TRAITER = maison.monter_a_traiter(app, _tuiles_a_traiter, _session_ok, lien="#/a-traiter")


@app.middleware("http")
async def _oublier_a_traiter(request: Request, appel):
    """Tout geste d'écriture (épingler, effacer, jouer un scénario, démarrer, réglages…) peut changer l'« À traiter » :
    l'Anneau relit alors un calcul neuf au lieu de celui de la dernière minute."""
    reponse = await appel(request)
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and reponse.status_code < 400:
        A_TRAITER.oublier()
    return reponse


def adresse_appli(request: Request, ident: str) -> str:
    """L'adresse de l'appli simulée vue par ce navigateur : même hôte que le Bac à sable, port de l'appli."""
    return f"{request.url.scheme}://{request.url.hostname}:{g().applis[ident].port}"


def connu(ident: str) -> None:
    if ident not in g().applis:
        raise HTTPException(404, "Appli inconnue du Bac à sable.")


# ================================================================ public

@app.get("/health")
def sante(request: Request):
    """Des nombres seulement (tuile de l'Anneau) : applis lancées, scénarios, personnes ; aucun nom."""
    session_ok = "sessions" in ETAT and ETAT["sessions"].connecte(request.cookies)
    nombres = {}
    if "gestionnaire" in ETAT:
        with base.base(cfg().data) as cx:
            nombres = {"scenarios": cx.execute("SELECT COUNT(*) FROM scenario").fetchone()[0],
                       "personnes": cx.execute("SELECT COUNT(*) FROM personne").fetchone()[0]}
        nombres["applis_lancees"] = sum(1 for e in g().etats.values() if e.vivant())
        nombres["coupure"] = bool(ETAT.get("autotest", {}).get("ok"))
    return {"ok": True, "version": __version__, **nombres, **maison.sante(request, session_ok=session_ok)}


# ================================================================ connexion

@app.get("/api/session")
def session(request: Request):
    return {"connecte": ETAT["sessions"].connecte(request.cookies), "version": __version__}


@app.post("/api/connexion")
async def connexion(request: Request, corps: dict = Body(...)):
    s = ETAT["sessions"]
    if cfg().attente_connexion:
        await asyncio.sleep(s.attente())
    if not s.verifier_mot_de_passe(str(corps.get("mot_de_passe", ""))):
        raise HTTPException(401, "Mot de passe incorrect.")
    r = JSONResponse({"ok": True})
    r.set_cookie(s.cookie, s.creer(), max_age=DUREE, httponly=True, samesite="strict", secure=en_https(request))
    return r


@app.post("/api/deconnexion")
def deconnexion():
    s = ETAT["sessions"]
    s.generation += 1
    try:
        (cfg().data / "session_generation").write_text(str(s.generation))
    except OSError:
        pass
    r = JSONResponse({"ok": True})
    r.delete_cookie(s.cookie)
    r.delete_cookie(COMMUN)
    return r


# ================================================================ applis

@app.get("/api/applis")
def applis(request: Request):
    return {"applis": [{**g().etat(a), "adresse": adresse_appli(request, a)} for a in g().applis],
            "bloque": g().bloque, "arret_minutes": cfg().arret_minutes, "remise": g().remise,
            "memoire_mo": round(g().memoire_totale()), "memoire_limite_mo": cfg().memoire_limite_mo}


@app.post("/api/applis/{ident}/demarrer")
async def demarrer(ident: str, request: Request):
    """0.4.0 : démarre d'abord les applis qu'elle appelle (cascade), puis elle."""
    connu(ident)
    vivantes_avant = {a for a, e in g().etats.items() if e.vivant()}
    try:
        etat = await g().ouvrir(ident, adresse_publique=adresse_appli(request, ident))
    except RuntimeError as exc:
        raise HTTPException(409, str(exc)) from exc
    for a, e in g().etats.items():
        if e.vivant() and a not in vivantes_avant:
            ETAT["relais"][a].session = {}
    return {**etat, "adresse": adresse_appli(request, ident),
            "cascade": [g().applis[a].nom for a in g().liens.cascade(ident)]}


@app.post("/api/applis/{ident}/arreter")
async def arreter(ident: str):
    connu(ident)
    if ident == "douze-points" and ETAT.get("regie"):
        await ETAT["regie"].arreter()
    await g().arreter(ident)
    return g().etat(ident)


@app.post("/api/applis/{ident}/vider")
async def vider(ident: str):
    """Arrête l'appli et jette ses données simulées : au prochain lancement, elle repart de zéro."""
    connu(ident)
    if ident == "douze-points" and ETAT.get("regie"):
        await ETAT["regie"].arreter()
        ETAT["regie"].soiree = douze.Soiree()
    await g().vider(ident)
    ETAT["relais"][ident].session = {}
    _noter("vider-appli", f"Données simulées de {g().applis[ident].nom} effacées", "ecran")
    return g().etat(ident)


@app.post("/api/applis/tout-arreter")
async def tout_arreter():
    if ETAT.get("regie"):
        await ETAT["regie"].arreter()
    await g().tout_arreter()
    return {"ok": True}


# ================================================================ personnes

def _traduire_liens(cx, ids: list[int], gens: list[dict]) -> None:
    """Les liens d'une fournée inventée pointent vers des indices : on les change en identifiants."""
    for pid, p in zip(ids, gens):
        if p.get("liens"):
            p = {**p, "liens": [{"vers": ids[x["vers"]], "relation": x["relation"]} for x in p["liens"]]}
            base.changer_donnees(cx, pid, p)


@app.get("/api/personnes")
def lister_personnes():
    with base.base(cfg().data) as cx:
        gens = base.personnes(cx)
    return {"personnes": gens, "copie_carnet": bool(cfg().carnet_url and cfg().carnet_jeton),
            "duree_copies_jours": cfg().duree_copies_jours}


@app.post("/api/personnes/inventer")
def inventer(corps: dict = Body(...)):
    n = int(corps.get("nombre", 8))
    if not 1 <= n <= 200:
        raise HTTPException(422, "De 1 à 200 personnes à la fois.")
    gens = personnes.inventer(n, graine=corps.get("graine"), variete=int(corps.get("variete", 50)))
    with base.base(cfg().data) as cx:
        ids = [base.ajouter_personne(cx, "inventee", p) for p in gens]
        _traduire_liens(cx, ids, gens)
    _noter("personnes-inventees", f"{len(ids)} personne{'s' if len(ids) > 1 else ''} inventée{'s' if len(ids) > 1 else ''} ajoutée{'s' if len(ids) > 1 else ''}", "ecran")
    return {"ajoutees": ids}


@app.post("/api/personnes/pieges")
def ajouter_pieges():
    with base.base(cfg().data) as cx:
        ids = [base.ajouter_personne(cx, "piege", p) for p in personnes.pieges()]
    _noter("personnes-pieges", f"{len(ids)} personnes pièges ajoutées", "ecran")
    return {"ajoutees": ids}


@app.get("/api/carnet/personnes")
async def carnet_personnes(q: str = ""):
    """Recherche dans les vraies fiches de carnet (lecture seule). Rien n'est gardé tant qu'on ne copie pas."""
    try:
        fiches = await asyncio.to_thread(personnes.lire_carnet, cfg().carnet_url, cfg().carnet_jeton,
                                         ETAT.get("transport_carnet"))
    except personnes.CarnetInjoignable as exc:
        raise HTTPException(503, str(exc)) from exc
    mots = [m for m in q.casefold().split() if m]
    trouves = [f for f in fiches if all(m in f"{f['prenom']} {f['nom']}".casefold() for m in mots)]
    with base.base(cfg().data) as cx:
        deja = {r["carnet_id"] for r in cx.execute("SELECT carnet_id FROM personne WHERE carnet_id IS NOT NULL")}
    return {"fiches": [{**f, "copiee": f["carnet_id"] in deja} for f in trouves[:50]], "total": len(trouves)}


@app.post("/api/personnes/copier")
async def copier(corps: dict = Body(...)):
    voulus = {str(x) for x in corps.get("carnet_ids") or []}
    if not voulus:
        raise HTTPException(422, "Choisis au moins une fiche.")
    try:
        fiches = await asyncio.to_thread(personnes.lire_carnet, cfg().carnet_url, cfg().carnet_jeton,
                                         ETAT.get("transport_carnet"))
    except personnes.CarnetInjoignable as exc:
        raise HTTPException(503, str(exc)) from exc
    ajoutees = []
    with base.base(cfg().data) as cx:
        deja = {r["carnet_id"] for r in cx.execute("SELECT carnet_id FROM personne WHERE carnet_id IS NOT NULL")}
        for f in fiches:
            if f["carnet_id"] in voulus and f["carnet_id"] not in deja:
                ajoutees.append(base.ajouter_personne(cx, "reelle", personnes.depuis_carnet(f), f["carnet_id"]))
    if ajoutees:    # le nombre seulement : jamais le nom d'une vraie personne dans le Journal
        _noter("copie-carnet", f"{len(ajoutees)} fiche{'s' if len(ajoutees) > 1 else ''} copiée{'s' if len(ajoutees) > 1 else ''} depuis carnet",
               "ecran", service="carnet")
    return {"ajoutees": ajoutees}


@app.put("/api/personnes/{pid}")
def changer_personne(pid: int, corps: dict = Body(...)):
    with base.base(cfg().data) as cx:
        r = cx.execute("SELECT * FROM personne WHERE id=?", (pid,)).fetchone()
        if not r:
            raise HTTPException(404, "Personne inconnue.")
        if "epinglee" in corps:
            cx.execute("UPDATE personne SET epinglee=? WHERE id=?", (int(bool(corps["epinglee"])), pid))
        champs = {k: corps[k] for k in ("prenom", "nom", "genre", "naissance", "ville", "telephone", "courriel")
                  if k in corps}
        if champs:
            if r["origine"] == "reelle":
                raise HTTPException(409, "Une copie de vraie fiche ne se modifie pas ici : change la fiche dans carnet.")
            base.changer_donnees(cx, pid, {**json.loads(r["donnees"]), **{k: str(v)[:120] for k, v in champs.items()}})
        return base.personne(cx.execute("SELECT * FROM personne WHERE id=?", (pid,)).fetchone())


@app.post("/api/personnes/effacer")
def effacer(corps: dict = Body(...)):
    """`ids` : ces personnes ; `origine` : toutes celles de cette origine ; `tout` : toutes. Effacées pour de bon."""
    with base.base(cfg().data) as cx:
        if corps.get("tout"):
            n = base.effacer_personnes(cx, None)
        elif corps.get("origine"):
            ids = [r["id"] for r in cx.execute("SELECT id FROM personne WHERE origine=?", (str(corps["origine"]),))]
            n = base.effacer_personnes(cx, ids)
        else:
            n = base.effacer_personnes(cx, [int(x) for x in corps.get("ids") or []])
    base.compacter(cfg().data)
    if n:
        _noter("personnes-effacees", f"{n} personne{'s' if n > 1 else ''} effacée{'s' if n > 1 else ''} pour de bon", "ecran")
    return {"effacees": n}


# ================================================================ scénarios

def _scenario_valide(corps: dict) -> dict:
    nom = " ".join(str(corps.get("nom", "")).split())[:80]
    if not nom:
        raise HTTPException(422, "Il faut un nom de scénario.")
    applis_voulues = [a for a in corps.get("applis") or [] if a in g().applis]
    if not applis_voulues:
        raise HTTPException(422, "Choisis au moins une appli.")
    return {"nom": nom, "applis": applis_voulues, "personnes": [int(x) for x in corps.get("personnes") or []],
            "reglages": corps.get("reglages") or {}, "epingle": bool(corps.get("epingle"))}


@app.get("/api/scenarios")
def lister_scenarios():
    with base.base(cfg().data) as cx:
        return {"scenarios": [_net(s) for s in base.scenarios(cx)]}


@app.post("/api/scenarios")
def creer_scenario(corps: dict = Body(...)):
    s = _scenario_valide(corps)
    with base.base(cfg().data) as cx:
        return {"id": base.ecrire_scenario(cx, s)}


@app.put("/api/scenarios/{sid}")
def changer_scenario(sid: int, corps: dict = Body(...)):
    with base.base(cfg().data) as cx:
        ancien = base.lire_scenario(cx, sid)
        if not ancien:
            raise HTTPException(404, "Scénario inconnu.")
        s = _scenario_valide({**_net(ancien), **corps})
        base.ecrire_scenario(cx, s, sid)
        return base.lire_scenario(cx, sid)


@app.post("/api/scenarios/{sid}/dupliquer")
def dupliquer_scenario(sid: int):
    with base.base(cfg().data) as cx:
        s = base.lire_scenario(cx, sid)
        if not s:
            raise HTTPException(404, "Scénario inconnu.")
        s = _net(s)
        if not s["applis"]:
            raise HTTPException(422, "Aucune de ses applis n'existe plus.")
        return {"id": base.ecrire_scenario(cx, {**s, "nom": f"{s['nom']} (copie)"[:80], "epingle": False})}


@app.delete("/api/scenarios/{sid}")
def effacer_scenario(sid: int):
    with base.base(cfg().data) as cx:
        s = base.lire_scenario(cx, sid)
        empreintes = {str(p["id"]): base.empreinte_personne(p) for p in base.personnes(cx, s["personnes"])} if s else {}
        cx.execute("DELETE FROM scenario WHERE id=?", (sid,))
        if s:       # pour l'annulation : le nom attend dans bac-a-sable.db, jamais copiée la nuit
            base.meta_ecrire(cx, f"{CLE_NOM_SUPPRIME}{sid}", json.dumps({"nom": s["nom"], "le": base.maintenant()}, ensure_ascii=False))
    if s:
        # 0.12.0 : le nom (parfois celui de vraies personnes) reste hors du Journal, qui est copié la nuit
        _noter("scenario-supprime", f"Scénario n°{s['id']} supprimé", "ecran",
               avant={"scenario": {k: v for k, v in s.items() if k != "nom"}, "empreintes": empreintes},
               apres={"scenario": s["id"]}, annulable=True)
    return {"ok": True}


def _lire_scenario_complet(sid: int) -> tuple[dict, list[dict]]:
    with base.base(cfg().data) as cx:
        s = base.lire_scenario(cx, sid)
        if not s:
            raise HTTPException(404, "Scénario inconnu.")
        s = _net(s)
        detail = base.personnes(cx, s["personnes"])
    return s, detail


async def _reverser(s: dict, detail: list[dict], request: Request, ouvrir: str = "") -> dict:
    """0.4.0 : verse le scénario dans toute la maison simulée (déjà vidée, sous le verrou de la remise à zéro) :
    chaque appli branchée reçoit les personnes du scénario ; les applis du scénario démarrent (avec celles qu'elles
    appellent) ; pour Douze points, la soirée est montée, et jouée jusqu'à la clôture si le scénario le dit."""
    contenu = {**s, "personnes_detail": detail}
    for ident, a in g().applis.items():
        if a.branchee:
            g().preparer_dossier(ident, {**contenu, "appli": ident}, remettre_a_zero=False)
    a_ouvrir = list(dict.fromkeys(([ouvrir] if ouvrir else []) + list(s["applis"])))
    for ident in a_ouvrir:
        await g().ouvrir(ident, adresse_publique=adresse_appli(request, ident), interne=True)
    for r in ETAT["relais"].values():
        r.session = {}
    with base.base(cfg().data) as cx:
        cx.execute("UPDATE scenario SET joue_le=? WHERE id=?", (base.maintenant(), s["id"]))
    ETAT["scenario_maison"] = s["id"]
    res = {"scenario": s["id"], "ouvertes": [g().applis[a].nom for a, e in g().etats.items() if e.vivant()],
           "personnes": len(detail)}
    if "douze-points" in a_ouvrir and ETAT.get("regie"):
        r = ETAT["reglages"].tout()
        voulus = s["reglages"].get("douze-points") or {}
        reglages = {"telephones": r["douze_telephones"], "chansons": r["douze_chansons"], **voulus}
        try:
            res["soiree"] = await ETAT["regie"].preparer(detail, reglages)
            if voulus.get("cloturee"):
                await ETAT["regie"].jouer(tempo=0.0, envoyer=True)
                res["soiree"] = await ETAT["regie"].cloturer()
        except Exception as exc:  # noqa: BLE001 — le message va à l'écran
            raise HTTPException(409, f"Soirée impossible à monter : {exc}") from exc
    return res


async def _remettre_la_maison_a_zero(request: Request, sid: int | None, ouvrir: str = "") -> dict:
    """0.4.0 : une seule remise à zéro pour toute la maison simulée (verrou commun : aucun démarrage pendant ce temps),
    toutes les bases vidées (Gazette comprise), puis le scénario reversé."""
    s, detail = _lire_scenario_complet(sid) if sid else (None, [])
    if s and not s["applis"]:                  # validé AVANT d'arrêter ou de vider quoi que ce soit
        raise HTTPException(422, "Ce scénario n'a plus aucune appli au catalogue : rien n'a été remis à zéro.")
    if s and ouvrir and ouvrir not in s["applis"]:
        raise HTTPException(422, "Cette appli ne fait pas partie du scénario.")
    if ETAT.get("regie"):
        await ETAT["regie"].arreter()
        ETAT["regie"].soiree = douze.Soiree()
    try:
        async with g().remise_a_zero():
            if not s:
                ETAT["scenario_maison"] = None
                return {"scenario": None, "ouvertes": [], "personnes": 0}
            return await _reverser(s, detail, request, ouvrir)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.post("/api/scenarios/{sid}/jouer")
async def jouer_scenario(sid: int, request: Request, corps: dict = Body(default={})):
    """0.4.0 : jouer un scénario remet toute la maison simulée à zéro et y verse ce scénario (les applis restent
    cohérentes entre elles), puis ouvre `appli` (et celles qu'elle appelle). Pour Douze points, monte aussi la soirée."""
    ident = str(corps.get("appli", ""))
    s, detail = _lire_scenario_complet(sid)
    if ident not in s["applis"]:
        raise HTTPException(422, "Cette appli ne fait pas partie du scénario.")
    res = await _remettre_la_maison_a_zero(request, sid, ouvrir=ident)
    _noter("scenario-joue", f"Scénario n°{s['id']} joué : la maison simulée est repartie de zéro", "ecran")
    return {**res, "appli": ident, "adresse": adresse_appli(request, ident), "personnes": len(detail),
            "versees": g().applis[ident].personnes}


def _apercu_remise(sid: int | None) -> dict:
    """Ce que la remise à zéro fera perdre, et ce qu'elle reversera (affiché avant de confirmer)."""
    applis_ = []
    ecritures = photos = 0
    for ident, a in g().applis.items():
        d = g().dossier(ident) / "donnees"
        if d.exists():
            taille = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
            applis_.append({"id": ident, "nom": a.nom, "taille_ko": round(taille / 1024)})
        try:
            for ligne in g().journal_appli(ident).read_text(encoding="utf-8", errors="replace").splitlines():
                if '"sorte": "ecriture"' in ligne:
                    ecritures += 1
                    photos += 1 if "/assets" in ligne else 0
        except OSError:
            pass
    regie = ETAT.get("regie")
    soiree = regie.resume() if regie else {}
    reverse = None
    if sid:
        s, detail = _lire_scenario_complet(sid)
        voulus = s["reglages"].get("douze-points") or {}
        reverse = {"id": s["id"], "nom": s["nom"], "personnes": len(detail),
                   "copies": sum(1 for p in detail if p["origine"] == "reelle"),
                   "applis": [g().applis[a].nom for a in s["applis"] if a in g().applis],
                   "soiree": "douze-points" in s["applis"], "soiree_cloturee": bool(voulus.get("cloturee"))}
    return {"perdu": {"applis": applis_, "ecritures": ecritures, "photos": photos,
                      "soiree": bool(soiree.get("soiree_id")), "soiree_cloturee": bool(soiree.get("cloturee"))},
            "reverse": reverse, "scenario_maison": ETAT.get("scenario_maison")}


@app.get("/api/maison/remise-a-zero")
def apercu_remise(scenario: int | None = None):
    return _apercu_remise(scenario if scenario is not None else ETAT.get("scenario_maison"))


@app.post("/api/maison/remise-a-zero")
async def remise_a_zero(request: Request, corps: dict = Body(default={})):
    """Remet toute la maison simulée à zéro (confirmation obligatoire), puis reverse le scénario choisi (s'il y en a)."""
    if corps.get("confirmer") is not True:
        raise HTTPException(422, "Confirme la remise à zéro : tout ce qui a été joué dans la maison simulée sera perdu.")
    sid = corps.get("scenario")
    res = await _remettre_la_maison_a_zero(request, int(sid) if sid else None)
    _noter("remise-a-zero", "Maison simulée remise à zéro" + (" (un scénario reversé)" if sid else ""), "ecran")
    return res


@app.get("/api/liens")
def lister_liens():
    """0.4.0 : les liens entre applis simulées (branchés ou coupés, et pourquoi), et la copie figée des flux."""
    figes = liens.flux_figes(Path(cfg().catalogue).parent / "docs" / "flux-maison.json") \
        if (Path(cfg().catalogue).parent / "docs" / "flux-maison.json").is_file() else []
    ecart = liens.comparer(g().liens.tous, figes, g().applis) if figes else {"manquants": [], "en_trop": []}
    return {"liens": g().liens.etat(), "ecart": ecart,
            "vivantes": [a for a, e in g().etats.items() if e.vivant()]}


# ================================================================ Douze points : soirée simulée

@app.get("/api/douze")
def douze_etat(request: Request):
    regie = ETAT.get("regie")
    if not regie:
        raise HTTPException(404, "Douze points n'est pas embarqué.")
    adresse = adresse_appli(request, "douze-points")
    res = regie.resume()
    res["lien_invites"] = f"{adresse}/invite/{res['jeton_invite']}" if res["jeton_invite"] else ""
    res["adresse"] = adresse
    # 0.7.0 (Douze points 1.20) : l'écran télé à ouvrir sur le PC, et la soirée où le téléphone trouve « Télécommande »
    res["lien_tele"] = f"{adresse}/#/tele"
    res["lien_telecommande"] = f"{adresse}/#/soiree/{res['soiree_id']}" if res["soiree_id"] else ""
    res["lancee"] = g().etats["douze-points"].vivant()
    return res


@app.post("/api/douze/jouer")
async def douze_jouer(corps: dict = Body(default={})):
    regie = ETAT.get("regie")
    if not regie or not g().etats["douze-points"].vivant():
        raise HTTPException(409, "Lance d'abord un scénario sur Douze points.")
    tempo = 0.0 if corps.get("avance_rapide") else float(corps.get("tempo", ETAT["reglages"].tout()["douze_tempo"]))
    try:
        return await regie.jouer(tempo=max(0.0, min(tempo, 120.0)), envoyer=bool(corps.get("envoyer", True)))
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.post("/api/douze/cloturer")
async def douze_cloturer():
    """0.4.0 : la soirée jusqu'au bout (dévoilement, fin, clôture) : carnet simulé la reçoit, la Gazette simulée la lit."""
    regie = ETAT.get("regie")
    if not regie or not g().etats["douze-points"].vivant():
        raise HTTPException(409, "Lance d'abord un scénario sur Douze points.")
    try:
        return await regie.cloturer()
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.post("/api/douze/arreter")
async def douze_arreter():
    regie = ETAT.get("regie")
    if regie:
        await regie.arreter()
    return regie.resume() if regie else {}


@app.get("/api/douze/qr.svg")
def douze_qr(request: Request):
    """Le QR code de la porte invité (vrai iPhone), vers le port de Douze points de ce Bac à sable."""
    import io

    import segno
    regie = ETAT.get("regie")
    if not regie or not regie.soiree.jeton_invite:
        raise HTTPException(404, "Pas de soirée simulée.")
    lien = f"{adresse_appli(request, 'douze-points')}/invite/{regie.soiree.jeton_invite}"
    tampon = io.BytesIO()
    segno.make(lien, error="m").save(tampon, kind="svg", scale=8, border=2, dark="#151311", light="#f2ece2",
                                     xmldecl=False)
    from fastapi.responses import Response
    return Response(tampon.getvalue(), media_type="image/svg+xml")


@app.get("/api/douze/qr-telecommande.svg")
def douze_qr_telecommande(request: Request):
    """0.7.0 : le QR code de la soirée simulée dans la régie de Douze points (bouton « Télécommande »), pour le
    téléphone de l'hôte. La régie simulée passe par le relais : le téléphone doit être connecté au Bac à sable."""
    import io

    import segno
    regie = ETAT.get("regie")
    if not regie or not regie.soiree.soiree_id:
        raise HTTPException(404, "Pas de soirée simulée.")
    lien = f"{adresse_appli(request, 'douze-points')}/#/soiree/{regie.soiree.soiree_id}"
    tampon = io.BytesIO()
    segno.make(lien, error="m").save(tampon, kind="svg", scale=8, border=2, dark="#151311", light="#f2ece2",
                                     xmldecl=False)
    from fastapi.responses import Response
    return Response(tampon.getvalue(), media_type="image/svg+xml")


# ================================================================ tentatives des applis simulées
# 0.11.0 : cet écran s'appelait « Journal » ; ce nom est réservé au Journal commun de toutes les applis (Réglages). Il
# garde son contenu : ce que les applis simulées ont tenté (écritures reçues par les faux services, sorties refusées).

@app.get("/api/tentatives")
def lire_tentatives(appli: str = "", sorte: str = "", limite: int = 300):
    """Ce que les applis simulées ont tenté : écritures reçues par les faux services, sorties refusées."""
    lignes: list[dict] = []
    for ident in g().applis:
        if appli and ident != appli:
            continue
        try:
            texte = g().journal_appli(ident).read_text(encoding="utf-8", errors="replace").splitlines()[-2000:]
        except OSError:
            continue
        for t in texte:
            try:
                ligne = json.loads(t)
            except ValueError:
                continue
            if ligne.get("sorte") == "demarrage" or (sorte and ligne.get("sorte") != sorte):
                continue
            lignes.append(ligne)
    lignes.sort(key=lambda x: x.get("quand", ""), reverse=True)
    compte = {"ecriture": 0, "sortie_refusee": 0, "nom_refuse": 0}
    for x in lignes:
        if x.get("sorte") in compte:
            compte[x["sorte"]] += 1
    return {"lignes": lignes[:max(1, min(limite, 2000))], "compte": compte}


@app.get("/api/applis/{ident}/sortie")
def sortie_appli(ident: str, lignes: int = 300):
    """0.1.4 : la fin du journal du processus de l'appli simulée (erreurs Python, « Internal Server Error »…),
    pour comprendre une erreur 500 sans aller chercher le fichier sur le NAS."""
    connu(ident)
    chemin = g().dossier(ident) / "sortie.log"
    try:
        texte = chemin.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        texte = []
    fin = texte[-max(20, min(lignes, 3000)):]
    erreurs = sum(1 for t in texte if t.startswith("Traceback") or "Exception in ASGI application" in t)
    return {"appli": ident, "lignes": fin, "total": len(texte), "erreurs": erreurs}


# ================================================================ autotest, réglages, synthèse

@app.get("/api/autotest")
def lire_autotest():
    return ETAT.get("autotest") or {}


@app.post("/api/autotest")
async def relancer_autotest():
    return await asyncio.to_thread(_faire_autotest)


@app.get("/api/reglages")
def lire_reglages():
    # `noms` : la table des libellés, la même que celle du Journal ; un réglage secret n'y serait que {"regle", "fin"} (il n'y en a pas)
    return {"reglages": ETAT["reglages"].vue(), "noms": REGLAGES_LIBELLES}


@app.put("/api/reglages")
def changer_reglages(corps=Body(...)):
    if not isinstance(corps, dict):
        raise HTTPException(400, "Réglages attendus sous la forme {clé: valeur}.")
    reglages = ETAT["reglages"]
    corps, refus = _borner(corps)                          # tout est validé avant d'écrire : un refus ne change rien
    if refus:
        cle, phrase = next(iter(refus.items()))
        return JSONResponse({"detail": phrase, "champ": cle}, status_code=400)
    try:
        avant, apres = reglages.changer_avec_avant(corps)
    except maison.ValeurRefusee as exc:
        return JSONResponse({"detail": f"Valeur refusée : {exc}.", "champ": exc.champ}, status_code=400)
    except (TypeError, ValueError) as exc:
        raise HTTPException(400, f"Valeur refusée : {exc}.") from exc
    _noter_reglages(avant, apres)
    return {"reglages": reglages.vue()}


# ================================================================ état du dossier de données (0.11.0)

@app.get("/api/etat")
def etat():
    return {"donnees_ecriture": bool(ETAT.get("donnees_ecriture")), "lecture_seule": False}


# ================================================================ journal des versions (0.11.0)

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"    # dans l'image : /app/CHANGELOG.md (Dockerfile)


@app.get("/api/changelog")
def changelog():
    """Les 10 dernières versions (Markdown brut, jamais d'HTML) : {"version", "versions": [{version, date, titre, texte}]}."""
    return {"version": __version__, "versions": maison.lire_changelog(cfg().changelog or CHANGELOG, 10)}


@app.get("/api/synthese")
def synthese():
    from .processus import memoire_mo
    import os
    vivantes = [g().etat(a) for a in g().applis if g().etats[a].vivant()]
    return {"version": __version__, "en_service_secondes": int(time.monotonic() - ETAT["demarrage"]),
            "memoire_bac_mo": round(memoire_mo(os.getpid())),
            "memoire_applis_mo": sum(x["memoire_mo"] for x in vivantes),
            "embarquees": [{"id": a.id, "nom": a.nom, "version": a.version, "depot": a.depot, "sha": a.sha[:7],
                            "port": a.port, "installee": g().source(a.id).is_dir()} for a in g().applis.values()],
            "versions": [{"nom": APPLI, "version": __version__},
                         {"nom": "Python", "version": platform.python_version()},
                         {"nom": "FastAPI", "version": version_paquet("fastapi")},
                         {"nom": "Uvicorn", "version": version_paquet("uvicorn")}],
            "carnet_relie": bool(cfg().carnet_url and cfg().carnet_jeton),
            "le": datetime.now().astimezone().isoformat(timespec="seconds")}


# ================================================================ sauvegarde (contrat 1)

@app.get("/externe/sauvegarde")
def externe_sauvegarde(request: Request):
    acceptes = maison.jetons()
    if not acceptes:
        raise HTTPException(404, "Not Found")
    if not maison.jeton_valide(maison.jeton_propose(request.headers), acceptes):
        raise HTTPException(401, "Jeton commun manquant ou invalide.")
    return maison.sauvegarde(APPLI, __version__, ETAT["reglages"].publics(), exclus=EXCLUS_SAUVEGARDE)


def _demander_anneau(le: str = "") -> dict:
    """Demande à l'Anneau ; ses pannes deviennent des messages clairs (404 rien à restaurer, 503 injoignable)."""
    if le:
        try:
            if not JOUR.match(le):
                raise ValueError(le)
            date.fromisoformat(le)                                # « 2026-13-45 » a la bonne forme mais n'est pas une date
        except ValueError as exc:
            raise HTTPException(400, "Date attendue sous la forme AAAA-MM-JJ.") from exc
    try:
        reponse = maison.lire_sauvegarde(APPLI, le, lire=ETAT.get("lire_anneau"))
    except Exception as exc:                                  # noqa: BLE001 — urllib, réseau, JSON…
        if getattr(exc, "code", None) == 404:
            raise HTTPException(404, "L'Anneau n'a aucune sauvegarde du Bac à sable"
                                     f"{' le ' + historique.date_courte(le) if le else ''}.") from exc
        raise HTTPException(503, "L'Anneau ne répond pas : restauration impossible pour l'instant "
                                 f"({exc.__class__.__name__}).") from exc
    if not isinstance(reponse, dict):
        raise HTTPException(503, "Réponse de l'Anneau illisible.")
    if le and not isinstance(reponse.get("reglages"), dict):
        raise HTTPException(404, f"L'Anneau n'a aucune sauvegarde du Bac à sable le {historique.date_courte(le)}.")
    return reponse


@app.get("/api/restaurer")
def restaurer_voir(le: str = ""):
    if not le:
        dates = _demander_anneau().get("dates") or []
        return {"dates": [d for d in dates if isinstance(d, str)]}
    sauve = _demander_anneau(le)
    return {"le": le, "version": sauve.get("version", ""),
            "differences": maison.differences(ETAT["reglages"].publics(), sauve["reglages"], EXCLUS_SAUVEGARDE)}


@app.post("/api/restaurer")
def restaurer(corps: dict = Body(...)):
    le = str(corps.get("le", ""))
    if not le:
        raise HTTPException(400, "Choisis la date de la sauvegarde à restaurer.")
    sauve = _demander_anneau(le)
    reglages = ETAT["reglages"]
    avant: dict = {}                           # valeurs d'avant, prises sous le verrou à chaque changement
    appliques, ignores = [], []
    for d in maison.differences(reglages.publics(), sauve["reglages"], EXCLUS_SAUVEGARDE):
        valeur, refus = _borner({d["cle"]: d["sauve"]})
        if refus:
            ignores.append(d["cle"])          # hors des bornes de l'écran : écartée, jamais écrite
            continue
        try:
            d_avant, _ = reglages.changer_avec_avant(valeur)
            avant.setdefault(d["cle"], d_avant[d["cle"]])
            appliques.append(d["cle"])
        except (TypeError, ValueError):
            ignores.append(d["cle"])          # valeur d'une ancienne version qui n'a plus le bon type
    journal.warning("réglages restaurés depuis la sauvegarde du %s : %s", le, ", ".join(appliques) or "aucun")
    if appliques:
        apres_tout = reglages.tout()
        _noter_reglages(avant, {k: apres_tout[k] for k in appliques},
                        f"Réglages restaurés depuis la sauvegarde du {historique.date_courte(le)}")
    return {"le": le, "appliques": appliques, "ignores": ignores, "reglages": reglages.vue()}


# ================================================================ Journal commun (0.11.0)
# AVANT la route qui sert l'interface (adresse fourre-tout), APRÈS la garde.
historique.monter(app, _session_ok, exiger_ecriture)


# ================================================================ interface

PREFIXES_MACHINE = ("api", "ha", "externe")   # socle 0.12.5 : adresses lues par des programmes, jamais la page d'accueil


@app.get("/{chemin:path}")
def interface(chemin: str):
    # socle 0.12.5 : une adresse de programme inconnue répond 404 en JSON. Avant, elle recevait index.html en 200 :
    # l'écran n'arrivait pas à lire le JSON et restait sur « Lecture… » (audit du 12/12/2026).
    if chemin.split("/", 1)[0] in PREFIXES_MACHINE:
        raise HTTPException(404, "Adresse inconnue.")
    statique: Path = cfg().static
    fichier = (statique / chemin).resolve() if chemin else None
    if fichier and fichier.is_file() and statique.resolve() in fichier.parents:
        return FileResponse(fichier)
    index = statique / "index.html"
    if index.is_file():
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
    return JSONResponse({"detail": "Interface non compilée."}, status_code=404)
