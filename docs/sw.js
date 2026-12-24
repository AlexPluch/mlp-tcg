// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-a3f75864', ATTENTE = 2500;
const FICHIERS = {"index.html":"2e5f09e1","strategie.html":"fda4f179","cartes.html":"72239a26","mentions.html":"6e801c7b","videos.html":"d6fadb96","tournoi.html":"c52821b0","analyse.html":"725377a4","partie.html":"a7fff24e","defi.html":"55844aa7","quiz.html":"5f912bd9","collection.html":"cb4d406c","essai.html":"6403986e","aide-de-jeu.html":"4b990afc","poney-rainbow-dash.html":"993510ec","poney-applejack.html":"3156adcf","poney-twilight-sparkle.html":"b8fbf2ab","poney-fluttershy.html":"676b9f93","poney-rarity.html":"c93b872f","poney-pinkie-pie.html":"a17b9dc1","poney-presents.html":"804805c4","debuter.html":"9256e05b","faq.html":"5e4a8d68","regles.html":"30acbde3","meta.html":"ad7d16b2","competition.html":"70eefcf7","starters.html":"299da8c1","stories-scenes.html":"e60f2460","extensions.html":"097b497f","cartes-kayou.html":"c667f60d","ecole.html":"020af1c9","lexique.html":"f258be21","acheter.html":"c7f998cd","raretes.html":"689036e8","ressources.html":"99b1bce9","style.css":"5c63cbbc","site.js":"8ee0fa0f","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"1b42831b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","recherche.js":"a39d21bd","manifest.webmanifest":"cb521cf9"};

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
