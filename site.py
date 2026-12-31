#!/usr/bin/env python3
"""site.py — génère le mini-site statique du projet dans docs/ (servi par GitHub Pages).

Usage : python3 -I site.py [--dry-run]

Étapes :
  1. lit les fiches Markdown (files/*.md), l'aide de jeu, les outils et les données (assets/*.json) :
     cartes traduites, histoires, starters, listes de tournoi, decks du chapitre 1, chiffres de la méta, vidéos ;
  2. complète le cache assets/ponyrec-images.json : pour chaque ID PonyRec sans adresse d'image,
     lit la balise og:image de https://ponyrec.net/cards/<id> (aucune image n'est téléchargée) ;
  3. construit le site public et s'arrête sans rien écrire si une donnée privée s'y trouve (verifier_public) ;
  4. écrit docs/ (public), puis, si prive/coin.py existe, prive/site/ : le même site avec les pages personnelles.
     Le dossier prive/ est hors de Git et n'est jamais publié.

Les visuels Kayou/Hasbro ne sont jamais copiés dans docs/ : les pages les affichent depuis PonyRec.
--dry-run : affiche les adresses qui seraient demandées à PonyRec et les fichiers qui seraient écrits.
Python stdlib uniquement.
"""
import argparse
import datetime
import hashlib
import html
import html.parser
import importlib.util
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

RACINE = Path(__file__).resolve().parent
ASSETS = RACINE / "assets"
FICHES = RACINE / "files"
DOCS = RACINE / "docs"
PRIVE = RACINE / "prive"                                      # hors de Git : fichiers personnels et leur site local
VISUELS = ""                                                  # contenu de visuels.js, calculé une fois dans main()
NUMEROS = {}                                                  # {numéro de carte: identifiant PonyRec}
COIN = None                                                   # module prive/coin.py pendant la génération du site privé
CACHE = ASSETS / "ponyrec-images.json"
STYLES = json.loads((ASSETS / "decks-style.json").read_text(encoding="utf-8"))   # couleurs, phrase et symbole original de chaque deck
UA = {"User-Agent": "Mozilla/5.0 (mlp-tcg site.py)"}

# Decks de la page « Main d'essai » : (clé, libellé, fichier[#clé dans le fichier])
ESSAIS = [(s, f"{nom} (chapitre 1)", f"decks-chapitre1.json#{s}") for s, nom in
          (("twilight-sparkle", "Twilight Sparkle"), ("rainbow-dash", "Rainbow Dash"), ("fluttershy", "Fluttershy"),
           ("applejack", "Applejack"), ("rarity", "Rarity"), ("pinkie-pie", "Pinkie Pie"))]
# Guides qui ont une version chapitre 1 (assets/decks-chapitre1.json)
CHAPITRE_1 = ["rainbow-dash", "applejack", "fluttershy", "rarity", "twilight-sparkle", "pinkie-pie"]
# Outils interactifs : assets/outil-<slug>.html (texte) et .js, sans donnée envoyée nulle part
OUTILS = [("tournoi", "Organisateur de tournoi"), ("analyse", "Analyseur de deck"), ("partie", "Compagnon de partie"), ("defi", "Le défi du Contact"), ("quiz", "Quel poney es-tu ?"), ("collection", "Ma collection"), ("premiere-partie", "Ta première partie")]
# Outils en préparation : écrits seulement dans prive/site, jamais dans docs/. Pour publier : passer la ligne dans OUTILS, avec menu, titres et mentions
BROUILLONS = []
# Outils en essai : en ligne, mais accessibles seulement par leur lien. Ni menu, ni recherche, ni plan du site, ni copie hors ligne, et « noindex ».
# Pour une vraie sortie : passer la ligne dans OUTILS, avec menu, titres et « Pour continuer »
DISCRETES = [("vraie-partie", "Ta première vraie partie")]
AVIS_ESSAI = """<p class="bandeau"><strong>Version d'essai.</strong> Joue une partie, puis réponds aux trois questions en bas de la page.</p>
"""
QUESTIONS_ESSAI = """<h2>Après ta partie, trois questions</h2>
<ol><li>À quel moment as-tu hésité, ou pas su quoi faire ?</li><li>Avec tes mots, comment gagne-t-on ?</li><li>Aurais-tu envie d'en refaire une ?</li></ol>
<p>Réponds simplement à la personne qui t'a envoyé ce jeu. Une capture d'écran aide beaucoup si quelque chose te paraît bizarre.</p>
"""
PAGES_MD = [("debuter", "debuter.md", "Débuter"), ("faq", "faq.md", "Questions et litiges"),
            ("regles", "regles.md", "Règles et lexique"),
            ("meta", "meta.md", "La méta du My Little Pony TCG"), ("competition", "competition.md", "Guide des tournois"),
            ("starters", "starters.md", "Starters et achats en France"), ("stories-scenes", "stories-scenes.md", "Histoires et Scènes"),
            ("extensions", "extensions.md", "Extensions et raretés"), ("cartes-kayou", "cartes-kayou.md", "Cartes Kayou Mon Petit Poney : collection ou jeu ?"), ("ecole", "ecole.md", "École de stratégie")]
# Pages fusionnées le 2026-12-24 : l'ancienne adresse renvoie vers la nouvelle, pour les liens déjà partagés
REDIRECTIONS = {"lexique.html": "regles.html#lexique-les-mots-des-cartes", "acheter.html": "starters.html#les-prix-releves",
                "raretes.html": "extensions.html#l-echelle-des-raretes", "ressources.html": "videos.html#chaines-et-conseils-a-regarder"}
# pages longues : sommaire des sections « ## » (toutes les pages Markdown, sauf la plus courte)
SOMMAIRES = {s for s, _, _ in PAGES_MD} - {"debuter"}
NOM_SITE = "Poney TCG"
CHAINE = "https://www.youtube.com/@poneytcg"                      # la chaîne du site, citée en pied de page et dans les données structurées
# Menu : (page d'entrée, nom, pages de la 2e ligne). La page d'entrée est aussi la première du sous-menu.
MENU = [("index.html", "Accueil", []),
        ("debuter.html", "Apprendre", [("debuter.html", "Débuter"), ("premiere-partie.html", "Mini-jeux"), ("regles.html", "Règles et lexique"), ("faq.html", "Questions et litiges"), ("aide-de-jeu.html", "Aide de jeu")]),
        ("strategie.html", "Decks", [("strategie.html", "Guides"), ("meta.html", "Méta"), ("ecole.html", "École"), ("analyse.html", "Analyseur"), ("essai.html", "Main d'essai")]),
        ("cartes.html", "Cartes", [("cartes.html", "Cartes en français"), ("collection.html", "Ma collection"), ("stories-scenes.html", "Histoires et Scènes"),
                                   ("extensions.html", "Extensions et raretés"), ("starters.html", "Starters et achats")]),
        ("partie.html", "Jouer", [("partie.html", "Compagnon"), ("defi.html", "Défi du jour"), ("competition.html", "Guide des tournois"), ("tournoi.html", "Organiser"), ("videos.html", "Vidéos et ressources")])]
# Pages sans lien dans le menu, rangées sous une autre (les guides poney-* vont sous « Guides »)
SOUS = {"quiz.html": "debuter.html", "cartes-kayou.html": "starters.html", "actualites.html": "index.html"}

# Adresse du site. docs/CNAME, qui déclare le domaine à GitHub Pages, en est tiré ; l'adresse des vidéos est dans recap_video.py
SITE = "https://poneytcg.fr/"
# <title> des pages, écrit pour la recherche Google (60 caractères environ) ; à défaut : « titre – My Little Pony TCG »
TITRES = {
    "index.html": "My Little Pony TCG (Mon Petit Poney) : le guide en français",
    "actualites.html": "Actualités My Little Pony TCG : sorties et annonces",
    "debuter.html": "Comment jouer au My Little Pony TCG : débuter pas à pas",
    "premiere-partie.html": "Apprendre le My Little Pony TCG en jouant : 6 mini-jeux",
    "aide-de-jeu.html": "Règles du My Little Pony TCG en 2 pages à imprimer",
    "regles.html": "Règles du My Little Pony TCG en français, avec lexique",
    "faq.html": "FAQ My Little Pony TCG : questions de règles et litiges",
    "a-propos.html": "À propos de Poney TCG : sources et vérifications",
    "meta.html": "Méta My Little Pony TCG : les decks les plus joués",
    "strategie.html": "Decks My Little Pony TCG : les 7 guides et decklists",
    "ecole.html": "Stratégie My Little Pony TCG : 6 leçons avec exercices",
    "essai.html": "Main de départ My Little Pony TCG : simulateur",
    "competition.html": "Tournoi My Little Pony TCG : le guide en français",
    "videos.html": "Vidéos My Little Pony TCG, outils et guides",
    "tournoi.html": "Organiser un tournoi My Little Pony TCG : outil gratuit",
    "analyse.html": "Analyseur de deck My Little Pony TCG en français",
    "partie.html": "Compteur de partie My Little Pony TCG et carnet",
    "quiz.html": "Quel poney es-tu ? Quiz My Little Pony TCG",
    "defi.html": "Défi du jour My Little Pony TCG : les Inspo Boost",
    "cartes.html": "Cartes My Little Pony TCG en français : liste chapitre 1",
    "collection.html": "Ma collection My Little Pony TCG : decks et échanges",
    "stories-scenes.html": "Histoires et Scènes du My Little Pony TCG",
    "extensions.html": "Extensions et raretés du My Little Pony TCG",
    "cartes-kayou.html": "Cartes Kayou Mon Petit Poney : collection ou jeu ?",
    "starters.html": "Acheter le My Little Pony TCG en France : starters et prix",
}
# Description des pages : résultat Google et aperçu quand on colle un lien dans Discord (balises og:)
DESCRIPTIONS = {
    "a-propos.html": "D'où viennent les règles, les cartes traduites, les decks et les prix de Poney TCG, comment ils sont vérifiés, et comment signaler une erreur.",
    "index.html": "Le jeu de cartes Mon Petit Poney de Kayou expliqué en français : règles, decks, cartes traduites et conseils d'achat. Gratuit, sans compte.",
    "actualites.html": "Les nouvelles du My Little Pony TCG de Kayou en français : sorties, annonces, événements et méta, avec la date et la source de chacune.",
    "debuter.html": "Comment jouer au My Little Pony TCG : le jeu en 3 phrases, un tour complet en exemple, les mots à connaître et quel deck prendre pour débuter.",
    "premiere-partie.html": "Six mini-jeux gratuits pour apprendre à jouer au My Little Pony TCG sans avoir de cartes : poser un poney, gagner un Contact, puis une mini-partie.",
    "aide-de-jeu.html": "Les règles du My Little Pony TCG en 2 pages A4 avec des schémas, à imprimer ou à lire sur téléphone.",
    "regles.html": "Les règles du My Little Pony TCG en français, avec les numéros officiels, et tous les mots des cartes traduits : Appear, Farewell, Pre-plan, Inspo Boost…",
    "faq.html": "Contact, Plans, Inspo Boost, mulligan, erreurs en tournoi : les questions qu'on se pose en jouant, vérifiées dans le règlement officiel.",
    "meta.html": "Les decks les plus joués du My Little Pony TCG : estimation pour la France avec le chapitre 1, et chiffres réels avec les 4 extensions.",
    "strategie.html": "Rainbow Dash, Applejack, Twilight, Fluttershy, Rarity, Pinkie Pie et Presents : comment jouer et battre chaque deck.",
    "ecole.html": "Six leçons courtes avec exercices : couloirs, Promote ou Intervene, Inspo Boost, mulligan, construction de deck.",
    "essai.html": "Tire 5 cartes, garde-les ou fais un mulligan, et vois si ta main de départ est jouable. 6 decks au choix.",
    "competition.html": "Jouer en tournoi au My Little Pony TCG : scène actuelle, règles proposées, préparation, et comment lancer un tournoi dans ta boutique.",
    "videos.html": "Mini-vidéos animées, 18 parties et finales de joueurs présentées en français, et les meilleurs outils et guides du web pour le My Little Pony TCG.",
    "tournoi.html": "Rondes suisses, chrono, classement et top 8 pour ton tournoi My Little Pony TCG. Gratuit, en français, sans compte.",
    "analyse.html": "Colle ta liste : légalité, courbe, chances exactes, comparaison avec les decks de tournoi et feuille de deck à imprimer.",
    "partie.html": "Suis les étapes, les Plans et les tours sur ton téléphone, et garde tes statistiques de victoires par deck.",
    "quiz.html": "Six questions sur ta façon de jouer pour trouver ton deck au My Little Pony TCG : Twilight, Rainbow Dash, Fluttershy, Applejack, Rarity ou Pinkie Pie.",
    "defi.html": "Chaque jour, trois Contacts à résoudre contre un adversaire parfait. Entraîne-toi à dépenser tes Inspo Boost au bon moment.",
    "cartes.html": "Les 257 personnages, Événements et Objets des starters et de Fantasy Wonderland, avec leur effet en français. Filtres par coût, type, poney et rareté.",
    "collection.html": "Note tes cartes My Little Pony TCG et vois quels decks tu peux monter, ce qu'il te manque et tes doubles à échanger. Gratuit, sans compte.",
    "stories-scenes.html": "Les 12 histoires et les 12 Scènes du premier chapitre, leurs effets en français, et laquelle choisir pour ton deck.",
    "extensions.html": "Dates de sortie des extensions du My Little Pony TCG, codes de rareté (SPR, GR, CR, Shining) et chances en booster.",
    "cartes-kayou.html": "Friendships Begin, Moon Edition, Rainbow… Quelles cartes Mon Petit Poney de Kayou se jouent, et lesquelles sont à collectionner ? Le guide pour ne pas se tromper.",
    "starters.html": "Où acheter le My Little Pony TCG en France, quel starter choisir parmi les 6, à quel prix, et les cartes Kayou qui ne se jouent pas.",
    "mentions.html": "Qui édite poneytcg.fr, comment écrire ou proposer du contenu, qui héberge le site et ce que deviennent tes données.",
}

