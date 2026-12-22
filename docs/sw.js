// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-2994fa37', ATTENTE = 2500;
const FICHIERS = {"index.html":"6ac81b5c","decks.html":"c30a06b7","twilight.html":"7fd7e09a","pinkie-pie.html":"5a6bf4e2","strategie.html":"f505d793","poney-rainbow-dash.html":"cce0b148","poney-applejack.html":"91a31dda","poney-twilight-sparkle.html":"91666d20","poney-fluttershy.html":"1bf16f8d","poney-rarity.html":"79685236","poney-pinkie-pie.html":"756de119","poney-presents.html":"d1a0afa9","essai.html":"25140b08","antiseche.html":"ec07a880","essai.js":"3741be6c","echanges.html":"97a39f2d","aide-de-jeu.html":"ef7a5e33","cartes.html":"fb88de14","mentions.html":"bbe1f37e","videos.html":"93219ccc","tournoi.html":"40a3fd2e","analyse.html":"258c0fd9","partie.html":"c3f173f2","defi.html":"83f590a4","outil-tournoi.js":"1947c0e7","outil-analyse.js":"9f599303","outil-partie.js":"ef40f1ea","outil-defi.js":"2b1e4d7b","debuter.html":"b3f3c17f","faq.html":"11f382aa","regles.html":"6e63da89","lexique.html":"300da0ee","meta.html":"3f150a3b","competition.html":"88446ed3","starters.html":"09b489ff","acheter.html":"aedcdfcd","raretes.html":"de740b11","stories-scenes.html":"0f7c11dd","extensions.html":"fc436580","ressources.html":"3dadf822","ecole.html":"56a4990e","face-a-face.html":"c3efc786","guide-twilight.html":"459cd197","guide-pinkie-pie.html":"c0acf905","style.css":"bc1b24d5","site.js":"471365cd","manifest.webmanifest":"a5f8c8cc","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b"};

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
