# Reprise — Bac à sable

Fichier à lire en premier dans une nouvelle session, et à mettre à jour à chaque fin de session, dans le même commit
que le code.

## État (24/12/2026) — 0.17.0 : Douze points 1.44.0

- `applis.yaml` : Douze points 1.44.0 (commit 15e9905, avant : 1.43.2), `Dockerfile` régénéré. Lanceur inchangé.
- **Jamais essayé sur la vraie installation** : construction de l'image, cœurs dans le dévoilement simulé.

## État (24/12/2026) — 0.16.0 : Douze points 1.43.2

- `applis.yaml` : Douze points 1.43.2 (commit 0fa26a4, avant : 1.42.0), `Dockerfile` régénéré.
- `lanceurs/douze_points.py` : `faux_home_assistant` lit `pays` et `jury` (contrat 2) et répond à la préparation par `lampes_pretes` (appel direct de `main.lumieres_pretes`, 1 s après).
- **Jamais essayé sur la vraie installation** : construction de l'image, dévoilement simulé avec le fond animé.

## État (23/12/2026) — 0.15.0 : Douze points 1.42.0

- `applis.yaml` : Douze points 1.42.0 (commit 7a700ef, avant : 1.37.0), `Dockerfile` régénéré. `lanceurs/douze_points.py` et `app/douze.py` inchangés (`pas_note` est toujours rendu par `/etat`, à 0,25).
- La musique du dévoilement et l'hymne ne sont pas embarqués : export et import de la configuration de Douze points.
- **Jamais essayé sur la vraie installation** : construction de l'image, dévoilement simulé en musique.

## État (23/12/2026) — 0.14.0 : Douze points 1.37.0

- `applis.yaml` : Douze points 1.37.0 (commit 3c53d27, avant : 1.33.1), `Dockerfile` régénéré. `lanceurs/douze_points.py` inchangé.
- L'IA du PC (accroche de l'invitation) n'est pas simulée : sans adresse Ollama, Douze points prend ses messages tout prêts.
- **Jamais essayé sur la vraie installation** : construction de l'image, arrivée simulée avec les logos (Jury ou Public, évènement).

## État (22/12/2026) — 0.13.0 : carnet 3.27.1, foyer de démonstration

- `applis.yaml` : carnet 3.27.1 (commit ead5fef), `Dockerfile` régénéré.
- `lanceurs/carnet.py` : `couple`, `marquer_foyer` — fiche `BAS-FOYER` pour le premier couple du scénario (`foyers.marquer` / `ajouter` de carnet, sans effet avec un carnet d’avant 3.27). Test : `test_le_couple_du_scenario_a_sa_fiche_foyer_dans_carnet` (demande `BAC_ESSAI_APPLIS`).
- Registre reste en 0.13.1 (la 0.14.0, qui connaît les foyers, n’est pas embarquée) : il ne lit que des personnes.
- **Jamais essayé sur la vraie installation** : construction de l’image, écran du foyer simulé.

## État (22/12/2026) — 0.12.0 : socle 0.18.1

- `maison.py`, `journal.py`, `lib/services/` rediffusés (`--journal`) ; bouton, appui maintenu, Journal recopiés du socle.
- Copie de nuit à `maison.heure_copie` (02:55) du **seul** `journal.db`. **Décidé** : `bac-a-sable.db` reste hors de la copie de nuit (elle peut tenir des copies de vraies fiches, que la purge efface pour de bon).
- Nom d’un scénario supprimé : hors du Journal, dans la table `meta` de `bac-a-sable.db` (30 jours).
- Carnet 3.27.0 (fiches Foyer) : à embarquer plus tard (3.26.0 épinglé) ; rien à adapter dans les lanceurs.
- **Jamais essayé sur la vraie installation.**

