#!/usr/bin/env python3
"""Mini-vidéos verticales (1080 × 1920) pour TikTok, Reels et Shorts, faites uniquement avec les textes et chiffres du site.

Aucun visuel Kayou/Hasbro, aucun extrait des vidéos d'autres chaînes : celles-ci sont citées avec leur nom.
  1. lit assets/mini-videos.json (scènes) ;
  2. dessine chaque élément en image transparente avec Chrome sans fenêtre ;
  3. anime le tout (Pillow), compose une petite musique originale (numpy) et assemble avec ffmpeg ;
  4. écrit docs/mini-*.mp4 et docs/mini-*.svg (affiche), et output/publications.md (textes à coller).

Usage : python3 -I mini_videos.py [--dry-run] [--seulement mini-meta]
Dépendances déjà présentes sur Ubuntu : google-chrome, ffmpeg, python3-pil, python3-numpy.
"""
import argparse
import html
import json
import math
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DOCS, SORTIE = RACINE / "docs", RACINE / "output"
SITE = "alexpluch.github.io/mlp-tcg"            # à changer en même temps que SITE dans site.py
L, H, IPS = 1080, 1920, 25
e = html.escape

STYLE = """*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;font-family:Ubuntu,sans-serif;color:#fff;position:relative;overflow:hidden}
.x{position:absolute;left:70px;width:900px}.centre{text-align:center}
.titre{font-size:92px;line-height:1.08;font-weight:800}.titre em{font-style:normal;color:#ff8fc0}
.gros{font-size:66px;line-height:1.15;font-weight:800}.texte{font-size:46px;line-height:1.3}.petit{font-size:33px;color:#d9cbe6}
.bloc{background:#33244bee;border-radius:32px;padding:34px 40px}.or{background:#c2185b;border-radius:32px;padding:34px 40px}
.bloc,.or{font-size:52px;line-height:1.25;font-weight:700}
.num{display:inline-block;font-size:150px;font-weight:900;color:#ff8fc0;line-height:1}
.duel{height:300px;border-radius:32px;display:flex;align-items:center;justify-content:space-between;padding:0 44px;font-size:52px;font-weight:800;text-shadow:0 2px 8px #0008}
.barre{display:grid;grid-template-columns:330px 1fr;align-items:center;gap:20px;font-size:42px;font-weight:700}.barre i{display:block;height:62px;border-radius:0 14px 14px 0;background:#e0559b}
.barre b{position:absolute;right:0;font-size:42px}
.main{display:grid;grid-template-columns:repeat(5,1fr);gap:14px}.main div{height:290px;border-radius:20px;background:#fff;color:#2b1f3d;padding:16px 8px;text-align:center;display:flex;flex-direction:column;justify-content:space-between;font-size:25px;font-weight:700}
.main strong{font-size:78px;line-height:1}.main .ev{background:#ffe3a3}"""
COULEURS = {"Applejack": "#b8560b", "Rainbow Dash": "#1668a8", "Twilight Sparkle": "#6b3fa0", "Fluttershy": "#8a7413", "Rarity": "#5b5f97", "Pinkie Pie": "#b32a74"}


def fragment(x: dict) -> str:
    """HTML d'un élément : titre, gros, texte, petit, bloc, or, num, duel, barre ou main."""
    t, v = x["type"], x.get("texte", "")
    riche = e(v).replace("[", "<em>").replace("]", "</em>").replace("\n", "<br>")
    if t == "duel":
        a, b = x["decks"]
        corps = f'<div class="duel" style="background:linear-gradient(105deg,{COULEURS[a]} 49.5%,#fff 49.5% 50.5%,{COULEURS[b]} 50.5%)"><span>{e(a).replace(" ", "<br>")}</span><span style="text-align:right">{e(b).replace(" ", "<br>")}</span></div>'
    elif t == "barre":
        corps = f'<div class="barre"><span>{e(v)}</span><span style="padding-right:190px"><i style="width:{x["part"]}%"></i></span></div><b style="position:absolute;right:0;top:7px;font-size:42px">{e(x["valeur"])}</b>'
    elif t == "main":
        corps = '<div class="main">' + "".join(f'<div class="{"ev" if c[2] == "Événement" else ""}"><span>coût</span><strong>{e(c[0])}</strong><span>{e(c[1])}</span><span>{e(c[2])}</span></div>' for c in x["cartes"]) + "</div>"
    else:
        corps = f'<div class="{t}">{riche}</div>'
    return f'<div class="x {"centre" if x.get("centre", t in ("titre", "num", "petit")) else ""}" style="top:{x["y"]}px">{corps}</div>'


