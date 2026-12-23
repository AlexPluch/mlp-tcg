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
UA = {"User-Agent": "Mozilla/5.0 (mlp-tcg site.py)"}

# Decks de la page « Main d'essai » : (clé, libellé, fichier[#clé dans le fichier])
ESSAIS = [(s, f"{nom} (chapitre 1)", f"decks-chapitre1.json#{s}") for s, nom in
          (("twilight-sparkle", "Twilight Sparkle"), ("rainbow-dash", "Rainbow Dash"), ("fluttershy", "Fluttershy"),
           ("applejack", "Applejack"), ("rarity", "Rarity"), ("pinkie-pie", "Pinkie Pie"))]
# Guides qui ont une version chapitre 1 (assets/decks-chapitre1.json)
CHAPITRE_1 = ["rainbow-dash", "applejack", "fluttershy", "rarity", "twilight-sparkle", "pinkie-pie"]
# Outils interactifs : assets/outil-<slug>.html (texte) et .js, sans donnée envoyée nulle part
OUTILS = [("tournoi", "Organisateur de tournoi"), ("analyse", "Analyseur de deck"), ("partie", "Compagnon de partie"), ("defi", "Le défi du Contact")]
PAGES_MD = [("debuter", "debuter.md", "Débuter"), ("faq", "faq.md", "Questions fréquentes"),
            ("regles", "regles.md", "Règles"), ("lexique", "lexique.md", "Lexique anglais-français"),
            ("meta", "meta.md", "La méta du My Little Pony TCG"), ("competition", "competition.md", "Guide de la compétition"),
            ("starters", "starters.md", "Les 6 starters comparés"), ("acheter", "acheter.md", "Acheter en France"),
            ("raretes", "raretes.md", "Les raretés"), ("stories-scenes", "stories-scenes.md", "Histoires et Scènes"),
            ("extensions", "extensions.md", "Extensions et calendrier"),
            ("ressources", "ressources.md", "Ressources"), ("ecole", "ecole.md", "École de stratégie")]
# pages longues : sommaire des sections « ## » (toutes les pages Markdown, sauf la plus courte)
SOMMAIRES = {s for s, _, _ in PAGES_MD} - {"debuter"}
NOM_SITE = "MLP TCG"
# Menu : (page d'entrée, nom, pages de la 2e ligne). La page d'entrée est aussi la première du sous-menu.
MENU = [("index.html", "Accueil", []),
        ("debuter.html", "Apprendre", [("debuter.html", "Débuter"), ("aide-de-jeu.html", "Aide de jeu"), ("regles.html", "Règles"),
                                       ("faq.html", "FAQ"), ("lexique.html", "Lexique"), ("ressources.html", "Ressources")]),
        ("meta.html", "Decks et méta", [("meta.html", "Méta"), ("strategie.html", "Guides de deck"), ("ecole.html", "École"), ("essai.html", "Main d'essai"), ("analyse.html", "Analyseur")]),
        ("competition.html", "Compétition", [("competition.html", "Guide"), ("videos.html", "Vidéos"), ("tournoi.html", "Organiser"), ("partie.html", "Compagnon"), ("defi.html", "Défi du jour")]),
        ("cartes.html", "Cartes", [("cartes.html", "Cartes en français"), ("stories-scenes.html", "Histoires et Scènes"), ("raretes.html", "Raretés"),
                                   ("extensions.html", "Extensions")]),
        ("starters.html", "Acheter", [("starters.html", "Les 6 starters"), ("acheter.html", "Acheter en France")])]

# Adresse du site : ligne à changer si un nom de domaine est choisi (le domaine se déclare aussi dans GitHub Pages)
SITE = "https://alexpluch.github.io/mlp-tcg/"
# <title> des pages, écrit pour la recherche Google (60 caractères environ) ; à défaut : « titre – My Little Pony TCG »
TITRES = {
    "index.html": "My Little Pony TCG : le guide complet en français",
    "debuter.html": "Débuter au My Little Pony TCG : première partie pas à pas",
    "aide-de-jeu.html": "Règles du My Little Pony TCG en 2 pages à imprimer",
    "regles.html": "Règles du My Little Pony TCG en français",
    "faq.html": "FAQ des règles du My Little Pony TCG",
    "lexique.html": "Lexique du My Little Pony TCG : mots-clés en français",
    "meta.html": "Méta My Little Pony TCG : meilleurs decks en France",
    "strategie.html": "Decks My Little Pony TCG : les 7 guides et decklists",
    "ecole.html": "Stratégie My Little Pony TCG : 6 leçons avec exercices",
    "essai.html": "Main de départ My Little Pony TCG : simulateur",
    "competition.html": "Tournoi My Little Pony TCG : guide de la compétition",
    "videos.html": "Vidéos My Little Pony TCG : finales et parties de tournoi",
    "tournoi.html": "Organiser un tournoi My Little Pony TCG : outil gratuit",
    "analyse.html": "Analyseur de deck My Little Pony TCG en français",
    "partie.html": "Compteur de partie My Little Pony TCG et carnet",
    "defi.html": "Défi du jour My Little Pony TCG : les Inspo Boost",
    "cartes.html": "Cartes My Little Pony TCG en français : liste chapitre 1",
    "stories-scenes.html": "Histoires et Scènes du My Little Pony TCG",
    "raretes.html": "Raretés My Little Pony TCG : codes et chances en booster",
    "extensions.html": "Extensions My Little Pony TCG : liste et dates de sortie",
    "starters.html": "Quel starter My Little Pony TCG choisir ? Les 6 comparés",
    "acheter.html": "Acheter le My Little Pony TCG en France : prix et pièges",
    "ressources.html": "Ressources My Little Pony TCG : vidéos, outils, guides",
}
# Description des pages : résultat Google et aperçu quand on colle un lien dans Discord (balises og:)
DESCRIPTIONS = {
    "index.html": "Règles, decks, méta, cartes traduites et conseils d'achat : tout le My Little Pony TCG de Kayou expliqué en français, gratuitement.",
    "debuter.html": "Jamais joué au My Little Pony TCG ? Le jeu en 3 phrases, ta première partie pas à pas et quel deck prendre.",
    "aide-de-jeu.html": "Les règles du My Little Pony TCG en 2 pages A4 avec des schémas, à imprimer ou à lire sur téléphone.",
    "regles.html": "Les règles détaillées du My Little Pony TCG en français, avec les numéros du règlement officiel v1.3.0.",
    "faq.html": "Contact, Plans, Inspo Boost, mulligan : les questions qu'on se pose en jouant, vérifiées dans le règlement officiel.",
    "lexique.html": "Appear, Farewell, Pre-plan, Intervene, Inspo Boost : tous les mots des cartes My Little Pony TCG traduits et expliqués.",
    "meta.html": "Les meilleurs decks du My Little Pony TCG : estimation pour la France avec le chapitre 1, et chiffres réels avec les 4 extensions.",
    "strategie.html": "Rainbow Dash, Applejack, Twilight, Fluttershy, Rarity, Pinkie Pie et Presents : comment jouer et battre chaque deck.",
    "ecole.html": "Six leçons courtes avec exercices : couloirs, Promote ou Intervene, Inspo Boost, mulligan, construction de deck.",
    "essai.html": "Tire 5 cartes, garde-les ou fais un mulligan, et vois si ta main de départ est jouable. 6 decks au choix.",
    "competition.html": "Jouer en tournoi au My Little Pony TCG : scène actuelle, règles proposées, préparation et 10 cas d'arbitrage avec le numéro de la règle.",
    "videos.html": "Les finales et parties de tournoi du My Little Pony TCG, présentées en français, triées par deck et avec les moments à voir.",
    "tournoi.html": "Rondes suisses, chrono, classement et top 8 pour ton tournoi My Little Pony TCG. Gratuit, en français, sans compte.",
    "analyse.html": "Colle ta liste : légalité, courbe, chances exactes, comparaison avec les decks de tournoi et feuille de deck à imprimer.",
    "partie.html": "Suis les étapes, les Plans et les tours sur ton téléphone, et garde tes statistiques de victoires par deck.",
    "defi.html": "Chaque jour, trois Contacts à résoudre contre un adversaire parfait. Entraîne-toi à dépenser tes Inspo Boost au bon moment.",
    "cartes.html": "Les 257 personnages, Événements et Objets des starters et de Fantasy Wonderland, avec leur effet en français. Filtres par coût, type, poney et rareté.",
    "stories-scenes.html": "Les 12 histoires et les 12 Scènes du premier chapitre, leurs effets en français, et laquelle choisir pour ton deck.",
    "raretes.html": "C, U, SPR, ER, SR, GR, CR, RR et Shining : ce que veut dire chaque code, et les chances de les trouver en booster.",
    "extensions.html": "Fantasy Wonderland, Discord, Nightmare Night, Hearth's Warming Eve, The Coronation : dates, nouveautés et cartes à connaître.",
    "starters.html": "Twilight, Rainbow Dash, Fluttershy, Applejack, Pinkie Pie ou Rarity : contenu exact, chiffres et style de chaque starter.",
    "acheter.html": "Où acheter le My Little Pony TCG en France, à quel prix, et comment ne pas le confondre avec les cartes de collection Kayou.",
    "ressources.html": "Vidéos, guides, outils, simulateurs et decklists de tournoi pour le My Little Pony TCG.",
    "mentions.html": "Qui fait ce site, qui l'héberge, et ce qui se passe avec tes données.",
}

