// Recherche sur tout le site. site.py ajoute au-dessus window.INDEX (pages, passages, cartes) ; site.js charge le tout au premier clic sur la loupe.
// Tout se passe dans le navigateur : ce qui est tapé n'est envoyé nulle part.
(() => {
  // Même longueur que le texte d'origine : une position trouvée ici vaut aussi pour l'affichage
  const simple = t => Array.from({ length: t.length }, (_, i) => (t[i].normalize('NFD')[0] ?? ' ').toLowerCase()[0]).join('');
  const VIDES = new Set('a ai au aux avec ce ces cette combien comment dans de des du elle en est et faire fait il ils je la le les leur ma mais mes mon ne on ou par pas peut peux pour pourquoi puis quand que quel quelle quelles quels qui quoi sa se ses si son sont sur ta te tes ton tu un une'.split(' '));
  const SYNONYMES = { cimetiere: 'defausse', mana: 'scene', banlist: 'bannie' };
  const { pages, passages, cartes } = window.INDEX;
  const fiches = [
    ...passages.map(([p, ancre, titre, texte]) => ({ lien: pages[p][0] + (ancre && '#' + ancre), titre, lieu: ancre ? pages[p][1] : '', texte, t: simple(titre), x: simple(texte), page: simple(pages[p][1]) })),
    ...cartes.map(([nom, num, valeurs, effet]) => ({ carte: true, lien: 'cartes.html#q=' + num, titre: nom, lieu: `${num}, ${valeurs}`, texte: effet, t: simple(`${nom} ${num} ${valeurs}`), x: simple(effet), page: '' })),
  ];
  let vocabulaire;
  const frequences = () => {
    if (vocabulaire) return vocabulaire;
    vocabulaire = new Map();
    for (const f of fiches) for (const m of `${f.t} ${f.x}`.match(/[a-z]{4,}/g) ?? []) vocabulaire.set(m, (vocabulaire.get(m) ?? 0) + 1);
    return vocabulaire;
  };

  function mots(saisie) {
    const tous = (simple(saisie).match(/[a-z0-9]+(?:[-/][a-z0-9]+)*/g) ?? []).map(m => m.replace(/(-t)?-(je|tu|il|elle|on)$/, '')),   // « puis-je » → « puis »
      utiles = tous.filter(m => !VIDES.has(m) && (m.length > 1 || /\d/.test(m)));
    // « égalités » trouve « égalité » : la recherche se fait sur le début des mots
    return [...new Set((utiles.length ? utiles : tous).map(m => SYNONYMES[m] ?? (m.length > 4 ? m.replace(/[sx]$/, '') : m)))];
  }
  const motif = m => new RegExp(`(?<![a-z0-9])${m}([a-z0-9]*)`, 'g');

  function noter(f, motifs) {
    let total = 0, trouves = 0;
    for (const r of motifs) {
      let n = 0;
      for (const [champ, entier, debut] of [[f.t, 12, 8], [f.page, 4, 3]]) {
        const l = [...champ.matchAll(r)];
        if (l.length) n += l.some(x => x[1].length < 2) ? entier : debut;
      }
      const l = [...f.x.matchAll(r)];
      if (l.length) n += (l.some(x => x[1].length < 2) ? 2 : 1) + Math.min(l.length, 6) / 2;
      // le nom de la page seul ne suffit pas : le mot doit être dans le passage
      if (l.length || f.t.search(r) >= 0) trouves++;
      total += n;
    }
    return [trouves, total];
  }

  // Distance entre deux mots : une lettre en trop, en moins, changée, ou deux voisines inversées
  function ecart(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let avant = [], ligne = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const suite = [i];
      for (let j = 1; j <= b.length; j++) {
        suite[j] = Math.min(ligne[j] + 1, suite[j - 1] + 1, ligne[j - 1] + (a[i - 1] !== b[j - 1]));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) suite[j] = Math.min(suite[j], avant[j - 2] + 1);
      }
      avant = ligne; ligne = suite;
    }
    return ligne[b.length];
  }
  function corriger(m) {
    if (m.length < 4 || /\d/.test(m)) return m;
    const max = m.length > 7 ? 2 : 1;
    let mieux = m, note = max + 1, vu = 0;
    for (const [v, n] of frequences()) {
      if (v.startsWith(m)) return m;
      const d = ecart(m, v, max);
      if (d < note || (d === note && d <= max && n > vu)) { mieux = v; note = d; vu = n; }
    }
    return mieux;
  }

  function chercher(saisie) {
    let liste = mots(saisie), corrige = '';
    if (!liste.length) return { liste, resultats: [] };
    const essai = l => { const r = l.map(motif); return fiches.map(f => [f, ...noter(f, r)]).filter(x => x[1]); };
    let vus = essai(liste);
    if (!vus.some(x => x[1] === liste.length)) {
      const neuf = liste.map(corriger);
      if (neuf.join() !== liste.join()) { liste = neuf; corrige = neuf.join(' '); vus = essai(neuf); }
    }
    const complets = vus.filter(x => x[1] === liste.length), partiel = !complets.length && vus.length > 0;
    if (partiel) { const top = Math.max(...vus.map(x => x[1])); vus = vus.filter(x => x[1] === top); } else vus = complets;
    return { liste, corrige, partiel, resultats: vus.sort((a, b) => b[2] - a[2]).map(x => x[0]) };
  }

  // Le texte vient en morceaux de texte, jamais en HTML
  function surligner(ou, texte, liste) {
    const s = simple(texte), zones = liste.flatMap(m => [...s.matchAll(motif(m))].map(x => [x.index, x.index + x[0].length])).sort((a, b) => a[0] - b[0]);
    let i = 0;
    for (const [d, f] of zones) {
      if (d < i) continue;
      const marque = document.createElement('mark');
      marque.textContent = texte.slice(d, f);
      ou.append(texte.slice(i, d), marque);
      i = f;
    }
    ou.append(texte.slice(i));
  }
  function extrait(f, liste) {
    const places = liste.map(m => f.x.search(motif(m))).filter(i => i >= 0), ici = places.length ? Math.min(...places) : 0;
    let d = Math.max(0, ici - 50), fin = Math.min(f.texte.length, d + 170);
    if (d) d = f.texte.indexOf(' ', d) + 1 || d;
    if (fin < f.texte.length) fin = f.texte.lastIndexOf(' ', fin);
    return (d ? '… ' : '') + f.texte.slice(d, fin) + (fin < f.texte.length ? ' …' : '');
  }

  const fenetre = document.createElement('dialog');
  fenetre.id = 'chercher';
  fenetre.setAttribute('aria-label', 'Chercher dans le site');
  fenetre.innerHTML = `<form role="search"><label for="chercher-mots">Chercher dans le site</label><div><input id="chercher-mots" type="search" placeholder="égalité, mulligan, Gummy…" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">
<button type="button" class="discret">Fermer</button></div></form><p class="bilan" role="status"></p><div class="trouvailles"></div>`;
  document.body.append(fenetre);
  const champ = fenetre.querySelector('input'), bilan = fenetre.querySelector('.bilan'), trouvailles = fenetre.querySelector('.trouvailles');
  const liens = () => [...trouvailles.querySelectorAll('a')];

  function groupe(titre, l, liste, suite) {
    const s = document.createElement('section'), h = document.createElement('h2'), ul = document.createElement('ul');
    h.textContent = titre;
    for (const f of l) {
      const li = document.createElement('li'), a = document.createElement('a'), fort = document.createElement('strong'), p = document.createElement('span');
      a.href = f.lien;
      surligner(fort, f.titre, liste);
      a.append(fort);
      if (f.lieu) { const lieu = document.createElement('small'); lieu.textContent = f.lieu; a.append(lieu); }
      surligner(p, extrait(f, liste), liste);
      a.append(p); li.append(a); ul.append(li);
    }
    s.append(h, ul);
    if (suite) s.append(suite);
    return s;
  }

  function afficher() {
    const saisie = champ.value.trim();
    trouvailles.replaceChildren();
    trouvailles.scrollTop = 0;
    if (saisie.length < 2) { bilan.textContent = 'Une règle, un mot anglais, une carte ou un numéro. Tu peux aussi poser ta question.'; return; }
    const { liste, corrige, partiel, resultats } = chercher(saisie);
    const c = resultats.filter(f => f.carte), p = resultats.filter(f => !f.carte), n = (x, mot) => `${x} ${mot}${x > 1 ? 's' : ''}`;
    if (!resultats.length) { bilan.textContent = 'Rien trouvé. Essaie un seul mot, ou le mot anglais de la carte.'; return; }
    bilan.textContent = (corrige ? `Résultats pour « ${corrige} » : ` : partiel ? 'Aucun passage avec tous ces mots. Les plus proches : ' : '') + [p.length && n(p.length, 'passage') + (p.length > 12 ? ' (les 12 premiers ici)' : ''), c.length && n(c.length, 'carte')].filter(Boolean).join(' et ') + '.';
    let suite;
    if (c.length > 4 && !partiel) {
      suite = document.createElement('a');
      suite.className = 'toutes';
      suite.href = 'cartes.html#q=' + encodeURIComponent(liste.join(' '));
      suite.textContent = `Voir les ${c.length} cartes`;
    }
    const blocs = [p.length && groupe('Dans les pages', p.slice(0, 12), liste), c.length && groupe('Cartes', c.slice(0, 4), liste, suite)].filter(Boolean);
    if (resultats[0].carte) blocs.reverse();
    trouvailles.append(...blocs);
  }

  champ.addEventListener('input', afficher);
  fenetre.querySelector('form').addEventListener('submit', ev => { ev.preventDefault(); liens()[0]?.click(); });
  fenetre.addEventListener('click', ev => { if (ev.target === fenetre || ev.target.closest('button, a')) fenetre.close(); });
  fenetre.addEventListener('keydown', ev => {
    if (ev.key !== 'ArrowDown' && ev.key !== 'ArrowUp') return;
    ev.preventDefault();
    const l = [champ, ...liens()];
    l[Math.max(0, Math.min(l.length - 1, l.indexOf(document.activeElement) + (ev.key === 'ArrowDown' ? 1 : -1)))].focus();
  });
  window.ouvrirRecherche = () => { if (!fenetre.open) fenetre.showModal(); champ.focus(); champ.select(); afficher(); };
})();
