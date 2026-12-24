// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-1dd94584', ATTENTE = 2500;
const FICHIERS = {"index.html":"71763bab","strategie.html":"1650c9cd","cartes.html":"45276b3f","mentions.html":"c6a93a89","videos.html":"dcf0ab05","tournoi.html":"36d43a3c","analyse.html":"d979c456","partie.html":"8a2788e0","defi.html":"d9a97f15","quiz.html":"a20ef764","collection.html":"ca3fed09","essai.html":"551fcbb1","aide-de-jeu.html":"c2992ffa","poney-rainbow-dash.html":"afaeeaa3","poney-applejack.html":"42ba217e","poney-twilight-sparkle.html":"27d9a096","poney-fluttershy.html":"fa7b5a40","poney-rarity.html":"d093cf0a","poney-pinkie-pie.html":"53f48e16","poney-presents.html":"70bf53fd","debuter.html":"3968c0e9","faq.html":"89d47c84","regles.html":"bd13bd8c","meta.html":"25265ef7","competition.html":"3675ad1e","starters.html":"60860b01","stories-scenes.html":"e72000d8","extensions.html":"38f7c674","ecole.html":"82a597bc","lexique.html":"59d3618e","acheter.html":"2bbe48a3","raretes.html":"24508614","ressources.html":"5070ef2b","style.css":"2b22b414","site.js":"be90e280","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"a6556429","manifest.webmanifest":"cb521cf9"};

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
