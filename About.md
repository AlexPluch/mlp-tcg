# mlp-tcg

**But :** suivre mes decks du My Little Pony TCG de Kayou (VO anglaise, 2026) : règles, listes, évolutions, cartes à acheter ou échanger, conseils de jeu. Objectif : avoir 2 decks prêts (Twilight Sparkle et Pinkie Pie) pour faire des démos.

## Contenu

| Fichier | Rôle |
|---|---|
| `files/debuter.md`, `files/faq.md` | Parcours pour un nouveau joueur ; questions fréquentes |
| `files/extensions.md`, `assets/extensions.json` | Extensions sorties en anglais ; cartes à viser pour les 2 decks (grilles de la page Extensions) |
| `files/regles.md` | Résumé des règles de construction et de jeu, vocabulaire des cartes |
| `files/deck-twilight.md` | Deck Twilight : version v1.1 montée (v1 + 3 changements), banc, version v2 visée, liste d'achats, conseils de jeu |
| `files/deck-pinkie-pie.md` | Deck Pinkie Pie (Objets) : version v1 proposée, banc, liste d'achats, conseils de jeu, points à vérifier |
| `assets/wanted-<deck>.json`, `assets/trade.json`, `assets/trade-communes.json` | Listes des cartes recherchées et des cartes à échanger (entrées de `wanted.py`) |
| `assets/cartes/<numéro>.webp` | Visuels des cartes, téléchargés depuis PonyRec |
| `assets/deck-<poney>.json` | Decklists structurées (numéro, ID PonyRec, coût/Insp., effet), entrées de `site.py` |
| `assets/aide-de-jeu.html`, `output/aide-de-jeu.pdf` | Aide de jeu A4 recto verso : source (fragment HTML + SVG) et PDF à imprimer |
| `files/meta.md`, `assets/meta.json` | Page Méta : textes, et chiffres des schémas (estimation France, décembre, saisons) |
| `files/poney-<slug>.md`, `assets/listes-tournoi.json`, `assets/decks-chapitre1.json` | Les 7 guides de deck : texte, liste de tournoi, version chapitre 1 |
| `files/{lexique,starters,acheter,raretes,stories-scenes}.md` | Pages de référence |
| `assets/{cartes-chapitre1,starters,stories}.json` | Les 257 cartes du chapitre 1 avec leur effet en français, le contenu des 6 starters, les 12 histoires |
| `files/competition.md`, `assets/videos.json` | Guide de la compétition ; 18 vidéos de tournoi présentées en français |
| `assets/outil-*.html`, `.js` | Outils : organisateur de tournoi, analyseur de deck, compagnon de partie, défi du jour |
| `mini_videos.py`, `assets/mini-videos.json` | 5 mini-vidéos verticales pour les réseaux ; textes à coller dans `output/publications.md` |
| `site.py`, `docs/` | Site statique « MLP TCG » (GitHub Pages), généré depuis les JSON et les fiches |
| `wanted.py` | Génère l'image « WANTED » pour Discord (HTML puis PNG via Chrome headless) |
| `output/wanted-twilight.png`, `output/wanted-pinkie-pie.png`, `output/trade.png`, `output/trade-communes.png` | Images à poster sur les groupes Discord d'échange |
| `Roadmap.md` | Achats en cours, montage du deck Pinkie, démos |

## Ressources

