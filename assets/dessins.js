// Dessins communs aux vidéos (recap-scene.html, tuto-scene.html). Tout est original : aucun visuel Hasbro ou Kayou.
// La page qui charge ce fichier définit avant W, H et g (le contexte du canvas).
const PI = Math.PI, TAU = 2 * PI, POLICE = 'Manjari, Ubuntu, sans-serif';
const borne = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), mix = (a, b, k) => a + (b - a) * k;
const prog = (t, a, d) => borne((t - a) / d), doux = k => k * k * (3 - 2 * k), sortie = k => 1 - (1 - k) ** 3;
const rebond = k => k <= 0 ? 0 : k >= 1 ? 1 : 1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2;
const alea = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const degrade = (y0, y1, ...c) => { const d = g.createLinearGradient(0, y0, 0, y1); c.forEach((x, i) => d.addColorStop(i / (c.length - 1), x)); return d; };
const place = (x, y, e, r, f, a = 1) => { g.save(); g.translate(x, y); g.rotate(r); g.scale(e, e); g.globalAlpha *= a; f(); g.restore(); };
const rond = (x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); };
const boite = (x, y, w, h, r, c) => { g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
const ARC = ['#ff7d9c', '#ffab6b', '#ffe07a', '#8fe3a4', '#7cc8f5', '#b79af0'];

function etoile(x, y, r, c, rot = 0, branches = 5, creux = .48) {
  g.save(); g.translate(x, y); g.rotate(rot); g.fillStyle = c; g.beginPath();
  for (let i = 0; i < branches * 2; i++) { const q = i % 2 ? r * creux : r, a = i * PI / branches - PI / 2; g.lineTo(q * Math.cos(a), q * Math.sin(a)); }
  g.closePath(); g.lineJoin = 'round'; g.lineWidth = r * .22; g.strokeStyle = c; g.stroke(); g.fill(); g.restore();
}
const eclat = (x, y, r, a = 1, c = '#fff') => { g.save(); g.globalAlpha *= a; etoile(x, y, r, c, 0, 4, .16); g.restore(); };
function paillettes(t, n, graine, y0 = 0, y1 = H) {
  for (let i = 0; i < n; i++) {
    const v = .5 + .5 * Math.sin(t * (2 + 3 * alea(i + graine)) + i * 7);
    eclat(alea(i * 3 + graine) * W, y0 + ((alea(i * 5 + graine) * (y1 - y0) - t * 18 * alea(i)) % (y1 - y0) + (y1 - y0)) % (y1 - y0), 6 + 15 * alea(i * 9 + graine), v * .9);
  }
}
function nuage(x, y, e, c = '#fff', a = 1) {
  place(x, y, e, 0, () => { g.fillStyle = c; g.beginPath();
    for (const [a, b, r] of [[-120, 10, 58], [-55, -32, 74], [35, -46, 88], [115, -4, 64]]) { g.moveTo(a + r, b); g.arc(a, b, r, 0, TAU); } g.roundRect(-178, 0, 357, 68, 34); g.fill(); }, a);
}
function arcEnCiel(cx, cy, r, k, ep = 34, a = 1) {
  g.save(); g.globalAlpha *= a; g.lineWidth = ep + 1.5; g.lineCap = 'butt';
  ARC.forEach((c, i) => { g.strokeStyle = c; g.beginPath(); g.arc(cx, cy, r - i * ep, PI, PI + PI * k); g.stroke(); });
  g.restore();
}
function colline(y, amp, per, dec, c) {
  g.fillStyle = c; g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 12) g.lineTo(x, y + amp * Math.sin((x + dec) / per) + amp * .4 * Math.sin((x + dec) / per * 2.3 + 1)); g.lineTo(W, H); g.fill();
}
function chateau(x, y, e, t) {
  place(x, y, e, 0, () => {
    const tour = (x, l, h, toit) => { boite(x - l / 2, -h, l, h + 20, 6, degrade(-h, 0, '#fff4fb', '#e3cdf2'));
      g.fillStyle = toit; g.beginPath(); g.moveTo(x - l * .68, -h + 6); g.quadraticCurveTo(x - l * .1, -h - l * .7, x, -h - l * 1.6); g.quadraticCurveTo(x + l * .1, -h - l * .7, x + l * .68, -h + 6); g.fill();
      g.fillStyle = '#ffe07a'; const f = Math.sin(t * 5 + x) * 5; g.beginPath(); g.moveTo(x, -h - l * 1.6 - 44); g.quadraticCurveTo(x + 24, -h - l * 1.6 - 38 + f, x + 46, -h - l * 1.6 - 28 + f); g.lineTo(x, -h - l * 1.6 - 14); g.fill(); g.fillRect(x - 2, -h - l * 1.6 - 44, 4, 50);
      g.fillStyle = '#ffd27a'; g.beginPath(); g.roundRect(x - l * .13, -h + l * .45, l * .26, l * .44, [l * .13, l * .13, 3, 3]); g.fill(); };
    tour(-135, 74, 170, '#f28fb8'); tour(135, 74, 190, '#8ec9f2'); tour(-66, 84, 265, '#a98be6'); tour(74, 84, 240, '#f7a86f'); tour(0, 104, 350, '#e56fa6');
    boite(-172, -112, 344, 134, 8, degrade(-112, 10, '#fdeef8', '#d9c0ec')); for (let i = -4; i <= 4; i++) boite(i * 39 - 13, -128, 26, 24, 4, '#fdeef8');
    g.fillStyle = '#8b62b8'; g.beginPath(); g.roundRect(-32, -72, 64, 94, [32, 32, 0, 0]); g.fill();
  });
}

