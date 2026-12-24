// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-22153d71', ATTENTE = 2500;
const FICHIERS = {"index.html":"7444211e","strategie.html":"5e5a6a8d","cartes.html":"f17cfb76","mentions.html":"94be274f","videos.html":"d13d5dca","tournoi.html":"07690f15","analyse.html":"380d5eec","partie.html":"89ce6296","defi.html":"a6d752dc","quiz.html":"500178cd","collection.html":"6e67fe03","essai.html":"1d2225ef","aide-de-jeu.html":"bf136437","poney-rainbow-dash.html":"eb1e3b88","poney-applejack.html":"28bed713","poney-twilight-sparkle.html":"afa00e8b","poney-fluttershy.html":"c9e47b1a","poney-rarity.html":"a7c8ef37","poney-pinkie-pie.html":"1d5d89f5","poney-presents.html":"beb9f36a","debuter.html":"7177dc83","faq.html":"12b96e8e","regles.html":"3fcfe0db","meta.html":"bc590170","competition.html":"9b12260a","starters.html":"6b59a519","stories-scenes.html":"e5c5d429","extensions.html":"a99105e6","cartes-kayou.html":"761f5ca4","ecole.html":"9458d1d0","lexique.html":"f258be21","acheter.html":"c7f998cd","raretes.html":"689036e8","ressources.html":"99b1bce9","style.css":"5c63cbbc","site.js":"3642bbb2","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"e0cfb65c","manifest.webmanifest":"cb521cf9"};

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
