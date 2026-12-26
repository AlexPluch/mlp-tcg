// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-579ce351', ATTENTE = 2500;
const FICHIERS = {"index.html":"0620ffea","strategie.html":"9d0546a3","cartes.html":"ab5edf17","mentions.html":"5f220743","a-propos.html":"e90dd82d","videos.html":"6ec85581","tournoi.html":"382db4df","analyse.html":"c987b41e","partie.html":"7e684904","defi.html":"9b7ef7b9","quiz.html":"160b7808","collection.html":"718682ab","essai.html":"70639749","aide-de-jeu.html":"a2074ab4","poney-rainbow-dash.html":"4decc6c9","poney-applejack.html":"84bcdab9","poney-twilight-sparkle.html":"91bedb96","poney-fluttershy.html":"60c33491","poney-rarity.html":"d0557e11","poney-pinkie-pie.html":"081ad64a","poney-presents.html":"52382007","debuter.html":"bbaea16f","faq.html":"27d39b0b","regles.html":"9c53e716","meta.html":"c6717a87","competition.html":"34d72ef2","starters.html":"db714af7","stories-scenes.html":"2ad5e958","extensions.html":"516f9cac","cartes-kayou.html":"32993a71","ecole.html":"f573e02d","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"390f921a","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"4e90d9ce","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"7cb2fad0","manifest.webmanifest":"5636614d"};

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