## État (21/12/2026) — 0.11.0 : **charte commune 0.17.0, socle 0.17.8**, onze applis aux versions du 21/12/2026 (Anneau 0.26.0, carnet 3.26.0, Chambre noire 1.2.1, Comptoir 0.11.0, Douze points 1.33.1, Gazette 0.37.1, Kit d'urgence 2.10.0, Scriptorium 0.10.0, Sillage 0.31.0, Bastide 2.4.0 par ghcr, Registre 0.13.1). **Millésime, Transhumance et Éphéméride retirées** (fondues dans Chambre noire 1.0.0) : ports 8117, 8120, 8121 libres, plage publiée 8110-8123 inchangée, 33 flux (`docs/flux-maison.json` refait depuis la carte du coffre du 21/12/2026 par `.github/scripts/carte.py` du coffre). Menu : À traiter, Applis (écran d'ouverture, écrit dans `frontend/src/lib/config.js` et `docs/dossier.md`), Soirée, Personnes, Scénarios, **Tentatives** (ancien « Journal », route `/api/tentatives`), Connexion, Réglages ; **Journal commun** dans Réglages (`app/journal.py`, `journal.db`, annuleurs `reglage` et `scenario-supprime`). `lanceurs/carnet.py` : `FauxGramps` (service « arbre ») remplace `FauxTreemich` (carnet 3.23, Racines). Effacer = `BoutonMaintenu` + ligne au Journal. Tests : `tests/test_charte_017.py`, `tests/test_controle_boutons.py`, `tests/test_ecran.py` réécrit ; essai de bout en bout avec les onze applis (`BAC_ESSAI_APPLIS`, code des dépôts sans interface bâtie, dépendances installées par `pip install --target <appli>/site`) : vert. **Avant la CI de l'image** : publier les commits épinglés (étiquettes déjà présentes dans les dépôts distants) et vérifier que `ghcr.io/baloodusudouest/bastide:2.4.0` existe et est lisible par `bac-a-sable`. Jamais essayé sur la vraie installation : construction de l'image, rail et appui maintenu sur appareils réels, interfaces bâties des applis simulées.

## État (19/12/2026) — 0.10.0 : listes repliables (`Repliable` du socle 0.15.0 : ouvertes jusqu'à 5 éléments, repliées au-delà, aucune mémoire) sur Réglages et Soirée ; laissées telles quelles : navigation et onglets, grilles de cartes (Applis, Scénarios, Personnes inventées ou copiées, téléphones de la soirée en maquettes), Journal (liste principale de l'écran), recherche et choix de fiches carnet (cases à cocher), boutons de choix d'applis et de personnes d'un scénario, listes du guide d'un service. Test : `test_liste_de_plus_de_5_elements_repliee_au_depart`. Applis embarquées inchangées. Jamais essayé sur la vraie installation : l'affichage sur PC et iPhone réels.

## État (12/12/2026) — 0.9.1 : L'Anneau 0.22.6 embarqué (famille Hôte, pictogramme « clé » ; `applis.yaml` commit 99029fe, `Dockerfile` régénéré). 69 verts ici (sans `BAC_ESSAI_APPLIS`) ; la CI de l'image rejoue le bout en bout. Jamais essayé sur la vraie installation.

## État (12/12/2026) — 0.9.0 : applis embarquées aux versions du 12/12/2026 (carnet 3.12.0, Douze points 1.22.1, Registre 0.6.2, Gazette 0.33.1, Sillage 0.28.1, Bastide 1.11.2, Scriptorium 0.8.5, Comptoir 0.8.4, Chambre noire 0.11.2, Millésime 2.16.4, Éphéméride 3.4.1) ; couleur rose craie `#df92d8` ; tests d'écran (`tests/test_ecran.py`, job « interface ») ; garde du socle 0.12.5. Bout en bout avec les applis non rejoué ici (`BAC_ESSAI_APPLIS` non construit dans cette session) : la CI de l'image le fait. Jamais essayé sur la vraie installation.

## État (12/12/2026) — 0.8.0 : carnet 3.11.0, Douze points 1.22.0, Gazette 0.33.0, Sillage 0.28.0 ; **Registre 0.6.0 embarqué** (port 8123, plage **8110-8123**, `lanceurs/registre.py` branché : séjours des personnes inventées, annonces à la Gazette et à carnet, Sillage coupé, `CarnetFiltre` pour « Nouveau séjour ») ; **lieux inventés** dans `lanceurs/carnet.py` (`faux_nominatim`, `CENTRES`, `_rue`, fiche `BAS-HOTE` « Chez nous » en Ma fiche, `lieux.calculer` au démarrage). Table `liens:` : 39 flux (Bastide et Registre ajoutés), 8 liens branchés. 75 verts ici avec `BAC_ESSAI_APPLIS` (carnet, Douze points, Gazette, Registre construits localement). **À faire par Julien** : stack `8110-8123:8110-8123` (et pare-feu si listé). Jamais essayé : vraie installation.

