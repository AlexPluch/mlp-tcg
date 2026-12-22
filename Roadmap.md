# Roadmap

## Deck Twilight : cartes à obtenir (voir `files/deck-twilight.md`)

- [ ] 4 Found Scroll BP01-SPR21
- [ ] 2 Deliver letters BP01-SPR03
- [ ] 2 Twilight Sparkle BP01-CR07
- [ ] 2 Twilight Sparkle BP01-CR01
- [ ] 1 Twilight Sparkle BP01-U01
- [ ] 1 Twilight Sparkle SD01A-U01
- [ ] 2 Time for Clean-up! BP01-SPR02
- [ ] 1 Wire Accident BP01-SPR10
- [ ] Tester la v2 avec des papiers dans des pochettes avant d'acheter
- [x] Passer en v1.1 (2026-12-16) : +Deliver letters, +Head Up to the Night Sky, +Accidentally Burnt Book, -3 Twilight BP01-U01
- [ ] Une fois les cartes reçues : passer au deck v2, puis mettre à jour `assets/wanted-twilight.json` et relancer `wanted.py`
- [x] Revoir la v2 d'après les listes de tournoi (2026-12-22)

## Deck Pinkie Pie

- [x] Photographier le starter Pinkie Pie et les cartes Pinkie Pie du display
- [x] Construire le deck dans `files/deck-pinkie-pie.md`
- [x] Faire la liste d'achats, `assets/wanted-pinkie-pie.json` et l'image `output/wanted-pinkie-pie.png`
- [x] Monter le deck v1 (2026-12-16)
- [x] Relever le numéro de la Pinkie holo sombre (SD01-GR03), compter les Gummy SD01C-SR02 (2)
- [x] Revoir la v2 d'après les listes de tournoi (2026-12-22)
- [ ] 4 Party Cannon BP02-SPR24
- [ ] 4 Pinkie BP02-U05
- [ ] 2 Pinkie SD01C-SR01
- [ ] 2 Pinkie BP01-SR03
- [ ] 1 Pinkie BP01-CR03
- [ ] 1 Time for Clean-up! BP01-SPR02
- [ ] 1 Wire Accident BP01-SPR10
- [ ] Tester la v2 avec des papiers avant d'acheter

## Échanges

- [ ] Poster `output/wanted-twilight.png`, `output/wanted-pinkie-pie.png`, `output/trade.png` et `output/trade-communes.png` sur les groupes Discord
- [ ] Retirer de `assets/trade.json` ou `assets/trade-communes.json` les cartes échangées, puis relancer `wanted.py` (`--colonnes 6` pour les communes)

## Démos

- [x] Monter les 2 decks (2026-12-16)
- [x] Aide de jeu à imprimer : `output/aide-de-jeu.pdf` et page du site
- [ ] Faire une première démo et noter ce qui n'était pas clair dans l'aide de jeu

## Mini-site

- [x] Choisir la forme : générateur Python (`site.py`) + GitHub Pages
- [x] Dépôt git local, decklists JSON, `docs/` généré et vérifié en local
- [x] Publier `AlexPluch/mlp-tcg` (public) et activer Pages sur `main` / `docs` : https://alexpluch.github.io/mlp-tcg/
- [x] Ajouter le dépôt dans la carte des projets de `~/projets/CLAUDE.md`
- [x] Aperçu des cartes en grand, bouton « Copier la liste », pages de deck réorganisées
- [x] FAQ, page Débuter, menu « Apprendre », sommaire des Règles, aperçu des liens dans Discord
- [x] Page Extensions, ressources et FAQ mises à jour (2026-12-22)
- [ ] À la sortie de The Coronation (2027-02-19) : mettre à jour la page Extensions et vérifier si les règles v2.0 passent en anglais
- [x] Partie stratégie : guides, 6 poneys, école, face-à-face, main d'essai, antisèches (2026-12-22)
- [x] Site de référence : nom « MLP TCG », coin d'Alexandre, méta, 7 guides, pages de référence, SEO (2026-12-22)
- [x] Choisir un nom de domaine : `poneytcg.fr` (2026-12-22)
- [ ] Acheter `poneytcg.fr` (Alexandre), poser les DNS, le déclarer dans GitHub Pages, puis changer `SITE` dans `site.py`
- [ ] Déclarer le site et `sitemap.xml` dans la Google Search Console (compte Google d'Alexandre)
- [x] Rubrique Compétition : guide, vidéos, 4 outils, 5 mini-vidéos (2026-12-22)
- [ ] Publier les mini-vidéos (textes dans `output/publications.md`)
- [ ] Demander à Flutterguy et Kidzncardz l'accord pour monter de courts extraits
- [ ] Après l'achat du domaine : prévenir les joueurs de sauvegarder leur carnet, puis changer `SITE` dans `mini_videos.py` et `site.py`, refaire les vidéos
- [ ] Demander à PonyRec son accord pour afficher les visuels
- [ ] Mettre à jour la page Méta chaque mois (chiffres DreamTCG) et dès qu'un tournoi français est connu ; revoir les prix de `files/acheter.md`
- [ ] Après les premières vraies parties : corriger les guides et le face-à-face, écrire une partie commentée tour par tour
- [ ] Lire les cartes en anglais : les tournures fréquentes traduites
- [ ] Compléter `files/faq.md` avec les questions posées pendant les démos
- [ ] Autres idées : decks des copains, « nos parties » (Google Form lu par `site.py`), appli téléphone (PWA)
