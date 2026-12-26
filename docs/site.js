// Généré par site.py : ne pas modifier à la main.
// ---------- Cartes : aperçu au survol d'un lien, carte en grand au clic ou au toucher ----------
const LIEN = 'a[href^="https://ponyrec.net/cards/"]';
const ADRESSE_VISUELS = document.currentScript.dataset.visuels, ADRESSE_RECHERCHE = document.currentScript.dataset.recherche;
let attente;
// visuels.js (image, nom et effet de chaque carte) n'est chargé qu'au premier besoin
window.chargerVisuels = () => window.VISUELS ? Promise.resolve(window.VISUELS) : attente ??= new Promise(ok => {
  const s = document.createElement('script');
  s.src = ADRESSE_VISUELS;
  s.onload = () => ok(window.VISUELS);
  s.onerror = () => { attente = undefined; ok(null); };
  document.head.append(s);
});
// Une carte affichée se lit dans la page ; un lien en texte se lit dans visuels.js
function fiche(lien) {
  const image = lien.querySelector('img'), bloc = lien.closest('.carte, li');
  if (image) {
    const t = classe => bloc?.querySelector('.' + classe)?.textContent ?? '';
    return { image: image.src, alt: image.alt, nom: t('nom'), num: t('num'), effet: t('effet'), href: lien.href };
  }
  const v = window.VISUELS?.cartes[lien.href.split('/').pop()];
  return v && { image: VISUELS.base + v[0], alt: `${v[1]} ${v[2]}`, nom: v[1], num: v[2], effet: v[3], paysage: v[4], href: lien.href };
}

const apercu = document.createElement('dialog');
apercu.id = 'apercu';
apercu.setAttribute('aria-label', 'Carte en grand');
apercu.innerHTML = `<img alt=""><p class="nom"></p><p class="num"></p><p class="effet"></p>
<div class="commandes"><button type="button" data-pas="-1" aria-label="Carte précédente">←</button>
<a href="https://ponyrec.net/" target="_blank" rel="noopener">Fiche PonyRec</a>
<button type="button" data-pas="1" aria-label="Carte suivante">→</button>
<button type="button" data-fermer>Fermer</button></div>`;
document.body.append(apercu);
let serie = [], position = 0;

function montrer(i) {
  const voisine = pas => serie[(i + pas + serie.length) % serie.length];
  position = (i + serie.length) % serie.length;
  const carte = serie[position], grande = apercu.querySelector('img');
  grande.src = carte.image;
  grande.alt = carte.alt;
  for (const classe of ['nom', 'num', 'effet']) apercu.querySelector('.' + classe).textContent = carte[classe];
  apercu.querySelector('a').href = carte.href;
  for (const b of apercu.querySelectorAll('[data-pas]')) b.hidden = serie.length < 2;
  // les deux voisines sont chargées d'avance : les flèches répondent tout de suite
  for (const pas of [1, -1]) new Image().src = voisine(pas).image;
}

