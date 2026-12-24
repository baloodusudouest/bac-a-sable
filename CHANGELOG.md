# Journal des versions

## 0.17.0 — 24 décembre 2026 (Douze points 1.44.0)
- **Douze points 1.44.0** embarqué à la place de 1.43.2 : la trame de cœurs sur l'écran d'attente, « Stop voting », le compte à rebours et le podium.
- Jamais essayé sur la vraie installation : la construction de l'image, les cœurs dans le dévoilement simulé.

## 0.16.0 — 24 décembre 2026 (Douze points 1.43.2)
- **Douze points 1.43.2** embarqué à la place de 1.42.0 : fond animé du dévoilement (le vrai drapeau du pays qui reçoit), mise en place des lampes avant le départ, vrais drapeaux partout, bruit de feutre sur « Stop voting », drapeaux de la remontée en face de leur numéro, « points pour gagner » qui baisse point par point.
- **Faux Home Assistant** : il répond « les lampes sont prêtes » au bout d'une seconde, sans réseau. Les vraies lampes ne bougent jamais depuis le Bac à sable.
- Jamais essayé sur la vraie installation : la construction de l'image, le dévoilement simulé avec le fond animé.

## 0.15.0 — 23 décembre 2026 (Douze points 1.42.0)
- **Douze points 1.42.0** embarqué à la place de 1.37.0 : une musique mène tout le dévoilement (temps fixes, toujours automatique, « Stop voting »), notes au quart de point, quatre sons dans Réglages avec plusieurs fichiers gardés, section Calage, « Essayer le dévoilement » sur une soirée finie, vidéo de l'ouverture qui se fait seule après la photo apéro, Big 5 et pays hôte sur un seul écran, logo de l'évènement sur tous les sachets et rôle au dos de la carte.
- Pour entendre tes musiques ici : dans le vrai Douze points, Réglages › Exporter la configuration, puis l'importer dans le Douze points du Bac à sable.
- Jamais essayé sur la vraie installation : la construction de l'image, le dévoilement simulé en musique.

## 0.14.0 — 23 décembre 2026 (Douze points 1.37.0)
- **Douze points 1.37.0** embarqué à la place de 1.33.1 : logo Jury ou Public et logo de l'évènement sur le sachet de l'arrivée, date et heure de la soirée, écran « Inviter » (messages tout prêts, l'IA du PC n'est pas simulée), générique sans éclair.
- Jamais essayé sur la vraie installation : la construction de l'image, l'arrivée simulée.

## 0.13.0 — 22 décembre 2026 (carnet 3.27.1, fiches Foyer)
- **carnet 3.27.1** embarqué à la place de 3.26.0 (fiches Foyer ; la base du carnet simulé passe au schéma 16 à son démarrage).
- **Un foyer dans les scénarios** : quand les personnes du scénario comptent un couple (lien « conjoint »), carnet simulé a en plus la fiche « Prénom & Prénom NOM » avec le fixe de la maison (numéro de fiction), déjà marquée comme foyer et reliée aux deux personnes. Sans couple dans le scénario, rien de plus.
- Les autres applis simulées ne voient pas le foyer (la Gazette, Douze points et Registre lisent des personnes seulement).
- Jamais essayé sur la vraie installation : la construction de l'image, l'affichage du foyer dans le carnet simulé sur PC et iPhone.

## 0.12.0 — 22 décembre 2026 (socle 0.18.1)
Rattrapage du socle. Les applis simulées ne changent pas (mêmes versions épinglées).

