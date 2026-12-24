#!/usr/bin/env python3
"""Vidéos récap verticales (1080 × 1920, 26 à 34 s) dans une ambiance de conte, pour TikTok, Reels et Shorts.

  1. ouvre assets/recap-scene.html dans plusieurs Chrome sans fenêtre : render(t) y dessine chaque image ;
  2. compose une valse originale de boîte à musique (numpy), calée sur les changements de scène ;
  3. assemble avec ffmpeg et écrit output/recap-<nom>.mp4, .jpg (couverture) et .txt (texte à coller) ;
  4. écrit la version légère du site : docs/mini-<nom>.mp4 (720 × 1280) et .jpg.

Tout est dessiné et composé ici : aucun personnage, logo, visuel de carte ni musique de Hasbro ou Kayou.
Vidéos : tcg (le jeu en 25 s), poney (quel poney es-tu ?), meta et decks (chiffres de assets/meta.json),
         regles (5 règles qu'on oublie), mulligan (garder ou mulligan ?).
Usage : python3 -I recap_video.py [--dry-run] [--seulement meta] [--site-seulement]
Dépendances déjà présentes : google-chrome, ffmpeg, node (pour piloter Chrome), python3-numpy.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
from urllib.parse import quote

RACINE = Path(__file__).resolve().parent
SCENE, SORTIE = RACINE / "assets" / "recap-scene.html", RACINE / "output"
DOCS = RACINE / "docs"
SITE = "poneytcg.fr"                             # à changer en même temps que SITE dans site.py
IPS, CHROMES = 30, 5
NOMS = {"twilight-sparkle": "Twilight Sparkle", "rainbow-dash": "Rainbow Dash", "fluttershy": "Fluttershy", "applejack": "Applejack", "rarity": "Rarity", "pinkie-pie": "Pinkie Pie"}
# Rangs français dessinés par FRANCE dans la scène : à changer aux deux endroits
FRANCE = [["twilight-sparkle"], ["rainbow-dash", "fluttershy", "applejack"], ["rarity", "pinkie-pie"]]

do, la, fa, sol, mi = (48, 52, 55), (45, 48, 52), (41, 45, 48), (43, 47, 50), (40, 43, 47)
# coupes : passages en étoile ; coups : notes graves ; eclats : révélations. air : (temps dans la mesure, note), 1re mesure à 1 s, 1,5 s par mesure
VIDEOS = {
    "tcg": {
        "ton": 0, "coupes": [4, 7, *(10 + 1.5 * i for i in range(6)), 19, 22], "coups": [8.25, 8.57, 8.89], "eclats": [],
        "mesures": [do, la, fa, sol, do, la, do, mi, fa, sol, la, sol, fa, sol, do, fa, do],
        "air": [[(0, 79), (1, 76), (2, 79)], [(0, 84), (2, 83)], [(0, 81), (1, 77), (2, 81)], [(0, 79), (1.5, 81), (2, 83)], [(0, 84), (1, 79), (2, 76)], [(0, 81), (1, 84), (2, 88)],
                [(0, 88), (1, 84), (2, 79)], [(0, 86), (1, 83), (2, 79)], [(0, 84), (1, 81), (2, 77)], [(0, 83), (1, 86), (2, 91)], [(0, 88), (1, 84), (2, 81)], [(0, 86), (1, 83), (2, 86)],
                [(0, 89), (1, 88), (2, 84)], [(0, 86), (1.5, 88), (2, 91)], [(0, 91), (1, 88), (2, 84)], [(0, 89), (1, 93), (2, 91)], [(0, 96)]],
        "texte": """Le My Little Pony TCG, c'est quoi ? 🌈 Le jeu de cartes expliqué en 25 secondes ✨
Et toi, tu joues quel poney ? Dis-le en commentaire 👇

