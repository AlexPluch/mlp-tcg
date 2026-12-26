#!/usr/bin/env python3
"""Vidéo longue pour YouTube (1920 × 1080, sans voix) : « Apprendre à jouer au My Little Pony TCG ».

  1. lit le déroulé dans assets/tuto-scene.html (PLAN : durée, chapitres, repères de la musique) ;
  2. dessine les images dans plusieurs Chrome sans fenêtre, chacun son morceau, envoyé directement à ffmpeg ;
  3. compose la musique (musique.py, en retrait pendant la lecture) et assemble ;
  4. écrit dans output/ : tuto-jouer.mp4, .jpg (miniature 1280 × 720), .txt (titre, description, chapitres) et .srt (sous-titres).

Textes et dessins : assets/tuto-scene.html. Tout est original : aucun personnage, visuel de carte ni musique de Hasbro ou Kayou.
Usage : python3 -I tuto_video.py [--dry-run] [--textes-seulement] [--musique-seulement]
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))                  # « python3 -I » ignore le dossier du script
import musique  # noqa: E402

SCENE, CIBLE = RACINE / "assets" / "tuto-scene.html", RACINE / "output" / "tuto-jouer.mp4"
SITE, IPS, CHROMES = "poneytcg.fr", 30, 6
FICHE = """TITRE (à coller)
Apprendre à jouer au My Little Pony TCG en {minutes} minutes (règles en français)

DESCRIPTION (à coller)
Tu as un starter My Little Pony TCG de Kayou et les règles sont en anglais ? Voici toutes les bases en français, pas à pas : le but, les cartes, la mise en place, ton tour, le Contact, Intervene, Promote et l'Inspo Boost. À la fin, un tour complet et les 4 oublis les plus courants.

Vidéo sans voix, tout est écrit à l'écran. Mets en pause quand tu veux !

📄 L'aide de jeu en 2 pages, à imprimer : https://{site}/aide-de-jeu.html
📖 Toutes les règles et le lexique des mots anglais : https://{site}/regles.html
🦄 Quel poney es-tu ? Le quiz pour choisir ton deck : https://{site}/quiz.html

CHAPITRES
{chapitres}

Règles vérifiées dans le règlement officiel anglais v1.3.0. Si une carte dit autre chose, c'est la carte qui a raison.
Site et vidéo de fan, non officiels. My Little Pony © Hasbro ; jeu de cartes © Kayou. Dessins et musique originaux.

#MyLittlePonyTCG #MLPTCG #MonPetitPoney

RÉGLAGES
Langue de la vidéo : français. Catégorie : Jeux. Sous-titres : tuto-jouer.srt. Miniature : tuto-jouer.jpg.
Public : pour les joueurs, donc « non conçue pour les enfants », comme les autres vidéos de la chaîne : à confirmer au moment de la mise en ligne.

