#!/usr/bin/env python3
"""site.py — génère le mini-site statique du projet dans docs/ (servi par GitHub Pages).

Usage : python3 -I site.py [--dry-run]

Étapes :
  1. lit les decklists (assets/deck-*.json), les listes wanted / trade (assets/*.json)
     et les fiches Markdown (files/*.md) ;
  2. complète le cache assets/ponyrec-images.json : pour chaque ID PonyRec sans adresse d'image,
     lit la balise og:image de https://ponyrec.net/cards/<id> (aucune image n'est téléchargée) ;
  3. écrit docs/*.html et docs/style.css.

Les visuels Kayou/Hasbro ne sont jamais copiés dans docs/ : les pages les affichent depuis PonyRec.
--dry-run : affiche les adresses qui seraient demandées à PonyRec et les fichiers qui seraient écrits.
Python stdlib uniquement.
"""
import argparse
import datetime
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent
ASSETS = RACINE / "assets"
FICHES = RACINE / "files"
DOCS = RACINE / "docs"
CACHE = ASSETS / "ponyrec-images.json"
UA = {"User-Agent": "Mozilla/5.0 (mlp-tcg site.py)"}

DECKS = [("twilight", "deck-twilight.json"), ("pinkie-pie", "deck-pinkie-pie.json")]
ECHANGES = ["wanted-twilight.json", "wanted-pinkie-pie.json", "trade.json", "trade-communes.json"]
PAGES_MD = [("regles", "regles.md", "Règles"), ("ressources", "ressources.md", "Ressources")]
MENU = [("index.html", "Accueil"), ("twilight.html", "Deck Twilight"), ("pinkie-pie.html", "Deck Pinkie Pie"),
        ("echanges.html", "Échanges"), ("regles.html", "Règles"), ("ressources.html", "Ressources")]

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
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r'(?<!href=")(?<!">)(https?://[^\s<)|]+)', r'<a href="\1">\1</a>', t)
    return t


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
                out.append(f"<h{n + 1}>{inline(m.group(2))}</h{n + 1}>")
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


# ---------- Rendu des cartes ----------

def tuile(c: dict, images: dict, details: bool = False) -> str:
    pid = c.get("ponyrec")
    qte = f'<span class="qte">×{c["qte"]}</span>' if c.get("qte", 1) > 1 or details else ""
    if pid and str(pid) in images:
        visuel = f'<img src="{e(images[str(pid)])}" alt="{e(c["nom"])} {e(c["num"])}" loading="lazy">'
        visuel = f'<a href="https://ponyrec.net/cards/{pid}" title="Voir sur PonyRec">{visuel}</a>'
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


