// Générique des vidéos verticales, « La licorne bondit » : 1,5 s, une mesure de la musique. Dessin original.
// generique(t) dessine l'image à la seconde t du générique. À charger après dessins.js, avec W = 1080 et H = 1920.
// Les tracés de la licorne et de la carte sont ceux de DESSIN dans logo.py : si le logo change, les reprendre ici.
const DUREE_GENERIQUE = 1.5;
const generique = (() => {
  const TRAIT = '#3b1a63', CX = W / 2, CY = 800, ECH = 1.95;          // la carte du logo, centrée en (236, 287), agrandie 1,95 fois
  const GALOP = [0, .125, .25], SORT = .5, NOM = [.72, .86], ECLAT = 1.0;   // mêmes instants que le son dans musique.py (Epique.generique)
  const P = (d, plein, trait = TRAIT, ep = 14) => { const p = new Path2D(d); if (plein) { g.fillStyle = plein; g.fill(p); } if (trait) { g.strokeStyle = trait; g.lineWidth = ep; g.stroke(p); } };
  const ressort = k => k <= 0 ? 0 : k >= 1 ? 1 : 1 - Math.exp(-6 * k) * Math.cos(9 * k) * (1 - k);   // dépasse un peu, puis se pose

  function licorne() {                                                // les tracés du logo
    g.lineJoin = g.lineCap = 'round'; const o = (x, y, a, b, c) => { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, a, b, 0, 0, TAU); g.fill(); };
    P('M206 142C122 116 58 186 70 286C78 352 60 392 20 470H190L220 360Z', '#ff7f73');
    P('M200 176C142 182 112 240 126 312C134 366 120 410 96 470H190L222 330Z', '#ffd66e', null);
    P('M150 520C172 410 158 330 168 270C180 180 250 140 310 170C350 190 366 232 386 268C418 280 440 306 430 336C418 370 372 374 336 358C318 352 300 362 298 390C296 420 312 470 330 520Z', '#ffe0c4');
    P('M244 152L330 6L310 178Z', '#ffd23f'); P('M274 118L311 136M296 80L319 91', null, '#e08a1e', 11);
    P('M194 178C184 130 194 94 214 74C242 96 256 132 250 166Z', '#ffe0c4'); P('M212 150C208 128 210 116 216 106C226 120 230 134 230 148Z', '#ff9aa8', null);
    P('M248 158C208 168 172 210 180 270C186 316 172 356 142 386C200 382 240 338 240 284C242 244 266 222 288 206C292 182 276 160 248 158Z', '#35b8ad'); P('M246 184C216 200 204 232 208 270C210 298 206 318 198 334', null, '#8be0d6', 11);
    o(312, 256, 15, 24, TRAIT); o(318, 245, 8, 8, '#fff'); o(400, 306, 7, 7, TRAIT); P('M356 337Q376 344 393 333', null, TRAIT, 10); g.globalAlpha *= .7; o(316, 310, 25, 14, '#ff8fa3');
  }
  function cadre() { g.shadowColor = '#1d0b3a88'; g.shadowBlur = 50; g.shadowOffsetY = 26; boite(91, 112, 290, 350, 38, '#fff'); g.shadowColor = 'transparent'; g.lineWidth = 12; g.strokeStyle = TRAIT; g.beginPath(); g.roundRect(91, 112, 290, 350, 38); g.stroke(); }
  function dos() {                                                    // dos de carte à nous : arc-en-ciel et étoile
    cadre(); g.save(); g.beginPath(); g.roundRect(113, 134, 246, 306, 20); g.clip(); g.fillStyle = degrade(134, 440, '#9a63e6', '#5a2c9e'); g.fillRect(113, 134, 246, 306);
    arcEnCiel(236, 287, 104, 2, 9, 1); g.restore(); etoile(236, 287, 38, '#ffe07a');
  }
  function face(k) {
    cadre(); g.save(); g.beginPath(); g.roundRect(113, 134, 246, 306, 20); g.clip(); g.fillStyle = '#bfe6fb'; g.fillRect(113, 134, 246, 306);
    g.lineWidth = 21.5; ['#ff7d9c', '#ffab6b', '#ffe07a', '#8fe3a4', '#7cc8f5'].forEach((c, i) => { g.strokeStyle = c; g.beginPath(); g.arc(242, 400, 226 - 20 * i, 0, TAU); g.stroke(); }); rond(242, 400, 137, '#d9ccfa'); g.restore();
    if (k <= 0) return;
    g.save(); g.clip(new Path2D('M-400 -400H900V428H359Q356 440 339 440H133Q113 440 113 420V300H-400Z'));   // elle sort par le haut, le bas de la carte la coupe
    g.translate(242, 270); g.rotate(6 * PI / 180); g.translate(-242, -270);
    g.translate(236, 440); g.rotate(-.35 * (1 - k)); g.scale(k * (1 + .12 * (1 - k)), k); g.translate(-236, -440 + 90 * (1 - Math.min(1, k)));
    g.translate(98, 66); g.scale(.82, .82); licorne(); g.restore();
  }

  function dessiner(t) {
    const boum = Math.max(0, 1 - Math.max(0, t - SORT) / .28) * (t >= SORT), cogne = GALOP.reduce((s, x, i) => s + (t >= x ? Math.exp(-(t - x) * 22) * [.55, .7, 1][i] : 0), 0);
    // fond du logo, rayons qui s'allument à la sortie
    const f = g.createRadialGradient(CX, CY, 40, CX, CY, 1250); f.addColorStop(0, '#a568f0'); f.addColorStop(.45, '#7a40c8'); f.addColorStop(1, '#3a1a6e'); g.fillStyle = f; g.fillRect(0, 0, W, H);
    const lum = prog(t, SORT, .12); g.save(); g.translate(CX, CY); g.rotate(t * .35); g.fillStyle = `rgba(255,240,200,${.05 + .13 * lum})`; for (let i = 0; i < 16; i++) { g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 1800, i * TAU / 16, (i + .5) * TAU / 16); g.fill(); } g.restore();
    // l'arc-en-ciel part en anneaux
    const a = prog(t, SORT, .55); if (a > 0 && a < 1) ARC.forEach((c, i) => { g.globalAlpha = 1 - a * a; g.strokeStyle = c; g.lineWidth = 40 * (1 - a) + 4; g.beginPath(); g.arc(CX, CY, Math.max(1, 1150 * sortie(a) - i * 42), 0, TAU); g.stroke(); }); g.globalAlpha = 1;
    paillettes(t, 34, 12);
    // étoiles projetées, derrière la carte
    const s = prog(t, SORT, .75); if (s > 0) for (let i = 0; i < 30; i++) { const an = i * TAU / 30 + alea(i) * .3, d = (430 + 420 * alea(i + 40)) * sortie(s); etoile(CX + d * Math.cos(an), CY + d * Math.sin(an) * 1.15 + 160 * s * s, (14 + 24 * alea(i + 9)) * (1 - s * s), ARC[i % 6], an + t * 5); }
    // la carte tremble au galop, prend son élan, se retourne, puis la licorne en sort
    const q = doux(prog(t, .29, .2)), dosVu = q < .5, sx = Math.max(.03, Math.abs(Math.cos(q * PI))), elan = Math.sin(PI * prog(t, .25, .27));
    const e = ECH * mix(.86, 1, prog(t, .3, .2)) * (1 + .07 * cogne + .10 * boum), r = -6 * PI / 180 + .075 * Math.sin(t * 95) * (1 - prog(t, .25, .06)) * (.35 + cogne);
    g.save(); g.translate(CX, CY - 26 * cogne - 70 * elan); g.rotate(r); g.scale(e * sx, e); g.translate(-236, -287); dosVu ? dos() : face(ressort(prog(t, SORT - .04, .46))); g.restore();
    if (boum > .55) { g.globalAlpha = (boum - .55) * .7; g.fillStyle = '#fff6dc'; g.fillRect(0, 0, W, H); g.globalAlpha = 1; }   // un seul éclair, court et partiel
    // le nom, mot par mot, posé sur les notes
    g.font = `700 168px ${POLICE}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    const l1 = g.measureText('Poney').width, l2 = g.measureText('TCG').width, esp = 44, x0 = CX - (l1 + esp + l2) / 2;
    [['Poney', x0 + l1 / 2, '#fff'], ['TCG', x0 + l1 + esp + l2 / 2, '#ffe07a']].forEach(([m, x, c], i) => { const k = prog(t, NOM[i], .16); if (k > 0) place(x, 1420 + 90 * (1 - sortie(k)), mix(.5, 1, rebond(k)) * (1 + .05 * Math.exp(-Math.abs(t - ECLAT) * 18)), 0, () => { g.strokeStyle = TRAIT; g.lineWidth = 40; g.strokeText(m, 0, 0); g.fillStyle = c; g.fillText(m, 0, 0); }, Math.min(1, k * 3)); });
    // la corne brille sur la dernière note
    const b = prog(t, ECLAT - .03, .42); if (b > 0 && b < 1) { const n = Math.sin(PI * Math.sqrt(b)); eclat(CORNE[0], CORNE[1], 190 * n, .95, '#fffbe6'); eclat(CORNE[0], CORNE[1], 90 * n, 1, '#fff'); }
  }
  const CORNE = [CX + (368.6 - 236) * ECH * 1 - 30, CY + (71 - 287) * ECH - 12];
  return dessiner;
})();
