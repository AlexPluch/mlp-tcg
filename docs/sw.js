// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-fe5c9d52', ATTENTE = 2500;
const FICHIERS = {"index.html":"3c3926d6","strategie.html":"be3fc482","cartes.html":"b5ee366b","mentions.html":"9b5e4c62","videos.html":"cfdeed54","tournoi.html":"639811d9","analyse.html":"da566797","partie.html":"f8344716","defi.html":"ddbe10d4","quiz.html":"7180cc16","collection.html":"1e811333","essai.html":"87a4ff3f","aide-de-jeu.html":"d313fdc4","poney-rainbow-dash.html":"2acafb16","poney-applejack.html":"ca6ad99a","poney-twilight-sparkle.html":"f4a03ef0","poney-fluttershy.html":"8a4e2995","poney-rarity.html":"a3bdc938","poney-pinkie-pie.html":"71102197","poney-presents.html":"6001757a","debuter.html":"a9952a3e","faq.html":"60173c2e","regles.html":"4abb5271","meta.html":"a8e739b8","competition.html":"6b160263","starters.html":"c1e49e78","stories-scenes.html":"bd8e8890","extensions.html":"ede6301c","cartes-kayou.html":"6ad61509","ecole.html":"add7b826","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"48fde3e7","site.js":"3642bbb2","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"4e90d9ce","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"5d907d09","manifest.webmanifest":"5636614d"};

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