addEventListener('click', async ev => {
  const lien = ev.target.closest?.(LIEN);
  if (!lien || apercu.contains(lien) || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;   // Ctrl+clic ouvre toujours PonyRec
  ev.preventDefault();
  cacher();
  const image = !!lien.querySelector('img');
  if (!image) await chargerVisuels();
  if (!fiche(lien)) { location.href = lien.href; return; }
  // les flèches suivent les cartes visibles de la page, chacune une fois
  const vues = new Map();
  for (const l of document.querySelectorAll('main ' + LIEN))
    if (!!l.querySelector('img') === image && (l === lien || (l.checkVisibility?.() ?? true)) && (l === lien || !vues.has(l.href))) vues.set(l.href, l);
  serie = [...vues.values()].map(fiche).filter(Boolean);
  montrer(serie.findIndex(c => c.href === lien.href));
  apercu.showModal();
});
apercu.addEventListener('click', ev => {
  const bouton = ev.target.closest('button');
  if (bouton?.dataset.pas) montrer(position + Number(bouton.dataset.pas));
  else if (bouton || ev.target === apercu) apercu.close();   // bouton Fermer, ou clic hors de la fenêtre
});
apercu.addEventListener('keydown', ev => {
  if (ev.key === 'ArrowLeft') montrer(position - 1);
  if (ev.key === 'ArrowRight') montrer(position + 1);
});
let doigt;
apercu.addEventListener('touchstart', ev => { doigt = ev.touches.length === 1 ? ev.touches[0] : null; }, { passive: true });
apercu.addEventListener('touchend', ev => {   // balayer à gauche ou à droite change de carte
  if (!doigt) return;
  const dx = ev.changedTouches[0].clientX - doigt.clientX, dy = ev.changedTouches[0].clientY - doigt.clientY;
  if (Math.abs(dx) > 50 && Math.abs(dx) > 2 * Math.abs(dy)) montrer(position + (dx < 0 ? 1 : -1));
});

const survol = document.createElement('div');
survol.id = 'survol';
survol.setAttribute('aria-hidden', 'true');
survol.innerHTML = '<img alt=""><p></p>';
document.body.append(survol);
let vise, minuteur;

function cacher() { vise = null; clearTimeout(minuteur); survol.classList.remove('visible'); }

function survoler(lien) {
  if (lien === vise || !lien || lien.querySelector('img') || apercu.contains(lien)) return;
  cacher();
  vise = lien;
  const debut = performance.now();
  chargerVisuels().then(() => {
    const carte = vise === lien && fiche(lien);
    if (!carte) return;
    const image = survol.querySelector('img');
    image.hidden = false;
    image.removeAttribute('src');   // jamais l'image de la carte d'avant
    image.src = carte.image;
    survol.querySelector('p').textContent = carte.effet;
    survol.classList.toggle('large', !!carte.paysage);
    // petit délai : traverser la page avec la souris n'ouvre rien
    minuteur = setTimeout(() => {
      const r = lien.getClientRects()[0], w = survol.offsetWidth, h = survol.offsetHeight, borne = (v, max) => Math.max(8, Math.min(v, max - 8));
      if (!r) return;
      const x = r.right + 14 + w < innerWidth ? r.right + 14 : r.left - 14 - w;
      survol.style.transform = `translate(${borne(x, innerWidth - w)}px, ${borne(r.top + r.height / 2 - h / 2, innerHeight - h)}px)`;
      survol.classList.add('visible');
    }, Math.max(0, 120 - (performance.now() - debut)));
  });
}
survol.querySelector('img').addEventListener('error', ev => { ev.target.hidden = true; });   // hors ligne : le texte de la carte reste
document.addEventListener('pointerover', ev => { if (ev.pointerType === 'mouse') { const l = ev.target.closest?.(LIEN); if (l) survoler(l); else if (vise) cacher(); } });
document.addEventListener('focusin', ev => { if (ev.target.matches?.(LIEN + ':focus-visible')) survoler(ev.target); });
document.addEventListener('focusout', cacher);
document.addEventListener('keydown', ev => { if (ev.key === 'Escape') cacher(); });
addEventListener('scroll', () => { if (vise) cacher(); }, { passive: true });

// Pages longues : bouton pour remonter, créé au premier défilement (mesurer la page dès l'ouverture forçait un calcul inutile)
let haut;
addEventListener('scroll', () => {
  const loin = scrollY >= 1.5 * innerHeight;
  if (!haut && loin && document.documentElement.scrollHeight > 4 * innerHeight) {
    haut = document.createElement('button');
    haut.type = 'button';
    haut.className = 'haut';
    haut.innerHTML = '↑<span> Haut de page</span>';
    haut.setAttribute('aria-label', 'Haut de page');
    haut.addEventListener('click', () => scrollTo(0, 0));
    document.body.append(haut);
  }
  if (haut) haut.hidden = !loin;
}, { passive: true });

for (const bouton of document.querySelectorAll('.copier')) {
  const libelle = bouton.textContent;
  bouton.hidden = false;
  bouton.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(bouton.dataset.texte);
      bouton.textContent = 'Copié ✓';
    } catch {
      bouton.textContent = 'Copie refusée par le navigateur';
    }
    setTimeout(() => { bouton.textContent = libelle; }, 2500);
  });
}

