#!/usr/bin/env python3
"""Images d'aperçu des liens (Discord, réseaux) : docs/apercu-site.jpg et docs/apercu-<deck>.jpg, en 1200 x 630.

Uniquement les dessins originaux du site (scène de l'accueil, symboles de decks). À relancer si un dessin,
une couleur ou un nom de deck change, puis relancer site.py. Dépendances déjà présentes : google-chrome, ffmpeg.

  python3 -I apercus.py --dry-run   liste les images sans rien écrire
  python3 -I apercus.py
"""
import argparse
import html
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent
ASSETS, DOCS = RACINE / "assets", RACINE / "docs"

STYLE = """html, body { margin: 0; } body { width: 1200px; height: 630px; min-height: 0; overflow: hidden; display: block; }
h1 { margin: 0; line-height: 1; } p { margin: 0; }
.site { height: 630px; position: relative; text-align: center; background: linear-gradient(var(--ciel1), var(--ciel2) 40%, var(--ciel3) 75%); }
.site h1 { font-size: 96px; padding-top: 44px; } .site p { font: 700 36px/1.2 var(--police); margin-top: 6px; }
.site .paysage-accueil { position: absolute; inset: auto 0 0; height: 412px; margin: 0; }
.site .poney { width: 230px; left: 215px; }
.deck-lien { height: 630px; position: relative; overflow: hidden; color: #fff; display: grid; grid-template-columns: 430px 1fr; align-items: center; gap: 40px; padding: 0 60px;
  background: radial-gradient(circle 300px at 275px 50%, var(--clair), var(--bande, var(--fonce))); }
.deck-lien::before { content: ""; position: absolute; width: 2600px; aspect-ratio: 1; left: 275px; top: 50%; translate: -50% -50%; background: repeating-conic-gradient(#0000002b 0 12.8deg, transparent 0 25.7deg); }
.deck-lien > * { position: relative; } .deck-lien > svg { width: 430px; } .deck-lien h1 { color: #fff; font-size: 92px; } .deck-lien p { font: 700 38px/1.25 var(--police); margin-top: 22px; }
.deck-lien .marque { margin-top: 54px; font-size: 40px; gap: 14px; } .deck-lien .marque svg { width: 84px; height: 62px; }"""


def pages() -> dict:
    styles = json.loads((ASSETS / "decks-style.json").read_text(encoding="utf-8"))
    noms = {s: v["nom"] for s, v in json.loads((ASSETS / "listes-tournoi.json").read_text(encoding="utf-8")).items()}
    marque = (ASSETS / "marque.svg").read_text(encoding="utf-8")
    corps = {"site": '<div class="site"><h1>My Little Pony TCG</h1><p>Le guide complet en français</p>' + (ASSETS / "scene-accueil.html").read_text(encoding="utf-8") + "</div>"}
    for s, v in styles.items():
        bande = f'--bande:{v["bandeau"]};' if "bandeau" in v else ""
        corps[s] = (f'<div class="deck-lien" style="--clair:{v["clair"]};--fonce:{v["fonce"]};{bande}"><svg viewBox="-200 -200 400 400">{v["svg"]}</svg>'
                    f'<div><h1>Deck {html.escape(noms[s])}</h1><p>{html.escape(v["phrase"])}. Le guide en français.</p><div class="marque">{marque}Poney TCG</div></div></div>')
    return corps


def dessiner(slug: str, corps: str, dossier: Path) -> str:
    source, image, sortie = dossier / f"{slug}.html", dossier / f"{slug}.png", DOCS / f"apercu-{slug}.jpg"
    source.write_text(f'<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><base href="{ASSETS.as_uri()}/"><link rel="stylesheet" href="style.css"><style>{STYLE}</style><body class="apercu-lien">{corps}</body></html>', encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", f"--user-data-dir={dossier / ('p-' + slug)}", "--no-first-run", "--hide-scrollbars", "--force-prefers-reduced-motion",
                    "--window-size=1200,800", "--virtual-time-budget=2000", f"--screenshot={image}", source.as_uri()], check=True, capture_output=True, timeout=60)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", image, "-vf", "crop=1200:630:0:0", "-q:v", "3", sortie], check=True)
    return f"ok : {sortie.relative_to(RACINE)} ({sortie.stat().st_size // 1024} Ko)"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    corps = pages()
    if a.dry_run:
        print("à dessiner :", ", ".join(f"docs/apercu-{s}.jpg" for s in corps))
        return
    with tempfile.TemporaryDirectory(prefix="apercus-", ignore_cleanup_errors=True) as t, ThreadPoolExecutor(3) as pool:
        for ligne in pool.map(lambda x: dessiner(*x, Path(t)), corps.items()):
            print(ligne)


if __name__ == "__main__":
    main()