COMMENTAIRE À ÉPINGLER
Une question sur une règle ? Pose-la ici, je réponds avec le numéro du règlement 👇
"""
NODE = r"""
const { spawn } = require('node:child_process'), { mkdirSync, readFileSync, writeFileSync, existsSync } = require('node:fs');
const [url, dossier, k, a, b, ips] = process.argv.slice(2), att = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const profil = `${dossier}/chrome-${k}`; mkdirSync(profil);
  const ch = spawn('google-chrome', ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profil}`, '--no-first-run', url], { stdio: 'ignore' });
  const f = `${profil}/DevToolsActivePort`; for (let i = 0; i < 100 && !existsSync(f); i++) await att(100);
  await att(200); const port = readFileSync(f, 'utf8').split('\n')[0]; let v;
  for (let i = 0; i < 60 && !v; i++) { await att(100); v = (await fetch(`http://127.0.0.1:${port}/json`).then(r => r.json()).catch(() => [])).find(x => x.type === 'page' && x.url.includes('tuto-scene')); }
  const ws = new WebSocket(v.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0, suite; ws.onmessage = e => suite(JSON.parse(e.data).result);
  const js = async expression => { const r = await new Promise(r => { suite = r; ws.send(JSON.stringify({ id: ++id, method: 'Runtime.evaluate', params: { expression, returnByValue: true, awaitPromise: true } })); });
    if (r.exceptionDetails) { console.error(r.exceptionDetails.exception.description); ch.kill(); process.exit(1); } return r.result.value; };
  await js(`document.fonts.ready.then(() => 1)`); const image = async s => Buffer.from((await js(`${s}, g.canvas.toDataURL('image/jpeg', .95)`)).split(',')[1], 'base64');
  if (k === 'plan') { writeFileSync(`${dossier}/plan.json`, await js('JSON.stringify(PLAN)')); writeFileSync(`${dossier}/vignette.jpg`, await image('vignette()')); ch.kill(); process.exit(0); }
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', ips, '-i', '-', '-vf', 'scale=in_range=full:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-threads', '2', '-preset', 'medium', '-crf', '19',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', `${dossier}/morceau-${k}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
  let jpg; for (let i = +a; i < +b; i++) {
    const r = await js(`(() => { const m = empreinte(${i / ips}); if (m === globalThis.derniere) return ''; globalThis.derniere = m; render(${i / ips}); return g.canvas.toDataURL('image/jpeg', .95); })()`);
    if (r) jpg = Buffer.from(r.split(',')[1], 'base64');
    if (!ff.stdin.write(jpg)) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end(); const code = await new Promise(r => ff.on('close', r)); ch.kill(); process.exit(code);
})();
"""


def ffmpeg(*args) -> str:
    return subprocess.run(["ffmpeg", "-y", "-hide_banner", *map(str, args)], check=True, capture_output=True, text=True).stderr


def horloge(t: float, srt=False) -> str:
    return f"{int(t // 3600):02d}:{int(t // 60 % 60):02d}:{int(t % 60):02d},{round(t % 1 * 1000):03d}" if srt else f"{int(t // 60)}:{int(t % 60):02d}"


def ecrire_textes(plan: dict, dossier: Path) -> None:
    chapitres = "\n".join(f"{horloge(c['t'])} {c['nom']}" for c in [{"t": 0, "nom": "Introduction"}, *plan["chapitres"]])
    CIBLE.with_suffix(".txt").write_text(FICHE.format(minutes=round(plan["duree"] / 60), site=SITE, chapitres=chapitres), encoding="utf-8")
    CIBLE.with_suffix(".srt").write_text("\n".join(f"{i}\n{horloge(a, True)} --> {horloge(b - .05, True)}\n{s}\n" for i, (a, b, s) in enumerate(plan["textes"], 1)), encoding="utf-8")
    ffmpeg("-loglevel", "error", "-i", dossier / "vignette.jpg", "-vf", "scale=1280:720:flags=lanczos", "-q:v", "3", CIBLE.with_suffix(".jpg"))


def composer(plan: dict, son: Path) -> str:
    """Écrit la musique et rend le filtre de volume. Gain fixe, pas de correction automatique : elle remonterait les passages calmes."""
    musique.ecrire(son, {"ton": 0, **plan})
    niveau = float(re.findall(r"I:\s+(-[\d.]+) LUFS", ffmpeg("-i", son, "-af", "ebur128", "-f", "null", "-"))[-1])
    return f"volume={-16 - niveau:.2f}dB,alimiter=limit=0.84:level=false"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--textes-seulement", action="store_true", help="refait .txt, .srt et la miniature")
    p.add_argument("--musique-seulement", action="store_true", help="refait le son, sans recalculer les images")
    a = p.parse_args()
    adresse, debut = f"{SCENE.as_uri()}?site={SITE}", time.time()
    with tempfile.TemporaryDirectory(prefix="tuto-", ignore_cleanup_errors=True) as d:
        dossier = Path(d)
        (dossier / "chrome.cjs").write_text(NODE, encoding="utf-8")
        lancer = lambda *x: subprocess.Popen(["node", str(dossier / "chrome.cjs"), adresse, d, *map(str, x), str(IPS)])
        if lancer("plan", 0, 0).wait():
            sys.exit("La scène ne se charge pas, rien n'a été écrit")
        plan = json.loads((dossier / "plan.json").read_text(encoding="utf-8"))
        total = round(plan["duree"] * IPS)
        print(f"{total} images, {horloge(plan['duree'])}, {len(plan['chapitres'])} chapitres, {len(plan['textes'])} phrases → output/{CIBLE.stem}.mp4, .jpg, .txt, .srt")
        if a.dry_run:
            print("\n".join(f"  {horloge(c['t'])} {c['nom']}" for c in plan["chapitres"]) + f"\n  aperçu : {adresse}&t=30\n(simulation : rien n'a été écrit)")
            return
        CIBLE.parent.mkdir(exist_ok=True)
        ecrire_textes(plan, dossier)
        if a.textes_seulement:
            return
        images, son, neuf = CIBLE, dossier / "musique.wav", dossier / "video.mp4"
        if a.musique_seulement:
            volume = composer(plan, son)
        else:
            bornes = [round(total * k / CHROMES) for k in range(CHROMES + 1)]
            lots = [lancer(k, bornes[k], bornes[k + 1]) for k in range(CHROMES)]
            volume = composer(plan, son)
            if any([x.wait() for x in lots]):
                sys.exit("Des images manquent, la vidéo n'a pas été écrite")
            (dossier / "liste.txt").write_text("".join(f"file 'morceau-{k}.mp4'\n" for k in range(CHROMES)), encoding="utf-8")
            images = dossier / "images.mp4"
            ffmpeg("-loglevel", "error", "-f", "concat", "-i", dossier / "liste.txt", "-c", "copy", images)
        ffmpeg("-loglevel", "error", "-i", images, "-i", son, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-af", volume, "-movflags", "+faststart", "-shortest", neuf)
        CIBLE.write_bytes(neuf.read_bytes())
    print(f"ok : {CIBLE} ({CIBLE.stat().st_size / 1e6:.1f} Mo, {time.time() - debut:.0f} s de calcul)")


if __name__ == "__main__":
    main()
