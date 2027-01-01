#!/usr/bin/env python3
"""Pioche, la licorne qui présente les vidéos : images et courte démonstration animée. Dessin original dans assets/mascotte.js.

Écrit dans output/mascotte/ (hors de Git) : pioche-<pose>.png (fond transparent, pour un montage), avatar.png (carré 800 x 800, lisible dans un rond),
planche.png (toutes les poses) et demo.mp4 (720 x 1280, 7 s, sans son). Dépendances déjà présentes : google-chrome, ffmpeg.

  python3 -I mascotte.py --dry-run   liste les fichiers sans rien écrire
  python3 -I mascotte.py [--sans-demo]
"""
import argparse
import base64
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent
ASSETS, SORTIE = RACINE / "assets", RACINE / "output" / "mascotte"
IPS, DUREE, LOTS = 30, 7, 3
POSES = {"salut": {"pose": "salut", "bouche": .6}, "presente": {"pose": "presente"}, "reflechit": {"pose": "pense", "humeur": "doute"}, "victoire": {"pose": "victoire", "humeur": "fier", "bouche": .8},
         "malin": {"humeur": "malin"}, "surpris": {"humeur": "surpris"}}

IMAGES = """
const sorties = {}, page = (l, h) => { const c = document.createElement('canvas'); c.width = l; c.height = h; g = c.getContext('2d'); return c; };
const fond = (l, h) => { const f = g.createRadialGradient(l / 2, h * .42, 10, l / 2, h * .42, l * .75); f.addColorStop(0, '#a568f0'); f.addColorStop(1, '#47217f'); g.fillStyle = f; g.fillRect(0, 0, l, h); };
for (const [nom, o] of Object.entries(POSES)) { const c = page(1000, 1160); mascotte(480, 480, 1.35, o); sorties['pioche-' + nom] = c.toDataURL(); }
{ const c = page(800, 800); fond(800, 800); arcEnCiel(400, 830, 560, 1, 36, .9); mascotte(385, 455, 1.12, { buste: true, humeur: 'content', bouche: .35 }); sorties.avatar = c.toDataURL(); }
{ const c = page(1800, 1240); fond(1800, 1240); Object.values(POSES).forEach((o, i) => mascotte(290 + 600 * (i % 3), 270 + 600 * (i / 3 | 0), .74, o)); sorties.planche = c.toDataURL(); }
"""
DEMO = """
const sorties = {}, c = document.createElement('canvas'); c.width = 720; c.height = 1280; g = c.getContext('2d'); g.scale(2 / 3, 2 / 3);
const parle = t => .15 + .75 * Math.abs(Math.sin(t * 11) * Math.sin(t * 4.3 + 1)), cligne = t => [1.1, 3.3, 5.1].some(x => t > x && t < x + .13) ? 1 : 0;
function image(t) {
  g.fillStyle = degrade(0, H, '#8f7be0', '#c9a6f0', '#ffc9dc', '#fff0d8'); g.fillRect(0, 0, W, H); arcEnCiel(W / 2, 1290, 500, sortie(prog(t, 0, .8)), 34, .9);
  nuage(170 + 8 * t, 330, .9); nuage(930 - 6 * t, 230, .8, '#fff', .9); paillettes(t, 26, 4, 0, 1100); colline(1290, 16, 260, 0, '#a5dcc4'); colline(1400, 20, 230, 400, '#7cc9a6'); colline(1620, 22, 260, 150, '#5bb08a');
  const k = prog(t, .15, .55), saut = t > 4.9 ? 46 * Math.abs(Math.sin((t - 4.9) * 6)) * Math.max(0, 1 - (t - 4.9) / 1.3) : 0, y = mix(2300, 1160, rebond(k)) - saut;
  const o = t < 2.4 ? { pose: 'salut', bouche: t > .7 && t < 2.1 ? parle(t) : 0 } : t < 4.8 ? { pose: 'presente', bouche: t < 4.3 ? parle(t) : 0 } : t < 5.9 ? { pose: 'victoire', humeur: 'fier', bouche: .8 } : { pose: 'repos', humeur: 'malin' };
  g.fillStyle = '#2f6b5033'; g.beginPath(); g.ellipse(W / 2 + 10, 1712, 300 - saut, 34, 0, 0, TAU); g.fill();
  mascotte(W / 2 - 20, y, 1.25, { ...o, t, clin: cligne(t) });
  if (t < 2.4) { texte('Salut, moi c’est', 440, 84, { t, a: .6 }); texte('Pioche !', 560, 150, { t, a: .95, c: '#b32a74' }); }
  else if (t < 4.8) { texte('Je t’apprends à jouer', 440, 84, { t, a: 2.45 }); texte('une carte à la fois', 550, 84, { t, a: 2.9, c: '#b32a74' }); }
  else { texte('On joue ?', 500, 150, { t, a: 4.85, c: '#b32a74' }); texte('poneytcg.fr', 640, 72, { t, a: 5.5 }); }
}
for (let i = LOT; i < TOTAL; i += LOTS) { image(i / IPS); sorties[String(i).padStart(4, '0')] = c.toDataURL('image/jpeg', .93); }
"""