## État (06/12/2026) — 0.7.1 : Bastide 1.11.1 embarquée (commit 2e51b3b, `source: ghcr`) après ouverture par Julien de l'accès au paquet `bastide` pour `bac-a-sable` (lecture). La ligne « Bastide 1.11.1 plus tard » de la 0.7.0 est faite.

## État (06/12/2026) — 0.7.0 : toutes les applis à leur dernière version (L'Anneau 0.22.5, carnet 3.8.2, Douze points 1.20.0, Gazette 0.32.3, Scriptorium 0.8.4 ; `applis.yaml`, `Dockerfile` régénéré ; **Bastide reste en 1.3.0** : image `bastide:1.11.1` refusée par ghcr (403) à la construction du 06/12/2026, choix de Julien). Douze points : arrivées simulées (`Telephone.arrive`, `PUT …/arrivee` dans `_telephone`), faux Home Assistant (`lanceurs/douze_points.py` : `faux_home_assistant`, `brancher_faux_home_assistant`, `FAUX_HA_WEBHOOK`, notes par `sitecustomize.noter`), écran télé et télécommande (`/api/douze` : `lien_tele`, `lien_telecommande` ; `/api/douze/qr-telecommande.svg` ; section `[data-ecran-tele]` de `pages/Soiree.svelte`). 78 verts ici avec `BAC_ESSAI_APPLIS` (douze-points, carnet, gazette, bastide, anneau, scriptorium construits localement), PDF de la Gazette non essayé (Chromium absent). Jamais essayé : CI, vraie installation.
- **Bastide 1.11.1 plus tard** : vérifier l'accès du paquet `bastide` (Package settings › Manage Actions access : `bac-a-sable` en lecture) et que l'étiquette `1.11.1` existe, puis remettre version et sha dans `applis.yaml` (commit 2e51b3b), `tests/test_bastide.py`, et régénérer le `Dockerfile`. Le bout en bout avec le code 1.11.1 est vert ici (lanceurs inchangés).
- La télécommande simulée passe par le relais : le téléphone doit être connecté au Bac à sable (même adresse, port 8104 ; le cookie vaut pour tous les ports).

## État (03/12/2026) — 0.6.0 : Bastide 1.3.0 embarquée avec faux Ollama, faux webhook Home Assistant et faux Paperless (`applis.yaml` : commit a45eff5, `source: ghcr`, `lanceurs/bastide.py` + `lanceurs/bastide_faux.py`, `Dockerfile` régénéré). 63 verts ici, 66 avec Bastide 1.3.0 (`BAC_ESSAI_APPLIS`, appli seule) dont une lecture de démonstration de bout en bout. Jamais essayé : construction de l'image, CI, vraie installation.
- **Avant la CI** : publier l'image `ghcr.io/baloodusudouest/bastide:1.3.0` (CI de Bastide) et autoriser `bac-a-sable` à la lire (comme pour la 1.0.0).
- **Faux services** : trois serveurs HTTP en 127.0.0.1 lancés dans le processus de Bastide (ports libres ; la garde permet les ports ouverts par le processus lui-même). Adresses et jeton de démonstration posés dans la configuration par le lanceur, pas dans l'environnement : `BAS_PORTS` et les variables `*_URL` du Bac à sable ne changent pas. Le faux Ollama répond d'après le texte reçu (valeurs du document de démonstration, sinon chaînes vides) ; changer le document de `bastide_faux.py` = mettre à jour `VALEURS_DOCUMENT` (un test vérifie que chaque valeur est dans le texte).
- **Pièce de démonstration** posée par le lanceur avec le jeu d'essai (bien loué) ; « Lire » (offre de prêt) aboutit : taux proposé par l'IA en orange. « Chercher avec une IA » ne fait que des prompts à copier : rien à brancher.
- Le fil des lectures est relancé par le lanceur (les autres tâches de fond restent coupées). Dîme n'est pas embarquée (dépôt privé) : inchangée.
- Plage 8110-8122 et stack du coffre : inchangées depuis la 0.5.0. Aucune variable nouvelle dans `homelab yml` pour le Bac à sable.