# La suite du grand titre : le menu dit « Débuter », la page dit à quoi. Le nom court reste dans le menu, le fil d'Ariane et la recherche du site.
SUITES_TITRE = {
    "actualites.html": "du My Little Pony TCG, en français",
    "debuter.html": "au My Little Pony TCG", "premiere-partie.html": "six mini-jeux pour apprendre le My Little Pony TCG", "regles.html": "du My Little Pony TCG, en français", "faq.html": "sur les règles du My Little Pony TCG",
    "aide-de-jeu.html": "les règles du My Little Pony TCG en 2 pages", "strategie.html": "du My Little Pony TCG", "ecole.html": "pour le My Little Pony TCG",
    "analyse.html": "pour le My Little Pony TCG", "essai.html": "ta main de départ au My Little Pony TCG", "cartes.html": "du My Little Pony TCG, chapitre 1",
    "collection.html": "de cartes My Little Pony TCG", "stories-scenes.html": "du My Little Pony TCG", "extensions.html": "du My Little Pony TCG",
    "starters.html": "où acheter le My Little Pony TCG", "partie.html": "compteur et carnet pour le My Little Pony TCG", "defi.html": "un exercice de My Little Pony TCG par jour",
    "competition.html": "du My Little Pony TCG", "tournoi.html": "pour le My Little Pony TCG", "videos.html": "sur le My Little Pony TCG", "quiz.html": "le quiz du My Little Pony TCG",
}
# « Pour continuer », en bas de page : trois pages utiles après celle-ci, et pourquoi. Les guides de deck renvoient aux autres decks.
CONTINUER = {
    "actualites.html": [("extensions", "Extensions et raretés", "toutes les dates de sortie"), ("meta", "La méta", "les decks les plus joués, mois après mois"), ("competition", "Guide des tournois", "où en est la scène en France")],
    "debuter.html": [("premiere-partie", "Les mini-jeux", "apprendre en jouant, sans avoir de cartes"), ("quiz", "Quel poney es-tu ?", "six questions pour choisir ton deck"), ("starters", "Quel starter acheter", "les six boîtes comparées, avec les prix en France")],
    "premiere-partie.html": [("debuter", "Débuter", "la vidéo et ta première vraie partie, pas à pas"), ("quiz", "Quel poney es-tu ?", "six questions pour choisir ton deck"), ("defi", "Le défi du Contact", "trois Contacts plus difficiles, chaque jour")],
    "regles.html": [("faq", "Questions et litiges", "les cas qui font hésiter en pleine partie"), ("aide-de-jeu", "L'aide de jeu à imprimer", "l'essentiel des règles en 2 pages"), ("ecole", "École de stratégie", "une fois les règles acquises")],
    "faq.html": [("regles", "Règles et lexique", "tous les mots des cartes traduits"), ("defi", "Le défi du Contact", "s'entraîner sur les Contacts, un peu chaque jour"), ("competition", "Guide des tournois", "se préparer à jouer en boutique")],
    "aide-de-jeu.html": [("premiere-partie", "Les mini-jeux", "si tu n'as encore jamais joué"), ("regles", "Règles et lexique", "le détail, avec les numéros officiels"), ("partie", "Compagnon de partie", "les étapes et les Plans suivis sur ton téléphone")],
    "strategie.html": [("quiz", "Quel poney es-tu ?", "si tu hésites entre deux decks"), ("starters", "Quel starter acheter", "la boîte de départ de chaque poney"), ("analyse", "Analyseur de deck", "vérifier ta propre liste")],
    "ecole.html": [("defi", "Le défi du Contact", "mettre la leçon sur les Inspo Boost en pratique"), ("strategie", "Les guides de deck", "le plan de jeu de chaque poney"), ("analyse", "Analyseur de deck", "la courbe et les chances de ta liste")],
    "meta.html": [("strategie", "Les guides de deck", "comment jouer et battre chacun de ces decks"), ("extensions", "Extensions et raretés", "ce qui arrive, et quand"), ("competition", "Guide des tournois", "où en est la scène française")],
    "analyse.html": [("ecole", "École de stratégie", "comment construire et corriger un deck"), ("essai", "Main d'essai", "tirer des mains de départ"), ("meta", "La méta", "les decks que tu vas croiser")],
    "essai.html": [("ecole", "École de stratégie", "la leçon sur le mulligan"), ("analyse", "Analyseur de deck", "les chances exactes de ta liste"), ("strategie", "Les guides de deck", "la main de départ idéale de chaque poney")],
    "cartes.html": [("collection", "Ma collection", "noter les cartes que tu as"), ("stories-scenes", "Histoires et Scènes", "laquelle choisir pour ton deck"), ("regles", "Règles et lexique", "le sens exact des mots des cartes")],
    "collection.html": [("strategie", "Les guides de deck", "les decks que tu peux viser"), ("cartes", "Les cartes en français", "retrouver un effet"), ("extensions", "Extensions et raretés", "les chances de trouver une carte en booster")],
    "stories-scenes.html": [("strategie", "Les guides de deck", "l'histoire conseillée pour chaque poney"), ("cartes", "Les cartes en français", "les 257 autres effets"), ("extensions", "Extensions et raretés", "les cartes des prochaines extensions")],
    "extensions.html": [("cartes-kayou", "Collection ou jeu ?", "reconnaître les boîtes qui se jouent"), ("starters", "Starters et achats", "les prix relevés en France"), ("meta", "La méta", "ce que ces extensions changent aux decks")],
    "starters.html": [("cartes-kayou", "Collection ou jeu ?", "éviter d'acheter les mauvaises cartes"), ("debuter", "Débuter, pas à pas", "dès que la boîte est ouverte"), ("strategie", "Les guides de deck", "faire évoluer ton starter")],
    "cartes-kayou.html": [("starters", "Quel starter acheter", "les six decks prêts à jouer"), ("debuter", "Débuter", "le jeu en 3 phrases"), ("extensions", "Extensions et raretés", "les codes imprimés sur les cartes")],
    "partie.html": [("aide-de-jeu", "L'aide de jeu", "les règles en 2 pages, à garder à côté"), ("faq", "Questions et litiges", "un doute pendant la partie"), ("tournoi", "Organisateur de tournoi", "quand vous êtes quatre ou plus")],
    "defi.html": [("ecole", "École de stratégie", "comprendre pourquoi un Contact est perdu"), ("regles", "Règles et lexique", "le Contact et les Inspo Boost en détail"), ("essai", "Main d'essai", "l'autre exercice : garder ou renvoyer ?")],
    "competition.html": [("tournoi", "Organisateur de tournoi", "rondes suisses, chrono et classement"), ("faq", "Questions et litiges", "quoi faire en cas d'erreur à table"), ("meta", "La méta", "les decks les plus joués")],
    "tournoi.html": [("competition", "Guide des tournois", "les règles proposées et la préparation"), ("aide-de-jeu", "L'aide de jeu à imprimer", "pour les joueurs qui débutent"), ("faq", "Questions et litiges", "trancher une erreur de jeu")],
    "videos.html": [("debuter", "Débuter", "la première partie, à lire cette fois"), ("strategie", "Les guides de deck", "comprendre les decks vus en vidéo"), ("ecole", "École de stratégie", "six leçons avec des exercices")],
    "quiz.html": [("strategie", "Les guides de deck", "tous les decks, si ton résultat t'étonne"), ("starters", "Quel starter acheter", "la boîte de ton poney et son prix"), ("debuter", "Débuter", "ta première partie, pas à pas")],
}
titre_entier = lambda court, fichier: court + (" : " if re.match("les |ta |six |compteur|un |où ", SUITES_TITRE[fichier]) else " ") + SUITES_TITRE[fichier]
RARETES = {
    "Common": "#6b6b6b", "Uncommon": "#2e7d32", "Silver Rare": "#546e7a",
    "Sapphire Rare": "#1565c0", "Emerald Rare": "#00796b", "Gold Rare": "#8f5f00",
    "Colorful Rare": "#d81b60", "Ruby Rare": "#c62828", "Promo": "#8e24aa", "Token": "#6d4c41",
}

e = html.escape


# ---------- PonyRec : adresses des images (cache) ----------

