// Défi du Contact : trois couloirs, des Inspo Boost à répartir, un adversaire qui joue parfaitement (minimax exact).
// Copié de assets/ vers docs/ par site.py : modifier la version de assets/.
(() => {
  const zone = document.getElementById('defi'), $ = s => zone.querySelector(s), CLE = 'mlp-defi', NOMS = ['gauche', 'milieu', 'droite'];
  const el = (n, p = {}, ...x) => { const y = Object.assign(document.createElement(n), p); y.append(...x); return y; };
  const s = n => n > 1 ? 's' : '', signe = n => n > 0 ? `+${n}` : `${n}`;
  const duel = (a, b) => a > b ? 3 : a < b ? -3 : 0;          // à égalité, les deux partent : +3 et -3

  // Meilleur score garanti à partir du couloir i, avec m Scènes pour moi et o en face
  function valeur(d, i, m, o) {
    if (i === 3) return m - o;
    let max = -99;
    for (let k = 0; k <= m; k++) max = Math.max(max, reponse(d, i, m, o, k).v);
    return max;
  }
  function reponse(d, i, m, o, k) {                            // la meilleure réponse adverse à k boosts, la moins chère à score égal
    let r = { v: 99, j: 0 };
    for (let j = 0; j <= o; j++) {
      const v = duel(d.moi[i] + k, d.lui[i] + j) + valeur(d, i + 1, m - k, o - j);
      if (v < r.v) r = { v, j };
    }
    return r;
  }
  function suivre(d, politique) {                              // score d'une façon de jouer face à l'adversaire parfait
    let m = d.m, o = d.o, v = 0;
    for (let i = 0; i < 3; i++) {
      const k = politique(i, m, o), { j } = reponse(d, i, m, o, k);
      v += duel(d.moi[i] + k, d.lui[i] + j); m -= k; o -= j;
    }
    return v + m - o;
  }
  const alea = g => () => { g = g + 0x6D2B79F5 | 0; let t = Math.imul(g ^ g >>> 15, 1 | g); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

  function creer(graine) {
    const r = alea(graine), n = (a, b) => a + Math.floor(r() * (b - a + 1));
    let d;
    for (let e = 0; e < 3000; e++) {
      d = { moi: [n(2, 8), n(2, 8), n(2, 8)], lui: [n(2, 8), n(2, 8), n(2, 8)], m: n(3, 5), o: n(1, 4) };
      if (d.moi.some((x, i) => Math.abs(x - d.lui[i]) > 3)) continue;
      const v = valeur(d, 0, d.m, d.o);
      const rien = suivre(d, () => 0), gourmand = suivre(d, (i, m) => { const k = Math.max(0, d.lui[i] - d.moi[i] + 1); return k <= m ? k : 0; });
      if (v > rien && v > gourmand) return { ...d, v };        // les deux réflexes naïfs doivent échouer
    }
    return { ...d, v: valeur(d, 0, d.m, d.o) };
  }

  let d, i, m, o, score, coups, mode;
  const memoire = () => { try { return JSON.parse(localStorage.getItem(CLE)) || {}; } catch { return {}; } };
  const jour = () => { const x = new Date(); return x.getFullYear() * 10000 + (x.getMonth() + 1) * 100 + x.getDate(); };

  function demarrer(nouveau) {
    mode = nouveau; d = creer(mode === 'jour' ? jour() : Math.floor(Math.random() * 1e9));
    i = 0; m = d.m; o = d.o; score = 0; coups = [];
    const serie = memoire().serie || 0;
    $('.date-defi').textContent = mode === 'jour' ? `Défi du ${new Date().toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })}${serie ? `, série de ${serie} défi${s(serie)} parfait${s(serie)}` : ''}` : 'Défi au hasard';
    $('.bilan-defi').replaceChildren(); dessiner();
  }

  function dessiner() {
    $('.couloirs').replaceChildren(...NOMS.map((nom, k) => {
      const c = coups[k], z = el('div', { className: `couloir${k === i ? ' actif' : ''}` });
      const force = (qui, base, plus) => el('div', { className: `force ${qui}` }, el('small', { textContent: qui === 'lui' ? 'En face' : 'Toi' }), el('strong', { textContent: base + (plus || 0) }), el('small', { textContent: plus ? `${base} + ${plus}` : 'Inspiration' }));
      z.append(el('h2', { textContent: `Couloir ${nom}` }), force('lui', d.lui[k], c?.j), force('moi', d.moi[k], c?.k),
        el('p', { textContent: c ? (c.r > 0 ? 'Gagné' : c.r < 0 ? 'Perdu' : 'Égalité : les deux partent') : k === i ? 'À toi' : 'À venir' }));
      return z;
    }));
    const scenes = (titre, n, camp) => el('span', {}, `${titre} : `, el('b', { textContent: n || 'aucune' }), ...Array.from({ length: n }, () => el('i', { className: `jeton ${camp}`, ariaHidden: 'true' })));
    $('.scenes-defi').replaceChildren(scenes('Tes Scènes face visible', m, 'moi'), scenes('En face', o, 'lui'));
    const choix = $('.choix-defi'); choix.replaceChildren();
    if (i < 3) {
      $('.etat-defi').textContent = `Couloir ${NOMS[i]} : combien de Scènes retournes-tu ?`;
      for (let k = 0; k <= m; k++) choix.append(el('button', { type: 'button', textContent: k ? `+${k}` : 'Aucune', onclick: () => jouer(k) }));
    }
  }

  function jouer(k) {
    const best = valeur(d, i, m, o), { v, j } = reponse(d, i, m, o, k), r = duel(d.moi[i] + k, d.lui[i] + j);
    let mieux = 0; while (reponse(d, i, m, o, mieux).v < best) mieux++;
    coups.push({ k, j, r, bon: v === best, mieux, perte: best - v });
    score += r; m -= k; o -= j; i++;
    if (i === 3) { score += m - o; finir(); }
    dessiner();
    if (i === 3) $('.etat-defi').textContent = '';
  }

  function finir() {
    const parfait = score === d.v, z = $('.bilan-defi'), texte = `Défi du Contact, Poney TCG, ${mode === 'jour' ? new Date().toLocaleDateString('fr-FR') : 'au hasard'}\n${coups.map(c => c.bon ? '🟩' : '🟥').join('')} ${signe(score)} (le mieux : ${signe(d.v)})\n${location.origin}${location.pathname}`;
    z.append(el('p', { className: 'bandeau', textContent: parfait ? `Parfait : ${signe(score)}, c'est le meilleur score garanti.` : `Ton score : ${signe(score)}. Le meilleur score garanti était ${signe(d.v)}.` }));
    const l = el('ul');
    coups.forEach((c, k) => l.append(el('li', { textContent: `Couloir ${NOMS[k]} : ${c.k ? `+${c.k}` : 'aucun boost'}. ${c.bon ? 'Bon choix.' : `Il valait mieux ${c.mieux ? `+${c.mieux}` : 'ne rien dépenser'} (${c.perte} point${s(c.perte)} de perdu${s(c.perte)}).`}` })));
    const b = el('button', { type: 'button', textContent: 'Copier mon résultat', onclick: async () => { try { await navigator.clipboard.writeText(texte); b.textContent = 'Copié ✓'; } catch { b.textContent = 'Copie refusée par le navigateur'; } } });
    z.append(l, el('p', {}, b, ' ', el('button', { type: 'button', className: 'discret', textContent: 'Rejouer ce défi', onclick: () => { i = 0; m = d.m; o = d.o; score = 0; coups = []; z.replaceChildren(); dessiner(); } })));
    if (mode === 'jour') {
      const x = memoire();
      if (x.jour !== jour()) {                                 // seul le premier essai du jour compte pour la série
        const hier = new Date(); hier.setDate(hier.getDate() - 1);
        const suite = x.jour === hier.getFullYear() * 10000 + (hier.getMonth() + 1) * 100 + hier.getDate();
        try { localStorage.setItem(CLE, JSON.stringify({ jour: jour(), serie: parfait ? (suite ? x.serie || 0 : 0) + 1 : 0 })); } catch { /* navigation privée */ }
      }
    }
  }
  zone.addEventListener('click', ev => { const a = ev.target.closest('[data-d]')?.dataset.d; if (a) demarrer(a); });
  zone.hidden = false; demarrer('jour');
})();