def page(titre: str, actif: str, corps: str, maj: str) -> str:
    menu = "".join(f'<a href="{f}"{" class=actif" if f == actif else ""}>{e(n)}</a>' for f, n in MENU)
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{e(titre)} – MLP TCG entre amis</title>
<link rel="stylesheet" href="style.css">
</head><body>
<header><div class="marque">🦄 MLP TCG entre amis</div><nav>{menu}</nav></header>
<main>
{corps}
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
main { max-width: 1200px; margin: 0 auto; padding: 20px; }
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
footer { text-align: center; color: #a898bd; font-size: 13px; padding: 30px 20px; }
"""


def page_deck(d: dict, images: dict) -> str:
    n = {s["titre"]: sum(c["qte"] for c in s["cartes"]) for s in d["sections"]}
    corps = [f'<h1>{e(d["titre"])} <small>({e(d["version"])})</small></h1>', f'<p class="sous">{e(d["resume"])}</p>',
             '<h2>Main Character, Story et Scènes</h2>',
             grille([d["main_character"], d["scene"]], images),
             f'<p>Story : <strong>{e(d["story"]["nom"])}</strong> (étapes I à IV). Scene Deck : 15 × {e(d["scene"]["nom"])}.</p>',
             grille([{**c, "nom": f'Étape {c["nom"]}'} for c in d["story"]["cartes"]], images, classe="grille paysage")]
    for s in d["sections"]:
        corps += [f'<h2>{e(s["titre"])} ({n[s["titre"]]})</h2>', grille(s["cartes"], images, details=True)]
    corps.append(f'<p class="bandeau">Main Deck : {sum(n.values())} cartes. Le détail ci-dessous (banc, version visée, '
                 f'achats, conseils de jeu) vient de la fiche <code>{e(d["fiche"])}</code>.</p>')
    corps.append(markdown((RACINE / d["fiche"]).read_text(encoding="utf-8")))
    return "\n".join(corps)


def page_echanges(listes: list, images: dict) -> str:
    corps = ["<h1>Échanges</h1>", '<p class="sous">Les cartes que je cherche pour mes 2 decks, et celles que je propose. '
             "Fais-moi signe sur Discord.</p>"]
    for l in listes:
        total = sum(c["qte"] for c in l["cartes"])
        corps += [f'<h2>{e(l["titre"])} <small>({total} cartes)</small></h2>', f'<p class="sous">{e(l.get("sous_titre", ""))}</p>',
                  grille(l["cartes"], images)]
        if l.get("note"):
            corps.append(f'<p>{e(l["note"])}</p>')
    return "\n".join(corps)


def page_accueil(decks: list, maj: str) -> str:
    cadres = "".join(f'<div class="cadre"><h3><a href="{slug}.html">{e(d["titre"])}</a></h3><p>{e(d["resume"])}</p>'
                     f'<p>Version {e(d["version"])} · Story {e(d["story"]["nom"])}</p></div>' for slug, d in decks)
    return f"""<h1>MLP TCG entre amis</h1>
<p class="sous">Nos decks, nos échanges et ce qu'on apprend sur le My Little Pony Card Game de Kayou (VO anglaise).</p>
<div class="cadres">{cadres}
<div class="cadre"><h3><a href="echanges.html">Échanges</a></h3><p>Cartes recherchées et cartes à échanger, avec les visuels.</p></div>
<div class="cadre"><h3><a href="regles.html">Règles</a></h3><p>Résumé des règles et du vocabulaire (Adventure, Farewell, Pre-plan…).</p></div>
<div class="cadre"><h3><a href="ressources.html">Ressources</a></h3><p>Outils, vidéos, guides et ce que disent les listes de tournoi.</p></div>
</div>
<p>Dernière mise à jour : {maj}.</p>"""


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    decks = [(slug, json.loads((ASSETS / f).read_text(encoding="utf-8"))) for slug, f in DECKS]
    listes = [json.loads((ASSETS / f).read_text(encoding="utf-8")) for f in ECHANGES if (ASSETS / f).exists()]
    images = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    manquants = sorted(i for i in ids_utilises([d for _, d in decks], listes) if str(i) not in images)

    fichiers = ["index.html", *[f"{s}.html" for s, _ in decks], "echanges.html", *[f"{s}.html" for s, _, _ in PAGES_MD], "style.css"]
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
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")       # GitHub Pages sert les fichiers tels quels
    (DOCS / "index.html").write_text(page("Accueil", "index.html", page_accueil(decks, maj), maj), encoding="utf-8")
    for slug, d in decks:
        (DOCS / f"{slug}.html").write_text(page(d["titre"], f"{slug}.html", page_deck(d, images), maj), encoding="utf-8")
    (DOCS / "echanges.html").write_text(page("Échanges", "echanges.html", page_echanges(listes, images), maj), encoding="utf-8")
    for slug, f, titre in PAGES_MD:
        md = (FICHES / f).read_text(encoding="utf-8")
        (DOCS / f"{slug}.html").write_text(page(titre, f"{slug}.html", f"<h1>{e(titre)}</h1>\n" + markdown(md), maj), encoding="utf-8")
    print(f"ok : {DOCS}/index.html")


if __name__ == "__main__":
    main()
