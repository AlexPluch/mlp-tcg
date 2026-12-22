#!/usr/bin/env python3
"""site.py — génère le mini-site statique du projet dans docs/ (servi par GitHub Pages).

Usage : python3 -I site.py [--dry-run]

Étapes :
  1. lit les decklists (assets/deck-*.json), les listes wanted / trade (assets/*.json)
     les fiches Markdown (files/*.md), l'aide de jeu (assets/aide-de-jeu.html)
     et les cartes repérées dans les extensions (assets/extensions.json) ;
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
PAGES_MD = [("debuter", "debuter.md", "Débuter"), ("faq", "faq.md", "Questions fréquentes"),
            ("regles", "regles.md", "Règles"), ("extensions", "extensions.md", "Extensions"),
            ("ressources", "ressources.md", "Ressources")]
SOMMAIRES = {"faq", "regles", "extensions", "ressources"}                    # pages longues : sommaire des sections « ## »
MENU = [("index.html", "Accueil"), ("twilight.html", "Twilight"), ("pinkie-pie.html", "Pinkie Pie"),
        ("echanges.html", "Échanges"), ("extensions.html", "Extensions"), ("debuter.html", "Apprendre"), ("ressources.html", "Ressources")]
# Pages regroupées sous « Apprendre » (2e ligne de menu)
APPRENDRE = [("debuter.html", "Débuter"), ("aide-de-jeu.html", "Aide de jeu"), ("regles.html", "Règles"), ("faq.html", "FAQ")]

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


def ids_utilises(decks: list, listes: list) -> set:
    ids = set()
    for d in decks:
        for c in [d["main_character"], d["scene"], *d["story"]["cartes"]] + [x for s in d["sections"] for x in s["cartes"]]:
            if c.get("ponyrec"):
                ids.add(c["ponyrec"])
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
        while i < len(lignes) and lignes[i].strip() and not re.match(r"(#{1,4} |\s*\||\s*(-|\d+\.) )", lignes[i]):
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
    apprendre = actif in dict(APPRENDRE)
    menu = liens_menu(MENU, "debuter.html" if apprendre else actif)
    sous_menu = f'<nav class="sous-menu" aria-label="Apprendre à jouer">{liens_menu(APPRENDRE, actif)}</nav>\n' if apprendre else ""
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
@media (max-width: 700px) { .colonnes { grid-template-columns: 1fr; } .feuille { padding: 14px; } .feuille .phases { grid-template-columns: 1fr; } }
@page { size: A4; margin: 10mm; }
@media print {
  header, footer, .sous-menu, h1, .sous, p:has(> button) { display: none !important; }
  body { background: #fff; color: #111; } main { padding: 0; max-width: none; }
  .feuille { padding: 0; margin: 0; max-width: none; border-radius: 0; padding-right: 2px; font-size: 12px; line-height: 1.35; break-after: page; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  .feuille:last-child { break-after: auto; }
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


def page_deck(d: dict, images: dict) -> str:
    md = (RACINE / d["fiche"]).read_text(encoding="utf-8")
    conseils = section(md, "Conseils de jeu")
    plan = md[md.find("**Plan de jeu"):md.find("\n## ")]
    if not conseils or not plan.startswith("**Plan de jeu"):
        sys.exit(f'{d["fiche"]} : il manque « **Plan de jeu » ou la section « Conseils de jeu »')
    # « **Plan de jeu :** une courbe… » → « Une courbe… » : le titre de la page le dit déjà
    sans_etiquette = re.sub(r"^\*\*Plan de jeu : ?(\*\* )?(\w)", lambda m: ("" if m.group(1) else "**") + m.group(2).upper(), plan)
    replis = [(ancre, titre, texte) for debut, ancre, titre in REPLIS if (texte := section(md, debut))]
    total = sum(c["qte"] for s in d["sections"] for c in s["cartes"])
    corps = [f'<h1>{e(d["titre"])} <small>({e(d["version"])})</small></h1>', f'<p class="sous">{e(d["resume"])}</p>',
             sommaire([("plan", "Plan de jeu"), ("conseils", "Conseils"), ("decklist", "Decklist"), *[(a, t) for a, t, _ in replis]]),
             '<h2 id="plan">Plan de jeu</h2>', markdown(sans_etiquette),
             '<h2 id="conseils">Conseils de jeu</h2>', markdown(conseils),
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


def page_accueil(decks: list, maj: str) -> str:
    cadres = "".join(f'<div class="cadre"><h3><a href="{slug}.html">{e(d["titre"])}</a></h3><p>{e(d["resume"])}</p>'
                     f'<p>Version {e(d["version"])} · Story {e(d["story"]["nom"])}</p></div>' for slug, d in decks)
    return f"""<h1>MLP TCG entre amis</h1>
