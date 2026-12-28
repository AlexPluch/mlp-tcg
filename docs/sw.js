// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-459e9d60', ATTENTE = 2500;
const FICHIERS = {"index.html":"40c92980","strategie.html":"0f9d0803","cartes.html":"52cd2fb2","mentions.html":"33ae5ce7","a-propos.html":"48bd9d85","videos.html":"a907f3a1","tournoi.html":"3afc566c","analyse.html":"1e88f7e5","partie.html":"dacfe31d","defi.html":"ba04d7b7","quiz.html":"8a6489c7","collection.html":"5360651c","essai.html":"e0575831","aide-de-jeu.html":"1939ab5e","poney-rainbow-dash.html":"afb9f282","poney-applejack.html":"16f808b1","poney-twilight-sparkle.html":"0ac3d694","poney-fluttershy.html":"fc61b9c1","poney-rarity.html":"ef577c78","poney-pinkie-pie.html":"65d5590d","poney-presents.html":"aeba476a","debuter.html":"dbbc9574","faq.html":"a7e3fa8c","regles.html":"6bdc39ec","meta.html":"5895dac5","competition.html":"8b79c691","starters.html":"1d14d26a","stories-scenes.html":"f69a7817","extensions.html":"ca508bd8","cartes-kayou.html":"e283ba21","ecole.html":"bda9d67d","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"f7df7fbb","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"8e711ed3","manifest.webmanifest":"9949bf4a"};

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
