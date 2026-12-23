// Analyseur de deck : légalité, courbe, chances exactes, comparaison, feuille de deck. Cartes connues dans la balise #donnees.
// Copié de assets/ vers docs/ par site.py : modifier la version de assets/.
(() => {
  const zone = document.getElementById('analyse'), $ = s => zone.querySelector(s), { cartes, decks } = JSON.parse(document.getElementById('donnees').textContent);
  const el = (n, p = {}, ...x) => { const y = Object.assign(document.createElement(n), p); y.append(...x); return y; };
  const s = n => n > 1 ? 's' : '', pc = x => x > 0 && x < .005 ? 'moins de 1 %' : `${Math.round(100 * x)} %`, vir = x => x.toFixed(1).replace('.', ',');
  const NUM = /(?:SD|BP)\d{2}[A-F]?-[A-Z]{1,3}\d{2,3}|PR-?\d{2,3}/i;
  const comb = (n, k) => { if (k < 0 || k > n) return 0; let r = 1; for (let i = 1; i <= k; i++) r = r * (n - k + i) / i; return r; };
  const auMoinsUne = (total, copies, vues) => 1 - comb(total - copies, vues) / comb(total, vues);

  function lire(texte) {
    const deck = new Map(), ignorees = [];
    for (const brute of texte.split('\n')) {
      const l = brute.replace(/※/g, '').trim(), m = l.match(NUM);
      if (!l) continue;
      if (/^story\b/i.test(l)) {                               // « Story : nom (SD01A-C06 à SD01A-C09) »
        const b = l.match(new RegExp(NUM.source, 'gi'));
        if (b?.length === 2) {
          const [p, de] = [b[0].replace(/\d+$/, ''), Number(b[0].match(/\d+$/)[0])], a = Number(b[1].match(/\d+$/)[0]);
          if (a >= de && a - de < 8) for (let k = de; k <= a; k++) deck.set((p + String(k).padStart(2, '0')).toUpperCase(), 1);
          continue;
        }
      }
      if (!m) { if (/\d/.test(l) && !/^\D+\(\d+\)$|cartes|chapitre|\(v[\d.]+\)/i.test(l)) ignorees.push(l); continue; }
      const num = m[0].toUpperCase().replace('PR-', 'PR'), reste = l.replace(m[0], ' ');
      const q = reste.match(/(\d+)\s*[x×*]/i) || reste.match(/[x×*]\s*(\d+)/i) || reste.match(/(?:^|\s)(\d{1,2})(?:\s|$)/);
      deck.set(num, (deck.get(num) || 0) + (q ? Number(q[1]) : 1));
    }
    return { deck, ignorees };
  }

  // Type : p personnage, e événement, o objet, s scène, h histoire, m main character. Sans fiche, le code ER est une Scène et RR un Main Character.
  const fiche = num => cartes[num] || { n: num, t: /-ER/.test(num) ? 's' : /-RR/.test(num) ? 'm' : '?', c: null, i: null, x: '' };

  function jouable(lot, total) {
    const nb = f => lot.reduce((a, [q, c]) => a + (c.t === 'p' && f(c.c) ? q : 0), 0), p = nb(c => c <= 2), m = nb(c => c === 3), r = total - p - m;
    const rates = (p, m, r) => { const l = []; for (let a = 0; a < 6; a++) for (let b = 0; a + b < 6; b++) if (!a || a + b < 2) l.push([a, b, comb(p, a) * comb(m, b) * comb(r, 5 - a - b)]); return l; };
    const t1 = comb(total, 5), t2 = comb(total - 5, 5);
    let un = 0, deux = 0;
    for (const [a, b, n] of rates(p, m, r)) if (n) { un += n / t1; deux += n / t1 * rates(p - a, m - b, r - (5 - a - b)).reduce((x, y) => x + y[2], 0) / t2; }
    return [1 - un, 1 - deux];
  }

  function tableau(tetes, lignes) {
    const t = el('table', {}, el('thead', {}, el('tr', {}, ...tetes.map(x => el('th', { textContent: x })))), el('tbody', {}, ...lignes.map(l => el('tr', {}, ...l.map(x => el('td', {}, x))))));
    return el('div', { className: 'tableau' }, t);
  }

  let parNumero;
  const visuel = num => (parNumero ??= window.VISUELS && new Map(Object.entries(window.VISUELS.cartes).map(([id, c]) => [c[2].replace('※', ''), [id, c]])))?.get(num) || [];
  const lienCarte = num => { const [id] = visuel(num), t = `${fiche(num).n} (${num})`; return id ? el('a', { className: 'lien-carte', href: `https://ponyrec.net/cards/${id}`, textContent: t }) : t; };

  function analyser() {
    const { deck, ignorees } = lire($('textarea').value), z = $('.resultat'); z.replaceChildren();
    if (!deck.size) { $('.etat-analyse').textContent = 'Aucun numéro de carte trouvé. Il faut des numéros comme BP01-U01.'; return; }
    const tous = [...deck].map(([num, q]) => [q, fiche(num), num]), de = t => tous.filter(x => t.includes(x[1].t)), somme = l => l.reduce((a, x) => a + x[0], 0);
    const main = de('peo?'), total = somme(main), scenes = somme(de('s')), mc = somme(de('m')), histoire = somme(de('h'));
    $('.etat-analyse').textContent = ignorees.length ? `Ligne${s(ignorees.length)} sans numéro, non comptée${s(ignorees.length)} : ${ignorees.slice(0, 3).join(' / ')}` : '';

    const regle = (ok, texte) => el('li', { textContent: `${ok === null ? 'ℹ️' : ok ? '✅' : '❌'} ${texte}` });
    const trop = tous.filter(x => x[0] > 4 && x[1].t !== 's'), inconnues = tous.filter(x => !cartes[x[2]]);
    const optionnel = (n, but, nom) => regle(n ? n === but : null, n ? `${nom} : ${n} sur ${but}` : `${nom} : pas dans la liste collée`);
    z.append(el('div', { className: 'ecran' }, el('h2', { textContent: 'Le deck est-il légal ?' }), el('ul', { className: 'verdict' },
      regle(total === 50, `Main Deck : ${total} carte${s(total)} sur 50`),
      regle(!trop.length, trop.length ? `Plus de 4 exemplaires : ${trop.map(x => `${x[1].n} ${x[2]}`).join(', ')}` : '4 exemplaires au plus par numéro'),
      optionnel(scenes, 15, 'Scene Deck'), optionnel(histoire, 4, 'Cartes Story'), optionnel(mc, 1, 'Main Character'),
      ...(inconnues.length ? [regle(null, `Pas dans la base du site : ${inconnues.map(x => x[2]).join(', ')}`)] : []))));
    if (total < 10) return;

    const persos = de('p').filter(x => x[1].c !== null), couts = de('peo').filter(x => x[1].c !== null), maxi = Math.max(...couts.map(x => x[1].c), 7), parCout = [];
    for (let c = 0; c <= maxi; c++) { const n = somme(couts.filter(x => x[1].c === c)); if (c || n) parCout.push([c, n, somme(persos.filter(x => x[1].c === c))]); }
    const haut = Math.max(...parCout.map(x => x[1]), 1), courbe = el('figure', { className: 'barres' }, el('figcaption', { textContent: 'Cartes par coût' }));
    for (const [c, n, p] of parCout) {
      const barre = el('i'); barre.style.width = `${100 * n / haut}%`;
      courbe.append(el('div', { className: 'barre', title: `Coût ${c} : ${n} cartes, dont ${p} personnages` }, el('span', { textContent: `Coût ${c}` }), el('span', {}, barre), el('span', { textContent: n ? `${n} (${p} perso.)` : '0' })));
    }
    const moy = k => somme(persos) ? vir(persos.reduce((a, x) => a + x[0] * x[1][k], 0) / somme(persos)) : '–', [un, deux] = jouable(main, total);
    const preplan = somme(main.filter(x => /pre-plan/i.test(x[1].x)));
    z.append(el('div', { className: 'ecran' }, el('h2', { textContent: 'Le profil' }), courbe,
      tableau(['Personnages', 'Événements', 'Objets', 'Coût moyen', 'Inspiration moyenne'], [[somme(de('p')), somme(de('e')), somme(de('o')), moy('c'), moy('i')]]),
      el('h2', { textContent: 'Les chances' }),
      tableau(['Question', 'Chances'], [['Main de départ jouable, sans mulligan', pc(un)], ['Main de départ jouable, avec le mulligan', pc(deux)],
        [`Au moins une carte Pre-plan dans tes 4 Plans (${preplan} dans le deck)`, preplan ? pc(auMoinsUne(total, preplan, 4)) : '0 %']])));

    const choix = el('select', {}, ...main.map(x => el('option', { value: x[2], textContent: `${x[1].n} ${x[2]} (×${x[0]})` }))), sortie = el('div');
    const chances = () => {
      const q = deck.get(choix.value);
      sortie.replaceChildren(tableau(['', 'Main de départ', 'Tour 1', 'Tour 2', 'Tour 3', 'Tour 4', 'Tour 5'], ['premier', 'second'].map((j, k) => [`En jouant ${j}`, pc(auMoinsUne(total, q, 5)), ...[1, 2, 3, 4, 5].map(t => pc(auMoinsUne(total, q, 5 + t - 1 + k)))])),
        el('p', { textContent: `Au moins un exemplaire dans tes Plans : ${pc(auMoinsUne(total, q, 4))}. Tous les exemplaires dans tes Plans : ${pc(comb(total - q, 4 - q) / comb(total, 4))}.` }));
    };
    choix.onchange = chances; chances();
    z.append(el('div', { className: 'ecran' }, el('h3', { textContent: 'Avoir cette carte à temps' }), el('p', { className: 'reglages' }, el('label', {}, 'Carte : ', choix)), sortie, el('p', { textContent: 'Sans mulligan ni effet de pioche : avec eux, c\'est mieux.' })));

    // Le deck en images : visuels.js donne l'adresse des visuels chez PonyRec
    const images = el('div', { className: 'ecran' });
    z.append(images);
    window.chargerVisuels?.().then(v => {
      if (!v) return;
      const carte = ([q, f, num]) => {
        const [id, c] = visuel(num), lien = id && el('a', { href: `https://ponyrec.net/cards/${id}`, title: 'Agrandir la carte' }, el('img', { loading: 'lazy', decoding: 'async', alt: `${f.n} ${num}`, src: v.base + c[0] }));
        return el('div', { className: 'carte' }, el('div', { className: 'visuel' }, lien || el('div', { className: 'sans-visuel' }, el('small', { textContent: 'pas de visuel' })), el('span', { className: 'qte', textContent: `×${q}` })),
          el('div', { className: 'nom', textContent: f.n }), el('div', { className: 'num', textContent: num }), el('div', { className: 'effet', textContent: c ? c[3] : f.x }));
      };
      images.append(el('h2', { textContent: 'Ton deck en images' }), el('div', { className: 'grille deck' }, ...[...de('m'), ...de('s'), ...main].map(carte)),
        ...(histoire ? [el('div', { className: 'grille paysage' }, ...de('h').map(carte))] : []));
    });

    const ref = el('select', {}, ...Object.entries(decks).map(([k, d]) => el('option', { value: k, textContent: d.nom }))), ecart = el('div');
    const proche = Object.entries(decks).map(([k, d]) => [k, Object.entries(d.liste).reduce((a, [n, q]) => a + ('peo'.includes(fiche(n).t) ? Math.min(q, deck.get(n) || 0) : 0), 0)]).sort((a, b) => b[1] - a[1]);
    const autres = proche.filter(x => x[1] < total); ref.value = (autres[0] || proche[0])[0];
    const comparer = () => {
      const d = decks[ref.value].liste, plus = [], moins = []; let commun = 0;
      for (const n of new Set([...Object.keys(d), ...deck.keys()])) {
        if (!'peo?'.includes(fiche(n).t)) continue;
        const a = deck.get(n) || 0, b = d[n] || 0; commun += Math.min(a, b);
        if (b > a) plus.push([b - a, n]); if (a > b) moins.push([a - b, n]);
      }
      const liste = l => el('ul', {}, ...(l.length ? l.map(([q, n]) => el('li', {}, `${q}× `, lienCarte(n))) : [el('li', { textContent: 'Rien' })]));
      ecart.replaceChildren(el('p', { textContent: `${commun} cartes en commun sur 50.` }), el('div', { className: 'camps' }, el('div', { className: 'panneau' }, el('h3', { textContent: 'Elle joue, toi non' }), liste(plus)), el('div', { className: 'panneau' }, el('h3', { textContent: 'Tu joues, elle non' }), liste(moins))));
    };
    ref.onchange = comparer; comparer();
    window.chargerVisuels?.().then(v => v && comparer());      // les noms deviennent des liens, avec le visuel au survol
    z.append(el('div', { className: 'ecran' }, el('h2', { textContent: 'Comparer avec une autre liste' }), el('p', { className: 'reglages' }, el('label', {}, 'Liste : ', ref)), ecart));

    const champ = t => el('p', { className: 'champ', textContent: `${t} :` }), bloc = (titre, l) => l.length ? [el('h3', { textContent: `${titre} (${somme(l)})` }), el('ul', {}, ...l.map(x => el('li', { textContent: `${x[0]}× ${x[1].n} ${x[2]}` })))] : [];
    z.append(el('div', { className: 'ecran' }, el('h2', { textContent: 'La feuille de deck' }), el('p', { textContent: 'À imprimer et à remettre à l\'organisateur, si le tournoi demande une liste.' }), el('p', {}, el('button', { type: 'button', textContent: '🖨️ Imprimer la feuille', onclick: () => print() }))),
      el('div', { className: 'feuille fiche-deck' }, el('h2', { textContent: 'Feuille de deck, My Little Pony TCG' }), el('div', { className: 'colonnes' }, champ('Nom'), champ('Date'), champ('Tournoi'), champ('Table')),
        el('div', { className: 'listes' }, ...bloc('Main Character', de('m')), ...bloc('Story', de('h')), ...bloc('Scènes', de('s')), ...bloc('Personnages', de('p')), ...bloc('Événements', de('e')), ...bloc('Objets', de('o')), ...bloc('Autres cartes', de('?'))),
        el('p', { textContent: `Main Deck : ${total} cartes. Vérifié par : ______________________` })));
  }

  const texteDe = liste => Object.entries(liste).map(([n, q]) => `${q}x ${fiche(n).n} (${n})`).join('\n');
  $('[name=modele]').append(...Object.entries(decks).map(([k, d]) => el('option', { value: k, textContent: d.nom })));
  $('[name=modele]').addEventListener('change', ev => { if (decks[ev.target.value]) { $('textarea').value = texteDe(decks[ev.target.value].liste); analyser(); } });
  $('textarea').addEventListener('input', () => { $('[name=modele]').value = ''; });
  zone.addEventListener('click', async ev => {
    const a = ev.target.closest('[data-a]')?.dataset.a;
    if (a === 'analyser') analyser();
    if (a === 'lien') {
      const url = `${location.origin}${location.pathname}#d=${[...lire($('textarea').value).deck].map(([n, q]) => `${n}*${q}`).join('.')}`;
      try { await navigator.clipboard.writeText(url); $('.etat-analyse').textContent = 'Lien copié.'; } catch { $('.etat-analyse').textContent = 'Copie refusée par le navigateur.'; }
    }
  });
  function depuisLien() {
    const h = decodeURIComponent(location.hash);
    if (decks[h.slice(1)]) { $('[name=modele]').value = h.slice(1); $('textarea').value = texteDe(decks[h.slice(1)].liste); analyser(); }
    else if (h.startsWith('#d=')) { $('textarea').value = texteDe(Object.fromEntries(h.slice(3).split('.').map(x => x.split('*')).filter(x => NUM.test(x[0]) && Number(x[1]) > 0 && Number(x[1]) <= 60).map(([n, q]) => [n.toUpperCase(), Number(q)]))); analyser(); }
  }
  addEventListener('hashchange', depuisLien);
  zone.hidden = false; depuisLien();
})();