def url_image(ponyrec_id: int) -> str:
    req = urllib.request.Request(f"https://ponyrec.net/cards/{ponyrec_id}", headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        page = r.read().decode("utf-8", "replace")
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', page)
    if not m:
        sys.exit(f"Image introuvable sur https://ponyrec.net/cards/{ponyrec_id}")
    return html.unescape(m.group(1))


def cartes_deck(d: dict) -> list:
    return [c for s in d["sections"] for c in s["cartes"]]


def ids_utilises(decks: list, listes: list) -> set:
    ids = set()
    for d in decks:
        ids |= {c["ponyrec"] for c in [d["main_character"], d["scene"], *d["story"]["cartes"]] if c.get("ponyrec")}
    for l in listes:
        ids |= {c["ponyrec"] for c in l["cartes"] if c.get("ponyrec")}
    return ids


# ---------- Markdown minimal → HTML ----------

def inline(t: str) -> str:
    t = e(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(((?:https?://|#|[\w-]+\.html)[^)\s]*)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r'(?<!href=")(?<!">)(https?://[^\s<)|]+)', r'<a href="\1">\1</a>', t)
    return t


def identifiant(titre: str) -> str:
    sans_accents = unicodedata.normalize("NFD", titre.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sans_accents).strip("-")


def markdown(md: str, sauter_h1: bool = True) -> str:
    out, lignes, i = [], md.splitlines(), 0
    while i < len(lignes):
        l = lignes[i]
        if not l.strip():
            i += 1
            continue
        m = re.match(r"(#{1,4}) (.*)", l)
        if m:
            n = len(m.group(1))
            if not (n == 1 and sauter_h1):
                ident = f' id="{identifiant(m.group(2))}"' if n == 2 else ""
                out.append(f"<h{n}{ident}>{inline(m.group(2))}</h{n}>")
            i += 1
            continue
        if l.startswith("?> "):                                # exercice : « ?> question », puis « > réponse », repliée
            i += 1
            reponse = []
            while i < len(lignes) and lignes[i].startswith("> "):
                reponse.append(lignes[i][2:].strip())
                i += 1
            if not reponse:
                sys.exit(f"Exercice sans réponse : {l}")
            out.append(f'<details class="exercice"><summary>{inline(l[3:])}</summary><p>{inline(" ".join(reponse))}</p></details>')
            continue
        if l.lstrip().startswith("|"):
            bloc = []
            while i < len(lignes) and lignes[i].lstrip().startswith("|"):
                bloc.append([x.strip() for x in lignes[i].strip().strip("|").split("|")])
                i += 1
            entete, corps = bloc[0], [r for r in bloc[1:] if not all(re.fullmatch(r":?-+:?", x) for x in r)]
            out.append('<div class="tableau"><table><thead><tr>' + "".join(f"<th>{inline(x)}</th>" for x in entete)
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(x)}</td>" for x in r) + "</tr>" for r in corps)
                       + "</tbody></table></div>")
            continue
        if re.match(r"\s*(-|\d+\.) ", l):
            ordonnee = bool(re.match(r"\s*\d+\.", l))
            html_liste, pile = [], []
            while i < len(lignes) and re.match(r"\s*(-|\d+\.) ", lignes[i]):
                niv = (len(lignes[i]) - len(lignes[i].lstrip())) // 2
                texte = re.sub(r"\s*(-|\d+\.) ", "", lignes[i], count=1)
                while len(pile) < niv + 1:
                    if pile and html_liste[-1].endswith("</li>"):  # la sous-liste va dans la puce au-dessus
                        html_liste[-1] = html_liste[-1].removesuffix("</li>")
                    tag = "ol" if ordonnee and not pile else "ul"
                    pile.append(tag)
                    html_liste.append(f"<{tag}>")
                while len(pile) > niv + 1:
                    html_liste.append(f"</{pile.pop()}></li>")
                html_liste.append(f"<li>{inline(texte)}</li>")
                i += 1
            html_liste += [f"</{t}></li>" for t in reversed(pile[1:])] + [f"</{pile[0]}>"]
            out.append("".join(html_liste))
            continue
        para = []
        while i < len(lignes) and lignes[i].strip() and not re.match(r"(#{1,4} |\?> |\s*\||\s*(-|\d+\.) )", lignes[i]):
            para.append(lignes[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


# ---------- Rendu des cartes ----------

def tuile(c: dict, images: dict, details: bool = False) -> str:
    pid = c.get("ponyrec")
    qte = f'<span class="qte">×{c["qte"]}</span>' if c.get("qte", 1) > 1 or (details and "qte" in c) else ""
    if pid and str(pid) in images:
        visuel = f'<img src="{e(images[str(pid)])}" alt="{e(c["nom"])} {e(c["num"])}" loading="lazy" decoding="async">'
        visuel = f'<a href="https://ponyrec.net/cards/{pid}" title="Agrandir la carte">{visuel}</a>'
    else:
        visuel = f'<div class="sans-visuel"><span>{e(c["nom"])}</span><small>{e(c["num"])}</small><small>pas de visuel PonyRec</small></div>'
    rar = c.get("rarete")
    pastille = f' <span class="rarete" style="background:{RARETES.get(rar, "#607d8b")}">{e(rar)}</span>' if rar else ""
    extra = ""
    if details and (c.get("cout_insp") or c.get("effet")):
        extra = f'<div class="effet">{e(c.get("cout_insp", ""))}{" · " if c.get("cout_insp") and c.get("effet") else ""}{e(c.get("effet", ""))}</div>'
    return (f'<div class="carte"><div class="visuel">{visuel}{qte}</div>'
            f'<div class="nom">{e(c["nom"])}</div><div class="num">{e(c["num"])}{pastille}</div>{extra}</div>')


def grille(cartes: list, images: dict, details: bool = False, classe: str = "grille") -> str:
    return f'<div class="{classe}">' + "".join(tuile(c, images, details) for c in cartes) + "</div>"


def bouton_copier(texte: str) -> str:
    # masqué sans JavaScript (site.js l'affiche)
    return f'<button type="button" class="copier" data-texte="{e(texte)}" hidden>Copier la liste</button>'


def ligne(c: dict) -> str:
    return f'{c["qte"]}x {c["nom"]} ({c["num"]})'


def texte_deck(d: dict) -> str:
    story = d["story"]
    blocs = [f'{d["titre"]} ({d["version"]})',
             f'Main Character : {d["main_character"]["nom"]} ({d["main_character"]["num"]})\n'
             f'Story : {story["nom"]} ({story["cartes"][0]["num"]} à {story["cartes"][-1]["num"]})\n'
             f'Scènes : {ligne(d["scene"])}']
    for s in d["sections"]:
        blocs.append(f'{s["titre"]} ({sum(c["qte"] for c in s["cartes"])})\n' + "\n".join(map(ligne, s["cartes"])))
    return "\n\n".join(blocs)


def sommaire(liens: list) -> str:
    return '<nav class="sommaire" aria-label="Sommaire">' + "".join(f'<a href="#{a}">{e(t)}</a>' for a, t in liens) + "</nav>"


def empreinte(contenu: str) -> str:
    """Suffixe ?v=… : le navigateur recharge style.css et site.js dès que leur contenu change."""
    return hashlib.sha256(contenu.encode()).hexdigest()[:8]


def liens_menu(entrees: list, actif: str) -> str:
    return "".join(f'<a href="{f}"{" class=actif" if f == actif else ""}>{e(n)}</a>' for f, n in entrees)


def json_ld(titre: str, fichier: str, description: str, rubrique: tuple) -> str:
    """Données structurées : le site sur l'accueil ; ailleurs, le fil d'Ariane et ce que la page est vraiment (article, outil, liste ou présentation)."""
    if fichier == "index.html":
        objets = [{"@type": "WebSite", "name": NOM_SITE, "alternateName": ["MLP TCG", "My Little Pony TCG en français", "Mon Petit Poney TCG"], "url": SITE, "inLanguage": "fr", "publisher": {"@id": SITE + "#site"}},
                  {"@type": "Organization", "@id": SITE + "#site", "name": NOM_SITE, "url": SITE, "logo": SITE + "icone-512.png", "sameAs": [CHAINE]}]
    else:
        fil = [("Accueil", ""), *([rubrique] if rubrique and rubrique[1] not in (fichier, "index.html") else []), (titre, fichier)]
        nature = {"mentions": "WebPage", "a-propos": "AboutPage", "actualites": "CollectionPage", "cartes": "CollectionPage", "strategie": "CollectionPage", "videos": "CollectionPage",
                  "essai": "WebApplication", **{s: "WebApplication" for s, _ in OUTILS}}.get(fichier[:-5], "Article")
        entier = titre_entier(titre, fichier) if fichier in SUITES_TITRE else titre
        propre = {"headline": entier} if nature == "Article" else {"name": entier}
        if nature == "WebApplication":
            propre |= {"url": SITE + fichier, "applicationCategory": "GameApplication", "operatingSystem": "Tout navigateur", "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}
        objets = [{"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": SITE + f} for i, (n, f) in enumerate(fil, 1)]},
                  {"@type": nature, **propre, "description": description, "inLanguage": "fr", "mainEntityOfPage": SITE + fichier, "dateModified": "__DATE_ISO__",
                   "image": f"{SITE}apercu-{fichier[6:-5] if fichier.startswith('poney-') else 'site'}.jpg",
                   "author": {"@type": "Organization", "@id": SITE + "#site", "name": NOM_SITE, "url": SITE + "a-propos.html", "sameAs": [CHAINE]}, "isPartOf": {"@type": "WebSite", "name": NOM_SITE, "url": SITE}}]
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objets}, ensure_ascii=False).replace("</", "<\\/") + "</script>"


ICONES = ["icone-192.png", "icone-512.png", "icone-96.png"]      # notre logo, dessiné par logo.py ; la troisième est celle de l'onglet
MANIFESTE = {"name": f"{NOM_SITE} : règles, decks et outils", "short_name": NOM_SITE, "lang": "fr", "start_url": "./", "scope": "./", "id": "./",
             "display": "standalone", "background_color": "#a99cf0", "theme_color": "#5c2f9c",
             "icons": [{"src": f, "sizes": f"{t}x{t}", "type": "image/png", "purpose": u} for f, t in zip(ICONES, (192, 512)) for u in ("any", "maskable")],
             "shortcuts": [{"name": n, "url": f} for f, n in (("partie.html", "Compagnon de partie"), ("tournoi.html", "Organiser un tournoi"), ("defi.html", "Défi du jour"))]}

# Le navigateur récupère une page du site dès qu'on survole ou touche son lien (Chrome, Edge ; ignoré ailleurs).
# Un sélecteur et pas « href_matches » : Google a pris le motif « /*.html* » pour une adresse et l'a classé en 404 (2026-12-25).
PRECHARGE = json.dumps({"prefetch": [{"where": {"selector_matches": "a[href*='.html']:not([href*=':'])"}, "eagerness": "moderate"}]})


def apercu(deck: str) -> str:
    """Image montrée quand on colle un lien dans Discord ou sur un réseau : dessins originaux, faits par apercus.py."""
    if COIN:
        return ""
    fichier = f"apercu-{deck or 'site'}.jpg"
    if not (DOCS / fichier).exists():
        sys.exit(f"docs/{fichier} manque : lancer python3 -I apercus.py")
    texte = f"Guide du deck {deck.replace('-', ' ').title()}, dessin du site" if deck else "Un petit poney devant un château et un arc-en-ciel, dessin du site"
    v = hashlib.sha256((DOCS / fichier).read_bytes()).hexdigest()[:8]    # nouvelle image, nouvelle adresse : les réseaux gardent l'ancienne en mémoire
    return f"""<meta property="og:image" content="{SITE}{fichier}?v={v}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(texte)}">
<meta name="twitter:card" content="summary_large_image">
"""


# Identifiants déjà pris par un outil ou une fenêtre : un titre ne doit pas les reprendre, le style « #quiz … » s'y appliquerait
RESERVES = {s for s, _ in OUTILS} | {"essai", "apercu", "survol", "chercher", "contenu", "donnees"}


def ancrer(corps: str) -> str:
    """Donne un identifiant à chaque titre h2 et h3 qui n'en a pas : la recherche mène droit au passage."""
    pris = set(re.findall(r'\bid="([^"]+)"', corps)) | RESERVES

    def poser(m):
        if "id=" in m[2] or not (base := identifiant(html.unescape(re.sub(r"<[^>]+>", "", m[3])))):
            return m[0]
        ident, n = base, 2
        while ident in pris:
            ident, n = f"{base}-{n}", n + 1
        pris.add(ident)
        return f'<h{m[1]} id="{ident}"{m[2]}>{m[3]}</h{m[1]}>'
    return re.sub(r"<h([23])\b([^>]*)>(.*?)</h\1>", poser, corps, flags=re.S)


class Passages(html.parser.HTMLParser):
    """Découpe le <main> d'une page à chaque titre : [ancre, titre, texte]. Les cartes de la page Cartes sont lues à part."""
    SAUTER = {"script", "style", "svg", "noscript", "select", "button", "nav", "form", "video"}
    CLASSES = {"sommaire", "resultat", "exercice", "chemins", "tuiles", "groupe-cartes", "continuer"}
    SEULES = {"img", "br", "input", "hr", "link", "meta", "source", "wbr", "path", "circle", "rect", "line", "ellipse", "use", "polygon", "stop"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.passages, self.pile, self.sautes, self.titre = [], [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag in self.SEULES:
            return
        a = dict(attrs)
        saute = tag in self.SAUTER or bool(self.CLASSES & set((a.get("class") or "").split()))
        dedans = tag == "main" or bool(self.pile)
        if not dedans:
            return
        self.pile.append((tag, saute))
        self.sautes += saute
        if tag in ("h1", "h2", "h3") and not self.sautes:
            self.passages.append(["" if tag == "h1" else a.get("id", ""), "", ""])
            self.titre = True
        elif self.passages and not self.sautes and tag in ("p", "li", "td", "th", "div", "summary", "span", "ul", "h4"):
            self.passages[-1][1 if self.titre else 2] += " · " if tag == "li" and not self.titre else " "

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in self.SEULES or not any(x == tag for x, _ in self.pile):
            return
        while self.pile:                                          # une balise fermée d'office (<li>, <p>) sort avec sa mère
            x, saute = self.pile.pop()
            self.sautes -= saute
            if x == tag:
                break
        if tag in ("h1", "h2", "h3"):
            self.titre = False

    def handle_data(self, texte):
        if self.passages and self.pile and not self.sautes:
            self.passages[-1][1 if self.titre else 2] += texte


def index_recherche(pages: dict, cartes: list) -> str:
    """recherche.js : l'index de toutes les pages données, puis la fenêtre de recherche (assets/recherche.js)."""
    net = lambda x: re.sub(r" ([.,)])", r"\1", re.sub(r"\s+", " ", x)).strip(" ·")
    liste, passages = [], []
    for f, contenu in pages.items():
        if not f.endswith(".html") or f in REDIRECTIONS or f == "404.html":
            continue
        lecteur = Passages()
        lecteur.feed(contenu)
        if not lecteur.passages:
            sys.exit(f"Recherche : aucun titre dans {f}")
        if court := re.search(r'<h1 data-court="([^"]*)"', contenu):  # les résultats gardent le nom court de la page
            lecteur.passages[0][1] = html.unescape(court[1])
        liste.append([f, net(lecteur.passages[0][1])])
        passages += [[len(liste) - 1, a, net(t), net(x)] for a, t, x in lecteur.passages if net(x) or not a]
    index = {"pages": liste, "passages": passages, "cartes": [[c["nom"], c["num"], str(c["cout_insp"]), c["effet"] or "Sans effet"] for c in cartes]}
    return ("window.INDEX = " + json.dumps(index, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n"
            + (ASSETS / "recherche.js").read_text(encoding="utf-8"))


LOUPE = ('<button type="button" class="loupe" aria-label="Chercher dans le site" hidden><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="10" cy="10" r="6.5" fill="none" stroke="currentColor" stroke-width="3"/>'
         '<path d="m15 15 6 6" stroke="currentColor" stroke-width="3.6" stroke-linecap="round"/></svg><span>Chercher</span></button>')


def page(titre: str, actif: str, corps: str, maj: str, description: str = "", titre_google: str = "") -> str:
    # Un guide de deck (poney-*) se range sous « Guides de deck » ; les mentions légales ne sont dans aucun menu
    if actif in SUITES_TITRE:
        corps = re.sub(r"<h1>(.*?)</h1>", lambda m: f'<h1 data-court="{m[1]}">{m[1]}<span class="lien-titre">{titre_entier(m[1], actif).removeprefix(m[1]).removesuffix(SUITES_TITRE[actif])}</span><span class="suite">{e(SUITES_TITRE[actif])}</span></h1>', corps, count=1)
    if actif in CONTINUER:
        corps += ('\n<section class="continuer"><h2>Pour continuer</h2><ul>' + "".join(f'<li><a href="{f}.html">{e(n)}</a> <span>{e(x)}</span></li>' for f, n, x in CONTINUER[actif]) + "</ul></section>")
    corps = lier_cartes(ancrer(corps))
    corps = re.sub(r"<h([123])\b[^>]*>.*?</h\1>", lambda m: re.sub(r" (?=[:;?!»])|(?<=«) ", "&nbsp;", m[0]), corps)   # un titre ne se coupe pas avant « : »
    menus = MENU + ([COIN.MENU] if COIN else [])
    onglet = "strategie.html" if actif.startswith("poney-") else SOUS.get(actif, actif)
    entree, nom, sous_pages = next((m for m in menus if onglet == m[0] or onglet in dict(m[2])), ("", "", []))
    menu = liens_menu([m[:2] for m in menus], entree)
    sous_menu = f'<nav class="sous-menu" aria-label="{e(nom)}">{liens_menu(sous_pages, onglet)}</nav>\n' if sous_pages else ""
    description = description or DESCRIPTIONS[actif]
    titre_google = titre_google or TITRES.get(actif) or f"{titre} – My Little Pony TCG"
    adresse = SITE + ("" if actif == "index.html" else actif)
    rubrique = ("Guides de deck", "strategie.html") if actif.startswith("poney-") else (nom, entree) if entree else ()
    # Connexion ouverte d'avance vers le serveur des visuels, seulement sur les pages qui en affichent
    hote = re.search(r"https://[\w.-]+\.laravel\.cloud", corps)
    avance = f'<link rel="preconnect" href="{hote[0]}">\n' if hote else ""
    # Le site privé n'est pas en ligne : ni adresse de référence ni installation
    reference = '<meta name="robots" content="noindex">' if COIN else f'<meta name="robots" content="max-image-preview:large">\n<link rel="canonical" href="{adresse}">\n<link rel="manifest" href="manifest.webmanifest">'
    evite = '<a class="evite" href="#contenu">Aller au contenu</a>\n'
    if actif in {f"{s}.html" for s, _ in DISCRETES}:
        reference = '<meta name="robots" content="noindex">'
    if actif == "404.html":                                      # servie à n'importe quelle adresse : les liens partent de la racine du site
        reference, evite = f'<meta name="robots" content="noindex">\n<base href="{urllib.parse.urlparse(SITE).path}">', ""
    marque = f"{NOM_SITE} 🔒 privé" if COIN else NOM_SITE
    deck = actif.removeprefix("poney-").removesuffix(".html") if actif.startswith("poney-") else ""
    classe, style = ("p-deck", couleurs(deck)) if deck else ("p-" + actif.removesuffix(".html"), "")
    # L'accueil a une seule adresse, « / ». Le site privé garde index.html : il s'ouvre aussi depuis le dossier, sans serveur
    accueil = "index.html" if COIN else "./"
    menu, corps = (x.replace('href="index.html"', f'href="{accueil}"') for x in (menu, corps))
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{e(titre_google)}</title>
<meta name="description" content="{e(description)}">
{reference}
<meta property="og:site_name" content="{NOM_SITE}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(titre_google)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{adresse}">
{apercu(deck)}<meta name="theme-color" content="#5c2f9c" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#120d2e" media="(prefers-color-scheme: dark)">
<link rel="apple-touch-icon" href="icone-192.png">
<link rel="icon" type="image/png" sizes="96x96" href="icone-96.png">
{avance}<link rel="preload" href="manjari-gras.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="style.css?v={empreinte(CSS)}">
<script src="site.js?v={empreinte(JS)}" data-visuels="visuels.js?v={empreinte(VISUELS)}" data-recherche="recherche.js?v=__RECHERCHE__" defer></script>
<script type="speculationrules">{PRECHARGE}</script>
{json_ld(titre, actif, description, rubrique)}
</head><body class="{classe}"{style}>
{evite}<header><a class="marque" href="{accueil}">{MARQUE}{marque}</a><nav aria-label="Menu principal">{menu}</nav>{LOUPE}</header>
<main id="contenu" tabindex="-1">
{sous_menu}{corps}
</main>
<footer>Mis à jour le __DATE_FR__ · Site de fan, non officiel. My Little Pony © Hasbro ; jeu de cartes © Kayou.
Visuels affichés depuis <a href="https://ponyrec.net/">PonyRec</a>, textes vérifiés sur le
<a href="https://kayoumylittleponycardgame.miraheze.org/">wiki fan</a>. <a href="a-propos.html">Sources et vérifications</a>. <a href="{CHAINE}">Notre chaîne YouTube</a>. <a href="mentions.html#ecrire-et-proposer-du-contenu">Écrire et proposer du contenu</a>. <a href="mentions.html">Mentions légales</a></footer>
</body></html>
"""


MARQUE = (ASSETS / "marque.svg").read_text(encoding="utf-8")
CSS = (ASSETS / "style.css").read_text(encoding="utf-8")


JS = """// Généré par site.py : ne pas modifier à la main.
// ---------- Cartes : aperçu au survol d'un lien, carte en grand au clic ou au toucher ----------
const LIEN = 'a[href^="https://ponyrec.net/cards/"]';
const ADRESSE_VISUELS = document.currentScript.dataset.visuels, ADRESSE_RECHERCHE = document.currentScript.dataset.recherche;
let attente;
// visuels.js (image, nom et effet de chaque carte) n'est chargé qu'au premier besoin
window.chargerVisuels = () => window.VISUELS ? Promise.resolve(window.VISUELS) : attente ??= new Promise(ok => {
  const s = document.createElement('script');
  s.src = ADRESSE_VISUELS;
  s.onload = () => ok(window.VISUELS);
  s.onerror = () => { attente = undefined; ok(null); };
  document.head.append(s);
});
// Une carte affichée se lit dans la page ; un lien en texte se lit dans visuels.js
function fiche(lien) {
  const image = lien.querySelector('img'), bloc = lien.closest('.carte, li');
  if (image) {
    const t = classe => bloc?.querySelector('.' + classe)?.textContent ?? '';
    return { image: image.src, alt: image.alt, nom: t('nom'), num: t('num'), effet: t('effet'), href: lien.href };
  }
  const v = window.VISUELS?.cartes[lien.href.split('/').pop()];
  return v && { image: VISUELS.base + v[0], alt: `${v[1]} ${v[2]}`, nom: v[1], num: v[2], effet: v[3], paysage: v[4], href: lien.href };
}

const apercu = document.createElement('dialog');
apercu.id = 'apercu';
apercu.setAttribute('aria-label', 'Carte en grand');
apercu.innerHTML = `<img alt=""><p class="nom"></p><p class="num"></p><p class="effet"></p>
<div class="commandes"><button type="button" data-pas="-1" aria-label="Carte précédente">←</button>
<a href="https://ponyrec.net/" target="_blank" rel="noopener">Fiche PonyRec</a>
<button type="button" data-pas="1" aria-label="Carte suivante">→</button>
<button type="button" data-fermer>Fermer</button></div>`;
document.body.append(apercu);
let serie = [], position = 0;

function montrer(i) {
  const voisine = pas => serie[(i + pas + serie.length) % serie.length];
  position = (i + serie.length) % serie.length;
  const carte = serie[position], grande = apercu.querySelector('img');
  grande.src = carte.image;
  grande.alt = carte.alt;
  for (const classe of ['nom', 'num', 'effet']) apercu.querySelector('.' + classe).textContent = carte[classe];
  apercu.querySelector('a').href = carte.href;
  for (const b of apercu.querySelectorAll('[data-pas]')) b.hidden = serie.length < 2;
  // les deux voisines sont chargées d'avance : les flèches répondent tout de suite
  for (const pas of [1, -1]) new Image().src = voisine(pas).image;
}

addEventListener('click', async ev => {
  const lien = ev.target.closest?.(LIEN);
  if (!lien || apercu.contains(lien) || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;   // Ctrl+clic ouvre toujours PonyRec
  ev.preventDefault();
  cacher();
  const image = !!lien.querySelector('img');
  if (!image) await chargerVisuels();
  if (!fiche(lien)) { location.href = lien.href; return; }
  // les flèches suivent les cartes visibles de la page, chacune une fois
  const vues = new Map();
  for (const l of document.querySelectorAll('main ' + LIEN))
    if (!!l.querySelector('img') === image && (l === lien || (l.checkVisibility?.() ?? true)) && (l === lien || !vues.has(l.href))) vues.set(l.href, l);
  serie = [...vues.values()].map(fiche).filter(Boolean);
  montrer(serie.findIndex(c => c.href === lien.href));
  apercu.showModal();
});
apercu.addEventListener('click', ev => {
  const bouton = ev.target.closest('button');
  if (bouton?.dataset.pas) montrer(position + Number(bouton.dataset.pas));
  else if (bouton || ev.target === apercu) apercu.close();   // bouton Fermer, ou clic hors de la fenêtre
});
apercu.addEventListener('keydown', ev => {
  if (ev.key === 'ArrowLeft') montrer(position - 1);
  if (ev.key === 'ArrowRight') montrer(position + 1);
});
let doigt;
apercu.addEventListener('touchstart', ev => { doigt = ev.touches.length === 1 ? ev.touches[0] : null; }, { passive: true });
apercu.addEventListener('touchend', ev => {   // balayer à gauche ou à droite change de carte
  if (!doigt) return;
  const dx = ev.changedTouches[0].clientX - doigt.clientX, dy = ev.changedTouches[0].clientY - doigt.clientY;
  if (Math.abs(dx) > 50 && Math.abs(dx) > 2 * Math.abs(dy)) montrer(position + (dx < 0 ? 1 : -1));
});

const survol = document.createElement('div');
survol.id = 'survol';
survol.setAttribute('aria-hidden', 'true');
survol.innerHTML = '<img alt=""><p></p>';
document.body.append(survol);
let vise, minuteur;

function cacher() { vise = null; clearTimeout(minuteur); survol.classList.remove('visible'); }

function survoler(lien) {
  if (lien === vise || !lien || lien.querySelector('img') || apercu.contains(lien)) return;
  cacher();
  vise = lien;
  const debut = performance.now();
  chargerVisuels().then(() => {
    const carte = vise === lien && fiche(lien);
    if (!carte) return;
    const image = survol.querySelector('img');
    image.hidden = false;
    image.removeAttribute('src');   // jamais l'image de la carte d'avant
    image.src = carte.image;
    survol.querySelector('p').textContent = carte.effet;
    survol.classList.toggle('large', !!carte.paysage);
    // petit délai : traverser la page avec la souris n'ouvre rien
    minuteur = setTimeout(() => {
      const r = lien.getClientRects()[0], w = survol.offsetWidth, h = survol.offsetHeight, borne = (v, max) => Math.max(8, Math.min(v, max - 8));
      if (!r) return;
      const x = r.right + 14 + w < innerWidth ? r.right + 14 : r.left - 14 - w;
      survol.style.transform = `translate(${borne(x, innerWidth - w)}px, ${borne(r.top + r.height / 2 - h / 2, innerHeight - h)}px)`;
      survol.classList.add('visible');
    }, Math.max(0, 120 - (performance.now() - debut)));
  });
}
survol.querySelector('img').addEventListener('error', ev => { ev.target.hidden = true; });   // hors ligne : le texte de la carte reste
document.addEventListener('pointerover', ev => { if (ev.pointerType === 'mouse') { const l = ev.target.closest?.(LIEN); if (l) survoler(l); else if (vise) cacher(); } });
document.addEventListener('focusin', ev => { if (ev.target.matches?.(LIEN + ':focus-visible')) survoler(ev.target); });
document.addEventListener('focusout', cacher);
document.addEventListener('keydown', ev => { if (ev.key === 'Escape') cacher(); });
addEventListener('scroll', () => { if (vise) cacher(); }, { passive: true });

// Pages longues : bouton pour remonter, créé au premier défilement (mesurer la page dès l'ouverture forçait un calcul inutile)
let haut;
addEventListener('scroll', () => {
  const loin = scrollY >= 1.5 * innerHeight;
  if (!haut && loin && document.documentElement.scrollHeight > 4 * innerHeight) {
    haut = document.createElement('button');
    haut.type = 'button';
    haut.className = 'haut';
    haut.innerHTML = '↑<span> Haut de page</span>';
    haut.setAttribute('aria-label', 'Haut de page');
    haut.addEventListener('click', () => scrollTo(0, 0));
    document.body.append(haut);
  }
  if (haut) haut.hidden = !loin;
}, { passive: true });

for (const bouton of document.querySelectorAll('.copier')) {
  const libelle = bouton.textContent;
  bouton.hidden = false;
  bouton.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(bouton.dataset.texte);
      bouton.textContent = 'Copié ✓';
    } catch {
      bouton.textContent = 'Copie refusée par le navigateur';
    }
    setTimeout(() => { bouton.textContent = libelle; }, 2500);
  });
}

// Tableau plus large que l'écran : son bord droit s'estompe tant qu'il reste des colonnes, et les flèches du clavier le font défiler
const largeurs = new ResizeObserver(l => { for (const x of l) jauger(x.target); });
function jauger(t) {
  const large = t.scrollWidth > t.clientWidth + 2;
  t.classList.toggle('suite', large && t.scrollLeft + t.clientWidth < t.scrollWidth - 4);
  if (large) { t.tabIndex = 0; t.setAttribute('role', 'group'); t.setAttribute('aria-label', 'Tableau à faire défiler'); }
  else for (const a of ['tabindex', 'role', 'aria-label']) t.removeAttribute(a);
}
for (const t of document.querySelectorAll('.tableau')) {
  largeurs.observe(t);
  t.addEventListener('scroll', () => jauger(t), { passive: true });
}

for (const bouton of document.querySelectorAll('.imprimer')) {
  bouton.hidden = false;
  bouton.addEventListener('click', () => print());
}

// Page « Cartes en français » : recherche (nom, numéro, effet, sans tenir compte des accents) et filtres, gardés dans l'adresse
const recherche = document.querySelector('main > .recherche');   // pas celui de « Ma collection », qui a son propre script
if (recherche) {
  const simple = t => t.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase();
  const lignes = [...document.querySelectorAll('.cartes-texte tbody tr')].map(tr => [tr, simple(tr.textContent)]);
  const groupes = [...document.querySelectorAll('.groupe-cartes')].map(s => [s, document.querySelector(`.sommaire a[href="#${s.querySelector('h2').id}"]`)]);
  const champs = [...recherche.querySelectorAll('input, select')], compte = document.querySelector('.compte');
  const valeur = nom => recherche.elements[nom].value;
  function filtrer() {
    const mots = simple(valeur('q')).split(/\\s+/).filter(Boolean), cout = valeur('cout');
    const garde = d => (!valeur('type') || d.type === valeur('type')) && (!valeur('poney') || d.poney === valeur('poney')) &&
      (!valeur('rarete') || d.rarete === valeur('rarete')) && (!cout || (cout[0] === 'm' ? +d.cout <= +cout.slice(1) : d.cout === cout));
    let n = 0;
    for (const [tr, texte] of lignes) { tr.hidden = !(garde(tr.dataset) && mots.every(m => texte.includes(m))); n += !tr.hidden; }
    for (const [s, lien] of groupes) {
      const total = s.querySelectorAll('tbody tr').length, vues = s.querySelectorAll('tbody tr:not([hidden])').length;
      s.hidden = !vues;
      if (lien) lien.hidden = !vues;
      s.querySelector('h2 small').textContent = vues < total ? `(${vues} sur ${total})` : `(${total})`;
    }
    const actif = champs.some(c => c.value.trim());
    compte.textContent = !actif ? `${lignes.length} cartes` : n ? `${n} carte${n > 1 ? 's' : ''} sur ${lignes.length}` : 'Aucune carte. Enlève un filtre ou change la recherche.';
    recherche.querySelector('.effacer').hidden = !actif;
  }
  function noter() {   // l'adresse suit les filtres : on peut la partager ou revenir en arrière
    const p = new URLSearchParams(champs.filter(c => c.value.trim()).map(c => [c.name, c.value.trim()]));
    history.replaceState(null, '', location.pathname + (p.size ? '?' + p : ''));
  }
  // « ?q=… » : filtres partagés ; « #q=… » : venu de la recherche du site, cette partie de l'adresse n'est pas envoyée au serveur
  function reprendre(texte) {
    for (const [nom, v] of new URLSearchParams(texte)) {
      const c = champs.find(x => x.name === nom);
      if (c && (c.type === 'search' || [...c.options].some(o => o.value === v))) c.value = v;
    }
  }
  const depuisRecherche = () => location.hash.startsWith('#q=') && (champs.forEach(c => { c.value = ''; }), reprendre(location.hash.slice(1)), true);
  if (!depuisRecherche()) reprendre(location.search);
  addEventListener('hashchange', () => { if (depuisRecherche()) { filtrer(); recherche.scrollIntoView({ block: 'center' }); } });
  recherche.hidden = compte.hidden = false;
  recherche.addEventListener('submit', ev => ev.preventDefault());
  recherche.addEventListener('input', filtrer);
  recherche.addEventListener('change', noter);
  recherche.querySelector('.effacer').addEventListener('click', () => { for (const c of champs) c.value = ''; filtrer(); noter(); champs[0].focus(); });
  addEventListener('pageshow', filtrer);   // retour arrière : le navigateur a pu remettre les anciens choix
  filtrer();
}

// Page Vidéos : le lecteur YouTube n'est chargé qu'au clic ; les minutages le lancent au bon moment
let accordYouTube = false;                                       // jamais enregistré : redemandé à chaque visite
function lire(bloc, debut) {
  // Page ouverte depuis le disque (site privé) : sans adresse web, YouTube refuse le lecteur (erreur 153), on ouvre donc son site
  if (location.protocol === 'file:') { open(`https://www.youtube.com/watch?v=${bloc.dataset.video}&t=${debut}s`, '_blank', 'noopener'); return; }
  if (!accordYouTube) { demander(bloc, debut); return; }
  const cadre = document.createElement('iframe');
  cadre.src = `https://www.youtube-nocookie.com/embed/${bloc.dataset.video}?autoplay=1&rel=0&start=${debut}`;
  cadre.title = bloc.querySelector('h3').textContent;
  cadre.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
  cadre.allowFullscreen = true;
  cadre.referrerPolicy = 'strict-origin-when-cross-origin';   // YouTube refuse un lecteur sans origine
  bloc.querySelector('.accord')?.remove();
  const place = bloc.querySelector('.affiche, iframe');
  place.hidden = false;
  place.replaceWith(cadre);
  cadre.focus();
}
function demander(bloc, debut) {
  document.querySelectorAll('.accord').forEach(a => { a.parentElement.querySelector('.affiche').hidden = false; a.remove(); });
  const affiche = bloc.querySelector('.affiche'), avis = document.createElement('div');
  avis.className = 'accord';
  avis.innerHTML = `<p><strong>Lire avec YouTube ?</strong> YouTube verra ton adresse IP et peut garder des informations sur ton appareil, pour son lecteur et ses publicités. <a href="https://policies.google.com/privacy?hl=fr">Ses règles</a></p>
<p><button type="button">Accepter et lire</button> <button type="button" class="discret">Non merci</button></p>`;
  const [oui, non] = avis.querySelectorAll('button');
  oui.addEventListener('click', () => { accordYouTube = true; lire(bloc, debut); });
  non.addEventListener('click', () => { avis.remove(); affiche.hidden = false; affiche.focus(); });
  affiche.hidden = true;
  affiche.before(avis);
  oui.focus();
}
for (const bouton of document.querySelectorAll('[data-debut]'))
  bouton.addEventListener('click', () => lire(bouton.closest('.video'), bouton.dataset.debut));
const filtres = document.querySelector('.filtres');
if (filtres) {
  filtres.hidden = false;
  filtres.addEventListener('click', ev => {
    const choix = ev.target.closest('button');
    if (!choix) return;
    for (const b of filtres.children) b.setAttribute('aria-pressed', b === choix);
    for (const v of document.querySelectorAll('.video')) v.hidden = !!choix.dataset.deck && !v.dataset.decks.split(' ').includes(choix.dataset.deck);
    for (const g of document.querySelectorAll('.groupe-videos')) g.hidden = !g.querySelector('.video:not([hidden])');
  });
}

// Hors ligne (sw.js) : une copie du site est gardée après la première visite
// ---------- Accueil et quiz : une gerbe d'étoiles, et le poney qui saute ----------
const calme = matchMedia('(prefers-reduced-motion: reduce)');
window.lancerEclats = (ou, n = 16) => {
  if (calme.matches || !ou) return;
  const teintes = ['#ff7d9c', '#ffab6b', '#ffd23f', '#8fe3a4', '#7cc8f5', '#b79af0'];
  if (getComputedStyle(ou).position === 'static') ou.style.position = 'relative';   // le poney de l'accueil est déjà placé : le changer le ferait tomber sous le décor
  for (let i = 0; i < n; i++) {
    const x = document.createElement('span'), a = i / n * 2 * Math.PI, r = 110 + 90 * Math.random();
    x.className = 'eclat'; x.style.cssText = `left:50%;top:40%;--x:${Math.cos(a) * r}px;--y:${Math.sin(a) * r}px`;
    x.innerHTML = `<svg viewBox="-12 -12 24 24"><path d="M0-10 3-3 10-3 5 2 6 9 0 5-6 9-5 2-10-3-3-3Z" fill="${teintes[i % 6]}"/></svg>`;
    x.addEventListener('animationend', () => x.remove());
    ou.append(x);
  }
};
const poney = document.querySelector('.poney');
poney?.addEventListener('click', () => {
  if (calme.matches || poney.classList.contains('saute')) return;
  poney.classList.add('saute');
  lancerEclats(poney);
  setTimeout(() => poney.classList.remove('saute'), 800);
});

if ('serviceWorker' in navigator) addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
// Bouton « Installer » de l'accueil : visible seulement si le navigateur propose l'installation (Chrome, Edge)
const installer = document.querySelector('.installer');
if (installer) addEventListener('beforeinstallprompt', ev => {
  ev.preventDefault();
  installer.hidden = false;
  installer.onclick = () => { installer.hidden = true; ev.prompt(); };
});

// ---------- Recherche sur tout le site : recherche.js (index et fenêtre) n'est chargé qu'au premier besoin ----------
const loupe = document.querySelector('.loupe');
let attenteRecherche;
const chargerRecherche = () => attenteRecherche ??= new Promise((ok, non) => {
  const s = document.createElement('script');
  s.src = ADRESSE_RECHERCHE;
  s.onload = ok;
  s.onerror = () => { attenteRecherche = undefined; s.remove(); non(); };
  document.head.append(s);
});
if (loupe) {
  const ouvrir = () => chargerRecherche().then(() => ouvrirRecherche(), () => { location.href = 'cartes.html'; });
  loupe.hidden = false;
  loupe.addEventListener('click', ouvrir);
  for (const quand of ['pointerenter', 'focus']) loupe.addEventListener(quand, () => chargerRecherche().catch(() => {}), { once: true });
  document.addEventListener('keydown', ev => {   // « / » ouvre la recherche, sauf pendant une saisie
    if (ev.key !== '/' || ev.ctrlKey || ev.metaKey || ev.altKey || ev.target.closest?.('input, textarea, select, [contenteditable]') || document.querySelector('dialog[open]')) return;
    ev.preventDefault();
    ouvrir();
  });
}

// Un lien du sommaire vers une section repliée l'ouvre
function deplier() {
  const cible = document.getElementById(location.hash.slice(1));
  if (cible?.tagName === 'DETAILS') { cible.open = true; cible.scrollIntoView(); }
}
addEventListener('hashchange', deplier);
deplier();
"""


NUMERO = re.compile(r"※?\b(?:(?:BP|SD)\d\d[A-F]?-[A-Z]{1,3}\d\d|PR\d\d)\b")
SANS_LIEN = re.compile(r"(<(script|a|button|summary|h[1-4]|svg|nav|select|textarea|label)\b.*?</\2>|<table class=cartes-texte>.*?</table>|<div class=\"(?:num|sans-visuel)\">.*?</div>|<[^>]+>)", re.S)


def lier_cartes(corps: str) -> str:
    """Un numéro de carte cité dans un texte devient un lien : site.js affiche alors son visuel au survol."""
    morceaux = SANS_LIEN.split(corps)                             # texte, balise, nom de balise, texte, …
    lien = lambda m: f'<a class="lien-carte" href="https://ponyrec.net/cards/{NUMEROS[m[0]]}">{m[0]}</a>' if NUMEROS.get(m[0]) else m[0]
    return "".join(NUMERO.sub(lien, x) if i % 3 == 0 else x if i % 3 == 1 else "" for i, x in enumerate(morceaux))


def preparer_visuels(d: dict, images: dict) -> tuple:
    """({numéro: identifiant}, visuels.js) : image, nom, numéro et effet de chaque carte citée sur le site public."""
    cartes, numeros = {}, {}

    def ajouter(c, nom="", paysage=0):
        pid = c.get("ponyrec")
        if not pid or str(pid) not in images:
            return
        numeros.setdefault(c["num"], pid)
        effet = " · ".join(str(x) for x in (c.get("cout_insp"), c.get("effet")) if x)
        if pid not in cartes or (effet and not cartes[pid][3]):
            cartes[pid] = [images[str(pid)], nom or c["nom"], c["num"], effet, paysage]
    for c in d["cartes_1"]:
        ajouter(c)
    for h in d["stories"]:
        for c in h["cartes"]:
            ajouter(c, f'{h["nom"]}, {c["nom"][0].lower()}{c["nom"][1:]}', 1)
    for v in d["poneys"].values():
        for c in v["cartes"]:
            ajouter(c, paysage=int(c["type"] == "story"))
    for x in d["chapitre_1"]:
        ajouter(x["main_character"])
        ajouter(x["scene"])
    for g in d["extensions"]:
        for c in g["cartes"]:
            ajouter(c)
    base = re.match(r"https://[^/]+/", next(iter(cartes.values()))[0])[0]
    if autres := [c[0] for c in cartes.values() if not c[0].startswith(base)]:
        sys.exit(f"Visuels sur un autre serveur : {autres[:3]}")
    contenu = {"base": base, "cartes": {k: [c[0].removeprefix(base), *(c[1:] if c[4] else c[1:4])] for k, c in sorted(cartes.items())}}
    return numeros, "window.VISUELS = " + json.dumps(contenu, ensure_ascii=False, separators=(",", ":")) + ";\n"


def pistes(groupe: dict, images: dict) -> str:
    """Un groupe de assets/extensions.json : son introduction et ses cartes."""
    return f'<p>{e(groupe["intro"])}</p>{grille(groupe["cartes"], images, details=True)}'


def page_aide() -> str:
    """Feuille A4 recto verso : le fragment assets/aide-de-jeu.html, avec ses schémas SVG."""
    return ('<h1>Aide de jeu</h1><p class="sous">Les règles essentielles en 2 pages A4, à imprimer recto verso. Le détail est dans '
            '<a href="regles.html">Règles</a>.</p><p><button type="button" class="imprimer" hidden>Imprimer ou enregistrer en PDF</button></p>\n'
            + (ASSETS / "aide-de-jeu.html").read_text(encoding="utf-8"))


def couleurs(slug: str) -> str:
    """Attribut style qui donne à un bloc les couleurs d'un deck."""
    s = STYLES[slug]
    bande = f'--bande:{s["bandeau"]};' if "bandeau" in s else ""   # fond du bandeau, quand « fonce » est trop clair pour un texte blanc
    return f' style="--clair:{s["clair"]};--fonce:{s["fonce"]};{bande}--texte:{s["texte"]}"'


def dessin(slug: str) -> str:
    return f'<svg viewBox="-200 -200 400 400" aria-hidden="true" focusable="false">{STYLES[slug]["svg"]}</svg>'


def symbole(slug: str) -> str:
    return f'<span class="symbole"{couleurs(slug)}>{dessin(slug)}</span>'


def tuile_deck(slug: str, nom: str, texte: str) -> str:
    return f'<li class="tuile"{couleurs(slug)}><h3><a href="poney-{slug}.html">{e(nom)}</a></h3><p>{e(texte)}</p><div class="art">{dessin(slug)}</div></li>'


def cadre(lien: str, titre: str, texte: str) -> str:
    return f'<div class="cadre"><h3><a href="{lien}">{e(titre)}</a></h3><p>{e(texte)}</p></div>'


def page_strategie(poneys: dict) -> str:
    fiches = "".join(tuile_deck(slug, v["nom"], markdown_intro(slug)) for slug, v in poneys.items())
    return f"""<h1>Les guides de deck</h1>
<p class="sous">Sept decks, sept guides complets : comment le jouer, comment le battre, une liste de tournoi et une version jouable avec le chapitre 1.</p>
<p class="bandeau"><strong>Tu joues en France ?</strong> Seuls les starters et Fantasy Wonderland y sont en vente. Dans chaque guide, va à « Version chapitre 1 » : la liste ne contient que ces cartes, plus une promo remplaçable chez Twilight.</p>
<h2 id="poneys">Les 7 decks</h2>
<ul class="tuiles">{fiches}</ul>
<h2>Choisir et progresser</h2>
<div class="cadres">{cadre("meta.html", "La méta", "Les decks les plus joués, en France et ailleurs, en schémas.")}
{cadre("ecole.html", "École de stratégie", "Six leçons courtes, avec des exercices.")}
{cadre("essai.html", "Main d'essai", "S'entraîner au mulligan avec 6 decks.")}</div>"""


def fiche_poney(slug: str) -> str:
    return (FICHES / f"poney-{slug}.md").read_text(encoding="utf-8")


def markdown_intro(slug: str) -> str:
    """Premier paragraphe de la fiche, sans gras ni lien."""
    intro = fiche_poney(slug).split("\n\n")[1].replace("**", "")
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", intro).strip()


def liste_chapitre_1(slug: str, images: dict) -> str:
    if slug not in CHAPITRE_1:
        return ""
    d = deck_chapitre_1(slug)
    blocs = "".join(f'<details open><summary>{e(s["titre"])} ({sum(c["qte"] for c in s["cartes"])})</summary>{grille(s["cartes"], images, details=True, classe="grille deck")}</details>' for s in d["sections"])
    return (f'\n<h3>La liste (50 cartes)</h3>\n{bouton_copier(texte_deck(d))}<p><a href="analyse.html#chapitre1-{slug}">Voir ses chances et sa courbe dans l\'analyseur</a></p>{blocs}'
            f'<details open><summary>Main Character, Scènes et Story</summary>{grille([d["main_character"], d["scene"]], images, classe="grille deck")}'
            f'{grille([{**c, "nom": c["nom"] if c["nom"].startswith("Étape") else "Étape " + c["nom"]} for c in d["story"]["cartes"]], images, details=True, classe="grille paysage")}</details>')


def deck_json(ref: str, dossier: Path = ASSETS) -> dict:
    """« fichier.json » ou « fichier.json#clé »."""
    fichier, _, cle = ref.partition("#")
    d = json.loads((dossier / fichier).read_text(encoding="utf-8"))
    return d[cle] if cle else d


def deck_chapitre_1(slug: str) -> dict:
    return deck_json(f"decks-chapitre1.json#{slug}")


def valeurs(c: dict) -> tuple:
    """(coût, Inspiration ou None) d'une carte : « 2/4 » → (2, 4), « 3 » → (3, None)."""
    cout, _, insp = str(c["cout_insp"]).partition("/")
    return int(cout), int(insp) if insp else None


def main_jouable(cartes: list) -> int:
    """Chances (%) d'avoir au moins 2 personnages de coût 3 ou moins, dont un à 1 ou 2, mulligan compris. Calcul exact :
    le mulligan met les 5 cartes sous le deck, donc la 2e main vient des 45 autres."""
    petits = sum(c["qte"] for c in cartes if (x := valeurs(c))[1] is not None and x[0] <= 2)
    moyens = sum(c["qte"] for c in cartes if (x := valeurs(c))[1] is not None and x[0] == 3)
    reste = sum(c["qte"] for c in cartes) - petits - moyens

    def ratees(p, m, r):
        return [(a, b, comb(p, a) * comb(m, b) * comb(r, 5 - a - b)) for a in range(6) for b in range(6 - a) if a == 0 or a + b < 2]
    total = petits + moyens + reste
    echec = sum(n * sum(x[2] for x in ratees(petits - a, moyens - b, reste - (5 - a - b))) for a, b, n in ratees(petits, moyens, reste) if n)
    return round(100 * (1 - echec / (comb(total, 5) * comb(total - 5, 5))))


def chiffres(cartes: list) -> list:
    """Personnages, coût moyen, Inspiration moyenne, retraits, cartes qui piochent ou cherchent, main jouable."""
    persos = [(c["qte"], *valeurs(c)) for c in cartes if valeurs(c)[1] is not None]
    n = sum(q for q, _, _ in persos)
    moyenne = lambda k: f"{sum(x[0] * x[k] for x in persos) / n:.1f}".replace(".", ",")
    compte = lambda motif: sum(c["qte"] for c in cartes if re.search(motif, c.get("effet", "")))
    return [n, moyenne(1), moyenne(2), compte(r"[Rr]etire (un|tous)"), compte(r"[Pp]ioche|prends "), f"{main_jouable(cartes)} %"]


def page_poney(slug: str, v: dict, images: dict, extensions: list, poneys: dict) -> str:
    md = fiche_poney(slug)
    intro, suite = md.split("\n## ", 1)
    cartes = {c["num"]: c for c in v["cartes"]}
    de_type = lambda t: [c for c in v["cartes"] if c["type"] == t]
    total = sum(c["qte"] for t in ("personnage", "evenement", "objet") for c in de_type(t))
    if total != 50:
        sys.exit(f"listes-tournoi.json : {slug} a {total} cartes au lieu de 50")
    texte = f'{v["nom"]} – {v["joueur"]}, {v["place"]}, {v["tournoi"]}, {v["date"]}\n' + "\n".join(map(ligne, v["cartes"]))
    liens = [(identifiant(x), x) for x in re.findall(r"^## (.*)", md, re.M)]
    a_venir = next((g for g in extensions if g.get("deck") == slug), None)
    corps = [f'<div class="tete-deck">{dessin(slug)}<div><h1>Deck {e(v["nom"])} : le guide</h1>{markdown(intro)}</div></div>', sommaire([liens[0], ("cles", "Cartes clés"), *liens[1:], *([("pistes", "Prochaines extensions")] if a_venir else []), ("liste", "Liste de tournoi")])]
    gagne, *autres = ("## " + suite).split("\n## ")
    corps += [markdown(gagne), '<h2 id="cles">Cartes clés</h2>', grille([{k: x for k, x in cartes[n].items() if k != "qte"} for n in v["cles"]], images, details=True),
             '<p>La liste, les résultats et les textes des cartes sont sourcés. Les conseils sont une analyse '
             "à partir de ces textes et des règles, pas encore testée en partie.</p>",
              *[markdown("## " + a) + (liste_chapitre_1(slug, images) if a.startswith("Version chapitre 1") else "") for a in autres],
              *([f'<h2 id="pistes">Des cartes des extensions suivantes</h2>{pistes(a_venir, images)}'] if a_venir else []),
              '<h2 id="liste">Une liste de tournoi</h2>',
              f'<p>{e(v["joueur"])}, {e(v["place"])} au {e(v["tournoi"])}, {e(v["date"])}. Source : <a href="https://dreamtcg.vercel.app/topdecks/">DreamTCG</a>. '
              f'Story : {e(v["story"])}.</p>', bouton_copier(texte)]
    for t, titre in (("personnage", "Personnages"), ("objet", "Objets"), ("evenement", "Événements")):
        if cs := de_type(t):
            corps.append(f'<details open><summary>{titre} ({sum(c["qte"] for c in cs)})</summary>{grille(cs, images, details=True, classe="grille deck")}</details>')
    corps.append(f'<details open><summary>Main Character, Scènes et Story</summary>{grille(de_type("mc") + de_type("scene"), images, details=True, classe="grille deck")}'
                 f'{grille([{k: x for k, x in c.items() if k != "qte"} for c in de_type("story")], images, details=True, classe="grille paysage")}</details>')
    autres_decks = "".join(f'<li><a href="poney-{s}.html">{symbole(s)}Deck {e(x["nom"])}</a></li>' for s, x in poneys.items() if s != slug)
    corps.append(f'<section class="continuer"><h2>Les autres decks</h2><p>Connaître un deck, c\'est aussi savoir le battre : chaque guide a sa partie « Comment la battre ». Pour voir lesquels tu croiseras, lis <a href="meta.html">la méta</a>.</p><ul class="decks">{autres_decks}</ul></section>')
    return "\n".join(corps)


def page_essai(essais: list, images: dict) -> str:
    """Tirage de mains au hasard : assets/essai.js lit les decks dans la balise #donnees."""
    donnees = {}
    for cle, _, d in essais:
        donnees[cle] = [{"nom": c["nom"], "num": c["num"], "qte": c["qte"], "cout": int(re.match(r"\d+", str(c["cout_insp"])).group()), "perso": "/" in str(c["cout_insp"]),
                         "valeurs": str(c["cout_insp"]), "effet": c.get("effet", ""), "image": images.get(str(c["ponyrec"]), ""), "lien": f'https://ponyrec.net/cards/{c["ponyrec"]}'}
                        for c in cartes_deck(d)]
        if (total := sum(c["qte"] for c in donnees[cle])) != 50:
            sys.exit(f"Main d'essai : {cle} a {total} cartes au lieu de 50")
    options = "".join(f'<option value="{cle}">{e(nom)}</option>' for cle, nom, _ in essais)
    js = (ASSETS / "essai.js").read_text(encoding="utf-8")
    return f"""<h1>Main d'essai</h1>
<p class="sous">Tire 5 cartes et décide : garder ou mulligan ? Le mulligan renvoie <strong>toute</strong> la main sous le deck, une seule fois.</p>
<p>Repère : une main est jouable avec au moins 2 personnages de coût 3 ou moins, dont un à 1 ou 2. Le pourquoi est dans la <a href="ecole.html#5-mulligan-et-probabilites">leçon 5</a>.</p>
<noscript><p class="bandeau">Cette page a besoin de JavaScript.</p></noscript>
<div id="essai" hidden>
<div class="reglages"><label>Deck : <select>{options}</select></label>
<button type="button" data-essai="nouvelle">Nouvelle main</button>
<button type="button" data-essai="garder">Garder</button>
<button type="button" data-essai="mulligan">Mulligan</button>
<button type="button" data-essai="piocher">Piocher</button></div>
<p class="etat-essai" aria-live="polite"></p><p class="avis-essai" aria-live="polite"></p>
<ul class="grille main-essai"></ul></div>
<script type="application/json" id="donnees">{json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")}</script>
<script src="essai.js?v={empreinte(js)}" defer></script>"""


GUIDE = lambda slug, nom: f'<a href="poney-{slug}.html">{e(nom)}</a>'


def tours(meta: dict, poneys: dict) -> str:
    """Les decks de décembre en tours de château : la hauteur du mur est proportionnelle au nombre de decks."""
    total, maxi = sum(meta["decembre"].values()), max(meta["decembre"].values())
    murs = "".join(f'<li data-n="{n}"{couleurs(s)[:-1]};--n:{n / maxi:.3f}"><div class="colonne"><strong>{n}<small>{round(100 * n / total)} %</small></strong><i></i></div>'
                   f'<a href="poney-{s}.html">{symbole(s)}<span>{e(poneys[s]["nom"])}</span></a></li>' for s, n in sorted(meta["decembre"].items(), key=lambda x: -x[1]))
    return f'<figure class="tours"><figcaption>Les {total} decks relevés en décembre, par Main Character</figcaption><ol>{murs}</ol></figure>'


def blocs_meta(meta: dict, poneys: dict) -> dict:
    """Schémas de files/meta.md, en HTML et CSS : lisibles sans JavaScript et sur téléphone."""
    nom = lambda s: poneys[s]["nom"]
    rangs = "".join(f'<div class="rang"><div><strong>{e(x["rang"])}</strong>{e(x["texte"])}</div><ul>'
                    + "".join(f"<li>{symbole(s)}{GUIDE(s, nom(s))}<span>{e(t)}</span></li>" for s, t in x["poneys"]) + "</ul></div>" for x in meta["france"])
    france = f'<div class="rangs"><p><strong>Estimation</strong>, décembre 2026 : starters et Fantasy Wonderland</p>{rangs}</div>'
    decembre = tours(meta, poneys)

    def case(s, saison):
        n, tout = saison["decks"].get(s, 0), sum(saison["decks"].values())
        part = n / tout                                             # une seule teinte : plus c'est rose, plus il est joué
        return f'<td style="--p:{min(100, round(100 * part / .45))}" title="{n} decks sur {tout}">{round(100 * part)} %</td>'
    entete = "".join(f'<th scope="col">{e(x["nom"])}<small>{e(x["dates"])}, {sum(x["decks"].values())} decks</small></th>' for x in meta["saisons"])
    lignes = "".join(f'<tr><th scope="row">{GUIDE(s, nom(s))}</th>{"".join(case(s, x) for x in meta["saisons"])}</tr>' for s in meta["decembre"])
    saisons = (f'<div class="tableau"><table class="chaleur"><caption>Part des decks bien classés, par saison</caption><thead><tr><th scope="col">Deck</th>{entete}</tr></thead>'
               f"<tbody>{lignes}</tbody></table></div>")
    c1 = "".join(f'<tr><td>{GUIDE(s, nom(s))}</td>{"".join(f"<td>{x}</td>" for x in chiffres(cartes_deck(deck_chapitre_1(s))))}</tr>' for s in meta["decembre"] if s in CHAPITRE_1)
    return {"meta-france": france, "meta-decembre": decembre, "meta-saisons": saisons, "chiffres-chapitre-1": TABLE_CHIFFRES.format(c1)}


TABLE_CHIFFRES = ('<div class="tableau"><table><thead><tr><th>Deck</th><th>Personnages</th><th>Coût moyen</th><th>Inspiration moyenne</th><th>Retraits</th>'
                  "<th>Cartes qui piochent ou cherchent</th><th>Main jouable</th></tr></thead><tbody>{}</tbody></table></div>")


def blocs_cartes(cartes: dict, starters: dict, stories: list, poneys: dict, images: dict) -> dict:
    boites = {s: [{**cartes[n], "qte": q} for n, q in v["cartes"].items()] for s, v in starters.items()}
    lignes = "".join(f'<tr><td>{GUIDE(s, starters[s]["nom"])}</td>{"".join(f"<td>{x}</td>" for x in chiffres(b))}</tr>' for s, b in boites.items())
    contenu = "".join(f'<details><summary>Contenu du starter {e(starters[s]["nom"])}</summary>{grille(b, images, details=True, classe="grille deck")}</details>' for s, b in boites.items())
    histoires = "".join(f'<tr><td>{e(poneys[x["poney"] if x["poney"] != "twilight" else "twilight-sparkle"]["nom"])}</td><td><strong>{e(x["nom"])}</strong></td>'
                        f'<td>{"Starter" if x["cartes"][0]["num"].startswith("SD") else "Fantasy Wonderland"} ({x["cartes"][0]["num"]} à {x["cartes"][3]["num"]})</td>'
                        f'<td>{e(x["cartes"][1]["effet"])}</td><td>{e(x["cartes"][2]["effet"])}</td></tr>' for x in stories)
    # (rareté, un tous les N boosters ou nombre par booster, garanti par display) : chiffres de Kayou, source dans extensions.md
    taux = [("C", "2 par booster", "40"), ("U ou SPR", "1 par booster, parfois 2", "20"), ("ER", "presque 1 par booster", "19 en moyenne"), ("SR", "1 booster sur 3", "7 en moyenne"),
            ("GR", "1 booster sur 10", "2"), ("CR", "1 booster sur 10", "2"), ("RR", "1 booster sur 20", "1"), ("※ GR", "1 booster sur 20", "1"), ("※ ER", "1 booster sur 20", "1"),
            ("※ SPR", "1 booster sur 80", "1 display sur 4"), ("※ CR", "1 booster sur 160", "1 display sur 8"), ("※ RR", "1 booster sur 640", "1 display sur 32")]
    return {"starters": TABLE_CHIFFRES.format(lignes) + "<h3>Ce qu'il y a dans chaque boîte</h3>" + contenu,
            "stories": f'<div class="tableau"><table><thead><tr><th>Poney</th><th>Histoire</th><th>Où la trouver</th><th>Étape II</th><th>Étape III</th></tr></thead><tbody>{histoires}</tbody></table></div>',
            "raretes": '<div class="tableau"><table><thead><tr><th>Rareté</th><th>Fréquence</th><th>Dans un display</th></tr></thead><tbody>'
                       + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}{' garanti' + 's' * (int(c) > 1) if c.isdigit() else ''}</td></tr>" for a, b, c in taux) + "</tbody></table></div>"}


def tableau_cartes(cartes: list) -> str:
    def filtre(c):                                               # lus par les filtres de la page Cartes (site.js)
        rarete = re.match(r"(?:.*-)?([A-Z]+)\d+$", c["num"])[1]
        poney = f' data-poney="{e(c["nom"])}"' if c["type"] == "personnage" else ""
        return f' data-type="{c["type"]}" data-cout="{valeurs(c)[0]}" data-rarete="{rarete}"{poney}'
    lignes = "".join(f'<tr{filtre(c)}><td><a href="https://ponyrec.net/cards/{c["ponyrec"]}">{e(c["nom"])}</a></td><td>{e(c["num"])}</td>'
                     f'<td>{e(c["cout_insp"])}</td><td>{e(c["effet"]) or "Sans effet"}</td></tr>' for c in cartes)
    return (f'<div class="tableau"><table class=cartes-texte><thead><tr><th>Carte</th><th>Numéro</th><th>Coût/Insp.</th><th>Effet</th></tr></thead>'
            f"<tbody>{lignes}</tbody></table></div>")


def page_cartes(cartes: list) -> str:
    """Toutes les cartes jouables du chapitre 1 en texte : page légère, le visuel ne se charge qu'au survol."""
    six = ["Twilight Sparkle", "Rainbow Dash", "Applejack", "Fluttershy", "Rarity", "Pinkie Pie"]
    persos = [c for c in cartes if c["type"] == "personnage"]
    groupes = [(n, [c for c in persos if c["nom"] == n]) for n in six]
    groupes += [("Autres personnages", sorted((c for c in persos if c["nom"] not in six), key=lambda c: c["nom"])),
                ("Événements", [c for c in cartes if c["type"] == "evenement"]), ("Objets", [c for c in cartes if c["type"] == "objet"])]
    tri = lambda g: g if g[0] == "Autres personnages" else (g[0], sorted(g[1], key=lambda c: (valeurs(c)[0], c["num"])))
    deck = lambda n: identifiant(n) if n in six else ""
    sections = "".join(f'<section class="groupe-cartes"{couleurs(deck(n)) if deck(n) else ""}><h2 id="{identifiant(n)}">{symbole(deck(n)) if deck(n) else ""}<span>{e(n)} <small>({len(cs)})</small></span></h2>{tableau_cartes(cs)}</section>' for n, cs in map(tri, groupes))
    options = lambda choix: "".join(f'<option value="{e(v)}">{e(t)}</option>' for v, t in choix)
    autres = sorted({c["nom"] for c in persos} - set(six))
    couts = sorted({valeurs(c)[0] for c in cartes})
    presentes = {re.match(r"(?:.*-)?([A-Z]+)\d+$", c["num"])[1] for c in cartes}
    raretes = [(k, f"{k} ({n})") for k, n in (("C", "Common"), ("U", "Uncommon"), ("SPR", "Sapphire Rare"), ("SR", "Silver Rare"), ("GR", "Gold Rare"),
                                             ("CR", "Colorful Rare"), ("PR", "promo"))]
    if presentes != {k for k, _ in raretes}:
        sys.exit(f"Page Cartes : raretés à revoir dans les filtres, {presentes}")
    return f"""<h1>Les cartes en français</h1>
<p class="sous">Les {len(cartes)} personnages, Événements et Objets du premier chapitre : les 6 starters (SD01), Fantasy Wonderland (BP01) et les promos (PR).</p>
<details><summary>Comment lire les cartes</summary>
<p>Les cartes n'existent qu'en anglais. L'effet est résumé en français : en cas de doute, c'est le texte anglais de la carte qui compte. Passe sur un nom, ou touche-le, pour voir la carte.
<strong>2/4</strong> veut dire coût 2, Inspiration 4. Les mots comme Appear ou Farewell sont dans le <a href="regles.html#lexique-les-mots-des-cartes">lexique</a>, les Scènes et les histoires sur <a href="stories-scenes.html">leur page</a>.</p>
<p>Tu veux savoir quel deck tu peux monter avec les tiennes ? Note-les dans <a href="collection.html">Ma collection</a>.</p></details>
<form class="recherche" role="search" hidden>
<label>Chercher <input name="q" type="search" placeholder="pioche, Gummy, BP01-CR…" autocomplete="off"></label>
<label>Type <select name="type"><option value="">Tous</option>{options([("personnage", "Personnages"), ("evenement", "Événements"), ("objet", "Objets")])}</select></label>
<label>Personnage <select name="poney"><option value="">Tous</option><optgroup label="Les six poneys">{options((n, n) for n in six)}</optgroup><optgroup label="Les autres">{options((n, n) for n in autres)}</optgroup></select></label>
<label>Coût <select name="cout"><option value="">Tous</option><optgroup label="Au plus">{options((f"m{n}", f"{n} ou moins") for n in couts[1:-1])}</optgroup><optgroup label="Exactement">{options((str(n), str(n)) for n in couts)}</optgroup></select></label>
<label>Rareté <select name="rarete"><option value="">Toutes</option>{options(raretes)}</select></label>
<button type="button" class="effacer discret" hidden>Effacer les filtres</button></form>
<p class="compte" aria-live="polite" hidden></p>
<div class="sommaire">{"".join(f'<a href="#{identifiant(n)}"{couleurs(deck(n)) if deck(n) else ""}>{e(n)}</a>' for n, _ in groupes)}</div>
{sections}"""


def page_mentions() -> str:
    """Mentions légales et vie privée. À revoir si l'hébergeur, le domaine ou un service externe change."""
    return """<h1>Mentions légales et vie privée</h1>
<p class="sous">En bref : pas de compte, pas de publicité ajoutée par ce site, pas de mesure d'audience, et aucun cookie déposé par ce site.</p>
<h2>L'éditeur</h2>
<p>poneytcg.fr est un site de fan gratuit, édité par un particulier à titre non professionnel. Comme le permet l'article 1-1 de la loi du 21 juin 2004 pour la confiance dans l'économie numérique, l'éditeur ne publie pas son identité et indique ici celle de l'hébergeur.</p>
<p>Pour toute question, une demande de retrait ou un droit de réponse : <strong><a href="mailto:contact@poneytcg.fr">contact@poneytcg.fr</a></strong>.</p>
<h2>L'hébergeur</h2>
<p>GitHub, Inc., 88 Colin P. Kelly Jr. St., San Francisco, CA 94107, États-Unis (service <a href="https://docs.github.com/en/pages">GitHub Pages</a>). Le contacter : <a href="https://support.github.com/">support.github.com</a>.</p>
<h2>Écrire et proposer du contenu</h2>
<p>Une seule adresse : <strong><a href="mailto:contact@poneytcg.fr">contact@poneytcg.fr</a></strong>. Une erreur, une demande de retrait ou une idée : tout est bienvenu.</p>
<p>Ce qui aide le plus :</p>
<ul><li>un <strong>résultat de tournoi en France</strong> : la date, le lieu, le nombre de joueurs et les decks ;</li>
<li>un <strong>lieu où jouer</strong> : une boutique, un club, un rendez-vous régulier ;</li>
<li>une <strong>decklist</strong> ou un conseil testé en partie ;</li>
<li>une <strong>vidéo en français</strong> sur le jeu.</li></ul>
<p>Dis sous quel pseudo te citer, ou si tu préfères ne pas l'être. Je relis et je vérifie avant de publier, et je ne peux pas tout retenir. N'envoie pas de scans de cartes : ce site n'héberge aucun visuel du jeu.</p>
<p>Tu as un compte GitHub ? Les <a href="https://github.com/AlexPluch/mlp-tcg/issues">signalements du dépôt</a> marchent aussi, mais ils sont visibles de tous.</p>
<h2>Tes données quand tu m'écris</h2>
<p>Rien ne t'oblige à m'écrire, et ton adresse e-mail suffit pour que je te réponde.</p>
<ul><li><strong>Qui s'en occupe :</strong> l'éditeur du site, à l'adresse <a href="mailto:contact@poneytcg.fr">contact@poneytcg.fr</a>.</li>
<li><strong>Pour quoi faire :</strong> te répondre, et publier ce que tu proposes si tu es d'accord. Jamais de publicité, de revente ni de liste de diffusion.</li>
<li><strong>Sur quelle base :</strong> mon intérêt légitime à répondre aux messages reçus, et ton accord pour publier ton pseudo. Tu peux le retirer quand tu veux.</li>
<li><strong>Qui les voit :</strong> moi, et le service qui achemine et garde les messages : OVHcloud (France). Les messages reçus avant le 31 décembre 2026 sont aussi passés par Microsoft (États-Unis).</li>
<li><strong>Combien de temps :</strong> un an au plus après notre dernier échange, puis je supprime les messages.</li>
<li><strong>Tes droits :</strong> demander à voir tes données, à les corriger, à les effacer ou à en limiter l'usage, et t'opposer à cet usage. Écris-moi : je réponds en un mois au plus. Si ma réponse ne te convient pas, tu peux <a href="https://www.cnil.fr/fr/plaintes">te plaindre à la CNIL</a>.</li></ul>
<p>Tu as moins de 15 ans ? Demande à un parent avant de m'écrire, et ne donne ni ton nom complet, ni ton adresse, ni ton école.</p>
<h2>Ce qui passe par d'autres serveurs</h2>
<p>Afficher une page ou une image demande de contacter le serveur qui l'héberge. Il voit alors ton adresse IP, comme sur n'importe quel site. Le site demande au navigateur de ne pas leur dire quelle page tu regardes.</p>
<ul><li><strong>GitHub</strong> (États-Unis) héberge les pages et reçoit l'adresse IP des visiteurs. Il déclare suivre le cadre de protection des données entre l'Union européenne et les États-Unis : voir <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">sa politique de confidentialité</a>, en anglais.</li>
<li><strong>PonyRec</strong> fournit les images des cartes.</li>
<li><strong>YouTube (Google)</strong> n'est contacté que si tu lances une vidéo des pages <a href="videos.html">Vidéos</a> ou <a href="debuter.html">Débuter</a> et que tu acceptes le message affiché avant. YouTube sait alors que tu viens de ce site, peut garder des informations sur ton appareil et afficher ses propres publicités : ce site ne les choisit pas et n'en tire aucun revenu. Voir <a href="https://policies.google.com/privacy?hl=fr">les règles de confidentialité de Google</a>. Pour changer d'avis, recharge la page : ton accord n'est pas gardé.</li></ul>
<h2>Ce qui reste sur ton appareil</h2>
<p>Ces données servent seulement à faire marcher ce que tu utilises. Elles ne me sont jamais envoyées et ne servent pas à te suivre : c'est pourquoi le site n'affiche pas de bandeau de cookies.</p>
<ul><li><strong>Une copie des pages,</strong> après ta première visite, pour que le site marche sans réseau. Elle ne contient rien sur toi.</li>
<li><strong>Tes données de jeu :</strong> l'organisateur de tournoi, le compagnon de partie, le défi du jour et ta collection les gardent pour que tu les retrouves. Les <a href="premiere-partie.html">mini-jeux</a> retiennent seulement lesquels tu as finis. Les boutons « Effacer ce tournoi », « Vider le carnet » et « Vider la collection » suppriment les données de ces outils. Effacer les données du site dans ton navigateur supprime tout.</li></ul>
<p>La recherche du site se fait aussi sur ton appareil : les mots que tu y tapes ne sont pas envoyés.</p>
<h2>Droits et marques</h2>
<p>Site non officiel, ni publié, ni approuvé, ni financé par Hasbro ou Kayou. My Little Pony, ses personnages, les visuels et les textes des cartes appartiennent à Hasbro et Kayou. Les vidéos des joueurs appartiennent à leurs auteurs.</p>
<p>Les textes, les dessins et les mini-vidéos de poneytcg.fr sont des créations du site. Tu peux partager les mini-vidéos et imprimer l'aide de jeu librement ; pour reprendre un guide ailleurs, cite le site avec un lien. Un contenu t'appartient et tu veux le faire retirer ? Écris à <a href="mailto:contact@poneytcg.fr">contact@poneytcg.fr</a>, avec le lien de la page.</p>
<p>Les prix cités sont relevés à la main et donnés à titre indicatif. Ce site ne vend rien et ne touche rien sur les achats faits dans les boutiques citées.</p>
<p class="infos">Page revue le 28 décembre 2026.</p>"""


COULEURS = {"applejack": "#b8560b", "rainbow-dash": "#1668a8", "twilight-sparkle": "#6b3fa0", "fluttershy": "#8a7413", "rarity": "#5b5f97", "pinkie-pie": "#b32a74"}
LECTURE = '<svg viewBox="0 0 26 28" aria-hidden="true" focusable="false"><path d="M3 3 24 14 3 25Z" fill="#3d2150" stroke="#3d2150" stroke-width="4" stroke-linejoin="round"/></svg>'
GROUPES_VIDEOS = [("finale", "Les finales", "Cinq dernières rondes de tournoi en Thaïlande, la scène la plus active que j'ai trouvée. Je ne dis pas qui gagne."),
                  ("tournoi", "En tournoi, avec commentaires", "Des joueurs filment leur tournoi local. Touche un minutage pour aller droit au moment."),
                  ("partie", "Parties pour apprendre", "Des duels complets, dont les six starters."),
                  ("francais", "En français", "Il y en a très peu. Tu en connais une autre ? Écris-moi, l'adresse est en bas de page.")]


def minute(s: int) -> str:
    return f"{s // 3600}:{s % 3600 // 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


APPRENDRE = {"id": "5GCgCpKvA7g", "duree": 519, "date": "2026-12-26T18:40:00+01:00", "nom": "Apprendre à jouer au My Little Pony TCG en 9 minutes",
             "description": "Les bases du My Little Pony TCG en français, pas à pas : le but, les cartes, la mise en place, le tour, le Contact et l'Inspo Boost, avec un tour complet en exemple.",
             "chapitres": [(7, "Le but du jeu"), (53, "Ton deck"), (86, "Lire une carte"), (122, "La mise en place"), (173, "Ton tour"), (241, "Le Contact"),
                           (293, "Avancer"), (349, "L'Inspo Boost"), (398, "Un tour complet"), (473, "Les 4 oublis")]}


def video_apprendre() -> str:
    """Notre vidéo longue (tuto_video.py), dans le même lecteur que la page Vidéos : YouTube n'est contacté qu'après accord. Affiche : docs/mini-apprendre.jpg."""
    v, adresse = APPRENDRE, f'https://www.youtube.com/watch?v={APPRENDRE["id"]}'
    fins = [s for s, _ in v["chapitres"][1:]] + [v["duree"]]
    fiche = {"@context": "https://schema.org", "@type": "VideoObject", "name": v["nom"], "description": v["description"], "thumbnailUrl": f"{SITE}mini-apprendre.jpg",
             "embedUrl": f'https://www.youtube-nocookie.com/embed/{v["id"]}', "uploadDate": v["date"], "duration": f'PT{v["duree"] // 60}M{v["duree"] % 60}S', "inLanguage": "fr",
             "hasPart": [{"@type": "Clip", "name": t, "startOffset": s, "endOffset": f, "url": f"{adresse}&t={s}s"} for (s, t), f in zip(v["chapitres"], fins)]}
    moments = "".join(f'<li><button type="button" class="minute" data-debut="{s}">{minute(s)}</button>{e(t)}</li>' for s, t in v["chapitres"])
    image = ("../../docs/" if COIN else "") + "mini-apprendre.jpg"
    return (f'<article class="video longue" data-video="{v["id"]}"><button type="button" class="affiche" data-debut="0" aria-label="Lire la vidéo : {e(v["nom"])}">'
            f'<img src="{image}" width="960" height="540" alt="" loading="lazy"><span class="lire">{LECTURE}</span></button>'
            f'<div><h3>{e(v["nom"])}</h3><ul>{moments}</ul><p class="infos"><a href="{adresse}">Voir sur YouTube</a></p></div></article>'
            + ("" if COIN else '<script type="application/ld+json">' + json.dumps(fiche, ensure_ascii=False).replace("</", "<\\/") + "</script>"))


def page_videos(videos: list, poneys: dict, mini: list) -> str:
    """Vidéos d'autres chaînes, dans leur lecteur YouTube chargé au clic, et mini-vidéos du site (assets/mini-videos.json)."""
    mois = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
    nom = lambda s: poneys[s]["nom"]

    def bloc(v):
        a, m, j = map(int, v["date"].split("-"))
        coul = [COULEURS[s] for s in v["decks"]] or ["#6b3fa0", "#c42a78"]
        duel = [v["decks"][0], v["decks"][-1]] if v["decks"] else []
        titre = " contre ".join(map(nom, v["decks"])) or v["titre"]
        moments = "".join(f'<li><button type="button" class="minute" data-debut="{s}">{minute(s)}</button>{e(t)}</li>' for s, t in v["moments"])
        guides = ", ".join(dict.fromkeys(GUIDE(s, nom(s)) for s in v["decks"]))
        return (f'<article class="video" id="v-{v["id"]}" data-video="{v["id"]}" data-decks="{" ".join(v["decks"])}">'
                f'<button type="button" class="affiche" data-debut="0" style="--a:{coul[0]};--b:{coul[-1]}" aria-label="Lire la vidéo : {e(titre)}{"" if titre == v["titre"] else e(" (" + v["titre"] + ")")}"><span class="duel">{"".join(map(dessin, duel))}</span><span class="lire">{LECTURE}</span><span class="titre-affiche">{e(titre)}</span></button>'
                f'<div><h3>{e(v["titre"])}</h3><p class="infos">{e(v["chaine"])}, {j}{"er" if j == 1 else ""} {mois[m - 1]} {a}, {minute(v["duree"])}, en {v["langue"]}{", " + v["extension"] if v["extension"] else ""}</p>'
                f'<p>{e(v["texte"])}</p>{f"<ul>{moments}</ul>" if moments else ""}'
                f'<p class="infos">{f"Guides : {guides}. " if guides else ""}<a href="https://www.youtube.com/watch?v={v["id"]}">Voir sur YouTube</a></p></div></article>')
    groupes = "".join(f'<section class="groupe-videos"><h2 id="{g}">{e(t)}</h2><p>{e(x)}</p><div class="videos">{"".join(bloc(v) for v in videos if v["groupe"] == g)}</div></section>' for g, t, x in GROUPES_VIDEOS)
    boutons = '<button type="button" aria-pressed="true">Tous les decks</button>' + "".join(f'<button type="button" data-deck="{s}" aria-pressed="false">{e(nom(s))}</button>' for s in COULEURS)
    courtes = "".join(f'<figure><video controls preload="none" playsinline poster="{m["fichier"]}.jpg" src="{m["fichier"]}.mp4" aria-label="{e(m["titre"])}, avec musique et textes affichés"></video><figcaption><strong>{e(m["titre"])}</strong>{e(m["texte"])}</figcaption></figure>' for m in mini)
    ressources = (FICHES / "ressources.md").read_text(encoding="utf-8")
    # Google ne retient que les vidéos de 30 secondes et plus
    longues = [] if COIN else [m for m in mini if m.get("secondes", 0) >= 30]
    fiches = "".join('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "VideoObject", "name": m["titre"] + " – My Little Pony TCG", "description": m["description"],
                     "thumbnailUrl": f'{SITE}{m["fichier"]}.jpg', "contentUrl": f'{SITE}{m["fichier"]}.mp4', "uploadDate": m["date"], "duration": f'PT{round(m["secondes"])}S', "inLanguage": "fr"}, ensure_ascii=False).replace("</", "<\\/") + "</script>\n" for m in longues)
    ailleurs = [(identifiant(x), x) for x in re.findall(r"^## (.*)", ressources, re.M)]
    return f"""<h1>Vidéos et ressources</h1>
<p class="sous">Le jeu en musique et en 30 secondes, {len(videos)} vidéos de joueurs présentées en français, et les bons sites pour aller plus loin.</p>
{sommaire([*([("courtes", "Nos mini-vidéos")] if mini else []), ("joueurs", "Vidéos des joueurs"), *ailleurs])}
{f'<h2 id="courtes">Nos mini-vidéos</h2><p>Dessinées par ce site, à partager librement avec le lien. Les suivantes sortent sur <a href="{CHAINE}">notre chaîne YouTube</a>, avec une vidéo longue : <a href="debuter.html#{identifiant("La vidéo : apprendre à jouer en 9 minutes")}">apprendre à jouer en 9 minutes</a>.</p><div class="verticales">{courtes}</div>' if mini else ""}
<h2 id="joueurs">Les vidéos des joueurs</h2>
<p>Elles appartiennent à leurs auteurs et s'affichent dans le lecteur YouTube. Le lecteur ne se charge que si tu touches une affiche et que tu l'acceptes. Abonne-toi à leurs chaînes : ce sont elles qui font vivre le jeu.</p>
{sommaire([(g, t) for g, t, _ in GROUPES_VIDEOS])}
<div class="filtres" hidden>{boutons}</div>
{groupes}
<h2>Regarder pour progresser</h2>
<ol><li><strong>Coupe le son au premier passage,</strong> et mets en pause avant chaque Contact : où mettrais-tu tes Inspo Boost ?</li>
<li><strong>Compte les actions.</strong> Il en faut 8 pour gagner sans effet de carte. Qui est en avance ?</li>
<li><strong>Note la première erreur,</strong> pas la dernière. C'est souvent là que la partie bascule.</li></ol>
{markdown(ressources)}
{fiches}"""


def resultats_quiz() -> str:
    """Les six résultats du quiz, cachés jusqu'à la dernière réponse."""
    noms = {s: n.removesuffix(" (chapitre 1)") for s, n, _ in ESSAIS}
    return "".join(f'<article class="resultat" data-deck="{s}" data-nom="{e(n)}"><div class="tete-deck"{couleurs(s)}>{dessin(s)}<div><h2>Tu es {e(n)} !</h2><p>{e(STYLES[s]["phrase"])}. {e(markdown_intro(s))}</p></div></div>'
                   f'<p><a class="bouton" href="poney-{s}.html">Lire le guide de ce deck</a></p></article>' for s, n in noms.items())


def page_a_propos() -> str:
    """Qui publie, d'où viennent les informations et comment elles sont vérifiées. À revoir si une source ou une méthode change."""
    return f"""<h1>À propos de {NOM_SITE}</h1>
<p class="sous">Un guide gratuit et non officiel, en français, pour le jeu de cartes My Little Pony de Kayou. Voici d'où viennent les informations, et ce qui reste une opinion.</p>
<h2>Pourquoi ce site</h2>
<p>Dans les boutiques françaises, je n'ai trouvé que des boîtes en anglais. Ce site sert à jouer quand même : comprendre les règles, lire ses cartes, choisir un deck et trouver des adversaires.</p>
<h2>D'où viennent les informations</h2>
<ul><li><strong>Les règles</strong> suivent le règlement officiel de Kayou, version 1.3.0. Les numéros entre parenthèses y renvoient, pour que tu puisses vérifier.</li>
<li><strong>Les effets des cartes</strong> sont traduits à partir des cartes anglaises, contrôlées sur le <a href="https://kayoumylittleponycardgame.miraheze.org/">wiki fan</a> ou sur <a href="https://ponyrec.net/">PonyRec</a>. Ce ne sont pas des traductions officielles : en cas de doute, la carte anglaise l'emporte.</li>
<li><strong>Les listes de tournoi</strong> viennent de <a href="https://dreamtcg.vercel.app/topdecks/">DreamTCG</a>. Chaque guide donne le joueur, la place, le tournoi et la date.</li>
<li><strong>Les prix</strong> sont relevés à la main dans les boutiques, à la date indiquée sur <a href="starters.html#les-prix-releves">la page des starters</a>.</li>
<li><strong>Les actualités</strong> citent chacune leur source. <a href="actualites.html">La page</a> donne la date de la dernière vérification.</li></ul>
<h2>Ce qui est une analyse</h2>
<p>Les conseils de jeu sont tirés des textes des cartes, des règles et de calculs de probabilités. Quand un conseil n'a pas encore été testé en partie, la page le dit. Le classement des decks en France est une <a href="meta.html">estimation</a>, faute de résultats français publiés.</p>
<h2>L'aide d'une IA</h2>
<p>Ce site est fait avec l'aide d'une intelligence artificielle, Claude. Elle sert à écrire les textes, à traduire les cartes, à dessiner les illustrations et à programmer les outils. C'est ce qui permet de tenir un guide aussi complet, gratuitement. Une IA peut se tromper : c'est pour ça que les pages citent leurs sources, et que les signalements d'erreur sont précieux.</p>
<h2>Une erreur ?</h2>
<p>Écris à <a href="mailto:contact@poneytcg.fr">contact@poneytcg.fr</a> avec le lien de la page et, si possible, la règle ou la carte concernée. La date en bas de chaque page change seulement quand son texte change.</p>
<h2>Indépendance</h2>
<p>Le site n'est lié ni à Hasbro ni à Kayou. Il n'affiche pas de publicité, ne vend rien et ne touche rien sur les achats faits dans les boutiques citées. Le reste est dans les <a href="mentions.html">mentions légales</a>.</p>"""


def js_outil(slug: str) -> str:
    """Le script d'un outil ; « /*DESSINS*/ » y est remplacé par les dessins communs aux vidéos, « /*MOTEUR*/ » par le moteur de jeu."""
    return (ASSETS / f"outil-{slug}.js").read_text(encoding="utf-8").replace(
        "/*DESSINS*/", (ASSETS / "dessins.js").read_text(encoding="utf-8")).replace("/*MOTEUR*/", (ASSETS / "moteur-partie.js").read_text(encoding="utf-8"))


def page_outil(slug: str, titre: str, donnees: dict | None = None) -> str:
    js = js_outil(slug)
    bloc = f'<script type="application/json" id="donnees">{json.dumps(donnees, ensure_ascii=False, separators=(",", ":")).replace("</", "<" + chr(92) + "/")}</script>\n' if donnees else ""
    texte = (ASSETS / f"outil-{slug}.html").read_text(encoding="utf-8").replace("{{resultats}}", resultats_quiz())
    return f"<h1>{e(titre)}</h1>\n{texte}{bloc}<script src=\"outil-{slug}.js?v={empreinte(js)}\" defer></script>"


def donnees_collection(cartes_1: list, stories: list, starters: dict) -> dict:
    """Base de « Ma collection » : cartes du chapitre 1 dans l'ordre d'affichage, decks proposés et contenu des starters."""
    six = [s for s, _, _ in ESSAIS]
    decks = {s: deck_chapitre_1(s) for s in six}
    poney = {s: decks[s]["main_character"]["nom"] for s in six}
    cle = lambda h: "twilight-sparkle" if h["poney"] == "twilight" else h["poney"]
    base, groupes = {}, []

    def groupe(nom, cartes, t, style="", paysage=False):
        for c in cartes:
            base[c["num"]] = {"n": c["nom"], "t": t, "r": re.match(r"(?:.*-)?([A-Z]+)\d+$", c["num"])[1], "id": c.get("ponyrec")}
        groupes.append({"nom": nom, "cartes": [c["num"] for c in cartes], "style": style, "paysage": paysage})
    tri = lambda l: sorted(l, key=lambda c: (valeurs(c)[0], c["num"]))
    persos = [c for c in cartes_1 if c["type"] == "personnage"]
    for s in six:
        groupe(poney[s], tri(c for c in persos if c["nom"] == poney[s]), "p", couleurs(s)[8:-1])
    groupe("Autres personnages", sorted((c for c in persos if c["nom"] not in poney.values()), key=lambda c: (c["nom"], c["num"])), "p")
    groupe("Événements", tri(c for c in cartes_1 if c["type"] == "evenement"), "e")
    groupe("Objets", tri(c for c in cartes_1 if c["type"] == "objet"), "o")
    groupe("Main Characters", [decks[s]["main_character"] for s in six], "m")
    groupe("Scènes des starters", [decks[s]["scene"] for s in six], "s")
    groupe("Histoires", [{**c, "nom": f'{h["nom"]}, {c["nom"][0].lower()}{c["nom"][1:]}'} for h in stories for c in h["cartes"]], "h", paysage=True)

    listes, boites = {}, {}
    for s in six:
        d = decks[s]
        l = {d["main_character"]["num"]: 1, d["scene"]["num"]: d["scene"]["qte"], **{c["num"]: 1 for c in d["story"]["cartes"]}}
        for x in d["sections"]:
            for c in x["cartes"]:
                l[c["num"]] = l.get(c["num"], 0) + c["qte"]
        listes[s] = {"nom": f"deck {poney[s]}", "poney": poney[s], "style": couleurs(s)[8:-1], "liste": l}
        histoire = next(h for h in stories if cle(h) == s and h["cartes"][0]["num"].startswith("SD"))
        boites[s] = {d["main_character"]["num"]: 1, d["scene"]["num"]: 15, **{c["num"]: 1 for c in histoire["cartes"]}, **starters[s]["cartes"]}
    for s, l in [*((s, x["liste"]) for s, x in listes.items()), *boites.items()]:
        if sum(l.values()) != 70 or (inconnues := set(l) - set(base)):
            sys.exit(f"Ma collection : liste {s} à revoir, {sum(l.values())} cartes, inconnues : {set(l) - set(base)}")
    return {"cartes": base, "groupes": groupes, "decks": listes, "starters": boites}


def donnees_analyse(cartes_1: list, stories: list, poneys: dict, decks: list, extensions: list) -> dict:
    """Base de l'analyseur : {numéro: {n nom, t type, c coût, i Inspiration, x effet}} et les listes de référence."""
    types = {"personnage": "p", "evenement": "e", "objet": "o", "scene": "s", "story": "h", "mc": "m"}
    base = {}

    def ajouter(c, t):
        num = c["num"].replace("※", "")
        cout, insp = valeurs(c) if c.get("cout_insp") else (None, None)
        if num not in base or (not base[num]["x"] and c.get("effet")):
            base[num] = {"n": c["nom"], "t": t, "c": cout, "i": insp, "x": c.get("effet") or ""}
    for c in cartes_1:
        ajouter(c, types[c["type"]])
    for h in stories:
        for c in h["cartes"]:
            ajouter({**c, "nom": f'{h["nom"]}, {c["nom"][0].lower()}{c["nom"][1:]}'}, "h")
    listes = {}
    for slug, v in poneys.items():
        for c in v["cartes"]:
            ajouter(c, types[c["type"]])
        listes[f"tournoi-{slug}"] = {"nom": f'{v["nom"]}, liste de tournoi', "liste": {c["num"].replace("※", ""): c["qte"] for c in v["cartes"]}}
    for cle, nom, d in decks:
        ajouter(d["main_character"], "m")
        ajouter(d["scene"], "s")
        liste = {d["main_character"]["num"]: 1, d["scene"]["num"]: d["scene"]["qte"], **{c["num"]: 1 for c in d["story"]["cartes"]}}
        for c in cartes_deck(d):
            liste[c["num"]] = liste.get(c["num"], 0) + c["qte"]
        listes[cle] = {"nom": nom, "liste": liste}
    for g in extensions:
        for c in g["cartes"]:
            if "/" in str(c.get("cout_insp", "")):
                ajouter(c, "p")
    return {"cartes": base, "decks": listes}


def dater(pages: dict, dates: dict) -> dict:
    """Date du dernier vrai changement de texte de chaque page (assets/dates-pages.json) : ni le style, ni le menu, ni une simple régénération ne comptent."""
    jour, neuves = datetime.date.today().isoformat(), {}
    for f, contenu in pages.items():
        if f.endswith(".html") and f not in REDIRECTIONS and f != "404.html":
            marque = empreinte(texte_page(contenu))
            ancienne = dates.get(f, {})
            neuves[f] = ancienne if ancienne.get("texte") == marque else {"texte": marque, "date": jour}
    return neuves


def texte_page(contenu: str) -> str:
    corps = re.search(r"<main.*?</main>", contenu, re.S)[0]
    corps = re.sub(r'<nav class="sous-menu".*?</nav>|<script.*?</script>', " ", corps, flags=re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", corps).split())


def typographie(contenu: str) -> str:
    """Espaces insécables du français dans le texte de <main> : « : », « ? », « » », « % » et « € » ne passent jamais seuls à la ligne. Ni le code, ni les champs, ni les attributs ne changent."""
    debut, fin = contenu.find("<main"), contenu.find("</main>")
    if debut < 0:
        return contenu
    morceaux = re.split(r"(<(?:script|style|textarea|code|option)\b.*?</(?:script|style|textarea|code|option)>|<[^>]+>)", contenu[debut:fin], flags=re.S)
    for i in range(0, len(morceaux), 2):                          # un morceau sur deux est du texte
        morceaux[i] = re.sub(r" (?=[:;?!»%€])", "\u00a0", morceaux[i]).replace("« ", "«\u00a0")
    return contenu[:debut] + "".join(morceaux) + contenu[fin:]


def plan_du_site(fichiers: list, dates: dict) -> str:
    adresses = "".join(f"<url><loc>{SITE}{'' if f == 'index.html' else f}</loc><lastmod>{dates[f]['date']}</lastmod></url>\n" for f in fichiers if f.endswith(".html"))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{adresses}</urlset>\n'


CHEMINS = [("Apprendre", "#ff7d9c", [("debuter", "Débuter", "le jeu en 3 phrases"), ("premiere-partie", "Mini-jeux", "apprendre en jouant, sans cartes"), ("regles", "Règles et lexique", "numéros officiels, mots anglais"),
                                     ("faq", "Questions et litiges", "les doutes en pleine partie"), ("aide-de-jeu", "Aide de jeu", "2 pages à imprimer"), ("quiz", "Quel poney es-tu ?", "six questions, un deck")]),
           ("Decks", "#ffab6b", [("strategie", "Les 7 guides de deck", "main de départ, erreurs, listes"), ("meta", "La méta", "en France et ailleurs"), ("ecole", "École de stratégie", "six leçons et des exercices"),
                                 ("analyse", "Analyseur de deck", "légal ? régulier ?"), ("essai", "Main d'essai", "garder ou mulligan ?")]),
           ("Cartes", "#8fe3a4", [("cartes", "Les cartes en français", "257 effets, avec filtres"), ("collection", "Ma collection", "quel deck peux-tu monter ?"), ("stories-scenes", "Histoires et Scènes", "laquelle choisir"),
                                  ("extensions", "Extensions et raretés", "sorties, codes et chances"), ("starters", "Starters et achats", "lequel prendre, à quel prix"), ("cartes-kayou", "Collection ou jeu ?", "reconnaître les cartes Kayou")]),
           ("Jouer", "#7cc8f5", [("partie", "Compagnon de partie", "étapes, Plans, statistiques"), ("defi", "Défi du jour", "trois Contacts à résoudre"), ("competition", "Guide des tournois", "règles et préparation"),
                                 ("tournoi", "Organiser un tournoi", "rondes suisses et chrono"), ("videos", "Vidéos et ressources", "les nôtres, les joueurs, le web"), ("actualites", "Actualités", "sorties, annonces, événements")])]


MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


def jour(iso: str) -> str:
    """« 2026-10-01 » → « 1er octobre 2026 »."""
    a, m, j = map(int, iso.split("-"))
    return f'{"1er" if j == 1 else j} {MOIS[m - 1]} {a}'


def verifier_actualites(actus: dict) -> None:
    """Arrête la génération si une nouvelle est mal datée, mal rangée, ou sans source (« Sur le site » parle de nos pages)."""
    dates = [n["date"] for n in actus["nouvelles"]]
    if dates != sorted(dates, reverse=True) or max(dates) > datetime.date.today().isoformat():
        sys.exit("actualites.json : les nouvelles vont de la plus récente à la plus ancienne, sans date future")
    for n in actus["nouvelles"] + actus["a_venir"]:
        if not n["sources"] and n.get("type") != "Sur le site":
            sys.exit(f'actualites.json : source manquante pour « {n["titre"]} »')


def sources(n: dict) -> str:
    liens = ", ".join(f'<a href="{e(u)}">{e(s)}</a>' for s, u in n["sources"])
    return f'<p class="source">Source : {liens}</p>' if liens else ""


def page_actualites(actus: dict) -> str:
    """Nouvelles de assets/actualites.json, rangées par mois ; ce qui arrive est en tête."""
    venir = "".join(f'<li><h3>{e(n["titre"])}</h3><p class="quand">{e(n["quand"])}</p><p>{inline(n["texte"])}</p>{sources(n)}</li>' for n in actus["a_venir"])
    corps = ""
    for mois in dict.fromkeys(n["date"][:7] for n in actus["nouvelles"]):
        a, m = mois.split("-")
        corps += f'<h2>{MOIS[int(m) - 1].capitalize()} {a}</h2>\n<ul class="nouvelles">' + "".join(
            f'<li><h3>{e(n["titre"])}</h3><p class="quand"><time datetime="{n["date"]}">{jour(n["date"])}</time> · {e(n["type"])}</p><p>{inline(n["texte"])}</p>{sources(n)}</li>'
            for n in actus["nouvelles"] if n["date"].startswith(mois)) + "</ul>\n"
    return f"""<h1>Actualités</h1>
<p class="sous">Les sorties, les annonces et les événements du jeu, avec leur source. Dernière vérification : {jour(actus["verifie"])}.</p>
<h2>À venir</h2>
<ul class="nouvelles venir">{venir}</ul>
{corps}<p>Une nouvelle manque, ou un tournoi se prépare près de chez toi ? <a href="mentions.html#ecrire-et-proposer-du-contenu">Écris-nous</a>.</p>"""


def page_accueil(maj: str, meta: dict, poneys: dict, videos: str, actus: dict) -> str:
    six = [s for s, _, _ in ESSAIS]
    tuiles = "".join(tuile_deck(s, poneys[s]["nom"], STYLES[s]["phrase"] + ".") for s in six)
    eventail = "".join(f'<span style="--i:{i};{couleurs(s)[8:]}>{dessin(s)}</span>' for i, s in enumerate(six))
    chemins = "".join(f'<div style="--c:{c}"><h3>{e(t)}</h3><ul>{"".join(f"""<li><a href="{f}.html">{e(n)}</a><span>{e(x)}</span></li>""" for f, n, x in l)}</ul></div>' for t, c, l in CHEMINS)
    prochaine = actus["a_venir"][0]
    lien = lambda n: f'<h3><a href="actualites.html#{identifiant(n["titre"])}">{e(n["titre"])}</a></h3>'
    recentes = f'<li><p class="quand">À venir : {e(prochaine["quand"])}</p>{lien(prochaine)}</li>' + "".join(f'<li><p class="quand"><time datetime="{n["date"]}">{jour(n["date"])}</time></p>{lien(n)}</li>' for n in actus["nouvelles"][:2])
    return f"""<section class="heros"><div class="mots"><h1>My Little Pony TCG <span class="suite">le guide en français</span></h1>
<p class="sous">Le jeu de cartes Mon Petit Poney de Kayou&nbsp;: règles, decks, méta et cartes traduites.</p>
<p class="boutons"><a class="bouton" href="debuter.html">Apprendre à jouer</a> <a class="bouton clair" href="quiz.html">Quel poney es-tu ?</a></p></div>
{(ASSETS / "scene-accueil.html").read_text(encoding="utf-8")}</section>
<section class="apres-heros"><div><h2>Jamais joué ?</h2><div class="debut"><video controls preload="none" playsinline poster="{videos}mini-tcg.jpg" src="{videos}mini-tcg.mp4" aria-label="Le My Little Pony TCG en 25 secondes, avec musique et textes affichés"></video>
<div><ol><li><span>Raconte une <strong>histoire en 4 étapes</strong> : le premier à l'étape IV gagne.</span></li>
<li><span>Pour avancer, il faut un personnage <strong>sans adversaire en face</strong>, dans l'un des 3 couloirs.</span></li>
<li><span>Face à face, celui qui a le plus d'<strong>Inspiration</strong> reste. L'autre part.</span></li></ol>
<p class="boutons"><a class="bouton" href="premiere-partie.html">Apprendre en jouant</a> <a class="bouton clair" href="debuter.html">Débuter, pas à pas</a></p></div></div></div></section>
<section><h2>Choisis ton deck</h2><p>Six poneys, six façons de jouer. Chaque guide explique comment gagner avec, et comment le battre.</p>
<ul class="tuiles serrees">{tuiles}</ul></section>
<section><h2>Joue tout de suite</h2><div class="jeux">
<div class="jeu quiz"><h2>Quel poney es-tu ?</h2><p>Six questions, et le deck qui te ressemble.</p><a class="bouton clair" href="quiz.html">Faire le quiz</a><div class="eventail" aria-hidden="true">{eventail}</div></div>
<div class="jeu defi"><h2>Le défi du jour</h2><p>Trois Contacts à résoudre contre un adversaire parfait. Le même pour tout le monde.</p><a class="bouton clair" href="defi.html">Relever le défi</a></div></div></section>
<section><h2>Quoi de neuf ?</h2><ul class="recentes">{recentes}</ul><p><a href="actualites.html">Toutes les actualités</a></p></section>
<section><h2>Qui domine en ce moment ?</h2><p>Decks de tournoi et de communauté relevés par <a href="https://dreamtcg.vercel.app/meta/">DreamTCG</a>, surtout en Thaïlande. En France, la situation est différente : <a href="meta.html">lis la page Méta</a>.</p>
{tours(meta, poneys)}</section>
<section><h2>Tout le site</h2><div class="chemins">{chemins}</div></section>
<section><h2>Sans réseau, en boutique</h2>
<p>Après une première visite, les règles, les guides et les outils s'ouvrent aussi sans réseau. Seuls les visuels des cartes et les vidéos en ont besoin.</p>
<p>Pour l'avoir comme une appli : sur Android, menu ⋮ puis « Ajouter à l'écran d'accueil » ; sur iPhone, bouton Partager puis « Sur l'écran d'accueil ». <button type="button" class="installer" hidden>Installer Poney TCG</button></p>
</section>"""


def page_404() -> str:
    """Affichée par GitHub Pages pour toute adresse inconnue."""
    return f"""<div class="marque-404">{MARQUE}</div><h1>Cette page a filé au galop</h1>
<p class="sous">L'adresse n'existe pas, ou elle a changé.</p>
<p class="boutons"><a class="bouton" href="index.html">Aller à l'accueil</a> <a class="bouton clair" href="cartes.html">Chercher une carte</a></p>
<p>Tu cherchais peut-être <a href="regles.html">les règles</a>, <a href="strategie.html">les guides de deck</a> ou <a href="collection.html">ta collection</a>.</p>"""


def page_redirection(cible: str) -> str:
    """Ancienne adresse d'une page fusionnée. GitHub Pages ne sait pas rediriger : le navigateur le fait, et Google suit la page de référence."""
    page_cible = SITE + cible.split("#")[0]
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page déplacée – {NOM_SITE}</title><link rel="canonical" href="{page_cible}"><meta http-equiv="refresh" content="0; url={cible}"></head>
<body><p>Cette page a déménagé : <a href="{cible}">continuer</a>.</p></body></html>
"""


def charger_coin():
    """Module prive/coin.py (pages personnelles), ou None s'il n'existe pas."""
    fichier = PRIVE / "coin.py"
    if not fichier.exists():
        return None
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("coin", fichier)
    module = importlib.util.module_from_spec(spec)
    module.S = sys.modules[__name__]                             # le module réutilise les fonctions de site.py
    spec.loader.exec_module(module)
    return module


# Ce qui ne doit jamais apparaître sur le site public
INTERDITS = re.compile(r"alexandre|\bmes (deux |2 )?(decks|échanges|guides)\b|\bj'échange\b|je cherche :|wanted-|trade(-communes)?\.json|prive/", re.I)


def verifier_public(pages: dict, coin) -> None:
    """Arrête la génération, avant toute écriture, si une donnée privée ou un lien vers une page absente se glisse dans docs/."""
    fuites = []
    prives = {f"{x}.html" for x in coin.PAGES} if coin else set()
    for f, contenu in pages.items():
        if isinstance(contenu, bytes):
            continue
        texte = html.unescape(contenu)
        fuites += [f"{f} : « {texte[max(0, m.start() - 30):m.end() + 30]!r} »" for m in INTERDITS.finditer(texte)]
        if f.endswith(".html"):
            fuites += [f"{f} : lien Markdown non converti « {m} »" for m in re.findall(r"\]\([^)\s]{1,60}\)?", re.sub(r"<script.*?</script>", "", texte, flags=re.S))]
            liens = set(re.findall(r'href="([\w-]+\.html)', contenu))
            fuites += [f"{f} : lien vers {x}, absente du site public" for x in sorted(liens - set(pages))]
    fuites += [f"{f} : page privée dans la liste publique" for f in sorted(prives & set(pages))]
    if DOCS.exists():
        fuites += [f"docs/{x.name} : page qui n'est plus générée, à retirer" for x in sorted(DOCS.glob("*.html")) if x.name not in pages]
    if fuites:
        sys.exit("ARRÊT, rien n'a été écrit. Site public à corriger :\n  " + "\n  ".join(fuites))


def construire(d: dict, images: dict, maj: str, coin=None) -> dict:
    """{fichier: contenu} du site public, ou du site privé (public + pages personnelles) si `coin` est donné."""
    global COIN
    COIN = coin
    poneys, extensions, cartes_1 = d["poneys"], d["extensions"], d["cartes_1"]
    pages = {"index.html": page("Accueil", "index.html", page_accueil(maj, d["meta"], poneys, "../../docs/" if coin else "", d["actualites"]), maj)}
    references = [(f"chapitre1-{s}", f'{x["main_character"]["nom"]}, chapitre 1', x) for s, x in zip(CHAPITRE_1, d["chapitre_1"])]
    # Les vidéos ne sont pas copiées dans le site privé, qui lit celles de docs/
    mini = [{**m, "fichier": ("../../docs/" if coin else "") + m["fichier"]} for m in d["mini"]]
    for f, titre, corps in [("strategie.html", "Les guides de deck", page_strategie(poneys)),
                            ("cartes.html", "Les cartes en français", page_cartes(cartes_1)), ("mentions.html", "Mentions légales", page_mentions()), ("a-propos.html", "À propos", page_a_propos()), ("actualites.html", "Actualités", page_actualites(d["actualites"])),
                            ("videos.html", "Vidéos et ressources", page_videos(d["videos"], poneys, mini)),
                            *((f"{s}.html", n, page_outil(s, n, donnees_analyse(cartes_1, d["stories"], poneys, references, extensions) if s == "analyse" else
                                                                      donnees_collection(cartes_1, d["stories"], d["starters"]) if s == "collection" else None)) for s, n in OUTILS),
                            ("essai.html", "Main d'essai", page_essai(d["essais"] + (d["essais_coin"] if coin else []), images)),
                            ("aide-de-jeu.html", "Aide de jeu", page_aide())]:
        pages[f] = page(titre, f, corps, maj)
    for slug, v in poneys.items():
        pages[f"poney-{slug}.html"] = page(f'Deck {v["nom"]}', f"poney-{slug}.html", page_poney(slug, v, images, extensions, poneys), maj,
                                           f'Deck {v["nom"]} au My Little Pony TCG : main de départ, déroulé, erreurs, comment le battre, liste de tournoi'
                                           + (" et version chapitre 1." if slug in CHAPITRE_1 else "."), f'Deck {v["nom"]} : guide et decklist – My Little Pony TCG')
    blocs = {**blocs_meta(d["meta"], poneys), **blocs_cartes({c["num"]: c for c in cartes_1}, d["starters"], d["stories"], poneys, images),
             "apprendre": video_apprendre(), "retraits": pistes(next(g for g in extensions if not g.get("deck")), images)}

    def remplir(m):                                              # une ligne « {{nom}} » dans une fiche = un schéma ou un tableau calculé
        return blocs[m.group(1)] if m.group(1) in blocs else sys.exit(f"Bloc inconnu : {m.group(0)}")
    for slug, f, titre in PAGES_MD:
        md = (FICHES / f).read_text(encoding="utf-8")
        liens = [(identifiant(t), t) for t in re.findall(r"^## (.*)", md, re.M)] if slug in SOMMAIRES else []
        corps = f"<h1>{e(titre)}</h1>\n" + (sommaire(liens) if liens else "") + re.sub(r"<p>\{\{([\w-]+)\}\}</p>", remplir, markdown(md))
        pages[f"{slug}.html"] = page(titre, f"{slug}.html", corps, maj)
    pages |= {f: page_redirection(cible) for f, cible in REDIRECTIONS.items()}
    if coin:
        for slug, (titre, corps) in coin.pages(images).items():
            pages[f"{slug}.html"] = page(titre, f"{slug}.html", corps, maj, "Page personnelle, jamais publiée.")
        for slug, titre in BROUILLONS:
            pages[f"{slug}.html"] = page(titre, f"{slug}.html", page_outil(slug, titre), maj, "Brouillon, pas encore publié.")
            pages[f"outil-{slug}.js"] = js_outil(slug)
    for slug, titre in DISCRETES:
        corps = page_outil(slug, titre).replace("<noscript>", AVIS_ESSAI + "<noscript>", 1).replace("<h2>Bon à savoir</h2>", QUESTIONS_ESSAI + "<h2>Bon à savoir</h2>", 1)
        pages[f"{slug}.html"] = page(titre, f"{slug}.html", corps, maj, "Une partie guidée pour apprendre à jouer, en version d'essai.")
        pages[f"outil-{slug}.js"] = js_outil(slug)
    discrets = {f for s, _ in DISCRETES for f in (f"{s}.html", f"outil-{s}.js")}
    pages |= {"style.css": CSS, "site.js": JS, "visuels.js": VISUELS, "essai.js": (ASSETS / "essai.js").read_text(encoding="utf-8")}
    pages |= {f"outil-{s}.js": js_outil(s) for s, _ in OUTILS}
    pages |= {f: (ASSETS / f).read_bytes() for f in (*ICONES, "manjari-gras.woff2", "ciel.svg")}
    pages["recherche.js"] = index_recherche({f: c for f, c in pages.items() if f not in discrets}, cartes_1)
    version = empreinte(pages["recherche.js"])
    pages = {f: typographie(c.replace("__RECHERCHE__", version)) if f.endswith(".html") else c for f, c in pages.items()}
    if not coin:
        d["dates"] = dater(pages, d["dates"])
    fr = lambda f: "/".join(reversed(d["dates"][f]["date"].split("-"))) if not coin and f in d["dates"] else maj
    iso = lambda f: d["dates"][f]["date"] if f in d["dates"] else ""
    pages = {f: c.replace("__DATE_FR__", fr(f)).replace("__DATE_ISO__", iso(f)) if f.endswith(".html") else c for f, c in pages.items()}
    if not coin:
        pages["manifest.webmanifest"] = json.dumps(MANIFESTE, ensure_ascii=False, indent=1) + "\n"
        # La liste des fichiers gardés hors ligne, avec leur empreinte (tout sauf les vidéos et le plan du site)
        octets = lambda c: c if isinstance(c, bytes) else c.encode()
        gardes = {f: hashlib.sha256(octets(c)).hexdigest()[:8] for f, c in pages.items() if f not in discrets}
        modele = (ASSETS / "sw.js").read_text(encoding="utf-8")
        liste = json.dumps(gardes, separators=(",", ":"))
        pages["sitemap.xml"] = plan_du_site([f for f in pages if f not in REDIRECTIONS and f not in discrets], d["dates"])
        pages["robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n"
        pages["404.html"] = page("Page introuvable", "404.html", page_404(), maj, "Cette page n'existe pas ou a changé d'adresse.", f"Page introuvable – {NOM_SITE}").replace("__RECHERCHE__", version).replace("__DATE_FR__", maj).replace("__DATE_ISO__", datetime.date.today().isoformat())
        pages["sw.js"] = modele.replace("__FICHIERS__", liste).replace("__VERSION__", empreinte(modele + liste))
        pages["CNAME"] = urllib.parse.urlparse(SITE).hostname + "\n"
        pages[".nojekyll"] = ""                                   # GitHub Pages sert les fichiers tels quels
    COIN = None
    return pages


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    lire = lambda f: json.loads((ASSETS / f).read_text(encoding="utf-8"))
    coin = charger_coin()
    d = {"poneys": lire("listes-tournoi.json"), "cartes_1": lire("cartes-chapitre1.json"), "chapitre_1": [deck_chapitre_1(s) for s in CHAPITRE_1],
         "essais": [(cle, nom, deck_json(f)) for cle, nom, f in ESSAIS], "essais_coin": coin.essais() if coin else [],
         "mini": lire("mini-videos.json") if (ASSETS / "mini-videos.json").exists() else [],
         **{x: lire(f"{x}.json") for x in ("extensions", "starters", "stories", "meta", "videos", "actualites")}}
    verifier_actualites(d["actualites"])
    d["dates"] = lire("dates-pages.json") if (ASSETS / "dates-pages.json").exists() else {}
    images = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    decks, listes = coin.sources() if coin else ([], [])
    manquants = sorted(i for i in ids_utilises(decks + d["chapitre_1"], listes + d["extensions"] + d["stories"] + [{"cartes": d["cartes_1"]}] + list(d["poneys"].values())
                                               + [{"cartes": cartes_deck(x)} for x in [*decks, *(x for _, _, x in d["essais"] + d["essais_coin"])]]) if str(i) not in images)
    for i in manquants:
        print(f"adresse d'image à lire : https://ponyrec.net/cards/{i}")
    if not a.dry_run:
        with ThreadPoolExecutor(6) as pool:                      # quelques fiches à la fois, pour ne pas charger PonyRec
            images.update(zip(map(str, manquants), pool.map(url_image, manquants)))

    global NUMEROS, VISUELS
    NUMEROS, VISUELS = preparer_visuels(d, images)
    maj = datetime.date.today().strftime("%d/%m/%Y")
    public = construire(d, images, maj)
    verifier_public(public, coin)
    sites = [(DOCS, public)] + ([(PRIVE / "site", construire(d, images, maj, coin))] if coin else [])
    for dossier, pages in sites:
        print(f"écriture dans {dossier.relative_to(RACINE)}/ : {', '.join(pages)}")
    if a.dry_run:
        print("(simulation : contrôle du site public passé, rien n'a été demandé à PonyRec ni écrit)")
        return
    if manquants:
        CACHE.write_text(json.dumps(dict(sorted(images.items(), key=lambda x: int(x[0]))), indent=1) + "\n", encoding="utf-8")
    (ASSETS / "dates-pages.json").write_text(json.dumps(d["dates"], indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for dossier, pages in sites:
        dossier.mkdir(parents=True, exist_ok=True)
        for f, contenu in pages.items():
            (dossier / f).write_bytes(contenu if isinstance(contenu, bytes) else contenu.encode())
        print(f"ok : {dossier}/index.html")


if __name__ == "__main__":
    main()
