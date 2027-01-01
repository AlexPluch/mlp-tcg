// Pioche, la licorne qui présente les vidéos. Dessin original, même palette et même trait que le logo (logo.py).
// À charger après dessins.js (W, H et g définis par la page). mascotte(x, y, e, options) : (x, y) = centre de la tête, e = échelle ; environ 760 de haut en entier.
// options : pose (salut, presente, pense, victoire, repos), humeur (content, surpris, malin, doute, fier), bouche (0 à 1, pour parler), clin (0 à 1, yeux fermés), t (secondes, pour le mouvement), buste (coupe sous la cape), carte (couleur)
// Ce qui la rend reconnaissable, à garder partout : la grande mèche turquoise en virgule, la carte glissée derrière l'oreille, la cape violette à étoile, le contour blanc d'autocollant.
const mascotte = (() => {
  const TRAIT = '#3b1a63', ROBE = '#ffe0c4', OMBRE = '#f6c9a6', TURQ = '#35b8ad', CLAIR = '#8be0d6', CORAIL = '#ff7f73', JAUNE = '#ffd66e', OR = '#ffd23f', CAPE = '#9a5cf0', DOUBLURE = '#7438c9', MUSEAU = '#fff1e0';
  const P = (d, plein, ep = 13, trait = TRAIT) => { const p = new Path2D(d); if (plein) { g.fillStyle = plein; g.fill(p); } if (ep) { g.strokeStyle = trait; g.lineWidth = ep; g.stroke(p); } };
  const ov = (x, y, a, b, c, r = 0) => { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, a, b, r, 0, TAU); g.fill(); };

  function petiteCarte(x, y, e, r, c) { place(x, y, e, r, () => { g.fillStyle = '#fff'; g.strokeStyle = TRAIT; g.lineWidth = 12 / e; g.beginPath(); g.roundRect(-50, -70, 100, 140, 15); g.fill(); g.stroke(); boite(-37, -57, 74, 114, 8, c); etoile(0, 0, 23, '#fff6d8'); }); }
  function patte(x0, y0, x1, y1, x2, y2) {                          // épaule, coude, sabot
    const voie = new Path2D(`M${x0} ${y0}Q${x1} ${y1} ${x2} ${y2}`), a = Math.atan2(y2 - y1, x2 - x1);
    g.strokeStyle = TRAIT; g.lineWidth = 76; g.stroke(voie); g.strokeStyle = ROBE; g.lineWidth = 52; g.stroke(voie);
    place(x2, y2, 1, a, () => { g.beginPath(); g.roundRect(-8, -36, 46, 72, [8, 26, 26, 8]); g.fillStyle = OR; g.fill(); g.lineWidth = 12; g.strokeStyle = TRAIT; g.stroke(); });
  }
  const POSES = {                                                   // patte gauche de l'image, puis droite
    repos: () => [[-62, 220, -92, 290, -62, 338], [62, 220, 92, 290, 62, 338]],
    salut: t => [[-62, 220, -92, 290, -62, 338], [70, 225, 190, 250, 222 + 14 * Math.sin(t * 9), 122]],
    presente: t => [[-62, 220, -92, 290, -62, 338], [70, 225, 170, 285, 226, 208 + 5 * Math.sin(t * 3)]],
    pense: () => [[-62, 220, -120, 300, -6, 300], [70, 235, 170, 290, 92, 158]],
    victoire: t => [[-70, 225, -190, 240, -214, 112 + 8 * Math.sin(t * 8)], [70, 225, 190, 240, 214, 112 - 8 * Math.sin(t * 8)]],
  };

  function corps(o) {
    const s = Math.sin(o.t * 2.4) * 7;
    // queue (pas en buste : on n'en verrait qu'un bout)
    if (!o.buste) {
    P(`M70 330C170 380 250 340 250 262C250 214 300 200 322 232C352 290 322 400 216 424C150 436 90 410 60 380Z`, CORAIL);
    P(`M86 352C190 392 274 346 280 268C282 248 296 240 306 250C324 300 296 384 208 406C156 414 110 396 86 352Z`, JAUNE, 0); }
    // cape, derrière
    P(`M-90 130C-150 230 ${-178 + s} 340 ${-196 + s} 408Q-90 440 0 430Q90 440 ${176 + s} 408C160 330 150 230 90 130Z`, DOUBLURE);
    // corps assis
    P('M-70 100C-112 220 -124 330 -112 384Q-104 424 -60 426H60Q104 424 112 384C124 330 112 220 70 100Z', ROBE);
    for (const d of [-1, 1]) { g.save(); g.scale(d, 1); P('M118 372C118 330 52 334 44 380C38 412 50 432 80 432H104Q140 430 134 400Q130 382 118 372Z', ROBE); P('M50 398Q44 432 80 432H104Q140 430 134 400Q92 414 50 398Z', OR, 11); g.restore(); }
  }
  function col() {                                                  // cape nouée devant, étoile
    P('M-104 118Q0 190 104 118C128 140 140 176 142 206Q0 292 -142 206C-140 176 -128 140 -104 118Z', CAPE); g.save(); g.translate(0, 226); etoile(0, 0, 40, TRAIT); etoile(0, 0, 25, OR); g.restore();
  }

  function yeux(o) {
    const h = o.humeur, ferme = o.clin > .5;
    for (const d of [-1, 1]) {
      const x = 24 + d * 76, y = 6;
      if (ferme || h === 'fier' || h === 'malin' && d === 1) { P(`M${x - 27} ${y + 8}Q${x} ${y - 26} ${x + 27} ${y + 8}`, null, 13); continue; }
      const g2 = h === 'surpris' ? 1.16 : 1; ov(x, y, 24 * g2, 37 * g2, TRAIT); ov(x, y + 17, 14, 13, '#7d4fc0'); etoile(x + 7, y - 13, 10 * g2, '#fff', 0, 4, .42); ov(x - 8, y + 12, 5, 5, '#fff');
    }
    g.lineCap = 'round';                                            // sourcils : l'essentiel de l'humeur
    const b = { content: [0, 0, 0, 0], surpris: [-14, -14, -14, -14], malin: [4, 10, -14, -6], doute: [-16, -8, 8, -2], fier: [-4, -4, -4, -4] }[h];
    P(`M-76 ${-50 + b[0]}Q-54 ${-64 + (b[0] + b[1]) / 2} -32 ${-52 + b[1]}`, null, 10); P(`M76 ${-50 + b[2]}Q98 ${-62 + (b[2] + b[3]) / 2} 120 ${-48 + b[3]}`, null, 10);
  }
  function museau(o) {
    g.globalAlpha *= .75; ov(-76, 52, 25, 15, '#ff8fa3'); ov(122, 50, 25, 15, '#ff8fa3'); g.globalAlpha /= .75;
    ov(27, 86, 74, 47, MUSEAU);
    ov(2, 64, 6, 8, TRAIT, .25); ov(52, 64, 6, 8, TRAIT, -.25);
    const h = o.humeur, b = h === 'surpris' ? Math.max(.55, o.bouche) : o.bouche;
    if (h === 'doute' && b < .1) return P('M2 98Q16 88 28 96T56 92', null, 10);
    if (b > .08) { const r = h === 'surpris' ? 20 : 31, y = 86; const p = new Path2D(`M${27 - r} ${y}Q27 ${y + 9} ${27 + r} ${y}Q${27 + r * .9} ${y + 18 + 40 * b} 27 ${y + 18 + 40 * b}Q${27 - r * .9} ${y + 18 + 40 * b} ${27 - r} ${y}Z`); g.fillStyle = '#8c2450'; g.fill(p); g.save(); g.clip(p); ov(27, y + 30 + 34 * b, 20, 18, '#ff8fa3'); g.restore(); g.strokeStyle = TRAIT; g.lineWidth = 10; g.stroke(p); return; }
    if (h === 'malin') return P('M2 92Q34 114 60 84', null, 10);
    P('M-4 88Q27 118 58 88', null, 10);
  }
  function tete(o) {
    const s = Math.sin(o.t * 2.4 + 1) * 6;
    // crinière, derrière : trois bandes, comme sur le logo
    P(`M-20 -150C-150 -176 -226 -70 -200 50C-186 120 ${-214 + s} 168 ${-250 + s} 206C-170 236 -84 206 -60 120Z`, CORAIL);
    P(`M-40 -130C-140 -140 -186 -50 -168 50C-158 116 ${-172 + s} 160 ${-196 + s} 190C-140 196 -92 170 -70 110Z`, JAUNE, 0);
    // carte derrière l'oreille, puis oreilles
    petiteCarte(204, -166, 1.12, .44, o.carte);
    P('M88 -96C92 -150 122 -190 156 -202C172 -160 168 -108 140 -66Z', ROBE); P('M112 -104C116 -136 130 -158 146 -168C152 -140 148 -112 134 -90Z', '#ff9aa8', 0);
    P('M-128 -62C-160 -112 -158 -164 -138 -200C-98 -182 -70 -146 -64 -104Z', ROBE); P('M-116 -92C-132 -122 -132 -148 -124 -168C-102 -152 -88 -130 -84 -108Z', '#ff9aa8', 0);
    // tête
    P('M0 -128C110 -136 174 -74 168 4C164 52 138 74 122 96C104 126 72 142 27 142C-20 142 -56 126 -78 98C-106 76 -138 56 -144 4C-148 -74 -84 -124 0 -128Z', ROBE);
    yeux(o); museau(o);
    // corne
    P('M-6 -116L62 -312L84 -112Q40 -92 -6 -116Z', OR); P('M10 -160Q44 -146 78 -162M27 -210Q48 -200 72 -212M43 -256Q54 -250 66 -257', null, 10, '#e08a1e');
    // la grande mèche en virgule : part de la corne, couvre le front, remonte en boucle
    P(`M54 -112C6 -168 -110 -158 -152 -78C-184 -14 -170 54 ${-204 + s * .6} 92C-136 104 -98 60 -94 10C-90 -32 -40 -44 4 -56C34 -66 58 -84 54 -112Z`, TURQ);
    P(`M10 -122C-50 -134 -108 -104 -126 -52C-138 -14 -134 24 ${-148 + s * .4} 56`, null, 11, CLAIR);
    P('M48 -116C92 -138 136 -120 138 -88C130 -84 118 -86 110 -92C92 -98 70 -100 48 -116Z', TURQ, 12);
  }

  function dessin(o) {
    g.lineJoin = g.lineCap = 'round';
    const p = POSES[o.pose](o.t), pench = { salut: .05, presente: .04, pense: -.07, victoire: 0, repos: 0 }[o.pose] + .015 * Math.sin(o.t * 2.4);
    if (o.buste) { g.save(); g.beginPath(); g.rect(-600, -600, 1200, 600 + 300); g.clip(); }
    corps(o);
    const devant = o.pose === 'pense';
    if (!devant) { patte(...p[0]); if (o.pose === 'presente') petiteCarte(262, 130 + 5 * Math.sin(o.t * 3), 1.35, .14, o.carte); patte(...p[1]); }
    else patte(...p[0]);
    col();
    g.save(); g.translate(0, 150); g.rotate(pench); g.translate(0, -150); tete(o); g.restore();
    if (devant) patte(...p[1]);
    if (o.buste) g.restore();
  }

  // contour d'autocollant : la silhouette en blanc, répétée en couronne derrière le dessin
  const tampon = document.createElement('canvas');
  return (x, y, e, options = {}) => {
    const o = { pose: 'repos', humeur: 'content', bouche: 0, clin: 0, t: 0, buste: false, carte: '#ff8fc0', contour: 15, ...options }, vrai = g, m = 440;
    const l = Math.ceil(2 * m * e), h = Math.ceil((400 + 480) * e); tampon.width = l; tampon.height = h;
    const c = tampon.getContext('2d'); g = c; c.scale(e, e); c.translate(m, 400); dessin(o); g = vrai;
    if (o.contour) {
      const b = mascotte.blanc ??= document.createElement('canvas'); b.width = l; b.height = h; const q = b.getContext('2d'); q.drawImage(tampon, 0, 0); q.globalCompositeOperation = 'source-in'; q.fillStyle = '#fff'; q.fillRect(0, 0, l, h);
      for (let i = 0; i < 28; i++) g.drawImage(b, x - m * e + o.contour * e * Math.cos(i * TAU / 28), y - 400 * e + o.contour * e * Math.sin(i * TAU / 28));
    }
    g.drawImage(tampon, x - m * e, y - 400 * e);
  };
})();
