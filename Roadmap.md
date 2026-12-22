# Roadmap

## Deck Twilight : cartes à obtenir (voir `files/deck-twilight.md`)

- [ ] 4 Found Scroll BP01-SPR21
- [ ] 2 Twilight Sparkle SD01A-SR01
- [ ] 2 Super Spicy Sauce BP01-SPR22
- [ ] 2 Twilight Sparkle BP01-CR07
- [ ] 1 Twilight Sparkle BP01-CR01
- [ ] 2 Twilight Sparkle BP01-C02
- [ ] 2 Spike BP01-C14
- [ ] 1 Owlowiscious BP01-SR07
- [ ] 2 Owlowiscious SD01A-SR02
- [ ] 1 Search the Library SD01A-SPR02 (bonus)
- [ ] 1 Experience Report SD01A-SPR03 (bonus)
- [ ] Ou bien un 2e starter Twilight, qui couvre SR01, SR02 et les 2 bonus
- [x] Passer en v1.1 (2026-12-16) : +Deliver letters, +Head Up to the Night Sky, +Accidentally Burnt Book, -3 Twilight BP01-U01
- [ ] Une fois les cartes reçues : passer au deck v2, puis mettre à jour `assets/wanted-twilight.json` et relancer `wanted.py`

- [ ] Revoir la v2 avant d'acheter : garder 4 BP01-U01 et 4 SD01A-U01 comme les listes de tournoi ? (`files/ressources.md`)

## Deck Pinkie Pie

- [x] Photographier le starter Pinkie Pie et les cartes Pinkie Pie du display
- [x] Construire le deck dans `files/deck-pinkie-pie.md`
- [x] Faire la liste d'achats, `assets/wanted-pinkie-pie.json` et l'image `output/wanted-pinkie-pie.png`
- [x] Monter le deck v1 (2026-12-16)
- [x] Relever le numéro de la Pinkie holo sombre (SD01-GR03), compter les Gummy SD01C-SR02 (2)
- [ ] Cartes à obtenir pour la v2 : 3 Flying Device BP01-SPR25, 2 Time for Clean-up! BP01-SPR02, 3 Pinkie BP01-GR03, 2 Pinkie BP01-U05, 2 Pinkie BP01-SR03, 1 Pinkie BP01-CR03, 1 Gummy BP01-SR09, 1 Pinkie BP01-GR09, 1 Pinkie BP01-CR09

## Échanges

- [ ] Poster `output/wanted-twilight.png`, `output/wanted-pinkie-pie.png`, `output/trade.png` et `output/trade-communes.png` sur les groupes Discord
- [ ] Retirer de `assets/trade.json` ou `assets/trade-communes.json` les cartes échangées, puis relancer `wanted.py` (`--colonnes 6` pour les communes)

## Démos

- [x] Monter les 2 decks (2026-12-16)
- [x] Aide de jeu à imprimer : `output/aide-de-jeu.pdf` et page du site
- [ ] Faire une première démo et noter ce qui n'était pas clair dans l'aide de jeu
- [ ] Tester les pistes des listes de tournoi (`files/ressources.md`) : 4 BP01-U01 dans Twilight, Wire Accident BP01-SPR10

## Mini-site

- [x] Choisir la forme : générateur Python (`site.py`) + GitHub Pages
- [x] Dépôt git local, decklists JSON, `docs/` généré et vérifié en local
- [x] Publier `AlexPluch/mlp-tcg` (public) et activer Pages sur `main` / `docs` : https://alexpluch.github.io/mlp-tcg/
- [x] Ajouter le dépôt dans la carte des projets de `~/projets/CLAUDE.md`
- [x] Aperçu des cartes en grand, bouton « Copier la liste », pages de deck réorganisées
- [x] FAQ, page Débuter, menu « Apprendre », sommaire des Règles, aperçu des liens dans Discord
- [x] Page Extensions, ressources et FAQ mises à jour (2026-12-22)
- [ ] À la sortie de The Coronation (2027-02-19) : mettre à jour la page Extensions et vérifier si les règles v2.0 passent en anglais
- [ ] Après la première vraie partie : partie commentée tour par tour, et face-à-face Twilight contre Pinkie Pie
- [ ] Lire les cartes en anglais : les tournures fréquentes traduites
- [ ] Compléter `files/faq.md` avec les questions posées pendant les démos
- [ ] Autres idées : decks des copains, « nos parties » (Google Form lu par `site.py`), appli téléphone (PWA)
