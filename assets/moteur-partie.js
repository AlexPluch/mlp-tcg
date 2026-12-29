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
