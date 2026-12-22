#!/usr/bin/env python3
"""site.py — génère le mini-site statique du projet dans docs/ (servi par GitHub Pages).

Usage : python3 -I site.py [--dry-run]

Étapes :
  1. lit les decklists (assets/deck-*.json), les listes wanted / trade (assets/*.json)
     les fiches Markdown (files/*.md), l'aide de jeu (assets/aide-de-jeu.html)
     les cartes repérées dans les extensions (assets/extensions.json),
     les listes de tournoi des decks de la méta (assets/listes-tournoi.json), leur version chapitre 1
     (assets/decks-chapitre1.json), les cartes traduites, histoires et starters du chapitre 1
     (assets/cartes-chapitre1.json, stories.json, starters.json), les chiffres de la méta (assets/meta.json)
     et la main d'essai (assets/essai.js) ;
  2. complète le cache assets/ponyrec-images.json : pour chaque ID PonyRec sans adresse d'image,
     lit la balise og:image de https://ponyrec.net/cards/<id> (aucune image n'est téléchargée) ;
  3. écrit docs/*.html, docs/sitemap.xml, docs/style.css et docs/site.js (aperçu des cartes, copie des listes, recherche).

Les visuels Kayou/Hasbro ne sont jamais copiés dans docs/ : les pages les affichent depuis PonyRec.
--dry-run : affiche les adresses qui seraient demandées à PonyRec et les fichiers qui seraient écrits.
Python stdlib uniquement.
"""
import argparse
import datetime
import hashlib
import html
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
CACHE = ASSETS / "ponyrec-images.json"
UA = {"User-Agent": "Mozilla/5.0 (mlp-tcg site.py)"}

DECKS = [("twilight", "deck-twilight.json"), ("pinkie-pie", "deck-pinkie-pie.json")]
# (fichier, ancre, titre affiché)
ECHANGES = [("wanted-twilight.json", "cherche-twilight", "Je cherche : deck Twilight"),
            ("wanted-pinkie-pie.json", "cherche-pinkie", "Je cherche : deck Pinkie Pie"),
            ("trade.json", "echange-rares", "J'échange : rares et holos"),
            ("trade-communes.json", "echange-communes", "J'échange : communes et peu communes")]
# Sections de la fiche .md reprises, repliées, sous la decklist : (début du titre dans la fiche, ancre, titre affiché).
# Le tableau « Main Deck » de la fiche n'est pas repris : la grille vient du JSON.
REPLIS = [("Banc", "banc", "Banc (cartes en réserve)"),
          ("Mise à jour possible", "maj", "Ce qui change entre la v1 et la v1.1"),
          ("Version visée", "v2", "Version visée (v2, après achats)"),
          ("Liste d'achats", "achats", "Liste d'achats")]
# Decks de la page « Main d'essai » : (clé, libellé, fichier[#clé dans le fichier])
ESSAIS = [("twilight-v2", "Twilight Sparkle (chapitre 1)", "deck-twilight-v2.json"),
          ("rainbow-dash", "Rainbow Dash (chapitre 1)", "decks-chapitre1.json#rainbow-dash"),
          ("fluttershy", "Fluttershy (chapitre 1)", "decks-chapitre1.json#fluttershy"),
          ("applejack", "Applejack (chapitre 1)", "decks-chapitre1.json#applejack"),
          ("rarity", "Rarity (chapitre 1)", "decks-chapitre1.json#rarity"),
          ("pinkie-pie", "Pinkie Pie (chapitre 1)", "deck-pinkie-pie.json"),
          ("twilight", "Twilight v1.1 d'Alexandre", "deck-twilight.json"), ("pinkie-pie-v2", "Pinkie Pie v2 d'Alexandre", "deck-pinkie-pie-v2.json")]
# Version chapitre 1 de chaque guide : (fichier[#clé], fichier d'où viennent personnage principal, Scènes et histoire)
CHAPITRE_1 = {**{s: (f"decks-chapitre1.json#{s}",) * 2 for s in ("rainbow-dash", "applejack", "fluttershy", "rarity")},
              "twilight-sparkle": ("deck-twilight-v2.json", "deck-twilight.json"), "pinkie-pie": ("deck-pinkie-pie.json",) * 2}
