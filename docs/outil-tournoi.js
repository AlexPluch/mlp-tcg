// Organisateur de tournoi : rondes suisses, chrono, classement, top 4 ou 8. Données dans localStorage uniquement.
// Copié de assets/ vers docs/ par site.py : modifier la version de assets/.
(() => {
  const zone = document.getElementById('tournoi'), CLE = 'mlp-tournoi', $ = s => zone.querySelector(s);
  const vide = () => ({ joueurs: [], rondes: [], finale: null, minutes: 30, fin: 0, suivant: 1 });
  let t = vide();
  try { t = { ...vide(), ...JSON.parse(localStorage.getItem(CLE)) }; } catch { /* stockage vide ou refusé */ }
  const garder = () => { try { localStorage.setItem(CLE, JSON.stringify(t)); } catch { /* navigation privée */ } };
  const el = (nom, props = {}, ...enfants) => { const n = Object.assign(document.createElement(nom), props); n.append(...enfants); return n; };
  const joueur = id => t.joueurs.find(j => j.id === id);
  const finie = r => r.every(m => m.r);
  const conseil = n => Math.max(1, n <= 8 ? 3 : Math.ceil(Math.log2(n)));

  function bilan() {
    const b = new Map(t.joueurs.map(j => [j.id, { j, pts: 0, v: 0, n: 0, d: 0, jouees: 0, adv: [], exempt: false }]));
    for (const m of t.rondes.flat()) {
      const a = b.get(m.a), c = b.get(m.b);
      if (!c) { a.pts += 3; a.v++; a.jouees++; a.exempt = true; continue; }
      a.adv.push(m.b); c.adv.push(m.a);
      if (!m.r) continue;
      a.jouees++; c.jouees++;
      if (m.r === 'n') { a.pts++; c.pts++; a.n++; c.n++; } else {
        const [g, p] = m.r === 'a' ? [a, c] : [c, a];
        g.pts += 3; g.v++; p.d++;
      }
    }
    const moyenne = (ids, f) => ids.length ? ids.reduce((s, i) => s + f(b.get(i)), 0) / ids.length : 0;
    for (const x of b.values()) x.part = Math.max(1 / 3, x.jouees ? x.pts / (3 * x.jouees) : 0);
    for (const x of b.values()) x.force = moyenne(x.adv, y => y.part);
    for (const x of b.values()) x.force2 = moyenne(x.adv, y => y.force);
    return [...b.values()].sort((x, y) => y.pts - x.pts || y.force - x.force || y.force2 - x.force2 || x.j.id - y.j.id);
  }

  function apparier() {
    const rang = bilan().filter(x => !x.j.abandon), tables = [];
    if (!t.rondes.length) for (let k = rang.length - 1; k > 0; k--) { const i = Math.floor(Math.random() * (k + 1)); [rang[k], rang[i]] = [rang[i], rang[k]]; }
    if (rang.length % 2) {
      let i = rang.findLastIndex(x => !x.exempt);
      if (i < 0) i = rang.length - 1;
      tables.push({ a: rang.splice(i, 1)[0].j.id, b: null, r: 'a' });
    }
    let essais = 0;
    const chercher = reste => {                    // le premier contre le plus proche possible, en revenant en arrière si on se bloque
      if (!reste.length) return [];
      const [a, ...autres] = reste;
      for (const c of autres) {
        if (a.adv.includes(c.j.id)) continue;
        if (++essais > 20000) return null;
        const suite = chercher(autres.filter(x => x !== c));
        if (suite) return [{ a: a.j.id, b: c.j.id, r: null }, ...suite];
      }
      return null;
    };
    let paires = chercher(rang);
    const revanche = !paires;
    if (!paires) { paires = []; for (let i = 0; i < rang.length; i += 2) paires.push({ a: rang[i].j.id, b: rang[i + 1].j.id, r: null }); }
    return { tables: [...paires, ...tables], revanche };
  }

  function match(m, numero, actif) {
    const nom = id => joueur(id).nom, ligne = el('div', { className: 'match' });
    if (m.b === null) { ligne.append(el('span', { textContent: `${nom(m.a)} : exempt, victoire` })); return ligne; }
    const bouton = (r, texte) => {
      const b = el('button', { type: 'button', textContent: texte, disabled: !actif });
      b.setAttribute('aria-pressed', m.r === r);
      b.onclick = () => { m.r = m.r === r ? null : r; tout(); };
      return b;
    };
    ligne.append(el('span', { className: 'num-table', textContent: numero }), bouton('a', nom(m.a)), ...(numero.startsWith('Table') ? [bouton('n', 'nul')] : [el('span', { textContent: 'contre' })]), bouton('b', nom(m.b)));
    return ligne;
  }

  function dessinerFinale() {
    const z = $('.finale'); z.replaceChildren();
    if (!t.finale) return;
    t.finale.forEach((tour, i) => {
      const nom = { 4: 'Quarts de finale', 2: 'Demi-finales', 1: 'Finale' }[tour.length], dernier = i === t.finale.length - 1;
      z.append(el('h3', { textContent: nom }), ...tour.map((m, k) => match(m, tour.length > 1 ? `Match ${k + 1}` : 'Finale', dernier)));
    });
    const dernier = t.finale.at(-1);
    if (!finie(dernier)) return;
    const gagnants = dernier.map(m => m.r === 'a' ? m.a : m.b);
    if (gagnants.length === 1) z.append(el('p', { className: 'bandeau', textContent: `🏆 Victoire de ${joueur(gagnants[0]).nom} !` }));
    else z.append(el('button', { type: 'button', textContent: gagnants.length === 2 ? 'Lancer la finale' : 'Lancer les demi-finales', onclick: () => {
      const s = []; for (let k = 0; k < gagnants.length; k += 2) s.push({ a: gagnants[k], b: gagnants[k + 1], r: null });
      t.finale.push(s); tout();
    } }));
  }

  function tout() {
    garder();
    const actifs = t.joueurs.filter(j => !j.abandon).length, ronde = t.rondes.at(-1), rang = bilan();
    $('.nb').textContent = `(${t.joueurs.length})`;
    $('.joueurs').replaceChildren(...t.joueurs.map(j => {
      const b = el('button', { type: 'button', className: 'discret', textContent: t.rondes.length ? (j.abandon ? 'Revenir' : 'Abandon') : 'Retirer', disabled: !!t.finale });
      b.setAttribute('aria-label', `${b.textContent} : ${j.nom}`);
      b.onclick = () => { if (t.rondes.length) j.abandon = !j.abandon; else t.joueurs = t.joueurs.filter(x => x !== j); tout(); };
      return el('li', {}, el('span', { textContent: j.nom + (j.deck ? ` (${j.deck})` : '') + (j.abandon ? ', a abandonné' : '') }), b);
    }));
    const pret = actifs >= 2 && (!ronde || finie(ronde)) && !t.finale;
    $('[data-t=ronde]').textContent = `Lancer la ronde ${t.rondes.length + 1}`;
    $('[data-t=ronde]').disabled = !pret;
    $('[data-t=annuler]').disabled = !ronde || !!t.finale;
    $('[data-t=top4]').disabled = !ronde || !pret || actifs < 4;
    $('[data-t=top8]').disabled = !ronde || !pret || actifs < 8;
    $('[data-t=copier]').disabled = !ronde;
    $('.etat').textContent = actifs < 2 ? 'Ajoute au moins 2 joueurs.' : !ronde ? `${actifs} joueurs : ${conseil(actifs)} rondes conseillées.`
      : finie(ronde) ? `Ronde ${t.rondes.length} terminée, sur ${conseil(actifs)} conseillées.` : `Ronde ${t.rondes.length} : touche le nom du gagnant de chaque table.`;
    $('.tables').replaceChildren(...(ronde || []).map((m, i) => match(m, `Table ${i + 1}`, !t.finale)));
    const table = el('table'), pc = x => `${Math.round(100 * x)} %`;
    table.innerHTML = '<thead><tr><th>Rang</th><th>Joueur</th><th>Points</th><th>V-N-D</th><th>Force adv.</th></tr></thead>';
    const corps = el('tbody');
    rang.forEach((x, i) => corps.append(el('tr', {}, ...[i + 1, x.j.nom, x.pts, `${x.v}-${x.n}-${x.d}`, x.adv.length ? pc(x.force) : '–'].map(v => el('td', { textContent: v })))));
    table.append(corps);
    $('.classement').replaceChildren(rang.length ? table : 'Le classement apparaîtra ici.');
    dessinerFinale();
  }

  function chrono() {
    const z = $('.chrono'), b = $('[data-t=chrono]');
    if (!t.fin) { z.textContent = ''; b.textContent = 'Démarrer le chrono'; return; }
    const s = Math.round((t.fin - Date.now()) / 1000), a = Math.abs(s);
    z.textContent = `${s < 0 ? 'Temps écoulé depuis ' : ''}${Math.floor(a / 60)}:${String(a % 60).padStart(2, '0')}`;
    z.classList.toggle('fini', s < 0);
    b.textContent = 'Arrêter le chrono';
  }

  function top(n) {
    const q = bilan().filter(x => !x.j.abandon).slice(0, n).map(x => x.j.id);
    const ordre = n === 8 ? [[0, 7], [3, 4], [1, 6], [2, 5]] : [[0, 3], [1, 2]];
    t.finale = [ordre.map(([a, b]) => ({ a: q[a], b: q[b], r: null }))]; tout();
  }

  const actions = {
    ronde() { const { tables, revanche } = apparier(); t.rondes.push(tables); t.fin = 0; tout(); chrono(); if (revanche) $('.etat').textContent += ' Impossible d\'éviter une revanche cette fois.'; },
    annuler() { if (confirm('Annuler la dernière ronde et ses résultats ?')) { t.rondes.pop(); tout(); } },
    chrono() { t.fin = t.fin ? 0 : Date.now() + t.minutes * 60000; garder(); chrono(); },
    top4: () => top(4), top8: () => top(8),
    async copier() {
      const texte = bilan().map((x, i) => `${i + 1}. ${x.j.nom}${x.j.deck ? ` (${x.j.deck})` : ''} : ${x.pts} pts, ${x.v}-${x.n}-${x.d}`).join('\n');
      try { await navigator.clipboard.writeText(texte); $('.etat').textContent = 'Classement copié.'; } catch { $('.etat').textContent = 'Copie refusée par le navigateur.'; }
    },
    zero() { if (confirm('Effacer les joueurs, les rondes et le classement ?')) { t = vide(); tout(); chrono(); } },
  };
  zone.addEventListener('click', ev => { const a = ev.target.closest('[data-t]')?.dataset.t; if (a) actions[a](); });
  $('.ajout').addEventListener('submit', ev => {
    ev.preventDefault();
    const f = ev.target, nom = f.nom.value.trim();
    if (!nom || t.finale) return;
    if (t.joueurs.some(j => j.nom.toLowerCase() === nom.toLowerCase())) { $('.etat').textContent = `${nom} est déjà inscrit : ajoute une initiale.`; return; }
    t.joueurs.push({ id: t.suivant++, nom, deck: f.deck.value, abandon: false }); f.reset(); f.nom.focus(); tout();
  });
  $('[name=minutes]').value = t.minutes;
  $('[name=minutes]').addEventListener('change', ev => { t.minutes = Math.min(90, Math.max(5, Number(ev.target.value) || 30)); ev.target.value = t.minutes; garder(); });
  setInterval(chrono, 500);
  zone.hidden = false; tout(); chrono();
})();
