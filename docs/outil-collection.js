// Ma collection : cartes possédées, decks réalisables, manques et doubles. Cartes, decks et starters dans la balise #donnees.
// Copié de assets/ vers docs/ par site.py : modifier la version de assets/.
(() => {
  const zone = document.getElementById('collection'), $ = s => zone.querySelector(s), { cartes, groupes, decks, starters } = JSON.parse(document.getElementById('donnees').textContent);
  const el = (n, p = {}, ...x) => { const y = Object.assign(document.createElement(n), p); y.append(...x); return y; };
  const s = n => n > 1 ? 's' : '', CLE = 'mlp-collection', MAX = 99;
  const NUM = /(?:SD|BP)\d{2}[A-F]?-[A-Z]{1,3}\d{2,3}|PR-?\d{2,3}/i;
  const somme = l => l.reduce((a, b) => a + b, 0);

  // ---------- Calculs (sans affichage) ----------
  // Une collection = Map numéro → quantité. Type : p, e, o = Main Deck ; m Main Character, s Scène, h carte d'histoire
  const principal = num => 'peo'.includes(cartes[num].t);
  const jeuComplet = num => ({ s: 15, m: 1, h: 1 })[cartes[num].t] ?? 4;
  function avancement(a, deck) {
    const r = { main: 0, totalMain: 0, cote: 0, totalCote: 0, manque: [] };
    for (const [num, q] of Object.entries(deck.liste)) {
      const ok = Math.min(a.get(num) || 0, q), m = principal(num);
      r[m ? 'main' : 'cote'] += ok; r[m ? 'totalMain' : 'totalCote'] += q;
      if (ok < q) r.manque.push([num, q - ok]);
    }
    return r;
  }
  function echanges(a, voulus, quatre) {
    const besoin = new Map();
    for (const d of voulus) for (const [num, q] of Object.entries(decks[d].liste)) besoin.set(num, (besoin.get(num) || 0) + q);
    const cherche = [...besoin].map(([n, q]) => [n, q - (a.get(n) || 0)]).filter(x => x[1] > 0);
    const donne = [...a].map(([n, q]) => [n, q - Math.max(besoin.get(n) || 0, quatre ? jeuComplet(n) : 0)]).filter(x => x[1] > 0);
    return { cherche: trier(cherche), donne: trier(donne) };
  }
  const ordre = Object.fromEntries(Object.keys(cartes).map((n, i) => [n, i])), trier = l => l.sort((x, y) => ordre[x[0]] - ordre[y[0]]);
  function lire(texte) {
    const lot = new Map(), inconnues = [];
    for (const ligne of texte.replace(/※/g, '').split('\n')) {
      const m = ligne.match(NUM);
      if (!m) { if (/\d/.test(ligne) && !/^\D+\(\d+\)\s*:?$/.test(ligne.trim())) inconnues.push(ligne.trim()); continue; }   // « Personnages (30) » est un titre
      const num = m[0].toUpperCase().replace('PR-', 'PR'), reste = ligne.replace(m[0], ' ');
      const q = reste.match(/(\d+)\s*[x×*]/i) || reste.match(/[x×*]\s*(\d+)/i) || reste.match(/(?:^|\s)(\d{1,2})(?:\s|$)/);
      if (cartes[num]) lot.set(num, (lot.get(num) || 0) + (q ? Number(q[1]) : 1)); else inconnues.push(num);
    }
    return { lot, inconnues };
  }
  // Données gardées ou reprises d'un fichier : seuls les numéros connus et les quantités de 1 à 99 passent
  function propre(x) {
    const c = new Map(Object.entries(x?.cartes ?? {}).filter(([n, q]) => Object.hasOwn(cartes, n) && Number.isInteger(q) && q > 0 && q <= MAX));
    return { cartes: c, voulus: Array.isArray(x?.voulus) ? Object.keys(decks).filter(d => x.voulus.includes(d)) : [], quatre: x?.quatre !== false };
  }

  // ---------- État ----------
  const relire = () => { try { return propre(JSON.parse(localStorage[CLE] ?? '{}')); } catch { return propre({}); } };
  let etat = relire(), onglet = 'cartes';
  const passe = [], figer = () => JSON.stringify({ cartes: Object.fromEntries(etat.cartes), voulus: etat.voulus, quatre: etat.quatre });
  let minuteur;
  const dire = t => { $('.avis').textContent = t; clearTimeout(minuteur); if (t) minuteur = setTimeout(() => { $('.avis').textContent = ''; }, 10000); };
  function garder() { try { localStorage[CLE] = figer(); } catch { dire('Ce navigateur refuse de garder ta collection. Sauvegarde-la dans un fichier.'); } }
  function changer(geste, message = '') { passe.push(figer()); if (passe.length > 50) passe.shift(); geste(); dire(message); garder(); dessiner(); }
  const mettre = (num, q) => { q = Math.max(0, Math.min(MAX, q)); if (q) etat.cartes.set(num, q); else etat.cartes.delete(num); };
  const ajouter = lot => { for (const [n, q] of lot) mettre(n, (etat.cartes.get(n) || 0) + q); };

  // ---------- Mes cartes ----------
  const cases = new Map();
  let visuels;
  const lien = num => { const id = cartes[num].id, t = `${cartes[num].n} (${num})`; return id ? el('a', { className: 'lien-carte', href: `https://ponyrec.net/cards/${id}`, textContent: t }) : t; };
  function batir() {
    const simple = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    for (const g of groupes) {
      const bloc = el('section', { className: 'groupe-cases' }), titre = el('h3', {}, el('span', { textContent: g.nom }), ' ', el('small')), grille = el('div', { className: `grille deck${g.paysage ? ' paysage' : ''}` });
      if (g.style) { titre.style.cssText = g.style; titre.className = 'teinte'; }
      for (const num of g.cartes) {
        const c = cartes[num], v = c.id && visuels?.cartes[c.id], nom = `${c.n} ${num}`;
        const image = v ? el('a', { href: `https://ponyrec.net/cards/${c.id}`, title: 'Agrandir la carte' }, el('img', { loading: 'lazy', decoding: 'async', alt: nom, src: visuels.base + v[0] })) : el('div', { className: 'sans-visuel' }, el('small', { textContent: 'pas de visuel' }));
        const sortie = el('output', { textContent: '0' }), moins = el('button', { type: 'button', className: 'discret', textContent: '−', ariaLabel: `Retirer un exemplaire : ${nom}` }), plus = el('button', { type: 'button', className: 'discret', textContent: '+', ariaLabel: `Ajouter un exemplaire : ${nom}` });
        sortie.setAttribute('aria-label', `Exemplaires de ${nom}`);
        moins.dataset.pas = -1; plus.dataset.pas = 1;
        const boite = el('div', { className: 'carte' }, el('div', { className: 'visuel' }, image), el('div', { className: 'nom', textContent: c.n }), el('div', { className: 'num', textContent: num }), el('div', { className: 'effet', textContent: v ? v[3] : '' }), el('div', { className: 'pas' }, moins, sortie, plus));
        boite.dataset.num = num; grille.append(boite);
        cases.set(num, { boite, sortie, moins, groupe: g.nom, texte: simple(`${c.n} ${num}`) });
      }
      bloc.append(titre, grille); $('.cases').append(bloc); g.bloc = bloc; g.titre = titre.querySelector('small');
    }
    $('.recherche').addEventListener('submit', ev => ev.preventDefault());
    $('.recherche').addEventListener('input', filtrer);
    filtrer.simple = simple;
  }
  // « garder » : la carte qu'on vient de modifier reste affichée, même si le filtre ne la veut plus
  function filtrer(ev, garde) {
    const f = $('.recherche').elements, mots = filtrer.simple(f.q.value).split(/\s+/).filter(Boolean);
    let n = 0;
    for (const g of groupes) {
      let vues = 0;
      for (const num of g.cartes) {
        const c = cases.get(num), q = etat.cartes.get(num) || 0;
        const ok = mots.every(m => c.texte.includes(m)) && (!f.groupe.value || f.groupe.value === g.nom) && (!f.rarete.value || cartes[num].r === f.rarete.value) && (!f.etat.value || (f.etat.value === 'ai') === q > 0);
        const montre = ok || (num === garde && !c.boite.hidden);
        c.boite.hidden = !montre; vues += montre;
      }
      g.bloc.hidden = !vues; n += vues;
    }
    $('.compte').textContent = n ? `${n} carte${s(n)} affichée${s(n)}` : 'Aucune carte. Change la recherche ou les filtres.';
  }
  function compter() {
    for (const [num, c] of cases) { const q = etat.cartes.get(num) || 0; c.sortie.textContent = q; c.moins.disabled = !q; c.boite.classList.toggle('vide', !q); }
    for (const g of groupes) g.titre.textContent = `(${g.cartes.filter(n => etat.cartes.has(n)).length} sur ${g.cartes.length})`;
  }

  // ---------- Decks possibles ----------
  const enTexte = l => l.map(([n, q]) => `${q}x ${cartes[n].n} (${n})`).join('\n');
  const enListe = l => el('ul', { className: 'a-trouver' }, ...l.map(([n, q]) => el('li', {}, `${q}× `, lien(n))));
  const boutonCopier = (texte, libelle) => { const b = el('button', { type: 'button', className: 'discret', textContent: libelle }); b.dataset.copie = texte; return b; };
  function dessinerDecks() {
    const l = Object.entries(decks).map(([k, d]) => [k, d, avancement(etat.cartes, d)]).sort((a, b) => b[2].main - a[2].main || b[2].cote - a[2].cote);
    $('.faisables').replaceChildren(...l.map(([k, d, r]) => {
      const pret = !r.manque.length, reste = r.totalMain - r.main, manque = trier(r.manque), nb = somme(manque.map(x => x[1]));
      const jauge = el('div', { className: 'jauge', role: 'img', ariaLabel: `${r.main} cartes sur ${r.totalMain}` }, el('i')); jauge.firstChild.style.width = `${100 * r.main / r.totalMain}%`;
      const x = el('article', { className: 'panneau faisable' }, el('h2', { textContent: d.nom }),
        el('p', { className: 'score' }, el('strong', { textContent: `${r.main} sur ${r.totalMain}` }), pret ? ' : tu peux le monter !' : reste ? ` : il te manque ${reste} carte${s(reste)} du Main Deck` : ' : Main Deck complet'), jauge,
        el('p', { className: 'infos', textContent: r.cote === r.totalCote ? 'Main Character, histoire et Scènes : complets.' : `Main Character, histoire et Scènes : ${r.cote} sur ${r.totalCote}. Tout est dans le starter ou en booster.` }));
      x.style.cssText = d.style; x.dataset.deck = k;
      if (!pret) x.append(el('details', {}, el('summary', { textContent: `Voir les ${nb} carte${s(nb)} à trouver` }), enListe(manque), boutonCopier(`Je cherche, pour mon ${d.nom} :\n${enTexte(manque)}`, 'Copier cette liste')));
      x.append(el('p', {}, el('a', { href: `poney-${k}.html`, textContent: 'Lire le guide de ce deck' })));
      return x;
    }));
  }

  // ---------- Échanges ----------
  function dessinerEchanges() {
    for (const c of zone.querySelectorAll('.voulus input')) c.checked = etat.voulus.includes(c.value);
    $('[name=quatre]').checked = etat.quatre;
    const { cherche, donne } = echanges(etat.cartes, etat.voulus, etat.quatre), nb = l => somme(l.map(x => x[1]));
    const colonne = (titre, l, vide) => el('div', { className: 'panneau' }, el('h2', { textContent: l.length ? `${titre} (${nb(l)})` : titre }), l.length ? enListe(l) : el('p', { textContent: vide }), ...(l.length ? [boutonCopier(`${titre} :\n${enTexte(l)}`, 'Copier')] : []));
    const texte = [cherche.length && `**Je cherche**\n${enTexte(cherche)}`, donne.length && `**Je propose**\n${enTexte(donne)}`].filter(Boolean).join('\n\n');
    $('.listes-echange').replaceChildren(el('div', { className: 'camps' },
      colonne('Je cherche', cherche, etat.voulus.length ? 'Rien : tu as tout pour ces decks.' : 'Coche un deck pour voir ce qu\'il te manque.'),
      colonne('Je propose', donne, etat.cartes.size ? 'Aucun double avec ces réglages.' : 'Note d\'abord tes cartes dans le premier onglet.')),
    ...(texte ? [el('p', {}, Object.assign(boutonCopier(texte, 'Copier les deux listes pour Discord'), { className: '' }))] : []));
  }

  // ---------- Ensemble ----------
  function dessiner(garde) {
    const jouables = Object.keys(cartes).filter(principal), miennes = jouables.filter(n => etat.cartes.has(n)), total = somme([...etat.cartes.values()]);
    const prets = Object.values(decks).filter(d => !avancement(etat.cartes, d).manque.length).length;
    $('.bilan').textContent = total ? `${total} carte${s(total)}, dont ${miennes.length} des ${jouables.length} personnages, Événements et Objets. ${prets ? `${prets} deck${s(prets)} complet${s(prets)}.` : 'Aucun deck complet pour l\'instant.'}` : 'Ta collection est vide. Commence par tes starters.';
    for (const b of zone.querySelectorAll('[data-onglet]')) b.setAttribute('aria-pressed', b.dataset.onglet === onglet);
    for (const v of zone.querySelectorAll('[data-vue]')) v.hidden = v.dataset.vue !== onglet;
    for (const b of zone.querySelectorAll('[data-c=retour]')) b.disabled = !passe.length;
    compter(); if (onglet === 'cartes') filtrer(null, garde); if (onglet === 'decks') dessinerDecks(); if (onglet === 'echanges') dessinerEchanges();
  }

  const actions = {
    retour() { etat = propre(JSON.parse(passe.pop())); garder(); dire('Dernier geste annulé.'); dessiner(); },
    coller() {
      const { lot, inconnues } = lire($('#liste-collection').value), n = somme([...lot.values()]), refus = inconnues.length ? ` Non reconnu : ${[...new Set(inconnues)].slice(0, 4).join(', ')}${inconnues.length > 4 ? '…' : ''}.` : '';
      if (!n) { dire(`Aucune carte du chapitre 1 trouvée. Il faut des numéros comme BP01-U01.${refus}`); return; }
      changer(() => ajouter(lot), `${n} carte${s(n)} ajoutée${s(n)}.${refus}`); $('#liste-collection').value = '';
    },
    exporter() {
      if (!etat.cartes.size) { dire('Ta collection est vide : rien à sauvegarder.'); return; }
      const adresse = URL.createObjectURL(new Blob([JSON.stringify({ format: CLE, version: 1, ...JSON.parse(figer()) }, null, 1)], { type: 'application/json' }));
      const d = new Date(), nom = `collection-mlp-${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}.json`;
      el('a', { href: adresse, download: nom }).click(); setTimeout(() => URL.revokeObjectURL(adresse), 10000);
      dire(`Fichier ${nom} créé.`);
    },
    importer() { $('.fichier-collection').click(); },
    vider() { if (etat.cartes.size && confirm('Vider toute ta collection ?')) changer(() => { etat.cartes = new Map(); }, 'Collection vidée. « Annuler le dernier geste » la remet.'); },
  };
  $('.fichier-collection').addEventListener('change', async ev => {
    const f = ev.target.files[0]; ev.target.value = '';
    if (!f) return;
    try {
      const x = JSON.parse(await f.text());
      if (x?.format !== CLE) throw new Error('format');
      const neuf = propre(x), perdues = Object.keys(x.cartes ?? {}).length - neuf.cartes.size;
      if (!neuf.cartes.size) throw new Error('vide');
      if (etat.cartes.size && !confirm('Remplacer ta collection actuelle par celle du fichier ?')) return;
      changer(() => { etat = neuf; }, `Collection reprise : ${somme([...neuf.cartes.values()])} cartes.${perdues ? ` ${perdues} ligne${s(perdues)} non reconnue${s(perdues)}.` : ''}`);
    } catch { dire('Ce fichier n\'est pas une sauvegarde de collection. Rien n\'a changé.'); }
  });
  zone.addEventListener('click', async ev => {
    const b = ev.target.closest('button'); if (!b) return;
    if (b.dataset.pas) { const num = b.closest('[data-num]').dataset.num; passe.push(figer()); if (passe.length > 50) passe.shift(); mettre(num, (etat.cartes.get(num) || 0) + Number(b.dataset.pas)); dire(''); garder(); dessiner(num); if (b.disabled) b.parentElement.lastChild.focus(); }
    else if (b.dataset.onglet) { onglet = b.dataset.onglet; dire(''); dessiner(); }
    else if (b.dataset.starter) changer(() => ajouter(Object.entries(starters[b.dataset.starter])), `Starter ${decks[b.dataset.starter].poney} ajouté : 70 cartes.`);
    else if (b.dataset.copie) { try { await navigator.clipboard.writeText(b.dataset.copie); dire('Liste copiée.'); } catch { dire('Copie refusée par le navigateur.'); } }
    else if (b.dataset.c) actions[b.dataset.c]();
  });
  zone.addEventListener('change', ev => {
    if (ev.target.name === 'voulu') changer(() => { etat.voulus = [...zone.querySelectorAll('.voulus input:checked')].map(x => x.value); });
    if (ev.target.name === 'quatre') changer(() => { etat.quatre = ev.target.checked; });
  });
  addEventListener('storage', ev => { if (ev.key === CLE) { etat = relire(); passe.length = 0; dessiner(); } });   // le même site ouvert dans un autre onglet

  for (const [k, d] of Object.entries(decks)) {
    const b = el('button', { type: 'button', textContent: `+ ${d.poney}` }); b.dataset.starter = k; b.style.cssText = d.style; $('.starters').append(b);
    $('.voulus').append(el('label', { className: 'case' }, el('input', { type: 'checkbox', name: 'voulu', value: k }), ` ${d.poney}`));
  }
  $('[name=groupe]').append(...groupes.map(g => el('option', { textContent: g.nom })));
  $('[name=rarete]').append(...[...new Set(Object.values(cartes).map(c => c.r))].map(r => el('option', { textContent: r })));
  (window.chargerVisuels?.() ?? Promise.resolve(null)).then(v => { visuels = v; batir(); zone.hidden = false; dessiner(); });
})();
