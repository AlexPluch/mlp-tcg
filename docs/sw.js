// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-11b14b2c', ATTENTE = 2500;
const FICHIERS = {"index.html":"59a3cfb7","strategie.html":"eadf22ad","cartes.html":"a42e4d48","mentions.html":"4c97425f","a-propos.html":"a60a59b7","videos.html":"379db83d","tournoi.html":"14082a89","analyse.html":"2a1c8e95","partie.html":"e84ce479","defi.html":"74d1603b","quiz.html":"7bb3db0e","collection.html":"b0a8bae1","essai.html":"23dded16","aide-de-jeu.html":"d19b5348","poney-rainbow-dash.html":"f5a24cf7","poney-applejack.html":"985f650f","poney-twilight-sparkle.html":"7dd356b9","poney-fluttershy.html":"814a882e","poney-rarity.html":"ad5c7b0b","poney-pinkie-pie.html":"6b6a4148","poney-presents.html":"89bbb3ad","debuter.html":"d45c0716","faq.html":"0e5888bc","regles.html":"904b6c2f","meta.html":"11eb8e4f","competition.html":"f96f3130","starters.html":"0102cbd5","stories-scenes.html":"64688b04","extensions.html":"3d0b2466","cartes-kayou.html":"decd5d82","ecole.html":"6e624afd","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"390f921a","site.js":"955b5000","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"4e90d9ce","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"14c2f5c5","manifest.webmanifest":"5636614d"};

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