// Poney original, vu de profil, au galop. phase : 0 à 1 par foulée
function poney(x, y, e, phase, robe = '#ffe0c4', crins = ['#35b8ad', '#ff8f7a', '#ffd66e']) {
  const p = phase * TAU, saut = -16 * Math.abs(Math.sin(p));
  place(x, y + saut * e, e, -.05 * Math.cos(p), () => {
    const ombre = '#efbf9f', jambe = (x, y, dec, c, avant) => {
      const a = Math.sin(p + dec) * .75, pli = Math.max(0, Math.cos(p + dec)) * (avant ? -1.0 : 1.0);
      g.save(); g.translate(x, y); g.rotate(-a); g.strokeStyle = c; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = 38; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, 58); g.stroke();
      g.translate(0, 58); g.rotate(pli); g.lineWidth = 31; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, 54); g.stroke(); g.lineWidth = 34; g.strokeStyle = '#c98a78'; g.beginPath(); g.moveTo(0, 58); g.lineTo(0, 63); g.stroke(); g.restore(); };
    // queue
    crins.forEach((c, i) => { const o = Math.sin(p + i * .7) * 14; g.strokeStyle = c; g.lineWidth = 34 - i * 5; g.lineCap = 'round'; g.beginPath(); g.moveTo(-112, -28 + i * 6); g.bezierCurveTo(-190, -96 + i * 30 + o, -230, -10 + i * 26, -292 + i * 16, -46 + i * 40 + o * 1.6); g.stroke(); });
    jambe(-78, 26, 2.6, ombre, false); jambe(72, 30, .5, ombre, true);
    // corps et encolure
    g.fillStyle = robe; g.beginPath(); g.moveTo(-124, -8); g.bezierCurveTo(-128, -76, -58, -82, 0, -66); g.bezierCurveTo(46, -56, 66, -96, 92, -158); g.bezierCurveTo(112, -196, 176, -176, 168, -128);
    g.bezierCurveTo(158, -74, 128, -40, 112, 6); g.bezierCurveTo(98, 60, 40, 58, -6, 48); g.bezierCurveTo(-60, 64, -122, 62, -124, -8); g.fill();
    jambe(-94, 22, 2.0, robe, false); jambe(88, 24, -.2, robe, true);
    // tête
    g.save(); g.translate(142, -172); g.rotate(.22 + .05 * Math.sin(p)); g.fillStyle = ombre; g.beginPath(); g.moveTo(-8, -44); g.quadraticCurveTo(-2, -102, 22, -104); g.quadraticCurveTo(38, -76, 24, -38); g.fill();
    g.fillStyle = robe; g.beginPath(); g.ellipse(0, 0, 66, 56, 0, 0, TAU); g.fill(); g.beginPath(); g.ellipse(62, 20, 42, 31, .16, 0, TAU); g.fill();
    g.beginPath(); g.moveTo(-30, -40); g.quadraticCurveTo(-30, -100, -6, -108); g.quadraticCurveTo(14, -80, 6, -42); g.fill();
    g.strokeStyle = '#6b3a4f'; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.arc(24, -6, 15, .15 * PI, .85 * PI); g.stroke(); for (const a of [.2, .42]) { g.beginPath(); g.moveTo(24 + 15 * Math.cos(a), -6 + 15 * Math.sin(a)); g.lineTo(24 + 25 * Math.cos(a - .1), -6 + 25 * Math.sin(a - .1)); g.stroke(); }
    g.lineWidth = 5; g.beginPath(); g.arc(68, 24, 17, .2 * PI, .62 * PI); g.stroke(); rond(88, 10, 4, '#c98a78'); g.globalAlpha = .5; rond(14, 26, 14, '#ff9aa8'); g.globalAlpha = 1; g.restore();
    // crinière
    crins.forEach((c, i) => { const o = Math.sin(p + 1 + i * .8) * 11; g.strokeStyle = c; g.lineWidth = 36 - i * 5; g.lineCap = 'round'; g.beginPath(); g.moveTo(136 - i * 5, -226 + i * 12); g.bezierCurveTo(68 - i * 4, -238 + i * 24 + o, 62, -168 + i * 20, 2 + i * 12, -150 + i * 34 + o * 1.4); g.stroke(); });
    g.strokeStyle = crins[1]; g.lineWidth = 26; g.beginPath(); g.moveTo(130, -226); g.quadraticCurveTo(176, -240, 184, -196); g.stroke();
  });
}