## État (02/12/2026) — 0.5.0 : Bastide 1.0.0 embarquée (`applis.yaml` : commit 6b4ba23, `source: ghcr`, port **8122**, `lanceurs/bastide.py`, `Dockerfile` régénéré). 57 verts ici, 59 avec Bastide (`BAC_ESSAI_APPLIS`, appli seule). Jamais essayé : construction de l'image, vraie installation.
- **Dépôt privé** : l'image est copiée depuis `ghcr.io/baloodusudouest/bastide:1.0.0` (pas de git sans jeton). Avant la CI : publier cette image et autoriser `bac-a-sable` à la lire.
- **Plage 8110-8122** (elle était pleine) : mettre à jour la stack du coffre (`homelab.yml`, `Ports.md`, note Bac à sable, tuile) et le pare-feu éventuel.
- Bastide reste « encore en démo » : aucun lien (Paperless, carnet, Gmail, Dîme absents). Un faux carnet ou un faux Dîme pour Bastide : pas fait (il faudrait de nouveaux flux dans `docs/flux-maison.json`).

## État (28/11/2026) — 0.4.8 : applis embarquées aux versions du 28/11/2026 (`applis.yaml`, `Dockerfile` régénéré) ; 15 verts ici avec `BAC_ESSAI_APPLIS` (Éphéméride : exiftool absent ici). Jamais essayé sur la vraie installation.

## État (28/11/2026) — 0.4.7 : Gazette 0.31.5 embarquée (`applis.yaml` commit 62cdf96, `Dockerfile` régénéré) ; maison branchée rejouée ici avec Gazette 0.31.5, carnet 3.5.1, Douze points 1.14.2 (`BAC_ESSAI_APPLIS`), 10 verts. Jamais essayé sur la vraie installation.

## État (26/11/2026) — 0.4.6 : L'Anneau 0.20.0 embarqué (`applis.yaml` commit deda90b, `Dockerfile` régénéré) ; essai de démarrage par le relais vert ici (anneau seul, `BAC_ESSAI_APPLIS`). Jamais essayé sur la vraie installation.

## État (23/11/2026) — 0.4.5 : applis embarquées aux versions du 23/11/2026 (`applis.yaml`, `Dockerfile` régénéré par `tools/dockerfile.py`) ; maison branchée rejouée ici avec carnet 3.5.1, Douze points 1.14.2, Gazette 0.30.2 (`BAC_ESSAI_APPLIS`), 9 verts. Jamais essayé sur la vraie installation.

## État (23/11/2026) — 0.4.4 : listes déroulantes lisibles en sombre (`frontend/src/app.css`, bloc « Listes déroulantes (socle 0.12.2) » : `select option, select optgroup` aux couleurs `--popover`). Jamais essayé sur la vraie installation.

## État (22/11/2026, suite)

- **0.4.3 (22/11/2026)** : L'Anneau 0.18.0 embarqué (applis à mettre à jour dans « À faire quand tu veux » ; dans la démonstration, faux registres en mémoire, rien ne sort). Le faux Immich commun devient 0.4.4. **Jamais essayé sur la vraie installation.**
- **0.4.2 (22/11/2026)** : barre d'onglets collée en bas sur iPhone (`frontend/src/App.svelte`), toutes les applis embarquées aux versions du lot « barre collée en bas » (voir CHANGELOG). Le faux Immich commun devient 0.4.3. **Jamais essayé sur la vraie installation.**

## État (22/11/2026)

- **0.4.1 (22/11/2026)** : L'Anneau 0.17.2, Douze points 1.14.0, Gazette 0.30.0 embarqués (demande de Julien : appliquer au Bac à sable les mises à jour du coffre). Lanceurs inchangés ; `docs/flux-maison.json` retiré de la carte (aucun flux nouveau). Le faux Immich commun, prévu « 0.4.1 », devient 0.4.2. **Jamais essayé sur la vraie installation.**

