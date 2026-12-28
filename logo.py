#!/usr/bin/env python3
"""Le logo de Poney TCG (une licorne qui sort d'une carte) et tout ce qui en découle. Dessin original, aucun visuel Hasbro ou Kayou.

Écrit : assets/marque.svg (en-tête du site), assets/icone-192.png et icone-512.png (application, avec une marge : le téléphone arrondit les bords),
assets/icone-96.png (onglet du navigateur, sans marge),
output/logo/photo-profil.png (YouTube, 800 x 800) et output/logo/banniere.png (YouTube, 2560 x 1440).
Relancer ensuite apercus.py, puis site.py. Dépendances déjà présentes : google-chrome, ffmpeg.

  python3 -I logo.py --dry-run   liste les fichiers sans rien écrire
  python3 -I logo.py
"""
import argparse
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent
ASSETS, SORTIE = RACINE / "assets", RACINE / "output" / "logo"
TRAIT = "#3b1a63"

# Repère de 512 x 512. La carte penche ; la licorne est coupée par le bas de la carte, sa tête et sa corne en sortent.
DESSIN = f"""<defs><clipPath id="lg-carte"><rect x="113" y="134" width="246" height="306" rx="20"/></clipPath><clipPath id="lg-sortie"><path d="M0 0H512V428H359Q356 440 339 440H133Q113 440 113 420V300H0Z"/></clipPath></defs>
<g transform="rotate(-6 242 270)"><rect x="91" y="112" width="290" height="350" rx="38" fill="#fff" stroke="{TRAIT}" stroke-width="12"/>
<g clip-path="url(#lg-carte)"><rect x="113" y="134" width="246" height="306" fill="#bfe6fb"/><g fill="none" stroke-width="21"><circle cx="242" cy="400" r="226" stroke="#ff7d9c"/><circle cx="242" cy="400" r="206" stroke="#ffab6b"/><circle cx="242" cy="400" r="186" stroke="#ffe07a"/><circle cx="242" cy="400" r="166" stroke="#8fe3a4"/><circle cx="242" cy="400" r="146" stroke="#7cc8f5"/></g><circle cx="242" cy="400" r="137" fill="#d9ccfa"/></g>
<g clip-path="url(#lg-sortie)"><g transform="rotate(6 242 270) translate(98 66) scale(.82)" stroke="{TRAIT}" stroke-width="14" stroke-linejoin="round" stroke-linecap="round">
<path d="M206 142C122 116 58 186 70 286C78 352 60 392 20 470H190L220 360Z" fill="#ff7f73"/>
<path d="M200 176C142 182 112 240 126 312C134 366 120 410 96 470H190L222 330Z" fill="#ffd66e" stroke="none"/>
<path d="M150 520C172 410 158 330 168 270C180 180 250 140 310 170C350 190 366 232 386 268C418 280 440 306 430 336C418 370 372 374 336 358C318 352 300 362 298 390C296 420 312 470 330 520Z" fill="#ffe0c4"/>
<path d="M244 152L330 6L310 178Z" fill="#ffd23f"/><path d="M274 118L311 136M296 80L319 91" stroke="#e08a1e" stroke-width="11"/>
<path d="M194 178C184 130 194 94 214 74C242 96 256 132 250 166Z" fill="#ffe0c4"/><path d="M212 150C208 128 210 116 216 106C226 120 230 134 230 148Z" fill="#ff9aa8" stroke="none"/>
<path d="M248 158C208 168 172 210 180 270C186 316 172 356 142 386C200 382 240 338 240 284C242 244 266 222 288 206C292 182 276 160 248 158Z" fill="#35b8ad"/><path d="M246 184C216 200 204 232 208 270C210 298 206 318 198 334" fill="none" stroke="#8be0d6" stroke-width="11"/>
<ellipse cx="312" cy="256" rx="15" ry="24" fill="{TRAIT}" stroke="none"/><circle cx="318" cy="245" r="8" fill="#fff" stroke="none"/><circle cx="400" cy="306" r="7" fill="{TRAIT}" stroke="none"/>
<path d="M356 337Q376 344 393 333" fill="none" stroke-width="10"/><ellipse cx="316" cy="310" rx="25" ry="14" fill="#ff8fa3" opacity=".7" stroke="none"/></g></g>
</g>"""
FOND = """<defs><radialGradient id="lg-fond" cx=".5" cy=".42" r=".7"><stop offset="0" stop-color="#8a4fd6"/><stop offset="1" stop-color="#47217f"/></radialGradient></defs><rect width="512" height="512" fill="url(#lg-fond)"/>"""


