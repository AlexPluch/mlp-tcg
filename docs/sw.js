// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-827d4b60', ATTENTE = 2500;
const FICHIERS = {"index.html":"e6c58cb7","strategie.html":"5d7aa63b","cartes.html":"1f2224e5","mentions.html":"6c097d9c","videos.html":"360a02f3","tournoi.html":"f99ba42f","analyse.html":"e15e916e","partie.html":"218aa72b","defi.html":"b031942d","essai.html":"30d1b3d6","aide-de-jeu.html":"ff953351","poney-rainbow-dash.html":"bfb7c6cb","poney-applejack.html":"d383922e","poney-twilight-sparkle.html":"08494455","poney-fluttershy.html":"fae22222","poney-rarity.html":"5cde9ac3","poney-pinkie-pie.html":"c01c6c53","poney-presents.html":"2d241dbb","debuter.html":"6638f015","faq.html":"6f874c45","regles.html":"060cbb70","lexique.html":"ca28294b","meta.html":"7a933ea0","competition.html":"d0f5d0cc","starters.html":"f139bbef","acheter.html":"5b2406c5","raretes.html":"08352da1","stories-scenes.html":"f24efd9e","extensions.html":"ab0bad9d","ressources.html":"3b915954","ecole.html":"5390e452","style.css":"139589ae","site.js":"56eae8ca","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"9f599303","outil-partie.js":"ef40f1ea","outil-defi.js":"2b1e4d7b","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manifest.webmanifest":"a5f8c8cc"};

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
