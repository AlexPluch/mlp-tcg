// Compagnon de partie : étapes, Plans, tours, et carnet de résultats. Règles 304 et 404. Données dans localStorage uniquement.
// Copié de assets/ vers docs/ par site.py : modifier la version de assets/.
(() => {
  const zone = document.getElementById('partie'), $ = s => zone.querySelector(s), CLE = 'mlp-partie';
  const DECKS = ['Twilight Sparkle', 'Rainbow Dash', 'Applejack', 'Fluttershy', 'Rarity', 'Pinkie Pie', 'Presents', 'Autre'], ROMAIN = ['I', 'II', 'III', 'IV'];
  const camp = () => ({ etape: 0, plans: [true, true, true, true] });
  const neuve = () => ({ moi: camp(), lui: camp(), tour: 1, fini: null });
  let s = { p: neuve(), passe: [], carnet: [], moi: DECKS[0], lui: DECKS[1], premier: 'moi' };
  try { s = { ...s, ...JSON.parse(localStorage.getItem(CLE)) }; } catch { /* stockage vide ou refusé */ }
  const garder = () => { try { localStorage.setItem(CLE, JSON.stringify(s)); } catch { /* navigation privée */ } };
  const autre = c => c === 'moi' ? 'lui' : 'moi', NOM = { moi: 'Moi', lui: 'En face' };
  const el = (n, p = {}, ...x) => { const y = Object.assign(document.createElement(n), p); y.append(...x); return y; };
  const actif = () => s.p.tour % 2 ? s.premier : autre(s.premier);
  const memoriser = () => { s.passe.push(JSON.stringify(s.p)); s.passe = s.passe.slice(-60); };

  function terminer(gagnant) {
    s.p.fini = gagnant;
    s.carnet.unshift({ date: new Date().toLocaleDateString('fr-FR'), moi: s.moi, lui: s.lui, premier: s.premier === 'moi', gagne: gagnant === 'moi', tours: Math.ceil(s.p.tour / 2) });
  }

  function dessiner(avis = '') {
    garder();
    const p = s.p, qui = actif(), n = Math.ceil(p.tour / 2);
    for (const c of ['moi', 'lui']) {
      const z = $(`[data-camp=${c}]`), a = p[c], b = p[autre(c)];
      z.classList.toggle('actif', qui === c && !p.fini);
      z.querySelector('.piste').replaceChildren(...ROMAIN.map((r, i) => {
        const bouton = el('button', { type: 'button', textContent: `${r} ${a.etape === i + 1 ? '⭐' : ''}${a.plans[i] ? '🔒' : ''}` });
        bouton.setAttribute('aria-label', `Étape ${r} : ${a.plans[i] ? 'Plan en place' : 'sans Plan'}${a.etape === i + 1 ? ', Main Character ici' : ''}`);
        bouton.onclick = () => { if (p.fini) return; memoriser(); a.plans[i] = !a.plans[i]; dessiner(); };
        return el('li', {}, bouton);
      }));
      // Chaque étape qui me reste demande un Promote, et un Intervene si un Plan adverse est dessus. Intervene enlève
      // toujours le Plan le plus bas : ceux des étapes déjà passées comptent donc aussi s'il en reste un plus haut.
      const haut = b.plans.lastIndexOf(true), utiles = haut >= a.etape ? b.plans.filter(Boolean).length : 0;
      z.querySelector('.reste').textContent = a.etape === 4 ? 'Étape IV atteinte.' : `Actions restantes : ${4 - a.etape + utiles} (${utiles} Intervene, ${4 - a.etape} Promote)`;
      const inactif = p.fini || qui !== c || p.tour <= 2;
      z.querySelector('[data-p=promote]').disabled = inactif || b.plans[a.etape];
      z.querySelector('[data-p=intervene]').disabled = inactif || !b.plans.some(Boolean);
    }
    $('.tour').textContent = p.fini ? (p.fini === 'moi' ? '🏆 Gagné ! La partie est dans ton carnet.' : 'Perdu. La partie est dans ton carnet.')
      : `Tour ${n}, ${qui === 'moi' ? 'à moi' : 'en face'} : ${Math.min(n + 1, 15)} Scènes sans effet de carte.${p.tour === 1 ? ' Pas de pioche.' : ''}${p.tour <= 2 ? ' Pas de phase Contact.' : ''}`;
    $('.avis-partie').textContent = avis;
    $('[data-p=tour]').disabled = $('[data-p=gagne]').disabled = $('[data-p=perdu]').disabled = !!p.fini;
    $('[data-p=retour]').disabled = !s.passe.length;
    carnet();
  }

  function carnet() {
    const z = $('.carnet'); z.replaceChildren();
    if (!s.carnet.length) { z.append('Aucune partie pour le moment.'); return; }
    const table = (tetes, lignes) => {
      const t = el('table'), h = el('tr', {}, ...tetes.map(x => el('th', { textContent: x })));
      t.append(el('thead', {}, h), el('tbody', {}, ...lignes.map(l => el('tr', {}, ...l.map(x => el('td', { textContent: x }))))));
      return el('div', { className: 'tableau' }, t);
    };
    const score = l => `${l.filter(x => x.gagne).length} sur ${l.length}`, par = {};
    for (const x of s.carnet) (par[`${x.moi} contre ${x.lui}`] ??= []).push(x);
    z.append(el('p', { textContent: `Victoires : ${score(s.carnet)}. En jouant premier : ${score(s.carnet.filter(x => x.premier))}. En jouant second : ${score(s.carnet.filter(x => !x.premier))}.` }),
      table(['Duel', 'Victoires', 'Durée moyenne'], Object.entries(par).map(([k, l]) => [k, score(l), `${(l.reduce((a, x) => a + x.tours, 0) / l.length).toFixed(1).replace('.', ',')} tours`])),
      el('h3', { textContent: 'Dernières parties' }),
      table(['Date', 'Duel', 'Résultat', 'Tours'], s.carnet.slice(0, 10).map(x => [x.date, `${x.moi} contre ${x.lui}`, x.gagne ? 'gagnée' : 'perdue', x.tours])));
  }

  const actions = {
    nouvelle() { if (!s.p.fini && s.p.tour > 1 && !confirm('Abandonner la partie en cours ? Elle ne sera pas notée.')) return; s.p = neuve(); s.passe = []; dessiner(); },
    des() {
      if (s.p.tour > 1 || s.p.fini) { dessiner('Le tirage se fait avant le premier tour.'); return; }
      let a, b; do { a = 1 + Math.floor(Math.random() * 6); b = 1 + Math.floor(Math.random() * 6); } while (a === b);
      s.premier = a > b ? 'moi' : 'lui'; $('[name=premier]').value = s.premier;
      dessiner(`Moi ${a}, en face ${b} : ${a > b ? 'je commence' : 'en face commence'}.`);
    },
    promote(c) { memoriser(); s.p[c].etape++; if (s.p[c].etape === 4) terminer(c); dessiner(s.p[c].etape < 4 ? `${NOM[c]} : étape ${ROMAIN[s.p[c].etape - 1]}. Applique son effet.` : ''); },
    intervene(c) { memoriser(); const p = s.p[autre(c)].plans, i = p.indexOf(true); p[i] = false; dessiner(`Plan de l'étape ${ROMAIN[i]} révélé. S'il a Pre-plan : effet, puis Retirement Area. Sinon, il va dans la main de son propriétaire.`); },
    tour() { memoriser(); s.p.tour++; dessiner(); },
    retour() { if (s.p.fini) s.carnet.shift(); s.p = JSON.parse(s.passe.pop()); dessiner(); },
    gagne() { memoriser(); terminer('moi'); dessiner(); },
    perdu() { memoriser(); terminer('lui'); dessiner(); },
    async copier() {
      const texte = s.carnet.map(x => [x.date, x.moi, x.lui, x.premier ? 'premier' : 'second', x.gagne ? 'gagnée' : 'perdue', `${x.tours} tours`].join(' ; ')).join('\n');
      try { await navigator.clipboard.writeText(texte); dessiner('Carnet copié.'); } catch { dessiner('Copie refusée par le navigateur.'); }
    },
    vider() { if (confirm('Effacer toutes les parties du carnet ?')) { s.carnet = []; dessiner(); } },
  };
  zone.addEventListener('click', ev => { const b = ev.target.closest('[data-p]'); if (b) actions[b.dataset.p](b.closest('[data-camp]')?.dataset.camp); });
  for (const n of ['moi', 'lui']) $(`[name=${n}]`).append(...DECKS.map(d => el('option', { textContent: d })));
  for (const n of ['moi', 'lui', 'premier']) { $(`[name=${n}]`).value = s[n]; $(`[name=${n}]`).addEventListener('change', ev => { s[n] = ev.target.value; dessiner(); }); }
  zone.hidden = false; dessiner();
})();
