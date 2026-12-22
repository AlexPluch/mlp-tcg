#!/usr/bin/env python3
"""site.py — génère le mini-site statique du projet dans docs/ (servi par GitHub Pages).

Usage : python3 -I site.py [--dry-run]

Étapes :
  1. lit les decklists (assets/deck-*.json), les listes wanted / trade (assets/*.json)
     les fiches Markdown (files/*.md), l'aide de jeu (assets/aide-de-jeu.html)
     les cartes repérées dans les extensions (assets/extensions.json),
     les listes de tournoi des 6 poneys (assets/listes-tournoi.json) et la main d'essai (assets/essai.js) ;
  2. complète le cache assets/ponyrec-images.json : pour chaque ID PonyRec sans adresse d'image,
     lit la balise og:image de https://ponyrec.net/cards/<id> (aucune image n'est téléchargée) ;
  3. écrit docs/*.html, docs/style.css et docs/site.js (aperçu des cartes en grand, copie des listes).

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
import urllib.request
from concurrent.futures import ThreadPoolExecutor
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
# Decks de la page « Main d'essai » : (clé, libellé, fichier)
ESSAIS = [("twilight", "Twilight v1.1", "deck-twilight.json"), ("twilight-v2", "Twilight v2", "deck-twilight-v2.json"),
          ("pinkie-pie", "Pinkie Pie v1", "deck-pinkie-pie.json"), ("pinkie-pie-v2", "Pinkie Pie v2", "deck-pinkie-pie-v2.json")]
PAGES_MD = [("debuter", "debuter.md", "Débuter"), ("faq", "faq.md", "Questions fréquentes"),
            ("regles", "regles.md", "Règles"), ("extensions", "extensions.md", "Extensions"),
            ("ressources", "ressources.md", "Ressources"), ("ecole", "ecole.md", "École de stratégie"),
            ("face-a-face", "face-a-face.md", "Twilight contre Pinkie Pie"),
            ("guide-twilight", "guide-twilight.md", "Guide : jouer Twilight Sparkle"),
            ("guide-pinkie-pie", "guide-pinkie-pie.md", "Guide : jouer Pinkie Pie")]
# pages longues : sommaire des sections « ## »
SOMMAIRES = {"faq", "regles", "extensions", "ressources", "ecole", "face-a-face", "guide-twilight", "guide-pinkie-pie"}
# Menu : (page d'entrée, nom, pages de la 2e ligne). La page d'entrée est aussi la première du sous-menu.
MENU = [("index.html", "Accueil", []),
        ("decks.html", "Decks", [("decks.html", "Nos decks"), ("twilight.html", "Twilight"), ("guide-twilight.html", "Guide Twilight"),
                                 ("pinkie-pie.html", "Pinkie Pie"), ("guide-pinkie-pie.html", "Guide Pinkie Pie"),
                                 ("essai.html", "Main d'essai"), ("antiseche.html", "Antisèches")]),
        ("strategie.html", "Stratégie", [("strategie.html", "Les 6 poneys"), ("ecole.html", "École"), ("face-a-face.html", "Twilight contre Pinkie")]),
        ("debuter.html", "Apprendre", [("debuter.html", "Débuter"), ("aide-de-jeu.html", "Aide de jeu"), ("regles.html", "Règles"), ("faq.html", "FAQ")]),
        ("echanges.html", "Échanges", []),
        ("ressources.html", "Ressources", [("ressources.html", "Ressources"), ("extensions.html", "Extensions")])]

SITE = "https://alexpluch.github.io/mlp-tcg/"
# Texte de l'aperçu quand on colle un lien dans Discord (balises og:)
DESCRIPTIONS = {
    "index.html": "Nos decks, nos échanges et tout pour apprendre le My Little Pony Card Game de Kayou.",
    "echanges.html": "Les cartes que je cherche et celles que j'échange, avec les visuels.",
    "debuter.html": "Jamais joué ? Le jeu en 3 phrases, ta première partie pas à pas et quel deck prendre.",
    "aide-de-jeu.html": "Les règles en 2 pages A4 avec des schémas, à imprimer ou à lire sur téléphone.",
    "regles.html": "Les règles détaillées en français, avec les numéros du règlement officiel.",
    "faq.html": "Les réponses aux questions qu'on se pose en jouant, vérifiées dans le règlement officiel.",
    "extensions.html": "Les extensions sorties en anglais, et les cartes à viser pour nos decks.",
    "decks.html": "Nos decks Twilight et Pinkie Pie : listes, guides, main d'essai et antisèches à imprimer.",
    "guide-twilight.html": "Main de départ, premiers tours, erreurs fréquentes : comment jouer le deck Twilight.",
    "guide-pinkie-pie.html": "Main de départ, premiers tours, Objets, erreurs fréquentes : comment jouer le deck Pinkie Pie.",
    "essai.html": "Tire 5 cartes, garde-les ou fais un mulligan, et vois si ta main est jouable.",
    "antiseche.html": "Une page A4 par deck, à garder à côté de soi pendant la partie.",
    "strategie.html": "Les 6 poneys : comment chacun gagne, une liste de tournoi, et comment le battre.",
    "ecole.html": "Six leçons courtes avec exercices : couloirs, Promote ou Intervene, Inspo Boost, mulligan, construction.",
    "face-a-face.html": "Le duel de nos deux decks : ce que chacun doit viser et éviter.",
    "ressources.html": "Vidéos, guides, outils et decklists de tournoi.",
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
                out.append(f"<h{n + 1}{ident}>{inline(m.group(2))}</h{n + 1}>")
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
        visuel = f'<img src="{e(images[str(pid)])}" alt="{e(c["nom"])} {e(c["num"])}" loading="lazy">'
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


def page(titre: str, actif: str, corps: str, maj: str, description: str = "") -> str:
    # Une fiche de poney se range sous « Les 6 poneys »
    onglet = "strategie.html" if actif.startswith("poney-") else actif
    entree, nom, sous_pages = next(m for m in MENU if onglet == m[0] or onglet in dict(m[2]))
    menu = liens_menu([m[:2] for m in MENU], entree)
    sous_menu = f'<nav class="sous-menu" aria-label="{e(nom)}">{liens_menu(sous_pages, onglet)}</nav>\n' if sous_pages else ""
    description = e(description or DESCRIPTIONS[actif])
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{e(titre)} – MLP TCG entre amis</title>
<meta name="description" content="{description}">
<meta property="og:site_name" content="MLP TCG entre amis">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{SITE}{"" if actif == "index.html" else actif}">
<meta name="theme-color" content="#ff4081">
<link rel="stylesheet" href="style.css?v={empreinte(CSS)}">
<script src="site.js?v={empreinte(JS)}" defer></script>
</head><body>
<header><div class="marque">🦄 MLP TCG entre amis</div><nav>{menu}</nav></header>
<main>
{sous_menu}{corps}
</main>
<footer>Mis à jour le {maj} · Site de fan, non officiel. My Little Pony © Hasbro ; jeu de cartes © Kayou.
Visuels affichés depuis <a href="https://ponyrec.net/">PonyRec</a>, textes vérifiés sur le
<a href="https://kayoumylittleponycardgame.miraheze.org/">wiki fan</a>.</footer>
</body></html>
"""


