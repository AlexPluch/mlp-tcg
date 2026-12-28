// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-9e581158', ATTENTE = 2500;
const FICHIERS = {"index.html":"79128e65","strategie.html":"d3d60b31","cartes.html":"9bb2f2a2","mentions.html":"017d7d67","a-propos.html":"5136d8ad","videos.html":"16ad2d75","tournoi.html":"5814a4b8","analyse.html":"73e33e0b","partie.html":"6c4d8690","defi.html":"33c97116","quiz.html":"eb834d45","collection.html":"2cf0bf23","premiere-partie.html":"14af89f0","essai.html":"808622d0","aide-de-jeu.html":"b35cf465","poney-rainbow-dash.html":"5300cb3c","poney-applejack.html":"9854676f","poney-twilight-sparkle.html":"d1e55781","poney-fluttershy.html":"39d9f5b5","poney-rarity.html":"c3cb1cbb","poney-pinkie-pie.html":"f785a7a3","poney-presents.html":"31aedafb","debuter.html":"b904c54b","faq.html":"65a9fb4f","regles.html":"f2054f45","meta.html":"36b9fd83","competition.html":"dceda7f8","starters.html":"2083c1d6","stories-scenes.html":"aa9ac02f","extensions.html":"5a61d5af","cartes-kayou.html":"d422fcf3","ecole.html":"dd47fec1","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"f7df7fbb","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","outil-premiere-partie.js":"70f4f11f","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"fdb265cd","manifest.webmanifest":"9949bf4a"};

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
