// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-35d52628', ATTENTE = 2500;
const FICHIERS = {"index.html":"0779eacf","strategie.html":"0686c141","cartes.html":"946f0f8b","mentions.html":"0bdc589c","a-propos.html":"e15a6ae1","videos.html":"19596156","tournoi.html":"e5e02d27","analyse.html":"b4d035c6","partie.html":"73687ccd","defi.html":"5e9a0cd2","quiz.html":"2272ea6c","collection.html":"c0691591","essai.html":"94a1e5ba","aide-de-jeu.html":"bef503b3","poney-rainbow-dash.html":"58902160","poney-applejack.html":"5c1e42c5","poney-twilight-sparkle.html":"404c55d4","poney-fluttershy.html":"f8fedc36","poney-rarity.html":"a09fd79f","poney-pinkie-pie.html":"33c5b2a8","poney-presents.html":"873eff07","debuter.html":"8d968dcb","faq.html":"1898e6ff","regles.html":"4770deef","meta.html":"7d0502ea","competition.html":"30a223a4","starters.html":"70e16777","stories-scenes.html":"1dfe5502","extensions.html":"09d3851b","cartes-kayou.html":"aad803a9","ecole.html":"7e958d85","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"2594ac7a","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"69654bb8","manifest.webmanifest":"5636614d"};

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