RARETES = {
    "Common": "#9e9e9e", "Uncommon": "#4caf50", "Silver Rare": "#78909c",
    "Sapphire Rare": "#1e88e5", "Emerald Rare": "#00897b", "Gold Rare": "#f9a825",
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
    t = re.sub(r"\[([^\]]+)\]\(((?:https?://|[\w-]+\.html)[^)\s]*)\)", r'<a href="\2">\1</a>', t)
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
                    tag = "ol" if ordonnee and not pile else "ul"
                    pile.append(tag)
                    html_liste.append(f"<{tag}>")
                while len(pile) > niv + 1:
                    html_liste.append(f"</{pile.pop()}>")
                html_liste.append(f"<li>{inline(texte)}</li>")
                i += 1
            html_liste += [f"</{t}>" for t in reversed(pile)]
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
    return f'<button type="button" class="copier" data-texte="{e(texte)}" hidden>📋 Copier la liste</button>'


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
    """Données structurées : le site sur l'accueil, le fil d'Ariane et l'article ailleurs."""
    if fichier == "index.html":
        objets = [{"@type": "WebSite", "name": NOM_SITE, "alternateName": "My Little Pony TCG en français", "url": SITE, "inLanguage": "fr"}]
    else:
        fil = [("Accueil", ""), *([rubrique] if rubrique and rubrique[1] != fichier else []), (titre, fichier)]
        objets = [{"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": SITE + f} for i, (n, f) in enumerate(fil, 1)]},
                  {"@type": "Article", "headline": titre, "description": description, "inLanguage": "fr", "mainEntityOfPage": SITE + fichier,
                   "author": {"@type": "Organization", "name": NOM_SITE, "url": SITE}, "isPartOf": {"@type": "WebSite", "name": NOM_SITE, "url": SITE}}]
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objets}, ensure_ascii=False).replace("</", "<\\/") + "</script>"


ICONE = "data:image/svg+xml," + urllib.parse.quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><text y="26" font-size="26">🦄</text></svg>')


ICONES = ["icone-192.png", "icone-512.png"]                      # l'emoji licorne de la police libre Noto, pas un visuel du jeu
MANIFESTE = {"name": f"{NOM_SITE} : règles, decks et outils", "short_name": NOM_SITE, "lang": "fr", "start_url": "index.html", "scope": "./", "id": "./",
             "display": "standalone", "background_color": "#2b1f3d", "theme_color": "#1e1530",
             "icons": [{"src": f, "sizes": f"{t}x{t}", "type": "image/png", "purpose": u} for f, t in zip(ICONES, (192, 512)) for u in ("any", "maskable")],
             "shortcuts": [{"name": n, "url": f} for f, n in (("partie.html", "Compagnon de partie"), ("tournoi.html", "Organiser un tournoi"), ("defi.html", "Défi du jour"))]}

# Le navigateur récupère une page du site dès qu'on survole ou touche son lien (Chrome, Edge ; ignoré ailleurs)
PRECHARGE = json.dumps({"prefetch": [{"where": {"href_matches": "/*.html*"}, "eagerness": "moderate"}]})


