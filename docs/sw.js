// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-70efda1a', ATTENTE = 2500;
const FICHIERS = {"index.html":"886ea133","strategie.html":"44f7e185","cartes.html":"aab90d6d","mentions.html":"c5bd754a","a-propos.html":"83406263","videos.html":"c1d01e73","tournoi.html":"05a3fc76","analyse.html":"2e6d9944","partie.html":"daa9a85f","defi.html":"59c96b66","quiz.html":"976b1892","collection.html":"9e8b1443","essai.html":"97aa3831","aide-de-jeu.html":"6fcd4882","poney-rainbow-dash.html":"22138ef7","poney-applejack.html":"4de39ea2","poney-twilight-sparkle.html":"4fd2055d","poney-fluttershy.html":"4d5ecb94","poney-rarity.html":"10674ed2","poney-pinkie-pie.html":"de286b0e","poney-presents.html":"e37bd8ee","debuter.html":"84f5545f","faq.html":"ce30cfe9","regles.html":"c9345f9a","meta.html":"72e1b9f7","competition.html":"7dd94d25","starters.html":"8a6b35fa","stories-scenes.html":"94c87893","extensions.html":"6f8176bc","cartes-kayou.html":"2b340189","ecole.html":"73645630","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"390f921a","site.js":"955b5000","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"4e90d9ce","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"5db46ff4","manifest.webmanifest":"5636614d"};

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
