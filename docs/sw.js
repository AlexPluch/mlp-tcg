// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-00312e5c', ATTENTE = 2500;
const FICHIERS = {"index.html":"57ce75d6","strategie.html":"009e95d0","cartes.html":"8eabe53c","mentions.html":"a38538fc","videos.html":"652f6347","tournoi.html":"45cda936","analyse.html":"5687eb5b","partie.html":"7dc48c44","defi.html":"96349969","quiz.html":"470b2e53","collection.html":"a79ca494","essai.html":"62251da1","aide-de-jeu.html":"a67072f2","poney-rainbow-dash.html":"28b29406","poney-applejack.html":"ee48ef67","poney-twilight-sparkle.html":"0ddfc120","poney-fluttershy.html":"6452694a","poney-rarity.html":"80c32f1f","poney-pinkie-pie.html":"c19c42e6","poney-presents.html":"fe48fe6a","debuter.html":"f47aa1f3","faq.html":"7cdb45a9","regles.html":"8034cabf","meta.html":"4916d8e4","competition.html":"811beb16","starters.html":"622d4943","stories-scenes.html":"2d8577d2","extensions.html":"205c7932","ecole.html":"2b2c7cc2","lexique.html":"f258be21","acheter.html":"c7f998cd","raretes.html":"689036e8","ressources.html":"99b1bce9","style.css":"2b22b414","site.js":"be90e280","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"a6556429","manifest.webmanifest":"cb521cf9"};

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
