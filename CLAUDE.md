# mlp-tcg

My Little Pony TCG (Kayou) : decks, règles, conseils de jeu, listes d'échange avec visuels.

## Commandes
- Image « WANTED » pour Discord : `python3 -I wanted.py prive/assets/wanted-<deck>.json --dry-run`, puis sans `--dry-run`. Elle télécharge les visuels manquants depuis PonyRec vers `assets/cartes/<numéro>.webp` et écrit `output/wanted-<deck>.html` et `.png`.

- Mini-site : `python3 -I site.py --dry-run`, puis sans `--dry-run`. Il lit `assets/*.json` et `files/*.md`, complète le cache `assets/ponyrec-images.json` (adresses og:image, aucune image téléchargée) et écrit `docs/` (public, servi par GitHub Pages) puis, si `prive/coin.py` existe, `prive/site/` (le même site avec les pages personnelles, à ouvrir en local). Aperçu local : `python3 -m http.server 8765 --directory docs`.
- Aide de jeu : modifier `assets/aide-de-jeu.html` (fragment HTML + SVG, styles `.feuille` dans `site.py`), relancer `site.py`, puis le PDF : `google-chrome --headless --user-data-dir=$(mktemp -d) --no-pdf-header-footer --print-to-pdf=output/aide-de-jeu.pdf file://$PWD/docs/aide-de-jeu.html`. Vérifier qu'elle tient en 2 pages.

