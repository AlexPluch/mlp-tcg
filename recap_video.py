#!/usr/bin/env python3
"""Vidéos récap verticales (1080 × 1920, 26 à 34 s) dans une ambiance de conte, pour TikTok, Reels et Shorts.

  1. ouvre assets/recap-scene.html dans plusieurs Chrome sans fenêtre : render(t) y dessine chaque image ;
  2. compose une musique épique originale (musique.py), calée sur les changements de scène ;
  3. assemble avec ffmpeg et écrit output/recap-<nom>.mp4, .jpg (couverture) et .txt (texte à coller) ;
  4. écrit la version légère du site : docs/mini-<nom>.mp4 (720 × 1280) et .jpg.

Tout est dessiné et composé ici : aucun personnage, logo, visuel de carte ni musique de Hasbro ou Kayou.
Vidéos : tcg (le jeu en 25 s), poney (quel poney es-tu ?), meta et decks (chiffres de assets/meta.json),
         regles (5 règles qu'on oublie), mulligan (garder ou mulligan ?), defi1 (« À toi de jouer » : une situation, un compte à rebours, la réponse).
Usage : python3 -I recap_video.py [--dry-run] [--seulement meta] [--site-seulement] [--musique-seulement] [--essai-pioche]
Dépendances déjà présentes : google-chrome, ffmpeg, node (pour piloter Chrome), python3-numpy.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))                  # « python3 -I » ignore le dossier du script
import musique  # noqa: E402

SCENE, SORTIE = RACINE / "assets" / "recap-scene.html", RACINE / "output"
DOCS = RACINE / "docs"
SITE = "poneytcg.fr"                             # à changer en même temps que SITE dans site.py
IPS, CHROMES = 30, 5
SON = ["-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=.75:attack=2:release=60:level=false", "-ar", "48000"]
NOMS = {"twilight-sparkle": "Twilight Sparkle", "rainbow-dash": "Rainbow Dash", "fluttershy": "Fluttershy", "applejack": "Applejack", "rarity": "Rarity", "pinkie-pie": "Pinkie Pie"}
# Rangs français dessinés par FRANCE dans la scène : à changer aux deux endroits
FRANCE = [["twilight-sparkle"], ["rainbow-dash", "fluttershy", "applejack"], ["rarity", "pinkie-pie"]]

# Pour la musique (musique.py) : coupes = passages en étoile, sur un premier temps (1 s + 1,5 s par mesure) ; coups = ce qui tombe à l'image ; eclats = révélations ;
# attente = passages où la musique retient son souffle avant une réponse ; ton = hauteur, en demi-tons
# style = epique (par défaut), taverne, duel ou velours : on alterne dans cet ordre, jamais deux fois le même de suite
# pioche = True : la mascotte (assets/mascotte.js) présente la vidéo à la place du poney qui passe ; à mettre dans les prochaines vidéos, pas dans celles déjà publiées ou programmées
# generique = seconde où s'insère le générique (assets/generique.js, 1,5 s), juste après l'accroche : une des coupes, 4 en général. À mettre dans toute nouvelle vidéo.
# Les autres temps et « duree » restent ceux de la vidéo sans générique : avec_generique décale tout. Les vidéos publiées avant le 2026-12-29 n'en ont pas.
VIDEOS = {
    "tcg": {
        "style": "taverne", "ton": 0, "coupes": [4, 7, *(10 + 1.5 * i for i in range(6)), 19, 22], "coups": [8.25, 8.57, 8.89], "eclats": [],
        "texte": """Le My Little Pony TCG, c'est quoi ? 🌈 Le jeu de cartes expliqué en 25 secondes ✨
Et toi, tu joues quel poney ? Dis-le en commentaire 👇

Règles, decks et cartes en français, gratuitement : {site}
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes
"""},
    "poney": {
        "ton": 2, "coupes": [4 + 3 * i for i in range(7)], "coups": [], "eclats": [5.5 + 3 * i for i in range(6)],
        "texte": """Quel poney es-tu ? 🦄 6 questions, 6 façons de jouer au My Little Pony TCG ✨
Dis-moi ton résultat en commentaire, et tague ton futur adversaire 👇

Le guide de chaque deck, en français et gratuit : {site}
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes #Quiz
"""},
    "meta": {
        "ton": -2, "coupes": [4, 11.5, 16, 22], "coups": [5 + .5 * i for i in range(6)], "eclats": [7.5, 18.75],
        "texte": """La méta du My Little Pony TCG en décembre 🏰 Quel poney domine ?
{total} decks relevés par DreamTCG, tournois et communauté, surtout en Thaïlande. Petit échantillon, donc une tendance. Decks comptés par personnage principal : 2 des {premier} Rainbow Dash sont en fait des decks à Presents.
Pour la France, c'est mon estimation : je n'ai trouvé aucun résultat de tournoi français. Tu en as un ? Dis-le en commentaire 👇