// Tableau plus large que l'écran : son bord droit s'estompe tant qu'il reste des colonnes, et les flèches du clavier le font défiler
const largeurs = new ResizeObserver(l => { for (const x of l) jauger(x.target); });
function jauger(t) {
  const large = t.scrollWidth > t.clientWidth + 2;
  t.classList.toggle('suite', large && t.scrollLeft + t.clientWidth < t.scrollWidth - 4);
  if (large) { t.tabIndex = 0; t.setAttribute('role', 'group'); t.setAttribute('aria-label', 'Tableau à faire défiler'); }
  else for (const a of ['tabindex', 'role', 'aria-label']) t.removeAttribute(a);
}
for (const t of document.querySelectorAll('.tableau')) {
  largeurs.observe(t);
  t.addEventListener('scroll', () => jauger(t), { passive: true });
}

for (const bouton of document.querySelectorAll('.imprimer')) {
  bouton.hidden = false;
  bouton.addEventListener('click', () => print());
}

// Page « Cartes en français » : recherche (nom, numéro, effet, sans tenir compte des accents) et filtres, gardés dans l'adresse
const recherche = document.querySelector('main > .recherche');   // pas celui de « Ma collection », qui a son propre script
if (recherche) {
  const simple = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const lignes = [...document.querySelectorAll('.cartes-texte tbody tr')].map(tr => [tr, simple(tr.textContent)]);
  const groupes = [...document.querySelectorAll('.groupe-cartes')].map(s => [s, document.querySelector(`.sommaire a[href="#${s.querySelector('h2').id}"]`)]);
  const champs = [...recherche.querySelectorAll('input, select')], compte = document.querySelector('.compte');
  const valeur = nom => recherche.elements[nom].value;
  function filtrer() {
    const mots = simple(valeur('q')).split(/\s+/).filter(Boolean), cout = valeur('cout');
    const garde = d => (!valeur('type') || d.type === valeur('type')) && (!valeur('poney') || d.poney === valeur('poney')) &&
      (!valeur('rarete') || d.rarete === valeur('rarete')) && (!cout || (cout[0] === 'm' ? +d.cout <= +cout.slice(1) : d.cout === cout));
    let n = 0;
    for (const [tr, texte] of lignes) { tr.hidden = !(garde(tr.dataset) && mots.every(m => texte.includes(m))); n += !tr.hidden; }
    for (const [s, lien] of groupes) {
      const total = s.querySelectorAll('tbody tr').length, vues = s.querySelectorAll('tbody tr:not([hidden])').length;
      s.hidden = !vues;
      if (lien) lien.hidden = !vues;
      s.querySelector('h2 small').textContent = vues < total ? `(${vues} sur ${total})` : `(${total})`;
    }
    const actif = champs.some(c => c.value.trim());
    compte.textContent = !actif ? `${lignes.length} cartes` : n ? `${n} carte${n > 1 ? 's' : ''} sur ${lignes.length}` : 'Aucune carte. Enlève un filtre ou change la recherche.';
    recherche.querySelector('.effacer').hidden = !actif;
  }
  function noter() {   // l'adresse suit les filtres : on peut la partager ou revenir en arrière
    const p = new URLSearchParams(champs.filter(c => c.value.trim()).map(c => [c.name, c.value.trim()]));
    history.replaceState(null, '', location.pathname + (p.size ? '?' + p : ''));
  }
  // « ?q=… » : filtres partagés ; « #q=… » : venu de la recherche du site, cette partie de l'adresse n'est pas envoyée au serveur
  function reprendre(texte) {
    for (const [nom, v] of new URLSearchParams(texte)) {
      const c = champs.find(x => x.name === nom);
      if (c && (c.type === 'search' || [...c.options].some(o => o.value === v))) c.value = v;
    }
  }
  const depuisRecherche = () => location.hash.startsWith('#q=') && (champs.forEach(c => { c.value = ''; }), reprendre(location.hash.slice(1)), true);
  if (!depuisRecherche()) reprendre(location.search);
  addEventListener('hashchange', () => { if (depuisRecherche()) { filtrer(); recherche.scrollIntoView({ block: 'center' }); } });
  recherche.hidden = compte.hidden = false;
  recherche.addEventListener('submit', ev => ev.preventDefault());
  recherche.addEventListener('input', filtrer);
  recherche.addEventListener('change', noter);
  recherche.querySelector('.effacer').addEventListener('click', () => { for (const c of champs) c.value = ''; filtrer(); noter(); champs[0].focus(); });
  addEventListener('pageshow', filtrer);   // retour arrière : le navigateur a pu remettre les anciens choix
  filtrer();
}

