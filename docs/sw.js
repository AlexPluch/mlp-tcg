// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-aa572abf', ATTENTE = 2500;
const FICHIERS = {"index.html":"4b8e6378","strategie.html":"e2c254eb","cartes.html":"42865547","mentions.html":"90f55348","videos.html":"dec1d684","tournoi.html":"92535af3","analyse.html":"4f5cf842","partie.html":"d39ee025","defi.html":"85e26ca8","essai.html":"e5ea1900","aide-de-jeu.html":"0e003241","poney-rainbow-dash.html":"e9653a50","poney-applejack.html":"302dbd89","poney-twilight-sparkle.html":"cc2f37a9","poney-fluttershy.html":"bd3a2bb1","poney-rarity.html":"530b2be8","poney-pinkie-pie.html":"1883f929","poney-presents.html":"4dc5cb1d","debuter.html":"3caab66a","faq.html":"9a634680","regles.html":"1d411d13","lexique.html":"1f6527ce","meta.html":"0a3ff3c3","competition.html":"912b34dc","starters.html":"8e6ab30f","acheter.html":"3e3876d2","raretes.html":"333098f2","stories-scenes.html":"224b80ef","extensions.html":"eecfb242","ressources.html":"43fd4ef6","ecole.html":"d5493785","style.css":"9b54978e","site.js":"54afb029","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"2b1e4d7b","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manifest.webmanifest":"a5f8c8cc"};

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