function texte(s, y, taille, { c = '#5b2a72', t = 9, a = 0, bord = '#fff', poids = 700, x = W / 2, esp = .055 } = {}) {   // chaque mot arrive en rebondissant
  g.font = `${poids} ${taille}px ${POLICE}`; g.textBaseline = 'middle'; g.textAlign = 'left';
  const mots = s.split(' '), esc = g.measureText(' ').width, l = mots.map(m => g.measureText(m).width); let px = x - (l.reduce((q, w) => q + w, 0) + esc * (mots.length - 1)) / 2;
  mots.forEach((m, i) => { const k = prog(t, a + i * esp, .4); if (k > 0) place(px + l[i] / 2, y + (1 - sortie(k)) * 40, mix(.6, 1, rebond(k)), 0, () => { g.lineJoin = 'round'; if (bord) { g.strokeStyle = bord; g.lineWidth = taille * .2; g.strokeText(m, -l[i] / 2, 0); } g.fillStyle = c; g.fillText(m, -l[i] / 2, 0); }, borne(k * 3)); px += l[i] + esc; });
}

function carte(x, y, e, r, c, n, sym = 1) {
  place(x, y, e, r, () => { g.shadowColor = '#4a1f6655'; g.shadowBlur = 26; g.shadowOffsetY = 12; boite(-110, -152, 220, 304, 26, '#fff'); g.shadowColor = 'transparent'; boite(-96, -138, 192, 276, 18, c);
    for (let i = 0; i < 6; i++) eclat(-70 + 140 * alea(i + 3), -110 + 210 * alea(i + 8), 12, .5); if (sym) etoile(0, -18, 54, '#fff6d8'); if (n != null) { rond(66, 106, 40, '#fff'); g.font = `700 58px ${POLICE}`; g.fillStyle = '#5b2a72'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(n, 66, 113); } });
}