def dessiner(travail: tuple) -> None:
    corps, png, dossier = travail
    page = png.with_suffix(".html")
    page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><style>{STYLE}</style><body>{corps}</body>', encoding="utf-8")
    subprocess.run(["google-chrome", "--headless", "--hide-scrollbars", f"--user-data-dir={dossier}/chrome-{png.stem}", f"--window-size={L},{H}",
                    "--default-background-color=00000000", f"--screenshot={png}", page.as_uri()], check=True, capture_output=True, timeout=60)


def musique(duree: float, chemin: Path, tonalite: int) -> None:
    """Boucle originale : basse, arpège et percussion douce, 112 à la minute."""
    import numpy as np
    f, noire = 44100, 60 / 112
    n = int(duree * f)
    piste = np.zeros(n + f)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def note(t, m, d, vol, forme):
        i, k = int(t * f), int(d * f)
        if i >= n:
            return
        x = np.arange(k) / f
        onde = np.sin(2 * np.pi * hz(m) * x) + (.35 * np.sin(4 * np.pi * hz(m) * x) if forme == "arp" else .5 * np.sin(6 * np.pi * hz(m) * x) / 3)
        s = onde * np.exp(-x * (5 if forme == "arp" else 2.6)) * np.minimum(1, x * 200) * vol
        piste[i:i + k] += s[:len(piste) - i]
    accords = [(0, 4, 7, 11), (-3, 0, 4, 7), (5, 9, 12, 16), (7, 11, 14, 17)]
    rng = np.random.default_rng(7)
    for m in range(int(duree / (4 * noire)) + 1):
        a = accords[m % 4]
        for b in range(4):
            t = (4 * m + b) * noire
            note(t, tonalite - 24 + a[0], noire * .95, .30 if b % 2 == 0 else .18, "basse")
            for k in range(2):
                note(t + k * noire / 2, tonalite + a[(2 * b + k) % 4] + (12 if b == 3 else 0), .5, .16, "arp")
            i, k = int((t + noire / 2) * f), int(.05 * f)
            if i + k < n:
                piste[i:i + k] += rng.normal(0, .05, k) * np.exp(-np.arange(k) / f * 90)
    piste = piste[:n]
    piste *= np.minimum(1, np.minimum(np.arange(n) / (.3 * f), (n - np.arange(n)) / (1.2 * f)))
    piste *= .6 / max(abs(piste).max(), 1e-9)
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(f)
        w.writeframes((piste * 32767).astype("<i2").tobytes())


