// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-6ba95789', ATTENTE = 2500;
const FICHIERS = {"index.html":"acfda643","strategie.html":"dd280f1b","cartes.html":"40db84c6","mentions.html":"04081c5c","a-propos.html":"f1be74bf","actualites.html":"a0010dbc","videos.html":"dc4f4d9f","tournoi.html":"5d1e9da6","analyse.html":"664fd7c7","partie.html":"37d51d3c","defi.html":"fd096f18","quiz.html":"2de689d2","collection.html":"7955416c","premiere-partie.html":"27f99588","essai.html":"6e8fa223","aide-de-jeu.html":"889550c7","poney-rainbow-dash.html":"5c6ea486","poney-applejack.html":"f52a64f7","poney-twilight-sparkle.html":"12e1dbaa","poney-fluttershy.html":"91b07ba9","poney-rarity.html":"2539560b","poney-pinkie-pie.html":"feb4a318","poney-presents.html":"59aab54b","debuter.html":"92a51828","faq.html":"24c9f8e0","regles.html":"d7be19f3","meta.html":"7cb767fe","competition.html":"2daa0d5e","starters.html":"8f288f35","stories-scenes.html":"a8da4b36","extensions.html":"fb045477","cartes-kayou.html":"347b8a9c","ecole.html":"2379a9bc","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"273caf06","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","outil-premiere-partie.js":"d9a2eb49","icone-192.png":"f1f606b7","icone-512.png":"06cf2036","icone-96.png":"38bdd64f","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"64f1a6ae","manifest.webmanifest":"9949bf4a"};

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