Chiffres et guides de deck : {site}/meta.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #Meta #JeuDeCartes
"""},
    "regles": {
        "style": "duel", "ton": 3, "duree": 30.5, "coupes": [4 + 4.5 * i for i in range(6)], "coups": [4.95, 9.4, 15.4, 23.0], "eclats": [6 + 4.5 * i for i in range(5)],
        "texte": """5 règles du My Little Pony TCG qu'on oublie tout le temps 🙈 Tu les avais toutes ?
Dis ton score sur 5 en commentaire 👇

Vérifiées dans le règlement officiel v1.3.0. Toutes les règles en français : {site}/regles.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes #Regles
"""},
    "mulligan": {
        "style": "velours", "ton": -3, "duree": 33.5, "coupes": [4, 14.5, 25, 29.5], "coups": [7, 8, 9, 17.5, 18.5, 19.5], "eclats": [10, 20.5], "attente": [(7, 10), (17.5, 20.5)],
        "texte": """Tu gardes ou tu renvoies ? ⏱️ Réponds avant la fin du compte à rebours !
Le repère : 2 personnages à 3 ou moins, dont un à 1 ou 2.

Entraîne-toi avec 6 decks, gratuitement : {site}/essai.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes #Quiz
"""},
    # Série « À toi de jouer » : une situation par vidéo. « site: False » : pas de version légère dans docs/ tant que la vidéo n'est pas publiée
    "defi1": {
        "ton": 1, "duree": 30.5, "site": False, "coupes": [2.5, 14.5, 26.5], "coups": [4.6, 6.6, 9.5, 10.5, 11.5, 12.5, 13.5, 18.0], "eclats": [14.5, 20.5], "attente": [(10, 14.5)],
        "texte": """À toi de jouer ! 🦄 Une étape te sépare de la victoire au My Little Pony TCG. A, B ou C ?
Mets pause si tu veux, puis donne ta réponse en commentaire 👇

Les cartes sont des exemples dessinés, sans aucun effet. Règles 404.3.4a, 404.4.1 et 404.4.2 du règlement officiel v1.3.0.
Entraîne-toi avec six mini-jeux gratuits : {site}/premiere-partie.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #JeuDeCartes #Quiz
"""},
    "decks": {
        "ton": 5, "coupes": [4, 8.5, 13, 17.5, 22], "coups": [5.3, 9.8, 14.3, 17.9, 18.2, 18.6], "eclats": [5.3, 9.8, 14.3, 19],
        "texte": """Les 3 decks les plus joués au My Little Pony TCG en décembre 🏆 Le tien est dedans ?
{total} decks relevés par DreamTCG, tournois et communauté, surtout en Thaïlande. Petit échantillon, donc une tendance. Decks comptés par personnage principal : 2 des {premier} Rainbow Dash sont en fait des decks à Presents.

Comment les jouer, comment les battre : {site}/strategie.html
Site de fan, non officiel.

#MyLittlePonyTCG #MLPTCG #MyLittlePony #TCG #Meta #Decklist
"""},
}


def avec_generique(video: dict) -> dict:
    """Les temps réels de la vidéo : ce qui suit le générique est décalé d'une mesure."""
    g = video.get("generique")
    if not g:
        return video
    if g not in video["coupes"]:
        sys.exit(f"« generique » : {g} n'est pas une coupe de la vidéo ({video['coupes']})")
    d = musique.MESURE
    apres, avant = (lambda t: t + d if t >= g else t), (lambda t: t + d if t > g else t)          # une fin de passage à g reste avant le générique
    return {**video, "duree": video.get("duree", 26) + d, "coupes": [g, *map(apres, video["coupes"])], **{k: [apres(t) for t in video[k]] for k in ("coups", "eclats")},
            **{k: [(apres(a), avant(b)) for a, b in video[k]] for k in ("attente", "calme") if k in video}}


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


def version_site(nom: str) -> None:
    """Version légère pour docs/ : 720 × 1280, et la couverture à la même taille."""
    if not VIDEOS[nom].get("site", True):
        return
    source, cible = SORTIE / f"recap-{nom}.mp4", DOCS / f"mini-{nom}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source), "-vf", "scale=720:-2:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "27",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(cible)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source.with_suffix(".jpg")), "-vf", "scale=540:-2", "-q:v", "5", str(cible.with_suffix(".jpg"))], check=True)