// Symboles originaux : ils disent le style de jeu, ce ne sont pas ceux des personnages
const SYMBOLES = {
  livre(t) { const o = .06 * Math.sin(t * 5); for (const s of [-1, 1]) { g.save(); g.scale(s, 1); g.rotate(o); g.fillStyle = '#6a3aa8'; g.beginPath(); g.roundRect(-4, -98, 172, 204, 14); g.fill(); g.fillStyle = '#fffaf0'; g.beginPath(); g.moveTo(0, -80); g.quadraticCurveTo(80, -116, 154, -86); g.lineTo(154, 86); g.quadraticCurveTo(80, 58, 0, 92); g.fill(); g.strokeStyle = '#cdb6e6'; g.lineWidth = 8; g.lineCap = 'round'; for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(28, -44 + i * 34); g.quadraticCurveTo(80, -66 + i * 34, 126, -50 + i * 34); g.stroke(); } g.restore(); } for (let i = 0; i < 5; i++) { const k = (t * .7 + i / 5) % 1; etoile((i - 2) * 46 + 16 * Math.sin(t * 4 + i), -100 - 120 * k, 20 * (1 - k) + 5, '#ffe07a', t * 2 + i); } },
  vent(t) { g.lineCap = 'round'; [['#fff', -70, 210], ['#ffe07a', 0, 250], ['#fff', 70, 180]].forEach(([c, y, l], i) => { const d = 24 * Math.sin(t * 8 + i); g.strokeStyle = c; g.lineWidth = 30; g.beginPath(); g.moveTo(-l + d, y); g.lineTo(70 + d, y); g.arc(70 + d, y - (i === 2 ? -44 : 44), 44, i === 2 ? -PI / 2 : PI / 2, i === 2 ? PI * .75 : -PI * .75, i !== 2); g.stroke(); }); },
  bouclier(t) { const e = 1 + .04 * Math.sin(t * 6); g.scale(e, e); g.fillStyle = '#fff'; const f = q => { g.beginPath(); g.moveTo(0, -130 * q); g.quadraticCurveTo(66 * q, -92 * q, 118 * q, -96 * q); g.quadraticCurveTo(130 * q, 70 * q, 0, 142 * q); g.quadraticCurveTo(-130 * q, 70 * q, -118 * q, -96 * q); g.quadraticCurveTo(-66 * q, -92 * q, 0, -130 * q); g.fill(); }; f(1); g.fillStyle = '#e8b93a'; f(.84); g.fillStyle = '#fff'; g.beginPath(); g.ellipse(0, 30, 40, 32, 0, 0, TAU); g.fill(); for (const [x, y] of [[-48, -16], [-18, -42], [18, -42], [48, -16]]) rond(x, y, 17, '#fff'); },
  jarre(t) { const l = ['#fff', '#ffe07a']; for (let i = 0; i < 3; i++) { const x = (i - 1) * 118, on = Math.sin(t * 6 - i) > -.4; boite(x - 46, -78, 92, 170, 26, '#ffffff'); boite(x - 34, -8 + (i === 2 ? 40 : 0), 68, 88 - (i === 2 ? 40 : 0), 16, on ? '#ffd24a' : '#ffb84a'); boite(x - 36, -104, 72, 32, 10, '#7a3a10'); } etoile(0, -160 + 10 * Math.sin(t * 5), 40, '#ffe07a', Math.sin(t * 3) * .2); },
  piege(t) { place(0, 0, 1, -.08 + .05 * Math.sin(t * 5), () => { boite(-92, -132, 184, 264, 24, '#fff'); boite(-78, -118, 156, 236, 16, '#6d6fc0'); g.font = `700 190px ${POLICE}`; g.fillStyle = '#ffe9f4'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('?', 0, 18); }); for (let i = 0; i < 6; i++) { const a = i * TAU / 6 + t; eclat(170 * Math.cos(a), 160 * Math.sin(a), 26, .5 + .5 * Math.sin(t * 7 + i)); } },
  cadeau(t) { const o = 12 * Math.abs(Math.sin(t * 6)); boite(-104, -30, 208, 148, 16, '#fff'); boite(-22, -30, 44, 148, 0, '#ffd24a'); g.save(); g.translate(0, -o); boite(-122, -82, 244, 60, 16, '#ffe3f0'); boite(-22, -82, 44, 60, 0, '#ffd24a'); g.strokeStyle = '#ffd24a'; g.lineWidth = 22; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(s * 44, -108, 42, 24, s * -.45, 0, TAU); g.stroke(); } g.restore(); for (let i = 0; i < 8; i++) { const k = (t * .9 + i / 8) % 1, a = -PI * (.15 + .7 * i / 7); g.globalAlpha = 1 - k; boite(190 * k * Math.cos(a) - 8, -110 + 170 * k * Math.sin(a), 18, 18, 4, ARC[i % 6]); g.globalAlpha = 1; } },
};
const DECKS = [['Twilight Sparkle', 'Choisis le bon moment', 'livre', '#9a6be0', '#5b2f9e'], ['Rainbow Dash', 'Attaque dès le début', 'vent', '#4fb6f2', '#1668a8'], ['Fluttershy', 'Tiens bon, puis renverse', 'bouclier', '#f3cf55', '#b98a10'],
  ['Applejack', "Garde de l'énergie", 'jarre', '#ff9f52', '#b8560b'], ['Rarity', 'Tends des pièges', 'piege', '#a9b0f2', '#5b5f97'], ['Pinkie Pie', 'Équipe tes personnages', 'cadeau', '#ff8fc0', '#b32a74']];