<p class="sous">Nos decks, nos échanges et ce qu'on apprend sur le My Little Pony Card Game de Kayou (VO anglaise).</p>
<p class="bandeau"><strong>Jamais joué ?</strong> Commence par <a href="debuter.html">Débuter</a> : le jeu en 3 phrases et ta première partie pas à pas.</p>
<h2>Apprendre à jouer</h2>
<div class="cadres">
<div class="cadre"><h3><a href="aide-de-jeu.html">Aide de jeu</a></h3><p>2 pages à imprimer, avec des schémas.</p></div>
<div class="cadre"><h3><a href="faq.html">Questions fréquentes</a></h3><p>Les réponses aux doutes qu'on a en pleine partie.</p></div>
<div class="cadre"><h3><a href="regles.html">Règles</a></h3><p>Le détail, avec le vocabulaire et les numéros du règlement officiel.</p></div>
</div>
<h2>Nos decks et nos cartes</h2>
<div class="cadres">{cadres}
<div class="cadre"><h3><a href="echanges.html">Échanges</a></h3><p>Cartes recherchées et cartes à échanger, avec les visuels.</p></div>
<div class="cadre"><h3><a href="extensions.html">Extensions</a></h3><p>Ce qui est sorti en anglais, et les cartes à viser pour nos decks.</p></div>
<div class="cadre"><h3><a href="ressources.html">Ressources</a></h3><p>Outils, vidéos, guides et ce que disent les listes de tournoi.</p></div>
</div>
<p>Dernière mise à jour : {maj}.</p>"""


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    decks = [(slug, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for slug, f in DECKS]
    listes = [(ancre, titre, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for f, ancre, titre in ECHANGES]
    extensions = json.loads((ASSETS / "extensions.json").read_text(encoding="utf-8"))
    images = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    manquants = sorted(i for i in ids_utilises([d for _, d in decks], [l for _, _, l in listes] + extensions) if str(i) not in images)

    fichiers = ["index.html", *[f"{s}.html" for s, _ in decks], "echanges.html", "aide-de-jeu.html", *[f"{s}.html" for s, _, _ in PAGES_MD], "style.css", "site.js"]
    for i in manquants:
        print(f"adresse d'image à lire : https://ponyrec.net/cards/{i}")
    print(f"écriture : {', '.join('docs/' + f for f in fichiers)}" + (", assets/ponyrec-images.json" if manquants else ""))
    if a.dry_run:
        print("(simulation : rien n'a été demandé à PonyRec ni écrit)")
        return

    for i in manquants:
        images[str(i)] = url_image(i)
    if manquants:
        CACHE.write_text(json.dumps(dict(sorted(images.items(), key=lambda x: int(x[0]))), indent=1) + "\n", encoding="utf-8")

    maj = datetime.date.today().strftime("%d/%m/%Y")
    DOCS.mkdir(exist_ok=True)
    (DOCS / "style.css").write_text(CSS, encoding="utf-8")
    (DOCS / "site.js").write_text(JS, encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")       # GitHub Pages sert les fichiers tels quels
    (DOCS / "index.html").write_text(page("Accueil", "index.html", page_accueil(decks, maj), maj), encoding="utf-8")
    for slug, d in decks:
        (DOCS / f"{slug}.html").write_text(page(d["titre"], f"{slug}.html", page_deck(d, images), maj, d["resume"]), encoding="utf-8")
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
