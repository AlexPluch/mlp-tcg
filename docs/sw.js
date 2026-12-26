// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-b058feea', ATTENTE = 2500;
const FICHIERS = {"index.html":"e9495b78","strategie.html":"3d281f2c","cartes.html":"10860c8b","mentions.html":"b04e162a","a-propos.html":"98fe4049","videos.html":"9b193af5","tournoi.html":"e6b183fb","analyse.html":"29bc9bc6","partie.html":"d432fd81","defi.html":"7f57469f","quiz.html":"ec9f0ce8","collection.html":"ab0ec345","essai.html":"1b577caa","aide-de-jeu.html":"2b12f7ec","poney-rainbow-dash.html":"49cd0814","poney-applejack.html":"35f35caa","poney-twilight-sparkle.html":"56183403","poney-fluttershy.html":"226b4585","poney-rarity.html":"489ca5d9","poney-pinkie-pie.html":"51bd0766","poney-presents.html":"20ef85f9","debuter.html":"4c53ca41","faq.html":"6c27b0b1","regles.html":"8cde5c25","meta.html":"fc3e800e","competition.html":"b57320ab","starters.html":"00f4584c","stories-scenes.html":"2f5c46d8","extensions.html":"e8a9b3b5","cartes-kayou.html":"0152ba62","ecole.html":"663f9c29","lexique.html":"76e5fa1c","acheter.html":"06fa43b6","raretes.html":"008e8a24","ressources.html":"5d994495","style.css":"f7df7fbb","site.js":"d11f368a","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"a5deb441","outil-analyse.js":"c65ffc64","outil-partie.js":"ead45bde","outil-defi.js":"3c4ace42","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"8e711ed3","manifest.webmanifest":"5636614d"};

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