CSS = """* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, "DejaVu Sans", Arial, sans-serif; background: #2b1f3d; color: #f4eefa; line-height: 1.5; }
header { background: #1e1530; padding: 12px 20px; display: flex; flex-wrap: wrap; gap: 8px 24px; align-items: center; position: sticky; top: 0; z-index: 2; }
.marque { font-weight: bold; font-size: 20px; color: #f3c4ff; }
nav { display: flex; flex-wrap: wrap; gap: 6px; }
nav a { color: #d9cbe6; text-decoration: none; padding: 4px 10px; border-radius: 14px; }
nav a:hover, nav a.actif { background: #ff4081; color: #fff; }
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
.visuel img { width: 100%; height: 100%; object-fit: contain; border-radius: 8px; display: block; box-shadow: 0 4px 12px #0008; }
.sans-visuel { height: 100%; border-radius: 8px; border: 2px dashed #8a6fb0; background: #3a2a55; display: flex; flex-direction: column;
               align-items: center; justify-content: center; text-align: center; padding: 8px; gap: 4px; }
.sans-visuel span { font-weight: bold; }
.sans-visuel small { color: #d9cbe6; font-size: 12px; }
.qte { position: absolute; top: -8px; right: -8px; background: #ff4081; color: #fff; font-weight: bold; font-size: 17px;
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
main > h4 + p { margin-top: 4px; max-width: 75ch; }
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
.sous-menu { border-bottom: 2px solid #4a3866; padding-bottom: 10px; margin-bottom: 16px; }
.sommaire { display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0; }
.sommaire a { background: #3a2a55; color: #f4eefa; text-decoration: none; padding: 5px 12px; border-radius: 14px; font-size: 14px; }
.sommaire a:hover { background: #ff4081; }
h2, h3, details { scroll-margin-top: 80px; }
button { font: inherit; color: #fff; background: #c2185b; border: 0; border-radius: 8px; padding: 8px 14px; cursor: pointer; }
button:hover { background: #ad1457; }
button:focus-visible, a:focus-visible, summary:focus-visible { outline: 3px solid #8fd3ff; outline-offset: 2px; }
[hidden] { display: none !important; }
details { background: #33244b; border-radius: 10px; padding: 12px 16px; margin: 14px 0; }
summary { cursor: pointer; font-weight: bold; font-size: 18px; color: #f3c4ff; }
#apercu { border: 0; border-radius: 14px; background: #1e1530; color: #f4eefa; padding: 16px; max-width: min(94vw, 720px); max-height: 94vh; text-align: center; }
#apercu::backdrop { background: #000c; }
#apercu img { display: block; max-width: 100%; max-height: 68vh; margin: 0 auto 10px; border-radius: 12px; }
#apercu p { margin: 4px 0; }
.commandes { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; align-items: center; margin-top: 12px; }
@media (max-width: 700px) { header { position: static; padding: 12px 14px; } header nav { gap: 4px 0; } header nav a { padding: 4px 9px; font-size: .94em; } h2, h3, details { scroll-margin-top: 12px; } }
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
  header, footer, .sous-menu, h1, .sous, p:has(> button) { display: none !important; }
  body { background: #fff; color: #111; } main { padding: 0; max-width: none; }
  .feuille { padding: 0; margin: 0; max-width: none; border-radius: 0; padding-right: 2px; font-size: 12px; line-height: 1.35; break-after: page; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  .feuille:last-child { break-after: auto; }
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
    corps = ["<h1>Échanges</h1>", '<p class="sous">Les cartes que je cherche pour mes 2 decks, et celles que je propose. '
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
    corps = ["<h1>Nos decks</h1>", '<p class="sous">Les deux decks montés, avec un guide pour chacun.</p>', '<div class="cadres">']
    for slug, d in decks:
        corps.append(f'<div class="cadre"><h3><a href="{slug}.html">{e(d["titre"])}</a> ({e(d["version"])})</h3><p>{e(d["resume"])}</p>'
                     f'<p>Story : {e(d["story"]["nom"])}</p><p><a href="guide-{slug}.html">Guide du deck</a></p></div>')
    corps += ["</div>", "<h2>S'entraîner et jouer</h2>", '<div class="cadres">',
              cadre("essai.html", "Main d'essai", "Tire 5 cartes : tu les gardes ou tu les renvoies ?"),
              cadre("antiseche.html", "Antisèches", "Une page A4 par deck, à garder à côté de soi."),
              cadre("face-a-face.html", "Twilight contre Pinkie Pie", "Le duel de nos deux decks."), "</div>"]
    return "\n".join(corps)


def page_strategie(poneys: dict) -> str:
    fiches = "".join(cadre(f"poney-{slug}.html", v["nom"], markdown_intro(slug)) for slug, v in poneys.items())
    lignes = "".join(f'<tr><td><a href="poney-{slug}.html">{e(v["nom"])}</a></td><td>{e(v["part"])}</td></tr>' for slug, v in poneys.items())
    return f"""<h1>Stratégie</h1>
