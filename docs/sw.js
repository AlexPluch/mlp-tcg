// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-7870513c', ATTENTE = 2500;
const FICHIERS = {"index.html":"b981df4d","strategie.html":"5ab46407","cartes.html":"5fdb13a8","mentions.html":"3c3b82e9","a-propos.html":"43343544","actualites.html":"967b5fcf","videos.html":"b0deed9c","tournoi.html":"ca102350","analyse.html":"c2d224ae","partie.html":"e0330b82","defi.html":"a2cc9ebc","quiz.html":"0b579c14","collection.html":"4a7a6553","premiere-partie.html":"676e2327","essai.html":"7daf69e7","aide-de-jeu.html":"91a7e8ae","poney-rainbow-dash.html":"f7d9f305","poney-applejack.html":"9f29685e","poney-twilight-sparkle.html":"173abc71","poney-fluttershy.html":"1f519815","poney-rarity.html":"afb8677e","poney-pinkie-pie.html":"832c12fa","poney-presents.html":"0af3b4d1","debuter.html":"b3697421","faq.html":"ec6517ed","regles.html":"96ab5670","meta.html":"af9fd2e3","competition.html":"b659156f","starters.html":"86358183","stories-scenes.html":"3b88720d","extensions.html":"18a7fb8e","cartes-kayou.html":"4c61eb5d","ecole.html":"03345f5f","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"273caf06","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","outil-premiere-partie.js":"d9a2eb49","icone-192.png":"f1f606b7","icone-512.png":"06cf2036","icone-96.png":"38bdd64f","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"1aa5f618","manifest.webmanifest":"9949bf4a"};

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
