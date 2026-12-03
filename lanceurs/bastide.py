"""Lanceur de Bastide dans le Bac à sable (0.5.0, faux services 0.6.0).

Usage : python lanceurs/bastide.py <dossier> <port>   (lancé dans le code source de Bastide, /applis/bastide/src)

Le dépôt de Bastide n'a pas de serveur de démonstration : ce lanceur démarre la vraie appli (uvicorn, base SQLite dans
le dossier du Bac à sable) et charge son jeu d'essai au démarrage.
- mot de passe : BAS_MOT_DE_PASSE (le relais s'en sert pour se connecter seul) ;
- jeu d'essai : inventé par Bastide elle-même (`app/seed.py`, routes POST/DELETE /api/demo), chargé après le démarrage
  de l'appli si la base n'a encore aucun bien (jamais par-dessus des biens saisis à la main) ; « Remettre la maison à
  zéro » vide le dossier, le jeu d'essai revient au démarrage suivant ;
- garde du volume : BASTIDE_MONTAGE_ATTENDU=non et BASTIDE_PREMIERE_INSTALLATION=oui (variables de la vraie appli,
  posées par `applis.yaml`) : le dossier du Bac à sable n'est pas un volume chiffré, la marque est posée au démarrage ;
- 0.6.0, Bastide 1.3.0 (lecture des documents) : trois FAUX services en HTTP local, lancés dans ce processus
  (`bastide_faux.py`, ports libres de 127.0.0.1, les seuls que la garde laisse joindre) et branchés comme dans la vraie
  stack, par les réglages que lisent BASTIDE_OLLAMA_URL, BASTIDE_OLLAMA_MODELE, BASTIDE_HA_URL,
  BASTIDE_HA_WEBHOOK_REVEIL, PAPERLESS_URL et BASTIDE_PAPERLESS_JETON : un faux Ollama (qwen2.5:7b), un faux webhook de
  réveil de Home Assistant (accepte, ne fait rien), un faux Paperless avec UN document de démonstration (offre de prêt
  inventée) rangé en pièce du bien loué : « Lire » aboutit en simulation. Rien ne sort : la garde refuse tout le reste ;
- carnet, Gmail et Dîme restent ABSENTS : aucune adresse, aucun jeton (les fiches « Connexion » les disent non réglés),
  tâches de fond coupées (ni boucle Gmail, ni file Paperless, ni purge) SAUF le fil des lectures, relancé ici (sans lui
  « Lire » resterait « en cours »). Par précaution, si un appel vers carnet ou Gmail partait quand même, il tomberait sur
  un faux transport qui répond 503 (httpx.MockTransport : rien ne sort, la garde note l'écriture) ;
- aucun lien branché : Bastide n'appelle aucune autre appli simulée (pas de carnet ni de Dîme simulés ici) ;
- l'annuaire de l'Anneau (MAISON_ANNEAU_URL) est le faux annuaire du Bac à sable, jamais celui de la vraie stack.
"""
from __future__ import annotations

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import uvicorn

sys.path.insert(0, os.getcwd())

from app import db, main, seed  # noqa: E402  (le code de Bastide, répertoire courant)
from app.api.commun import aujourdhui  # noqa: E402
from app.config import Config  # noqa: E402
from app.modeles import Bien, Piece  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

import bastide_faux  # noqa: E402  (à côté de ce lanceur : python lanceurs/bastide.py met son dossier dans sys.path)

SERVICES_ABSENTS = ("carnet", "gmail")


def _oui(nom: str, defaut: bool) -> bool:
    valeur = os.environ.get(nom, "").strip().lower()
    if not valeur:
        return defaut
    return valeur in ("oui", "yes", "true", "1")


def faux_transport() -> httpx.MockTransport:
    """Un service qui ne répond jamais : 503. Aucun appel ne quitte le processus."""
    return httpx.MockTransport(lambda requete: httpx.Response(503, json={"detail": "service absent du Bac à sable"}))


def charger_jeu_d_essai() -> list[int]:
    """Le jeu d'essai de Bastide, si la base n'a aucun bien, et la pièce de démonstration (offre de prêt inventée, document
    du faux Paperless) du bien loué. Rend les biens créés (liste vide : rien à faire)."""
    with db.session_de(main.ETAT["fabrique"]) as s:
        if s.scalar(select(func.count()).select_from(Bien)):
            return []
        biens = seed.peupler(s, aujourdhui())
        s.add(Piece(bien_id=biens[0], paperless_id=bastide_faux.DOCUMENT_ID, rubrique="actes_propriete", type="autre",
                    titre=bastide_faux.TITRE_DOCUMENT))
        return biens


def lancer(dossier: Path, port: int) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    faux = bastide_faux.demarrer_tous()           # ports libres de 127.0.0.1, ouverts par ce processus (garde : permis)
    main.ETAT["cfg"] = Config(
        password=os.environ["BAS_MOT_DE_PASSE"], data=dossier, static=Path(main.__file__).parent / "static",
        attente_connexion=False, taches_fond=False,
        # faux services d'ici : adresses locales, jeton de démonstration (pas un secret), réveil par un faux webhook
        paperless_url=faux["paperless"].url, paperless_jeton=bastide_faux.JETON_DEMO,
        ollama_url=faux["ollama"].url, ollama_modele=bastide_faux.MODELE,
        ha_url=faux["ha"].url, ha_webhook_reveil=bastide_faux.IDENTIFIANT_WEBHOOK,
        # services absents : aucune adresse, aucun jeton (Dîme : porte /externe fermée)
        carnet_url="", carnet_jeton="", dime_jeton="",
        gmail_client_id="", gmail_client_secret="", gmail_refresh_token="", gmail_libelle="",
        montage_attendu=_oui("BASTIDE_MONTAGE_ATTENDU", False),
        premiere_installation=_oui("BASTIDE_PREMIERE_INSTALLATION", True))
    main.ETAT["transports"] = {nom: faux_transport() for nom in SERVICES_ABSENTS}
    main.ETAT["lire_anneau"] = lambda adresse, jeton, *a, **k: {"dates": []}      # pas de sauvegarde simulée

    # Le jeu d'essai est chargé juste après le démarrage de l'appli (base ouverte, migrations faites).
    d_origine = main.app.router.lifespan_context

    @asynccontextmanager
    async def avec_jeu_d_essai(app):
        async with d_origine(app) as etat:
            charger_jeu_d_essai()
            # tâches de fond coupées, sauf le fil des lectures (une lecture démarrée sans lui resterait « en cours »)
            fil = asyncio.create_task(main.ETAT["lectures"].boucle(main.ETAT["verrou"]))
            try:
                yield etat
            finally:
                fil.cancel()
                try:
                    await fil
                except (asyncio.CancelledError, Exception):      # noqa: BLE001
                    pass

    main.app.router.lifespan_context = avec_jeu_d_essai
    uvicorn.run(main.app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    lancer(Path(sys.argv[1]), int(sys.argv[2]))
