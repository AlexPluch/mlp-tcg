// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-4145d899', ATTENTE = 2500;
const FICHIERS = {"index.html":"69ba0645","strategie.html":"877843ea","cartes.html":"0f4c68f8","mentions.html":"17d473d8","videos.html":"fe6eb1e4","tournoi.html":"df5b274e","analyse.html":"b11d97bb","partie.html":"f982c934","defi.html":"1e72027c","quiz.html":"6b98b3f2","collection.html":"c09d18ff","essai.html":"a80fea68","aide-de-jeu.html":"aeb17622","poney-rainbow-dash.html":"cb0aeff0","poney-applejack.html":"cbdb1575","poney-twilight-sparkle.html":"89354f41","poney-fluttershy.html":"302bdc74","poney-rarity.html":"210274f5","poney-pinkie-pie.html":"f2736230","poney-presents.html":"62876036","debuter.html":"3ca8a232","faq.html":"373697e3","regles.html":"8d9d869c","lexique.html":"23632a4e","meta.html":"dbc95f4a","competition.html":"1a74d9b5","starters.html":"7c05c96e","acheter.html":"fa04c88c","raretes.html":"9274490c","stories-scenes.html":"7c04e430","extensions.html":"6dbeb8a8","ressources.html":"02de9ba0","ecole.html":"0768bbe3","style.css":"8cf04a6a","site.js":"6cf3c447","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","manifest.webmanifest":"cb521cf9"};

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