def page(titre: str, actif: str, corps: str, maj: str, description: str = "", titre_google: str = "") -> str:
    # Un guide de deck (poney-*) se range sous « Guides de deck » ; les mentions légales ne sont dans aucun menu
    corps = lier_cartes(corps)
    menus = MENU + ([COIN.MENU] if COIN else [])
    onglet = "strategie.html" if actif.startswith("poney-") else actif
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
    reference = '<meta name="robots" content="noindex">' if COIN else f'<link rel="canonical" href="{adresse}">\n<link rel="manifest" href="manifest.webmanifest">'
    marque = f"{NOM_SITE} 🔒 privé" if COIN else NOM_SITE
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
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{adresse}">
<meta name="theme-color" content="#1e1530">
<link rel="apple-touch-icon" href="icone-192.png">
<link rel="icon" href="{ICONE}">
{avance}<link rel="stylesheet" href="style.css?v={empreinte(CSS)}">
<script src="site.js?v={empreinte(JS)}" data-visuels="visuels.js?v={empreinte(VISUELS)}" defer></script>
<script type="speculationrules">{PRECHARGE}</script>
{json_ld(titre, actif, description, rubrique)}
</head><body>
<header><a class="marque" href="index.html">🦄 {marque}</a><nav aria-label="Menu principal">{menu}</nav></header>
<main>
{sous_menu}{corps}
</main>
<footer>Mis à jour le {maj} · Site de fan, non officiel. My Little Pony © Hasbro ; jeu de cartes © Kayou.
Visuels affichés depuis <a href="https://ponyrec.net/">PonyRec</a>, textes vérifiés sur le
<a href="https://kayoumylittleponycardgame.miraheze.org/">wiki fan</a>. <a href="mentions.html">Mentions légales</a></footer>
</body></html>
"""


CSS = """* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, "DejaVu Sans", Arial, sans-serif; background: #2b1f3d; color: #f4eefa; line-height: 1.5; }
header { background: #1e1530; padding: 12px 20px; display: flex; flex-wrap: wrap; gap: 8px 24px; align-items: center; position: sticky; top: 0; z-index: 2; }
.marque { font-weight: bold; font-size: 20px; color: #f3c4ff; text-decoration: none; }
nav { display: flex; flex-wrap: wrap; gap: 6px; }
nav a { color: #d9cbe6; text-decoration: none; padding: 4px 10px; border-radius: 14px; }
nav a:hover, nav a.actif { background: #d81b60; color: #fff; }
main { max-width: 1200px; margin: 0 auto; padding: 20px; overflow-wrap: anywhere; }
table { overflow-wrap: normal; }
h1 { color: #f3c4ff; margin: 10px 0 4px; }
h2 { color: #f3c4ff; border-bottom: 2px solid #4a3866; padding-bottom: 4px; margin-top: 36px; }
h3 { color: #ffb3d1; margin-top: 24px; }
h4, h5 { color: #e8d5ff; }
a { color: #8fd3ff; }
code { background: #1e1530; padding: 1px 5px; border-radius: 4px; font-size: 90%; }
.sous { color: #d9cbe6; margin-top: 0; }
.tableau { overflow-x: auto; }
table { border-collapse: collapse; margin: 10px 0; font-size: 15px; }
th, td { border: 1px solid #4a3866; padding: 6px 10px; text-align: left; vertical-align: top; }
th { background: #3a2a55; }
.grille { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 18px 14px; margin: 14px 0 22px; }
.visuel { position: relative; aspect-ratio: 780 / 1075; }
.paysage { grid-template-columns: repeat(auto-fill, minmax(min(240px, 100%), 1fr)); }   /* les cartes Story sont en paysage */
.paysage .visuel { aspect-ratio: 1075 / 780; }
.visuel img { background: #3a2a55; width: 100%; height: 100%; object-fit: contain; border-radius: 8px; display: block; box-shadow: 0 4px 12px #0008; }
.sans-visuel { height: 100%; border-radius: 8px; border: 2px dashed #8a6fb0; background: #3a2a55; display: flex; flex-direction: column;
               align-items: center; justify-content: center; text-align: center; padding: 8px; gap: 4px; }
.sans-visuel span { font-weight: bold; }
.sans-visuel small { color: #d9cbe6; font-size: 12px; }
.qte { position: absolute; top: -8px; right: -8px; background: #d81b60; color: #fff; font-weight: bold; font-size: 17px;
       padding: 2px 9px; border-radius: 14px; border: 3px solid #2b1f3d; }
.nom { font-weight: bold; margin-top: 6px; font-size: 15px; }
.num { font-size: 13px; color: #d9cbe6; }
.rarete { font-size: 10px; color: #fff; padding: 1px 6px; border-radius: 8px; }
.effet { font-size: 12.5px; color: #e8d5ff; margin-top: 3px; }
.cadres { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin: 20px 0; }
.cadre { background: #3a2a55; border-radius: 12px; padding: 16px; }
.cadre h3 { margin-top: 0; }
.bandeau { background: #3a2a55; border-left: 4px solid #ff4081; padding: 10px 14px; border-radius: 6px; }
main > h3 { font-size: 20px; }
main > h4 { font-size: 16px; margin: 20px 0 0; }
main > h3 + p { margin-top: 4px; max-width: 75ch; }
.exercice { border-left: 4px solid #8fd3ff; }
.exercice summary { font-size: 16px; font-weight: normal; color: #f4eefa; }
.exercice summary::before { content: "À toi : "; font-weight: bold; color: #8fd3ff; }
.exercice p { margin-bottom: 0; }
.main-essai { list-style: none; padding: 0; }
.main-essai .visuel { display: block; }
.reglages { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 16px 0; }
select { font: inherit; color: #f4eefa; background: #3a2a55; border: 1px solid #8a6fb0; border-radius: 8px; padding: 8px 10px; }
button:disabled { background: #4a3866; color: #b9a9cc; cursor: default; }
.avis-essai { min-height: 1.5em; font-weight: bold; color: #8fd3ff; }
.feuille.antiseche h3 { border-bottom: 1px solid #8e1450; }
.feuille.antiseche .colonnes { display: block; columns: 2; column-gap: 24px; }
.feuille.antiseche section { break-inside: avoid; margin-bottom: 14px; }
.rangs { display: grid; gap: 10px; border: 2px dashed #8a6fb0; border-radius: 12px; padding: 14px; margin: 16px 0; }
.rangs > p { margin: 0; color: #d9cbe6; }
.rang { display: grid; grid-template-columns: 170px 1fr; gap: 14px; background: #33244b; border-radius: 10px; padding: 12px 14px; align-items: center; }
.rang > div > strong { display: block; font-size: 18px; color: #f3c4ff; }
.rang ul { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; }
.rang li { background: #4a3866; border-radius: 8px; padding: 8px 12px; font-size: 14px; }
.rang li a { font-weight: bold; font-size: 16px; display: block; }
.barres { margin: 16px 0; padding: 0; max-width: 720px; }
.barres figcaption, .chaleur caption { font-weight: bold; text-align: left; margin-bottom: 8px; }
.barre { display: grid; grid-template-columns: 140px 1fr 130px; gap: 10px; align-items: center; padding: 4px 0; }
.barre:hover { background: #33244b; }
.barre > span:nth-child(2) { border-left: 1px solid #8a6fb0; }
.barre i { display: block; height: 20px; background: #e0559b; border-radius: 0 4px 4px 0; }
.chaleur td { text-align: center; min-width: 110px; font-variant-numeric: tabular-nums; color: #fff; }
.chaleur th small { display: block; font-weight: normal; color: #d9cbe6; }
.recherche { display: flex; flex-wrap: wrap; gap: 12px; align-items: end; margin: 16px 0 8px; }
.recherche label { display: grid; gap: 4px; font-size: 14px; color: #d9cbe6; } .recherche label > * { font-size: 16px; min-height: 42px; } .recherche label:first-child { flex: 1 1 260px; } .recherche label > input[type=search] { width: 100%; max-width: none; font-size: 16px; }
.compte { font-weight: bold; margin: 0 0 12px; }
@media (max-width: 700px) { .recherche { display: grid; grid-template-columns: 1fr 1fr; } .recherche label { min-width: 0; } .recherche label:first-child, .recherche .effacer { grid-column: 1 / -1; } .recherche select { width: 100%; } }
.panneau { background: #33244b; border-radius: 10px; padding: 14px 16px; margin: 14px 0; min-width: 0; }
.panneau > h2 { margin-top: 0; }
input:not([type=search]), textarea, select { font: inherit; color: #f4eefa; background: #3a2a55; border: 1px solid #8a6fb0; border-radius: 8px; padding: 7px 10px; max-width: 100%; }
textarea { width: 100%; box-sizing: border-box; font-family: ui-monospace, monospace; font-size: 14px; }
button.discret { background: #4a3866; } button.discret:hover { background: #5c477d; }
button:disabled { opacity: .45; cursor: not-allowed; }
.joueurs { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 8px; }
.joueurs li { display: flex; justify-content: space-between; align-items: center; gap: 8px; background: #3a2a55; border-radius: 8px; padding: 6px 10px; }
.joueurs span { overflow-wrap: anywhere; } .joueurs button { padding: 4px 10px; font-size: 14px; }
.match { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 8px 0; } .num-table { min-width: 72px; color: #d9cbe6; }
.match button { background: #4a3866; } .match button[aria-pressed=true] { background: #c2185b; font-weight: bold; } .match button:disabled { opacity: .8; }
.chrono { font-size: 42px; font-weight: bold; font-variant-numeric: tabular-nums; margin: 8px 0; } .chrono:empty { display: none; } .chrono.fini { color: #ff9a9a; font-size: 26px; }
.classement { overflow-x: auto; }
.camps { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.camp { border: 2px solid transparent; } .camp.actif { border-color: #ff4081; }
.tour { font-size: 20px; font-weight: bold; } .avis-partie { min-height: 1.6em; color: #ffd98a; }
.piste { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
.piste button { width: 100%; min-height: 52px; padding: 6px 2px; background: #4a3866; font-weight: bold; }
.couloirs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.couloir { background: #33244b; border: 2px solid transparent; border-radius: 12px; padding: 10px; text-align: center; } .couloir.actif { border-color: #ff4081; } .couloir h3 { margin: 0 0 8px; }
.force { border-radius: 10px; padding: 8px; margin: 6px 0; } .force strong { display: block; font-size: 34px; line-height: 1.1; } .force small { display: block; }
.force.lui { background: #1f4468; } .force.moi { background: #7d1d4b; }
.scenes-defi { white-space: pre-wrap; } .etat-defi { font-weight: bold; }
.verdict { list-style: none; padding: 0; }
.fiche-deck { display: none; } .champ { border-bottom: 1px solid #888; padding-bottom: 6px; } .fiche-deck .listes { columns: 2; } .fiche-deck li { break-inside: avoid; }
.filtres { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0; } .filtres button { background: #4a3866; padding: 6px 12px; } .filtres button[aria-pressed=true] { background: #c2185b; }
.videos { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr)); gap: 18px; }
.video { background: #33244b; border-radius: 12px; overflow: hidden; scroll-margin-top: 80px; } .video > div:last-child { padding: 4px 16px 14px; }
.video h3 { margin: 10px 0 4px; } .video .infos { color: #d9cbe6; font-size: 14px; margin: 0; } .video ul { list-style: none; padding: 0; margin: 8px 0 0; } .video li { margin: 6px 0; }
.affiche { position: relative; aspect-ratio: 16 / 9; display: grid; place-items: center; width: 100%; border-radius: 0; padding: 0; color: #fff; font-weight: bold; font-size: 21px; text-shadow: 0 1px 4px #000; background: linear-gradient(110deg, var(--a) 0 49.6%, #fff 49.6% 50.4%, var(--b) 50.4%); }
.affiche:hover { background: linear-gradient(110deg, var(--a) 0 49.6%, #fff 49.6% 50.4%, var(--b) 50.4%); filter: brightness(1.12); }
.affiche span { background: #000a; padding: 6px 14px; border-radius: 10px; } .video iframe { display: block; width: 100%; aspect-ratio: 16 / 9; border: 0; }
.minute { background: #4a3866; padding: 2px 8px; font-size: 14px; margin-right: 6px; font-variant-numeric: tabular-nums; }
.verticales { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px; } .verticales figure { margin: 0; } .verticales video { width: 100%; aspect-ratio: 9 / 16; border-radius: 12px; background: #000; }
input[type=search] { font: inherit; color: #f4eefa; background: #3a2a55; border: 1px solid #8a6fb0; border-radius: 8px; padding: 8px 12px; width: min(100%, 320px); }
.cartes-texte { width: 100%; }
.cartes-texte td:nth-child(2), .cartes-texte td:nth-child(3) { white-space: nowrap; }
.sous-menu { border-bottom: 2px solid #4a3866; padding-bottom: 10px; margin-bottom: 16px; }
.sommaire { display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0; }
.sommaire a { background: #3a2a55; color: #f4eefa; text-decoration: none; padding: 5px 12px; border-radius: 14px; font-size: 14px; }
.sommaire a:hover { background: #d81b60; }
h2, h3, details { scroll-margin-top: 80px; }
a, button, select, summary, input { touch-action: manipulation; }   /* pas d'attente du double appui */
@media (prefers-reduced-motion: no-preference) {
  html { scroll-behavior: smooth; }
  #survol.visible { transition: opacity .12s; }
  .visuel img { transition: transform .15s; }
  @media (hover: hover) { .visuel a:hover img, a.visuel:hover img { transform: translateY(-4px); } }
}

button { font: inherit; color: #fff; background: #c2185b; border: 0; border-radius: 8px; padding: 8px 14px; cursor: pointer; }
button:hover { background: #ad1457; }
button:focus-visible, input:focus-visible, select:focus-visible, a:focus-visible, summary:focus-visible { outline: 3px solid #8fd3ff; outline-offset: 2px; }
[hidden] { display: none !important; }
details { background: #33244b; border-radius: 10px; padding: 12px 16px; margin: 14px 0; }
summary { cursor: pointer; font-weight: bold; font-size: 18px; color: #f3c4ff; }
#apercu { border: 0; border-radius: 14px; background: #1e1530; color: #f4eefa; padding: 16px; max-width: min(94vw, 720px); max-height: 94vh; text-align: center; }
#apercu::backdrop { background: #000c; }
#apercu img { display: block; max-width: 100%; max-height: 68vh; margin: 0 auto 10px; border-radius: 12px; }
#apercu p { margin: 4px 0; }
#survol { position: fixed; top: 0; left: 0; z-index: 5; width: 276px; padding: 8px; border-radius: 14px; background: #1e1530; box-shadow: 0 8px 30px #000a; pointer-events: none; visibility: hidden; opacity: 0; }
#survol.visible { visibility: visible; opacity: 1; } #survol.large { width: 376px; }
#survol img { display: block; width: 100%; aspect-ratio: 780 / 1075; object-fit: contain; border-radius: 10px; background: #3a2a55; } #survol.large img { aspect-ratio: 1075 / 780; }
#survol p { margin: 8px 4px 2px; font-size: 14px; line-height: 1.4; } #survol p:empty { display: none; }
.lien-carte { color: inherit; text-decoration: underline dotted #8fd3ff; text-underline-offset: 3px; white-space: nowrap; } .lien-carte:hover { color: #8fd3ff; }
.haut { position: fixed; right: 14px; bottom: 14px; z-index: 3; background: #4a3866; box-shadow: 0 2px 10px #0008; }
.deck { grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); }
@media (max-width: 700px) { .deck { grid-template-columns: repeat(auto-fill, minmax(92px, 1fr)); gap: 14px 10px; } .deck .effet, .deck .rarete { display: none; } .deck .nom { font-size: 13px; line-height: 1.25; } .deck .num { font-size: 11.5px; } .haut { min-width: 44px; min-height: 44px; } .haut span { display: none; } }
.commandes { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; align-items: center; margin-top: 12px; }
@media (max-width: 700px) { .camps { grid-template-columns: 1fr; } .couloirs { gap: 6px; } .couloir { padding: 6px; } .couloir h3 { font-size: 15px; } .fiche-deck .listes { columns: 1; } .rang { grid-template-columns: 1fr; } .barre { grid-template-columns: 96px 1fr 88px; font-size: 14px; } .chaleur td { min-width: 74px; } header { position: static; padding: 12px 14px; } header nav { gap: 4px 0; } header nav a { padding: 4px 9px; font-size: .94em; } h2, h3, details { scroll-margin-top: 12px; } }
.feuille { background: #fff; color: #111; border-radius: 10px; padding: 20px; margin: 20px auto; max-width: 900px; font-size: 14px; line-height: 1.4; }
.feuille h2, .feuille h3 { color: #8e1450; margin: 0 0 6px; }
.feuille h2 { border-color: #8e1450; margin-bottom: 8px; }
.feuille h2 small { color: #444; font-weight: normal; }
.feuille p { margin: 6px 0; }
.feuille ol, .feuille ul { margin: 4px 0; padding-left: 20px; }
.feuille .but { background: #fde7f1; padding: 8px 12px; border-radius: 6px; }
.feuille .notes { font-size: 12px; color: #444; }
.feuille section { min-width: 0; }
.feuille table { font-size: inherit; width: 100%; margin: 0; }
.feuille th, .feuille td { border-color: #bbb; padding: 3px 8px; }
.feuille th { background: #fde7f1; }
.colonnes { display: grid; grid-template-columns: 1fr 1fr; gap: 16px 24px; margin: 12px 0; }
.feuille .phases { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; padding: 0; list-style-position: inside; }
.phases > li { border: 2px solid #8e1450; border-radius: 8px; padding: 8px; }
.phases ul { padding-left: 16px; list-style-position: outside; }
.feuille svg { display: block; width: 100%; height: auto; }
.feuille svg.defs { position: absolute; width: 0; height: 0; }
.feuille text { font-size: 11px; fill: #111; }
.feuille .petit { font-size: 10px; } .feuille .mini { font-size: 8.5px; }
.feuille .gras { font-weight: bold; font-size: 11px; } .feuille .grand { font-weight: bold; font-size: 20px; }
.feuille .moi-t { fill: #8e1450; font-weight: bold; } .feuille .lui-t { fill: #0d4f8b; font-weight: bold; } .feuille text.blanc { fill: #fff; font-weight: bold; }
.feuille rect { stroke: #555; stroke-width: 1; fill: #fff; }
.feuille rect.moi { fill: #fbd3e4; stroke: #8e1450; stroke-width: 1.5; } .feuille rect.lui { fill: #d3e6f8; stroke: #0d4f8b; stroke-width: 1.5; }
.feuille rect.vide { stroke-dasharray: 4 3; } .feuille rect.plan { fill: #fff3c4; stroke: #8a6d00; } .feuille rect.pile, .feuille rect.dos { fill: #ddd; }
.feuille rect.scene { fill: #d5f0dd; stroke: #1b6e37; } .feuille rect.dessin { fill: #eee; } .feuille rect.tag { fill: #8e1450; stroke: none; }
.feuille rect.insp { fill: #fff; stroke: #8e1450; stroke-width: 2; } .feuille .cout { fill: #fff; stroke: #8e1450; stroke-width: 2; }
.feuille circle.num { fill: #111; } .feuille .pion { fill: #8e1450; }
.feuille .trait { stroke: #555; } .feuille .fort { stroke: #111; stroke-width: 3; } .feuille .fleche { stroke: #111; stroke-width: 2.5; }
.feuille .croix { stroke: #c00; stroke-opacity: .45; stroke-width: 3; fill: none; }
@media (max-width: 700px) { .colonnes { grid-template-columns: 1fr; } .feuille.antiseche .colonnes { columns: 1; } .feuille { padding: 14px; } .feuille .phases { grid-template-columns: 1fr; } }
@page { size: A4; margin: 10mm; }
@media print {
  header, footer, .sous-menu, .ecran, .haut, #survol, main:has(.fiche-deck) > :not(#analyse), h1, .sous, p:has(> button) { display: none !important; }
  body { background: #fff; color: #111; } main { padding: 0; max-width: none; }
  .feuille { padding: 0; margin: 0; max-width: none; border-radius: 0; padding-right: 2px; font-size: 12px; line-height: 1.35; break-after: page; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  .feuille:last-child { break-after: auto; } .fiche-deck { display: block; }
  .feuille.antiseche { font-size: 13.5px; } .feuille.antiseche .colonnes { columns: 2; }
  .colonnes { grid-template-columns: 1fr 1fr; } .feuille .phases { grid-template-columns: repeat(4, 1fr); }
}
footer { text-align: center; color: #a898bd; font-size: 13px; padding: 30px 20px; }
"""


JS = """// Généré par site.py : ne pas modifier à la main.
// ---------- Cartes : aperçu au survol d'un lien, carte en grand au clic ou au toucher ----------
const LIEN = 'a[href^="https://ponyrec.net/cards/"]';
const ADRESSE_VISUELS = document.currentScript.dataset.visuels;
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
<a target="_blank" rel="noopener">Fiche PonyRec</a>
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

// Pages longues : bouton pour remonter
if (document.documentElement.scrollHeight > 4 * innerHeight) {
  const haut = document.createElement('button');
  haut.type = 'button';
  haut.className = 'haut';
  haut.innerHTML = '↑<span> Haut de page</span>';
  haut.setAttribute('aria-label', 'Haut de page');
  haut.hidden = true;
  haut.addEventListener('click', () => scrollTo(0, 0));
  document.body.append(haut);
  addEventListener('scroll', () => { haut.hidden = scrollY < 1.5 * innerHeight; }, { passive: true });
}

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

for (const bouton of document.querySelectorAll('.imprimer')) {
  bouton.hidden = false;
  bouton.addEventListener('click', () => print());
}

// Page « Cartes en français » : recherche (nom, numéro, effet, sans tenir compte des accents) et filtres, gardés dans l'adresse
const recherche = document.querySelector('.recherche');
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
  for (const [nom, v] of new URLSearchParams(location.search)) {
    const c = champs.find(x => x.name === nom);
    if (c && (c.type === 'search' || [...c.options].some(o => o.value === v))) c.value = v;
  }
  recherche.hidden = compte.hidden = false;
  recherche.addEventListener('submit', ev => ev.preventDefault());
  recherche.addEventListener('input', filtrer);
  recherche.addEventListener('change', noter);
  recherche.querySelector('.effacer').addEventListener('click', () => { for (const c of champs) c.value = ''; filtrer(); noter(); champs[0].focus(); });
  addEventListener('pageshow', filtrer);   // retour arrière : le navigateur a pu remettre les anciens choix
  filtrer();
}

// Page Vidéos : le lecteur YouTube n'est chargé qu'au clic ; les minutages le lancent au bon moment
function lire(bloc, debut) {
  // Page ouverte depuis le disque (site privé) : sans adresse web, YouTube refuse le lecteur (erreur 153), on ouvre donc son site
  if (location.protocol === 'file:') { open(`https://www.youtube.com/watch?v=${bloc.dataset.video}&t=${debut}s`, '_blank', 'noopener'); return; }
  const cadre = document.createElement('iframe');
  cadre.src = `https://www.youtube-nocookie.com/embed/${bloc.dataset.video}?autoplay=1&rel=0&start=${debut}`;
  cadre.title = bloc.querySelector('h3').textContent;
  cadre.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
  cadre.allowFullscreen = true;
  cadre.referrerPolicy = 'strict-origin-when-cross-origin';   // YouTube refuse un lecteur sans origine
  bloc.querySelector('.affiche, iframe').replaceWith(cadre);
  cadre.focus();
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
if ('serviceWorker' in navigator) addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
// Bouton « Installer » de l'accueil : visible seulement si le navigateur propose l'installation (Chrome, Edge)
const installer = document.querySelector('.installer');
if (installer) addEventListener('beforeinstallprompt', ev => {
  ev.preventDefault();
  installer.hidden = false;
  installer.onclick = () => { installer.hidden = true; ev.prompt(); };
});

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


def cartes_extensions(groupes: list, images: dict) -> str:
    """Grilles de cartes ajoutées sous le texte de files/extensions.md."""
    return "\n".join(f'<h2 id="{g["ancre"]}">{e(g["titre"])}</h2><p>{e(g["intro"])}</p>{grille(g["cartes"], images, details=True)}' for g in groupes)


def page_aide() -> str:
    """Feuille A4 recto verso : le fragment assets/aide-de-jeu.html, avec ses schémas SVG."""
    return ('<h1>Aide de jeu</h1><p class="sous">Les règles essentielles en 2 pages A4, à imprimer recto verso. Le détail est dans '
            '<a href="regles.html">Règles</a>.</p><p><button type="button" class="imprimer" hidden>🖨️ Imprimer ou enregistrer en PDF</button></p>\n'
            + (ASSETS / "aide-de-jeu.html").read_text(encoding="utf-8"))


def cadre(lien: str, titre: str, texte: str) -> str:
    return f'<div class="cadre"><h3><a href="{lien}">{e(titre)}</a></h3><p>{e(texte)}</p></div>'


def page_strategie(poneys: dict) -> str:
    fiches = "".join(cadre(f"poney-{slug}.html", v["nom"], markdown_intro(slug)) for slug, v in poneys.items())
    return f"""<h1>Les guides de deck</h1>
<p class="sous">Sept decks, sept guides complets : comment le jouer, comment le battre, une liste de tournoi et une version jouable avec le chapitre 1.</p>
<p class="bandeau"><strong>Tu joues en France ?</strong> Seuls les starters et Fantasy Wonderland y sont en vente. Dans chaque guide, va à « Version chapitre 1 » : la liste ne contient que ces cartes, plus une promo remplaçable chez Twilight.</p>
<h2 id="poneys">Les 7 decks</h2>
<div class="cadres">{fiches}</div>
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


def page_poney(slug: str, v: dict, images: dict) -> str:
    md = fiche_poney(slug)
    intro, suite = md.split("\n## ", 1)
    cartes = {c["num"]: c for c in v["cartes"]}
    de_type = lambda t: [c for c in v["cartes"] if c["type"] == t]
    total = sum(c["qte"] for t in ("personnage", "evenement", "objet") for c in de_type(t))
    if total != 50:
        sys.exit(f"listes-tournoi.json : {slug} a {total} cartes au lieu de 50")
    texte = f'{v["nom"]} – {v["joueur"]}, {v["place"]}, {v["tournoi"]}, {v["date"]}\n' + "\n".join(map(ligne, v["cartes"]))
    liens = [(identifiant(x), x) for x in re.findall(r"^## (.*)", md, re.M)]
    corps = [f'<h1>Deck {e(v["nom"])} : le guide</h1>', markdown(intro), sommaire([liens[0], ("cles", "Cartes clés"), *liens[1:], ("liste", "Liste de tournoi")]),
             '<p class="sous">La liste, les résultats et les textes des cartes sont sourcés. Les conseils sont une analyse '
             "à partir de ces textes et des règles, pas encore testée en partie.</p>"]
    gagne, *autres = ("## " + suite).split("\n## ")
    corps += [markdown(gagne), '<h2 id="cles">Cartes clés</h2>', grille([{k: x for k, x in cartes[n].items() if k != "qte"} for n in v["cles"]], images, details=True),
              *[markdown("## " + a) + (liste_chapitre_1(slug, images) if a.startswith("Version chapitre 1") else "") for a in autres],
              '<h2 id="liste">Une liste de tournoi</h2>',
              f'<p>{e(v["joueur"])}, {e(v["place"])} au {e(v["tournoi"])}, {e(v["date"])}. Source : <a href="https://dreamtcg.vercel.app/topdecks/">DreamTCG</a>. '
              f'Story : {e(v["story"])}.</p>', bouton_copier(texte)]
    for t, titre in (("personnage", "Personnages"), ("objet", "Objets"), ("evenement", "Événements")):
        if cs := de_type(t):
            corps.append(f'<details open><summary>{titre} ({sum(c["qte"] for c in cs)})</summary>{grille(cs, images, details=True, classe="grille deck")}</details>')
    corps.append(f'<details open><summary>Main Character, Scènes et Story</summary>{grille(de_type("mc") + de_type("scene"), images, details=True, classe="grille deck")}'
                 f'{grille([{k: x for k, x in c.items() if k != "qte"} for c in de_type("story")], images, details=True, classe="grille paysage")}</details>')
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


def blocs_meta(meta: dict, poneys: dict) -> dict:
    """Schémas de files/meta.md, en HTML et CSS : lisibles sans JavaScript et sur téléphone."""
    nom = lambda s: poneys[s]["nom"]
    rangs = "".join(f'<div class="rang"><div><strong>{e(x["rang"])}</strong>{e(x["texte"])}</div><ul>'
                    + "".join(f"<li>{GUIDE(s, nom(s))}{e(t)}</li>" for s, t in x["poneys"]) + "</ul></div>" for x in meta["france"])
    france = f'<div class="rangs"><p><strong>Estimation</strong>, décembre 2026 : starters et Fantasy Wonderland</p>{rangs}</div>'
    total, maxi = sum(meta["decembre"].values()), max(meta["decembre"].values())
    barres = "".join(f'<div class="barre" title="{e(nom(s))} : {n} decks sur {total}"><span>{GUIDE(s, nom(s))}</span><span><i style="width:{100 * n / maxi:.0f}%"></i></span>'
                     f'<span>{round(100 * n / total)} % ({n})</span></div>' for s, n in meta["decembre"].items())
    decembre = f'<figure class="barres"><figcaption>Part des {total} decks de décembre, par Main Character</figcaption>{barres}</figure>'

    def case(s, saison):
        n, tout = saison["decks"].get(s, 0), sum(saison["decks"].values())
        part = n / tout                                             # une seule teinte, du fond au rose : plus c'est rose, plus il est joué
        couleur = "#" + "".join(f"{round(a + (b - a) * min(part / .45, 1)):02x}" for a, b in ((0x2b, 0xa8), (0x1f, 0x32), (0x3d, 0x71)))
        return f'<td style="background:{couleur}" title="{n} decks sur {tout}">{round(100 * part)} %</td>'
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
    # (rareté, un tous les N boosters ou nombre par booster, garanti par display) : chiffres de Kayou, source dans raretes.md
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
    sections = "".join(f'<section class="groupe-cartes"><h2 id="{identifiant(n)}">{e(n)} <small>({len(cs)})</small></h2>{tableau_cartes(cs)}</section>' for n, cs in map(tri, groupes))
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
<p>Les cartes n'existent qu'en anglais. L'effet est résumé en français : en cas de doute, c'est le texte anglais de la carte qui compte. Passe sur un nom, ou touche-le, pour voir la carte.
<strong>2/4</strong> veut dire coût 2, Inspiration 4. Les mots comme Appear ou Farewell sont dans le <a href="lexique.html">lexique</a>, les Scènes et les histoires sur <a href="stories-scenes.html">leur page</a>.</p>
<form class="recherche" role="search" hidden>
<label>Chercher <input name="q" type="search" placeholder="pioche, Gummy, BP01-CR…" autocomplete="off"></label>
<label>Type <select name="type"><option value="">Tous</option>{options([("personnage", "Personnages"), ("evenement", "Événements"), ("objet", "Objets")])}</select></label>
<label>Personnage <select name="poney"><option value="">Tous</option><optgroup label="Les six poneys">{options((n, n) for n in six)}</optgroup><optgroup label="Les autres">{options((n, n) for n in autres)}</optgroup></select></label>
<label>Coût <select name="cout"><option value="">Tous</option><optgroup label="Au plus">{options((f"m{n}", f"{n} ou moins") for n in couts[1:-1])}</optgroup><optgroup label="Exactement">{options((str(n), str(n)) for n in couts)}</optgroup></select></label>
<label>Rareté <select name="rarete"><option value="">Toutes</option>{options(raretes)}</select></label>
<button type="button" class="effacer discret" hidden>Effacer les filtres</button></form>
<p class="compte" aria-live="polite" hidden></p>
{sommaire([(identifiant(n), n) for n, _ in groupes])}
{sections}"""


def page_mentions() -> str:
    """Mentions légales et vie privée. À revoir si l'hébergeur, le domaine ou un service externe change."""
    return """<h1>Mentions légales et vie privée</h1>
<p class="sous">En bref : pas de compte, pas de publicité ajoutée par ce site, pas de mesure d'audience, pas de cookie.</p>
<h2>L'éditeur</h2>
<p>Ce site est édité par un particulier, à titre non professionnel et gratuit. Comme le permet la loi française du 21 juin 2004 pour la confiance dans l'économie numérique, l'éditeur ne publie pas son identité complète et indique ici celle de l'hébergeur.</p>
<h2>L'hébergeur</h2>
<p>GitHub, Inc., 88 Colin P. Kelly Jr. St., San Francisco, CA 94107, États-Unis (service <a href="https://docs.github.com/en/pages">GitHub Pages</a>).</p>
<h2>Écrire</h2>
<p>Pour une erreur, une demande de retrait ou un résultat de tournoi : les <a href="https://github.com/AlexPluch/mlp-tcg/issues">signalements du dépôt GitHub</a>, visibles de tous, avec un compte GitHub gratuit.</p>
<h2>Ce qui passe par d'autres serveurs</h2>
<p>Afficher une page ou une image demande de contacter le serveur qui l'héberge. Il voit alors ton adresse IP, comme sur n'importe quel site.</p>
<ul><li><strong>GitHub</strong> enregistre l'adresse IP des visiteurs pour des raisons de sécurité : voir <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">sa politique de confidentialité</a>, en anglais.</li>
<li><strong>PonyRec</strong> fournit les images des cartes.</li>
<li><strong>YouTube (Google)</strong> n'est contacté que si tu lances une vidéo de la page <a href="videos.html">Vidéos</a>. Le lecteur est en mode « nocookie », et YouTube sait alors que tu viens de ce site. YouTube peut afficher ses propres publicités dans son lecteur : ce site ne les choisit pas et n'en tire aucun revenu.</li></ul>
<h2>Ce qui reste sur ton appareil</h2>
<p>Après ta première visite, ton navigateur garde une copie des pages, pour que le site marche sans réseau. Elle ne contient rien sur toi.</p>
<p>L'organisateur de tournoi, le compagnon de partie et le défi du jour gardent leurs données dans ton navigateur, pour que tu les retrouves. Rien n'est envoyé. Les boutons « Effacer ce tournoi » et « Vider le carnet » les suppriment, comme l'effacement des données du site dans ton navigateur.</p>
<p>Le site demande au navigateur de ne pas dire à ces serveurs quelle page tu regardes. </p>
<h2>Droits et marques</h2>
<p>Site de fan gratuit et non officiel, ni publié ni approuvé par Hasbro ou Kayou. My Little Pony, ses personnages, les visuels et les textes des cartes appartiennent à Hasbro et Kayou. Les prix cités sont relevés à la main et donnés à titre indicatif.</p>"""


COULEURS = {"applejack": "#b8560b", "rainbow-dash": "#1668a8", "twilight-sparkle": "#6b3fa0", "fluttershy": "#8a7413", "rarity": "#5b5f97", "pinkie-pie": "#b32a74"}
GROUPES_VIDEOS = [("finale", "Les finales", "Cinq dernières rondes de tournoi en Thaïlande, la scène la plus active que j'ai trouvée. Je ne dis pas qui gagne."),
                  ("tournoi", "En tournoi, avec commentaires", "Des joueurs filment leur tournoi local. Touche un minutage pour aller droit au moment."),
                  ("partie", "Parties pour apprendre", "Des duels complets, dont les six starters."),
                  ("francais", "En français", "Il y en a très peu. Tu en connais une autre ? Dis-le moi.")]


def minute(s: int) -> str:
    return f"{s // 3600}:{s % 3600 // 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


def page_videos(videos: list, poneys: dict, mini: list) -> str:
    """Vidéos d'autres chaînes, dans leur lecteur YouTube chargé au clic, et mini-vidéos du site (assets/mini-videos.json)."""
    mois = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
    nom = lambda s: poneys[s]["nom"]

    def bloc(v):
        a, m, j = map(int, v["date"].split("-"))
        coul = [COULEURS[s] for s in v["decks"]] or ["#4a3866", "#8e2a63"]
        titre = " contre ".join(map(nom, v["decks"])) or v["titre"]
        moments = "".join(f'<li><button type="button" class="minute" data-debut="{s}">{minute(s)}</button>{e(t)}</li>' for s, t in v["moments"])
        guides = ", ".join(dict.fromkeys(GUIDE(s, nom(s)) for s in v["decks"]))
        return (f'<article class="video" id="v-{v["id"]}" data-video="{v["id"]}" data-decks="{" ".join(v["decks"])}">'
                f'<button type="button" class="affiche" data-debut="0" style="--a:{coul[0]};--b:{coul[-1]}" aria-label="Lire la vidéo : {e(v["titre"])}"><span>▶ {e(titre)}</span></button>'
                f'<div><h3>{e(v["titre"])}</h3><p class="infos">{e(v["chaine"])}, {j}{"er" if j == 1 else ""} {mois[m - 1]} {a}, {minute(v["duree"])}, en {v["langue"]}{", " + v["extension"] if v["extension"] else ""}</p>'
                f'<p>{e(v["texte"])}</p>{f"<ul>{moments}</ul>" if moments else ""}'
                f'<p class="infos">{f"Guides : {guides}. " if guides else ""}<a href="https://www.youtube.com/watch?v={v["id"]}">Voir sur YouTube</a></p></div></article>')
    groupes = "".join(f'<section class="groupe-videos"><h2 id="{g}">{e(t)}</h2><p>{e(x)}</p><div class="videos">{"".join(bloc(v) for v in videos if v["groupe"] == g)}</div></section>' for g, t, x in GROUPES_VIDEOS)
    boutons = '<button type="button" aria-pressed="true">Tous les decks</button>' + "".join(f'<button type="button" data-deck="{s}" aria-pressed="false">{e(nom(s))}</button>' for s in COULEURS)
    courtes = "".join(f'<figure><video controls preload="none" playsinline poster="{m["fichier"]}.svg" src="{m["fichier"]}.mp4"></video><figcaption>{e(m["titre"])}</figcaption></figure>' for m in mini)
    return f"""<h1>Tournois en vidéo</h1>
<p class="sous">{len(videos)} vidéos choisies et présentées en français : les finales, les tournois commentés et les parties pour apprendre.</p>
<p>Les vidéos appartiennent à leurs auteurs et s'affichent dans le lecteur YouTube. Il ne se charge que si tu touches une affiche. Abonne-toi à leurs chaînes : ce sont elles qui font vivre le jeu.</p>
{sommaire([*((g, t) for g, t, _ in GROUPES_VIDEOS), *([("courtes", "Nos mini-vidéos")] if mini else [])])}
<div class="filtres" hidden>{boutons}</div>
{groupes}
{f'<h2 id="courtes">Nos mini-vidéos</h2><p>Faites par ce site, à partager librement avec le lien.</p><div class="verticales">{courtes}</div>' if mini else ""}
<h2>Regarder pour progresser</h2>
<ol><li><strong>Coupe le son au premier passage,</strong> et mets en pause avant chaque Contact : où mettrais-tu tes Inspo Boost ?</li>
<li><strong>Compte les actions.</strong> Il en faut 8 pour gagner sans effet de carte. Qui est en avance ?</li>
<li><strong>Note la première erreur,</strong> pas la dernière. C'est souvent là que la partie bascule.</li></ol>"""


def page_outil(slug: str, titre: str, donnees: dict | None = None) -> str:
    js = (ASSETS / f"outil-{slug}.js").read_text(encoding="utf-8")
    bloc = f'<script type="application/json" id="donnees">{json.dumps(donnees, ensure_ascii=False, separators=(",", ":")).replace("</", "<" + chr(92) + "/")}</script>\n' if donnees else ""
    return f"<h1>{e(titre)}</h1>\n{(ASSETS / f'outil-{slug}.html').read_text(encoding='utf-8')}{bloc}<script src=\"outil-{slug}.js?v={empreinte(js)}\" defer></script>"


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


def plan_du_site(fichiers: list) -> str:
    adresses = "".join(f"<url><loc>{SITE}{'' if f == 'index.html' else f}</loc></url>\n" for f in fichiers if f.endswith(".html"))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{adresses}</urlset>\n'


def page_accueil(maj: str) -> str:
    return f"""<h1>My Little Pony TCG : le guide en français</h1>
<p class="sous">Règles, decks, méta, cartes traduites et conseils d'achat pour le jeu de cartes My Little Pony de Kayou. Les cartes sont en anglais, ce site les explique en français.</p>
<p class="bandeau"><strong>Jamais joué ?</strong> Commence par <a href="debuter.html">Débuter</a> : le jeu en 3 phrases et ta première partie pas à pas.</p>
<h2>Apprendre à jouer</h2>
<div class="cadres">
{cadre("aide-de-jeu.html", "Aide de jeu", "Les règles en 2 pages à imprimer, avec des schémas.")}
{cadre("regles.html", "Règles détaillées", "Avec les numéros du règlement officiel.")}
{cadre("faq.html", "Questions fréquentes", "Les réponses aux doutes qu'on a en pleine partie.")}
{cadre("lexique.html", "Lexique", "Tous les mots anglais des cartes, traduits et expliqués.")}
</div>
<h2>Choisir et jouer un deck</h2>
<div class="cadres">
{cadre("meta.html", "La méta", "Les decks les plus forts en France, et avec toutes les extensions.")}
{cadre("strategie.html", "Les 7 guides de deck", "Main de départ, déroulé, erreurs, et une liste jouable avec le chapitre 1.")}
{cadre("ecole.html", "École de stratégie", "Six leçons courtes, avec des exercices.")}
{cadre("essai.html", "Main d'essai", "Tire 5 cartes : garder ou mulligan ?")}
</div>
<h2>Jouer en compétition</h2>
<div class="cadres">
{cadre("competition.html", "Guide de la compétition", "Se préparer, organiser un tournoi, et 10 cas d'arbitrage.")}
{cadre("videos.html", "Tournois en vidéo", "Les finales et les parties commentées, présentées en français.")}
{cadre("analyse.html", "Analyseur de deck", "Ta liste est-elle légale, régulière, et loin des decks de tournoi ?")}
{cadre("defi.html", "Défi du jour", "Trois Contacts à résoudre contre un adversaire parfait.")}
{cadre("partie.html", "Compagnon de partie", "Les étapes, les Plans et tes statistiques, sur ton téléphone.")}
{cadre("tournoi.html", "Organiser un tournoi", "Rondes suisses, chrono et classement, sans compte.")}
</div>
<h2>Connaître les cartes</h2>
<div class="cadres">
{cadre("cartes.html", "Les cartes en français", "Les effets des starters et de Fantasy Wonderland, avec recherche et filtres.")}
{cadre("stories-scenes.html", "Histoires et Scènes", "Les 12 histoires comparées, et laquelle choisir.")}
{cadre("raretes.html", "Raretés", "Ce que veut dire chaque code, et les chances en booster.")}
{cadre("extensions.html", "Extensions", "Ce qui est sorti, ce qui arrive, et les cartes à connaître.")}
</div>
<h2>Acheter</h2>
<div class="cadres">
{cadre("starters.html", "Les 6 starters comparés", "Le contenu exact de chaque boîte, et laquelle prendre.")}
{cadre("acheter.html", "Acheter en France", "Prix relevés, et le piège des cartes de collection.")}
{cadre("ressources.html", "Ressources", "Vidéos, outils et guides ailleurs sur le web.")}
</div>
<h2>Sans réseau, en boutique</h2>
<p>Après une première visite, les règles, les guides et les outils s'ouvrent aussi sans réseau. Seuls les visuels des cartes et les vidéos en ont besoin.</p>
<p>Pour l'avoir comme une appli : sur Android, menu ⋮ puis « Ajouter à l'écran d'accueil » ; sur iPhone, bouton Partager puis « Sur l'écran d'accueil ». <button type="button" class="installer" hidden>Installer MLP TCG</button></p>
<p>Dernière mise à jour : {maj}.</p>"""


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
    pages = {"index.html": page("Accueil", "index.html", page_accueil(maj), maj)}
    references = [(f"chapitre1-{s}", f'{x["main_character"]["nom"]}, chapitre 1', x) for s, x in zip(CHAPITRE_1, d["chapitre_1"])]
    # Les vidéos ne sont pas copiées dans le site privé, qui lit celles de docs/
    mini = [{**m, "fichier": ("../../docs/" if coin else "") + m["fichier"]} for m in d["mini"]]
    for f, titre, corps in [("strategie.html", "Les guides de deck", page_strategie(poneys)),
                            ("cartes.html", "Les cartes en français", page_cartes(cartes_1)), ("mentions.html", "Mentions légales", page_mentions()),
                            ("videos.html", "Tournois en vidéo", page_videos(d["videos"], poneys, mini)),
                            *((f"{s}.html", n, page_outil(s, n, donnees_analyse(cartes_1, d["stories"], poneys, references, extensions) if s == "analyse" else None)) for s, n in OUTILS),
                            ("essai.html", "Main d'essai", page_essai(d["essais"] + (d["essais_coin"] if coin else []), images)),
                            ("aide-de-jeu.html", "Aide de jeu", page_aide())]:
        pages[f] = page(titre, f, corps, maj)
    for slug, v in poneys.items():
        pages[f"poney-{slug}.html"] = page(f'Deck {v["nom"]}', f"poney-{slug}.html", page_poney(slug, v, images), maj,
                                           f'Deck {v["nom"]} au My Little Pony TCG : main de départ, déroulé, erreurs, comment le battre, liste de tournoi'
                                           + (" et version chapitre 1." if slug in CHAPITRE_1 else "."), f'Deck {v["nom"]} : guide et decklist – My Little Pony TCG')
    blocs = {**blocs_meta(d["meta"], poneys), **blocs_cartes({c["num"]: c for c in cartes_1}, d["starters"], d["stories"], poneys, images)}

    def remplir(m):                                              # une ligne « {{nom}} » dans une fiche = un schéma ou un tableau calculé
        return blocs[m.group(1)] if m.group(1) in blocs else sys.exit(f"Bloc inconnu : {m.group(0)}")
    for slug, f, titre in PAGES_MD:
        md = (FICHES / f).read_text(encoding="utf-8")
        liens = [(identifiant(t), t) for t in re.findall(r"^## (.*)", md, re.M)] if slug in SOMMAIRES else []
        ajout = ""
        if slug == "extensions":
            liens += [(g["ancre"], g["titre"]) for g in extensions]
            ajout = "\n" + cartes_extensions(extensions, images)
        corps = f"<h1>{e(titre)}</h1>\n" + (sommaire(liens) if liens else "") + re.sub(r"<p>\{\{([\w-]+)\}\}</p>", remplir, markdown(md)) + ajout
        pages[f"{slug}.html"] = page(titre, f"{slug}.html", corps, maj)
    if coin:
        for slug, (titre, corps) in coin.pages(images).items():
            pages[f"{slug}.html"] = page(titre, f"{slug}.html", corps, maj, "Page personnelle, jamais publiée.")
    pages |= {"style.css": CSS, "site.js": JS, "visuels.js": VISUELS, "essai.js": (ASSETS / "essai.js").read_text(encoding="utf-8")}
    pages |= {f"outil-{s}.js": (ASSETS / f"outil-{s}.js").read_text(encoding="utf-8") for s, _ in OUTILS}
    pages |= {f: (ASSETS / f).read_bytes() for f in ICONES}
    if not coin:
        pages["manifest.webmanifest"] = json.dumps(MANIFESTE, ensure_ascii=False, indent=1) + "\n"
        # La liste des fichiers gardés hors ligne, avec leur empreinte (tout sauf les vidéos et le plan du site)
        octets = lambda c: c if isinstance(c, bytes) else c.encode()
        gardes = {f: hashlib.sha256(octets(c)).hexdigest()[:8] for f, c in pages.items()}
        modele = (ASSETS / "sw.js").read_text(encoding="utf-8")
        liste = json.dumps(gardes, separators=(",", ":"))
        pages["sitemap.xml"] = plan_du_site(list(pages))
        pages["sw.js"] = modele.replace("__FICHIERS__", liste).replace("__VERSION__", empreinte(modele + liste))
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
         **{x: lire(f"{x}.json") for x in ("extensions", "starters", "stories", "meta", "videos")}}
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
    for dossier, pages in sites:
        dossier.mkdir(parents=True, exist_ok=True)
        for f, contenu in pages.items():
            (dossier / f).write_bytes(contenu if isinstance(contenu, bytes) else contenu.encode())
        print(f"ok : {dossier}/index.html")


if __name__ == "__main__":
    main()