// Page Vidéos : le lecteur YouTube n'est chargé qu'au clic ; les minutages le lancent au bon moment
let accordYouTube = false;                                       // jamais enregistré : redemandé à chaque visite
function lire(bloc, debut) {
  // Page ouverte depuis le disque (site privé) : sans adresse web, YouTube refuse le lecteur (erreur 153), on ouvre donc son site
  if (location.protocol === 'file:') { open(`https://www.youtube.com/watch?v=${bloc.dataset.video}&t=${debut}s`, '_blank', 'noopener'); return; }
  if (!accordYouTube) { demander(bloc, debut); return; }
  const cadre = document.createElement('iframe');
  cadre.src = `https://www.youtube-nocookie.com/embed/${bloc.dataset.video}?autoplay=1&rel=0&start=${debut}`;
  cadre.title = bloc.querySelector('h3').textContent;
  cadre.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
  cadre.allowFullscreen = true;
  cadre.referrerPolicy = 'strict-origin-when-cross-origin';   // YouTube refuse un lecteur sans origine
  bloc.querySelector('.accord')?.remove();
  const place = bloc.querySelector('.affiche, iframe');
  place.hidden = false;
  place.replaceWith(cadre);
  cadre.focus();
}
function demander(bloc, debut) {
  document.querySelectorAll('.accord').forEach(a => { a.parentElement.querySelector('.affiche').hidden = false; a.remove(); });
  const affiche = bloc.querySelector('.affiche'), avis = document.createElement('div');
  avis.className = 'accord';
  avis.innerHTML = `<p><strong>Lire avec YouTube ?</strong> YouTube verra ton adresse IP et peut garder des informations sur ton appareil, pour son lecteur et ses publicités. <a href="https://policies.google.com/privacy?hl=fr">Ses règles</a></p>
<p><button type="button">Accepter et lire</button> <button type="button" class="discret">Non merci</button></p>`;
  const [oui, non] = avis.querySelectorAll('button');
  oui.addEventListener('click', () => { accordYouTube = true; lire(bloc, debut); });
  non.addEventListener('click', () => { avis.remove(); affiche.hidden = false; affiche.focus(); });
  affiche.hidden = true;
  affiche.before(avis);
  oui.focus();
}
for (const bouton of document.querySelectorAll('[data-debut]'))
  bouton.addEventListener('click', () => lire(bouton.closest('.video'), bouton.dataset.debut));
