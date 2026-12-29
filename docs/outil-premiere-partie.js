// Ta première partie : des mini-jeux pour apprendre sans cartes.
// Règles relues dans le règlement v1.3.0 : 103.4, 104, 204.5, 303, 402 à 405 (numéros cités dans les messages).
(() => {
  let g; const W = 220, H = 304;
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

  const zone = document.getElementById('premiere'), plateau = zone.querySelector('.plateau'), CLE = 'mlp-premiere-partie';
  const el = (n, p = {}, ...x) => { const y = Object.assign(document.createElement(n), p); y.append(...x); return y; };
  const s = n => n > 1 ? 's' : '', LIEUX = ['à gauche', 'au milieu', 'à droite'];

  // ---------- Les cartes, dessinées avec les mêmes poneys que les vidéos ----------
  const MOI = '#d8438c', LUI = '#2f7fc4', ENCRE = '#4a2360';
  const PONEYS = [['#ffe0c4', ['#35b8ad', '#ff8f7a', '#ffd66e']], ['#d9c8f5', ['#5b3fa0', '#e56fa6', '#8f7be0']], ['#cdeac0', ['#e5842e', '#ffd66e', '#c2571a']], ['#cfe6fb', ['#3f6fc4', '#fff', '#8ec9f2']], ['#ffd3e2', ['#c2408a', '#ff9ec4', '#fff']]];
  const chiffre = (x, px, y, t, c) => { g.font = `700 ${t}px ${POLICE}`; g.fillStyle = c; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(x, px, y + t * .1); };
  function toile(f) { const c = el('canvas', { width: W * 1.5, height: H * 1.5 }); c.setAttribute('aria-hidden', 'true'); g = c.getContext('2d'); g.scale(1.5, 1.5); g.translate(110, 152); f(); return c; }
  const perso = (o, camp = MOI) => toile(() => {
    boite(-110, -152, 220, 304, 26, camp); g.fillStyle = degrade(-140, 40, '#bfe3ff', '#fff3d6'); g.beginPath(); g.roundRect(-98, -140, 196, 172, 16); g.fill();
    g.save(); g.beginPath(); g.roundRect(-98, -140, 196, 172, 16); g.clip(); rond(0, 120, 130, '#a5dcc4'); poney(14, -22, .37, .12, ...PONEYS[o.p]); g.restore();
    boite(-98, 36, 196, 104, 16, '#fff'); for (let i = 0; i < 3; i++) boite(-84, 58 + i * 24, 96 - i * 16, 10, 5, '#dccbe8');
    g.fillStyle = ENCRE; g.beginPath(); for (let i = 0; i < 6; i++) g.lineTo(-72 + 42 * Math.cos(i * PI / 3 + PI / 6), -112 + 42 * Math.sin(i * PI / 3 + PI / 6)); g.closePath(); g.lineJoin = 'round'; g.lineWidth = 7; g.strokeStyle = '#fff'; g.stroke(); g.fill(); chiffre(o.cout, -72, -112, 56, '#fff');
    rond(62, 104, 54, '#fff'); rond(62, 104, 46, o.plus ? '#20784a' : '#ffc93c'); chiffre(o.insp + (o.plus || 0), 62, 104, 70, o.plus ? '#fff' : ENCRE); });
  const scene = () => toile(() => { boite(-110, -152, 220, 304, 26, '#2f9e62'); g.save(); g.beginPath(); g.roundRect(-96, -138, 192, 276, 18); g.clip(); g.fillStyle = degrade(-138, 138, '#bdeaf6', '#e9f7d8'); g.fillRect(-96, -138, 192, 276); rond(50, -78, 32, '#ffe07a'); rond(-50, 190, 150, '#7fcfa6'); rond(80, 210, 150, '#5fbb8c'); g.restore(); });
  const nom = o => `coût ${o.cout}, Inspiration ${o.insp + (o.plus || 0)}`;

  // ---------- Commun aux mini-jeux ----------
  let fautes = 0, commence = false, actuel = 0;
  const memoire = () => { try { return JSON.parse(localStorage.getItem(CLE)) || {}; } catch { return {}; } };
  const retenir = n => { try { localStorage.setItem(CLE, JSON.stringify({ ...memoire(), [n]: 1 })); } catch { /* navigation privée */ } };
  function cadre(pas, total, texte) {                          // la consigne reste au-dessus du plateau, la réponse s'écrit dessous
    const retour = el('p', { className: 'retour' }); retour.setAttribute('role', 'status');
    const boiteConsigne = el('div', { className: 'consigne' }, el('p', { className: 'pas', textContent: `Étape ${pas + 1} sur ${total}` }), el('p', {}, el('strong', { textContent: texte })), retour);
    plateau.replaceChildren(boiteConsigne); if (commence) queueMicrotask(() => plateau.scrollIntoView({ block: 'start' })); commence = true;   // pas au premier affichage, et une fois le plateau rempli
    return (x, ton = '') => { retour.textContent = x; retour.className = `retour ${ton}`; if (ton === 'non') fautes++; };
  }
  const rangee = (classe, ...x) => el('div', { className: `rangee ${classe}` }, ...x), legende = x => el('p', { className: 'legende', textContent: x });
  function suite(texte, f) { const b = el('button', { type: 'button', textContent: texte, onclick: f }); plateau.append(rangee('suite', b)); b.focus({ preventScroll: true }); b.scrollIntoView({ block: 'nearest' }); }

  // ---------- 1. Pose ton premier poney ----------
  const POSES = [
    { texte: 'Pose un personnage. Choisis d\'abord une carte de ta main que tu peux payer.', scenes: 3, main: [{ cout: 5, insp: 7, p: 1 }, { cout: 2, insp: 4, p: 0 }, { cout: 4, insp: 6, p: 2 }], pose: [null, null, null], but: 1,
      fin: 'Bravo ! Ton poney est en jeu. Tu as payé son coût en inclinant tes Scènes.' },
    { texte: 'Tu as déjà deux personnages en jeu. Ajoute celui de ta main.', scenes: 4, main: [{ cout: 3, insp: 5, p: 4 }], pose: [{ cout: 1, insp: 2, p: 2 }, null, { cout: 2, insp: 4, p: 0 }], but: 1,
      fin: 'Oui ! Tes 3 emplacements sont pleins. Tu ne pourras plus poser de personnage tant qu\'aucun ne part (303.3).' },
    { texte: 'Tu as 5 Scènes. Pose deux personnages pendant ce tour.', scenes: 5, main: [{ cout: 4, insp: 6, p: 3 }, { cout: 2, insp: 4, p: 0 }, { cout: 3, insp: 5, p: 1 }], pose: [null, null, null], but: 2,
      fin: 'Parfait : 2 + 3 = 5, aucune Scène gaspillée. Tu peux poser autant de personnages que tu peux en payer.' }];
  function pose(n) {
    const m = POSES[n], dire = cadre(n, POSES.length, m.texte), places = [...m.pose]; let choisie = null, poses = 0, fini = false;
    const scenes = Array.from({ length: m.scenes }, (_, i) => { const b = el('button', { type: 'button', className: 'c scene', onclick: () => incliner(b) }, scene()); b.setAttribute('aria-pressed', 'false'); b.setAttribute('aria-label', `Scène ${i + 1}`); return b; });
    const engagees = () => scenes.filter(b => b.ariaPressed === 'true' && !b.classList.contains('payee')), libres = () => scenes.filter(b => !b.classList.contains('payee')).length;
    const cartes = m.main.map(o => { const b = el('button', { type: 'button', className: 'c', onclick: () => choisir(o, b) }, perso(o)); b.setAttribute('aria-pressed', 'false'); b.setAttribute('aria-label', `Personnage, ${nom(o)}`); return b; });
    const cases = places.map((o, i) => { const b = el('button', { type: 'button', className: 'place', onclick: () => poser(i) }); remplir(b, o, i); return b; });
    function remplir(b, o, i) { b.classList.toggle('pleine', !!o); b.replaceChildren(o ? perso(o) : ['Gauche', 'Milieu', 'Droite'][i]); b.setAttribute('aria-label', `Emplacement ${LIEUX[i]}, ${o ? `occupé, ${nom(o)}` : 'vide'}`); }
    const pret = () => choisie && engagees().length === choisie.o.cout;
    const montrer = () => cases.forEach((b, i) => b.classList.toggle('prete', !!pret() && !places[i]));
    function choisir(o, b) {
      if (fini) return;
      if (o.cout > libres()) return dire(`Trop cher : ce personnage coûte ${o.cout}, et tu as ${libres()} Scène${s(libres())} redressée${s(libres())}. Le coût est dans l'hexagone, en haut à gauche.`, 'non');
      engagees().forEach(x => x.setAttribute('aria-pressed', 'false')); cartes.forEach(x => x.setAttribute('aria-pressed', x === b)); choisie = { o, b }; montrer();
      dire(`Il coûte ${o.cout}. Paie maintenant : touche ${o.cout} Scène${s(o.cout)} pour ${o.cout > 1 ? 'les' : 'l\''}${o.cout > 1 ? ' ' : ''}incliner.`);
    }
    function incliner(b) {
      if (fini) return;
      if (b.classList.contains('payee')) return dire('Cette Scène a déjà payé. Elle se redresse au début de ton prochain tour.');
      if (!choisie) return dire('Choisis d\'abord la carte à payer, dans ta main.');
      if (b.ariaPressed !== 'true' && pret()) return dire(`Ça suffit : on incline exactement le coût, ni plus ni moins (403). Touche un emplacement vide.`);
      b.setAttribute('aria-pressed', b.ariaPressed !== 'true'); montrer(); const reste = choisie.o.cout - engagees().length;
      dire(reste ? `Encore ${reste} Scène${s(reste)} à incliner.` : 'C\'est payé ! Touche un emplacement vide pour poser ton personnage.');
    }
    function poser(i) {
      if (fini) return;
      if (!choisie) return dire('Choisis d\'abord une carte dans ta main.');
      if (!pret()) return dire('Il faut payer avant de poser : incline des Scènes.');
      if (places[i]) return dire('Cet emplacement est occupé. On ne remplace pas un personnage déjà posé, et on ne le déplace pas (303.2 et 303.3).', 'non');
      places[i] = choisie.o; engagees().forEach(x => x.classList.add('payee')); remplir(cases[i], choisie.o, i); cartes.splice(cartes.indexOf(choisie.b), 1); choisie.b.remove(); choisie = null; poses++; montrer(); cases[i].focus({ preventScroll: true });
      if (poses === m.but) { fini = true; dire(m.fin, 'oui'); return suite(n + 1 < POSES.length ? 'Étape suivante' : 'Terminer', () => n + 1 < POSES.length ? pose(n + 1) : fin(1)); }
      if (cartes.some((_, k) => reste()[k].cout <= libres())) return dire(`Et un ! Il te reste ${libres()} Scène${s(libres())} redressée${s(libres())}. Pose le deuxième.`, 'oui');
      fini = true; dire(`Il te reste ${libres()} Scène${s(libres())} redressée${s(libres())} : plus assez pour un deuxième personnage. Cherche deux cartes dont les coûts font ${m.scenes} ou moins.`, 'non'); suite('Réessayer', () => pose(n));
    }
    const reste = () => m.main.filter(o => !places.includes(o));
    plateau.append(legende('Tes 3 emplacements'), rangee('', ...cases), legende('Tes Scènes : ton énergie'), rangee('scenes', ...scenes), legende('Ta main'), rangee('main', ...cartes));
  }

  // ---------- 2. Contact ! ----------
  const DUELS = [
    { moi: { cout: 3, insp: 5, p: 0 }, lui: { cout: 2, insp: 3, p: 3 }, texte: 'Deux personnages sont face à face. Que se passe-t-il ?', oui: '5 contre 3 : le tien gagne. Il reste en place, et ne fait rien d\'autre (404.3.4a).' },
    { moi: { cout: 2, insp: 4, p: 4 }, lui: { cout: 2, insp: 4, p: 1 }, texte: 'Et ici ?', oui: '4 contre 4 : à égalité, les deux partent (404.3.3).' },
    { moi: { cout: 5, insp: 4, p: 2 }, lui: { cout: 3, insp: 5, p: 3 }, texte: 'Attention au piège !', oui: '4 contre 5 : le tien part. Le coût ne compte pas, seule l\'Inspiration décide. C\'est le nombre en bas à droite.' },
    { moi: { cout: 2, insp: 3, plus: 2, p: 0 }, lui: { cout: 2, insp: 4, p: 1 }, texte: 'Une carte donne +2 à ton personnage, qui avait 3. Et maintenant ?', oui: '3 + 2 = 5, contre 4 : le tien gagne. Les bonus comptent dans l\'Inspiration.' }];
  function heurter(haut, bas, r) { haut.classList.add('heurt-haut'); bas.classList.add('heurt-bas'); if (r >= 0) haut.classList.add('part'); if (r <= 0) bas.classList.add('part'); }
  const figure = (o, camp) => { const f = el('div', { className: 'c' }, perso(o, camp)); f.setAttribute('role', 'img'); f.setAttribute('aria-label', nom(o)); return f; };
  function contact(n) {
    if (n === DUELS.length) return placer();
    const { moi, lui, texte, oui } = DUELS[n], dire = cadre(n, DUELS.length + 1, texte), a = figure(lui, LUI), b = figure(moi), r = Math.sign(moi.insp + (moi.plus || 0) - lui.insp);
    const choix = [['Le mien gagne', 1], ['Les deux partent', 0], ['Le mien part', -1]].map(([t, v]) => el('button', { type: 'button', textContent: t, onclick: () => {
      choix.forEach(x => { x.disabled = true; }); dire(`${v === r ? 'Oui !' : 'Non.'} ${oui}`, v === r ? 'oui' : 'non'); heurter(a, b, r); suite('Suivant', () => contact(n + 1)); } }));
    const c = rangee('reglages', ...choix); c.style.flexWrap = 'wrap';
    plateau.append(legende('En face'), rangee('', a), rangee('', b), legende('Toi'), c);
  }
  function placer() {
    const EN_FACE = [{ cout: 3, insp: 5, p: 3 }, { cout: 2, insp: 4, p: 1 }, { cout: 2, insp: 3, p: 2 }], o = { cout: 2, insp: 4, p: 0 };
    const dire = cadre(DUELS.length, DUELS.length + 1, 'À toi de choisir ton Contact. Où poses-tu ton personnage à 4 pour gagner ?');
    const hauts = EN_FACE.map(x => figure(x, LUI)); let fini = false;
    const cases = hauts.map((h, i) => { const b = el('button', { type: 'button', className: 'place prete', textContent: ['Gauche', 'Milieu', 'Droite'][i], onclick: () => {
      if (fini) return; const r = Math.sign(o.insp - EN_FACE[i].insp);
      if (r < 0) return dire('4 contre 5 : il partirait. Cherche un adversaire plus faible.', 'non');
      if (!r) return dire('4 contre 4 : les deux partiraient. Tu peux faire mieux.', 'non');
      fini = true; const f = figure(o); cases.forEach(x => x.classList.remove('prete')); b.classList.add('pleine'); b.replaceChildren(f); main.replaceChildren(); heurter(h, f, r);
      dire('Bien vu ! 4 contre 3 : le tien gagne et garde sa place. Choisir où poser, c\'est déjà choisir ses Contacts.', 'oui'); suite('Terminer', () => fin(2)); } });
      b.setAttribute('aria-label', `Emplacement ${LIEUX[i]}, face à Inspiration ${EN_FACE[i].insp}`); return b; });
    const main = rangee('main', figure(o));
    plateau.append(legende('En face'), rangee('', ...hauts), rangee('', ...cases), legende('Ton personnage'), main);
  }

  // ---------- Commun aux jeux 3 à 6 : histoires, cartes en petit, choix ----------
  const ETAPES = ['Départ', 'I', 'II', 'III', 'IV'], COULOIRS = ['Gauche', 'Milieu', 'Droite'];
  const sceneBoost = () => { const c = scene(); chiffre('+1', 0, -30, 120, ENCRE); return c; };                       // g est encore le contexte de c
  const dos = () => toile(() => { boite(-110, -152, 220, 304, 26, '#6a3f9c'); boite(-94, -136, 188, 272, 18, '#8b62b8'); etoile(0, 0, 58, '#e0c9f3'); });
  const pion = camp => toile(() => { rond(0, 0, 108, camp); rond(0, 0, 92, '#fff'); g.save(); g.beginPath(); g.arc(0, 0, 92, 0, TAU); g.clip(); poney(6, 18, .34, .12, ...PONEYS[camp === MOI ? 0 : 3]); g.restore(); });
  function boutons(liste) { const r = rangee('reglages', ...liste.map(([t, f, d]) => el('button', { type: 'button', className: d ? 'discret' : '', textContent: t, onclick: f }))); r.style.flexWrap = 'wrap'; return r; }
  /** Les deux histoires l'une au-dessus de l'autre : le Plan d'en face est juste au-dessus de l'étape qu'il bloque. */
  function histoires(moi, lui) {
    const ligne = (j, nomJ, camp) => el('tr', {}, el('th', { scope: 'row', textContent: nomJ }), ...ETAPES.map((x, i) => {
      const td = el('td', { className: j.stade === i ? 'ici' : '' }), plan = i > 0 && j.plans[i - 1];
      if (plan) td.append(el('span', { className: 'plan', textContent: 'Plan' }));
      if (j.stade === i) { td.append(pion(camp)); td.append(el('span', { className: 'lu', textContent: camp === MOI ? 'ton pion' : 'son pion' })); }
      return td; }));
    return el('table', { className: 'histoires' }, el('caption', { textContent: 'Les deux histoires' }), el('thead', {}, el('tr', {}, el('td'), ...ETAPES.map(x => el('th', { scope: 'col', textContent: x })))), el('tbody', {}, ligne(lui, 'Lui', LUI), ligne(moi, 'Toi', MOI)));
  }
  const peutPromote = (a, b) => a.stade < 4 && !b.plans[a.stade], peutIntervene = b => b.plans.some(Boolean);
  const promote = a => { a.stade++; }, intervene = b => { const i = b.plans.findIndex(Boolean); b.plans[i] = 0; return ETAPES[i + 1]; };
  const bloque = (a) => `Impossible : son Plan ${ETAPES[a.stade + 1]} bloque ton étape ${ETAPES[a.stade + 1]} (404.4.1). Retire-le d'abord avec Intervene.`;

  // ---------- 3. La voie libre ----------
  const VOIES = [
    { texte: 'Touche ton personnage qui a la voie libre.', couloir: true },
    { texte: 'Ta voie est libre : tu as 1 action. Laquelle est possible ?', moi: { stade: 0, plans: [1, 1, 1, 1] }, lui: { stade: 0, plans: [1, 1, 1, 1] }, actions: 1,
      fin: 'Oui ! Intervene retire toujours le Plan de l\'étape la plus basse. L\'étape I est ouverte.' },
    { texte: 'Deux voies libres, donc 2 actions. Sers-toi des deux.', moi: { stade: 0, plans: [1, 1, 1, 1] }, lui: { stade: 0, plans: [0, 1, 1, 1] }, actions: 2,
      fin: 'Bien joué. Une action par voie libre, et tu choisis à chaque fois. Avec de vraies cartes, chaque Promote applique aussi l\'effet écrit sur ta carte Story (404.4.1).' },
    { texte: 'Tu es à l\'étape III, avec 2 actions. Gagne la partie !', moi: { stade: 3, plans: [0, 0, 1, 1] }, lui: { stade: 2, plans: [0, 0, 0, 1] }, actions: 2,
      fin: 'Gagné ! Arriver à l\'étape IV suffit, tout de suite (104.1).' }];
  function voie(n) {
    const m = VOIES[n], dire = cadre(n, VOIES.length, m.texte), suivre = () => n + 1 < VOIES.length ? suite('Étape suivante', () => voie(n + 1)) : suite('Terminer', () => fin(3));
    if (m.couloir) {
      const eux = [{ cout: 2, insp: 4, p: 3 }, null, null], miens = [{ cout: 3, insp: 5, p: 0 }, { cout: 1, insp: 2, p: 2 }, null]; let fini = false;
      const vide = () => el('div', { className: 'place', textContent: 'Vide' });
      const cases = miens.map((o, i) => { const b = el('button', { type: 'button', className: `place ${o ? 'pleine' : ''}`, onclick: () => {
        if (fini) return;
        if (!o) return dire('Ici tu n\'as personne : le couloir est sauté, et il ne se passe rien (404.5).', 'non');
        if (eux[i]) return dire('Celui-ci a un adversaire en face : c\'est un Contact. Même s\'il gagne, il ne fait pas d\'action.', 'non');
        fini = true; dire('Oui ! Personne en face : il te donne 1 action, même avec seulement 2 d\'Inspiration.', 'oui'); suivre(); } }, o ? perso(o) : 'Vide');
        b.setAttribute('aria-label', `${COULOIRS[i]} : ${o ? nom(o) : 'vide'}, en face : ${eux[i] ? nom(eux[i]) : 'personne'}`); return b; });
      return plateau.append(legende('En face'), rangee('', ...eux.map(o => o ? figure(o, LUI) : vide())), rangee('', ...cases), legende('Toi'));
    }
    const moi = { ...m.moi }, lui = { ...m.lui, plans: [...m.lui.plans] }; let reste = m.actions;
    const zoneH = el('div'), dessiner = () => zoneH.replaceChildren(histoires(moi, lui)); dessiner();
    const apres = x => { dessiner(); if (moi.stade === 4 || !reste) { choix.remove(); dire(m.fin, 'oui'); return suivre(); } dire(`${x} Encore ${reste} action.`, 'oui'); };
    const choix = boutons([['Promote : avancer', () => { if (!peutPromote(moi, lui)) return dire(bloque(moi), 'non'); promote(moi); reste--; apres(`Tu passes à l'étape ${ETAPES[moi.stade]}.`); }],
      ['Intervene : retirer un Plan', () => { const x = intervene(lui); reste--; apres(`Son Plan ${x} est retiré.`); }]]);
    plateau.append(zoneH, choix);
  }

  // ---------- 4. L'Inspo Boost ----------
  const BOOSTS = [
    { texte: 'À égalité, les deux partiraient. Touche une Scène face visible pour gagner ce Contact.', moi: { cout: 2, insp: 4, p: 0 }, lui: { cout: 2, insp: 4, p: 1 }, miennes: 2, siennes: 0, ideal: 1,
      bien: 'Une seule Scène suffisait, et l\'autre est encore prête pour un prochain Contact.', trop: 'Mais une seule Scène suffisait : l\'autre est dépensée pour rien. Essaie avec une de moins.', peu: 'Il fallait retourner une Scène avant de valider.' },
    { texte: 'Cette fois, l\'adversaire a une Scène face visible, et il répond après toi. Gagne quand même.', moi: { cout: 3, insp: 5, p: 4 }, lui: { cout: 3, insp: 5, p: 3 }, miennes: 3, siennes: 1, ideal: 2,
      bien: 'Tu avais compté sa réponse. Regarde toujours ses Scènes face visible avant de t\'arrêter.', trop: 'Mais avec une Scène de moins, tu gagnais déjà. Garde-la.', peu: 'Il a une Scène face visible : prévois un +1 de plus pour lui.' },
    { texte: 'Il a 6, tu as 3, et 2 Scènes face visible. Que fais-tu ?', moi: { cout: 2, insp: 3, p: 2 }, lui: { cout: 4, insp: 6, p: 1 }, miennes: 2, siennes: 0, ideal: 0,
      bien: 'Bon choix ! Il part dans tous les cas : 3 + 2 = 5, toujours moins que 6. Tes Scènes serviront ailleurs.', trop: 'Même avec tes 2 Scènes tu arrives à 5, moins que 6. Autant les garder : valide sans en retourner.' }];
  function boost(n) {
    if (n === BOOSTS.length) return cachee();
    const m = BOOSTS[n], dire = cadre(n, BOOSTS.length + 1, m.texte), moi = { ...m.moi, plus: 0 }, lui = { ...m.lui, plus: 0 }; let pris = 0, fini = false;
    const a = el('div', { className: 'rangee' }), b = el('div', { className: 'rangee' }), montrer = () => { a.replaceChildren(figure(lui, LUI)); b.replaceChildren(figure(moi)); }; montrer();
    const eux = Array.from({ length: m.siennes }, () => { const d = el('div', { className: 'c mini' }, sceneBoost()); d.setAttribute('role', 'img'); d.setAttribute('aria-label', 'Scène adverse face visible, +1'); return d; });
    const scenes = Array.from({ length: m.miennes }, (_, i) => { const s1 = el('button', { type: 'button', className: 'c scene', onclick: () => {
      if (fini) return; if (s1.disabled) return; s1.disabled = true; s1.replaceChildren(dos()); s1.setAttribute('aria-label', `Scène ${i + 1}, face cachée`); pris++; moi.plus = pris; montrer();
      dire(`+1 : ton personnage passe à ${moi.insp + pris}. La Scène est retournée face cachée. Encore une, ou tu valides ?`); } }, sceneBoost()); s1.setAttribute('aria-label', `Scène ${i + 1}, face visible, donne +1`); return s1; });
    const valider = boutons([['Valider', () => {
      if (fini) return; fini = true; valider.remove(); let rep = 0; const ecart = moi.insp + pris - lui.insp;
      if (m.siennes && ecart >= 0 && ecart <= m.siennes) { rep = m.siennes; lui.plus = rep; montrer(); eux.forEach(x => { x.replaceChildren(dos()); x.setAttribute('aria-label', 'Scène adverse, face cachée'); }); }
      const x = moi.insp + pris, y = lui.insp + rep, r = Math.sign(x - y), bon = pris === m.ideal;
      const issue = `${rep ? 'Il répond avec sa Scène. ' : ''}${x} contre ${y} : ${r > 0 ? 'le tien gagne' : r ? 'le tien part' : 'les deux partent'}.`;
      heurter(a.firstChild, b.firstChild, r); dire(`${issue} ${bon ? m.bien : pris > m.ideal ? m.trop : m.peu}`, bon ? 'oui' : 'non');
      suite(bon ? 'Étape suivante' : 'Réessayer', () => boost(bon ? n + 1 : n)); }]]);
    plateau.append(legende(m.siennes ? 'En face, avec sa Scène' : 'En face, sans Scène face visible'), eux.length ? rangee('', ...eux) : '', a, b, legende('Toi, et tes Scènes'), rangee('scenes', ...scenes), valider);
  }
  function cachee() {
    const dire = cadre(BOOSTS.length, BOOSTS.length + 1, 'Cette Scène a servi à un Inspo Boost : elle est face cachée. À quoi peut-elle encore servir ?');
    const d = el('div', { className: 'c' }, dos()); d.setAttribute('role', 'img'); d.setAttribute('aria-label', 'Scène face cachée');
    const choix = boutons([['À payer des cartes', 1], ['À redonner +1', 0], ['À plus rien', 0]].map(([t, v]) => [t, () => { choix.remove();
      dire(`${v ? 'Oui !' : 'Non.'} Face cachée, elle paie encore tes cartes, mais ne donne plus d'Inspo Boost (204.5.2a). Ton énergie ne baisse donc jamais.`, v ? 'oui' : 'non'); suite('Terminer', () => fin(4)); }]));
    plateau.append(rangee('', d), choix);
  }

  // ---------- La table des jeux 5 et 6 : un vrai tour, avec tes choix ----------
  // Tout attend un geste du joueur (attendre) ; changer de jeu enlève les boutons, donc la partie abandonnée s'arrête d'elle-même.
  const neuve = visible => ({ visible, incl: false }), libresDe = j => j.scenes.filter(x => !x.incl).length, visiblesDe = j => j.scenes.filter(x => x.visible).length;
  const payer = (j, n) => j.scenes.filter(x => !x.incl).slice(0, n).forEach(x => { x.incl = true; });
  function depenser(j, o) { j.scenes.find(x => x.visible).visible = false; o.plus = (o.plus || 0) + 1; }
  const melange = t => { for (let i = t.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [t[i], t[j]] = [t[j], t[i]]; } return t; };
  function table(moi, lui, pas, total) {
    const dire = cadre(pas, total, ''), but = plateau.querySelector('.consigne strong'), etape = plateau.querySelector('.pas'), corps = el('div', { className: 'table' }), bas = el('div', { className: 'bas' }), tete = el('div', { className: 'tete' }, plateau.firstChild, bas); plateau.append(tete, corps);   // consigne et boutons restent visibles en haut
    let geste = null, choisie = null, couloir = -1;
    const toucher = x => { const f = geste; geste = null; if (f) f(x); };
    const petite = (o, camp) => { const k = `${camp}${o.plus || 0}`; if (o.cle !== k) { o.cle = k; o.dessin = perso(o, camp); } return o.dessin; };
    const T = { moi, lui, dire, consigne(p, x) { etape.textContent = p; but.textContent = x; },
      get choisie() { return choisie; }, set choisie(x) { choisie = x; }, set couloir(i) { couloir = i; },
      dessiner() {
        const actif = document.activeElement?.dataset?.cle, prete = choisie && choisie.cout <= libresDe(moi);
        const rang = (j, camp) => rangee('', ...j.cases.map((o, i) => { const mien = camp === MOI, b = el(mien ? 'button' : 'div', { className: `place${o ? ' pleine' : ''}${mien && prete && !o ? ' prete' : ''}${couloir === i ? ' vise' : ''}` }, o ? petite(o, camp) : mien ? COULOIRS[i] : '');
          if (mien) { b.type = 'button'; b.dataset.cle = `case${i}`; b.onclick = () => toucher({ t: 'case', i }); } else b.setAttribute('role', 'img');
          b.setAttribute('aria-label', `${mien ? 'Ton emplacement' : 'En face,'} ${LIEUX[i]} : ${o ? nom(o) : 'vide'}`); return b; }));
        const sc = (j, mien) => rangee('petites', ...j.scenes.map((x, i) => { const b = el(mien ? 'button' : 'div', { className: `c mini${x.incl ? ' incl' : ''}` }, x.visible ? sceneBoost() : dos());
          if (mien) { b.type = 'button'; b.dataset.cle = `scene${i}`; b.onclick = () => toucher({ t: 'scene', i }); } else b.setAttribute('role', 'img');
          b.setAttribute('aria-label', `Scène ${mien ? '' : 'adverse '}${i + 1}, ${x.visible ? 'face visible' : 'face cachée'}${x.incl ? ', inclinée' : ''}`); return b; }));
        const main = rangee('petite-main', ...moi.main.map((o, i) => { const b = el('button', { type: 'button', className: `c${o.cout > libresDe(moi) ? ' chere' : ''}`, onclick: () => toucher({ t: 'carte', i }) }, petite(o, MOI)); b.dataset.cle = `carte${i}`; b.setAttribute('aria-pressed', o === choisie); b.setAttribute('aria-label', `Dans ta main : ${nom(o)}`); return b; }));
        corps.replaceChildren(histoires(moi, lui), legende(`En face : ${lui.main.length} carte${s(lui.main.length)} en main, ${visiblesDe(lui)} Scène${s(visiblesDe(lui))} face visible sur ${lui.scenes.length}`), sc(lui, false), rang(lui, LUI), rang(moi, MOI), legende(`Toi : ${libresDe(moi)} Scène${s(libresDe(moi))} redressée${s(libresDe(moi))}, ${visiblesDe(moi)} face visible`), sc(moi, true), ...(couloir < 0 && moi.main.length ? [legende('Ta main'), main] : []));
        if (actif) corps.querySelector(`[data-cle="${actif}"]`)?.focus({ preventScroll: true });
      },
      attendre(liste) { return new Promise(ok => { geste = x => { bas.replaceChildren(); ok(x); }; const b = boutons(liste.map(([t, v, d]) => [t, () => toucher({ t: 'bouton', v }), d])); bas.replaceChildren(b); const f = document.activeElement; if (commence && (!f || f === document.body)) b.firstChild?.focus({ preventScroll: true }); }); },
      async bouton(liste, sinon) { for (;;) { const x = await T.attendre(liste); if (x.t === 'bouton') return x.v; if (sinon) dire(sinon); } } };
    T.dessiner(); return T;
  }
  const debutTour = j => { j.scenes.forEach(x => { x.incl = false; }); };
  async function principale(T, guide) {
    const { moi, dire } = T;
    for (;;) {
      T.dessiner(); const x = await T.attendre([['Passer au Contact', 'fin']]);
      if (x.t === 'bouton') { if (guide && moi.main.length) { dire('Pas encore : tu as 4 Scènes et une carte à 3. Pose-la à droite, où personne n\'est en face.', 'non'); continue; } T.choisie = null; return; }
      if (x.t === 'scene') { dire('Pas besoin de toucher tes Scènes ici : le jeu incline le bon nombre quand tu poses une carte.'); continue; }
      if (x.t === 'carte') { const o = moi.main[x.i];
        if (o.cout > libresDe(moi)) dire(`Trop cher : il coûte ${o.cout}, et il te reste ${libresDe(moi)} Scène${s(libresDe(moi))} redressée${s(libresDe(moi))}.`, 'non');
        else if (moi.cases.every(Boolean)) dire('Tes 3 emplacements sont pris : tu ne peux plus poser de personnage (303.3).', 'non');
        else { T.choisie = o; dire('Touche un emplacement vide. Regarde qui est en face.'); } continue; }
      if (!T.choisie) { dire('Choisis d\'abord une carte de ta main.'); continue; }
      if (moi.cases[x.i]) { dire('Cet emplacement est occupé (303.3).', 'non'); continue; }
      const o = T.choisie; payer(moi, o.cout); moi.cases[x.i] = o; moi.main.splice(moi.main.indexOf(o), 1); T.choisie = null;
      dire(`Posé ${LIEUX[x.i]}, pour ${o.cout} Scène${s(o.cout)}. ${T.lui.cases[x.i] ? 'Il y aura Contact dans ce couloir.' : 'La voie est libre dans ce couloir.'}`, 'oui');
    }
  }
  /** Le bot retourne une Scène si elle suffit pour gagner, jamais deux : il reste battable par un débutant. */
  function botBoost(lui, o, contre) { const manque = contre - o.insp - (o.plus || 0) + 1; if (manque < 1 || manque > Math.min(1, visiblesDe(lui))) return 0; for (let i = 0; i < manque; i++) depenser(lui, o); return manque; }
  const total = o => o.insp + (o.plus || 0);
  async function monBoost(T, o, contre, guide) {
    while (visiblesDe(T.moi)) {
      T.dessiner(); T.dire(`${total(o)} pour toi, ${total(contre)} pour lui. Touche une Scène « +1 », ou valide.${visiblesDe(T.lui) && !T.dejaRepondu ? ` Il a ${visiblesDe(T.lui)} Scène${s(visiblesDe(T.lui))} face visible pour répondre.` : ''}`);
      const x = await T.attendre([['Valider', 'ok']]);
      if (x.t === 'bouton') { if (!guide || o.plus) return; T.consigne('Contact, à gauche', '4 contre 4, les deux partiraient. Retourne d\'abord ta Scène « +1 ».'); fautes++; continue; }
      if (x.t === 'scene' && T.moi.scenes[x.i].visible) { T.moi.scenes[x.i].visible = false; o.plus = (o.plus || 0) + 1; }
    }
  }
  /** Les 3 couloirs, de gauche à droite (404.2). Rend vrai si le joueur dont c'est le tour gagne la partie. */
  async function contacts(T, aMoi, guide) {
    const { moi, lui, dire } = T, a = aMoi ? moi : lui, b = aMoi ? lui : moi;
    for (let i = 0; i < 3; i++) {
      const pa = a.cases[i], pb = b.cases[i], pm = moi.cases[i], pl = lui.cases[i]; if (!pa) continue;
      T.couloir = i; T.consigne(aMoi ? `Contact, ${LIEUX[i]}` : `Son Contact, ${LIEUX[i]}`, pb ? 'Face à face : l\'Inspiration décide.' : aMoi ? 'La voie est libre : tu as 1 action.' : 'Sa voie est libre : il a 1 action.'); T.dessiner();
      if (!pb && aMoi) {
        dire(peutPromote(moi, lui) ? `Son Plan ${ETAPES[moi.stade + 1]} n'est pas là : les deux actions ${peutIntervene(lui) ? 'sont possibles.' : 'ne le sont pas, il n\'a plus de Plan. Avance !'}` : `Son Plan ${ETAPES[moi.stade + 1]} bloque ton étape ${ETAPES[moi.stade + 1]}.`);
        for (;;) {
          const v = await T.bouton([['Promote : avancer', 'p'], ['Intervene : retirer un Plan', 'i']]);
          if (v === 'p') { if (!peutPromote(moi, lui)) { dire(bloque(moi), 'non'); continue; } promote(moi);
            const effet = guide && moi.stade === 1; if (effet) moi.main.push(moi.pioche.pop());      // l'effet de la carte Story, comme dans files/debuter.md
            dire(`Tu passes à l'étape ${ETAPES[moi.stade]}.${effet ? ' L\'effet écrit sur cette carte Story s\'applique : ici, tu pioches 1 carte (404.4.1).' : ''}`, 'oui'); break; }
          if (!peutIntervene(lui)) { dire('Il n\'a plus aucun Plan à retirer : avance.', 'non'); continue; }
          const x = intervene(lui); if (lui.pioche.length) lui.main.push(lui.pioche.pop()); dire(`Son Plan ${x} est retiré. Pas de Pre-plan dessus : il reprend la carte en main (404.4.2).`, 'oui'); break;
        }
        T.dessiner(); if (moi.stade === 4) { await T.bouton([['Voir la fin', 1]]); return true; }
      } else if (!pb) {
        if (peutPromote(lui, moi)) { promote(lui); dire(`Il fait Promote et passe à l'étape ${ETAPES[lui.stade]}.`); }
        else { const x = intervene(moi); if (moi.pioche.length) moi.main.push(moi.pioche.pop()); dire(`Il fait Intervene : ton Plan ${x} est retiré, tu le reprends en main.`); }
        T.dessiner(); if (lui.stade === 4) { await T.bouton([['Voir la fin', 1]]); return true; }
      } else {
        T.dejaRepondu = !aMoi; let n = 0;                                          // le joueur dont c'est le tour commence (404.3.1), l'autre répond (404.3.2)
        if (aMoi) { await monBoost(T, pm, pl, guide); n = botBoost(lui, pl, total(pm)); } else { n = botBoost(lui, pl, total(pm)); if (n) T.consigne(`Son Contact, ${LIEUX[i]}`, `Il retourne ${n} Scène${s(n)}. À toi de répondre.`); await monBoost(T, pm, pl); }
        T.dessiner(); const x = total(pm), y = total(pl), r = Math.sign(x - y);
        dire(`${n && aMoi ? `Il répond avec ${n} Scène${s(n)}. ` : ''}${x} contre ${y} : ${r > 0 ? 'le tien reste, le sien part. Un Contact gagné ne donne pas d\'action.' : r ? 'le tien part.' : 'égalité, les deux partent.'}`, r > 0 ? 'oui' : '');
        const rangs = plateau.querySelectorAll('.table .rangee:has(> .place)'); heurter(rangs[0].children[i], rangs[1].children[i], r);
        pm.plus = pl.plus = 0; if (r >= 0) lui.cases[i] = null; if (r <= 0) moi.cases[i] = null;
      }
      await T.bouton([['Continuer', 1]]);
    }
    T.couloir = -1; T.dessiner(); return false;
  }

  // ---------- 5. Un tour complet : l'exemple de la page Débuter et de la vidéo (files/debuter.md, tuto-scene.html) ----------
  async function tour() {
    const moi = { stade: 0, plans: [1, 1, 1, 1], cases: [{ cout: 2, insp: 4, p: 0 }, { cout: 2, insp: 3, p: 2 }, null], scenes: [neuve(false), neuve(false), neuve(false)], main: [], pioche: [{ cout: 1, insp: 2, p: 0 }, { cout: 3, insp: 5, p: 4 }] };
    const lui = { stade: 0, plans: [0, 1, 1, 1], cases: [{ cout: 2, insp: 4, p: 3 }, null, null], scenes: [neuve(false), neuve(false), neuve(false)], main: [], pioche: [{ cout: 3, insp: 5, p: 1 }, { cout: 1, insp: 2, p: 3 }] };
    moi.scenes.forEach(x => { x.incl = true; }); const T = table(moi, lui, 0, 4), { dire } = T;
    const ORDRE = [['r', 'Tes cartes sont redressées : tes Scènes peuvent repayer.', () => debutTour(moi)], ['p', 'Tu as pioché un personnage 3/5 : coût 3, Inspiration 5.', () => moi.main.push(moi.pioche.pop())], ['s', 'Une Scène de plus, face visible. Elle pourra donner +1.', () => moi.scenes.push(neuve(true))]];
    T.consigne('1. Starting', 'Ton tour commence. Fais les 3 gestes du début, dans l\'ordre.');
    const reste = [['Piocher 1 carte', 'p'], ['Ajouter 1 Scène', 's'], ['Redresser', 'r']];
    for (const [v, bien, f] of ORDRE) {
      for (;;) { if (await T.bouton(reste) === v) break; dire(v === 'r' ? 'D\'abord redresser : toutes tes cartes inclinées se remettent droites (402.1).' : 'D\'abord piocher : la Scène vient en dernier (402.2 et 402.3).', 'non'); }
      f(); reste.splice(reste.findIndex(x => x[1] === v), 1); T.dessiner(); dire(bien, 'oui');
    }
    await T.bouton([['Passer à la phase Main', 1]]);
    T.consigne('2. Main', 'Pose ton personnage : touche-le, puis touche un emplacement vide.'); dire('Tu as 4 Scènes redressées.'); await principale(T, true);
    await contacts(T, true, true);
    T.consigne('4. End', 'Les 3 couloirs sont résolus. Finis ton tour.'); dire('Les bonus s\'arrêtent. Avec 11 cartes ou plus en main, on en garde 10 (405.2) : ici, rien à défausser.');
    await T.bouton([['Finir le tour', 1]]); fin(5);
  }

  // ---------- 6. La mini-partie ----------
  // Raccourcis annoncés au joueur : départ à l'étape II (4 actions au lieu de 8), personnages et Story sans effet, ni Événement ni Objet, tous les Inspo Boost à +1.
  const PAQUET = [[1, 2, 8], [2, 3, 6], [2, 4, 9], [3, 5, 9], [4, 6, 6], [5, 7, 4]];
  function joueur(visible) {
    const pioche = PAQUET.flatMap(([cout, insp, n]) => Array.from({ length: n }, () => ({ cout, insp, p: Math.floor(Math.random() * PONEYS.length) })));
    do melange(pioche); while (!pioche.slice(-5).some(o => o.cout <= 2));             // toujours une carte à poser au premier tour
    const main = pioche.splice(-5).sort((a, b) => a.cout - b.cout); return { stade: 2, plans: [0, 0, 1, 1], cases: [null, null, null], scenes: [neuve(visible)], main, pioche };
  }
  function botPose(lui, moi) {
    const faits = [];
    for (;;) {
      let mieux = null; for (const o of lui.main) if (o.cout <= libresDe(lui)) lui.cases.forEach((x, i) => { if (x) return; const f = moi.cases[i], v = (f ? o.insp > f.insp ? 8 : o.insp === f.insp ? 3 : -9 : 10) + o.insp / 10; if (v > 0 && (!mieux || v > mieux.v)) mieux = { o, i, v }; });
      if (!mieux) return faits; payer(lui, mieux.o.cout); lui.cases[mieux.i] = mieux.o; lui.main.splice(lui.main.indexOf(mieux.o), 1); faits.push(`un ${mieux.o.cout}/${mieux.o.insp} ${LIEUX[mieux.i]}`); lui.dernier = mieux.o;
    }
  }
  const limiter = j => { let n = 0; while (j.main.length > 10) { j.main.sort((a, b) => a.cout - b.cout).shift(); n++; } return n; };
  async function partie() {
    const moi = joueur(false), lui = joueur(true), T = table(moi, lui, 0, 1), { dire } = T;                         // Scène de départ : cachée pour le premier, visible pour le second (103.4.3)
    const finir = (gagne, x) => fin(6, gagne ? 'Tu as gagné !' : 'Il a gagné cette fois', x);
    T.consigne('Mini-partie', 'Le premier à l\'étape IV gagne. Tu commences.');
    dire('Partie raccourcie : vous partez de l\'étape II, donc 4 actions pour gagner au lieu de 8. Les personnages et les cartes Story n\'ont pas d\'effet, et chaque Scène face visible donne +1.');
    await T.bouton([['Commencer', 1]]);
    for (let t = 1; ; t++) {
      const aMoi = t % 2 === 1, j = aMoi ? moi : lui; debutTour(j);
      if (t > 1) { if (!j.pioche.length) return finir(!aMoi, `${aMoi ? 'Tu devais' : 'Il devait'} piocher avec un deck vide : c'est perdu (104.2).`); j.main.push(j.pioche.pop()); }
      if (j.scenes.length < 15) j.scenes.push(neuve(true));
      if (aMoi) {
        T.consigne(`Tour ${(t + 1) / 2}, à toi`, 'Pose autant de personnages que tu peux en payer, puis passe au Contact.'); dire(t === 1 ? 'Premier tour : on ne pioche pas, et tu as 2 Scènes.' : 'Tu as redressé, pioché 1 carte et ajouté 1 Scène.'); await principale(T);
      } else {
        const faits = botPose(lui, moi); T.consigne(`Tour ${t / 2}, à lui`, faits.length ? `Il pose ${faits.join(' et ')}.` : 'Il ne pose rien.'); dire(faits.length ? `Un « ${lui.dernier.cout}/${lui.dernier.insp} » coûte ${lui.dernier.cout} et a ${lui.dernier.insp} d'Inspiration.` : 'Aucune carte utile à poser.'); T.dessiner(); await T.bouton([['Continuer', 1]]);
      }
      if (t <= 2) { T.consigne('Pas de Contact', 'Aux deux premiers tours de la partie, on saute cette phase (404.1).'); dire(aMoi ? 'C\'est à lui de jouer.' : 'À ton prochain tour, les Contacts commencent.'); T.dessiner(); await T.bouton([['Continuer', 1]]); }
      else if (await contacts(T, aMoi)) return finir(aMoi, aMoi ? `Étape IV au tour ${(t + 1) / 2}. Tu connais assez de règles pour une vraie partie.` : 'Il est arrivé à l\'étape IV. Le plus souvent, c\'est une voie laissée libre : pose quelqu\'un en face de ses personnages, même un petit.');
      const n = limiter(j); if (n && aMoi) { dire(`Plus de 10 cartes en main : ${n === 1 ? 'la moins chère part' : `les ${n} moins chères partent`} en défausse (405.2). Dans une vraie partie, tu choisis.`); T.dessiner(); await T.bouton([['Continuer', 1]]); }
    }
  }

  // ---------- Le menu et la fin ----------
  const JEUX = { 1: ['Pose ton premier poney', () => pose(0), ['Le coût se paie en inclinant autant de Scènes.', 'Un personnage se pose dans un emplacement vide.', 'On peut poser plusieurs personnages dans le même tour.']],
    2: ['Contact !', () => contact(0), ['Face à face, la plus basse Inspiration part.', 'À égalité, les deux partent.', 'Le gagnant garde sa place et ne fait rien d\'autre.', 'Aux deux premiers tours de la partie, il n\'y a pas de Contact (404.1).']],
    3: ['La voie libre', () => voie(0), ['Personne en face de ton personnage : 1 action.', 'Promote fait avancer d\'une étape, sauf si l\'adversaire a un Plan sur cette étape.', 'Chaque carte Story a un effet, qui s\'applique quand tu y arrives. Celui de l\'étape I fait souvent piocher 1 carte.', 'Intervene retire son Plan le plus bas. Certains Plans ont un effet Pre-plan à ce moment-là, les autres reviennent dans sa main.', 'La partie complète demande 8 actions : 4 Plans à retirer et 4 étapes à monter.']],
    4: ['L\'Inspo Boost', () => boost(0), ['En Contact, retourner une Scène face visible donne un bonus.', 'Le joueur dont c\'est le tour décide d\'abord, l\'autre répond.', 'Une Scène face cachée paie encore, mais ne donne plus de bonus.', 'Sur les vraies cartes, beaucoup de Scènes n\'aident qu\'un poney précis : lis-les bien.']],
    5: ['Un tour complet', tour, ['Starting : redresser, piocher 1 carte, ajouter 1 Scène.', 'Main : poser et payer ses cartes.', 'Contact : les 3 couloirs, un par un.', 'Arriver sur une étape applique l\'effet de sa carte Story.', 'End : les bonus s\'arrêtent, et on garde 10 cartes au plus.', 'Il te restait 7 actions avant ce tour, et 5 maintenant.']],
    6: ['Mini-partie', partie, ['Une voie laissée libre fait avancer l\'adversaire.', 'Garder des Scènes face visible, c\'est pouvoir répondre.', 'Une vraie partie ajoute les effets des personnages et des cartes Story, les Événements et les Objets.']] };
  function menu(actif) {
    const fait = memoire();
    zone.querySelector('.jeux-choix').replaceChildren(...Object.entries(JEUX).map(([n, [t]]) => { const b = el('button', { type: 'button', className: 'discret', textContent: `${n}. ${t}${fait[n] ? ' ✓' : ''}`, onclick: () => lancer(+n) }); b.setAttribute('aria-current', +n === actif); return b; }));
  }
  function lancer(n) { fautes = 0; actuel = n; menu(n); JEUX[n][1](); }
  function fin(n, titreFin, mot) {
    if (actuel !== n) return; retenir(n); menu(n); const suivant = JEUX[n + 1], titre = el('h2', { textContent: titreFin || (fautes ? 'Mini-jeu terminé !' : 'Sans une erreur !'), tabIndex: -1 });
    plateau.replaceChildren(el('div', { className: 'fin' }, titre, mot ? el('p', { textContent: mot }) : '', el('p', { textContent: n === 6 ? 'À retenir :' : 'Ce que tu sais maintenant :' }), el('ul', {}, ...JEUX[n][2].map(x => el('li', { textContent: x }))),
      suivant ? '' : el('p', {}, 'La suite : ', el('a', { href: 'starters.html', textContent: 'choisir ton starter' }), ', relire ', el('a', { href: 'debuter.html', textContent: 'la page Débuter' }), ' ou t\'entraîner avec ', el('a', { href: 'defi.html', textContent: 'le défi du jour' }), '.'),
      el('p', { className: 'reglages' }, suivant ? el('button', { type: 'button', textContent: `Jouer au suivant : ${suivant[0]}`, onclick: () => lancer(n + 1) }) : '', el('button', { type: 'button', className: 'discret', textContent: 'Rejouer', onclick: () => lancer(n) }))));
    titre.focus({ preventScroll: true }); plateau.scrollIntoView({ block: 'start' });
  }
  zone.hidden = false;
  (document.fonts ? document.fonts.load(`700 40px ${POLICE}`).catch(() => {}) : Promise.resolve()).then(() => lancer(+Object.keys(JEUX).find(n => !memoire()[n]) || 1));
})();