Règles, decks et cartes en français, gratuitement : {site}
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes
"""},
    "poney": {
        "ton": 2, "coupes": [4 + 3 * i for i in range(7)], "coups": [], "eclats": [5.5 + 3 * i for i in range(6)],
        "mesures": [do, fa, do, sol, la, fa, sol, do, la, mi, fa, sol, do, la, fa, sol, do],
        "air": [[(0, 76), (1, 79), (2, 84)], [(0, 81), (1, 84), (2, 81)], [(0, 79), (1, 76), (2, 79)], [(0, 83), (1, 79), (2, 86)], [(0, 84), (1, 81), (2, 76)], [(0, 77), (1, 81), (2, 84)],
                [(0, 86), (1.5, 84), (2, 83)], [(0, 84), (1, 88), (2, 91)], [(0, 88), (1, 84), (2, 81)], [(0, 83), (1, 79), (2, 83)], [(0, 81), (1, 84), (2, 89)], [(0, 86), (1, 83), (2, 79)],
                [(0, 88), (1, 86), (2, 84)], [(0, 81), (1, 84), (2, 88)], [(0, 89), (1, 88), (2, 84)], [(0, 86), (1, 83), (2, 86)], [(0, 96)]],
        "texte": """Quel poney es-tu ? 🦄 6 questions, 6 façons de jouer au My Little Pony TCG ✨
Dis-moi ton résultat en commentaire, et tague ton futur adversaire 👇

Le guide de chaque deck, en français et gratuit : {site}
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes #Quiz
"""},
    "meta": {
        "ton": -2, "coupes": [4, 11.5, 16, 22], "coups": [5 + .5 * i for i in range(6)], "eclats": [7.5, 18.75],
        "mesures": [la, fa, do, sol, la, fa, do, sol, fa, do, la, sol, fa, sol, la, sol, do],
        "air": [[(0, 81), (2, 84)], [(0, 84), (1, 81), (2, 77)], [(0, 79), (1, 84), (2, 88)], [(0, 86), (2, 83)], [(0, 88), (1, 84), (2, 81)], [(0, 89), (1, 88), (2, 84)],
                [(0, 88), (1, 84), (2, 79)], [(0, 83), (1, 86), (2, 91)], [(0, 89), (2, 84)], [(0, 88), (1, 91), (2, 88)], [(0, 84), (1, 88), (2, 93)], [(0, 91), (1, 86), (2, 83)],
                [(0, 84), (1, 81), (2, 84)], [(0, 83), (1.5, 86), (2, 91)], [(0, 93), (1, 88), (2, 84)], [(0, 91), (1, 86), (2, 83)], [(0, 96)]],
        "texte": """La méta du My Little Pony TCG en décembre 🏰 Quel poney domine ?
{total} decks relevés par DreamTCG, tournois et communauté, surtout en Thaïlande. Petit échantillon, donc une tendance. Decks comptés par personnage principal : 2 des {premier} Rainbow Dash sont en fait des decks à Presents.
Pour la France, c'est mon estimation : je n'ai trouvé aucun résultat de tournoi français. Tu en as un ? Dis-le en commentaire 👇

Chiffres et guides de deck : {site}/meta.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #Meta #JeuDeCartes
"""},
    "regles": {
        "ton": 3, "duree": 30.5, "coupes": [4 + 4.5 * i for i in range(6)], "coups": [4.95, 9.4, 15.4, 23.0], "eclats": [6 + 4.5 * i for i in range(5)], "suite": (20, "poney", "tcg"),
        "texte": """5 règles du My Little Pony TCG qu'on oublie tout le temps 🙈 Tu les avais toutes ?
Dis ton score sur 5 en commentaire 👇

Vérifiées dans le règlement officiel v1.3.0. Toutes les règles en français : {site}/regles.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes #Regles
"""},
    "mulligan": {
        "ton": -3, "duree": 33.5, "coupes": [4, 14.5, 25, 29.5], "coups": [7, 8, 9, 17.5, 18.5, 19.5], "eclats": [10, 20.5], "suite": (22, "meta", "poney"),
        "texte": """Tu gardes ou tu renvoies ? ⏱️ Réponds avant la fin du compte à rebours !
