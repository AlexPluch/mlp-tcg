// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-d9f59534', ATTENTE = 2500;
const FICHIERS = {"index.html":"d20d5ba8","strategie.html":"10d209c0","cartes.html":"bd1aaee2","mentions.html":"0c09d97b","videos.html":"d9040b86","tournoi.html":"2ee52f45","analyse.html":"75229833","partie.html":"b678df46","defi.html":"a5b32e55","quiz.html":"32b73494","collection.html":"4acb08d8","essai.html":"aa07f054","aide-de-jeu.html":"6b9959d8","poney-rainbow-dash.html":"4bfe1ce2","poney-applejack.html":"ef16e6d2","poney-twilight-sparkle.html":"bc4ef6e9","poney-fluttershy.html":"f06f9508","poney-rarity.html":"5e444552","poney-pinkie-pie.html":"20b47f83","poney-presents.html":"040c3315","debuter.html":"bdde80a0","faq.html":"ee16de34","regles.html":"9e6ec96a","meta.html":"f0e5ab2d","competition.html":"d9ecf5c9","starters.html":"f253ea49","stories-scenes.html":"f779cdf5","extensions.html":"413fe77a","ecole.html":"53a9130f","lexique.html":"f258be21","acheter.html":"c7f998cd","raretes.html":"689036e8","ressources.html":"99b1bce9","style.css":"1cf1ac84","site.js":"8ee0fa0f","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"54248d7f","manifest.webmanifest":"cb521cf9"};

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
