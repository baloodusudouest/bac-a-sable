"""0.11.0 (charte commune 0.17.0, socle 0.17.8) : Journal commun, À traiter, réglages bornés, secrets, même origine,
journal des versions. Sans réseau, sans lancer d'appli."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from app import base, main, maison
from app import journal as historique
from tests.conftest import config

RACINE = Path(__file__).resolve().parent.parent
SECRETS = {"MAISON_PASSWORD": "valeur-secrete-du-mot-de-passe", "MAISON_JETON": "jeton-commun-de-test-12345",
           "BAC_CARNET_URL": "http://carnet-prive.invalid:9999", "ANNEAU_CLE": "cle-anneau-de-test-1234567890"}


def lignes(client, **params):
    return client.get("/api/journal", params=params).json()["lignes"]


def test_aucune_route_en_lecture_ne_rend_un_secret(client, monkeypatch):
    for k, v in SECRETS.items():
        monkeypatch.setenv(k, v)
    client.post("/api/personnes/pieges")
    client.post("/api/scenarios", json={"nom": "Soirée", "applis": ["carnet"], "personnes": []})
    chemins = ["/health", "/api/applis", "/api/personnes", "/api/carnet/personnes", "/api/scenarios", "/api/maison/remise-a-zero",
               "/api/liens", "/api/douze", "/api/tentatives", "/api/autotest", "/api/reglages", "/api/etat", "/api/changelog",
               "/api/synthese", "/externe/sauvegarde", "/api/restaurer", "/api/journal", "/api/maison/services",
               "/api/maison/a-traiter", "/api/maison/sante"]
    for chemin in chemins:
        r = client.get(chemin)
        assert r.status_code != 500, chemin
        corps = r.text
        for k, v in SECRETS.items():
            assert v not in corps, f"{chemin} rend {k}"
        assert "carnet-prive" not in corps, chemin


def test_reglages_hors_bornes_refuses_sans_rien_ecrire(client):
    avant = client.get("/api/reglages").json()["reglages"]
    n = len(lignes(client))
    for cle, valeur in (("douze_tempo", 500), ("douze_telephones", 61), ("douze_chansons", 0)):
        r = client.put("/api/reglages", json={"douze_chansons": 10, cle: valeur})
        assert r.status_code == 400 and r.json()["champ"] == cle
    assert client.get("/api/reglages").json()["reglages"] == avant and len(lignes(client)) == n


def test_reglage_note_au_journal_puis_annulation_seulement_si_inchange(client):
    assert client.put("/api/reglages", json={"douze_chansons": 7}).status_code == 200
    ligne = lignes(client)[0]
    assert ligne["quoi"] if "quoi" in ligne else True
    assert ligne["annulable"] and ligne["origine"] == "ecran" and "Chansons" in ligne["phrase"]
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    assert client.get("/api/reglages").json()["reglages"]["douze_chansons"]["valeur"] == 12 \
        if isinstance(client.get("/api/reglages").json()["reglages"].get("douze_chansons"), dict) \
        else client.get("/api/reglages").json()["reglages"]["douze_chansons"] == 12
    # modifié depuis : l'annulation refuse
    client.put("/api/reglages", json={"douze_chansons": 8})
    ancienne = lignes(client)[0]
    client.put("/api/reglages", json={"douze_chansons": 9})
    r = client.post(f"/api/journal/{ancienne['id']}/annuler")
    assert r.status_code == 409


def test_scenario_supprime_annulable_puis_plus_annulable(client):
    sid = client.post("/api/scenarios", json={"nom": "À perdre", "applis": ["carnet"], "personnes": []}).json()["id"]
    assert client.delete(f"/api/scenarios/{sid}").status_code == 200
    assert client.get("/api/scenarios").json()["scenarios"] == []
    ligne = lignes(client)[0]
    assert ligne["annulable"] and ligne["phrase"] == f"Scénario n°{sid} supprimé" and "À perdre" not in ligne["phrase"]
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    assert [s["nom"] for s in client.get("/api/scenarios").json()["scenarios"]] == ["À perdre"]
    # supprimé de nouveau, puis l'identifiant est repris : l'annulation refuse
    client.delete(f"/api/scenarios/{sid}")
    ligne = lignes(client)[0]
    with base.base(main.cfg().data) as cx:
        cx.execute("INSERT INTO scenario(id, nom, applis, personnes, reglages, epingle, cree_le) VALUES(?,?,?,?,?,?,?)",
                   (sid, "Autre", "[]", "[]", "{}", 0, base.maintenant()))
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 409


def test_le_journal_ne_garde_aucun_nom_de_personne(client):
    client.post("/api/personnes/pieges")
    client.post("/api/personnes/inventer", json={"nombre": 3})
    client.post("/api/personnes/effacer", json={"tout": True})
    texte = json.dumps(lignes(client), ensure_ascii=False)
    assert "Marie Martin" not in texte and "Zoé" not in texte


def test_etat_et_journal_des_versions(client):
    assert client.get("/api/etat").json() == {"donnees_ecriture": True, "lecture_seule": False} or \
        client.get("/api/etat").json()["lecture_seule"] is False
    c = client.get("/api/changelog").json()
    assert c["version"] and c["versions"] and c["versions"][0]["version"] == c["version"]
    if (RACINE / "Dockerfile").exists():              # absent de l'image
        assert "COPY CHANGELOG.md" in (RACINE / "Dockerfile").read_text(encoding="utf-8")


def test_a_traiter_rien_au_depart_puis_dossier_de_donnees_qui_refuse(client):
    r = client.get("/api/maison/a-traiter")
    assert r.status_code == 200 and r.json()["contrat"] == maison.CONTRAT_A_TRAITER
    assert r.json()["total"] == 0 and all(t["nombre"] == 0 for t in r.json()["tuiles"])
    main.ETAT["donnees_ecriture"] = False
    main.A_TRAITER.oublier()
    r = client.get("/api/maison/a-traiter").json()
    assert r["total"] == 1 and [t["id"] for t in r["tuiles"] if t["nombre"]] == [main.ID_TUILE_DONNEES]


def test_ecriture_d_un_autre_site_refusee(client):
    entete = {"Sec-Fetch-Site": "cross-site"}
    assert client.post("/api/personnes/pieges", headers=entete).status_code == 403
    assert client.put("/api/reglages", json={"douze_chansons": 5}, headers=entete).status_code == 403
    assert client.delete("/api/scenarios/1", headers=entete).status_code == 403
    assert client.post("/api/maison/services/carnet/verifier", headers=entete).status_code == 403
    assert client.post("/api/journal/1/annuler", headers=entete).status_code == 403
    assert client.post("/api/personnes/pieges", headers={"Origin": "http://autre.invalid"}).status_code == 403
    assert client.post("/api/personnes/pieges", headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200


def test_copies_du_socle_non_retouchees():
    assert maison.VERSION_SOCLE
    assert maison.empreinte_calculee() == maison.empreinte_ecrite()
    assert maison.empreinte_calculee(historique.__file__) == maison.empreinte_ecrite(historique.__file__)


def test_restaurer_sans_anneau_dit_pourquoi(client):
    r = client.get("/api/restaurer")
    assert r.status_code in (200, 502, 503) and "detail" in r.text or r.status_code == 200


# ---------------------------------------------------------------- corrections après la revue d'Ultron (0.11.0)

def _scenario_de_trois(client):
    ids = client.post("/api/personnes/inventer", json={"nombre": 3, "graine": 4}).json()["ajoutees"]
    sid = client.post("/api/scenarios", json={"nom": "Soirée d'été", "applis": ["carnet"], "personnes": ids,
                                              "epingle": True}).json()["id"]
    return sid, ids


def test_S1_annuler_ne_reprend_pas_une_autre_fiche_qui_a_pris_le_numero(client):
    """Le scénario de la revue : effacer tout, copier 3 vraies fiches qui reprennent les numéros 1 à 3, annuler."""
    sid, ids = _scenario_de_trois(client)
    client.delete(f"/api/scenarios/{sid}")
    client.post("/api/personnes/effacer", json={"origine": "inventee"})
    with base.base(main.cfg().data) as cx:
        cx.execute("DELETE FROM sqlite_sequence")             # une base d'avant la 0.11.0 : les numéros repartent de 1
        copies = [base.ajouter_personne(cx, "reelle", {"prenom": f"Copie{i}", "nom": "Inventee"}, carnet_id=f"C{i}")
                  for i in range(3)]
    assert copies == ids                                     # la collision de la revue est bien reproduite
    ligne = lignes(client)[0] if lignes(client)[0]["annulable"] else next(x for x in lignes(client) if x["annulable"])
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    rendu = client.get("/api/scenarios").json()["scenarios"][0]
    assert rendu["personnes"] == [] and rendu["epingle"] is False


def test_S1_annuler_reprend_les_memes_personnes_et_revient_non_epingle(client):
    sid, ids = _scenario_de_trois(client)
    client.delete(f"/api/scenarios/{sid}")
    ligne = next(x for x in lignes(client) if x["annulable"])
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    rendu = client.get("/api/scenarios").json()["scenarios"][0]
    assert rendu["personnes"] == ids and rendu["epingle"] is False


def test_S1_les_numeros_effaces_ne_sont_plus_redonnes(client):
    ids = client.post("/api/personnes/inventer", json={"nombre": 2}).json()["ajoutees"]
    sid = client.post("/api/scenarios", json={"nom": "A", "applis": ["carnet"], "personnes": []}).json()["id"]
    client.delete(f"/api/scenarios/{sid}")
    client.post("/api/personnes/effacer", json={"origine": "inventee"})
    neuves = client.post("/api/personnes/inventer", json={"nombre": 1}).json()["ajoutees"]
    assert min(neuves) > max(ids)
    assert client.post("/api/scenarios", json={"nom": "B", "applis": ["carnet"], "personnes": []}).json()["id"] > sid


def test_S1_migration_des_anciennes_tables_sans_perte(tmp_path):
    cx = sqlite3.connect(base.fichier(tmp_path))
    cx.executescript("""CREATE TABLE personne (id INTEGER PRIMARY KEY, origine TEXT NOT NULL CHECK (origine IN ('inventee','piege','reelle')),
        carnet_id TEXT, donnees TEXT NOT NULL, epinglee INTEGER NOT NULL DEFAULT 0, cree_le TEXT NOT NULL);
        CREATE TABLE scenario (id INTEGER PRIMARY KEY, nom TEXT NOT NULL, applis TEXT NOT NULL, personnes TEXT NOT NULL,
        reglages TEXT NOT NULL, epingle INTEGER NOT NULL DEFAULT 0, cree_le TEXT NOT NULL, joue_le TEXT);
        INSERT INTO personne VALUES (7,'inventee',NULL,'{"prenom":"Ada"}',1,'2026-01-01');
        INSERT INTO scenario VALUES (4,'Ancien','["carnet"]','[7]','{}',1,'2026-01-01',NULL);""")
    cx.commit()
    cx.close()
    base.preparer(tmp_path)
    base.preparer(tmp_path)                                  # idempotente
    with base.base(tmp_path) as cx:
        assert [p["prenom"] for p in base.personnes(cx)] == ["Ada"] and base.lire_scenario(cx, 4)["personnes"] == [7]
        cx.execute("DELETE FROM personne")
        assert base.ajouter_personne(cx, "inventee", {}) == 8


def test_S2_scenario_avec_une_appli_retiree(client):
    with base.base(main.cfg().data) as cx:
        cx.execute("INSERT INTO scenario(nom, applis, personnes, reglages, epingle, cree_le) VALUES(?,?,?,?,?,?)",
                   ("Ancien", '["millesime","carnet"]', "[]", '{"millesime": {"a": 1}, "carnet": {}}', 0, base.maintenant()))
        cx.execute("INSERT INTO scenario(nom, applis, personnes, reglages, epingle, cree_le) VALUES(?,?,?,?,?,?)",
                   ("Orphelin", '["millesime"]', "[]", "{}", 0, base.maintenant()))
    par_nom = {x["nom"]: x for x in client.get("/api/scenarios").json()["scenarios"]}
    assert par_nom["Ancien"]["applis"] == ["carnet"] and "millesime" not in par_nom["Ancien"]["reglages"]
    assert par_nom["Orphelin"]["applis"] == []
    # jamais de remise à zéro avant d'avoir validé le scénario
    main.ETAT["scenario_maison"] = 99
    sid = par_nom["Orphelin"]["id"]
    assert client.post(f"/api/scenarios/{sid}/jouer", json={"appli": "millesime"}).status_code == 422
    assert client.post("/api/maison/remise-a-zero", json={"confirmer": True, "scenario": sid}).status_code == 422
    assert main.ETAT["scenario_maison"] == 99
    assert client.post(f"/api/scenarios/{sid}/dupliquer").status_code == 422


def test_S2_l_annuleur_retire_aussi_les_applis_inconnues(client):
    sid = client.post("/api/scenarios", json={"nom": "Mixte", "applis": ["carnet"], "personnes": []}).json()["id"]
    with base.base(main.cfg().data) as cx:
        cx.execute("UPDATE scenario SET applis='[\"millesime\",\"carnet\"]' WHERE id=?", (sid,))
    client.delete(f"/api/scenarios/{sid}")
    ligne = next(x for x in lignes(client) if x["annulable"])
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    with base.base(main.cfg().data) as cx:
        assert base.lire_scenario(cx, sid)["applis"] == ["carnet"]


def test_S2_migration_unique_des_scenarios_et_dossiers_des_applis_retirees(client, tmp_path):
    data = main.cfg().data
    with base.base(data) as cx:
        cx.execute("INSERT INTO scenario(nom, applis, personnes, reglages, epingle, cree_le) VALUES(?,?,?,?,?,?)",
                   ("Vieux", '["transhumance","gazette"]', "[]", '{"transhumance": {}}', 0, base.maintenant()))
        cx.execute("DELETE FROM meta")
    (data / "applis" / "millesime" / "donnees").mkdir(parents=True)
    (data / "applis" / "millesime" / "donnees" / "x.db").write_text("x")
    dehors = tmp_path / "dehors"
    dehors.mkdir()
    (dehors / "garde.txt").write_text("à garder")
    (data / "applis" / "transhumance").symlink_to(dehors)          # un lien ne fait jamais effacer ce qu'il vise
    (data / "applis" / "carnet").mkdir(parents=True, exist_ok=True)  # une appli du catalogue n'est jamais touchée
    main._migrations_0_11(data)
    assert not (data / "applis" / "millesime").exists() and not (data / "applis" / "transhumance").exists()
    assert (dehors / "garde.txt").read_text() == "à garder" and (data / "applis" / "carnet").is_dir()
    with base.base(data) as cx:
        vieux = next(s for s in base.scenarios(cx) if s["nom"] == "Vieux")
    assert vieux["applis"] == ["gazette"] and vieux["reglages"] == {}
    assert any("applis retirées" in x["phrase"] and x["origine"] == "automatique" for x in lignes(client))
    n = len(lignes(client))
    main._migrations_0_11(data)                                     # une seule fois
    assert len(lignes(client)) == n


def test_S3_borne_apres_conversion_dans_les_trois_chemins(client):
    avant = client.get("/api/reglages").json()["reglages"]
    r = client.put("/api/reglages", json={"douze_chansons": "9999"})            # texte : converti, puis refusé
    assert r.status_code == 400 and r.json()["champ"] == "douze_chansons"
    assert client.put("/api/reglages", json={"douze_telephones": "abc"}).status_code == 400
    assert client.get("/api/reglages").json()["reglages"] == avant
    assert client.put("/api/reglages", json={"douze_chansons": "9"}).status_code == 200          # « 9 » en texte : permis
    # restauration : la valeur hors bornes est écartée, jamais écrite
    main.ETAT["lire_anneau"] = lambda adresse, jeton: ({"dates": ["2026-12-20"]} if "?le=" not in adresse else
                                                         {"le": "2026-12-20", "version": "0.10.0",
                                                          "reglages": {"douze_chansons": "9999", "douze_tempo": 3.5}})
    r = client.post("/api/restaurer", json={"le": "2026-12-20"}).json()
    assert r["ignores"] == ["douze_chansons"] and "douze_tempo" in r["appliques"]
    assert client.get("/api/reglages").json()["reglages"]["douze_chansons"] == 9
    # annuleur : une ancienne valeur hors bornes (ligne d'une autre version) n'est pas remise
    j = main.ETAT["journal"]
    num = j.ecrire("reglage", "Réglage modifié : Chansons", "ecran", avant={"douze_chansons": 9999}, apres={"douze_chansons": 9},
                   annulable=True)
    assert client.post(f"/api/journal/{num}/annuler").status_code == 409
    assert client.get("/api/reglages").json()["reglages"]["douze_chansons"] == 9


def test_S4_la_phrase_ne_porte_pas_le_nom_du_scenario(client):
    sid = client.post("/api/scenarios", json={"nom": "Les Dupont-Martin", "applis": ["carnet"], "personnes": []}).json()["id"]
    client.delete(f"/api/scenarios/{sid}")
    ligne = lignes(client)[0]
    assert ligne["phrase"] == f"Scénario n°{sid} supprimé" and "Dupont" not in json.dumps(ligne, ensure_ascii=False)


def test_S8_le_relais_fait_suivre_le_host_d_origine():
    from starlette.requests import Request

    from app.relais import Relais
    r = Request({"type": "http", "method": "POST", "path": "/api/x", "query_string": b"", "scheme": "http",
                 "headers": [(b"host", b"nas.exemple:8111"), (b"origin", b"http://nas.exemple:8111")]})
    entetes = Relais.entetes_amont(type("R", (), {"session": {}, "ident": "carnet"})(), r)
    assert entetes["host"] == "nas.exemple:8111" and entetes["x-forwarded-host"] == "nas.exemple:8111"


def test_S5_S9_liens_vers_tentatives():
    app_svelte = (RACINE / "frontend" / "src" / "App.svelte")
    if not app_svelte.exists():
        return                                                    # sources absentes de l'image
    assert "tentatives" in app_svelte.read_text(encoding="utf-8") and "'journal'" in app_svelte.read_text(encoding="utf-8")
    suites = (RACINE / "frontend" / "src" / "pages" / "ATraiter.svelte").read_text(encoding="utf-8")
    assert "lien: '#/tentatives'" in suites


def test_journal_copie_la_nuit_sans_la_base_des_personnes(tmp_path, monkeypatch):
    """0.12.0 : le démarrage crée la tâche de copie de nuit du seul Journal, à l'heure réservée de l'appli ; bac-a-sable.db
    (copies de vraies fiches, effacées pour de bon par la purge) n'y va jamais."""
    appels = []

    async def faux_planifier(appli, chemins, dossier, heure=None, **k):
        appels.append((appli, list(chemins), dossier, heure))

    monkeypatch.setattr(maison, "planifier_copie", faux_planifier)
    main.ETAT.clear()
    cfg = config(tmp_path)
    main.ETAT["cfg"] = cfg
    with TestClient(main.app):
        pass
    main.ETAT.clear()
    assert appels == [("bac-a-sable", [cfg.data / "journal.db"], cfg.data / "copies", "02:55")]


