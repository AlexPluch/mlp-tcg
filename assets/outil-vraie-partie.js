// Ta première vraie partie : l'écran. Les règles et l'adversaire sont dans moteur-partie.js, testé par tests/moteur-partie.mjs.
(() => {
  let g; const W = 240, H = 130;
  /*DESSINS*/
  /*MOTEUR*/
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
