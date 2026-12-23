// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-1794a82b', ATTENTE = 2500;
const FICHIERS = {"index.html":"e7f7184a","strategie.html":"1b82bea0","cartes.html":"9e9f7fb7","mentions.html":"e32bbdb4","videos.html":"216bdcac","tournoi.html":"3f185aab","analyse.html":"ed9f4a87","partie.html":"f5cce7fc","defi.html":"787be746","essai.html":"f6b09e66","aide-de-jeu.html":"07688700","poney-rainbow-dash.html":"7354e98e","poney-applejack.html":"9ead58d0","poney-twilight-sparkle.html":"c2aa4c1e","poney-fluttershy.html":"00b3cfa0","poney-rarity.html":"0cfb7b95","poney-pinkie-pie.html":"c8851971","poney-presents.html":"93fa1d3e","debuter.html":"0988c1a4","faq.html":"fa660355","regles.html":"c7cdc6af","lexique.html":"c7f4e2dc","meta.html":"1dd8ffb8","competition.html":"e4ecfc3a","starters.html":"f6274e1f","acheter.html":"31b163cd","raretes.html":"84b004a2","stories-scenes.html":"2b47836f","extensions.html":"35bfb9e9","ressources.html":"1f0b2456","ecole.html":"82ab36e9","style.css":"9b54978e","site.js":"2b52ce1f","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"2b1e4d7b","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manifest.webmanifest":"a5f8c8cc"};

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