- Style : `assets/style.css` (variables jour / nuit au début, impression à la fin), couleurs et symbole de chaque deck dans `assets/decks-style.json`, décor de l'accueil dans `assets/scene-accueil.html`, arc-en-ciel des pages dans `assets/ciel.svg`. Dessins originaux seulement. Le style d'un outil se préfixe par son identifiant (`#quiz .resultat`) : une classe seule touche les autres outils (l'analyseur a perdu ses résultats comme ça). Tout texte garde un contraste de 4,5 sur son fond, de jour comme de nuit.

- Aperçus des liens (Discord, réseaux) : `python3 -I apercus.py --dry-run`, puis sans, puis `site.py`. Écrit `docs/apercu-site.jpg` et `docs/apercu-<deck>.jpg` (dessins originaux) ; à refaire si un dessin, une couleur ou un nom de deck change.
- Texte sur un dégradé : mesurer le contraste sur les pixels de la page affichée, pas sur la couleur déclarée. `bandeau` dans `assets/decks-style.json` remplace `fonce` quand il est trop clair pour du texte blanc.
- Vidéos (ambiance de conte) : `python3 -I recap_video.py --dry-run`, puis sans (1 à 3 min ; `--seulement tcg|poney|meta|regles|mulligan|decks`). Dessin dans `assets/recap-scene.html` (le `--dry-run` donne l'adresse d'aperçu, `&t=8` = l'image à 8 s), durée, musique et textes à coller dans `VIDEOS` de `recap_video.py`. Sorties : `output/recap-<nom>.mp4/.jpg/.txt` (à poster) et `docs/mini-<nom>.mp4/.jpg` (version légère du site ; `--site-seulement` ne refait qu'elle). Titres affichés sur le site : `assets/mini-videos.json`. Musique épique dans `musique.py` (signature ré la sol ré et galop, la même pour toutes les vidéos), calée sur `coupes`, `coups`, `eclats` et `attente` de `VIDEOS` ; `--musique-seulement` refait le son sans recalculer les images. Tout est original : aucun personnage, logo, symbole officiel (cutie mark) ni musique de la série.
- Vidéo longue YouTube (« Apprendre à jouer », 16:9, sans voix, 8 min 39) : `python3 -I tuto_video.py --dry-run`, puis sans (quelques minutes ; `--textes-seulement`, `--musique-seulement`). Textes et partie jouée à l'écran dans `assets/tuto-scene.html` : un appel à `dit()` = une phrase, sa durée suit le temps de lecture, les chapitres et la musique se calent tout seuls. Sorties : `output/tuto-jouer.mp4/.jpg/.txt/.srt`. L'exemple « Un tour complet » est aussi dans `files/debuter.md` : changer les deux. Elle est en ligne et montrée sur Débuter : `APPRENDRE` dans `site.py` (identifiant, chapitres), affiche `docs/mini-apprendre.jpg` à refaire à la main (`ffmpeg`, 960 px) si la miniature change.
- Dessins communs aux vidéos : `assets/dessins.js` (poney, château, nuages, symboles), chargé par les deux scènes. Le modifier change toutes les vidéos.
- Récap mensuel de la méta : mettre à jour `assets/meta.json`, puis revoir à la main dans la scène le mois (vidéos `meta` et `decks`), la partie « Et Pinkie Pie ? », `FRANCE` et `FORCES`, et les textes `meta` et `decks` de `recap_video.py`. Dire « les plus joués », pas « les meilleurs ».

## Règles
- Outils interactifs : `assets/outil-<slug>.html` et `.js` (liste `OUTILS`), données dans `localStorage` seulement. Toute nouvelle donnée gardée ou tout nouveau service externe se déclare dans `page_mentions`.
- Hors ligne : `assets/sw.js` (modèle rempli par `site.py`, copié dans `docs/sw.js`). Pages : réseau d'abord, copie en secours ; ne pas passer en « copie d'abord », qui bloquerait les visiteurs sur l'ancien domaine. Tout nouveau fichier du site doit être dans `fichiers` (`main`), sinon il n'est pas gardé.
- Carnet du compagnon : format de sauvegarde `mlp-carnet` version 1. Un champ ajouté se valide dans `lireSauvegarde`, et les anciens fichiers doivent rester lisibles.
- Ma collection (`assets/outil-collection.*`) : cartes, decks du chapitre 1 et starters viennent de `donnees_collection`, qui refuse une liste qui n'a pas 70 cartes. Données dans `localStorage['mlp-collection']`, fichier `mlp-collection` version 1 : un champ ajouté se valide dans `propre`, et les anciens fichiers doivent rester lisibles.
- Vidéos (`assets/videos.json`) : lecteur YouTube chargé au clic, jamais de fichier ni d'extrait copié. Un minutage se vérifie dans la vidéo ou ses sous-titres. Ne pas dévoiler le gagnant.
- Mini-vidéos : uniquement nos textes et nos chiffres. Pas de visuel Kayou, pas d'extrait d'une autre chaîne ; citer la chaîne et la minute.
- Aucun règlement de tournoi officiel connu : sur `competition.md`, séparer la règle (numéro) de la proposition du site.
- Une règle du jeu se vérifie dans le règlement officiel v1.3.0 (lien dans `files/regles.md`, lisible avec `pdftotext -layout`), pas de mémoire ni dans un guide seul.
- **Privé :** tout ce qui est personnel (decks montés, guides de ces decks, face-à-face, antisèches, échanges) vit dans `prive/`, ignoré par ce dépôt et sauvegardé dans un dépôt privé à part (`git -C prive …`, push avec l'accord d'Alexandre). `About.md` et `Roadmap.md` y sont aussi, avec un lien symbolique à la racine. `verifier_public` arrête la génération avant toute écriture si une donnée personnelle ou un lien vers une page privée arrive dans `docs/` : corriger le texte, ne pas assouplir `INTERDITS`. Ne jamais faire lire `prive/` par une page publique.
- Une fiche par deck : `prive/files/deck-<poney>.md` (version montée, banc, version visée, liste d'achats). Les conseils de jeu sont dans `prive/files/guide-<poney>.md`, et leur résumé d'une page dans `prive/files/antiseche.md`.
- Vérifier le texte d'une carte sur le wiki fan ou PonyRec avant de la conseiller ; le lien PonyRec d'une carte est sur sa page du wiki ; s'il y manque, lire l'`og:image` des fiches PonyRec voisines, qui contient le numéro de la carte. Ne jamais deviner un identifiant PonyRec.
- Visuels nommés par numéro de carte (`BP01-SPR21.webp`).
- Tout script qui modifie quelque chose propose `--dry-run`.
- Une decklist modifiée dans `prive/files/deck-<poney>.md` doit l'être aussi dans `prive/assets/deck-<poney>.json` (le site affiche le JSON), et la version visée dans `prive/assets/deck-<poney>-v2.json` (page Main d'essai). Quand une v2 est montée, revoir aussi `ESSAIS` dans `prive/coin.py`, le guide et l'antisèche.
- `prive/coin.py` lit des repères dans les fiches de deck : « **Plan de jeu », et les titres « Banc », « Mise à jour possible », « Version visée », « Liste d'achats ». Ne pas les renommer sans adapter `REPLIS` / `page_deck`.
- FAQ (`files/faq.md`) : `## ` = thème (repris dans le sommaire), `### ` = question ; chaque réponse cite le numéro de la règle officielle quand elle existe. Les litiges de tournoi y sont aussi : pas de deuxième liste dans `competition.md`.
- Nouvelle page Markdown : l'ajouter dans `PAGES_MD`, `TITRES` (titre Google, 60 caractères environ), `DESCRIPTIONS` et `MENU` de `site.py` (2e ligne comprise), et dans `CHEMINS` (accueil). Le sitemap suit tout seul.
- Menu : 5 rubriques, 5 pages au plus par rubrique (il tient sur une ligne au téléphone). Avant d'ajouter une page, voir si une page existante peut l'accueillir. Page hors menu : `SOUS`. Page fusionnée ou renommée : garder l'ancienne adresse dans `REDIRECTIONS`.
- Grand titre et bas de page : `SUITES_TITRE` (la suite du h1, qui nomme le jeu ; le nom court reste dans le menu et la recherche) et `CONTINUER` (trois liens « Pour continuer ») dans `site.py`. Toute nouvelle page publique y entre. Les guides de deck renvoient aux autres decks. Le bloc est masqué à l'impression : l'aide de jeu doit tenir en 2 pages.
- Page À propos (`page_a_propos`) : sources et méthode, citée comme page de l'auteur dans les données structurées. La revoir si une source ou une façon de vérifier change.
- Page Vidéos et ressources : sa fin vient de `files/ressources.md`.
- Les pages publiques s'adressent à tous : pas de « mes decks », pas de prénom, pas de version personnelle (« v1.1 »). Les listes « chapitre 1 » des guides sont dans `assets/decks-chapitre1.json`, indépendantes des decks montés.
- Une ligne `{{nom}}` dans une page Markdown est remplacée par un schéma ou un tableau calculé (`blocs_meta`, `blocs_cartes`). Les chiffres de la méta sont dans `assets/meta.json`.
- La méta France est une **estimation** : le dire sur la page tant qu'il n'y a pas de résultats français, et ne jamais inventer de pourcentages.
- Effets en français : `assets/cartes-chapitre1.json` (toutes les cartes SD01, BP01, PR). Une carte corrigée là doit l'être aussi dans les decklists qui la citent.
- Guide d'un deck : `files/poney-<slug>.md` (un paragraphe d'intro, repris sur la page Guides de deck, puis « Comment elle gagne », main de départ, partie, erreurs, « Comment la battre » et « Version chapitre 1 », titre qui fait afficher la liste de `CHAPITRE_1`) et sa liste de tournoi dans `assets/listes-tournoi.json` (relevée sur DreamTCG : joueur, place, tournoi, date ; `cles` = cartes clés). `site.py` refuse une liste qui n'a pas 50 cartes.
- Exercice dans une page Markdown : une ligne `?> question`, puis des lignes `> réponse` (repliée sur le site).
- Stratégie : séparer ce qui est sourcé (textes, règles, listes) de l'analyse, et dire quand elle n'est pas testée en partie.
- Aperçu des cartes : un numéro cité dans un texte (`BP01-CR07`) devient tout seul un lien (`lier_cartes`), et `site.js` montre le visuel au survol, la carte en grand au clic. Les données viennent de `docs/visuels.js` (`preparer_visuels`), chargé au premier besoin. Une carte sans identifiant PonyRec reste en texte. Decklists : `classe="grille deck"`.
- Page Cartes : les filtres (type, personnage, coût, rareté) lisent les attributs `data-*` écrits par `tableau_cartes` et sont gardés dans l'adresse (`cartes.html?poney=Rarity&cout=m2`, `m` = au plus). Ne pas renommer ces paramètres : des liens partagés les utilisent.
- Page Extensions et raretés : texte dans `files/extensions.md`, cartes dans `assets/extensions.json` (numéro, ID PonyRec et effet vérifiés sur la carte). Un groupe avec `deck` s'affiche dans le guide de ce deck, le groupe sans `deck` à la place de `{{retraits}}`.
- Recherche du site : `index_recherche` découpe chaque page générée à ses titres h1 à h3 (identifiants posés par `ancrer`), et `assets/recherche.js` contient la fenêtre. Chargée au premier clic seulement. Une page nouvelle y entre toute seule ; un bloc à exclure va dans `Passages.CLASSES`. Les mots tapés ne doivent jamais partir au serveur : les liens vers la page Cartes passent par `#q=`, pas `?q=`.
- Référencement : la date de chaque page (bas de page, sitemap, données structurées) vient de `assets/dates-pages.json`, tenu par `site.py` : elle ne change que si le texte de la page change. Ne pas la forcer. Écrire « Mon Petit Poney » une ou deux fois par page au plus, seulement là où c'est naturel. Une vidéo de 30 s ou plus se décrit dans `assets/mini-videos.json` (`secondes`, `date`, `description`).
- `docs/` est généré : ne pas le modifier à la main, relancer `site.py`.
- Dépôt public : `.gitignore` en liste blanche ; jamais de visuel (`assets/cartes/`, `*.webp`, `*.png`) dans git. Exceptions : `icone-*.png`, l'icône du site (emoji de la police libre Noto), `docs/mini-*.jpg`, les couvertures de nos vidéos, et `docs/apercu-*.jpg`, les aperçus des liens (dessins originaux).

## Interdits
- Jamais de secret dans un fichier (variables d'environnement). Ne pas lire les fichiers `.env*`.
- Ne pas publier ni revendre les visuels Kayou/Hasbro : usage perso (listes d'échange) seulement. Le site les affiche depuis PonyRec, il ne les héberge pas.

## Publication
- Dépôt public `AlexPluch/mlp-tcg`, site https://poneytcg.fr/ (Pages sur `main` / `docs`, domaine déclaré par `docs/CNAME`, écrit par `site.py` d'après `SITE` : ne pas l'enlever ; l'ancienne adresse https://alexpluch.github.io/mlp-tcg/ y renvoie). Mise à jour : `python3 -I site.py`, commit, puis push avec l'accord d'Alexandre.

## Suivi
- Suivi : `About.md` dans ce dossier (état, décisions et leur raison).
