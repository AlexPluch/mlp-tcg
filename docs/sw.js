// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-4cea4b9b', ATTENTE = 2500;
const FICHIERS = {"index.html":"08ebd9c1","strategie.html":"f8ce7ef4","cartes.html":"bfc55a97","mentions.html":"4df8bd92","a-propos.html":"605b93d0","actualites.html":"fb773171","videos.html":"2fe44d9e","tournoi.html":"1a8e8100","analyse.html":"41e8a95b","partie.html":"19f54681","defi.html":"03f051c5","quiz.html":"35396d73","collection.html":"1f3d1604","premiere-partie.html":"dfd3ca17","essai.html":"2d0b9d58","aide-de-jeu.html":"b7779421","poney-rainbow-dash.html":"9370f854","poney-applejack.html":"77c2640a","poney-twilight-sparkle.html":"6f81483d","poney-fluttershy.html":"da889d06","poney-rarity.html":"e2c668e6","poney-pinkie-pie.html":"10eaab6a","poney-presents.html":"0acd550c","debuter.html":"0f32261a","faq.html":"d6e69398","regles.html":"a3ce2de8","meta.html":"be5e87f9","competition.html":"e91dfd3f","starters.html":"ae6dbb04","stories-scenes.html":"16de8493","extensions.html":"02752a78","cartes-kayou.html":"633af432","ecole.html":"4a5a117e","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"3d96ff60","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","outil-premiere-partie.js":"70f4f11f","icone-192.png":"f1f606b7","icone-512.png":"06cf2036","icone-96.png":"38bdd64f","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"609ea3b4","manifest.webmanifest":"9949bf4a"};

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
