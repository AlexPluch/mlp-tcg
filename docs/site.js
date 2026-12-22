// Généré par site.py : ne pas modifier à la main.
const cartes = [...document.querySelectorAll('.carte')].filter(c => c.querySelector('.visuel a img'));
const apercu = document.createElement('dialog');
apercu.id = 'apercu';
apercu.setAttribute('aria-label', 'Carte en grand');
apercu.innerHTML = `<img alt=""><p class="nom"></p><p class="num"></p><p class="effet"></p>
<div class="commandes"><button type="button" data-pas="-1" aria-label="Carte précédente">←</button>
<a target="_blank" rel="noopener">Fiche PonyRec</a>
<button type="button" data-pas="1" aria-label="Carte suivante">→</button>
<button type="button" data-fermer>Fermer</button></div>`;
document.body.append(apercu);
let position = 0;

function montrer(i) {
  position = (i + cartes.length) % cartes.length;
  const carte = cartes[position], image = carte.querySelector('img'), grande = apercu.querySelector('img');
  grande.src = image.src;
  grande.alt = image.alt;
  for (const classe of ['nom', 'num', 'effet'])
    apercu.querySelector('.' + classe).textContent = carte.querySelector('.' + classe)?.textContent ?? '';
  apercu.querySelector('a').href = carte.querySelector('.visuel a').href;
  // les deux voisines sont chargées d'avance : les flèches répondent tout de suite
  for (const pas of [1, -1]) new Image().src = cartes[(position + pas + cartes.length) % cartes.length].querySelector('img').src;
}

cartes.forEach((carte, i) => carte.querySelector('.visuel a').addEventListener('click', ev => {
  if (ev.ctrlKey || ev.metaKey || ev.shiftKey) return;   // Ctrl+clic ouvre toujours PonyRec
  ev.preventDefault();
  montrer(i);
  apercu.showModal();
}));
apercu.addEventListener('click', ev => {
  const bouton = ev.target.closest('button');
  if (bouton?.dataset.pas) montrer(position + Number(bouton.dataset.pas));
  else if (bouton || ev.target === apercu) apercu.close();   // bouton Fermer, ou clic hors de la fenêtre
});
apercu.addEventListener('keydown', ev => {
  if (ev.key === 'ArrowLeft') montrer(position - 1);
  if (ev.key === 'ArrowRight') montrer(position + 1);
});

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

for (const bouton of document.querySelectorAll('.imprimer')) {
  bouton.hidden = false;
  bouton.addEventListener('click', () => print());
}

// Page « Cartes en français » : filtre les lignes par nom, numéro ou effet, sans tenir compte des accents
const recherche = document.querySelector('.recherche');
if (recherche) {
  const simple = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const lignes = [...document.querySelectorAll('.cartes-texte tbody tr')].map(tr => [tr, simple(tr.textContent)]);
  const champ = recherche.querySelector('input'), compte = recherche.querySelector('output');
  recherche.hidden = false;
  recherche.addEventListener('submit', ev => ev.preventDefault());
  champ.addEventListener('input', () => {
    const mots = simple(champ.value).split(/\s+/).filter(Boolean);
    let n = 0;
    for (const [tr, texte] of lignes) { tr.hidden = !mots.every(m => texte.includes(m)); n += !tr.hidden; }
    for (const s of document.querySelectorAll('.groupe-cartes')) s.hidden = !s.querySelector('tbody tr:not([hidden])');
    compte.textContent = mots.length ? `${n} carte${n > 1 ? 's' : ''}` : '';
  });
}

// Page Vidéos : le lecteur YouTube n'est chargé qu'au clic ; les minutages le lancent au bon moment
function lire(bloc, debut) {
  const cadre = document.createElement('iframe');
  cadre.src = `https://www.youtube-nocookie.com/embed/${bloc.dataset.video}?autoplay=1&rel=0&start=${debut}`;
  cadre.title = bloc.querySelector('h3').textContent;
  cadre.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
  cadre.allowFullscreen = true;
  cadre.referrerPolicy = 'strict-origin-when-cross-origin';   // YouTube refuse un lecteur sans origine
  bloc.querySelector('.affiche, iframe').replaceWith(cadre);
  cadre.focus();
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
if ('serviceWorker' in navigator) addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
// Bouton « Installer » de l'accueil : visible seulement si le navigateur propose l'installation (Chrome, Edge)
const installer = document.querySelector('.installer');
if (installer) addEventListener('beforeinstallprompt', ev => {
  ev.preventDefault();
  installer.hidden = false;
  installer.onclick = () => { installer.hidden = true; ev.prompt(); };
});

// Un lien du sommaire vers une section repliée l'ouvre
function deplier() {
  const cible = document.getElementById(location.hash.slice(1));
  if (cible?.tagName === 'DETAILS') { cible.open = true; cible.scrollIntoView(); }
}
addEventListener('hashchange', deplier);
deplier();