const filtres = document.querySelector('.filtres');
if (filtres) {
  filtres.hidden = false;
  filtres.addEventListener('click', ev => {
    const choix = ev.target.closest('button');
    if (!choix) return;
    for (const b of filtres.children) b.setAttribute('aria-pressed', b === choix);
    for (const v of document.querySelectorAll('.video')) v.hidden = !!choix.dataset.deck && !v.dataset.decks.split(' ').includes(choix.dataset.deck);
    for (const g of document.querySelectorAll('.groupe-videos')) g.hidden = !g.querySelector('.video:not([hidden])');
  });
}

// Hors ligne (sw.js) : une copie du site est gardée après la première visite
// ---------- Accueil et quiz : une gerbe d'étoiles, et le poney qui saute ----------
const calme = matchMedia('(prefers-reduced-motion: reduce)');
window.lancerEclats = (ou, n = 16) => {
  if (calme.matches || !ou) return;
  const teintes = ['#ff7d9c', '#ffab6b', '#ffd23f', '#8fe3a4', '#7cc8f5', '#b79af0'];
  if (getComputedStyle(ou).position === 'static') ou.style.position = 'relative';   // le poney de l'accueil est déjà placé : le changer le ferait tomber sous le décor
  for (let i = 0; i < n; i++) {
    const x = document.createElement('span'), a = i / n * 2 * Math.PI, r = 110 + 90 * Math.random();
    x.className = 'eclat'; x.style.cssText = `left:50%;top:40%;--x:${Math.cos(a) * r}px;--y:${Math.sin(a) * r}px`;
    x.innerHTML = `<svg viewBox="-12 -12 24 24"><path d="M0-10 3-3 10-3 5 2 6 9 0 5-6 9-5 2-10-3-3-3Z" fill="${teintes[i % 6]}"/></svg>`;
    x.addEventListener('animationend', () => x.remove());
    ou.append(x);
  }
};
const poney = document.querySelector('.poney');
poney?.addEventListener('click', () => {
  if (calme.matches || poney.classList.contains('saute')) return;
  poney.classList.add('saute');
  lancerEclats(poney);
  setTimeout(() => poney.classList.remove('saute'), 800);
});

if ('serviceWorker' in navigator) addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
// Bouton « Installer » de l'accueil : visible seulement si le navigateur propose l'installation (Chrome, Edge)
const installer = document.querySelector('.installer');
if (installer) addEventListener('beforeinstallprompt', ev => {
  ev.preventDefault();
  installer.hidden = false;
  installer.onclick = () => { installer.hidden = true; ev.prompt(); };
});

// ---------- Recherche sur tout le site : recherche.js (index et fenêtre) n'est chargé qu'au premier besoin ----------
const loupe = document.querySelector('.loupe');
let attenteRecherche;
const chargerRecherche = () => attenteRecherche ??= new Promise((ok, non) => {
  const s = document.createElement('script');
  s.src = ADRESSE_RECHERCHE;
  s.onload = ok;
  s.onerror = () => { attenteRecherche = undefined; s.remove(); non(); };
  document.head.append(s);
});
if (loupe) {
  const ouvrir = () => chargerRecherche().then(() => ouvrirRecherche(), () => { location.href = 'cartes.html'; });
  loupe.hidden = false;
  loupe.addEventListener('click', ouvrir);
  for (const quand of ['pointerenter', 'focus']) loupe.addEventListener(quand, () => chargerRecherche().catch(() => {}), { once: true });
  document.addEventListener('keydown', ev => {   // « / » ouvre la recherche, sauf pendant une saisie
    if (ev.key !== '/' || ev.ctrlKey || ev.metaKey || ev.altKey || ev.target.closest?.('input, textarea, select, [contenteditable]') || document.querySelector('dialog[open]')) return;
    ev.preventDefault();
    ouvrir();
  });
}

// Un lien du sommaire vers une section repliée l'ouvre
function deplier() {
  const cible = document.getElementById(location.hash.slice(1));
  if (cible?.tagName === 'DETAILS') { cible.open = true; cible.scrollIntoView(); }
}
addEventListener('hashchange', deplier);
deplier();