- **0.4.0 (20/11/2026) « la maison branchée »** : liens entre applis simulées (table `liens:` d'`applis.yaml`, copie
  figée `docs/flux-maison.json`), jeton simulé, faux annuaire de l'Anneau (127.0.0.1:9104), garde par appli, cascade,
  activité propagée, limite de mémoire de toute la maison (2,4 Go), remise à zéro de la maison avec verrou, lanceur de
  la Gazette (carnet et Douze points simulés, personnes inventées seulement), Chromium de la Gazette restreint (proxy
  mort, `<-loopback>`), badge « encore en démo ». Test de livraison vert ici (soirée Portugal, Pologne, Moldavie…
  clôturée → numéro de la Gazette avec ces pays, les invités inventés, leurs commentaires ; aucune copie de vraie
  fiche) ; écrans PC et iPhone vérifiés (aucune erreur de page, aucun débordement). Dossier `docs/ajout-0.4.0.md`,
  conseil `docs/conseil-0.4.0.md`. **Jamais essayé sur la vraie installation** : ni la cascade ni la limite de mémoire
  sur le NAS (mesure réelle de Chromium), ni un vrai iPhone sur la soirée clôturée, ni la copie de vraies fiches suivie
  jusqu'à la Gazette avec le vrai carnet.
- **0.3.3 (20/11/2026)** : Douze points 1.11.0 embarqué.
- **0.3.2 (20/11/2026)** : Douze points 1.10.3 embarqué.
- **0.3.1 (20/11/2026)** : Millésime 2.16.0 embarqué.
- **0.3.0 (20/11/2026)** : toutes les applis embarquées aux versions du chantier « fiches Connexion » (voir CHANGELOG) ; socle 0.11.1.
- **0.2.0** (20/11/2026) : écran « Connexion » commun (contrat 3, socle 0.11.0, `simule` vrai) avec une fiche, carnet
  (le seul vrai lien) ; Douze points 1.10.1 embarqué (commit b6830c9 ; soirée de bout en bout rejouée ici, verte).
  `ANNEAU_CLE` dans compose. Attention : le Bac à sable n'est pas sur le réseau de la stack, l'Anneau doit le lire par
  l'adresse du NAS (port 8104). Jamais essayé sur la vraie installation.
- **0.1.6** (20/11/2026) : Douze points 1.7.1 (erreurs 500 « database is locked » corrigées) ; garde : `_taille()`
  lit `content-length` au lieu du corps (un envoi en flux vers un faux service échouait). Jamais essayé sur la vraie
  installation.
- **0.1.3** (19/11/2026) : Douze points 1.6.2 embarqué ; son lanceur branche le faux Immich des tests de Douze points
  (`tests/test_photos_16.FauxImmich`, clé `cle-de-test`), d'où l'icône 📷 et « Immortaliser ». Repli sur un faux
  minimal si ce module manque (dépôt plus ancien).
