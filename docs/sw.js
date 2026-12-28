// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-e895a672', ATTENTE = 2500;
const FICHIERS = {"index.html":"4265d8ca","strategie.html":"891524d1","cartes.html":"808634d2","mentions.html":"d8a4191c","a-propos.html":"62c8bdb2","videos.html":"1df53598","tournoi.html":"b649a323","analyse.html":"bde7fe02","partie.html":"bad84cbf","defi.html":"197a9560","quiz.html":"cc46d8cb","collection.html":"3149aaad","premiere-partie.html":"b92b5d5a","essai.html":"d6adc161","aide-de-jeu.html":"e3572c26","poney-rainbow-dash.html":"75eda81f","poney-applejack.html":"cf6f652f","poney-twilight-sparkle.html":"e8111008","poney-fluttershy.html":"94f31c23","poney-rarity.html":"c808d67e","poney-pinkie-pie.html":"e04cc845","poney-presents.html":"ccd57778","debuter.html":"9a586747","faq.html":"4b5e25e5","regles.html":"e13929fc","meta.html":"a3fb7bde","competition.html":"be59d632","starters.html":"dce38d8c","stories-scenes.html":"d991cb93","extensions.html":"48efd144","cartes-kayou.html":"681d34fb","ecole.html":"3d053783","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"58caaade","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","outil-premiere-partie.js":"70f4f11f","icone-192.png":"f1f606b7","icone-512.png":"06cf2036","icone-96.png":"38bdd64f","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"fdb265cd","manifest.webmanifest":"9949bf4a"};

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
