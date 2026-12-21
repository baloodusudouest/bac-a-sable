"""0.9.0 (socle 0.12.5, audit du 12/12/2026) : le Bac à sable ouvert dans un vrai navigateur, comme les autres applis.

Chaque onglet sur PC, iPhone (390 px) et petit téléphone (360 px) : aucune erreur de page, aucune erreur ni
avertissement dans la console, aucun débordement horizontal. Sans appli embarquée (aucun réseau) : on vérifie
l'habillage du Bac à sable, pas les applis simulées (elles ont leurs propres tests d'écran).
Sautés si Playwright ou l'interface compilée manquent (la CI les installe : voir .github/workflows/tests.yml)."""
from __future__ import annotations

import json
import os
import re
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
ONGLETS = [("a-traiter", "À traiter"), ("applis", "Applis"), ("soiree", "Soirée"), ("personnes", "Personnes"),
           ("scenarios", "Scénarios"), ("tentatives", "Tentatives"), ("connexion", "Connexion"), ("reglages", "Réglages")]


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


# ---------------------------------------------------------------- 0.11.0 : charte commune 0.17.0

ORDRE_MENU = ["À traiter", "Applis", "Soirée", "Personnes", "Scénarios", "Tentatives", "Connexion", "Réglages"]


def api(adresse, methode, chemin, **kw):
    """Appel direct du serveur d'essai, avec un client à part (cookie de session propre)."""
    import httpx
    c = httpx.Client(base_url=adresse, headers={"Sec-Fetch-Site": "same-origin"})
    assert c.post("/api/connexion", json={"mot_de_passe": MOT_DE_PASSE}).status_code == 200
    r = c.request(methode, chemin, **kw)
    assert r.status_code < 300, r.text
    return r