- **0.1.5** (19/11/2026) : Douze points 1.7.0 ; pages invité de Douze points relayées sans la session de l'hôte
  (`relais.page_invite`, d'après le chemin `/invite/…` ou le `Referer`).
- **0.1.4** (19/11/2026) : Journal › « Erreurs de l'appli » (`/api/applis/{appli}/sortie`) ; message clair sous un
  téléphone en erreur. **Ouvert** : erreurs 500 de Douze points 1.6.2 sur `/invite/…/api/prenom` et `/api/note` vues
  sur le NAS (5 téléphones sur 7), pas reproduites ici ; lire la cause dans ce nouvel écran.
- **0.1.2** (19/11/2026) : filigrane « BAC À SABLE — <appli> <version> — simulation » sur tous les écrans (relais pour
  les applis simulées, `Filigrane.svelte` pour l'écran du Bac à sable). Les deux dessins doivent rester pareils.
- **0.1.1** (19/11/2026) : journal du conteneur lisible (relais sans `log_config`, ligne « prêt » avec l'autotest).
  Premier démarrage sur le NAS vu dans les journaux de Julien : conteneur lancé (UID 1026), avertissements
  « Invalid HTTP request received » = accès en https à un port http.
- **0.1.0** : première version (voir `CHANGELOG.md`, `docs/dossier.md`). Port 8104 (écran), 8110-8121 (applis ; 8110-8122 depuis la 0.5.0).
- Testé ici : API, garde, personnes (20 essais sans réseau) ; bout en bout avec de vrais processus pour carnet,
  Douze points, Sillage, Comptoir (soirée complète : 4 téléphones notent et envoient ; carnet reçoit les personnes
  du scénario ; relais : cookies protégés, reconnexion après « Se déconnecter »). Écrans vérifiés sur PC et
  iPhone (aucune erreur de page, aucun débordement).
- **CI verte le 19/11/2026** : image `0.1.0` publiée ; dans l'image, 35 essais sur 35 (les 12 applis démarrent et
  s'ouvrent par le relais, soirée Douze points, carnet) ; conteneur démarré, autotest « coupure » vert.
- **Jamais essayé** : l'installation sur le NAS (service ajouté à la stack du coffre le 19/11, pas encore déployé ;
  réseau `bac-a-sable` en 192.168.96.0/20, absent du pare-feu de DSM), la copie depuis le vrai carnet, un vrai
  iPhone sur la soirée simulée, Chromium de Gazette derrière le proxy inexistant.

## Prochaine étape

1. Paquet ghcr `bac-a-sable` : le rendre public si Portainer ne peut pas le tirer (paquet neuf, privé par défaut).
2. Installer sur le NAS (stack), lancer l'autotest avec `BAC_AUTOTEST` (adresses réelles de la maison).
3. **0.4.4** : faux Immich commun (service à part sous la garde, son journal, tests de contrat rejouant les faux Immich
   des dépôts) ; ajouter son port à `ports_permis` ; les photos des duos de Douze points arrivent alors dans la Gazette.
4. **0.4.x** : un lanceur par appli restante (Sillage, Millésime, Chambre noire, Kit, Comptoir, Scriptorium,
   Transhumance, Éphéméride) ; chaque nouveau lanceur branche ses liens (rien d'autre à changer : `liens:` les porte
   déjà, la variable devient obligatoire dans son lanceur).
5. **0.5.0** : page « Liens », voyants verts des fiches « Connexion » entre applis simulées, instantanés nommés,
   répétition générale.

## Décisions tranchées

- Image `latest`, mise à jour par Watchtower la nuit (Julien, 19/11/2026 ; avant : version figée dans la stack).

- Une seule appli commune, aucune appli en service modifiée (seule exception : lien dans les Réglages de l'Anneau).
- Applis lancées depuis les lanceurs de démonstration de leurs dépôts (ils coupent les tâches de fond et branchent
  les faux services) ; lanceurs écrits ici pour carnet (personnes du scénario) et Douze points (pas de démo).
- 0.4.0 : lanceur écrit ici pour la Gazette ; copies de vraies fiches jamais montrées à la Gazette simulée (arbitrage
  de Julien, liste blanche) ; Chromium restreint par ses propres réglages de proxy (choix fait en codant) ; une seule
  remise à zéro pour toute la maison ; faux Immich commun reporté à la 0.4.1 (conseil).
- Un environnement Python par appli (`/applis/<appli>/site`) : leurs versions épinglées se contredisent.
- Anneau simulé sans connexion : le relais tient les sessions, jamais le navigateur.
- Millésime sur ses faux services (âges inventés) : on teste les écrans, pas la datation.

## Pièges

- 0.4.0 : une appli simulée qui doit joindre une autre passe par un **lien branché** (`liens:`) ; sinon la garde
  refuse le port (journal : « sortie refusée 127.0.0.1:<port> »). Les adresses de l'annuaire sont celles du relais
  vues par le navigateur : une appli qui s'en servirait côté serveur est refusée (normal).
- 0.4.0 : la Gazette simulée ne voit que les fiches « BAS-<id> » des personnes inventées ou pièges du scénario : sans
  scénario joué, elle est vide (exprès). Un invité de Douze points ajouté à la main (prénom tapé, pas de fiche de
  carnet) n'apparaît pas dans la Gazette.
- 0.4.0 : `BAC_MAX_SIMULTANEES` n'existe plus (remplacé par `BAC_MEMOIRE_MO`).

- Pas de https : « Invalid HTTP request received » dans le journal = un navigateur (ou l'adresse Tailscale en
  `https://`) qui parle https au port 8104 ou 8110-8121.

- Le mot de passe de démonstration de chaque appli est dans `applis.yaml` : s'il change dans le dépôt, le relais ne se
  connecte plus (le test de fumée le voit).
- Les cookies ne sont pas séparés par port : ne jamais laisser une réponse d'appli simulée poser un cookie.
- `tools/dockerfile.py --verifier` échoue si le Dockerfile n'a pas été refait après un changement d'`applis.yaml`.
- Mur de téléphones : les écrans s'ouvrent par le lien de saisie de l'hôte (« #saisie=<jeton> ») ; ils partagent le
  stockage de l'onglet, ce qui suffit au premier affichage mais pas à un rechargement de chaque cadre.
- Caméra de Chambre noire : il lui faut du https ; dans le Bac à sable (http), la prise de vue ne marche pas.