- **Copie de nuit du Journal** (il n'y en avait pas) : `journal.db` est copié à 02:55 (heure de Paris) dans `<données>/copies`. `bac-a-sable.db` reste hors copie : elle peut tenir des copies de vraies fiches, que la purge efface pour de bon.
- **Boutons à bascule** : filtres des personnes, les deux rangées de filtres de Tentatives (la vue et la sorte), choix d'applis et de personnes d'un scénario : choisi plein de la couleur de l'appli, sinon contour. Les épingles gardent leur style (`data-selection="propre"`).
- **Journal** : « Annuler » envoie la date et la phrase de la ligne vue (refus si la ligne a changé) ; une annulation ne fige plus l'appli. Aucune ligne du Bac à sable n'efface une donnée à l'annulation : pas d'appui maintenu.
- **Nom d’un scénario supprimé** : il n’est plus écrit dans le Journal (copié la nuit) ; il attend dans `bac-a-sable.db` pour l’annulation, 30 jours au plus, après quoi le scénario annulé revient sous « Scénario n°… ». Les lignes écrites avant la 0.12.0 gardent leur nom.
- **Aussi par le socle** : appui maintenu qui ne se confirme plus deux fois ; aucun bouton plein grisé sur une fiche en lecture seule.
- Prénom retiré de deux commentaires ; tests de version du socle rendus génériques.
- **Fiches Foyer (carnet 3.27.0)** : rien à adapter ici. Le Bac à sable n'imite pas les sorties de carnet (le carnet simulé est le vrai code, encore épinglé en 3.26.0) et la copie de vraies fiches lit `/gazette/personnes`, que carnet 3.27.0 donne sans les foyers.
- **Jamais essayé sur la vraie installation** : la copie de nuit, la mise à niveau du `journal.db` en place, l'affichage sur PC et iPhone réels.

## 0.11.0 — 21 décembre 2026 (charte commune 0.17.0, socle 0.17.8 ; applis à jour ; Chambre noire remplace trois applis)
Décision du propriétaire (21/12/2026) : « à mettre à jour selon les changements qu'on a faits, c'est tout ». Le Bac à sable suit la charte commune 0.17.0 comme les autres applis, et ses applis simulées passent aux versions du jour.

### Interface
- **Un seul menu, dans l'ordre de la charte** : À traiter (avec son nombre, seulement ce qui attend une décision), Applis, Soirée, Personnes, Scénarios, Tentatives, puis Connexion et Réglages en dernier. L'appli s'ouvre sur Applis (écrit dans `lib/config.js` et dans `docs/dossier.md`). Rail à gauche avec l'icône et le nom ; la version est en bas du rail et ouvre les nouveautés (fenêtre « Nouveautés » lue dans ce fichier) ; sur iPhone, barre du bas, et la version est au bas de Réglages. Plus de surtitre.
- **« Journal » n'est plus une entrée du menu** (remarque du propriétaire) : le nom est réservé à l'historique commun, qui vit dans Réglages. L'ancien écran, qui montrait ce que les applis simulées auraient écrit chez de vrais services, s'appelle **Tentatives** (adresse `#/tentatives`) ; ses lignes sont des phrases (« carnet aurait écrit chez un vrai service… »), le détail technique est replié et les erreurs de l'appli sont dans un bloc replié.
- **Applis** : plus de bouton « Ouvrir » plein sur chaque ligne (remarque du propriétaire) : un geste « Ouvrir dans … » en contour, aucun port affiché ; « Remettre la maison à zéro » ouvre un aperçu dont la confirmation est un bouton à appui maintenu.
- **À traiter** (nouveau) : le mode « coupure non prouvée », une appli en erreur, des copies de vraies fiches qui partiront dans moins de 5 jours, un dossier de données qui refuse l'écriture ; « Rien à traiter. » sinon.
- **Réglages par blocs** : La soirée simulée (trois champs, un seul « Enregistrer », gris tant que rien n'a changé, erreur sous le champ fautif), La coupure (« Rien ne sort » ou « Coupure non prouvée », essais de sortie repliés, « Vérifier »), Applis embarquées (versions seulement), puis Restaurer les réglages, **Journal commun**, État, version et « Se déconnecter ».
- **Connexion** : une fiche par service (carnet, en lecture seule, simulé) ; les noms de variables ne sont plus que dans la ligne « Pour le relier, dans la stack » de la fiche (Personnes et Réglages n'en montrent plus).
- **Tout geste qui efface** passe par le bouton à appui maintenu (1,5 s sur PC ; « Supprimer » puis « Valider » au toucher) et laisse une ligne au Journal : supprimer un scénario, effacer des personnes, vider une appli, remettre la maison à zéro. Plus de `confirm()`, plus de `{@html}`, plus de bouton dessiné à la main (`tools/controle_boutons.py` en CI), tailles de texte de l'échelle commune, dates lisibles partout (`dateCourte`, `dateHeure` ; une naissance s'écrit « 12 mars 1980 », « 14 mai, année inconnue », « Né en 1988 »), tutoiement.
- **Couleur** : le rose craie `#df92d8` reste ; `--app-texte` (rose sur carte, 7,5:1) et `--app-contraste` (texte sur fond rose, 8,1:1) sont ajoutés ; orange et rouge restent réservés aux alertes, à « Relancer » et à « Supprimer ».
- **Pages d'attente et listes vides** : composants communs `Attente` et `Vide` (une phrase et, quand il y en a une, l'action).

### Serveur
- **Socle 0.17.8** diffusé par `tools/diffuser_maison.py` : `app/maison.py` (0.17.8), nouveau `app/journal.py`, fiches Connexion.
- **Journal commun** (`journal.db` dans le dossier de données, `GET /api/journal`, `POST /api/journal/{id}/annuler`) : lignes pour les réglages changés (annulable seulement si la valeur n'a pas changé depuis), les scénarios supprimés (annulable seulement si le numéro est encore libre ; les personnes effacées entre-temps ne reviennent pas), les personnes inventées, les pièges, les copies de vraies fiches (le nombre seulement, **jamais un nom**), les personnes effacées, les applis vidées, les remises à zéro, les scénarios joués et la purge des copies de plus de 30 jours (origine « automatique »). Aucune migration : l'ancien écran n'était pas un historique du Bac à sable mais les traces des applis simulées, qui restent lues par `/api/tentatives` (ancienne route `/api/journal` rendue au Journal commun).
- **Réglages bornés** : secondes entre deux notes 0 à 120, téléphones 0 à 60, chansons 1 à 26 ; hors bornes : 400 avec le nom du champ, rien n'est écrit. `Reglages(secrets=…)` avec une liste vide : le Bac à sable n'a aucun réglage secret.
- **Aucun secret dans une réponse** : test sur toutes les routes de lecture (mot de passe, jeton commun, clé de l'Anneau, adresse de carnet) ; aucune adresse privée affichée.
- **Écritures contrôlées** : toute écriture venue d'un autre site est refusée (403), y compris `POST /api/maison/services/{id}/verifier` ; `/api/connexion` reste ouverte.
- `GET /api/etat` (le dossier de données accepte-t-il l'écriture ? essai toutes les heures, tuile « Dossier de données » dans À traiter sinon), `GET /api/changelog` (Dockerfile : `COPY CHANGELOG.md`), `GET` et `POST /api/restaurer` (réglages depuis une sauvegarde de l'Anneau, comme les autres applis), `/api/maison/a-traiter` (contrat 4, même calcul que l'écran, id des tuiles `coupure`, `applis-en-erreur`, `copies`, `donnees`).
- CI : `pyflakes` sur le code et `tools/controle_boutons.py` dans le job « interface ».

### Corrections après la revue
- **Annuler la suppression d'un scénario** ne reprend que les personnes restées les mêmes (empreinte par personne : numéro, création, origine, identifiant carnet haché, gardée dans la ligne du Journal) ; le scénario revient non épinglé ; ses applis retirées du catalogue ne reviennent pas. Les tables `personne` et `scenario` passent en AUTOINCREMENT (migration sans perte au démarrage) : un numéro effacé n'est plus jamais redonné.
- **Applis retirées** : filtrées des scénarios à la lecture, au rejeu et à l'annulation ; migration unique qui les retire des scénarios existants et efface leurs dossiers de données (dans le dossier du Bac à sable seulement, jamais ce qu'un lien vise) ; un scénario sans appli connue répond 422 avant toute remise à zéro.
- **Bornes des réglages** : un seul contrôle, après conversion (« 9999 » en texte est refusé), partagé par l'écran, la restauration (valeur écartée, listée dans `ignores`) et l'annulation du Journal.
- **Journal** : la phrase est « Scénario n°N supprimé » (ou « joué ») ; le nom reste dans le détail gardé pour l'annulation seulement. `#/journal` mène à `#/tentatives`, le lien de la tuile « Applis en erreur » aussi. Le relais fait suivre le `Host` d'origine aux applis simulées : leur contrôle de même origine marche aussi sans `Sec-Fetch-Site`.

### Applis simulées alignées (11 au catalogue, au lieu de 14)
- **Versions embarquées** (commit de l'étiquette, `applis.yaml`, `Dockerfile` régénéré par `tools/dockerfile.py`) : L'Anneau 0.22.6 → **0.26.0**, carnet 3.12.0 → **3.26.0**, Chambre noire 0.11.2 → **1.2.1**, Comptoir 0.8.4 → **0.11.0**, Douze points 1.22.1 → **1.33.1**, Gazette 0.33.1 → **0.37.1**, Kit d'urgence 2.7.4 → **2.10.0**, Scriptorium 0.8.5 → **0.10.0**, Sillage 0.28.1 → **0.31.0**, Bastide 1.11.2 → **2.4.0** (image ghcr ; « Journal » y est devenu **Écritures**, rail à neuf entrées, une fiche Connexion par service), Registre 0.6.2 → **0.13.1**. Chaque étiquette existe dans son dépôt distant au commit épinglé.
- **Millésime, Transhumance et Éphéméride retirées** : fondues dans Chambre noire 1.0.0 (18/12/2026, modules Dater › Scans, Migrer, Dater › Pellicule). Leurs trois entrées, leurs liens et leurs scénarios disparaissent ; leurs ports 8117, 8120 et 8121 restent libres (la plage publiée 8110-8123 ne change pas). exiftool et ffmpeg restent dans l'image, maintenant pour Chambre noire.
- **Liens** (`liens:` et `docs/flux-maison.json`, refaits depuis la carte du coffre du 21/12/2026) : 33 flux entre ces onze applis au lieu de 39 ; nouveaux : Anneau → Chambre noire, Chambre noire → Anneau, Chambre noire → carnet (état de Dater › Scans), Sillage → Chambre noire (années proposées par les invités).
- **carnet 3.26** : l'arbre n'est plus Treemich mais Racines (Gramps, lu seulement) depuis la 3.23 ; `lanceurs/carnet.py` donne à carnet le faux Gramps de ses tests (`FauxGramps`, service « arbre ») à la place de `FauxTreemich`. Le rail, À traiter (décisions seulement), Connexion à fiche unique par service et le Journal commun de carnet viennent avec son code.
- **Pas simulées** : Racines, Projectionniste, stash-plex et Dîme (dépôt privé) ne sont pas embarquées (comme avant) ; Racines et Projectionniste n'ont jamais été au catalogue.
- Tests : `tests/test_charte_017.py` (secrets, bornes, Journal et annulations, même origine, À traiter, journal des versions, socle non retouché), `tests/test_controle_boutons.py`, écrans PC et iPhone réécrits dans `tests/test_ecran.py` (menu, version et nouveautés, Réglages par blocs, annulation depuis le Journal, suppression par appui maintenu sur PC et au toucher, dates lisibles, contrastes, aucun débordement à 360 px).
- Essais ici : `BAC_ESSAI_APPLIS` avec les onze applis aux versions ci-dessus (code des dépôts à leur commit, sans interface bâtie) : chaque appli démarre et s'ouvre par le relais, la soirée est clôturée jusque dans la Gazette, carnet reçoit les personnes du scénario.
- **Jamais essayé sur la vraie installation** : la construction de l'image (les commits épinglés doivent être publiés, Bastide 2.4.0 doit exister sur ghcr et être lisible par `bac-a-sable`), le rail et l'appui maintenu sur PC et iPhone réels, l'ouverture des applis dans leur interface bâtie, la restauration depuis une vraie sauvegarde de l'Anneau, le Journal sur le dossier de données du NAS.

## 0.10.0 — 19 décembre 2026 (listes repliables)
Choix de Julien (19/12/2026) : toute liste vit dans un bloc qu'on peut replier pour moins faire défiler ; ouverte au départ jusqu'à 5 éléments, repliée au-delà ; aucune mémoire de l'état (un rechargement repart de l'état de départ). Composant `Repliable` du socle 0.15.0 (`frontend/src/lib/components/Repliable.svelte`, copié tel quel). Les applis embarquées gardent chacune leurs propres listes (leurs versions viennent avec leurs mises à jour).
- **Listes passées dans `Repliable`** : Réglages › Essais de sortie, › Applis embarquées ; Soirée › Téléphones de la soirée.
- **Laissées telles quelles** : navigation et onglets, grilles de cartes (Applis, Scénarios, Personnes inventées ou copiées, téléphones de la soirée en maquettes), Journal (liste principale de l'écran), recherche et choix de fiches carnet (cases à cocher), boutons de choix d'applis et de personnes d'un scénario, listes du guide d'un service.
- Test : `test_liste_de_plus_de_5_elements_repliee_au_depart` (écran PC, iPhone et petit téléphone : Réglages › Applis embarquées, 14 applis, repliée au départ, s'ouvre au clic, se referme, rechargement : repliée de nouveau).
- **Jamais essayé sur la vraie installation** : l'affichage sur PC et iPhone réels. Applis embarquées inchangées.

## 0.9.1 — 12 décembre 2026 (L'Anneau 0.22.6)
- **L'Anneau 0.22.5 → 0.22.6** (famille Hôte et pictogramme « clé » ; la démonstration de l'Anneau a sept familles) : `applis.yaml` (commit 99029fe), `Dockerfile` régénéré par `tools/dockerfile.py`. Choix de Julien du 12/12/2026. Lanceurs inchangés.
- **Jamais essayé sur la vraie installation.**

## 0.9.0 — 12 décembre 2026 (applis à jour, rose craie, tests d'écran, adresses inconnues : 404)
- **Applis embarquées à leurs versions du 12/12/2026** (audit « 20 signes ») : carnet 3.12.0 (date illisible sous son champ, échelle du socle), Douze points 1.22.1 (images légères pour les invités), Registre 0.6.2 (liste vide avec une action), Gazette 0.33.1, Sillage 0.28.1, Bastide 1.11.2 (erreurs sous le champ, bleu ardoise ; `source: ghcr`), Scriptorium 0.8.5, Comptoir 0.8.4, Chambre noire 0.11.2, Millésime 2.16.4, Éphéméride 3.4.1 (`applis.yaml`, `Dockerfile` régénéré par `tools/dockerfile.py`). Lanceurs inchangés.
- **Couleur** : rose craie `#df92d8` (oklch 0.76 0.13 330) au lieu du cyan lagon `#5cc6d6`, trop près du socle et de Chambre noire : `app.css` (et les rayures), icône et PNG, filigrane, bandeau du relais. Choix de Julien du 12/12/2026.
- **Tests d'écran** (`tests/test_ecran.py`, socle 0.12.5) : chaque onglet sur PC, iPhone et 360 px, console propre, aucun débordement ; job « interface » de la CI. Sautés dans l'image (essais de bout en bout).
- **Garde du socle 0.12.5** : une adresse `/api`, `/ha`, `/externe` inconnue répond 404 en JSON au lieu de la page d'accueil. Test `tests/test_adresses_inconnues.py`.
- **Jamais essayé sur la vraie installation.**

## 0.8.0 — 12 décembre 2026 (applis à jour, Registre embarqué, lieux inventés pour l'ouverture de Douze points)
Demande de Julien du 12/12/2026 : « Regarde les retards et mets à jour le bac à sable ».
- **Applis à leur dernière version** (`applis.yaml`, `Dockerfile` régénéré) : carnet 3.8.2 → **3.11.0**, Douze points
  1.20.0 → **1.22.0** (ouverture « tout le monde est là », film de l'ouverture), Gazette 0.32.3 → **0.33.0**, Sillage
  0.26.7 → **0.28.0** (séjours venus de Registre). Les autres étaient à jour.
- **Registre 0.6.0 embarqué** (14e appli, port **8123** : la plage devient **8110-8123**), branché : lanceur
  `lanceurs/registre.py` ; quatre séjours inventés avec les personnes inventées du scénario (jamais une copie de vraie
  fiche), annoncés à la Gazette et à carnet simulés (accusés reçus) ; Sillage encore en démo (lien coupé) ; faux Home
  Assistant des tests de Registre ; « Nouveau séjour » ne montre que les personnes inventées.
- **Lieux inventés** (carnet simulé, choix de Julien) : adresse inventée « <n> rue du Bac-à-Sable » dans la ville de
  chaque personne inventée, **faux Nominatim** (aucun réseau : centre de la ville, rue à moins de 2 km), fiche « Chez
  nous » (sans prénom, à Dijon) dans Réglages › Ma fiche ; lieux calculés au démarrage. L'ouverture de Douze points
  simulé a ses zooms, son point d'arrivée, et « Préparer la vidéo » peut s'y essayer. Tuiles de carte chargées par le
  navigateur chez OpenFreeMap (choix de Julien : seuls des points inventés y passent).
- Liens : table `liens:` alignée sur le coffre (39 flux : ceux de Bastide, jamais recopiés depuis la 0.5.0, et ceux de
  Registre) ; `docs/flux-maison.json` refait ; 8 liens branchés.
- Tests : ouverture avec lieux inventés (Douze points 1.22 + carnet 3.11), annonces de Registre jusqu'à la Gazette et
  carnet, catalogue de 14 applis.
- **Jamais essayé sur la vraie installation** (stack à passer à 8110-8123).

## 0.7.1 — 6 décembre 2026 (Bastide 1.11.1 embarquée, accès au paquet ghcr ouvert)
- **Accès au paquet `bastide` ouvert par Julien** (06/12/2026 : Package settings › Manage Actions access › `bac-a-sable` en lecture) : la construction de l'image était refusée (403) depuis la 0.5.0.
- **Bastide 1.3.0 → 1.11.1** : `applis.yaml` (commit `2e51b3b`, toujours `source: ghcr`), `Dockerfile` régénéré, `tests/test_bastide.py`. Bout en bout avec le code 1.11.1 vert ici (lanceurs inchangés).
- `test_dockerfile_bastide_depuis_ghcr_sans_git` sauté dans l'image (tools/ n'y est pas copié) : premier passage des essais dans l'image depuis la 0.5.0, 85 verts sur 86 avant ce correctif.
- **Jamais essayé sur la vraie installation.**

## 0.7.0 — 6 décembre 2026 (applis à jour sauf Bastide ; Douze points 1.20.0 : arrivées simulées, faux Home Assistant, écran télé)
- **Applis embarquées à leur dernière version** (`applis.yaml`, `Dockerfile` régénéré par `tools/dockerfile.py`) :
  L'Anneau 0.22.2 → 0.22.5, carnet 3.6.1 → 3.8.2, **Douze points 1.14.2 → 1.20.0**, Gazette 0.31.6 → 0.32.3,
  Scriptorium 0.8.3 → 0.8.4. **Bastide reste en 1.3.0** : la construction de l'image a été refusée sur
  `ghcr.io/baloodusudouest/bastide:1.11.1` (403 Forbidden, 06/12/2026) ; choix de Julien : garder la 1.3.0 et passer à
  la 1.11.1 dans une prochaine version (bout en bout 1.11.1 vert ici avec le code du dépôt). Les autres n'ont pas bougé
  depuis la 0.4.8.
- **Douze points — arrivées simulées** (`app/douze.py`) : chaque téléphone simulé passe par « Qui es-tu ? » (photo de
  l'album, `PUT /invite/…/api/arrivee` sans corps) juste après son prénom : la carte sort du sachet et se colle dans
  l'album Panini de l'écran du QR code pendant la soirée simulée. Douze points plus ancien (404 / 405) : rien.
- **Douze points — faux Home Assistant** (`lanceurs/douze_points.py`) : `DOUZE_POINTS_HA_WEBHOOK` simulée (lue au premier
  démarrage), `lumieres.poster_httpx` et `main.LUMIERES` remplacés : les scènes des lumières du dévoilement et
  « soirée démarrée » (pause de la garde HDMI 4) sont notées au journal (« Douze points aurait écrit chez
  home-assistant.bac-a-sable : … ») ; aucune connexion n'est ouverte (et la garde coupe toujours le réseau).
- **Douze points — écran télé et télécommande** (page Soirée, API `/api/douze` : `lien_tele`, `lien_telecommande`,
  `/api/douze/qr-telecommande.svg`) : « Ouvrir l'écran télé (sur le PC) » et le QR code de la soirée dans la régie
  simulée, où le téléphone (connecté au Bac à sable) trouve « Télécommande ».
- Tests : `test_douze_points_120_arrivees_faux_home_assistant_et_ecran_tele` (bout en bout). 78 verts ici avec Douze points, carnet, Gazette, Bastide, L'Anneau et Scriptorium
  (`BAC_ESSAI_APPLIS`) ; le PDF de la Gazette (Chromium) n'a pas tourné ici.
- **Jamais essayé sur la vraie installation.**

## 0.6.0 — 3 décembre 2026 (Bastide 1.3.0 embarquée, faux Ollama, faux webhook Home Assistant, faux Paperless)
- **Bastide 1.0.0 → 1.3.0** (lecture des documents Paperless, aides « ? », « Chercher avec une IA », migrations jusqu'à la 0006) : `applis.yaml` (version 1.3.0, commit `a45eff5`, toujours `source: ghcr`, port 8122), `Dockerfile` régénéré par `tools/dockerfile.py` (`FROM ghcr.io/baloodusudouest/bastide:1.3.0`). Les dépendances (extract-msg, reportlab, pdfplumber, openpyxl, nh3…) viennent du site-packages de l'image, rien à épingler ici. **À faire avant la CI : publier l'image `bastide:1.3.0`** (CI de Bastide) et laisser `bac-a-sable` la lire.
- **Trois faux services** pour que la lecture marche en simulation sans qu'aucune sortie ne parte, écrits dans `lanceurs/bastide_faux.py` (bibliothèque standard, HTTP en 127.0.0.1, ports libres choisis par le système, lancés DANS le processus de Bastide par `lanceurs/bastide.py` : la garde laisse joindre un port que le processus a ouvert lui-même, rien d'autre) :
  - **faux Ollama** : `GET /api/tags` (modèle `qwen2.5:7b`) et `POST /api/chat`. La réponse est tirée du texte reçu : pour le document de démonstration, ses valeurs inventées recopiées telles quelles ; pour tout autre texte, des chaînes vides (jamais une valeur absente du texte, la garde anti-invention de Bastide la rejetterait) ;
  - **faux webhook de réveil de Home Assistant** : `POST /api/webhook/<identifiant>` accepte et ne fait rien ;
  - **faux Paperless** : un seul document (offre de prêt INVENTÉE : banque, emprunteurs, adresse, dossier n'existent pas), texte, aperçu PDF fabriqué sans bibliothèque, étiquettes et types vides, envoi et modification acceptés sans rien ranger ; jeton de démonstration (pas un secret).
  Branchés comme dans la vraie stack, par les réglages que lisent `BASTIDE_OLLAMA_URL`, `BASTIDE_OLLAMA_MODELE`, `BASTIDE_HA_URL`, `BASTIDE_HA_WEBHOOK_REVEIL`, `PAPERLESS_URL` et `BASTIDE_PAPERLESS_JETON` (le lanceur les pose dans la configuration de l'appli, pas dans l'environnement du conteneur : aucune variable `*_URL` nouvelle, `BAS_PORTS` inchangé).
- **Pièce de démonstration** : le lanceur range l'offre de prêt inventée en pièce du bien loué du jeu d'essai (seulement quand il charge le jeu d'essai). Dans l'écran Lecture, « Lire » (offre de prêt) aboutit : capital, durée, première échéance, assurance lus par les règles, taux (écrit « au pourcentage annuel de 1,85 % », que les règles ne trouvent pas) proposé en orange par le faux Ollama.
- **Fil des lectures** : le lanceur coupe toujours les tâches de fond (Gmail, file Paperless, purge, copies) mais relance celui des lectures, sans lequel « Lire » resterait « en cours ».
- **« Chercher avec une IA » (1.2.0)** : Bastide ne l'appelle pas lui-même (il fabrique un texte à copier dans une IA et lit la réponse collée, `app/metier/ia/`) : rien à brancher.
- **Dîme** n'est pas embarquée (dépôt privé, aucune entrée dans `applis.yaml`) : inchangé, rien à passer en 1.14.0.
- Tests : `tests/test_bastide.py` (catalogue 1.3.0, Dockerfile, faux services : écoute locale seulement, réponses du faux Ollama selon le texte, faux webhook, faux Paperless, document entièrement inventé) ; `tests/test_bout_en_bout.py` : Paperless relié au faux, et **une lecture de démonstration aboutit** (statut `ok`, moteur `regles+ia`, `ia.etat = ok`, taux orange venu du faux Ollama, aucune sortie refusée). 63 verts ici, 66 avec Bastide 1.3.0 seule (`BAC_ESSAI_APPLIS`).
- **Jamais essayé** : la construction de l'image (copie depuis ghcr de `bastide:1.3.0`), la CI, la vraie installation ; le réveil par le faux webhook de bout en bout (le faux Ollama répond d'emblée, le webhook n'est donc essayé que seul) ; l'écran Lecture de Bastide dans un vrai navigateur par le relais ; l'aperçu PDF fabriqué dans un vrai navigateur.

## 0.5.0 — 2 décembre 2026 (Bastide embarquée)
- **Bastide 1.0.0 embarquée** (demande de Julien) : treizième appli du Bac à sable, `applis.yaml` (commit `6b4ba23`, port **8122**, port local 9122), `Dockerfile` régénéré par `tools/dockerfile.py`. Lanceur écrit ici, `lanceurs/bastide.py` (le dépôt n'a pas de serveur de démonstration) : la vraie appli démarre dans le dossier du Bac à sable et charge son propre jeu d'essai (2 biens inventés, `app/seed.py`) au démarrage, seulement si la base n'a aucun bien. Elle reste « encore en démo » (données de son dépôt, aucun lien branché).
- **Paperless, carnet, Gmail et Dîme absents** : aucune adresse, aucun jeton, tâches de fond coupées ; un faux transport (503) est posé par précaution, la garde du Bac à sable interdit de toute façon toute sortie. Les fiches « Connexion » de Bastide les disent non réglés. `BASTIDE_MONTAGE_ATTENDU=non` et `BASTIDE_PREMIERE_INSTALLATION=oui` (variables de la vraie appli) posées par `applis.yaml`.
- **Dépôt privé** : le Dockerfile ne peut pas lire `bastide` par `ADD` git sans jeton. Nouveau champ `source: ghcr` d'`applis.yaml` : le Dockerfile copie le code, l'interface bâtie et le site-packages depuis l'image `ghcr.io/baloodusudouest/bastide:<version>` (aucun jeton ajouté). **À faire avant la CI du Bac à sable** : publier l'image `bastide:1.0.0` (CI de Bastide) et autoriser le dépôt `bac-a-sable` à la lire (Paquets › bastide › Accès Actions, ou paquet public), sinon la construction échoue.
- **Plage de ports 8110-8122** : la plage 8110-8121 était pleine (12 applis). `docker-compose.yml`, `EXPOSE`, CI (`-p 8110-8122`, contrôle 401 sur 8122), README et tests suivent. **La stack du coffre (`homelab.yml`, `Ports.md`) doit passer à `8110-8122:8110-8122`**, et le pare-feu / Tailscale si les ports y sont listés un par un.
- `app/processus.py` : champ `source` ; `{lanceurs}` permis dans `module` et `args` d'une appli au lanceur « demo ».
- Tests : `tests/test_bastide.py` (catalogue, port libre et dans la plage, environnement sans service ni vrai jeton, Dockerfile depuis ghcr sans git), `test_treize_applis_au_catalogue`, et deux essais de bout en bout (Bastide démarre et s'ouvre par le relais ; jeu d'essai de 2 biens, services tous « non réglés », marque du volume posée, aucune sortie refusée). 57 verts sans les applis embarquées ; 59 verts avec Bastide seule (`BAC_ESSAI_APPLIS`).
- **Jamais essayé** : la construction de l'image (copie depuis ghcr), sur la vraie installation, ni les autres applis rejouées (inchangées) ; interface de Bastide ouverte par le relais dans un vrai navigateur.

## 0.4.8 — 28 novembre 2026 (applis du 28/11/2026 embarquées)
- **Applis embarquées aux versions du 28/11/2026** (demande de Julien) : L'Anneau 0.22.2, carnet 3.6.1, Chambre noire 0.11.1, Gazette 0.31.6, Kit d'urgence 2.7.4, Millésime 2.16.3, Sillage 0.26.7, Transhumance 0.10.3, Éphéméride 3.4.0 ; Comptoir, Douze points et Scriptorium inchangés. `applis.yaml` (versions, commits), `Dockerfile` régénéré par `tools/dockerfile.py`. Lanceurs inchangés.
- Essai ici (`BAC_ESSAI_APPLIS`) : chaque appli démarre et s'ouvre par le relais, maison branchée (soirée clôturée jusque dans la Gazette) ; 15 verts. Éphéméride n'a pas pu démarrer ici faute d'exiftool (présent dans l'image) ; Comptoir et Scriptorium non rejoués (inchangés). **Jamais essayé sur la vraie installation.**

## 0.4.7 — 28/11/2026 (Gazette 0.31.5 embarquée)

- **Gazette 0.31.5 embarquée** (avec les 0.30.3 à 0.31.4) : sujets interdits — bandeau orange quand carnet ne les donne pas, refus quand Immich ne dit pas qui est sur une photo ; séjour annulé, renvoi Paperless retenu. `applis.yaml` (version, commit `62cdf96`), `Dockerfile` régénéré par `tools/dockerfile.py`. Demande de Julien du 28/11/2026.
- Essai ici (`BAC_ESSAI_APPLIS` : Gazette 0.31.5, carnet 3.5.1 et Douze points 1.14.2 aux commits épinglés) : Gazette démarre et s'ouvre par le relais, soirée clôturée livrée jusque dans la Gazette, liens de la Gazette ; 10 verts (le test de Chromium de la Gazette sauté faute du Chromium de Playwright). Lanceurs inchangés. Jamais essayé sur la vraie installation.

## 0.4.6 — 26/11/2026 (L'Anneau 0.20.0 embarqué)

- **L'Anneau 0.20.0 embarqué** (avec la 0.19.0) : réglages en cinq thèmes, secrets en https vérifiés par le serveur, bouton « Réveiller » du PC de calcul (dans la démonstration, faux Home Assistant en mémoire : rien ne sort), homelab collé et homelab avec ses valeurs (dans la page seulement). `applis.yaml` (version, commit `deda90b`), `Dockerfile` régénéré par `tools/dockerfile.py`.
- Essai ici : l'Anneau 0.20.0 démarre dans le Bac à sable et s'ouvre par le relais, aucune sortie refusée (`test_chaque_appli_demarre_et_s_ouvre_par_le_relais[anneau]`). Lanceurs inchangés. Jamais essayé sur la vraie installation.

## 0.4.5 — 23/11/2026 (applis du jour embarquées)

- **Toutes les applis embarquées aux versions du 23/11/2026** (listes déroulantes lisibles en sombre, socle 0.12.2) : L'Anneau 0.18.3, carnet 3.5.1 (avec les nouveautés de la 3.5 : alimentation vers Home Assistant, conjoint et couple dans Treemich, livre d'or), Chambre noire 0.9.3, Comptoir 0.8.3, Douze points 1.14.2, Gazette 0.30.2, Kit d'urgence 2.7.3, Millésime 2.16.2, Scriptorium 0.8.3, Sillage 0.21.3, Éphéméride 3.3.2. Transhumance reste en 0.9.5 (en cours de travail). Dîme n'est pas embarquée (dépôt privé).
- Essai ici de la maison branchée avec carnet 3.5.1, Douze points 1.14.2 et Gazette 0.30.2 bâtis depuis leurs dépôts : 9 essais verts (le PDF de la Gazette, qui demande Chromium, non rejoué).
- Lanceurs inchangés. Jamais essayé sur la vraie installation.

## 0.4.4 — 23/11/2026 (listes déroulantes lisibles en sombre)

- **Listes déroulantes illisibles sur PC** (constaté par Julien dans Dîme, 23/11/2026) : la liste ouverte d'un `<select>` gardait un fond blanc tout en reprenant le texte crème de l'appli. `frontend/src/app.css` reprend le bloc du socle 0.12.2 (« Listes déroulantes (socle 0.12.2) ») : choix aux couleurs des menus, titres de groupe en gras, choix désactivés en gris.
- Jamais essayé sur la vraie installation.

## 0.4.3 — 22/11/2026

- L'Anneau 0.18.0 embarqué : « À faire quand tu veux » montre les applis de la stack à mettre à jour (ligne repliée, bouton par appli, double confirmation pour les protégés). Dans la démonstration, les registres d'images sont simulés en mémoire : rien ne sort.

## 0.4.2 — 22 novembre 2026 (barre d'onglets collée en bas, applis à jour)
- **iPhone : barre d'onglets du Bac à sable collée au bord bas**, sur toute la largeur (demande de Julien du 22/11/2026, socle 0.12.1).
- **Toutes les applis embarquées aux versions du même jour**, qui ont aussi leur barre collée en bas : L'Anneau 0.17.3, carnet 3.3.2 (avec l'index des lettres corrigé), Chambre noire 0.9.2, Comptoir 0.8.2, Douze points 1.14.1, Gazette 0.30.1, Kit d'urgence 2.7.2, Millésime 2.16.1, Scriptorium 0.8.2, Sillage 0.21.2, Transhumance 0.9.5, Éphéméride 3.3.1.
- Lanceurs inchangés.

## 0.4.1 — 22 novembre 2026 (applis embarquées à jour)

- **L'Anneau 0.17.2**, **Douze points 1.14.0** et **Gazette 0.30.0** embarqués : versions et commits relevés dans le coffre et sur les étiquettes des dépôts le 22/11/2026.
- Lanceurs de Douze points et de la Gazette inchangés. Pour la Gazette, les nouveaux réglages Paperless restent vides : rien n'est rangé, et aucune adresse n'est ouverte.
- Copie figée des flux (`docs/flux-maison.json`) retirée de la carte du coffre : aucun flux nouveau entre applis embarquées.
- Les autres applis étaient déjà à jour. Dîme n'est pas embarquée (dépôt privé).

## 0.4.0 — 20 novembre 2026 (« la maison branchée »)
Dossier `docs/ajout-0.4.0.md`, avis du conseil `docs/conseil-0.4.0.md` (points 1 à 11). Origine : la Gazette du Bac à sable affichait « Pays 6, Pays 12 » alors que Douze points simulé avait joué une soirée Portugal, Pologne…

- **Liens entre applis simulées** : table `liens:` dans `applis.yaml` (les 32 flux du coffre entre applis maison, avec l'appli appelante et sa variable d'adresse de la vraie stack). Un lien est branché quand ses deux bouts ont un lanceur écrit ici ; en 0.4.0 : carnet ↔ Douze points, carnet → Gazette, Douze points → Gazette, Gazette → carnet. Les autres sont coupés, avec leur motif (`GET /api/liens`). Copie figée des flux tirée de la carte du coffre : `docs/flux-maison.json` (de, vers, nature ; aucune adresse), refaite par `tools/flux_maison.py` ; un test compare les deux. Le Bac à sable ne lit jamais le coffre.
- **Adresses et jeton** : chaque appli appelante reçoit sa variable (`GAZETTE_CARNET_URL`, `GAZETTE_DOUZE_POINTS_URL`, `DOUZE_POINTS_CARNET_URL`) pointée vers `http://127.0.0.1:<port local de l'autre>`, et un jeton commun simulé `MAISON_JETON` tiré par `secrets` à chaque démarrage (jamais lu dans l'environnement du conteneur). Lancement refusé si une variable `*_URL` vise autre chose que 127.0.0.1 ou si une variable vaut le vrai jeton ; vérifié aussi à l'autotest (rouge = applis bloquées). Une variable de lien manquante arrête le lanceur, sans repli sur la vraie stack.
- **Faux annuaire de l'Anneau** (`app/annuaire.py`, 127.0.0.1:9104, jamais publié) : `MAISON_ANNEAU_URL` des applis simulées y pointe ; il donne l'adresse du relais de chaque appli.
- **Garde resserrée** : une appli ne joint plus que les ports de ses liens, le faux annuaire, son propre port et ceux qu'elle ouvre elle-même (faux serveurs de démonstration) ; le Bac à sable (8104), les autres applis et les relais lui sont fermés (`BAS_PORTS`).
- **Démarrage en cascade** : ouvrir une appli démarre d'abord celles qu'elle lit et celles à qui elle écrit (la Gazette démarre carnet et Douze points ; Douze points démarre carnet, qui reçoit la clôture), sans boucle. L'écran dit « Lancée pour Gazette ». **Activité propagée** : toucher une appli touche celles qu'elle appelle.
- **Mémoire** : la limite de 4 applis à la fois est remplacée par une limite de toute la maison, 2,4 Go (`BAC_MEMOIRE_MO`), mesurée sur l'arbre des processus du conteneur (Chromium compris, petits-enfants compris). Au-delà, l'appli touchée il y a le plus longtemps s'arrête (jamais celle qu'on ouvre ni celles qu'elle appelle) et le dit : « arrêtée pour libérer la mémoire ; ses données sont gardées ; la rouvrir » (écran Applis et page du relais, avec « La rouvrir »). Barre de mémoire sur l'écran Applis.
- **Remettre la maison à zéro** : un seul bouton pour toute la maison simulée (remplace « Vider » par appli à l'écran), avec ce qui sera perdu (données des applis, soirée jouée, journaux, photos envoyées) et ce qui sera reversé (le scénario choisi : personnes, soirée Douze points à jouer ou déjà clôturée). Verrou commun : aucun démarrage (relais, écran, cascade) pendant la remise. Jouer un scénario remet aussi toute la maison à zéro, puis verse le scénario dans les applis branchées. Routes `GET` et `POST /api/maison/remise-a-zero` (confirmation obligatoire).
- **Lanceur de la Gazette** (`lanceurs/gazette.py`) : la démonstration du dépôt (`DS.exemple()`, cause des « Pays 6 ») n'est plus lancée. Fiches lues dans carnet simulé, **personnes inventées seulement** (arbitrage de Julien) : liste blanche des identifiants « BAS-<id> » des personnes inventées ou pièges du scénario ; fiche complète, parutions et « journaux » limités à elles. Soirées lues dans Douze points simulé (`/externe/soirees…`), journal filtré de la même façon (invités, notes, commentaires, palmarès, duos, flair). Immich et Ollama minimaux sans données de démo, sources Wikipédia des fixtures, Sillage coupé.
- **Chromium de la Gazette** (point 11) : restreint. Le lanceur ajoute `--proxy-server=http://127.0.0.1:9` et `--proxy-bypass-list=<-loopback>` à chaque lancement : Chromium ne joint plus aucun port local (en plus du blocage des pages par la Gazette elle-même). Le PDF du magazine s'imprime toujours.
- **Douze points** : son lanceur reçoit carnet simulé (`DOUZE_POINTS_CARNET_URL`) ; la régie choisit les invités dans carnet simulé (journal avec identifiant de carnet), accepte une liste de pays (`pays`) et sait clôturer la soirée (`POST /api/douze/cloturer`, bouton « Clôturer la soirée », réglage de scénario « soirée déjà clôturée »). La clôture envoie la soirée à carnet simulé.
- **carnet** : sans scénario, il démarre sans fiche (plus de contacts de démonstration) ; Sillage, encore en démo, n'est pas lu.
- **Badge « encore en démo »** sur les applis sans lanceur ici (leurs liens restent coupés).
- Tests : `tests/test_liens.py` (table et copie figée, cascade sans boucle, adresses, ports, jeton simulé, autotest des liens, activité, règle des 2,4 Go simulée, message mémoire, verrou, badge, liste blanche de la Gazette, ports 8110-8121 derrière le relais) ; garde par appli dans `tests/test_garde.py` ; `tests/test_maison_branchee.py` (bout en bout : test de livraison, cascade, Chromium, remise à zéro).
- **Jamais essayé sur la vraie installation.**

## 0.3.3 — 20 novembre 2026 (Douze points 1.11.0)
- Douze points embarqué en 1.11.0 (sons sur la télé, compte à rebours avant la révélation, commentaires dans le classement), au lieu de 1.10.3. `applis.yaml` et Dockerfile refait.
- **Jamais essayé sur la vraie installation.**

## 0.3.2 — 20 novembre 2026 (Douze points 1.10.3)
- Douze points embarqué en 1.10.3 (écran télé lisible sur un petit écran en paysage : QR code et mode d'emploi), au lieu de 1.10.2. `applis.yaml` et Dockerfile refait.
- **Jamais essayé sur la vraie installation.**

## 0.3.1 — 20 novembre 2026 (Millésime 2.16.0)
- Millésime embarqué en 2.16.0 (fiche « Sillage » dans Connexion), au lieu de 2.15.1. `applis.yaml` et Dockerfile refait.
- **Jamais essayé sur la vraie installation.**

## 0.3.0 — 20 novembre 2026 (toutes les applis embarquées à jour, socle 0.11.1)
- Les applis embarquées passent aux versions du chantier « fiches Connexion » : l'Anneau 0.16.1 (au lieu de 0.14.0), carnet 3.3.1 (3.2.0), Chambre noire 0.9.1 (0.8.0), Comptoir 0.8.1 (0.7.0), Douze points 1.10.2 (1.10.1), Gazette 0.29.1 (0.27.0), kit d'urgence 2.7.1 (2.6.1), Millésime 2.15.1 (2.14.0), Scriptorium 0.8.1 (0.7.0), Sillage 0.21.1 (0.20.0), Transhumance 0.9.2 (0.8.0) ; Éphéméride inchangée (3.3.0). `applis.yaml` et Dockerfile refait par `tools/dockerfile.py`.
- Copies communes du socle 0.11.1 (« Pour le relier » quand le réglage est dans l'appli).
- **Jamais essayé sur la vraie installation** ; les lanceurs de démonstration des applis n'ont pas été rejoués un par un ici.

## 0.2.0 — 20/11/2026 (fiches « Connexion » communes, contrat 3, et Douze points 1.10.1)

- **Écran « Connexion »** (choix de Julien) : nouvelle entrée de la navigation, entre Journal et Réglages, avec l'écran
  commun `$lib/services/Services.svelte` (socle 0.11.0, copie non retouchée, empreinte contrôlée). Routes
  `GET /api/maison/services` et `POST /api/maison/services/{id}/verifier` (session du Bac à sable ou `ANNEAU_CLE`),
  réponse `"simule": true` : l'Anneau met un bandeau « Simulé » sur ses fiches.
- **Une fiche, carnet** : le seul vrai lien du Bac à sable (copie de vraies fiches, `BAC_CARNET_URL` et
  `MAISON_JETON`), en lecture seule, sans geste. « Vérifier » relit la liste des fiches (un GET, rien n'est gardé).
  Les applis embarquées (Douze points, carnet simulé…) ne joignent que des faux services : pas de fiche pour elles.
  L'écran du mot de passe (`pages/Connexion.svelte`) ne change pas ; aucune ancienne route à retirer (il n'y avait pas
  d'écran des services ; « Copie depuis carnet : réglée » reste aussi dans Réglages).
- `app/maison.py` passe au contrat 3 (socle 0.11.0). `ANNEAU_CLE` ajoutée dans `docker-compose.yml` et `.env.example`.
- **Douze points 1.10.1** embarqué (avant : 1.7.1) : 1.8.0 (public sans cliquer, pays en lice, selfies des duos à la
  télé, saisie directe de la grille), 1.9.0 (dévoilement réglable, À traiter et clôture, résultat officiel pour
  Gazette, photo apéro, mode d'emploi), 1.10.0 et 1.10.1 (fiches « Connexion » communes). Seuls `applis.yaml`
  (version, commit b6830c9) et le Dockerfile refait par `tools/dockerfile.py` changent ; le lanceur et la régie de la
  soirée restent les mêmes (réglages et API de Douze points inchangés pour eux).
- Tests : `tests/test_fiches_connexion.py` (forme du contrat 3, `simule` vrai, accès session ou `ANNEAU_CLE` seulement,
  Vérifier d'un service pas relié, copies communes non retouchées, essai de carnet en lecture seule). Bout en bout
  rejoué ici avec Douze points 1.10.1 (soirée complète, 4 téléphones, relais, cookies) : vert.
- **Jamais essayé sur la vraie installation.**

## 0.1.6 — 20/11/2026

- **Douze points 1.7.1** embarqué : plus d'erreurs 500 « database is locked » quand plusieurs téléphones notent en même
  temps (cause trouvée grâce à Journal › Erreurs de l'appli).
- **Garde** : un envoi en flux vers un faux service (la photo de Douze points vers le faux Immich) n'échoue plus. La
  garde lisait le corps pas encore lu pour noter sa taille (« Attempted to access streaming request content… ») ; elle
  prend maintenant la taille dans l'en-tête `content-length`, ou ne la note pas.
- Test : `test_envoi_en_flux_vers_un_faux_service`.

## 0.1.5 — 19/11/2026

- **Douze points 1.7.0** embarqué (animation du dernier vote du public, télé et téléphones).
- **Téléphones vus comme des invités** : le relais ne présente plus la session de l'hôte aux pages invité de Douze
  points (`/invite/…`) ni à ce qu'elles appellent (en-tête `Referer`). Avant, chaque téléphone du mur (et un vrai
  iPhone passé par le QR code) était pris pour l'hôte et montrait les boutons « Revenir » / « Suivant ». Douze points,
  lui, les réservait déjà à l'hôte. `relais.page_invite`, tests.

## 0.1.4 — 19/11/2026

- **Journal › Erreurs de l'appli** : la fin du journal du processus de chaque appli simulée (erreurs Python
  comprises), avec le nombre d'erreurs. Route `GET /api/applis/{appli}/sortie`.
- Soirée : un téléphone en erreur dit maintenant quelle réponse Douze points a donnée et où lire la cause, au lieu du
  message brut d'httpx. Origine : erreurs 500 de Douze points 1.6.2 vues par Julien sur le NAS (7 téléphones), pas
  reproduites sur la machine de Claude (disque rapide).

## 0.1.3 — 19/11/2026

- **Douze points 1.6.2 embarqué, avec un faux Immich** (remarque de Julien du 19/11/2026 : ni icône 📷 ni bandeau photo). Douze points n'affiche les photos que si Immich est réglé ; son lanceur (`lanceurs/douze_points.py`) lui donne maintenant le faux Immich de ses propres tests (`httpx.MockTransport`, rien ne sort du processus). L'icône 📷 et « Immortaliser » paraissent sur les téléphones ; chaque photo envoyée est notée au journal (« aurait écrit chez immich.bac-a-sable »). Douze points 1.6.1 et 1.6.2 viennent avec : points du public dans l'ordre du jury, prénoms des jumeaux en entier, jumeau toujours affiché.
- Test de bout en bout : la porte invité de la soirée simulée annonce les photos actives.

## 0.1.2 — 19/11/2026

- **Filigrane** sur tous les écrans : « BAC À SABLE » en diagonale, répété, avec le nom et la version de l'appli
  (« carnet 3.2.0 — simulation »), cyan peu opaque, sans bloquer aucun clic. Posé par le relais sur chaque page des
  applis simulées (mur de téléphones compris) et sur l'écran du Bac à sable lui-même (« écran de pilotage »). Une
  capture d'écran d'un écran du Bac à sable se reconnaît ainsi au premier coup d'œil. `app/filigrane.py`,
  `frontend/src/lib/Filigrane.svelte` (même dessin), test `tests/test_filigrane.py`.

## 0.1.1 — 19/11/2026

- Journal du conteneur lisible : les serveurs du relais ne changent plus le niveau du journal commun d'uvicorn
  (« Application startup complete » et « Uvicorn running on » étaient masqués) ; une ligne « Bac à sable … prêt »
  donne les ports et le résultat de l'autotest.
- Rappel : « Invalid HTTP request received » veut dire qu'on a parlé en https à un port http (le Bac à sable n'a pas
  de https : ouvrir http://<NAS>:8104).

## 0.1.0 — 19/11/2026

Première version (dossier `docs/dossier.md`, deux passages du conseil).

- 12 applis embarquées, construites depuis leurs dépôts publics au commit noté (`applis.yaml`, `tools/dockerfile.py`),
  lancées à la demande dans leur propre processus, arrêtées après 30 min sans usage ou au-delà de leur mémoire,
  4 au plus en même temps.
- Garde réseau dans chaque appli simulée (aucune sortie, aucun nom résolu), proxy local inexistant pour le reste,
  autotest au démarrage qui bloque tout s'il échoue.
- Relais par port : cookies du navigateur jamais transmis, session de l'appli simulée tenue par le relais, aucun
  `Set-Cookie` renvoyé, bandeau « Bac à sable ».
- Personnes inventées, pièges, copies de vraies fiches de carnet (lecture seule, champs réduits, effacées pour de bon :
  `secure_delete` + `VACUUM`, après 30 jours sauf épinglées).
- Scénarios ; carnet reçoit les personnes (faux iCloud, doubles dans le faux Immich) ; Douze points : soirée montée
  par son API, téléphones simulés à profils, mur de téléphones, QR code pour vrais iPhone.
- Journal des écritures reçues par les faux services et des sorties refusées.