def changer_musique(nom: str) -> None:
    """Remplace seulement le son de output/recap-<nom>.mp4 : les images ne sont ni recalculées ni recompressées."""
    cible = SORTIE / f"recap-{nom}.mp4"
    if not cible.exists():
        sys.exit(f"{cible} n'existe pas : lancer d'abord sans --musique-seulement")
    reelle = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", str(cible)], check=True, capture_output=True, text=True).stdout)
    if abs(reelle - (prevue := avec_generique(VIDEOS[nom]).get("duree", 26))) > .1:
        sys.exit(f"{cible} dure {reelle:.1f} s au lieu de {prevue} s (générique ajouté ou retiré ?) : relancer sans --musique-seulement")
    with tempfile.TemporaryDirectory(prefix="recap-") as d:
        son, neuf = Path(d) / "musique.wav", Path(d) / "video.mp4"
        musique.ecrire(son, avec_generique(VIDEOS[nom]))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(cible), "-i", str(son), "-map", "0:v", "-map", "1:a", "-c:v", "copy", *SON, "-movflags", "+faststart", "-shortest", str(neuf)], check=True)
        cible.write_bytes(neuf.read_bytes())
    version_site(nom)
    print(f"ok : {cible}, nouvelle musique")


def produire(nom: str, adresse: str, texte: str, essai: bool = False) -> None:
    cible, total, debut = (SORTIE / "essai-pioche" if essai else SORTIE) / f"recap-{nom}.mp4", int(avec_generique(VIDEOS[nom]).get("duree", 26) * IPS), time.time()
    cible.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="recap-", ignore_cleanup_errors=True) as d:
        dossier = Path(d)
        (dossier / "capture.cjs").write_text(CAPTURE, encoding="utf-8")
        lots = [subprocess.Popen(["node", str(dossier / "capture.cjs"), adresse, d, str(k), str(CHROMES), str(total), str(IPS)]) for k in range(CHROMES)]
        musique.ecrire(dossier / "musique.wav", avec_generique(VIDEOS[nom]))
        if any([x.wait() for x in lots]) or len(list(dossier.glob("[0-9]*.jpg"))) != total:
            sys.exit(f"{nom} : des images manquent, rien n'a été écrit dans output/")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(IPS), "-i", str(dossier / "%04d.jpg"), "-i", str(dossier / "musique.wav"),
                        "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        *SON, "-movflags", "+faststart", "-shortest", str(cible)], check=True)
        cible.with_suffix(".jpg").write_bytes((dossier / f"{int(2.2 * IPS):04d}.jpg").read_bytes())
    cible.with_suffix(".txt").write_text(texte, encoding="utf-8")
    if not essai:
        version_site(nom)
    print(f"ok : {cible} ({cible.stat().st_size / 1e6:.1f} Mo, {time.time() - debut:.0f} s de calcul)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--seulement", choices=VIDEOS)
    p.add_argument("--site-seulement", action="store_true", help="refait seulement docs/mini-*.mp4 à partir de output/")
    p.add_argument("--musique-seulement", action="store_true", help="refait le son de output/recap-*.mp4, sans recalculer les images")
    p.add_argument("--essai-pioche", action="store_true", help="essai avec la mascotte dans output/essai-pioche/ : ni output/recap-*, ni docs/ ne changent")
    a = p.parse_args()
    if a.essai_pioche and (not a.seulement or a.site_seulement or a.musique_seulement):
        p.error("--essai-pioche s'utilise avec --seulement <nom>, sans autre option que --dry-run")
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
        duree, g = avec_generique(VIDEOS[nom]).get("duree", 26), VIDEOS[nom].get("generique")
        adresse += f"&generique={g}" if g else ""
        adresse += "&pioche=1" if a.essai_pioche or VIDEOS[nom].get("pioche") else ""
        if a.essai_pioche:
            print(f"essai avec Pioche : {duree * IPS:.0f} images → output/essai-pioche/recap-{nom}.mp4, .jpg, .txt (rien d'autre n'est écrit)")
            print(f"  aperçu : {adresse}&t=8") if a.dry_run else produire(nom, adresse, texte, essai=True)
            continue
        print(f"{nom} : {duree * IPS:.0f} images, {duree} s → output/recap-{nom}.mp4, .jpg, .txt{f' et docs/mini-{nom}.mp4, .jpg' if VIDEOS[nom].get("site", True) else ""}, {f'générique à {g} s' if g else 'sans générique'}, musique {VIDEOS[nom].get('style', 'epique')}")
        if a.dry_run:
            print(f"  aperçu : {adresse}&t=8")
        elif a.musique_seulement:
            changer_musique(nom)
        elif a.site_seulement:
            version_site(nom)
        else:
            produire(nom, adresse, texte)
    if a.dry_run:
        print("(simulation : rien n'a été écrit)")


if __name__ == "__main__":
    main()
