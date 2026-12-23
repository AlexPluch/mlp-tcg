// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-d54214bb', ATTENTE = 2500;
const FICHIERS = {"index.html":"db00e3f9","strategie.html":"b6ccab98","cartes.html":"42d26e99","mentions.html":"ff9cc032","videos.html":"70f37b07","tournoi.html":"d1097edb","analyse.html":"d3bf1716","partie.html":"2b86c5ca","defi.html":"1e9e48f7","essai.html":"9ad21b60","aide-de-jeu.html":"d026fb79","poney-rainbow-dash.html":"bdb25cd7","poney-applejack.html":"24f784f1","poney-twilight-sparkle.html":"fec9b159","poney-fluttershy.html":"dca209b1","poney-rarity.html":"3f1c3d3d","poney-pinkie-pie.html":"0db35c6b","poney-presents.html":"fac207a4","debuter.html":"6efcea4f","faq.html":"6f665388","regles.html":"440e814e","lexique.html":"acd54f93","meta.html":"72e9b1a1","competition.html":"eb2a7449","starters.html":"50894c52","acheter.html":"5ec28db0","raretes.html":"9dd12960","stories-scenes.html":"0e693a34","extensions.html":"8cbfe031","ressources.html":"862fa8cf","ecole.html":"6d6ac51c","style.css":"bc1b24d5","site.js":"471365cd","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"9f599303","outil-partie.js":"ef40f1ea","outil-defi.js":"2b1e4d7b","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manifest.webmanifest":"a5f8c8cc"};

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
