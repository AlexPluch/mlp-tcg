// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-90cd1d15', ATTENTE = 2500;
const FICHIERS = {"index.html":"5d4f56c6","strategie.html":"8caa7def","cartes.html":"7364b7e0","mentions.html":"12910921","a-propos.html":"b41bc9e1","actualites.html":"500f20cc","videos.html":"d6fd40e8","tournoi.html":"34d5ba06","analyse.html":"43ebf675","partie.html":"5ddbe226","defi.html":"f35b1b19","quiz.html":"75d6b06c","collection.html":"3260c2de","premiere-partie.html":"78a4b22b","essai.html":"13cae938","aide-de-jeu.html":"7c8b2288","poney-rainbow-dash.html":"88f3063d","poney-applejack.html":"516c29b9","poney-twilight-sparkle.html":"be13ca93","poney-fluttershy.html":"7c0c7d42","poney-rarity.html":"c2a0f36f","poney-pinkie-pie.html":"229c5105","poney-presents.html":"93c5d17d","debuter.html":"422fe635","faq.html":"fe6f26f8","regles.html":"fdb169d4","meta.html":"1f626216","competition.html":"45df27b3","starters.html":"98cd2496","stories-scenes.html":"ceb1f61c","extensions.html":"0110d191","cartes-kayou.html":"ede02f9b","ecole.html":"ea837604","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"3d96ff60","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","outil-premiere-partie.js":"d9a2eb49","icone-192.png":"f1f606b7","icone-512.png":"06cf2036","icone-96.png":"38bdd64f","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"6f70d391","manifest.webmanifest":"9949bf4a"};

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