<p class="sous">Apprendre à mieux jouer, et connaître les decks qu'on aura en face.</p>
<div class="cadres">{cadre("ecole.html", "École de stratégie", "Six leçons courtes, avec des exercices.")}
{cadre("face-a-face.html", "Twilight contre Pinkie Pie", "Ce que chacun doit viser dans nos parties.")}
{cadre("essai.html", "Main d'essai", "S'entraîner au mulligan.")}</div>
<h2 id="poneys">Les 6 poneys</h2>
<p>Pour chacun : comment il gagne, comment le battre avec Twilight ou Pinkie Pie, et une liste de tournoi.</p>
<div class="cadres">{fiches}</div>
<h2>Lesquels voit-on en tournoi ?</h2>
<div class="tableau"><table><thead><tr><th>Poney</th><th>Part des decks</th></tr></thead><tbody>{lignes}</tbody></table></div>
<p>34 decks relevés en décembre 2026 par <a href="https://dreamtcg.vercel.app/topdecks/">DreamTCG</a>, surtout en Thaïlande.
Ces decks jouent des extensions que nous n'avons pas encore.</p>"""


def fiche_poney(slug: str) -> str:
    return (FICHES / f"poney-{slug}.md").read_text(encoding="utf-8")


def markdown_intro(slug: str) -> str:
    """Premier paragraphe de la fiche, sans gras ni lien."""
    intro = fiche_poney(slug).split("\n\n")[1].replace("**", "")
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", intro).strip()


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
    corps = [f'<h1>{e(v["nom"])}</h1>', markdown(intro), sommaire([liens[0], ("cles", "Cartes clés"), *liens[1:], ("liste", "Liste de tournoi")]),
             '<p class="sous">La liste, les résultats et les textes des cartes sont sourcés. « Comment gagner » et « comment battre » sont une analyse '
             "à partir de ces textes et des règles, pas encore testée en partie.</p>"]
    gagne, *autres = ("## " + suite).split("\n## ")
    corps += [markdown(gagne), '<h2 id="cles">Cartes clés</h2>', grille([{k: x for k, x in cartes[n].items() if k != "qte"} for n in v["cles"]], images, details=True),
              *[markdown("## " + a) for a in autres],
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


def page_accueil(decks: list, maj: str) -> str:
    cadres = "".join(cadre(f"{slug}.html", d["titre"], f'{d["resume"]} Version {d["version"]}.') for slug, d in decks)
    return f"""<h1>MLP TCG entre amis</h1>
<p class="sous">Nos decks, nos échanges et comment mieux jouer au My Little Pony Card Game de Kayou (VO anglaise).</p>
<p class="bandeau"><strong>Jamais joué ?</strong> Commence par <a href="debuter.html">Débuter</a> : le jeu en 3 phrases et ta première partie pas à pas.</p>
<h2>Mieux jouer</h2>
<div class="cadres">
{cadre("ecole.html", "École de stratégie", "Six leçons courtes, avec des exercices.")}
{cadre("strategie.html", "Les 6 poneys", "Comment chacun gagne, et comment le battre.")}
{cadre("face-a-face.html", "Twilight contre Pinkie Pie", "Le duel de nos deux decks.")}
{cadre("essai.html", "Main d'essai", "Tire 5 cartes : garder ou mulligan ?")}
</div>
<h2>Nos decks et nos cartes</h2>
<div class="cadres">{cadres}
{cadre("antiseche.html", "Antisèches", "Une page A4 par deck, à imprimer.")}
{cadre("echanges.html", "Échanges", "Cartes recherchées et cartes à échanger, avec les visuels.")}
</div>
<h2>Apprendre les règles</h2>
<div class="cadres">
{cadre("aide-de-jeu.html", "Aide de jeu", "2 pages à imprimer, avec des schémas.")}
{cadre("faq.html", "Questions fréquentes", "Les réponses aux doutes qu'on a en pleine partie.")}
{cadre("regles.html", "Règles", "Le détail, avec les numéros du règlement officiel.")}
{cadre("extensions.html", "Extensions", "Ce qui est sorti en anglais, et les cartes à viser.")}
{cadre("ressources.html", "Ressources", "Outils, vidéos, guides et decklists de tournoi.")}
</div>
<p>Dernière mise à jour : {maj}.</p>"""


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    decks = [(slug, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for slug, f in DECKS]
    listes = [(ancre, titre, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for f, ancre, titre in ECHANGES]
    extensions = json.loads((ASSETS / "extensions.json").read_text(encoding="utf-8"))
    poneys = json.loads((ASSETS / "listes-tournoi.json").read_text(encoding="utf-8"))
    essais = [(cle, nom, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for cle, nom, f in ESSAIS]
    images = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    manquants = sorted(i for i in ids_utilises([d for _, d in decks], [l for _, _, l in listes] + extensions
                                                      + list(poneys.values()) + [{"cartes": cartes_deck(d)} for d in [*(x for _, x in decks), *(x for _, _, x in essais)]]) if str(i) not in images)

    fichiers = ["index.html", "decks.html", *[f"{s}.html" for s, _ in decks], "strategie.html", *[f"poney-{s}.html" for s in poneys],
                "essai.html", "antiseche.html", "essai.js", "echanges.html", "aide-de-jeu.html", *[f"{s}.html" for s, _, _ in PAGES_MD], "style.css", "site.js"]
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
    (DOCS / "index.html").write_text(page("Accueil", "index.html", page_accueil(decks, maj), maj), encoding="utf-8")
    for slug, d in decks:
        (DOCS / f"{slug}.html").write_text(page(d["titre"], f"{slug}.html", page_deck(slug, d, images), maj, d["resume"]), encoding="utf-8")
    (DOCS / "essai.js").write_text((ASSETS / "essai.js").read_text(encoding="utf-8"), encoding="utf-8")
    for f, titre, corps in [("decks.html", "Nos decks", page_decks(decks)), ("strategie.html", "Stratégie", page_strategie(poneys)),
                            ("essai.html", "Main d'essai", page_essai(essais, images)), ("antiseche.html", "Antisèches", page_antiseche())]:
        (DOCS / f).write_text(page(titre, f, corps, maj), encoding="utf-8")
    for slug, v in poneys.items():
        (DOCS / f"poney-{slug}.html").write_text(page(v["nom"], f"poney-{slug}.html", page_poney(slug, v, images), maj,
                                                      f'{v["nom"]} : comment elle gagne, comment la battre, et une liste de tournoi.'), encoding="utf-8")
    (DOCS / "echanges.html").write_text(page("Échanges", "echanges.html", page_echanges(listes, images), maj), encoding="utf-8")
    (DOCS / "aide-de-jeu.html").write_text(page("Aide de jeu", "aide-de-jeu.html", page_aide(), maj), encoding="utf-8")
    for slug, f, titre in PAGES_MD:
        md = (FICHES / f).read_text(encoding="utf-8")
        liens = [(identifiant(t), t) for t in re.findall(r"^## (.*)", md, re.M)] if slug in SOMMAIRES else []
        ajout = ""
        if slug == "extensions":
            liens += [(g["ancre"], g["titre"]) for g in extensions]
            ajout = "\n" + cartes_extensions(extensions, images)
        corps = f"<h1>{e(titre)}</h1>\n" + (sommaire(liens) if liens else "") + markdown(md) + ajout
        (DOCS / f"{slug}.html").write_text(page(titre, f"{slug}.html", corps, maj), encoding="utf-8")
    print(f"ok : {DOCS}/index.html")


if __name__ == "__main__":
    main()