Le repère : 2 personnages à 3 ou moins, dont un à 1 ou 2.

Entraîne-toi avec 6 decks, gratuitement : {site}/essai.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes #Quiz
"""},
    "decks": {
        "ton": 5, "coupes": [4, 8.5, 13, 17.5, 22], "coups": [5.3, 9.8, 14.3, 17.9, 18.2, 18.6], "eclats": [5.3, 9.8, 14.3, 19], "suite": (17, "tcg", "meta"),
        "texte": """Les 3 decks les plus joués au My Little Pony TCG en décembre 🏆 Le tien est dedans ?
{total} decks relevés par DreamTCG, tournois et communauté, surtout en Thaïlande. Petit échantillon, donc une tendance. Decks comptés par personnage principal : 2 des {premier} Rainbow Dash sont en fait des decks à Presents.

Comment les jouer, comment les battre : {site}/strategie.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #Meta #Decklist
"""},
}
# « suite » : musique bâtie avec les mesures de deux autres vidéos, puis une fin commune (sol, do)
for _v in VIDEOS.values():
    if "suite" in _v:
        n, *noms = _v["suite"]
        _v["mesures"] = [m for x in noms for m in VIDEOS[x]["mesures"][:-1]][:n - 2] + [sol, do]
        _v["air"] = [m for x in noms for m in VIDEOS[x]["air"][:-1]][:n - 2] + [[(0, 91), (1, 86), (2, 83)], [(0, 96)]]

CAPTURE = r"""
const { spawn } = require('node:child_process'), { writeFileSync, mkdirSync, readFileSync, existsSync } = require('node:fs');
const [url, dossier, k, n, total, ips] = process.argv.slice(2), att = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const profil = `${dossier}/chrome-${k}`; mkdirSync(profil);
  const ch = spawn('google-chrome', ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profil}`, '--no-first-run', url], { stdio: 'ignore' });
  const f = `${profil}/DevToolsActivePort`; for (let i = 0; i < 100 && !existsSync(f); i++) await att(100);
  await att(200); const port = readFileSync(f, 'utf8').split('\n')[0]; let v;
  for (let i = 0; i < 60 && !v; i++) { await att(100); v = (await fetch(`http://127.0.0.1:${port}/json`).then(r => r.json()).catch(() => [])).find(x => x.type === 'page' && x.url.includes('recap-scene')); }
  const ws = new WebSocket(v.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0, suite; ws.onmessage = e => suite(JSON.parse(e.data).result);
  const js = expression => new Promise(r => { suite = r; ws.send(JSON.stringify({ id: ++id, method: 'Runtime.evaluate', params: { expression, returnByValue: true, awaitPromise: true } })); });
  await js(`document.fonts.ready.then(() => 1)`);
  for (let i = +k; i < +total; i += +n) {
    const r = await js(`render(${i / ips}), g.canvas.toDataURL('image/jpeg', .95)`);
    if (r.exceptionDetails) { console.error(r.exceptionDetails.exception.description); ch.kill(); process.exit(1); }
    writeFileSync(`${dossier}/${String(i).padStart(4, '0')}.jpg`, Buffer.from(r.result.value.split(',')[1], 'base64'));
  }
  ch.kill(); process.exit(0);
})();
"""


def musique(chemin: Path, v: dict) -> None:
    """Valse à 120 : une mesure dure 1,5 s, et chaque coupe de l'image tombe sur un premier temps."""
    import numpy as np
    f, noire = 44100, .5
    duree = v.get("duree", 26)
    n = int((duree + 3) * f)
    sec, echo = np.zeros((2, n)), np.zeros((2, n))
    hz = lambda m: 440 * 2 ** ((m + v["ton"] - 69) / 12)
    rng = np.random.default_rng(11)

    def poser(t, onde, vol, pan=0., reverb=.3):
        i = int(t * f)
        if i < 0 or i >= n:
            return
        onde = onde[:n - i] * vol
        for c, g in enumerate((np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2))):
            sec[c, i:i + len(onde)] += onde * g
            echo[c, i:i + len(onde)] += onde * g * reverb

    def lame(m, d=1.8):                                           # lame de boîte à musique : partiels un peu faux, qui s'éteignent vite
        x = np.arange(int(d * f)) / f
        return sum(a * np.sin(2 * np.pi * hz(m) * r * x) * np.exp(-x * k) for r, a, k in ((1, 1, 2.6), (2.0, .28, 4), (3.01, .22, 7), (5.4, .13, 16))) * np.minimum(1, x * 900)

    def corde(m, d):
        x = np.arange(int(d * f)) / f
        onde = sum(np.sin(2 * np.pi * hz(m) * k * x * (1 + s)) / k ** 1.8 for k in (1, 2, 3, 4) for s in (-.0018, .0021))
        return onde * np.minimum(1, x / .25) * np.minimum(1, (d - x) / .35)

    def basse(m, d=.7):
        x = np.arange(int(d * f)) / f
        return (np.sin(2 * np.pi * hz(m) * x) + .3 * np.sin(4 * np.pi * hz(m) * x)) * np.exp(-x * 3.5) * np.minimum(1, x * 200)

    for i, m in enumerate((60, 64, 67, 72, 76, 79, 84, 88)):                                      # levée : l'arc-en-ciel se dessine
        poser(i * .12, lame(m + 12), .16, -.6 + i * .17, .5)
    for i, (a, notes) in enumerate(zip(v["mesures"], v["air"])):
        t, plein = 1 + 1.5 * i, 6 <= i <= 14
        dernier = i == len(v["mesures"]) - 1
        for m in a:
            poser(t, corde(m + 12, 2.2 if dernier else 1.7), .035 if plein else .026, 0, .5)
        poser(t, basse(a[0] - 12 if a[0] > 43 else a[0]), .34)
        for b in () if dernier else (1, 2):
            for m in a:
                poser(t + b * noire, lame(m + 24, .5), .05, .35 if b == 1 else -.35)
        for b, m in notes:
            poser(t + b * noire, lame(m, 2.4), .30, .12)
            if plein:
                poser(t + b * noire, lame(m - 12, 1.4), .10, -.25)
        if plein or i >= 4:                                                                      # balai léger sur les temps
            for b, force in ((0, .05), (1, .028), (2, .028)):
                x = np.arange(int(.09 * f)) / f
                poser(t + b * noire, np.diff(rng.normal(0, 1, len(x) + 1)) * np.exp(-x * 55), force, .2, .1)
    for i, t in enumerate(v["coupes"]):                                                                # passage en étoile : souffle, puis poussière d'étoiles
        x = np.arange(int(.5 * f)) / f
        bruit = np.convolve(rng.normal(0, 1, len(x)), np.ones(12) / 12, "same")
        poser(t - .28, bruit * np.sin(np.pi * x / .5) ** 2, .16, 0, .4)
        for k in range(5):
            poser(t + .03 * k, lame((84, 86, 88, 91, 96)[k] + 12, .6), .035, -.5 + k * .25, .7)
    for i, t in enumerate(v["coups"]):
        poser(t, basse(55 + 2 * i, .3), .3)
    for t in v["eclats"]:                                                                         # arpège rapide quand la réponse apparaît
        for k, m in enumerate((72, 76, 79, 84, 88)):
            poser(t - .1 + .04 * k, lame(m + 12, .9), .07, -.4 + k * .2, .6)
    d = int(1.6 * f)
    for c in range(2):                                                                            # réverbération : bruit qui s'éteint
        rep = rng.normal(0, 1, d) * np.exp(-np.arange(d) / f * 4.2)
        taille = n + d
        sec[c] += np.fft.irfft(np.fft.rfft(echo[c], taille) * np.fft.rfft(rep / np.sqrt((rep ** 2).sum()), taille), taille)[:n] * .8
    fin = int(duree * f)
    piste = sec[:, :fin]
    piste *= np.minimum(1, (fin - np.arange(fin)) / (1.0 * f))
    piste = np.tanh(piste / abs(piste).max() * 1.5) * .82
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(f)
        w.writeframes((piste.T * 32767).astype("<i2").tobytes())