- Base de cartes et deck builder : [PonyRec](https://ponyrec.net/) (visuels : balise `og:image` de `https://ponyrec.net/cards/<id>`).
- Wiki fan, avec le texte des cartes et le lien PonyRec de chaque carte : [kayoumylittleponycardgame.miraheze.org](https://kayoumylittleponycardgame.miraheze.org/wiki/BP01_set_list).
- Règles et guides : [Collector's Edge](https://collectorsedge.co.uk/pages/how-to-play-my-little-pony-tcg), [Cottier TCG – Fantasy Wonderland](https://cottiertcg.com.au/blog/my-little-pony-tcg-fantasy-wonderland-guide).
- Outils, vidéos, guides et analyse des listes de tournoi : voir `files/ressources.md` (DreamTCG, Flutterguy…).
- Achat et échange : eBay (.fr / .de, annonces « pick your card »), Vinted, Whatnot, boutique locale, groupes Discord.

## État

- **2026-12-08 :** analyse du starter Twilight et du display Fantasy Wonderland à partir des photos de mes cartes, puis construction du deck.
- **2026-12-11 :**
  - Deck Twilight v1 monté.
  - Liste d'achats établie (11 cartes différentes, 20 exemplaires).
  - Projet créé, 11 visuels téléchargés, `output/wanted-twilight.png` généré.
  - Deck Pinkie Pie v1 construit (photos du starter et du lot Pinkie), pas encore monté.
  - Liste d'achats Pinkie (9 cartes différentes, 20 exemplaires) et liste d'échange (14 cartes différentes, 17 exemplaires).
  - 3 Événements Twilight trouvés dans le lot Pinkie (v1.1 du deck Twilight).
  - Images `wanted-pinkie-pie.png` et `trade.png` générées (34 visuels en tout).
- **2026-12-12 :**
  - La Pinkie holo est SD01-GR03 (Pre-plan : tous tes personnages +1), elle reste dans le deck. Les 2 Gummy SD01C-SR02 sont bien là.
  - Deck Pinkie v2 (après achats) écrit dans `files/deck-pinkie-pie.md`.
  - Liste wanted Pinkie ramenée à 16 cartes pour correspondre exactement à la v2, et image régénérée.
  - Conseils de jeu Pinkie complétés sur le modèle du deck Twilight (mulligan, tours 1-3, milieu de partie, Objets, Retirement Area, histoire, pièges).
  - Nouveau lot d'échange identifié sur le wiki (5 photos). Liste séparée en 2 : `trade.json` (rares et holos, 14 cartes) et `trade-communes.json` (communes et peu communes, 27 cartes). 2 versions alternatives repérées : ※BP01-GR06 Rarity et ※SD01-ER04 Night.
  - Le Treat ※TK-01 (promo NYCC / Pony Day) est en dessin au trait, mais PonyRec n'a que la version en couleurs : le visuel de l'image ne correspond pas exactement.
  - La « Pinkie 3/5 sans texte » du banc est SD01-C03, mise à l'échange.
  - `wanted.py` : pastilles de couleur ajoutées pour les raretés Promo et Token.
  - Ressources compétitives relevées dans `files/ressources.md` : DreamTCG (decklists des tournois thaïlandais, 2-3 extensions d'avance), chaîne YouTube Flutterguy. Pistes : Trixie BP01-SR14 et Wire Accident BP01-SPR10 pour Twilight, garder 4 BP01-U01.
  - Mini-site : dépôt git local créé (`main`, `.gitignore` en liste blanche), decklists JSON (`assets/deck-twilight.json`, `assets/deck-pinkie-pie.json`), `site.py` écrit, `docs/` généré et vérifié en local (ordinateur et mobile). La Twilight « cadre doré » est PR13 (promo Gold 5/5, Licornes +1).
  - Publié : dépôt public [AlexPluch/mlp-tcg](https://github.com/AlexPluch/mlp-tcg), GitHub Pages sur `main` / `docs` : https://alexpluch.github.io/mlp-tcg/
- **2026-12-16 :** images du site corrigées. Les cartes SD01C ont bien une fiche PonyRec (300 à 318) et Pinkie SD01-RR03 aussi (319) : c'est le wiki qui ne donne pas le lien. Les cartes Story s'affichent en paysage. `trade-communes.png` montre les 27 cartes.
  - Site : aperçu des cartes en grand (`<dialog>`, flèches, Échap), bouton « Copier la liste » (decks et échanges), pages de deck réorganisées (plan, conseils, decklist, puis banc / v2 / achats repliés).
  - Les 2 decks sont montés : Twilight v1.1 et Pinkie Pie v1.
  - Aide de jeu A4 recto verso (`assets/aide-de-jeu.html`, page du site, `output/aide-de-jeu.pdf`), schémas SVG dessinés pour l'occasion.
  - Règles vérifiées sur le règlement officiel v1.3.0. Conseils corrigés : Pre-plan ne se déclenche que quand la carte est retirée en tant que Plan (Pinkie SD01-GR03, Twilight BP01-SR01, Trixie BP01-SR14) ; le vainqueur d'un Contact ne fait pas d'action ; Intervene débloque mon histoire mais ne ralentit pas l'adversaire ; l'Inspiration est en bas à droite.
  - Site : pages Débuter (`files/debuter.md`) et FAQ (`files/faq.md`, réponses avec les numéros du règlement officiel), regroupées avec l'aide de jeu et les règles sous « Apprendre » ; balises `og:` pour l'aperçu des liens dans Discord.
- **2026-12-22 :** passe complète sur le site (225 liens externes contrôlés, tous valides).
  - Page Extensions : BP02 Discord!!!, BP03 Nightmare Night et BP04 Hearth's Warming Eve existent en anglais (l'ancienne page Ressources disait le contraire) ; The Coronation annoncée pour le 2027-02-19. En France, seul Fantasy Wonderland trouvé en boutique en ligne.
  - Ressources : statistiques DreamTCG de décembre (34 decks), 2 vidéos récentes, jeu en ligne. FAQ : Treat / Present et mélange des extensions.
  - Constat : 7 decks Twilight sur 8 jouent 4 BP01-U01 et 4 SD01A-U01, que la v2 visée retire. La v2 a été refaite dans ce sens (voir Décisions) ; liste d'achats Twilight ramenée de 20 à 15 cartes et image régénérée.
  - Deck Pinkie Pie v2 refaite d'après 7 listes de tournoi, 15 cartes à trouver (au lieu de 16), image régénérée. Erreur corrigée dans Ressources : son dernier bon résultat est une victoire le 15 août 2026, pas une 2e place en juillet.
  - Site axé sur la stratégie : guides des 2 decks, face-à-face, 6 fiches de poneys avec une liste de tournoi, école (6 leçons, exercices), main d'essai, antisèches A4 (`output/antiseches.pdf`). Nouveau menu : Accueil, Decks, Stratégie, Apprendre, Échanges, Ressources.
  - Critère de mulligan revu par simulation (200 000 tirages par deck) : 2 personnages à 3 ou moins, dont un à 1 ou 2. L'ancien critère Twilight (un Owlowiscious et 2 personnages à 1-2) n'arrivait que 36 fois sur 100.
  - **Site de référence en 5 lots** (publié) : nouveau nom « MLP TCG », rubrique « Le coin d'Alexandre », page Méta avec 3 schémas, 7 guides de deck complets (le 7e : deck à Presents) avec une version chapitre 1, 257 cartes traduites avec recherche, lexique, comparatif des starters, guide d'achat, raretés, histoires et Scènes, SEO (titres, canoniques, sitemap, données structurées), mentions légales. 33 pages.
  - Prix relevés le 22/12 : starter 19,90 €, booster 3 €, display 59,90 € (Playin, Les Gentlemen du Jeu), souvent en rupture.
  - Constat : 5 listes de tournoi sur 71 ont au moins 40 cartes du chapitre 1, dont 4 Twilight. Aucun tournoi français trouvé.
  - **Rubrique Compétition** (publiée) : guide, vidéos, 4 outils, 5 mini-vidéos. Vérifié : rondes suisses de 4 à 33 joueurs sans revanche ni double exemption ; mêmes chances que `site.py` dans l'analyseur.
  - Aucun règlement de tournoi officiel ni tournoi français trouvé.
- **Prochaine étape :** acheter `poneytcg.fr`, puis déclarer le site dans la Search Console ; faire une démo ; poster les 4 images sur Discord ; partager le lien du site avec les copains.

## Décisions

- **Story Twilight : The Ticket Master**, plutôt que *Searching for Elements of Harmony* (le starter). Le deck pioche déjà beaucoup ; il lui manque de l'énergie (étape III : +1 Scène) et de la force en combat (étape II : +2). Searching for Elements reste l'alternative si le deck manque de cartes en main.
- **Story Pinkie : Party of One**, plutôt que *Feeling Pinkie Keen* (le starter). Son étape II trouve un Objet et remplit la Retirement Area, ce qui active Pinkie U02, Meteor Shower et Make a Cake. Feeling Pinkie Keen reste l'alternative si je veux le -2 plus tôt (étape II) et la récupération d'Objet (étape III).
- **Deck Pinkie tourné vers les Objets** plutôt que vers les Cutie Mark Crusaders ou les Earth Ponies : c'est là que le starter et le lot ont le plus de cartes qui se combinent.
- **Time for Clean-up! dans le deck Pinkie**, pas dans Twilight : Twilight a déjà son retrait (SD01A-SR01), Pinkie n'en avait pas.
- **Cartes écartées et pourquoi :**
  - Twilight Alicorne PR01 (7/8) : aucun effet.
  - Pillow Fight : -1 seulement, bien plus faible que Twilight CR01 (-3).
  - Canterlot Tower : même effet que Golden Oak Library, donc inutile.
  - Personnages sans effet (Spike SD01A-C03/C04, Twilight SD01A-C01/C02, SD01-C01) : remplacés par des cartes qui piochent, boostent ou retirent.
  - Pinkie : Gummy C04, Mrs. Cake C03 (sauf 1), Pinkie U06 et la 2e paire de C02 sont sans effet ; Award Ceremony et Rain Under the Roof servent de remplaçants.
  - Mis en échange : les cartes Applejack, Rarity, Fluttershy et Rainbow Dash, les Cutie Mark Crusaders, Silver Spoon, Granny Smith et Diamond Tiara, qui n'entrent dans aucun de mes 2 decks.
  - Pas dans la liste d'échange : les 4 Alicornes PR01 (gardées, confirmé le 2026-12-12).
  - 2026-12-12 : tout le reste du lot Pinkie hors deck part à l'échange (Pinkie SD01-C03, Mrs. Cake C03 ×3, Gummy C04 ×4, Gummy C05 ×2). Toutes les cartes Twilight et Spike restent chez moi pour le moment, même celles du banc et les 3 BP01-U01 sorties en v1.1.
- **Échange : 2 images** plutôt qu'une, une pour les rares et holos et une pour les communes. Les gens repèrent tout de suite les cartes de valeur, et l'image des communes passe à 5 colonnes pour rester lisible.
- **Visuel pour Discord : une image PNG**, plutôt qu'un PDF ou une liste de noms. Discord affiche l'image directement, et les gens reconnaissent les cartes au visuel et au numéro.
- **Génération en local :** Python stdlib et Chrome headless avec un profil jetable, pour ne pas toucher au profil Chrome habituel. Pas d'API payante.
- **Pas de dépôt Git** pour l'instant : projet perso de notes et d'images.
- **Mini-site : générateur Python stdlib + GitHub Pages** (2026-12-12). Gratuit, mis à jour par `site.py` + push, réutilise les JSON et fiches existants. Rejetés : page Claude partagée (dépend de Claude, pas modifiable par les copains), Quartz (Node.js à installer), Google Sites (tout à la main), Obsidian Publish (payant).
- **Git : le projet passe sous git** (2026-12-12), alors qu'il n'en avait pas, parce que GitHub Pages en a besoin. Dépôt public (Pages gratuit l'exige), donc visuels exclus par le `.gitignore` et affichés depuis PonyRec.
- **Aide de jeu : page HTML imprimable avec schémas SVG** (2026-12-16), plutôt que des captures de cartes : publiable sans visuel Kayou, nette à l'impression, et le même fichier sert au site et au PDF.
- **Écartés pour le site** (2026-12-16) : courbe de coût et filtres (peu utiles avec 2 decks), PWA (le site s'affiche déjà bien sur mobile), « Nos parties » tant qu'on ne joue pas régulièrement.
- **Twilight v2 : le plan « Événements en défausse » sans Owlowiscious** (2026-12-22), validé par Alexandre, sur le modèle des listes de tournoi (DreamTCG). Remplace l'ancienne v2 (4 Owlowiscious SR07, 4 SD01A-SR01, 2 Super Spicy Sauce…, dans l'historique git), qui demandait 20 cartes. 3 CR01 et 3 CR07 au lieu de 4, pour limiter les achats. À tester avant d'acheter.
- **Pinkie Pie v2 : Party Cannon et BP02-U05** (2026-12-22), validé par Alexandre, sur le modèle des listes de tournoi. Abandonnés : Flying Device, BP01-GR03, BP01-U05, BP01-GR09, BP01-CR09 et le 3e Gummy BP01-SR09. Remis à une v3 : BP02-GR03 et BP02-CR03, plus rares. À tester avant d'acheter.
- **Site : la stratégie d'abord** (2026-12-22), demandé par Alexandre, sur le modèle de `lorcana-site`. Les conseils quittent les fiches de deck pour des guides ; une seule page pour l'école et une seule pour les antisèches, plus simples à tenir à jour. Le face-à-face est écrit avant les premières parties, donc à corriger ensuite.
- **Cartes des nouvelles extensions : des pistes, hors listes d'achats** (2026-12-22), tant que je n'ai ni joué ni décidé d'acheter. PR07 Twilight, jouée en tournoi, n'est pas citée : je ne l'ai trouvée qu'en promo chinoise.
- **Site public « MLP TCG », avec un coin perso** (2026-12-22), demandé par Alexandre : le but est de devenir une référence en français. Les pages publiques parlent à tous ; « mes decks » et « mes échanges » sont dans la dernière rubrique (prénom seulement).
- **Méta France présentée comme une estimation**, en rangs et sans pourcentages : je n'ai trouvé aucun résultat français. Rejeté : inventer des parts de deck.
- **Pas de version chapitre 1 pour le deck à Presents** : ses cartes n'existent que dans BP04.
- **Cartes traduites en texte, sans visuel** sur la page Cartes : page légère (42 Ko), rien demandé à PonyRec. Les effets sont résumés, pas traduits mot à mot.
- **SEO comme sur `lorcana-site`** : canoniques, sitemap, adresse unique (`SITE`). Pas de données structurées FAQ (Google ne les affiche plus), pas de `robots.txt` (lu seulement à la racine du domaine).
- **Domaine : `poneytcg.fr`** (2026-12-22), choisi par Alexandre, pas encore acheté. Rejetés : `ponytcg.fr` (le .com est pris), `poneydeck`, `guideponeytcg`, `cartesponey` (évoque les cartes de collection), `galopdeck`. Un site utilisateur par compte GitHub, mais chaque dépôt peut avoir son propre domaine : Lorcana ne bloque donc pas MLP. Conseil : un nom sans « MLP » ni « My Little Pony », marques de Hasbro.
- **Pas de best of monté à partir des vidéos des autres** (2026-12-22) : elles appartiennent à leurs auteurs, et les plateformes les retirent. À la place, des mini-vidéos originales qui citent la chaîne et la minute. Un vrai montage reste possible avec l'accord écrit d'une chaîne.
- **Pas de simulateur de partie ni de deck builder** : DreamTCG, PonyRec et MLPTCG (nickllages) le font déjà. Le site mise sur le français, l'arbitrage, l'organisation de tournois et l'entraînement au Contact.
- **Outils sans compte ni serveur** : tout reste dans le navigateur, donc gratuit et sans donnée personnelle à gérer.
- **Fluidité** (2026-12-22, téléphone moyen simulé) : le site affichait déjà en 0,5 à 0,8 s sans saccade. Gardé : préchargement de la page au survol ou à l'appui (Chrome, Edge ; premier affichage 212 → 124 ms), connexion anticipée au serveur des visuels, cartes voisines chargées dans l'aperçu, cadre de couleur avant l'arrivée des images.
  - Rejeté après mesure : fondu entre les pages (`@view-transition`, + 60 ms) et prérendu complet (pas plus rapide que le préchargement).
  - Rejeté : miniatures hébergées ici (les visuels ne nous appartiennent pas). Les images PonyRec font 75 Ko en moyenne.
- **Hors ligne et installation** (2026-12-22) : les pages, les outils et les règles marchent sans réseau après une première visite (testé serveur coupé, 39 pages). Pages en « réseau d'abord », copie après 2,5 s sans réponse.
  - Rejeté : « copie d'abord », plus rapide, mais une page corrigée resterait masquée et les visiteurs seraient bloqués sur l'ancienne adresse au passage à `poneytcg.fr`.
  - Le carnet et le tournoi en cours sont liés à l'adresse du site : **sauvegarder le carnet avant le changement de domaine**, puis le reprendre sur le nouveau.
- **Sauvegarde du carnet par fichier**, sans compte ni serveur. Une reprise complète le carnet sans doublon ; un fichier non conforme est refusé.
- **Rose du menu foncé** (`#ff4081` → `#d81b60` sous le texte blanc) : contraste 3,3 → 5.
- **Aperçu Discord sans image :** titre et description seulement, pour ne pas publier de visuel Kayou.
- **Visuels Kayou/Hasbro** gardés pour un usage perso (listes d'échange), pas pour une publication ou une revente.