# Outils interactifs : assets/outil-<slug>.html (texte) et .js, sans donnée envoyée nulle part
OUTILS = [("tournoi", "Organisateur de tournoi"), ("analyse", "Analyseur de deck"), ("partie", "Compagnon de partie"), ("defi", "Le défi du Contact")]
PAGES_MD = [("debuter", "debuter.md", "Débuter"), ("faq", "faq.md", "Questions fréquentes"),
            ("regles", "regles.md", "Règles"), ("lexique", "lexique.md", "Lexique anglais-français"),
            ("meta", "meta.md", "La méta du My Little Pony TCG"), ("competition", "competition.md", "Guide de la compétition"),
            ("starters", "starters.md", "Les 6 starters comparés"), ("acheter", "acheter.md", "Acheter en France"),
            ("raretes", "raretes.md", "Les raretés"), ("stories-scenes", "stories-scenes.md", "Histoires et Scènes"),
            ("extensions", "extensions.md", "Extensions et calendrier"),
            ("ressources", "ressources.md", "Ressources"), ("ecole", "ecole.md", "École de stratégie"),
            ("face-a-face", "face-a-face.md", "Twilight contre Pinkie Pie"),
            ("guide-twilight", "guide-twilight.md", "Guide : jouer Twilight Sparkle"),
            ("guide-pinkie-pie", "guide-pinkie-pie.md", "Guide : jouer Pinkie Pie")]