def animer(v: dict, dossier: Path, numero: int) -> str:
    from PIL import Image, ImageDraw
    haut, bas, sens = (43, 27, 74), (116, 28, 84), numero % 2
    fond = Image.new("RGB", (1, H))
    for y in range(H):
        k = y / H if sens else 1 - y / H
        fond.putpixel((0, y), tuple(round(a + (b - a) * k) for a, b in zip(haut, bas)))
    fond = fond.resize((L, H))
    halo = Image.new("L", (90, 160), 0)                          # taches de lumière floues, agrandies : fond vivant et peu coûteux
    d = ImageDraw.Draw(halo)
    for r in range(40, 0, -1):
        d.ellipse((45 - r, 60 - r, 45 + r, 60 + r), fill=int(46 * (1 - r / 40)))
    halo = halo.resize((L + 520, H + 760), Image.BICUBIC)         # plus grand que l'image : on le déplace en le recadrant
    rose = Image.new("RGB", (L, H), (255, 120, 190))

    def couche(nom):
        im = Image.open(dossier / f"{nom}.png").convert("RGBA")
        cadre = im.getbbox() or (0, 0, 1, 1)
        return im.crop(cadre), cadre
    fixe = couche(f"{v['fichier']}-fixe")
    scenes = [(s["duree"], [(x, *couche(f"{v['fichier']}-{i}-{j}")) for j, x in enumerate(s["elements"])]) for i, s in enumerate(v["scenes"])]
    total = sum(s[0] for s in scenes)
    musique(total, dossier / f"{v['fichier']}.wav", 60 + numero % 5)
    cible = DOCS / f"{v['fichier']}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-i", str(dossier / f"{v['fichier']}.wav"),
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-threads", "3", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", str(cible)], stdin=subprocess.PIPE)
    doux = lambda k: 1 - (1 - min(1, max(0, k))) ** 3
    debut = 0
    for duree, elements in scenes:
        for n in range(round(duree * IPS)):
            t = n / IPS
            g = debut + t
            image = fond.copy()
            x0, y0 = round(260 + 260 * math.sin(g * .5)), round(380 + 380 * math.cos(g * .37))
            image.paste(rose, (0, 0), halo.crop((x0, y0, x0 + L, y0 + H)))
            for j, (x, im, (cx, cy, _, _)) in enumerate(elements):
                k = doux((t - x.get("quand", .15 + .28 * j)) / .45)
                if k <= 0 or t > x.get("fin", 1e9):
                    continue
                sortie = min(1, max(0, (duree - t) / .22)) if g < total - .3 else 1
                dy = 0
                if x["type"] == "barre":                         # les barres se dévoilent de gauche à droite
                    im = im.crop((0, 0, max(1, round(im.width * doux((t - x.get("quand", .15 + .28 * j)) / .9))), im.height))
                else:
                    dy = round(70 * (1 - k))
                if k * sortie < 1:
                    im = im.copy()
                    im.putalpha(im.getchannel("A").point([round(p * k * sortie) for p in range(256)]))
                image.paste(im, (cx, cy + dy), im)
            image.paste(fixe[0], fixe[1][:2], fixe[0])
            ImageDraw.Draw(image).rectangle((0, 0, round(L * g / total), 10), fill=(255, 143, 192))
            ff.stdin.write(image.tobytes())
        debut += duree
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError(f"ffmpeg : échec pour {cible.name}")
    titre = v["titre"].replace(" ?", "\u00a0?").split(" ")
    lignes, ligne = [], ""
    for mot in titre:
        if len(ligne + mot) > 15:
            lignes.append(ligne.strip())
            ligne = ""
        ligne += mot + " "
    lignes.append(ligne.strip())
    textes = "".join(f'<text x="180" y="{270 + 40 * i}" text-anchor="middle">{e(x)}</text>' for i, x in enumerate(lignes))
    (DOCS / f"{v['fichier']}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 640"><defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="#2b1b4a"/><stop offset="1" stop-color="#741c54"/></linearGradient></defs>'
                                              f'<rect width="360" height="640" fill="url(#g)"/><g font-family="Ubuntu,sans-serif" font-weight="800" font-size="32" fill="#fff">{textes}</g></svg>\n', encoding="utf-8")
    return f"{cible.name} : {total:.0f} s, {cible.stat().st_size / 1e6:.1f} Mo"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--seulement")
    a = p.parse_args()
    toutes = json.loads((RACINE / "assets" / "mini-videos.json").read_text(encoding="utf-8"))
    videos = [v for v in toutes if a.seulement in (None, v["fichier"])]
    if not videos:
        sys.exit("Aucune vidéo de ce nom.")
    for v in videos:
        print(f"docs/{v['fichier']}.mp4 et .svg : {len(v['scenes'])} scènes, {sum(s['duree'] for s in v['scenes']):.0f} s")
    if a.dry_run:
        print("(simulation : rien n'a été écrit)")
        return
    with tempfile.TemporaryDirectory(prefix="mini-", ignore_cleanup_errors=True) as tmp:
        dossier, travaux = Path(tmp), []
        for v in videos:
            fixe = f'<div class="x centre" style="top:120px;font-size:44px;font-weight:800;color:#f3c4ff">🦄 MLP TCG</div><div class="x centre petit" style="top:1530px;color:#fff">{SITE}</div>'
            travaux.append((fixe, dossier / f"{v['fichier']}-fixe.png", dossier))
            travaux += [(fragment(x), dossier / f"{v['fichier']}-{i}-{j}.png", dossier) for i, s in enumerate(v["scenes"]) for j, x in enumerate(s["elements"])]
        with ThreadPoolExecutor(10) as pool:
            list(pool.map(dessiner, travaux))
        with ProcessPoolExecutor(5) as pool:
            for ligne in pool.map(animer, videos, [dossier] * len(videos), range(len(videos))):
                print(ligne)
    SORTIE.mkdir(exist_ok=True)
    (SORTIE / "publications.md").write_text("# Textes à coller sous les mini-vidéos\n\n" + "\n".join(f"## {v['titre']}\n\nFichier : `docs/{v['fichier']}.mp4`\n\n{v['publication']}\n" for v in toutes), encoding="utf-8")
    print("textes : output/publications.md")


if __name__ == "__main__":
    main()
