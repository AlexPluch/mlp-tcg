// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-6ab5d210', ATTENTE = 2500;
const FICHIERS = {"index.html":"c1be3df1","strategie.html":"09c90698","cartes.html":"61c01efc","mentions.html":"3b6f97ae","videos.html":"18e51745","tournoi.html":"cf0ac5c0","analyse.html":"52238d62","partie.html":"068c7e7c","defi.html":"579b17aa","quiz.html":"cdb1464c","collection.html":"5847d545","essai.html":"464d1189","aide-de-jeu.html":"fab45e4e","poney-rainbow-dash.html":"293e4a37","poney-applejack.html":"5fa0e4d5","poney-twilight-sparkle.html":"7f9497bc","poney-fluttershy.html":"9107b522","poney-rarity.html":"11a65927","poney-pinkie-pie.html":"0e6b2542","poney-presents.html":"0d32c050","debuter.html":"5afc0eb9","faq.html":"fe363bf1","regles.html":"a8f26fae","meta.html":"6917a701","competition.html":"ae8709d1","starters.html":"9603cf38","stories-scenes.html":"269addd8","extensions.html":"30da03c4","cartes-kayou.html":"162e48e3","ecole.html":"87024cb4","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"5c63cbbc","site.js":"3642bbb2","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"4e90d9ce","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"5d907d09","manifest.webmanifest":"5636614d"};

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
