// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-385cd503', ATTENTE = 2500;
const FICHIERS = {"index.html":"0f5427dd","strategie.html":"a0bf2af0","cartes.html":"b9475740","mentions.html":"9978dd05","a-propos.html":"aae52da4","actualites.html":"c6c95a18","videos.html":"7518616d","tournoi.html":"5cf06c9c","analyse.html":"1da8ff20","partie.html":"832e773a","defi.html":"872109ac","quiz.html":"79f918bb","collection.html":"61c38c74","premiere-partie.html":"b6b7ece5","essai.html":"8401db00","aide-de-jeu.html":"af2f92fc","poney-rainbow-dash.html":"f5abe1f6","poney-applejack.html":"9ac99ffd","poney-twilight-sparkle.html":"1245d5c4","poney-fluttershy.html":"751b5be4","poney-rarity.html":"31dd78d7","poney-pinkie-pie.html":"54509226","poney-presents.html":"d2b0fb21","debuter.html":"82c278cc","faq.html":"921ae585","regles.html":"379d4e45","meta.html":"49e5c53d","competition.html":"8be86aa5","starters.html":"f76f376b","stories-scenes.html":"d66c4cc8","extensions.html":"639dfaae","cartes-kayou.html":"f5de7e6c","ecole.html":"54274dec","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"3d96ff60","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","outil-premiere-partie.js":"70f4f11f","icone-192.png":"f1f606b7","icone-512.png":"06cf2036","icone-96.png":"38bdd64f","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"5bb90cf7","manifest.webmanifest":"9949bf4a"};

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
