// Ta première vraie partie : l'écran. Les règles et l'adversaire sont dans moteur-partie.js, testé par tests/moteur-partie.mjs.
(() => {
  let g; const W = 240, H = 130;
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

  // Moteur de « Ta première vraie partie » : starters Twilight Sparkle et Pinkie Pie, règlement v1.3.0. Aucun affichage ici.
// Textes des cartes relus sur PonyRec le 2026-12-29. Aucune de ces cartes n'a de Pre-plan, d'effet « Tap » ni de Present.
// Une partie est un générateur : il rend soit une question { q, j, options… } et attend la réponse, soit un événement { evt, texte… }.
const MOTEUR = (() => {
  const P = (n, c, i, x = '', plus = {}) => ({ t: 'p', n, c, i, x, ...plus }), E = (n, c, x, plus) => ({ t: 'e', n, c, x, ...plus }), O = (n, c, x, plus) => ({ t: 'o', n, c, x, ...plus });
  const TW = 'Twilight Sparkle', PP = 'Pinkie Pie', HIBOU = 'Owlowiscious', GUMMY = 'Gummy';
  const CARTES = {
    'SD01A-SR01': P(TW, 5, 5, 'Appear : si tu as un Owlowiscious en jeu, retire un personnage adverse d\'Inspiration 5 ou moins.', { arrive: function* (G, j) { if (enJeu(G, j, HIBOU)) yield* retirerAuChoix(G, j, 5); } }),
    'SD01A-SR02': P(HIBOU, 3, 4, 'Appear : une de tes Twilight Sparkle gagne +2 jusqu\'à la fin du tour.', { arrive: (G, j) => bonus(G, j, j, 2, TW) }),
    'SD01A-U01': P(TW, 3, 4, 'Appear : elle gagne +2 jusqu\'à la fin du tour.', { arrive: function* (G, j, i) { G.j[j].cases[i].plus += 2; yield dit(`${TW} gagne +2 jusqu'à la fin du tour.`, { fx: ['bonus', j, i, 2] }); } }),
    'SD01A-U02': P(TW, 6, 8), 'SD01A-U03': P('Spike', 3, 4, 'Farewell : pioche 2 cartes, puis défausse 1 carte.', { part: (G, j) => piocheDefausse(G, j, 2, 1) }),
    'SD01A-U04': P('Spike', 2, 3, 'Appear : défausse 1 carte, puis pioche 1 carte.', { arrive: function* (G, j) { yield* defausser(G, j, 1); yield* piocher(G, j, 1); } }),
    'SD01A-C01': P(TW, 3, 5), 'SD01A-C02': P(TW, 2, 4), 'SD01A-C03': P('Spike', 4, 6), 'SD01A-C04': P('Spike', 1, 2),
    'SD01A-C05': P(HIBOU, 2, 3, 'Appear : révèle la carte du dessus de ton deck, puis laisse-la dessus ou mets-la dessous.', { arrive: (G, j) => reveler(G, j) }),
    'SD01A-SPR01': E('Field Reference', 2, 'Une de tes Twilight Sparkle gagne +2 jusqu\'à la fin du tour.', { possible: (G, j) => enJeu(G, j, TW), sinon: 'Il te faut une Twilight Sparkle en jeu.', joue: (G, j) => bonus(G, j, j, 2, TW) }),
    'SD01A-SPR02': E('Search the Library', 3, 'Pioche 2 cartes.', { joue: (G, j) => piocher(G, j, 2) }),
    'SD01A-SPR03': E('Experience Report', 3, 'Un de tes personnages ne peut pas être retiré pendant un Contact jusqu\'à la fin du tour.', { possible: (G, j) => G.j[j].cases.some(Boolean), sinon: 'Il te faut un personnage en jeu.', joue: (G, j) => proteger(G, j) }),
    'SD01A-SPR04': O('Guiding Tome', 2, 'Seulement sur une Twilight Sparkle. Les personnages à côté d\'elle gagnent +1.', { sur: TW }),
    'SD01C-SR01': P(PP, 2, 3, 'Elle a +2 tant qu\'un de tes personnages porte un Objet.', { continu: (G, j) => G.j[j].cases.some(o => o && o.objet) ? 2 : 0 }),
    'SD01C-SR02': P(GUMMY, 1, 1, 'Farewell : pioche 1 carte, puis défausse 1 carte.', { part: (G, j) => piocheDefausse(G, j, 1, 1) }),
    'SD01C-U01': P(PP, 2, 4), 'SD01C-U02': P(PP, 3, 4, 'Elle a +2 pendant ton tour tant qu\'un Objet est dans ta défausse.', { continu: (G, j) => G.actif === j && G.j[j].defausse.some(n => CARTES[n].t === 'o') ? 2 : 0 }),
    'SD01C-U03': P('Mrs. Cake', 4, 5, 'Appear : un personnage adverse a -2 jusqu\'à la fin du tour.', { arrive: (G, j) => bonus(G, j, 1 - j, -2) }),
    'SD01C-U04': P(GUMMY, 3, 4, 'Il a +2 pendant ton tour.', { continu: (G, j) => G.actif === j ? 2 : 0 }),
    'SD01C-C01': P(PP, 2, 3, 'À la fin de ton tour, si tu as un Gummy en jeu, pioche 1 carte.', { finTour: function* (G, j) { if (enJeu(G, j, GUMMY)) { yield dit(`${PP} : tu as un Gummy en jeu, donc tu pioches.`, { de: j, texteLui: `Sa ${PP} le fait piocher, grâce à Gummy.` }); yield* piocher(G, j, 1); } } }),
    'SD01C-C02': P(PP, 6, 8), 'SD01C-C03': P('Mrs. Cake', 4, 6), 'SD01C-C04': P(GUMMY, 3, 5), 'SD01C-C05': P(GUMMY, 1, 2),
    'SD01C-SPR01': E('Blue Curse', 2, 'Pioche 2 cartes, puis défausse 1 carte.', { joue: (G, j) => piocheDefausse(G, j, 2, 1) }),
    'SD01C-SPR02': O('Instrument Set', 1, 'Le personnage qui le porte a +1 pendant ton tour.', { donne: (G, j) => G.actif === j ? 1 : 0 }),
    'SD01C-SPR03': O('Head Umbrella', 3, 'Le personnage qui le porte a +2 pendant le tour adverse.', { donne: (G, j) => G.actif === j ? 0 : 2 }),
    'SD01C-SPR04': O('Pinkie\'s Flying Balloon', 1, 'Seulement sur une Pinkie Pie. Elle a +1.', { sur: PP, donne: () => 1 }) };
  const DECKS = {
    twilight: { nom: TW, scene: 'Golden Oak Library', histoire: 'Searching for Elements of Harmony', etapes: ['Pioche 1 carte.', 'Pioche 2 cartes, puis défausse 1 carte.', 'Reprends en main un Événement de ta défausse.', 'Tu gagnes la partie.'],
      effets: [(G, j) => piocher(G, j, 1), (G, j) => piocheDefausse(G, j, 2, 1), (G, j) => reprendre(G, j, 'e')],
      liste: { 'SD01A-SR01': 2, 'SD01A-SR02': 2, 'SD01A-U01': 3, 'SD01A-U02': 3, 'SD01A-U03': 3, 'SD01A-U04': 3, 'SD01A-C01': 4, 'SD01A-C02': 4, 'SD01A-C03': 4, 'SD01A-C04': 4, 'SD01A-C05': 4, 'SD01A-SPR01': 4, 'SD01A-SPR02': 3, 'SD01A-SPR03': 3, 'SD01A-SPR04': 4 } },
    pinkie: { nom: PP, scene: 'Sugarcube Corner', histoire: 'Feeling Pinkie Keen', etapes: ['Pioche 1 carte.', 'Un personnage adverse a -2 jusqu\'à la fin du tour.', 'Reprends en main un Objet de ta défausse.', 'Tu gagnes la partie.'],
      effets: [(G, j) => piocher(G, j, 1), (G, j) => bonus(G, j, 1 - j, -2), (G, j) => reprendre(G, j, 'o')],
      liste: { 'SD01C-SR01': 2, 'SD01C-SR02': 2, 'SD01C-U01': 3, 'SD01C-U02': 3, 'SD01C-U03': 3, 'SD01C-U04': 3, 'SD01C-C01': 4, 'SD01C-C02': 4, 'SD01C-C03': 4, 'SD01C-C04': 4, 'SD01C-C05': 4, 'SD01C-SPR01': 3, 'SD01C-SPR02': 4, 'SD01C-SPR03': 3, 'SD01C-SPR04': 4 } } };

  const ETAPES = ['départ', 'I', 'II', 'III', 'IV'], LIEUX = ['à gauche', 'au milieu', 'à droite'], s = n => Math.abs(n) > 1 ? 's' : '';
  const dit = (texte, plus = {}) => ({ evt: 1, texte, ...plus });
  const FIN = { fin: true };                                     // lancé quand la partie s'arrête au milieu d'un effet
  const finir = (G, gagnant, raison) => { G.fini = { gagnant, raison }; throw FIN; };
  const melanger = (t, hasard) => { for (let i = t.length - 1; i > 0; i--) { const k = Math.floor(hasard() * (i + 1)); [t[i], t[k]] = [t[k], t[i]]; } return t; };

  // ---------- L'état ----------
  const jouable = main => { const p = main.map(n => CARTES[n]).filter(c => c.t === 'p' && c.c <= 3); return p.length >= 2 && p.some(c => c.c <= 2); };
  /** `guidee` : le joueur 0 reçoit une main de départ qu'il n'a pas besoin de changer. */
  function creer(decks, guidee = false, hasard = Math.random) {
    const joueur = (cle, visible) => { const deck = Object.entries(DECKS[cle].liste).flatMap(([n, q]) => Array(q).fill(n)); do melanger(deck, hasard); while (guidee && !visible && !jouable(deck.slice(-5)));
      return { cle, main: deck.splice(-5), deck, scenes: [{ v: visible, incl: false }], reste: 14, defausse: [], stade: 0, plans: [], cases: [null, null, null] }; };
    return { tour: 0, actif: 0, phase: 'debut', couloir: -1, fini: null, j: [joueur(decks[0], false), joueur(decks[1], true)] };   // le joueur 0 commence ; Scène de départ cachée pour lui (103.4.3)
  }
  const enJeu = (G, j, nom) => G.j[j].cases.some(o => o && CARTES[o.num].n === nom);
  const libres = (G, j) => G.j[j].scenes.filter(x => !x.incl).length, visibles = (G, j) => G.j[j].scenes.filter(x => x.v).length;
  /** Inspiration du moment : base, bonus du tour et du Contact, effets continus, Objet porté, Guiding Tome à côté. Jamais moins de 0 (607.1). */
  function insp(G, j, i) {
    const o = G.j[j].cases[i], c = CARTES[o.num]; let n = c.i + o.plus + o.boost + (c.continu ? c.continu(G, j) : 0);
    if (o.objet && CARTES[o.objet].donne) n += CARTES[o.objet].donne(G, j);
    for (const k of [i - 1, i + 1]) if (G.j[j].cases[k]?.objet === 'SD01A-SPR04') n++;
    return Math.max(0, n);
  }
  const peutBoost = (G, j, i) => visibles(G, j) > 0 && CARTES[G.j[j].cases[i].num].n === DECKS[G.j[j].cle].nom;   // les Scènes des starters n'aident que leur poney

  // ---------- Les gestes communs aux effets ----------
  function* piocher(G, j, n) {
    const pris = []; for (let k = 0; k < n; k++) { if (!G.j[j].deck.length) finir(G, 1 - j, 'deck'); const x = G.j[j].deck.pop(); G.j[j].main.push(x); pris.push(x); }
    yield dit(`Tu pioches ${n} carte${s(n)} : ${pris.map(x => CARTES[x].n).join(' et ')}.`, { de: j, texteLui: `Il pioche ${n} carte${s(n)}.` });
  }
  function* defausser(G, j, n, texte = 'Choisis une carte de ta main à défausser.') {
    for (let k = 0; k < n; k++) { const m = G.j[j].main; if (!m.length) return; const i = yield { q: 'defausse', j, texte, options: m.map((_, x) => x) };
      const [x] = m.splice(i, 1); G.j[j].defausse.push(x); yield dit(`Tu défausses ${CARTES[x].n}.`, { de: j, texteLui: `Il défausse ${CARTES[x].n}.` }); }
  }
  function* piocheDefausse(G, j, a, b) { yield* piocher(G, j, a); yield* defausser(G, j, b); }
  /** Donner un bonus ou un malus à un personnage du joueur `cote`, jusqu'à la fin du tour. */
  function* bonus(G, j, cote, n, nom) {
    const options = G.j[cote].cases.flatMap((o, i) => o && (!nom || CARTES[o.num].n === nom) ? [i] : []); if (!options.length) return yield dit('Personne à choisir : cet effet ne fait rien.', { de: j });
    const i = yield { q: 'cible', j, cote, options, texte: n > 0 ? `Quelle ${nom} gagne +${n} ?` : `Quel personnage adverse prend ${n} ?`, essai: (X, k) => { X.j[cote].cases[k].plus += n; } };
    G.j[cote].cases[i].plus += n; yield dit(`${CARTES[G.j[cote].cases[i].num].n} ${LIEUX[i]} : ${n > 0 ? '+' : ''}${n} jusqu'à la fin du tour, donc ${insp(G, cote, i)}.`, { fx: ['bonus', cote, i, n] });
  }
  function* proteger(G, j) {
    const options = G.j[j].cases.flatMap((o, i) => o ? [i] : []);
    const i = yield { q: 'cible', j, cote: j, options, texte: 'Quel personnage protéger ?', essai: (X, k) => { X.j[j].cases[k].protege = true; } };
    G.j[j].cases[i].protege = true; yield dit(`${CARTES[G.j[j].cases[i].num].n} ${LIEUX[i]} ne peut pas être retiré pendant un Contact ce tour-ci.`, { fx: ['objet', j, i] });
  }
  function* retirerAuChoix(G, j, max) {
    const r = 1 - j, options = G.j[r].cases.flatMap((o, i) => o && insp(G, r, i) <= max ? [i] : []); if (!options.length) return yield dit(`Aucun personnage adverse à ${max} ou moins : cet effet ne fait rien.`, { de: j });
    const i = yield { q: 'cible', j, cote: r, options, texte: `Quel personnage adverse d'Inspiration ${max} ou moins retirer ?`, essai: (X, k) => { X.j[r].cases[k] = null; } };
    yield dit(`${CARTES[G.j[r].cases[i].num].n} ${LIEUX[i]} est retiré.`, { fx: ['part', r, i] }); yield* retirer(G, r, i);
  }
  /** Retirer un personnage du jeu : son Objet part avec lui, son Farewell s'applique, puis il va dans la défausse (614 et 203). */
  function* retirer(G, j, i) {
    const o = G.j[j].cases[i]; G.j[j].cases[i] = null; const c = CARTES[o.num];
    if (c.part) { yield dit(`Farewell de ${c.n} : ${c.x.replace('Farewell : ', '')}`, { de: j }); yield* c.part(G, j); }
    G.j[j].defausse.push(o.num); if (o.objet) G.j[j].defausse.push(o.objet);
  }
  function* reveler(G, j) {
    const d = G.j[j].deck; if (!d.length) return; const x = d[d.length - 1];
    const v = yield { q: 'dessus', j, carte: x, options: ['dessus', 'dessous'], texte: `Carte révélée : ${CARTES[x].n}, coût ${CARTES[x].c}. Où la mettre ?` };
    if (v === 'dessous') d.unshift(d.pop()); yield dit(`${CARTES[x].n} reste ${v === 'dessus' ? 'au-dessus' : 'sous le'} ${v === 'dessus' ? 'du deck : tu la piocheras' : 'deck'}.`.replace('reste sous', 'passe sous'), { de: j, texteLui: `Il révèle ${CARTES[x].n} et la met ${v} son deck.`.replace('dessus son', 'au-dessus de son').replace('dessous son', 'sous son') });
  }
  function* reprendre(G, j, t) {
    const d = G.j[j].defausse, mot = t === 'e' ? 'Événement' : 'Objet', options = [...new Set(d.filter(n => CARTES[n].t === t))]; if (!options.length) return yield dit(`Aucun ${mot} dans la défausse : cet effet ne fait rien.`, { de: j });
    const x = yield { q: 'reprendre', j, options, texte: `Quel ${mot} reprendre en main ?` }; d.splice(d.indexOf(x), 1); G.j[j].main.push(x); yield dit(`Tu reprends ${CARTES[x].n} en main.`, { de: j, texteLui: `Il reprend ${CARTES[x].n} en main.` });
  }

  // ---------- Main Phase (403) ----------
  /** Pourquoi une carte de la main ne peut pas être jouée maintenant, ou '' si elle peut. */
  function empeche(G, j, num) {
    const c = CARTES[num], n = libres(G, j);
    if (c.c > n) return `Elle coûte ${c.c}, et tu as ${n} Scène${s(n)} redressée${s(n)}.`;
    if (c.t === 'p' && G.j[j].cases.every(Boolean)) return 'Tes 3 emplacements sont pris (303.3).';
    if (c.t === 'e' && c.possible && !c.possible(G, j)) return c.sinon;
    if (c.t === 'o' && !G.j[j].cases.some(o => o && (!c.sur || CARTES[o.num].n === c.sur))) return c.sur ? `Il te faut une ${c.sur} en jeu.` : 'Il te faut un personnage en jeu.';
    return '';
  }
  function coups(G, j) {
    const l = []; G.j[j].main.forEach((num, k) => { if (empeche(G, j, num)) return; const c = CARTES[num];
      if (c.t === 'e') l.push({ k, num }); else G.j[j].cases.forEach((o, i) => { if (c.t === 'p' ? !o : o && (!c.sur || CARTES[o.num].n === c.sur)) l.push({ k, num, i }); }); });
    return l;
  }
  function* jouer(G, j, { k, num, i }) {
    const m = G.j[j], c = CARTES[num]; m.main.splice(k, 1); m.scenes.filter(x => !x.incl).slice(0, c.c).forEach(x => { x.incl = true; }); const prix = `pour ${c.c} Scène${s(c.c)}`;
    if (c.t === 'p') { m.cases[i] = { num, plus: 0, boost: 0, protege: false, objet: null }; yield dit(`Tu poses ${c.n} ${LIEUX[i]}, ${prix}.`, { de: j, fx: ['pose', j, i], joue: num, texteLui: `Il pose ${c.n} ${LIEUX[i]}, ${prix}.` }); if (c.arrive) yield* c.arrive(G, j, i); }
    else if (c.t === 'e') { yield dit(`Tu joues ${c.n}, ${prix}.`, { de: j, fx: ['evt', j, num], joue: num, texteLui: `Il joue ${c.n}, ${prix}. ${c.x.replace(/\bton\b/g, 'son').replace(/\btes\b/g, 'ses')}` }); yield* c.joue(G, j); m.defausse.push(num); }
    else { const o = m.cases[i]; if (o.objet) m.defausse.push(o.objet); const avant = o.objet; o.objet = num; yield dit(`Tu donnes ${c.n} à ${CARTES[o.num].n}, ${prix}.${avant ? ` ${CARTES[avant].n} part dans la défausse : un seul Objet par personnage (203).` : ''}`, { de: j, fx: ['objet', j, i], joue: num, texteLui: `Il donne ${c.n} à ${CARTES[o.num].n} ${LIEUX[i]}, ${prix}.` }); }
  }

  // ---------- Contact (404) ----------
  function* boosts(G, j, i) {
    while (peutBoost(G, j, i)) {
      const v = yield { q: 'boost', j, i, options: ['oui', 'non'], texte: `${insp(G, j, i)} pour toi, ${insp(G, 1 - j, i)} pour lui : ${insp(G, j, i) > insp(G, 1 - j, i) ? 'tu gagnes pour l\'instant.' : insp(G, j, i) < insp(G, 1 - j, i) ? 'tu perds pour l\'instant.' : 'à égalité, les deux partent.'}` }; if (v === 'non') return;
      G.j[j].scenes.find(x => x.v).v = false; G.j[j].cases[i].boost++; yield dit(`+1 : ${CARTES[G.j[j].cases[i].num].n} passe à ${insp(G, j, i)}. La Scène est retournée.`, { de: j, fx: ['boost', j, i, 1], texteLui: `Il retourne une Scène : ${CARTES[G.j[j].cases[i].num].n} passe à ${insp(G, j, i)}.` }); }
  }
  function* contact(G) {
    const a = G.actif, b = 1 - a; G.phase = 'contact'; yield dit('Tes Contacts commencent.', { de: a, titre: 'contacts', texteLui: 'Ses Contacts commencent.' });
    for (let i = 0; i < 3; i++) {                                // toujours de la gauche du premier joueur, donc du joueur 0, vers sa droite (404.2)
      const x = G.j[a].cases[i]; if (!x) continue; G.couloir = i;
      if (G.j[b].cases[i]) {
        yield dit(`Contact ${LIEUX[i]} : ${CARTES[G.j[0].cases[i].num].n} (${insp(G, 0, i)}) contre ${CARTES[G.j[1].cases[i].num].n} (${insp(G, 1, i)}).`, { titre: 'Contact' });
        yield* boosts(G, a, i); yield* boosts(G, b, i);
        const p = insp(G, a, i), q = insp(G, b, i), perdants = [...(p <= q ? [a] : []), ...(q <= p ? [b] : [])], gardes = perdants.filter(j => G.j[j].cases[i].protege), partis = perdants.filter(j => !gardes.includes(j));
        yield dit(`${insp(G, 0, i)} contre ${insp(G, 1, i)} : ${perdants.length === 2 ? 'égalité, les deux perdent (404.3.3)' : perdants[0] === 1 ? 'tu gagnes. Ton personnage reste, sans faire d\'action (404.3.4a)' : 'il gagne, ton personnage perd'}.${gardes.map(j => ` ${CARTES[G.j[j].cases[i].num].n} est protégé et reste en jeu.`).join('')}`, { pause: 1, choc: { i, partis } });
        for (const j of partis) yield* retirer(G, j, i);
        for (const j of [0, 1]) if (G.j[j].cases[i]) G.j[j].cases[i].boost = 0;
      } else yield* action(G, a, i);
    }
    G.couloir = -1;
  }
  const peutPromote = (G, j) => !G.j[1 - j].plans[G.j[j].stade], peutIntervene = (G, j) => G.j[1 - j].plans.some(Boolean);
  function* action(G, j, i) {
    const m = G.j[j], r = G.j[1 - j], options = [...(peutPromote(G, j) ? ['promote'] : []), ...(peutIntervene(G, j) ? ['intervene'] : [])];
    const v = yield { q: 'action', j, i, options, texte: `La voie est libre ${LIEUX[i]} : tu as 1 action.` };
    if (v === 'promote') {
      m.stade++; const e = ETAPES[m.stade], d = DECKS[m.cle];
      if (m.stade === 4) { yield dit('Tu arrives à l\'étape IV !', { de: j, fx: ['promote', j, 4], texteLui: 'Il arrive à l\'étape IV.' }); finir(G, j, 'histoire'); }
      yield dit(`Promote : tu passes à l'étape ${e}. Effet de cette carte Story : ${d.etapes[m.stade - 1]}`, { de: j, fx: ['promote', j, m.stade], pause: 1, texteLui: `Promote : il passe à l'étape ${e}. Effet de sa carte Story : ${d.etapes[m.stade - 1]}` }); yield* d.effets[m.stade - 1](G, j);
    } else { const k = r.plans.findIndex(Boolean), x = r.plans[k]; r.plans[k] = null; r.main.push(x);
      yield dit(`Intervene : son Plan ${ETAPES[k + 1]} est retiré. C'était ${CARTES[x].n}, il le prend en main (404.4.2).`, { de: j, fx: ['intervene', 1 - j, k + 1], pause: 1, texteLui: `Intervene : il retire ton Plan ${ETAPES[k + 1]}. C'était ${CARTES[x].n}, tu le prends en main (404.4.2).` }); }
  }

  // ---------- La partie ----------
  function* tour(G) {
    const j = G.actif, m = G.j[j]; G.tour++; G.phase = 'starting'; m.scenes.forEach(x => { x.incl = false; });
    yield dit(G.tour === 1 ? 'Tu commences la partie.' : 'Tu redresses tes Scènes.', { de: j, titre: 'debut', texteLui: 'Il redresse ses Scènes.' });
    if (G.tour > 1) yield* piocher(G, j, 1);
    if (m.reste) { m.reste--; m.scenes.push({ v: true, incl: false }); }
    G.phase = 'main'; let n = 0;
    for (;;) { const x = yield { q: 'main', j, options: [...coups(G, j), null], texte: '' }; if (!x) break; yield* jouer(G, j, x); if (++n > 40) break; }
    if (G.tour > 2) yield* contact(G); else yield dit('Pas de Contact pendant les deux premiers tours de la partie (404.1).', { pause: 1 });
    G.phase = 'end'; for (const o of [...m.cases]) if (o && CARTES[o.num].finTour) yield* CARTES[o.num].finTour(G, j);
    G.j.forEach(y => y.cases.forEach(o => { if (o) { o.plus = 0; o.protege = false; } }));
    if (m.main.length > 10) yield* defausser(G, j, m.main.length - 10, 'Tu as plus de 10 cartes en main : choisis ce que tu défausses (405.2).');
    yield dit('Fin de ton tour.', { de: j, titre: 'fin', texteLui: 'Fin de son tour.', pause: 1 }); G.actif = 1 - j;
  }
  function* partie(G) {
    try {
      for (const j of [0, 1]) if ((yield { q: 'mulligan', j, options: ['garder', 'changer'], texte: 'Gardes-tu ces 5 cartes ?' }) === 'changer') { const m = G.j[j]; m.deck.unshift(...m.main.splice(0)); m.main = m.deck.splice(-5); yield dit('Tes 5 cartes passent sous ton deck, et tu en pioches 5 autres.', { de: j, texteLui: 'Il change sa main de départ.' }); }
      G.j.forEach(m => { m.plans = m.deck.splice(-4).reverse(); }); yield dit('Chacun pose les 4 cartes du dessus de son deck, face cachée, sur son histoire : ce sont les Plans. Personne ne les regarde (103.4.2).', { pause: 1 });
      for (;;) yield* tour(G);
    } catch (e) { if (e !== FIN) throw e; }
  }

  // ---------- L'adversaire, et le conseil donné au joueur : la même réflexion ----------
  // Il ne regarde ni la main, ni le deck, ni les Plans : seulement ce qui est posé sur la table et sa propre main.
  const valeur = num => CARTES[num].t === 'p' ? 1 + CARTES[num].i * .5 : 1.5;
  function estimer(G, j) {
    const r = 1 - j, m = G.j[j], e = G.j[r]; let n = m.main.length * 1.3, stock = visibles(G, j); const rep = visibles(G, r), combat = G.tour > 2;
    for (let i = 0; i < 3; i++) {
      const a = m.cases[i], b = e.cases[i]; if (a) n += insp(G, j, i) * .25 + (a.objet ? 1 : 0); if (!a) { if (b) n -= 5; continue; }
      if (!b) { n += combat ? 9 : 5; continue; }
      const x = insp(G, j, i), y = insp(G, r, i), manque = y - x + 1, va = valeur(a.num), vb = valeur(b.num);
      if (!combat) { n += x > y ? 3 : x < y ? -3 : 0; continue; }
      if (manque <= 0) n += 4 + vb - (peutBoost(G, r, i) && rep >= 1 - manque ? 1.5 : 0);
      else if (peutBoost(G, j, i) && stock >= manque) { stock -= manque; n += 3.2 + vb - manque * .4; }
      else if (x === y) n += (b.protege ? 0 : vb) - (a.protege ? 0 : va); else n -= a.protege ? 0 : va + 1;
    }
    return n;
  }
  const copie = G => structuredClone(G);
  /** Joue un coup sur une copie. Le deck y est mélangé : l'essai ne révèle donc jamais la vraie prochaine carte. */
  function essayer(G, j, x) {
    const X = copie(G); melanger(X.j[j].deck, Math.random); const g = jouer(X, j, x);
    try { let r = g.next(); while (!r.done) r = g.next(r.value.q ? repondre(X, r.value, true) : undefined); } catch (e) { if (e !== FIN) throw e; }
    return estimer(X, j);
  }
  function repondre(G, q, vite) {
    const { j } = q, m = G.j[j];
    switch (q.q) {
      case 'mulligan': return jouable(m.main) ? 'garder' : 'changer';
      case 'defausse': { const n = m.scenes.length + 2, note = k => { const c = CARTES[m.main[k]]; return valeur(m.main[k]) - (c.c > n ? 4 : 0) - (empeche(G, j, m.main[k]) && c.t !== 'p' ? .8 : 0); }; return q.options.reduce((a, b) => note(b) < note(a) ? b : a); }
      case 'cible': { if (q.options.length === 1) return q.options[0]; const note = k => { const X = copie(G); q.essai(X, k); return estimer(X, j) + (q.cote === j ? 0 : insp(G, q.cote, k) * .01); }; return q.options.map(k => [note(k), k]).reduce((a, b) => b[0] > a[0] ? b : a)[1]; }
      case 'dessus': { const c = CARTES[q.carte]; return c.t === 'p' && c.c <= m.scenes.length + 1 ? 'dessus' : 'dessous'; }
      case 'reprendre': return q.options.find(n => n === 'SD01A-SPR02') || q.options[0];
      case 'action': return q.options[0];
      case 'boost': { const x = insp(G, j, q.i), y = insp(G, 1 - j, q.i), n = visibles(G, j); if (m.cases[q.i].protege && x < y) return 'non'; if (x > y) return 'non'; return n > y - x || n === y - x && x < y ? 'oui' : 'non'; }
      case 'main': { if (vite) return null; const base = estimer(G, j); let mieux = null, note = base + .25; for (const x of q.options) if (x) { const v = essayer(G, j, x) + CARTES[x.num].c * .12; if (v > note) { note = v; mieux = x; } } return mieux; }
    }
    throw new Error(`question inconnue : ${q.q}`);
  }
  /** L'adversaire facile : il joue souvent la première carte venue, oublie parfois d'en poser et retourne une Scène au plus par Contact. */
  function facile(G, q) {
    if (q.q === 'main' && q.options.length > 1) { const d = Math.random(); if (d < .2) return null; if (d < .65) return q.options[Math.floor(Math.random() * (q.options.length - 1))]; }
    if (q.q === 'boost' && (G.j[q.j].cases[q.i].boost || Math.random() < .4)) return 'non';
    return repondre(G, q);
  }
  /** Le conseil : le choix de l'adversaire s'il était à ta place, avec la raison. */
  function conseil(G, q, v = repondre(G, q)) {
    const { j } = q, r = 1 - j;
    if (q.q === 'mulligan') return v === 'garder' ? 'Garde-la : tu as de quoi jouer dès les premiers tours, avec au moins deux personnages à 3 ou moins.' : 'Change-la : il te manque des personnages pas chers pour les premiers tours.';
    if (q.q === 'defausse') return `Défausse ${CARTES[G.j[j].main[v]].n} : c'est la carte qui te sert le moins en ce moment.`;
    if (q.q === 'cible') return `Choisis ${CARTES[G.j[q.cote].cases[v].num].n} ${LIEUX[v]} : c'est là que l'effet change le plus de choses.`;
    if (q.q === 'dessus') return v === 'dessus' ? 'Laisse-la dessus : tu pourras bientôt la jouer.' : 'Mets-la dessous : la suivante a des chances de t\'aider davantage maintenant.';
    if (q.q === 'reprendre') return `Reprends ${CARTES[v].n}.`;
    if (q.q === 'action') return v === 'promote' ? `Avance : rien ne bloque l'étape ${ETAPES[G.j[j].stade + 1]}, et tu gagnes son effet en plus.` : G.j[r].plans[G.j[j].stade] ? `Retire son Plan ${ETAPES[G.j[r].plans.findIndex(Boolean) + 1]} : il te bloque la route.` : `Retire son Plan ${ETAPES[G.j[r].plans.findIndex(Boolean) + 1]} : tu prépares la suite.`;
    if (q.q === 'boost') { const d = insp(G, r, q.i) - insp(G, j, q.i); return v === 'oui' ? `Retourne une Scène : ${d ? `il te manque ${d} pour l'égaler` : 'à égalité, les deux partiraient'}.` : d < 0 ? 'Reste comme ça : tu gagnes déjà. Garde tes Scènes pour un autre duel.' : 'Reste comme ça : tu n\'as pas assez de Scènes pour changer le résultat. Garde-les.'; }
    if (!v) return coups(G, j).length ? 'Passe à la suite : aucune de tes cartes n\'améliore ta table maintenant. Les garder peut être utile.' : 'Passe à la suite : tu n\'as plus rien à jouer.';
    const c = CARTES[v.num]; if (c.t === 'e') return `Joue ${c.n} : ${c.x[0].toLowerCase()}${c.x.slice(1)}`; const X = copie(G);
    if (c.t === 'o') return `Donne ${c.n} à ${CARTES[G.j[j].cases[v.i].num].n} ${LIEUX[v.i]} : ${c.x[0].toLowerCase()}${c.x.slice(1)}`;
    X.j[j].cases[v.i] = { num: v.num, plus: 0, boost: 0, protege: false, objet: null }; const f = G.j[r].cases[v.i];
    return `Pose ${c.n} ${c.c}/${c.i} ${LIEUX[v.i]} : ${!f ? G.tour > 2 ? 'personne en face, donc 1 action pour toi' : 'personne en face pour l\'instant' : insp(X, j, v.i) > insp(G, r, v.i) ? `${insp(X, j, v.i)} contre ${insp(G, r, v.i)}, le Contact est pour toi` : 'avec son effet ou tes Scènes, tu peux gagner ce Contact'}.`;
  }
  return { CARTES, DECKS, ETAPES, LIEUX, creer, partie, coups, empeche, insp, libres, visibles, peutBoost, peutPromote, peutIntervene, repondre, facile, conseil, estimer };
})();

  const { CARTES, DECKS: BOITES, ETAPES, LIEUX, insp } = MOTEUR, zone = document.getElementById('vraie'), CAMP = ['#c2307a', '#2767a8'];
  const el = (n, p = {}, ...x) => { const y = Object.assign(document.createElement(n), p); y.append(...x); return y; }, s = n => n > 1 ? 's' : '';
  const fin_ = x => x.replace(/ ([!?:;»])/g, '\u00a0$1').replace(/« /g, '«\u00a0');      // jamais de « ! » seul au début d'une ligne
  const GENRE = { p: 'Personnage', e: 'Événement', o: 'Objet' };

  // ---------- Les dessins : des poneys et des animaux à nous, aux couleurs des decks ----------
  const FOND = { t: ['#c9b6ff', '#ffe9f5'], p: ['#ffb8d8', '#fff0c9'] };
  const tete = (robe, f) => place(120, 78, 1, 0, () => { rond(0, 0, 42, robe); f(); });
  const yeux = (y = -6, e = 16) => { for (const k of [-1, 1]) { rond(k * e, y, 9, '#fff'); rond(k * e, y, 5, '#4a2360'); } };
  const ART = {
    'Twilight Sparkle': () => poney(126, 88, .27, .12, '#d9c8f5', ['#5b3fa0', '#e56fa6', '#8f7be0']), 'Pinkie Pie': () => poney(126, 88, .27, .12, '#ffd3e2', ['#c2408a', '#ff9ec4', '#fff']), 'Mrs. Cake': () => poney(126, 88, .27, .12, '#cfe6fb', ['#e5842e', '#ffd66e', '#c2571a']),
    Owlowiscious: () => tete('#a9764a', () => { g.fillStyle = '#a9764a'; for (const k of [-1, 1]) { g.beginPath(); g.moveTo(k * 38, -18); g.lineTo(k * 34, -56); g.lineTo(k * 10, -38); g.fill(); } rond(-16, -6, 17, '#f0d9b5'); rond(16, -6, 17, '#f0d9b5'); yeux(); g.fillStyle = '#ffb400'; g.beginPath(); g.moveTo(-7, 6); g.lineTo(7, 6); g.lineTo(0, 20); g.fill(); }),
    Gummy: () => tete('#5fb36b', () => { boite(-52, 2, 104, 34, 17, '#7cc886'); rond(-22, -32, 14, '#5fb36b'); rond(22, -32, 14, '#5fb36b'); yeux(-32, 22); rond(-12, 12, 3, '#2f7a45'); rond(12, 12, 3, '#2f7a45'); }),
    Spike: () => tete('#a98be6', () => { g.fillStyle = '#6fcf8c'; for (const [x, y] of [[-24, -34], [0, -46], [24, -34]]) { g.beginPath(); g.moveTo(x - 13, y + 8); g.lineTo(x, y - 24); g.lineTo(x + 13, y + 8); g.fill(); } boite(-26, 8, 52, 26, 13, '#d9f2c8'); yeux(); }) };
  const cache = {};
  function image(num) {
    const c = CARTES[num], deck = num.startsWith('SD01A') ? 't' : 'p', cle = deck + (c.t === 'p' ? c.n : c.t); if (cache[cle]) return cache[cle];
    const t = el('canvas', { width: W * 2, height: H * 2 }); g = t.getContext('2d'); g.scale(2, 2); g.fillStyle = degrade(0, H, ...FOND[deck]); g.fillRect(0, 0, W, H);
    if (c.t === 'p') { arcEnCiel(120, 128, 112, 1, 5, .55); rond(120, 250, 150, '#8fd8b0'); ART[c.n](); for (let i = 0; i < 7; i++) eclat(18 + alea(i + 5) * 204, 12 + alea(i + 9) * 60, 7, .9); }
    else { for (let i = 0; i < 12; i++) { g.fillStyle = ARC[i % 6] + '99'; g.beginPath(); g.moveTo(120, 66); g.arc(120, 66, 190, i * PI / 6, (i + 1) * PI / 6); g.fill(); } place(120, 68, .3, 0, () => SYMBOLES[deck === 't' ? 'livre' : c.t === 'e' ? 'jarre' : 'cadeau'](.4)); }
    return cache[cle] = t.toDataURL();
  }
  /** Le décor de la table : ciel, arc-en-ciel, château et prairie, dessinés une fois. */
  function decor() {
    const t = el('canvas', { width: W * 5, height: H * 5 }); g = t.getContext('2d'); g.scale(5, 5); g.fillStyle = degrade(0, H, '#8fd3ff', '#cfe9ff', '#ffe3f1'); g.fillRect(0, 0, W, H);
    arcEnCiel(120, 118, 104, 1, 6, .85); nuage(38, 34, .13); nuage(196, 24, .16); nuage(128, 16, .09); chateau(196, 98, .14, 0);
    g.fillStyle = '#a5e0b8'; g.beginPath(); g.ellipse(60, 142, 130, 46, 0, 0, TAU); g.fill(); g.fillStyle = '#7fcfa0'; g.beginPath(); g.ellipse(180, 150, 150, 46, 0, 0, TAU); g.fill();
    for (let i = 0; i < 26; i++) etoile(alea(i) * W, 112 + alea(i + 40) * 16, 1.6, ARC[i % 6], i); return t.toDataURL();
  }

  // ---------- Les effets : des étoiles et des arcs-en-ciel par-dessus la page ----------
  // Au départ, on suit le réglage de l'appareil (moins d'animations ou non) ; une case permet d'en décider pour cette page. La toile disparaît dès que la dernière étoile est tombée.
  let calme = matchMedia('(prefers-reduced-motion: reduce)').matches; const moinsDemande = calme; zone.classList.toggle('calme', calme);
  const souffler = ms => new Promise(ok => setTimeout(ok, calme ? 0 : ms)), toile = el('canvas', { className: 'effets' }); toile.setAttribute('aria-hidden', 'true');
  let grains = [], arcs = [], tourne = 0;
  const centre = x => { const r = x.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  function animer() {
    if (!toile.isConnected) zone.append(toile); if (tourne) return; const d = Math.min(2, devicePixelRatio || 1), c = toile.getContext('2d'); let avant = performance.now(), L = 0, h = 0;
    const trait = t => { if (L !== innerWidth || h !== innerHeight) { L = innerWidth; h = innerHeight; toile.width = L * d; toile.height = h * d; } const dt = Math.min(.05, Math.max(0, (t - avant) / 1000)); avant = t; g = c; c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, L, h);
      for (const a of arcs) { a.t += dt; const l = (a.x2 - a.x1) / 2; c.globalAlpha = a.t > .9 ? borne(1 - (a.t - .9) / .5) : 1; c.lineWidth = a.ep + .5; ARC.forEach((x, i) => { c.strokeStyle = x; c.beginPath(); c.ellipse(a.x1 + l, a.y, Math.max(1, Math.abs(l) - i * a.ep * .3), Math.max(1, a.h - i * a.ep), 0, PI, PI + PI * doux(borne(a.t / .7))); c.stroke(); }); }
      for (const p of grains) { p.t += dt; p.vy += p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt; c.globalAlpha = borne((p.vie - p.t) * 2.5); etoile(p.x, p.y, p.r, p.c, p.t * p.vr, p.b, p.b === 4 ? .3 : .48); }
      c.globalAlpha = 1; grains = grains.filter(p => p.t < p.vie && p.y < h + 30); arcs = arcs.filter(a => a.t < 1.4);
      if (grains.length + arcs.length) tourne = requestAnimationFrame(trait); else { tourne = 0; toile.remove(); } };
    tourne = requestAnimationFrame(trait);
  }
  function etoiles([x, y], n, { v = 230, r = 8, couleurs = ARC, vie = .9 } = {}) {
    if (calme) return; for (let i = 0; i < n; i++) { const a = Math.random() * TAU, q = v * (.35 + Math.random() * .8); grains.push({ x, y, vx: Math.cos(a) * q, vy: Math.sin(a) * q - 60, g: 320, r: r * (.5 + Math.random() * .8), c: couleurs[i % couleurs.length], t: 0, vie: vie * (.7 + Math.random() * .6), vr: (Math.random() - .5) * 9, b: i % 3 ? 5 : 4 }); } animer();
  }
  function arc([x1, y], [x2], h = 44, ep = 4) { if (calme) return; arcs.push({ x1, x2, y, h: Math.max(h, 6 * ep + 6), ep, t: 0 }); animer(); }
  function fete() {
    if (calme) return; arc([innerWidth * .04, innerHeight * .75], [innerWidth * .96], innerHeight * .5, Math.max(8, innerWidth / 70));
    for (let i = 0; i < 150; i++) grains.push({ x: Math.random() * innerWidth, y: -20 - Math.random() * innerHeight * .8, vx: (Math.random() - .5) * 60, vy: 90 + Math.random() * 120, g: 60, r: 5 + Math.random() * 8, c: ARC[i % 6], t: 0, vie: 5, vr: (Math.random() - .5) * 8, b: i % 3 ? 5 : 4 }); animer();
  }

  // ---------- Les leçons : chacune une seule fois par partie ----------
  const LECONS = {
    mulligan: 'Un seul changement permis, et ce sont les 5 cartes d\'un coup (103.4.1).',
    main: 'Joue autant de cartes que tu peux en payer.',
    objet: 'Si ce personnage part, l\'Objet part avec lui (203).',
    evenement: 'Il s\'applique tout de suite, puis va dans ta défausse (403.3).',
    contact: 'Face à face, la plus basse Inspiration part.',
    boost: 'Inspo Boost : chaque Scène colorée retournée donne +1, pour ce duel seulement.',
    pasBoost: 'Les Scènes n\'aident que ton poney principal : pas d\'Inspo Boost ici (404.3.1a).',
    action: 'Une action : avancer d\'une étape (Promote), ou retirer son Plan le plus bas (Intervene).',
    contacts0: 'Un couloir après l\'autre, de gauche à droite. Personne en face : 1 action. Face à face : un duel, la plus basse Inspiration part. Regarde les étiquettes au milieu de la table.',
    contacts1: 'À lui d\'avancer : là où tu n\'as personne, il gagne 1 action. Regarde les étiquettes au milieu de la table.',
    lui: 'Une voie que tu laisses libre lui donne 1 action.',
    defausse: 'Ta défausse s\'appelle Retirement Area : certains effets y regardent.',
    t1: 'But du tour : poser un premier personnage. Pas encore de Contact, tu ne risques rien.',
    t3: 'But du tour : les Contacts commencent ! Vise un couloir où personne n\'est en face.',
    t5: 'But du tour : remplir tes 3 emplacements, pour avoir plus de voies libres.',
    seul: 'Tu as vu tous les gestes : à toi de jouer ! Bloqué ? Touche « Conseil ? ».' };
  /** La visite de la table, avant la première carte : [zone montrée, titre, texte]. */
  const VISITE = [['.histoires', 'Ton but : arriver le premier à l\'étape IV', 'La ligne « Toi » est ton histoire. Ses Plans, en bleu, te barreront la route. Les tiens, en rose, barreront la sienne.'],
    ['.couloirs.moi', 'Tes 3 emplacements', 'Tu y poses tes personnages, face aux siens. Le rond en couleur montre leur force : l\'Inspiration.'],
    ['.scenes.moi', 'Tes Scènes : ton énergie', 'Une carte qui coûte 2 demande d\'incliner 2 Scènes. Tu en gagnes 1 par tour, et elles se redressent au début de ton tour.'],
    ['.main', 'Ta main', 'Le coût est en haut à gauche de chaque carte. Une carte pâle ne peut pas être jouée pour l\'instant.']];
  const TOURS_GUIDES = 6;                                        // les 3 premiers tours de chacun

  // ---------- La partie à l'écran ----------
  let niveau = 'facile', avecGuide = true, numero = 0;           // changer de partie (numero) rend les anciens boutons inutiles
  /** Pendant la partie, la table occupe l'écran et le reste de la page est mis hors d'atteinte. */
  function pleinEcran(oui) {
    document.documentElement.classList.toggle('en-partie', oui);
    for (let x = zone; x !== document.body; x = x.parentElement) for (const y of x.parentElement.children) if (y !== x && !y.matches('script, style')) y.inert = oui;
  }
  function reglages() {
    const f = el('fieldset', { className: 'niveaux' }, el('legend', { textContent: 'L\'adversaire' }));
    for (const [v, t] of [['facile', 'Facile : il fait des erreurs, pour ta première partie'], ['normal', 'Normal : il réfléchit à chaque carte']]) f.append(el('label', {}, el('input', { type: 'radio', name: 'niveau', value: v, checked: niveau === v, onchange: () => { niveau = v; } }), ` ${t}`));
    return el('div', {}, el('label', { className: 'guide-choix' }, el('input', { type: 'checkbox', checked: avecGuide, onchange: e => { avecGuide = e.target.checked; } }), ' Me guider pas à pas pendant mes 3 premiers tours'), el('label', { className: 'guide-choix' }, el('input', { type: 'checkbox', checked: !calme, onchange: e => { calme = !e.target.checked; zone.classList.toggle('calme', calme); } }), ` Animations : étoiles, arcs-en-ciel et cartes qui bougent${moinsDemande ? ' (ton appareil demande de les limiter)' : ''}`), f);
  }
  function accueil() {
    numero++; pleinEcran(false); const b = (cle, num, texte) => el('button', { type: 'button', onclick: () => lancer(cle) }, el('img', { src: image(num), alt: '' }), el('strong', { textContent: BOITES[cle].nom }), texte);
    zone.replaceChildren(el('h2', { textContent: 'Choisis ton deck' }), reglages(), el('div', { className: 'choix-deck' }, b('twilight', 'SD01A-C01', 'Des sorts et des cartes en main. Elle peut retirer un personnage adverse dès qu\'elle arrive en jeu.'), b('pinkie', 'SD01C-C02', 'Des Objets qui renforcent ses personnages. Elle est plus forte pendant son propre tour.')), el('p', { textContent: 'L\'adversaire joue l\'autre deck.' }));
  }
  async function lancer(cle) {
    const force = niveau === 'facile' ? MOTEUR.facile : MOTEUR.repondre, moi = ++numero, G = MOTEUR.creer([cle, cle === 'twilight' ? 'pinkie' : 'twilight'], avecGuide), partie = MOTEUR.partie(G), vues = new Set(), journal = el('ol');
    const pas = el('p', { className: 'pas' }), but = el('strong'), guide = el('p', { className: 'guide', hidden: true }), lignes = el('div', { className: 'lignes' }), gestes = el('div', { className: 'gestes' }), corps = el('div'); lignes.setAttribute('role', 'status'); guide.setAttribute('role', 'status');
    const fenetre = el('dialog', { className: 'fenetre' }), ouvrir = (titre, ...x) => { fenetre.replaceChildren(el('h2', { textContent: titre }), ...x); if (!fenetre.open) fenetre.showModal(); }, petit = (textContent, onclick) => el('button', { type: 'button', className: 'petit', textContent, onclick }), fermer = texte => el('button', { type: 'button', textContent: texte, onclick: () => fenetre.close() });
    const barre = el('div', { className: 'barre-partie' }, pas, petit('Menu', () => ouvrir('Menu', el('div', { className: 'menu' }, fermer('Continuer à jouer'),
      el('button', { type: 'button', className: 'discret', textContent: 'Journal de la partie', onclick: () => { ouvrir('Journal de la partie', journal, fermer('Fermer')); journal.scrollTop = journal.scrollHeight; } }),
      guidee ? el('button', { type: 'button', className: 'discret', textContent: 'Couper le guide', onclick: () => { fenetre.close(); guidee = false; const k = choisie; if (question) { demanderEncore(); if (k != null && question.q === 'main') { choisie = null; toucherMain(k); } } } }) : '',
      el('button', { type: 'button', className: 'discret', textContent: 'Quitter (la partie sera perdue)', onclick: accueil })))));
    const boite_ = el('div', { className: 'consigne' }, el('p', {}, but), guide, lignes), table = el('div', { className: 'table' }, barre, boite_, gestes, corps, fenetre); table.style.setProperty('--decor', `url(${decor()})`); corps.className = 'corps';
    zone.replaceChildren(table); pleinEcran(true);
    let guidee = avecGuide, voies = [], geste = null, question = null, choisie = null, choc = null, nouvelles = [];
    const PHASES = { debut: 'Mise en place', starting: 'Starting', main: 'Main', contact: 'Contact', end: 'End' };
    const consigne = x => { boite_.scrollTop = 0; but.textContent = fin_(x); pas.textContent = G.tour ? `${G.actif ? 'Tour adverse' : 'Ton tour'} ${Math.ceil(G.tour / 2)} · ${PHASES[G.phase]}${G.couloir >= 0 ? ` · ${LIEUX[G.couloir]}` : ''}` : PHASES[G.phase]; };
    const ecrire = (x, classe = '') => { lignes.append(el('p', { className: classe, textContent: fin_(x) })); };
    const dire = (x, classe) => { lignes.replaceChildren(); ecrire(x, classe); };       // une réponse remplace le texte, elle ne s'ajoute pas dessous
    const lecon = k => { if (LECONS[k] && !vues.has(k)) { vues.add(k); ecrire(LECONS[k], 'lecon'); } };
    const montrer = () => { lignes.replaceChildren(); nouvelles.forEach(x => ecrire(x)); nouvelles = []; };
    const repondre = x => { const f = geste; geste = null; choisie = null; if (f && moi === numero) f(x); };
    const boutons = l => { gestes.classList.toggle('nombreux', l.length > 3); gestes.replaceChildren(...l.map(([t, f, v, discret]) => { const b = el('button', { type: 'button', textContent: t, onclick: f, className: discret ? 'discret' : '' }); b.dataset.v = v; return b; })); guider(); };
    const aide = () => guidee ? [] : [['Conseil ?', () => dire(`Conseil : ${MOTEUR.conseil(G, question)}`), 'conseil', 1]];
    const case_ = (j, i) => corps.querySelector(`[data-cle="case${j}${i}"]`), etape = (j, n) => corps.querySelector(`[data-etape="${j}${n}"]`);

    /** Le guide : une phrase, et le doigt sur ce qu'il faut toucher. Le joueur garde le droit de faire autrement. */
    function guider() {
      table.querySelectorAll('.montre').forEach(x => x.classList.remove('montre')); guide.hidden = true; but.parentElement.hidden = false;
      if (!guidee || !question || question.v === undefined) return;
      const { q, v } = question, dit = MOTEUR.conseil(G, question, v), raison = dit.split(' : ').slice(1).join(' : '); let x = dit, cible;
      if (q === 'main' && v) { const c = CARTES[v.num], nom = `${c.n}${c.t === 'p' ? ` ${c.c}/${c.i}` : ''}`;
        if (choisie === v.k) { cible = c.t === 'e' ? gestes.querySelector('[data-v="jouer"]') : case_(0, v.i); x = c.t === 'e' ? 'Touche maintenant « Jouer cette carte ».' : `Touche maintenant l'emplacement ${LIEUX[v.i]}${raison ? ` : ${raison}` : '.'}`; }
        else if (choisie == null) { cible = corps.querySelector(`[data-cle="main${v.k}"]`); x = `Touche ${nom} dans ta main. ${raison ? raison[0].toUpperCase() + raison.slice(1) : ''}`; }
        else x = `Tu peux aussi faire ce choix. Je pensais plutôt à ${nom}.`; }
      else if (q === 'main') cible = choisie == null && gestes.querySelector('[data-v="fin"]');
      else if (q === 'cible') cible = case_(question.cote, v); else if (q === 'defausse') cible = corps.querySelector(`[data-cle="main${v}"]`); else cible = gestes.querySelector(`[data-v="${v}"]`);
guide.replaceChildren(el('span', { textContent: fin_(x) })); but.parentElement.hidden = ['main', 'mulligan'].includes(q); guide.hidden = false;
      if (cible) { cible.classList.add('montre'); if (cible.matches('.carte-main')) { const m = cible.parentElement, x = cible.offsetLeft - m.offsetLeft; if (x < m.scrollLeft || x + cible.offsetWidth > m.scrollLeft + m.clientWidth) m.scrollLeft = x - 30; } }
    }

    const resume = num => { const c = CARTES[num]; return `${c.n}, ${GENRE[c.t].toLowerCase()}, coût ${c.c}${c.t === 'p' ? `, Inspiration ${c.i}` : ''}. ${c.x || 'Pas d\'effet.'}`; };
    const cibles = (j, i) => question && (question.q === 'cible' ? question.cote === j && question.options.includes(i) : question.q === 'main' && j === 0 && choisie != null && question.options.some(o => o && o.k === choisie && o.i === i));
    function toucherCase(j, i) {
      if (cibles(j, i)) return repondre(question.q === 'cible' ? i : question.options.find(o => o && o.k === choisie && o.i === i));
      const o = G.j[j].cases[i]; if (o) return dire(resume(o.num) + (o.objet ? ` Il porte ${resume(o.objet)}` : '') + ` Inspiration en ce moment : ${insp(G, j, i)}.`);
      dire(question?.q === 'main' ? 'Choisis d\'abord une carte de ta main.' : 'Cet emplacement est vide.');
    }
    function toucherMain(k) {
      const num = G.j[0].main[k];
      if (question?.q === 'defausse') return repondre(k);
      if (question?.q !== 'main') return dire(resume(num));
      const non = MOTEUR.empeche(G, 0, num); if (non) { choisie = null; dessiner(); poserQuestionMain(); return dire(`${CARTES[num].n} : ${non}`, 'non'); }
      choisie = choisie === k ? null : k; dessiner(); poserQuestionMain(); if (choisie == null) return; dire(resume(num));
      const t = CARTES[num].t; if (t === 'e') lecon('evenement'); if (t === 'o') lecon('objet');
    }
    /** Ce que va donner un couloir : [étiquette sur la table, phrase]. */
    function voie(i) {
      const a = G.actif, moi = G.j[0].cases[i], lui = G.j[1].cases[i];
      if (!G.j[a].cases[i]) return ['Rien', a ? 'rien, il n\'a personne.' : 'rien, tu n\'as personne.'];
      if (!moi || !lui) return ['1 action', a ? 'voie libre, 1 action pour lui.' : 'voie libre, 1 action pour toi.'];
      const x = insp(G, 0, i), y = insp(G, 1, i); return [`${x} contre ${y}`, `duel, toi ${x}, lui ${y}.`];
    }
    function dessiner() {
      // Un couloir garde son étiquette une fois résolu : un personnage parti ne doit pas le faire passer pour une voie libre.
      if (G.phase === 'contact') for (let i = 0; i < 3; i++) { if (i > G.couloir || (i === G.couloir && G.j[0].cases[i] && G.j[1].cases[i])) voies[i] = voie(i); } else voies = [];
      const actif = document.activeElement?.dataset?.cle;
      const ligne = j => el('tr', {}, el('th', { scope: 'row', textContent: j ? 'Lui' : 'Toi' }), ...ETAPES.map((_, n) => { const m = G.j[j], ici = m.stade === n, td = el('td', { className: ici ? 'ici' : m.stade > n ? 'faite' : '' }); td.dataset.etape = `${j}${n}`; td.style.setProperty('--camp', CAMP[j]); if (n && m.plans[n - 1]) td.append(el('span', { className: 'plan', textContent: 'Plan' })); if (ici) { const p = el('span', { className: 'pion', textContent: j ? 'lui' : 'toi' }); p.style.setProperty('--camp', CAMP[j]); td.append(' ', p); } return td; }));
      const histoires = el('table', { className: 'histoires' }, el('thead', {}, el('tr', {}, el('td'), ...ETAPES.map(x => el('th', { scope: 'col', textContent: x === 'départ' ? 'Départ' : x })))), el('tbody', {}, ligne(1), ligne(0)));
      const rang = j => el('div', { className: `couloirs${j ? '' : ' moi'}` }, ...G.j[j].cases.map((o, i) => {
        const b = el('button', { type: 'button', className: `case${o ? ' pleine' : ''}${cibles(j, i) ? ' prete' : ''}${G.couloir === i ? ' vise' : ''}${choc && choc.i === i ? ` choc-${j ? 'haut' : 'bas'}${choc.partis.includes(j) ? ' part' : ''}` : ''}`, onclick: () => toucherCase(j, i) }); b.dataset.cle = `case${j}${i}`; b.style.setProperty('--camp', CAMP[j]);
        if (!o) { b.textContent = ['Gauche', 'Milieu', 'Droite'][i]; b.setAttribute('aria-label', `${j ? 'En face' : 'Ton emplacement'} ${LIEUX[i]} : vide`); return b; }
        const c = CARTES[o.num], n = insp(G, j, i); b.append(el('img', { src: image(o.num), alt: '' }), el('span', { className: 'cout', textContent: c.c }), el('span', { className: `insp${n > c.i ? ' plus' : n < c.i ? ' moins' : ''}`, textContent: n }), el('b', { textContent: c.n }));
        const notes = [o.objet && CARTES[o.objet].n, o.protege && 'Protégé'].filter(Boolean); if (notes.length) b.append(el('small', { textContent: notes.join(' · ') }));
        b.setAttribute('aria-label', `${j ? 'En face' : 'Chez toi'} ${LIEUX[i]} : ${c.n}, Inspiration ${n}${notes.length ? `, ${notes.join(', ')}` : ''}`); return b; }));
      const etat = j => { const m = G.j[j], v = MOTEUR.visibles(G, j), l = MOTEUR.libres(G, j);
        const d = el('div', { className: 'etat' }, el('span', { textContent: j ? `Lui · main ${m.main.length} · défausse ${m.defausse.length}` : `Toi · défausse ${m.defausse.length} · deck ${m.deck.length}` }), el('div', { className: `scenes${j ? '' : ' moi'}` }, ...m.scenes.map(x => el('span', { className: `${x.v ? 'visible' : ''}${x.incl ? ' incl' : ''}`, textContent: x.v ? '+1' : '' }))));
        d.setAttribute('role', 'img'); d.setAttribute('aria-label', j ? `Lui, ${BOITES[m.cle].nom} : ${m.main.length} carte${s(m.main.length)} en main, ${m.defausse.length} en défausse, ${v} Scène${s(v)} face visible sur ${m.scenes.length}` : `Toi : ${l} Scène${s(l)} redressée${s(l)} sur ${m.scenes.length}, ${v} face visible, ${m.defausse.length} en défausse, ${m.deck.length} dans le deck`); return d; };
      const defausser = question?.q === 'defausse';
      const main = el('div', { className: 'main' }, ...G.j[0].main.map((num, k) => { const c = CARTES[num], non = !defausser && (G.actif === 1 || G.phase !== 'main' || MOTEUR.empeche(G, 0, num));
        const b = el('button', { type: 'button', className: `carte-main genre-${c.t}${non && G.phase !== 'debut' ? ' chere' : ''}${defausser ? ' prete' : ''}`, onclick: () => toucherMain(k) }, el('img', { src: image(num), alt: '' }), el('span', { className: 'cout', textContent: c.c }), c.t === 'p' ? el('span', { className: 'insp', textContent: c.i }) : '', el('b', { textContent: c.n }), el('span', { className: 'genre', textContent: GENRE[c.t] }), el('span', { className: 'effet', textContent: c.x })); b.dataset.cle = `main${k}`; b.title = resume(num); b.setAttribute('aria-pressed', choisie === k); b.setAttribute('aria-label', resume(num)); return b; }));
      const x0 = corps.querySelector('.main')?.scrollLeft || 0; main.setAttribute('role', 'group'); main.setAttribute('aria-label', 'Ta main');
      corps.replaceChildren(histoires, etat(1), el('div', { className: 'prairie' }, rang(1), voies.length ? el('div', { className: 'voies' }, ...voies.map(([x], i) => el('span', { className: `${i < G.couloir ? 'faite' : i === G.couloir ? 'ici' : ''}${x === 'Rien' ? ' rien' : ''}`, textContent: `${i < G.couloir ? '✓ ' : ''}${x}` }))) : el('div', { className: 'voies' }), rang(0)), etat(0), main); main.scrollLeft = x0;
      if (actif) corps.querySelector(`[data-cle="${actif}"]`)?.focus({ preventScroll: true });
    }
    /** Joue l'animation d'une action, puis laisse le temps de la voir. */
    async function effet([quoi, j, x, n]) {
      dessiner();
      if (quoi === 'pose') { case_(j, x).classList.add('arrive'); etoiles(centre(case_(j, x)), 16); return souffler(500); }
      if (quoi === 'objet') { case_(j, x).classList.add('brille'); etoiles(centre(case_(j, x)), 10, { couleurs: ['#7cc8f5', '#fff', '#ffe07a'] }); return souffler(450); }
      if (quoi === 'part') { case_(j, x).classList.add('part'); etoiles(centre(case_(j, x)), 12, { couleurs: ['#b79af0', '#fff'] }); return souffler(450); }
      if (quoi === 'evt') { const p = corps.querySelector('.prairie'); p.append(el('div', { className: 'annonce' }, el('img', { src: image(x), alt: '' }), el('b', { textContent: CARTES[x].n }))); etoiles(centre(p), 26, { v: 330, r: 10 }); return souffler(1000); }
      if (quoi === 'bonus' || quoi === 'boost') { const b = case_(j, x), haut = n > 0; b.classList.add('brille'); b.append(el('span', { className: `flotte${haut ? '' : ' bas'}`, textContent: `${haut ? '+' : ''}${n}` })); if (haut) etoiles(centre(b), 9, { couleurs: ['#ffd95e', '#fff', '#8fe3a4'] }); return souffler(quoi === 'boost' ? 420 : 650); }
      if (quoi === 'promote') { const a = etape(j, x - 1), b = etape(j, x); arc(centre(a), centre(b), 34, 3); b.classList.add('brille'); etoiles(centre(b), 18); return souffler(900); }
      if (quoi === 'intervene') { etoiles(centre(etape(j, x)), 18, { couleurs: ['#6a3f9c', '#b79af0', '#fff'] }); return souffler(600); }
    }

    function poserQuestionMain() {
      const k = choisie, c = k != null && CARTES[G.j[0].main[k]], annuler = ['Annuler', () => toucherMain(k), 'annuler', 1];
      if (!c) { consigne('Touche une carte, ou termine la phase.'); return boutons([[G.tour > 2 ? 'Passer au Contact' : 'Finir mon tour', () => repondre(null), 'fin'], ...aide()]); }
      if (c.t === 'e') { consigne(`Jouer ${c.n} pour ${c.c} Scène${s(c.c)} ?`); return boutons([['Jouer cette carte', () => repondre(question.options.find(o => o && o.k === k)), 'jouer'], annuler]); }
      consigne(c.t === 'p' ? `Où poser ${c.n} ?` : `À qui donner ${c.n} ?`); boutons([annuler]);
    }
    const attendre = f => new Promise(ok => { geste = ok; f(); });
    const auClavier = () => { const f = document.activeElement; if (!f || f === document.body) gestes.firstChild?.focus({ preventScroll: true }); };
    const continuer = (texte, ...plus) => attendre(() => { boutons([[texte || 'Continuer', () => repondre(), 'suite'], ...plus]); auClavier(); });
    function demanderEncore() {
      const q = question, conclure = l => boutons([...l, ...aide()]); dessiner();
      if (q.q === 'main') poserQuestionMain(); else consigne(q.texte);
      if (q.q === 'mulligan') conclure([['Garder', () => repondre('garder'), 'garder'], ['Changer les 5', () => repondre('changer'), 'changer']]);
      if (q.q === 'action') conclure(q.options.map(o => [o === 'promote' ? `Avancer à l'étape ${ETAPES[G.j[0].stade + 1]} (Promote)` : `Retirer son Plan ${ETAPES[G.j[1].plans.findIndex(Boolean) + 1]} (Intervene)`, () => repondre(o), o]));
      if (q.q === 'boost') conclure([['+1 : retourner 1 Scène', () => repondre('oui'), 'oui'], [`Rester à ${insp(G, 0, q.i)}`, () => repondre('non'), 'non']]);
      if (q.q === 'dessus') conclure([['Laisser dessus', () => repondre('dessus'), 'dessus'], ['Mettre dessous', () => repondre('dessous'), 'dessous']]);
      if (q.q === 'reprendre') conclure(q.options.map(n => [CARTES[n].n, () => repondre(n), n]));
      if (q.q === 'cible' || q.q === 'defausse') conclure([]);
      if (q.q === 'action') { const n = G.j[0].stade + 1; etape(0, n).classList.add('but'); if (G.j[1].plans[n - 1]) etape(1, n).classList.add('bloque'); }
    }
    function demander(q) {
      return attendre(() => {
        question = q; montrer(); if (guidee && G.tour > TOURS_GUIDES) { guidee = false; lecon('seul'); }
        if (guidee) q.v = MOTEUR.repondre(G, q);
        if (q.q === 'main') { if (guidee) { vues.add('main'); lecon(`t${G.tour}`); } else lecon('main'); if (G.j[0].defausse.length) lecon('defausse'); }
        if (['mulligan', 'action', 'boost'].includes(q.q)) lecon(q.q);
        if (q.q === 'action' && !guidee && !q.options.includes('promote')) ecrire(`Tu ne peux pas encore avancer : son Plan ${ETAPES[G.j[0].stade + 1]}, en rouge, bloque ton étape ${ETAPES[G.j[0].stade + 1]} (404.4.1).`);
        if (q.q === 'boost') { const n = G.actif === 0 && MOTEUR.peutBoost(G, 1, q.i) ? MOTEUR.visibles(G, 1) : 0; if (n) ecrire(`Il a ${n} Scène${s(n)} face visible pour répondre après toi.`); }
        if (q.q === 'dessus') ecrire(resume(q.carte));
        demanderEncore(); });
    }
    async function visiter() {
      for (const [k, [ou, titre, texte]] of VISITE.entries()) {
        dessiner(); const x = corps.querySelector(ou); x.classList.add('visite'); consigne(titre); pas.textContent = `Visite de la table, ${k + 1} sur ${VISITE.length}`; lignes.replaceChildren(); ecrire(texte); let stop = false;
        const attente = continuer(k + 1 < VISITE.length ? 'Suivant' : 'C\'est parti !', ...(k + 1 < VISITE.length ? [['Passer la visite', () => { stop = true; repondre(); }, 'passer', 1]] : [])); await attente; if (stop || moi !== numero) return;
      }
    }

    dessiner(); if (guidee) await visiter(); if (moi !== numero) return;
    let r = partie.next();
    while (!r.done) {
      const v = r.value; let x;
      if (v.q && v.j === 0) { x = await demander(v); question = null; guide.hidden = true; but.parentElement.hidden = false; gestes.replaceChildren(); }
      else if (v.q) { x = force(G, v); if (v.q === 'main' && !x && nouvelles.length) { montrer(); consigne('Il a fini de poser ses cartes.'); if (!guidee) lecon('lui'); dessiner(); await continuer(); } }
      else {
        const t = v.de === 1 ? v.texteLui || v.texte : v.texte; if (v.titre === 'debut') { journal.append(el('li', {}, el('strong', { textContent: `Tour ${Math.ceil(G.tour / 2)}, ${v.de ? 'à lui' : 'à toi'}` }))); if (v.de) { lignes.replaceChildren(); consigne('C\'est à lui de jouer.'); } }
        if (v.titre === 'contacts') {                             // avant le premier couloir : ce qui va se passer dans les trois
          dessiner(); journal.append(el('li', { textContent: t }));
          if (guidee && !vues.has(`contacts${v.de}`)) { vues.add('contact').add('lui'); montrer(); consigne(t); lecon(`contacts${v.de}`); await continuer(v.de ? 'Voir ses Contacts' : 'Commencer à gauche'); if (moi !== numero) return; }
          r = partie.next(); continue;
        }
        if (v.titre !== 'fin') { if (!['debut', 'Contact'].includes(v.titre) && t !== 'Il pioche 1 carte.' && !(v.de === 0 && v.fx?.[0] === 'boost')) nouvelles.push(t); journal.append(el('li', { textContent: t })); } if (v.joue && v.de === 1 && CARTES[v.joue].t === 'p' && CARTES[v.joue].x) nouvelles.push(`Son effet : ${CARTES[v.joue].x}`);
        if (v.fx?.[0] === 'intervene' && v.de === 0) { const n = G.j[0].stade + 1; nouvelles.push(G.j[1].plans[n - 1] ? `Son Plan ${ETAPES[n]} te bloque encore.` : `L'étape ${ETAPES[n]} est libre : ta prochaine action pourra t'y faire avancer.`); }
        if (v.fx) { consigne(t); lignes.replaceChildren(); await effet(v.fx); if (moi !== numero) return; }
        if (v.pause && nouvelles.length) { choc = v.choc; montrer(); consigne(v.choc ? 'Résultat du Contact' : G.phase === 'debut' ? 'Les Plans sont posés' : G.phase === 'contact' ? (G.actif ? 'Son action' : 'Ton action') : G.phase === 'end' ? 'Fin du tour' : G.tour <= 2 ? 'Pas encore de Contact' : 'Fin de la phase');
          if (v.choc) { lecon('contact'); if (G.j[0].cases[v.choc.i] && CARTES[G.j[0].cases[v.choc.i].num].n !== BOITES[cle].nom && MOTEUR.visibles(G, 0)) lecon('pasBoost'); }
          dessiner(); if (v.choc) { const [a, b] = [centre(case_(0, v.choc.i)), centre(case_(1, v.choc.i))]; setTimeout(() => etoiles([a[0], (a[1] + b[1]) / 2], 22, { v: 280, r: 10 }), calme ? 0 : 230); }
          await continuer(); choc = null; }
      }
      if (moi !== numero) return; r = partie.next(x);
    }
    const gagne = G.fini.gagnant === 0, t = Math.ceil(G.tour / 2); question = null; montrer(); consigne(gagne ? 'Tu as gagné !' : 'Il a gagné cette fois'); dessiner(); if (gagne) { table.classList.add('victoire'); fete(); }
    ecrire(G.fini.raison === 'deck' ? `${gagne ? 'Il devait' : 'Tu devais'} piocher avec un deck vide : la partie s'arrête (104.2).` : `${gagne ? 'Tu es' : 'Il est'} à l'étape IV au tour ${t} (104.1).`);
    ecrire(gagne ? 'Tu connais assez de règles pour jouer à une vraie table.' : `Tu étais ${G.j[0].stade ? `à l'étape ${ETAPES[G.j[0].stade]}` : 'encore au départ'}. Pose quelqu'un en face de ses personnages, et garde des Scènes face visible pour répondre.`);
    boutons([['Rejouer', () => lancer(cle), 'rejouer'], ['Changer de deck', accueil, 'deck', 1]]);
  }
  zone.hidden = false; accueil();
})();