def svg(contenu: str, vue: str = "0 0 512 512", taille: str = "") -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vue}"{taille} aria-hidden="true" focusable="false">{contenu}</svg>'


def avatar(px: int, echelle: float) -> str:
    """Le logo sur fond violet, réduit pour que rien ne soit coupé par un rond."""
    d = 256 * (1 - echelle)
    return svg(f'{FOND}<g transform="translate({d + 2:.1f} {d - 6:.1f}) scale({echelle})">{DESSIN}</g>', taille=f' width="{px}" height="{px}" style="display:block"')


# Bannière : YouTube ne montre partout que le rectangle central de 1546 x 423, et une bande de 2560 x 423 sur ordinateur
BANNIERE = """<canvas id="c" width="2560" height="1440" style="display:block"></canvas><script>
const W = 2568, H = 1440, g = document.getElementById('c').getContext('2d');</script><script src="dessins.js"></script><script>
document.fonts.load('700 100px Manjari').then(() => {
  g.fillStyle = degrade(0, H, '#8f7be0', '#c9a6f0', '#ffc9dc', '#fff0d8'); g.fillRect(0, 0, W, H);
  arcEnCiel(W / 2, 1110, 1010, 1, 46, .8); nuage(250, 640, .95, '#fff', .95); nuage(2330, 650, .95, '#fff', .95); nuage(520, 330, .8, '#fff', .7); nuage(2020, 300, .9, '#fff', .7);
  paillettes(1.3, 46, 4, 40, 1000);
  colline(905, 16, 330, 0, '#a5dcc4'); colline(975, 22, 260, 500, '#7cc9a6'); colline(1120, 26, 300, 200, '#5bb08a');
  poney(632, 812, .42, .12); poney(1942, 812, .42, .62, '#d9c8f5', ['#5b3fa0', '#e56fa6', '#8f7be0']); poney(300, 835, .42, .4, '#cfe6fb', ['#3f6fc4', '#ffffff', '#8ec9f2']); poney(2330, 835, .42, .85, '#cdeac0', ['#e5842e', '#ffd66e', '#c2571a']);
  texte('Poney TCG', 668, 210, { c: '#4a1f7a' }); texte('Le guide en français du My Little Pony TCG', 822, 54, { c: '#4a1f7a', esp: 0 });
  document.title = 'fini'; });
</script>"""


def capturer(nom: str, corps: str, larg: int, haut: int, sortie: Path, dossier: Path) -> str:
    source, image = dossier / f"{nom}.html", dossier / f"{nom}.png"
    police = "@font-face{font-family:Manjari;font-weight:700;src:url(manjari-gras.woff2)}body{margin:0}"
    source.write_text(f'<!DOCTYPE html><meta charset="utf-8"><base href="{ASSETS.as_uri()}/"><style>{police}</style>{corps}', encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", f"--user-data-dir={dossier / ('p-' + nom)}", "--no-first-run", "--hide-scrollbars", "--allow-file-access-from-files",
                    f"--window-size={max(larg, 600)},{haut + 200}", "--virtual-time-budget=3000", f"--screenshot={image}", source.as_uri()], check=True, capture_output=True, timeout=60)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", image, "-vf", f"crop={larg}:{haut}:0:0", "-frames:v", "1", "-pix_fmt", "rgb24", sortie], check=True)
    return f"ok : {sortie.relative_to(RACINE)} ({sortie.stat().st_size // 1024} Ko)"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    images = [("photo", avatar(800, .95), 800, 800, SORTIE / "photo-profil.png"), ("i512", avatar(512, .86), 512, 512, ASSETS / "icone-512.png"),
              ("i192", avatar(192, .86), 192, 192, ASSETS / "icone-192.png"), ("i96", avatar(96, 1.12), 96, 96, ASSETS / "icone-96.png"),
              ("banniere", BANNIERE, 2560, 1440, SORTIE / "banniere.png")]
    if a.dry_run:
        print("à écrire : assets/marque.svg,", ", ".join(str(s.relative_to(RACINE)) for *_, s in images))
        return
    SORTIE.mkdir(parents=True, exist_ok=True)
    (ASSETS / "marque.svg").write_text(svg(DESSIN.replace("\n", ""), "60 42 412 442"), encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="logo-", ignore_cleanup_errors=True) as t, ThreadPoolExecutor(4) as pool:
        for ligne in pool.map(lambda x: capturer(*x, Path(t)), images):
            print(ligne)


if __name__ == "__main__":
    main()
