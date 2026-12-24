// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-a26af47d', ATTENTE = 2500;
const FICHIERS = {"index.html":"ac2c9be4","strategie.html":"5a39f53f","cartes.html":"a8882134","mentions.html":"e76b3fc6","videos.html":"48860536","tournoi.html":"3326f7f7","analyse.html":"6804de7b","partie.html":"408fc4ed","defi.html":"f82e1045","quiz.html":"21f4e5d6","collection.html":"6767417d","essai.html":"d46b24bf","aide-de-jeu.html":"14ac50e0","poney-rainbow-dash.html":"7ca43223","poney-applejack.html":"4fdc6d0b","poney-twilight-sparkle.html":"678c4dcb","poney-fluttershy.html":"ac432f80","poney-rarity.html":"2fb8255b","poney-pinkie-pie.html":"f65bc76c","poney-presents.html":"f84c82ba","debuter.html":"b0a3475d","faq.html":"1ce5b664","regles.html":"46f76e95","meta.html":"bcc4da4f","competition.html":"aaad3d6b","starters.html":"a1927643","stories-scenes.html":"48478f59","extensions.html":"09071769","ecole.html":"2dfdf044","lexique.html":"f258be21","acheter.html":"c7f998cd","raretes.html":"689036e8","ressources.html":"99b1bce9","style.css":"2b22b414","site.js":"be90e280","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"63c681f5","manifest.webmanifest":"cb521cf9"};

self.addEventListener('install', ev => {
  self.skipWaiting();
  // l'empreinte dans l'adresse évite de recevoir une vieille copie du serveur ; on range sous l'adresse simple
  ev.waitUntil(caches.open(VERSION).then(c => Promise.all(Object.entries(FICHIERS).map(async ([f, h]) => {
    const r = await fetch(`${f}?h=${h}`, { cache: 'reload' });
    if (!r.ok) throw new Error(`${f} : ${r.status}`);
    await c.put(f, r);
  }))));
});

self.addEventListener('activate', ev => {
  ev.waitUntil(caches.keys().then(l => Promise.all(l.filter(n => n.startsWith('mlp-') && n !== VERSION).map(n => caches.delete(n)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', ev => {
  const u = new URL(ev.request.url), base = new URL('./', self.location).pathname;
  if (ev.request.method !== 'GET' || u.origin !== self.location.origin || !u.pathname.startsWith(base)) return;
  const f = u.pathname.slice(base.length) || 'index.html';
  if (!(f in FICHIERS)) return;                                   // vidéos, plan du site : le navigateur s'en occupe
  const copie = () => caches.open(VERSION).then(c => c.match(f));
  const v = u.searchParams.get('v');
  if (v && v === FICHIERS[f]) { ev.respondWith(copie().then(r => r || fetch(ev.request))); return; }   // style ou script de cette version exacte
  const reseau = fetch(ev.request);
  ev.respondWith(Promise.race([reseau.catch(() => null), new Promise(r => setTimeout(r, ATTENTE, null))])
    .then(async r => r && r.status < 500 ? r : await copie() || reseau));
});
