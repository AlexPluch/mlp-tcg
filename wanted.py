#!/usr/bin/env python3
"""wanted.py — génère une image « WANTED » (grille de cartes avec visuels) pour Discord.

Usage : python3 wanted.py prive/assets/wanted-<deck>.json [--dry-run] [--colonnes 4]

Étapes :
  1. lit la liste JSON (titre, sous_titre, note, cartes[{qte, nom, num, rarete, ponyrec}]) ;
  2. télécharge les visuels manquants depuis PonyRec (balise og:image de https://ponyrec.net/cards/<id>)
     vers assets/cartes/<num>.webp ;
  3. écrit output/<nom-de-la-liste>.html, puis output/<nom-de-la-liste>.png
     (capture par Google Chrome en mode headless, sans fenêtre).
--dry-run : affiche ce qui serait téléchargé et écrit, sans rien modifier.
Python stdlib uniquement ; Chrome est le seul outil externe (pour le PNG).
"""
import argparse
import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent
CARTES = RACINE / "assets" / "cartes"
SORTIE = RACINE / "output"
UA = {"User-Agent": "Mozilla/5.0 (mlp-tcg wanted.py)"}

# Couleur de la pastille de rareté
RARETES = {
    "Common": "#9e9e9e", "Uncommon": "#4caf50", "Silver Rare": "#78909c",
    "Sapphire Rare": "#1e88e5", "Emerald Rare": "#00897b", "Gold Rare": "#f9a825",
    "Colorful Rare": "#d81b60", "Ruby Rare": "#c62828",
    "Promo": "#8e24aa", "Token": "#6d4c41",
}

LARGEUR_CARTE = 230                         # px ; les visuels PonyRec font 780x1075
HAUTEUR_CARTE = round(LARGEUR_CARTE * 1075 / 780)


def lire(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def url_visuel(ponyrec_id: int) -> str:
    page = lire(f"https://ponyrec.net/cards/{ponyrec_id}").decode("utf-8", "replace")
    m = re.search(r'og:image"\s+content="([^"]+)"', page)
    if not m:
        sys.exit(f"Visuel introuvable sur https://ponyrec.net/cards/{ponyrec_id}")
    return html.unescape(m.group(1))


def page_html(liste: dict, colonnes: int) -> str:
    blocs = []
    for c in liste["cartes"]:
        couleur = RARETES.get(c["rarete"], "#607d8b")
        blocs.append(f"""
      <div class="carte">
        <div class="visuel"><img src="../assets/cartes/{html.escape(c['num'])}.webp" alt="">
          <span class="qte">×{c['qte']}</span></div>
        <div class="nom">{html.escape(c['nom'])}</div>
        <div class="num">{html.escape(c['num'])}
          <span class="rarete" style="background:{couleur}">{html.escape(c['rarete'])}</span></div>
      </div>""")
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>{html.escape(liste['titre'])}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; }}
  body {{ font-family: "DejaVu Sans", Arial, sans-serif; background: #2b1f3d; color: #fff; padding: 30px 36px; }}
  h1 {{ font-size: 34px; letter-spacing: 1px; color: #f3c4ff; }}
  .sous {{ font-size: 16px; color: #d9cbe6; margin: 6px 0 22px; }}
  .grille {{ display: grid; grid-template-columns: repeat({colonnes}, {LARGEUR_CARTE}px); gap: 22px 20px; }}
  .visuel {{ position: relative; width: {LARGEUR_CARTE}px; height: {HAUTEUR_CARTE}px; }}
  .visuel img {{ width: 100%; height: 100%; border-radius: 10px; display: block; box-shadow: 0 4px 14px #0008; }}
  .qte {{ position: absolute; top: -8px; right: -8px; background: #ff4081; color: #fff; font-weight: bold;
          font-size: 24px; padding: 4px 12px; border-radius: 20px; border: 3px solid #2b1f3d; }}
  .nom {{ font-weight: bold; font-size: 17px; margin-top: 8px; }}
  .num {{ font-size: 14px; color: #d9cbe6; margin-top: 3px; }}
  .rarete {{ font-size: 11px; color: #fff; padding: 2px 7px; border-radius: 8px; margin-left: 4px; }}
  .note {{ margin-top: 24px; font-size: 16px; color: #f3c4ff; }}
</style></head><body>
  <h1>{html.escape(liste['titre'])}</h1>
  <div class="sous">{html.escape(liste.get('sous_titre', ''))}</div>
  <div class="grille">{''.join(blocs)}
  </div>
  <div class="note">{html.escape(liste.get('note', ''))}</div>
</body></html>
"""


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("liste", type=Path)
    p.add_argument("--colonnes", type=int, default=4)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    liste = json.loads(a.liste.read_text(encoding="utf-8"))
    nom = a.liste.stem
    html_out, png_out = SORTIE / f"{nom}.html", SORTIE / f"{nom}.png"

    manquants = [c for c in liste["cartes"] if not (CARTES / f"{c['num']}.webp").exists()]
    for c in manquants:
        print(f"téléchargement : {c['num']} (https://ponyrec.net/cards/{c['ponyrec']})")
    print(f"écriture : {html_out.relative_to(RACINE)} et {png_out.relative_to(RACINE)}")
    if a.dry_run:
        print("(simulation : rien n'a été téléchargé ni écrit)")
        return

    CARTES.mkdir(parents=True, exist_ok=True)
    for c in manquants:
        (CARTES / f"{c['num']}.webp").write_bytes(lire(url_visuel(c["ponyrec"])))

    SORTIE.mkdir(exist_ok=True)
    html_out.write_text(page_html(liste, a.colonnes), encoding="utf-8")

    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        sys.exit("Chrome/Chromium introuvable : seule la page HTML a été écrite.")
    rangs = math.ceil(len(liste["cartes"]) / a.colonnes)
    largeur = 72 + a.colonnes * LARGEUR_CARTE + (a.colonnes - 1) * 20
    hauteur = 150 + rangs * (HAUTEUR_CARTE + 62) + (rangs - 1) * 22 + 70
    with tempfile.TemporaryDirectory() as profil:      # profil jetable : ne touche pas au Chrome de l'utilisateur
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={profil}", f"--window-size={largeur},{hauteur}",
                        f"--screenshot={png_out}", html_out.as_uri()],
                       check=True, capture_output=True)
    print(f"ok : {png_out}")


if __name__ == "__main__":
    main()
