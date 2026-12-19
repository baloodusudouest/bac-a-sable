"""0.9.0 (socle 0.12.5, audit du 12/12/2026) : le Bac à sable ouvert dans un vrai navigateur, comme les autres applis.

Chaque onglet sur PC, iPhone (390 px) et petit téléphone (360 px) : aucune erreur de page, aucune erreur ni
avertissement dans la console, aucun débordement horizontal. Sans appli embarquée (aucun réseau) : on vérifie
l'habillage du Bac à sable, pas les applis simulées (elles ont leurs propres tests d'écran).
Sautés si Playwright ou l'interface compilée manquent (la CI les installe : voir .github/workflows/tests.yml)."""
from __future__ import annotations

import os
import shutil
import threading
import time
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
STATIQUE = Path(__file__).resolve().parents[1] / "app" / "static"
pytestmark = [pytest.mark.skipif(not (STATIQUE / "index.html").exists(),
                                 reason="interface non compilée (cd frontend && npx vite build)"),
              pytest.mark.skipif(bool(os.environ.get("BAC_ESSAI_APPLIS")),
                                 reason="essais de bout en bout dans l'image : l'écran est testé par la CI « interface »")]

from tests.conftest import MOT_DE_PASSE, config, port_libre  # noqa: E402

TAILLES = {"pc": {"width": 1366, "height": 900}, "iphone": {"width": 390, "height": 844},
           "petit": {"width": 360, "height": 740}}
ONGLETS = [("applis", "Applis"), ("soiree", "Soirée"), ("personnes", "Personnes"), ("scenarios", "Scénarios"),
           ("journal", "Journal"), ("connexion", "Connexion"), ("reglages", "Réglages")]


@pytest.fixture(scope="module")
def adresse(tmp_path_factory):
    import httpx
    import uvicorn

    from app import main
    main.ETAT.clear()
    main.ETAT["cfg"] = config(tmp_path_factory.mktemp("ecran"), static=STATIQUE)
    port = port_libre()
    serveur = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=serveur.run, daemon=True).start()
    for _ in range(200):
        try:
            if httpx.get(f"http://127.0.0.1:{port}/health", timeout=1).status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    serveur.should_exit = True
    main.ETAT.clear()


@pytest.fixture(scope="module")
def navigateur():
    with pw.sync_playwright() as p:
        chrome = os.environ.get("CHROME") or shutil.which("google-chrome")
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        yield b
        b.close()


def ouvrir(navigateur, adresse, taille):
    page = navigateur.new_page(viewport=TAILLES[taille])
    erreurs = []
    page.on("pageerror", lambda e: erreurs.append(f"exception : {e}"))
    page.on("console", lambda m: erreurs.append(f"console {m.type} : {m.text}") if m.type in ("error", "warning") else None)
    page.goto(adresse + "/#/applis")
    page.fill("#mot-de-passe", MOT_DE_PASSE)
    page.click("button[type=submit]")
    page.get_by_role("heading", level=1).wait_for()
    return page, erreurs


@pytest.mark.parametrize("taille", TAILLES)
def test_chaque_onglet_sans_erreur_ni_debordement(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille)
    for cle, titre in ONGLETS:
        page.goto(adresse + "/#/" + cle)
        page.get_by_role("heading", level=1, name=titre).wait_for()
        page.wait_for_load_state("networkidle")
        large = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert large <= 1, f"{cle} : débordement de {large} px"
    assert erreurs == [], erreurs
    page.close()


@pytest.mark.parametrize("taille", ["pc"])
def test_couleur_rose_craie(navigateur, adresse, taille):
    """0.9.0 : rose craie #df92d8 (le cyan lagon #5cc6d6 était trop près du socle et de Chambre noire)."""
    page, erreurs = ouvrir(navigateur, adresse, taille)
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--app').trim()") == "#df92d8"
    page.close()


@pytest.mark.parametrize("taille", TAILLES)
def test_liste_de_plus_de_5_elements_repliee_au_depart(navigateur, adresse, taille):
    """0.10.0 (socle 0.15.0) : Réglages › Applis embarquées (plus de 5 applis) est repliée au départ, s'ouvre au clic, se referme,
    et l'appli n'en garde aucune mémoire (rechargement : repliée de nouveau)."""
    page, erreurs = ouvrir(navigateur, adresse, taille)
    page.goto(adresse + "/#/reglages")
    page.get_by_role("heading", level=1, name="Réglages").wait_for()

    def liste():
        return page.locator("details[data-repliable]", has=page.locator("summary span.truncate", has_text="Applis embarquées")).first

    liste().wait_for()
    assert int(liste().locator("summary [aria-label$='éléments']").inner_text()) > 5
    assert not liste().evaluate("(d) => d.open")                                   # plus de 5 : repliée au départ
    liste().locator("summary").click()
    assert liste().evaluate("(d) => d.open")
    liste().get_by_role("listitem").first.wait_for(state="visible")
    assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
    liste().locator("summary").click()
    assert not liste().evaluate("(d) => d.open")
    liste().locator("summary").click()                                             # rouverte, puis rechargement : aucune mémoire
    page.reload()
    liste().wait_for()
    assert not liste().evaluate("(d) => d.open")
    assert erreurs == [], erreurs
    page.close()
