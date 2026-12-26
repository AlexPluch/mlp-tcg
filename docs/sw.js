// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-0fb5c49f', ATTENTE = 2500;
const FICHIERS = {"index.html":"609049ab","strategie.html":"37ab3422","cartes.html":"7b5565ba","mentions.html":"52f42ca4","a-propos.html":"f6050860","videos.html":"a6961a50","tournoi.html":"a6951ce8","analyse.html":"9cbfbda1","partie.html":"a0c600d3","defi.html":"5cbf3af2","quiz.html":"5dcdc842","collection.html":"a66d4fb9","essai.html":"db8f7e45","aide-de-jeu.html":"8773b77f","poney-rainbow-dash.html":"789a9739","poney-applejack.html":"bb934138","poney-twilight-sparkle.html":"ec8a96a7","poney-fluttershy.html":"d6e5a70e","poney-rarity.html":"1bddc3c7","poney-pinkie-pie.html":"ca2381d3","poney-presents.html":"06072823","debuter.html":"0f1978f9","faq.html":"25fa9734","regles.html":"063c34d5","meta.html":"da7b31b7","competition.html":"bb0008f0","starters.html":"87364eea","stories-scenes.html":"97783fed","extensions.html":"be193056","cartes-kayou.html":"a707b36c","ecole.html":"be38e214","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"8620b380","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"4e90d9ce","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"c83dab82","manifest.webmanifest":"5636614d"};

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