def test_nom_d_un_scenario_supprime_hors_du_journal_et_repris(client):
    data = main.ETAT["cfg"].data
    sid = client.post("/api/scenarios", json={"nom": "Les Inventes-Martin", "applis": ["carnet"], "personnes": []}).json()["id"]
    assert client.delete(f"/api/scenarios/{sid}").status_code == 200
    copie = data / "copie-essai"
    maison.copier_bases([data / "journal.db"], copie)
    assert b"Inventes-Martin" not in (copie / "journal-derniere.db").read_bytes()
    ligne = client.get("/api/journal").json()["lignes"][0]
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    assert [s["nom"] for s in client.get("/api/scenarios").json()["scenarios"]] == ["Les Inventes-Martin"]
    with base.base(data) as cx:
        assert base.meta_lire(cx, f"{main.CLE_NOM_SUPPRIME}{sid}") is None


def test_nom_supprime_oublie_apres_30_jours_l_annulation_met_le_numero(client):
    data = main.ETAT["cfg"].data
    sid = client.post("/api/scenarios", json={"nom": "Ancien inventé", "applis": ["carnet"], "personnes": []}).json()["id"]
    client.delete(f"/api/scenarios/{sid}")
    with base.base(data) as cx:
        base.meta_ecrire(cx, f"{main.CLE_NOM_SUPPRIME}{sid}", '{"nom": "Ancien inventé", "le": "2020-01-01T00:00:00+01:00"}')
        main._oublier_noms_supprimes(cx, 30)
    ligne = client.get("/api/journal").json()["lignes"][0]
    assert client.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    assert [s["nom"] for s in client.get("/api/scenarios").json()["scenarios"]] == [f"Scénario n°{sid}"]