def ouvrir_tactile(navigateur, adresse, taille="iphone"):
    ctx = navigateur.new_context(viewport=TAILLES[taille], has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(adresse + "/#/applis")
    page.fill("#mot-de-passe", MOT_DE_PASSE)
    page.click("button[type=submit]")
    page.get_by_role("heading", level=1).wait_for()
    return page


def maintenir(page, bouton, tactile=False):
    """Geste d'effacement : PC = appui prolongé ; écran tactile = « Supprimer » puis « Valider »."""
    if tactile:
        bouton.tap()
        page.wait_for_timeout(700)
        page.get_by_role("button", name="Valider").tap()
        return
    bouton.hover()
    page.mouse.down()
    page.wait_for_timeout(1800)
    page.mouse.up()


@pytest.mark.parametrize("taille", ["pc", "iphone"])
def test_ouvre_sur_applis_menu_dans_l_ordre_sans_surtitre(navigateur, adresse, taille):
    page, erreurs = ouvrir(navigateur, adresse, taille)
    page.get_by_role("heading", level=1, name="Applis").wait_for()
    assert page.url.endswith("#/applis")
    noms = page.get_by_role("navigation", name="Sections").get_by_role("link").evaluate_all(
        "(els) => els.map(e => (e.getAttribute('aria-label') || e.textContent).trim().replace(/,\\s*\\d+$/, ''))")
    assert noms == ORDRE_MENU, noms
    assert "Journal" not in noms
    assert page.locator("main p.uppercase, main .surtitre").count() == 0
    page.close()


def test_version_en_bas_du_rail_ouvre_le_journal_des_versions(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    bouton = page.get_by_role("button", name=re.compile(r"Nouveautés de la version"))
    bouton.wait_for()
    assert "Bac à sable" in bouton.inner_text() or "0.11" in bouton.inner_text()
    bouton.click()
    page.get_by_role("dialog").get_by_role("heading", level=2, name=re.compile(r"Nouveautés")).wait_for()
    page.keyboard.press("Escape")
    page.get_by_role("dialog").wait_for(state="hidden")
    assert erreurs == [], erreurs
    page.close()


def test_iphone_version_au_bas_de_reglages(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "iphone")
    page.goto(adresse + "/#/reglages")
    page.get_by_role("heading", level=1, name="Réglages").wait_for()
    bouton = page.get_by_role("main").get_by_role("button", name=re.compile(r"Nouveautés de la version"))
    bouton.wait_for()
    suivants = page.get_by_role("main").get_by_role("button", name="Se déconnecter")
    assert suivants.bounding_box()["y"] >= page.get_by_role("heading", name="État").bounding_box()["y"]
    page.close()


def test_applis_aucun_bouton_plein_ni_port(navigateur, adresse):
    """Le propriétaire (20/12/2026) : pas de bouton « Ouvrir » plein sur chaque ligne ; un bouton plein par bloc au plus."""
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.get_by_role("heading", level=1, name="Applis").wait_for()
    page.wait_for_load_state("networkidle")
    pleins = page.evaluate("""(app) => [...document.querySelectorAll('main button, main a')].filter(b => {
        const c = getComputedStyle(b).backgroundColor; return c === app }).map(b => b.textContent.trim())""",
                           "rgb(223, 146, 216)")
    assert len(pleins) <= 1, pleins
    assert not re.search(r"\b81(0\d|1\d|2[0-3])\b", page.get_by_role("main").inner_text()), "un port est affiché"
    page.close()


def test_a_traiter_vide_puis_copies(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.goto(adresse + "/#/a-traiter")
    page.get_by_role("heading", level=1, name="À traiter").wait_for()
    page.get_by_text("Rien à traiter.").wait_for()
    assert erreurs == [], erreurs
    page.close()


def test_reglages_blocs_dans_l_ordre_un_enregistrer_par_bloc(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.goto(adresse + "/#/reglages")
    page.get_by_role("heading", level=1, name="Réglages").wait_for()
    page.get_by_role("heading", level=2, name="État").wait_for()
    titres = [t.strip() for t in page.locator("main h2").all_inner_texts()]
    assert titres[0] == "La soirée simulée" and titres[-3:] == ["Restaurer les réglages", "Journal", "État"], titres
    assert page.get_by_role("button", name="Enregistrer").count() == 1
    assert page.get_by_role("button", name="Enregistrer").is_disabled()
    page.close()


def test_reglage_enregistre_puis_annule_depuis_le_journal(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.goto(adresse + "/#/reglages")
    champ = page.get_by_label("Chansons")
    champ.wait_for()
    avant = champ.input_value()
    champ.fill("9" if avant != "9" else "8")
    page.get_by_role("button", name="Enregistrer").click()
    page.get_by_text(re.compile(r"Chansons")).first.wait_for()
    annuler = page.get_by_role("button", name="Annuler", exact=True).first
    annuler.wait_for()
    annuler.click()
    page.wait_for_function("(v) => document.querySelector('input[inputmode], input[type=number]') && true", arg=avant)
    page.reload()
    page.get_by_label("Chansons").wait_for()
    assert page.get_by_label("Chansons").input_value() == avant
    assert erreurs == [], erreurs
    page.close()


@pytest.mark.parametrize("tactile", [False, True])
def test_suppression_de_scenario_par_bouton_maintenu_et_journal(navigateur, adresse, tactile):
    nom = "Scénario éphémère " + ("tactile" if tactile else "pc")
    api(adresse, "POST", "/api/scenarios", json={"nom": nom, "applis": ["carnet"], "personnes": []})
    if tactile:
        page = ouvrir_tactile(navigateur, adresse)
    else:
        page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.goto(adresse + "/#/scenarios")
    page.get_by_role("heading", level=1, name="Scénarios").wait_for()
    carte = page.locator("article, li, section", has_text=nom).last
    carte.wait_for()
    maintenir(page, carte.get_by_role("button", name="Supprimer"), tactile)
    page.get_by_text(nom).wait_for(state="detached")
    page.goto(adresse + "/#/reglages")
    page.get_by_text(re.compile(r"Scénario n°\d+ supprimé")).first.wait_for()
    assert not page.get_by_text(nom).count()
    page.close()


def test_personnes_dates_lisibles_et_effacement_maintenu(navigateur, adresse):
    api(adresse, "POST", "/api/personnes/pieges")
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.goto(adresse + "/#/personnes")
    page.get_by_role("heading", level=1, name="Personnes").wait_for()
    page.get_by_text("Marie Martin").first.wait_for()
    texte = page.get_by_role("main").inner_text()
    assert not re.search(r"\d{4}-\d{2}-\d{2}", texte), "date au format machine"
    assert re.search(r"12 mars 1980", texte)
    maintenir(page, page.get_by_role("button", name=re.compile(r"Tout effacer|Effacer celles-ci")).first)
    page.get_by_text("Marie Martin").first.wait_for(state="detached")
    assert erreurs == [], erreurs
    page.close()


def test_tentatives_en_phrases_sans_format_machine(navigateur, adresse):
    from app import main
    fichier = main.g().journal_appli("carnet")
    fichier.parent.mkdir(parents=True, exist_ok=True)
    with fichier.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"quand": "2026-12-20T10:15:00", "appli": "carnet", "sorte": "ecriture",
                            "service": "service-invente.example.org", "action": "POST /courriel", "taille": 120}) + "\n")
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.goto(adresse + "/#/tentatives")
    page.get_by_role("heading", level=1, name="Tentatives").wait_for()
    page.wait_for_load_state("networkidle")
    texte = page.get_by_role("main").inner_text()
    assert "aurait écrit chez un vrai service" in texte
    assert not re.search(r"\d{4}-\d{2}-\d{2}", texte) and not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-", texte)
    assert erreurs == [], erreurs
    page.close()


def test_connexion_une_fiche_par_service(navigateur, adresse):
    page, erreurs = ouvrir(navigateur, adresse, "pc")
    page.goto(adresse + "/#/connexion")
    page.get_by_role("heading", level=1, name="Connexion").wait_for()
    page.locator("main article").first.wait_for()
    assert page.locator("main article").count() == 1
    assert "carnet" in page.locator("main article").inner_text()
    page.close()


def luminance(rgb):
    def canal(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_contrastes_de_la_couleur_de_l_appli(navigateur, adresse):
    page, _ = ouvrir(navigateur, adresse, "pc")
    couleurs = page.evaluate("""() => {
        const lire = (v) => { const e = document.createElement('i'); e.style.color = `var(${v})`; document.body.append(e);
            const c = getComputedStyle(e).color.match(/\\d+/g).slice(0, 3).map(Number); e.remove(); return c }
        return {app: lire('--app'), texte: lire('--app-texte'), contraste: lire('--app-contraste'), carte: lire('--card')} }""")
    assert couleurs["app"] == [223, 146, 216]
    assert contraste(couleurs["texte"], couleurs["carte"]) >= 4.5
    assert contraste(couleurs["contraste"], couleurs["app"]) >= 4.5
    assert contraste(couleurs["app"], couleurs["carte"]) >= 3
    page.close()


def test_aucun_texte_de_taille_interdite_ni_confirm():
    """Contrôle statique : pas de text-sm/xs/base/lg, pas de confirm(), pas de {@html}, pas de bouton nu."""
    racine = Path(__file__).resolve().parents[1]
    if not (racine / "tools" / "controle_boutons.py").exists() or not (racine / "frontend" / "src").is_dir():
        pytest.skip("sources de l'interface absentes")
    from tools import controle_boutons
    assert controle_boutons.controler(racine) == []
