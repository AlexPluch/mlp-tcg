// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-39294c8a', ATTENTE = 2500;
const FICHIERS = {"index.html":"a7052acd","strategie.html":"972485b5","cartes.html":"57f506e8","mentions.html":"4497eb35","videos.html":"e877498a","tournoi.html":"a83d2d7a","analyse.html":"51848703","partie.html":"b00b16cf","defi.html":"48a6e8ae","quiz.html":"d57fe7d7","essai.html":"2acb1520","aide-de-jeu.html":"d9283792","poney-rainbow-dash.html":"52d4e7ed","poney-applejack.html":"6fe0cf97","poney-twilight-sparkle.html":"2ea26624","poney-fluttershy.html":"1e73887e","poney-rarity.html":"3c5a0e41","poney-pinkie-pie.html":"889bdda6","poney-presents.html":"cd38a57c","debuter.html":"b48855d3","faq.html":"4da17770","regles.html":"af58302b","lexique.html":"09aabd4d","meta.html":"ddec36d0","competition.html":"1931de9c","starters.html":"01a369cb","acheter.html":"745fa200","raretes.html":"5c32f183","stories-scenes.html":"e2129ce8","extensions.html":"3d251645","ressources.html":"55ce17cd","ecole.html":"5cc42eb1","style.css":"9c64e54d","site.js":"ac6bce4a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"2b1e4d7b","outil-quiz.js":"d3ff0f49","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","manifest.webmanifest":"cb521cf9"};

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