# pages longues : sommaire des sections « ## » (toutes les pages Markdown, sauf la plus courte)
SOMMAIRES = {s for s, _, _ in PAGES_MD} - {"debuter"}
NOM_SITE = "MLP TCG"
# Menu : (page d'entrée, nom, pages de la 2e ligne). La page d'entrée est aussi la première du sous-menu.
# Tout est public ; ce qui est propre à Alexandre est dans la dernière rubrique.
MENU = [("index.html", "Accueil", []),
        ("debuter.html", "Apprendre", [("debuter.html", "Débuter"), ("aide-de-jeu.html", "Aide de jeu"), ("regles.html", "Règles"),
                                       ("faq.html", "FAQ"), ("lexique.html", "Lexique"), ("ressources.html", "Ressources")]),
        ("meta.html", "Decks et méta", [("meta.html", "Méta"), ("strategie.html", "Guides de deck"), ("ecole.html", "École"), ("essai.html", "Main d'essai"), ("analyse.html", "Analyseur")]),
        ("competition.html", "Compétition", [("competition.html", "Guide"), ("videos.html", "Vidéos"), ("tournoi.html", "Organiser"), ("partie.html", "Compagnon"), ("defi.html", "Défi du jour")]),
        ("cartes.html", "Cartes", [("cartes.html", "Cartes en français"), ("stories-scenes.html", "Histoires et Scènes"), ("raretes.html", "Raretés"),
                                   ("extensions.html", "Extensions")]),
        ("starters.html", "Acheter", [("starters.html", "Les 6 starters"), ("acheter.html", "Acheter en France")]),
        ("decks.html", "Le coin d'Alexandre", [("decks.html", "Mes decks"), ("twilight.html", "Twilight"), ("guide-twilight.html", "Guide Twilight"),
                                               ("pinkie-pie.html", "Pinkie Pie"), ("guide-pinkie-pie.html", "Guide Pinkie Pie"),
                                               ("face-a-face.html", "Face-à-face"), ("antiseche.html", "Antisèches"), ("echanges.html", "Échanges")])]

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
    "decks.html": "Le coin d'Alexandre : decks et échanges – MLP TCG",
}
# Description des pages : résultat Google et aperçu quand on colle un lien dans Discord (balises og:)
DESCRIPTIONS = {
    "index.html": "Règles, decks, méta, cartes traduites et conseils d'achat : tout le My Little Pony TCG de Kayou expliqué en français, gratuitement.",
    "echanges.html": "Les cartes My Little Pony TCG qu'Alexandre cherche et celles qu'il échange, avec les visuels.",
    "debuter.html": "Jamais joué au My Little Pony TCG ? Le jeu en 3 phrases, ta première partie pas à pas et quel deck prendre.",
    "aide-de-jeu.html": "Les règles du My Little Pony TCG en 2 pages A4 avec des schémas, à imprimer ou à lire sur téléphone.",
    "regles.html": "Les règles détaillées du My Little Pony TCG en français, avec les numéros du règlement officiel v1.3.0.",
    "faq.html": "Contact, Plans, Inspo Boost, mulligan : les questions qu'on se pose en jouant, vérifiées dans le règlement officiel.",
    "lexique.html": "Appear, Farewell, Pre-plan, Intervene, Inspo Boost : tous les mots des cartes My Little Pony TCG traduits et expliqués.",
    "meta.html": "Les meilleurs decks du My Little Pony TCG : estimation pour la France avec le chapitre 1, et chiffres réels avec les 4 extensions.",
    "strategie.html": "Rainbow Dash, Applejack, Twilight, Fluttershy, Rarity, Pinkie Pie et Presents : comment jouer et battre chaque deck.",
    "ecole.html": "Six leçons courtes avec exercices : couloirs, Promote ou Intervene, Inspo Boost, mulligan, construction de deck.",
    "essai.html": "Tire 5 cartes, garde-les ou fais un mulligan, et vois si ta main de départ est jouable. 8 decks au choix.",
    "competition.html": "Jouer en tournoi au My Little Pony TCG : scène actuelle, règles proposées, préparation et 10 cas d'arbitrage avec le numéro de la règle.",
    "videos.html": "Les finales et parties de tournoi du My Little Pony TCG, présentées en français, triées par deck et avec les moments à voir.",
    "tournoi.html": "Rondes suisses, chrono, classement et top 8 pour ton tournoi My Little Pony TCG. Gratuit, en français, sans compte.",
    "analyse.html": "Colle ta liste : légalité, courbe, chances exactes, comparaison avec les decks de tournoi et feuille de deck à imprimer.",
    "partie.html": "Suis les étapes, les Plans et les tours sur ton téléphone, et garde tes statistiques de victoires par deck.",
    "defi.html": "Chaque jour, trois Contacts à résoudre contre un adversaire parfait. Entraîne-toi à dépenser tes Inspo Boost au bon moment.",
    "cartes.html": "Les 257 personnages, Événements et Objets des starters et de Fantasy Wonderland, avec leur effet en français. Recherche par nom ou effet.",
    "stories-scenes.html": "Les 12 histoires et les 12 Scènes du premier chapitre, leurs effets en français, et laquelle choisir pour ton deck.",
    "raretes.html": "C, U, SPR, ER, SR, GR, CR, RR et Shining : ce que veut dire chaque code, et les chances de les trouver en booster.",
    "extensions.html": "Fantasy Wonderland, Discord, Nightmare Night, Hearth's Warming Eve, The Coronation : dates, nouveautés et cartes à connaître.",
    "starters.html": "Twilight, Rainbow Dash, Fluttershy, Applejack, Pinkie Pie ou Rarity : contenu exact, chiffres et style de chaque starter.",
    "acheter.html": "Où acheter le My Little Pony TCG en France, à quel prix, et comment ne pas le confondre avec les cartes de collection Kayou.",
    "decks.html": "Les decks Twilight Sparkle et Pinkie Pie d'Alexandre, leurs guides, leurs antisèches et ses cartes à échanger.",
    "guide-twilight.html": "Main de départ, premiers tours, erreurs fréquentes : comment jouer le deck Twilight Sparkle, tour par tour.",
    "guide-pinkie-pie.html": "Main de départ, premiers tours, Objets, erreurs fréquentes : comment jouer le deck Pinkie Pie, tour par tour.",
    "antiseche.html": "Une page A4 par deck, Twilight Sparkle et Pinkie Pie, à garder à côté de soi pendant la partie.",
    "face-a-face.html": "Twilight Sparkle contre Pinkie Pie : ce que chaque deck doit viser et éviter.",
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


def section(md: str, debut: str) -> str:
    """Contenu de la section dont le titre commence par `debut`, sans son titre ; "" si elle n'existe pas."""
    lignes = md.splitlines()
    for i, l in enumerate(lignes):
        m = re.match(r"(#{2,4}) (.*)", l)
        if m and m.group(2).startswith(debut):
            fin = next((j for j in range(i + 1, len(lignes))
                        if (t := re.match(r"(#{1,4}) ", lignes[j])) and len(t.group(1)) <= len(m.group(1))), len(lignes))
            return "\n".join(lignes[i + 1:fin])
    return ""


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
                   "author": {"@type": "Person", "name": "Alexandre"}, "isPartOf": {"@type": "WebSite", "name": NOM_SITE, "url": SITE}}]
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
    onglet = "strategie.html" if actif.startswith("poney-") else actif
    entree, nom, sous_pages = next((m for m in MENU if onglet == m[0] or onglet in dict(m[2])), ("", "", []))
    menu = liens_menu([m[:2] for m in MENU], entree)
    sous_menu = f'<nav class="sous-menu" aria-label="{e(nom)}">{liens_menu(sous_pages, onglet)}</nav>\n' if sous_pages else ""
    description = description or DESCRIPTIONS[actif]
    titre_google = titre_google or TITRES.get(actif) or f"{titre} – My Little Pony TCG"
    adresse = SITE + ("" if actif == "index.html" else actif)
    rubrique = ("Guides de deck", "strategie.html") if actif.startswith("poney-") else (nom, entree) if entree else ()
    # Connexion ouverte d'avance vers le serveur des visuels, seulement sur les pages qui en affichent
    hote = re.search(r"https://[\w.-]+\.laravel\.cloud", corps)
    avance = f'<link rel="preconnect" href="{hote[0]}">\n' if hote else ""
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{e(titre_google)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{adresse}">
<meta property="og:site_name" content="{NOM_SITE}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{adresse}">
<meta name="theme-color" content="#1e1530">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icone-192.png">
<link rel="icon" href="{ICONE}">
{avance}<link rel="stylesheet" href="style.css?v={empreinte(CSS)}">
<script src="site.js?v={empreinte(JS)}" defer></script>
<script type="speculationrules">{PRECHARGE}</script>
{json_ld(titre, actif, description, rubrique)}
</head><body>
<header><a class="marque" href="index.html">🦄 {NOM_SITE}</a><nav aria-label="Menu principal">{menu}</nav></header>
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
.recherche { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 16px 0; }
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
  header, footer, .sous-menu, .ecran, main:has(.fiche-deck) > :not(#analyse), h1, .sous, p:has(> button) { display: none !important; }
  body { background: #fff; color: #111; } main { padding: 0; max-width: none; }
  .feuille { padding: 0; margin: 0; max-width: none; border-radius: 0; padding-right: 2px; font-size: 12px; line-height: 1.35; break-after: page; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  .feuille:last-child { break-after: auto; } .fiche-deck { display: block; }
  .feuille.antiseche { font-size: 13.5px; } .feuille.antiseche .colonnes { columns: 2; }
  .colonnes { grid-template-columns: 1fr 1fr; } .feuille .phases { grid-template-columns: repeat(4, 1fr); }
}
footer { text-align: center; color: #a898bd; font-size: 13px; padding: 30px 20px; }
"""


JS = """// Généré par site.py : ne pas modifier à la main.
const cartes = [...document.querySelectorAll('.carte')].filter(c => c.querySelector('.visuel a img'));
const apercu = document.createElement('dialog');
apercu.id = 'apercu';
apercu.setAttribute('aria-label', 'Carte en grand');
apercu.innerHTML = `<img alt=""><p class="nom"></p><p class="num"></p><p class="effet"></p>
<div class="commandes"><button type="button" data-pas="-1" aria-label="Carte précédente">←</button>
<a target="_blank" rel="noopener">Fiche PonyRec</a>
<button type="button" data-pas="1" aria-label="Carte suivante">→</button>
<button type="button" data-fermer>Fermer</button></div>`;
document.body.append(apercu);
let position = 0;

function montrer(i) {
  position = (i + cartes.length) % cartes.length;
  const carte = cartes[position], image = carte.querySelector('img'), grande = apercu.querySelector('img');
  grande.src = image.src;
  grande.alt = image.alt;
  for (const classe of ['nom', 'num', 'effet'])
    apercu.querySelector('.' + classe).textContent = carte.querySelector('.' + classe)?.textContent ?? '';
  apercu.querySelector('a').href = carte.querySelector('.visuel a').href;
  // les deux voisines sont chargées d'avance : les flèches répondent tout de suite
  for (const pas of [1, -1]) new Image().src = cartes[(position + pas + cartes.length) % cartes.length].querySelector('img').src;
}

cartes.forEach((carte, i) => carte.querySelector('.visuel a').addEventListener('click', ev => {
  if (ev.ctrlKey || ev.metaKey || ev.shiftKey) return;   // Ctrl+clic ouvre toujours PonyRec
  ev.preventDefault();
  montrer(i);
  apercu.showModal();
}));
apercu.addEventListener('click', ev => {
  const bouton = ev.target.closest('button');
  if (bouton?.dataset.pas) montrer(position + Number(bouton.dataset.pas));
  else if (bouton || ev.target === apercu) apercu.close();   // bouton Fermer, ou clic hors de la fenêtre
});
apercu.addEventListener('keydown', ev => {
  if (ev.key === 'ArrowLeft') montrer(position - 1);
  if (ev.key === 'ArrowRight') montrer(position + 1);
});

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

// Page « Cartes en français » : filtre les lignes par nom, numéro ou effet, sans tenir compte des accents
const recherche = document.querySelector('.recherche');
if (recherche) {
  const simple = t => t.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase();
  const lignes = [...document.querySelectorAll('.cartes-texte tbody tr')].map(tr => [tr, simple(tr.textContent)]);
  const champ = recherche.querySelector('input'), compte = recherche.querySelector('output');
  recherche.hidden = false;
  recherche.addEventListener('submit', ev => ev.preventDefault());
  champ.addEventListener('input', () => {
    const mots = simple(champ.value).split(/\\s+/).filter(Boolean);
    let n = 0;
    for (const [tr, texte] of lignes) { tr.hidden = !mots.every(m => texte.includes(m)); n += !tr.hidden; }
    for (const s of document.querySelectorAll('.groupe-cartes')) s.hidden = !s.querySelector('tbody tr:not([hidden])');
    compte.textContent = mots.length ? `${n} carte${n > 1 ? 's' : ''}` : '';
  });
}

// Page Vidéos : le lecteur YouTube n'est chargé qu'au clic ; les minutages le lancent au bon moment
function lire(bloc, debut) {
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


def page_deck(slug: str, d: dict, images: dict) -> str:
    md = (RACINE / d["fiche"]).read_text(encoding="utf-8")
    plan = md[md.find("**Plan de jeu"):md.find("\n## ")]
    if not plan.startswith("**Plan de jeu"):
        sys.exit(f'{d["fiche"]} : il manque « **Plan de jeu »')
    # « **Plan de jeu :** une courbe… » → « Une courbe… » : le titre de la page le dit déjà
    sans_etiquette = re.sub(r"^\*\*Plan de jeu : ?(\*\* )?(\w)", lambda m: ("" if m.group(1) else "**") + m.group(2).upper(), plan)
    replis = [(ancre, titre, texte) for debut, ancre, titre in REPLIS if (texte := section(md, debut))]
    total = sum(c["qte"] for s in d["sections"] for c in s["cartes"])
    corps = [f'<h1>{e(d["titre"])} <small>({e(d["version"])})</small></h1>', f'<p class="sous">{e(d["resume"])}</p>',
             sommaire([("plan", "Plan de jeu"), ("decklist", "Decklist"), *[(a, t) for a, t, _ in replis]]),
             '<h2 id="plan">Plan de jeu</h2>', markdown(sans_etiquette),
             f'<p class="bandeau"><strong>Comment le jouer ?</strong> Main de départ, premiers tours, erreurs fréquentes : tout est dans le '
             f'<a href="guide-{slug}.html">guide du deck</a>. À garder sur la table : l\'<a href="antiseche.html">antisèche</a>.</p>',
             f'<h2 id="decklist">Decklist {e(d["version"])} ({total} cartes)</h2>', bouton_copier(texte_deck(d)),
             '<h3>Main Character et Scènes</h3>', grille([d["main_character"], d["scene"]], images),
             f'<h3>Story : {e(d["story"]["nom"])}</h3>',
             grille([{**c, "nom": f'Étape {c["nom"]}'} for c in d["story"]["cartes"]], images, classe="grille paysage")]
    for s in d["sections"]:
        corps += [f'<h3>{e(s["titre"])} ({sum(c["qte"] for c in s["cartes"])})</h3>', grille(s["cartes"], images, details=True)]
    corps.append("<h2>Pour aller plus loin</h2>")
    corps += [f'<details id="{a}"><summary>{e(t)}</summary>{markdown(texte)}</details>' for a, t, texte in replis]
    return "\n".join(corps)


def page_echanges(listes: list, images: dict) -> str:
    corps = ["<h1>Mes échanges</h1>", '<p class="sous">Les cartes que je cherche pour mes 2 decks, et celles que je propose. '
             "Fais-moi signe sur Discord.</p>", sommaire([(a, t) for a, t, _ in listes])]
    for cible, titre, l in listes:
        total = sum(c["qte"] for c in l["cartes"])
        texte = f"{titre} ({total} cartes) – MLP TCG, VO anglaise\n" + "\n".join(map(ligne, l["cartes"]))
        corps += [f'<h2 id="{cible}">{e(titre)} <small>({total} cartes)</small></h2>', bouton_copier(texte), grille(l["cartes"], images)]
    return "\n".join(corps)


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


def page_decks(decks: list) -> str:
    corps = ["<h1>Le coin d'Alexandre</h1>", '<p class="sous">Mes deux decks montés, leurs guides et mes cartes à échanger. Le reste du site s\'adresse à tout le monde ; ici, c\'est chez moi.</p>',
             "<h2>Mes decks</h2>", '<div class="cadres">']
    for slug, d in decks:
        corps.append(f'<div class="cadre"><h3><a href="{slug}.html">{e(d["titre"])}</a> ({e(d["version"])})</h3><p>{e(d["resume"])}</p>'
                     f'<p>Story : {e(d["story"]["nom"])}</p><p><a href="guide-{slug}.html">Guide du deck</a> · <a href="{slug}.html#v2">Version visée</a></p></div>')
    corps += ["</div>", "<h2>Mes échanges</h2>", '<div class="cadres">',
              *[cadre(f"echanges.html#{a}", t, x) for a, t, x in (("cherche-twilight", "Je cherche pour Twilight", "Les cartes de la v2."),
                                                                   ("cherche-pinkie", "Je cherche pour Pinkie Pie", "Les cartes de la v2."),
                                                                   ("echange-rares", "J'échange : rares et holos", "Avec les visuels et la liste à copier."),
                                                                   ("echange-communes", "J'échange : communes", "Communes et peu communes."))], "</div>",
              "<h2>Pour nos parties</h2>", '<div class="cadres">',
              cadre("face-a-face.html", "Twilight contre Pinkie Pie", "Le duel de mes deux decks."),
              cadre("antiseche.html", "Antisèches", "Une page A4 par deck, à garder à côté de soi."),
              cadre("essai.html", "Main d'essai", "Tire 5 cartes : tu les gardes ou tu les renvoies ?"), "</div>"]
    return "\n".join(corps)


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
{cadre("essai.html", "Main d'essai", "S'entraîner au mulligan avec 8 decks.")}</div>"""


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
    blocs = "".join(f'<details><summary>{e(s["titre"])} ({sum(c["qte"] for c in s["cartes"])})</summary>{grille(s["cartes"], images, details=True)}</details>' for s in d["sections"])
    return (f'\n<h3>La liste (50 cartes)</h3>\n{bouton_copier(texte_deck(d))}<p><a href="analyse.html#chapitre1-{slug}">Voir ses chances et sa courbe dans l\'analyseur</a></p>{blocs}'
            f'<details><summary>Main Character, Scènes et Story</summary>{grille([d["main_character"], d["scene"]], images)}'
            f'{grille([{**c, "nom": c["nom"] if c["nom"].startswith("Étape") else "Étape " + c["nom"]} for c in d["story"]["cartes"]], images, details=True, classe="grille paysage")}</details>')


def deck_json(ref: str) -> dict:
    """« fichier.json » ou « fichier.json#clé »."""
    fichier, _, cle = ref.partition("#")
    d = json.loads((ASSETS / fichier).read_text(encoding="utf-8"))
    return d[cle] if cle else d


def deck_chapitre_1(slug: str) -> dict:
    liste, base = map(deck_json, CHAPITRE_1[slug])
    nom = base["main_character"]["nom"]
    return {**{k: base[k] for k in ("main_character", "scene", "story")}, "titre": f"Deck {nom}", "version": "chapitre 1", "sections": liste["sections"]}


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
            corps.append(f'<details><summary>{titre} ({sum(c["qte"] for c in cs)})</summary>{grille(cs, images, details=True)}</details>')
    corps.append(f'<details><summary>Main Character, Scènes et Story</summary>{grille(de_type("mc") + de_type("scene"), images, details=True)}'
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


def page_antiseche() -> str:
    """Une feuille A4 par section « ## » de files/antiseche.md ; chaque « ### » est un bloc."""
    feuilles = []
    for bloc in (FICHES / "antiseche.md").read_text(encoding="utf-8").split("\n## ")[1:]:
        titre, *parties = bloc.split("\n### ")
        sections = "".join(f"<section><h3>{inline(x.splitlines()[0])}</h3>{markdown(x.split(chr(10), 1)[1])}</section>" for x in parties)
        feuilles.append(f'<article class="feuille antiseche"><h2>{inline(titre.strip())} <small>antisèche</small></h2><div class="colonnes">{sections}</div></article>')
    return ('<h1>Antisèches</h1><p class="sous">Une page A4 par deck. Le détail est dans les guides : <a href="guide-twilight.html">Twilight</a>, '
            '<a href="guide-pinkie-pie.html">Pinkie Pie</a>.</p><p><button type="button" class="imprimer" hidden>🖨️ Imprimer ou enregistrer en PDF</button></p>\n'
            + "\n".join(feuilles))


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
    contenu = "".join(f'<details><summary>Contenu du starter {e(starters[s]["nom"])}</summary>{tableau_cartes(b, True)}</details>' for s, b in boites.items())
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


def tableau_cartes(cartes: list, quantites: bool = False) -> str:
    lignes = "".join(f'<tr>{f"<td>×{c["qte"]}</td>" if quantites else ""}<td><a href="https://ponyrec.net/cards/{c["ponyrec"]}">{e(c["nom"])}</a></td><td>{e(c["num"])}</td>'
                     f'<td>{e(c["cout_insp"])}</td><td>{e(c["effet"]) or "Sans effet"}</td></tr>' for c in cartes)
    return (f'<div class="tableau"><table{"" if quantites else " class=cartes-texte"}><thead><tr>{"<th>Nombre</th>" if quantites else ""}<th>Carte</th><th>Numéro</th><th>Coût/Insp.</th><th>Effet</th></tr></thead>'
            f"<tbody>{lignes}</tbody></table></div>")


def page_cartes(cartes: list) -> str:
    """Toutes les cartes jouables du chapitre 1 en texte : pas d'image, donc page légère."""
    six = ["Twilight Sparkle", "Rainbow Dash", "Applejack", "Fluttershy", "Rarity", "Pinkie Pie"]
    persos = [c for c in cartes if c["type"] == "personnage"]
    groupes = [(n, [c for c in persos if c["nom"] == n]) for n in six]
    groupes += [("Autres personnages", sorted((c for c in persos if c["nom"] not in six), key=lambda c: c["nom"])),
                ("Événements", [c for c in cartes if c["type"] == "evenement"]), ("Objets", [c for c in cartes if c["type"] == "objet"])]
    tri = lambda g: g if g[0] == "Autres personnages" else (g[0], sorted(g[1], key=lambda c: (valeurs(c)[0], c["num"])))
    sections = "".join(f'<section class="groupe-cartes"><h2 id="{identifiant(n)}">{e(n)} <small>({len(cs)})</small></h2>{tableau_cartes(cs)}</section>' for n, cs in map(tri, groupes))
    return f"""<h1>Les cartes en français</h1>
<p class="sous">Les {len(cartes)} personnages, Événements et Objets du premier chapitre : les 6 starters (SD01), Fantasy Wonderland (BP01) et les promos (PR).</p>
<p>Les cartes n'existent qu'en anglais. L'effet est résumé en français : en cas de doute, c'est le texte anglais de la carte qui compte. Touche un nom pour voir la carte sur PonyRec.
<strong>2/4</strong> veut dire coût 2, Inspiration 4. Les mots comme Appear ou Farewell sont dans le <a href="lexique.html">lexique</a>, les Scènes et les histoires sur <a href="stories-scenes.html">leur page</a>.</p>
<form class="recherche" role="search" hidden><label for="q">Chercher :</label><input id="q" type="search" placeholder="pioche, Gummy, BP01-CR…" autocomplete="off"><output aria-live="polite"></output></form>
{sommaire([(identifiant(n), n) for n, _ in groupes])}
{sections}"""


def page_mentions() -> str:
    """Mentions légales et vie privée. À revoir si l'hébergeur, le domaine ou un service externe change."""
    return """<h1>Mentions légales et vie privée</h1>
<p class="sous">En bref : pas de compte, pas de publicité, pas de mesure d'audience, pas de cookie.</p>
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
<li><strong>YouTube (Google)</strong> n'est contacté que si tu lances une vidéo de la page <a href="videos.html">Vidéos</a>. Le lecteur est en mode « nocookie », et YouTube sait alors que tu viens de ce site.</li></ul>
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
{cadre("cartes.html", "Les cartes en français", "Les effets des starters et de Fantasy Wonderland, avec une recherche.")}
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
<h2>Le coin d'Alexandre</h2>
<p>Je m'appelle Alexandre, je joue Twilight Sparkle et Pinkie Pie. <a href="decks.html">Mes decks, mes guides et mes cartes à échanger</a> ont leur rubrique.</p>
<p>Dernière mise à jour : {maj}.</p>"""


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    decks = [(slug, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for slug, f in DECKS]
    listes = [(ancre, titre, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for f, ancre, titre in ECHANGES]
    extensions = json.loads((ASSETS / "extensions.json").read_text(encoding="utf-8"))
    poneys = json.loads((ASSETS / "listes-tournoi.json").read_text(encoding="utf-8"))
    essais = [(cle, nom, deck_json(f)) for cle, nom, f in ESSAIS]
    lire = lambda f: json.loads((ASSETS / f).read_text(encoding="utf-8"))
    cartes_1, starters, stories, meta = map(lire, ("cartes-chapitre1.json", "starters.json", "stories.json", "meta.json"))
    chapitre_1 = [deck_chapitre_1(s) for s in CHAPITRE_1]
    images = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    manquants = sorted(i for i in ids_utilises([d for _, d in decks] + chapitre_1, [l for _, _, l in listes] + extensions
                                                      + list(poneys.values()) + [{"cartes": cartes_deck(d)} for d in [*(x for _, x in decks), *(x for _, _, x in essais), *chapitre_1]]) if str(i) not in images)

    fichiers = ["index.html", "decks.html", *[f"{s}.html" for s, _ in decks], "strategie.html", *[f"poney-{s}.html" for s in poneys],
                "essai.html", "antiseche.html", "essai.js", "echanges.html", "aide-de-jeu.html", "cartes.html", "mentions.html", "videos.html",
                *[f"{s}.html" for s, _ in OUTILS], *[f"outil-{s}.js" for s, _ in OUTILS],
                *[f"{s}.html" for s, _, _ in PAGES_MD], "sitemap.xml", "style.css", "site.js",
                "manifest.webmanifest", *ICONES, "sw.js"]
    for i in manquants:
        print(f"adresse d'image à lire : https://ponyrec.net/cards/{i}")
    print(f"écriture : {', '.join('docs/' + f for f in fichiers)}" + (", assets/ponyrec-images.json" if manquants else ""))
    if a.dry_run:
        print("(simulation : rien n'a été demandé à PonyRec ni écrit)")
        return

    with ThreadPoolExecutor(6) as pool:                          # quelques fiches à la fois, pour ne pas charger PonyRec
        images.update(zip(map(str, manquants), pool.map(url_image, manquants)))
    if manquants:
        CACHE.write_text(json.dumps(dict(sorted(images.items(), key=lambda x: int(x[0]))), indent=1) + "\n", encoding="utf-8")

    maj = datetime.date.today().strftime("%d/%m/%Y")
    DOCS.mkdir(exist_ok=True)
    (DOCS / "style.css").write_text(CSS, encoding="utf-8")
    (DOCS / "site.js").write_text(JS, encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")       # GitHub Pages sert les fichiers tels quels
    (DOCS / "index.html").write_text(page("Accueil", "index.html", page_accueil(maj), maj), encoding="utf-8")
    for slug, d in decks:
        (DOCS / f"{slug}.html").write_text(page(d["titre"], f"{slug}.html", page_deck(slug, d, images), maj, d["resume"]), encoding="utf-8")
    (DOCS / "essai.js").write_text((ASSETS / "essai.js").read_text(encoding="utf-8"), encoding="utf-8")
    for s, _ in OUTILS:
        (DOCS / f"outil-{s}.js").write_text((ASSETS / f"outil-{s}.js").read_text(encoding="utf-8"), encoding="utf-8")
    references = [(f"chapitre1-{s}", f'{d["main_character"]["nom"]}, chapitre 1', d) for s, d in zip(CHAPITRE_1, chapitre_1)]
    (DOCS / "sitemap.xml").write_text(plan_du_site(fichiers), encoding="utf-8")
    for f, titre, corps in [("decks.html", "Le coin d'Alexandre", page_decks(decks)), ("strategie.html", "Les guides de deck", page_strategie(poneys)),
                            ("cartes.html", "Les cartes en français", page_cartes(cartes_1)), ("mentions.html", "Mentions légales", page_mentions()),
                            ("videos.html", "Tournois en vidéo", page_videos(lire("videos.json"), poneys, lire("mini-videos.json") if (ASSETS / "mini-videos.json").exists() else [])),
                            *((f"{s}.html", n, page_outil(s, n, donnees_analyse(cartes_1, stories, poneys, references, extensions) if s == "analyse" else None)) for s, n in OUTILS),
                            ("essai.html", "Main d'essai", page_essai(essais, images)), ("antiseche.html", "Antisèches", page_antiseche())]:
        (DOCS / f).write_text(page(titre, f, corps, maj), encoding="utf-8")
    for slug, v in poneys.items():
        (DOCS / f"poney-{slug}.html").write_text(page(f'Deck {v["nom"]}', f"poney-{slug}.html", page_poney(slug, v, images), maj,
                                                      f'Deck {v["nom"]} au My Little Pony TCG : main de départ, déroulé, erreurs, comment le battre, liste de tournoi'
                                                      + (" et version chapitre 1." if slug in CHAPITRE_1 else "."), f'Deck {v["nom"]} : guide et decklist – My Little Pony TCG'), encoding="utf-8")
    (DOCS / "echanges.html").write_text(page("Échanges", "echanges.html", page_echanges(listes, images), maj), encoding="utf-8")
    (DOCS / "aide-de-jeu.html").write_text(page("Aide de jeu", "aide-de-jeu.html", page_aide(), maj), encoding="utf-8")
    blocs = {**blocs_meta(meta, poneys), **blocs_cartes({c["num"]: c for c in cartes_1}, starters, stories, poneys, images)}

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
        (DOCS / f"{slug}.html").write_text(page(titre, f"{slug}.html", corps, maj), encoding="utf-8")
    for f in ICONES:
        (DOCS / f).write_bytes((ASSETS / f).read_bytes())
    (DOCS / "manifest.webmanifest").write_text(json.dumps(MANIFESTE, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # En dernier : la liste des fichiers gardés hors ligne, avec leur empreinte (tout sauf les vidéos et le plan du site)
    gardes = {f: hashlib.sha256((DOCS / f).read_bytes()).hexdigest()[:8] for f in fichiers if f not in ("sitemap.xml", "sw.js")}
    modele = (ASSETS / "sw.js").read_text(encoding="utf-8")
    liste = json.dumps(gardes, separators=(",", ":"))
    (DOCS / "sw.js").write_text(modele.replace("__FICHIERS__", liste).replace("__VERSION__", empreinte(modele + liste)), encoding="utf-8")
    print(f"ok : {DOCS}/index.html")


if __name__ == "__main__":
    main()
