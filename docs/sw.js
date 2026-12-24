// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-08b63933', ATTENTE = 2500;
const FICHIERS = {"index.html":"7a6de5e6","strategie.html":"1ca0176f","cartes.html":"2e439b3b","mentions.html":"ffb4d83a","videos.html":"acfcc8a6","tournoi.html":"6cfb9f2e","analyse.html":"4206930b","partie.html":"ae1b0e78","defi.html":"6a06ada4","quiz.html":"e247e9ca","collection.html":"7b9eacfc","essai.html":"683c1304","aide-de-jeu.html":"4f154703","poney-rainbow-dash.html":"e8ab8bc5","poney-applejack.html":"af89596d","poney-twilight-sparkle.html":"369e3e74","poney-fluttershy.html":"779f940e","poney-rarity.html":"63aab4be","poney-pinkie-pie.html":"92a40fb7","poney-presents.html":"9fe5ab43","debuter.html":"73cf4bf9","faq.html":"521c92a1","regles.html":"a73a0f74","meta.html":"3eb4cedc","competition.html":"7e7023e7","starters.html":"156c7522","stories-scenes.html":"806746c0","extensions.html":"58d6e3a3","ecole.html":"8a76a025","lexique.html":"59d3618e","acheter.html":"2bbe48a3","raretes.html":"24508614","ressources.html":"5070ef2b","style.css":"dd497fca","site.js":"6cf3c447","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","manifest.webmanifest":"cb521cf9"};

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