def version_site(nom: str) -> None:
    """Version légère pour docs/ : 720 × 1280, et la couverture à la même taille."""
    source, cible = SORTIE / f"recap-{nom}.mp4", DOCS / f"mini-{nom}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source), "-vf", "scale=720:-2:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "27",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(cible)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source.with_suffix(".jpg")), "-vf", "scale=540:-2", "-q:v", "5", str(cible.with_suffix(".jpg"))], check=True)


def produire(nom: str, adresse: str, texte: str) -> None:
    cible, total, debut = SORTIE / f"recap-{nom}.mp4", int(VIDEOS[nom].get("duree", 26) * IPS), time.time()
    with tempfile.TemporaryDirectory(prefix="recap-", ignore_cleanup_errors=True) as d:
        dossier = Path(d)
        (dossier / "capture.cjs").write_text(CAPTURE, encoding="utf-8")
        lots = [subprocess.Popen(["node", str(dossier / "capture.cjs"), adresse, d, str(k), str(CHROMES), str(total), str(IPS)]) for k in range(CHROMES)]
        musique(dossier / "musique.wav", VIDEOS[nom])
        if any([x.wait() for x in lots]) or len(list(dossier.glob("[0-9]*.jpg"))) != total:
            sys.exit(f"{nom} : des images manquent, rien n'a été écrit dans output/")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(IPS), "-i", str(dossier / "%04d.jpg"), "-i", str(dossier / "musique.wav"),
                        "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(cible)], check=True)
        cible.with_suffix(".jpg").write_bytes((dossier / f"{int(2.2 * IPS):04d}.jpg").read_bytes())
    cible.with_suffix(".txt").write_text(texte, encoding="utf-8")
    version_site(nom)
    print(f"ok : {cible} ({cible.stat().st_size / 1e6:.1f} Mo, {time.time() - debut:.0f} s de calcul)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--seulement", choices=VIDEOS)
    p.add_argument("--site-seulement", action="store_true", help="refait seulement docs/mini-*.mp4 à partir de output/")
    a = p.parse_args()
    meta = json.loads((RACINE / "assets" / "meta.json").read_text(encoding="utf-8"))
    decks = meta["decembre"]
    if [[x[0] for x in r["poneys"]] for r in meta["france"]] != FRANCE:
        sys.exit("Le classement français de assets/meta.json a changé : adapter FRANCE ici et dans assets/recap-scene.html")
    if (trio := sorted(decks.values(), reverse=True)[:4])[2] == trio[3]:
        sys.exit("Vidéo « decks » : égalité à la 3e place, le podium est à revoir")
    SORTIE.mkdir(exist_ok=True)
    for nom in [a.seulement] if a.seulement else VIDEOS:
        adresse = f"{SCENE.as_uri()}?video={nom}&site={quote(SITE)}&decks={quote(','.join(f'{NOMS[k]}:{n}' for k, n in decks.items()))}"
        texte = VIDEOS[nom]["texte"].format(site=SITE, total=sum(decks.values()), premier=decks["rainbow-dash"])
        duree = VIDEOS[nom].get("duree", 26)
        print(f"{nom} : {duree * IPS:.0f} images, {duree} s → output/recap-{nom}.mp4, .jpg, .txt et docs/mini-{nom}.mp4, .jpg")
        if a.dry_run:
            print(f"  aperçu : {adresse}&t=8")
        elif a.site_seulement:
            version_site(nom)
        else:
            produire(nom, adresse, texte)
    if a.dry_run:
        print("(simulation : rien n'a été écrit)")


if __name__ == "__main__":
    main()