def dessiner(nom: str, script: str, dossier: Path) -> dict:
    """Exécute le script dans Chrome et récupère les images qu'il range dans « sorties »."""
    page = dossier / f"{nom}.html"
    page.write_text(f"""<!DOCTYPE html><meta charset="utf-8"><base href="{ASSETS.as_uri()}/"><style>@font-face{{font-family:Manjari;font-weight:700;src:url(manjari-gras.woff2)}}</style>
<pre id="r"></pre><script>const W = 1080, H = 1920; let g = document.createElement('canvas').getContext('2d');</script><script src="dessins.js"></script><script src="mascotte.js"></script>
<script>const POSES = {json.dumps(POSES)}; document.fonts.load('700 100px Manjari').then(() => {{ {script}; document.getElementById('r').textContent = JSON.stringify(sorties); }});</script>""", encoding="utf-8")
    dom = subprocess.run(["google-chrome", "--headless=new", f"--user-data-dir={dossier / ('p-' + nom)}", "--no-first-run", "--allow-file-access-from-files", "--virtual-time-budget=60000", "--dump-dom", page.as_uri()],
                         check=True, capture_output=True, text=True, timeout=110).stdout
    trouve = re.search(r'<pre id="r">(\{.*?\})</pre>', dom, re.S)
    if not trouve:
        raise SystemExit(f"{nom} : Chrome n'a rien dessiné (erreur dans assets/mascotte.js ?)")
    return {k: base64.b64decode(v.split(",")[1]) for k, v in json.loads(trouve[1]).items()}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--sans-demo", action="store_true")
    a = p.parse_args()
    if a.dry_run:
        print("à écrire dans output/mascotte/ :", ", ".join([*(f"pioche-{n}.png" for n in POSES), "avatar.png", "planche.png", *([] if a.sans_demo else ["demo.mp4"])]))
        return
    SORTIE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mascotte-", ignore_cleanup_errors=True) as t, ThreadPoolExecutor(LOTS + 1) as pool:
        d, total = Path(t), IPS * DUREE
        images = pool.submit(dessiner, "images", IMAGES, d)
        lots = [] if a.sans_demo else [pool.submit(dessiner, f"demo{k}", f"const LOT = {k}, LOTS = {LOTS}, TOTAL = {total}, IPS = {IPS}; {DEMO}", d) for k in range(LOTS)]
        for nom, octets in images.result().items():
            (SORTIE / f"{nom}.png").write_bytes(octets)
        for lot in lots:
            for nom, octets in lot.result().items():
                (d / f"{nom}.jpg").write_bytes(octets)
        if lots:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(IPS), "-i", d / "%04d.jpg", "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-movflags", "+faststart", SORTIE / "demo.mp4"], check=True)
    print("ok :", ", ".join(f"{f.name} ({f.stat().st_size // 1024} Ko)" for f in sorted(SORTIE.iterdir())))


if __name__ == "__main__":
    main()
