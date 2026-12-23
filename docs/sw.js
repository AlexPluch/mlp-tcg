// Mode hors ligne. Copié de assets/ vers docs/ par site.py, qui remplit VERSION et FICHIERS : modifier la version de assets/.
// Pages : le réseau d'abord, la copie seulement s'il ne répond pas. Une page publiée n'est donc jamais masquée par une ancienne,
// et une redirection vers un nouveau nom de domaine reste suivie.
const VERSION = 'mlp-42353bea', ATTENTE = 2500;
const FICHIERS = {"index.html":"afcce3a6","strategie.html":"713d6884","cartes.html":"6fdaaa77","mentions.html":"ea5f8ebc","videos.html":"04045287","tournoi.html":"f4e4f182","analyse.html":"98145b02","partie.html":"34e22a3d","defi.html":"016dfa7e","quiz.html":"7e892fcb","collection.html":"b7d3f5bb","essai.html":"19b205e5","aide-de-jeu.html":"fd6b3554","poney-rainbow-dash.html":"766217dd","poney-applejack.html":"cc0c5911","poney-twilight-sparkle.html":"fbf78779","poney-fluttershy.html":"39c74778","poney-rarity.html":"cbb28114","poney-pinkie-pie.html":"98b9fa1f","poney-presents.html":"53836194","debuter.html":"e857da46","faq.html":"d5745671","regles.html":"f78f11cc","lexique.html":"473d3019","meta.html":"ed270262","competition.html":"aa40bfc7","starters.html":"ffaa1e67","acheter.html":"b4ff9090","raretes.html":"4abc484f","stories-scenes.html":"18729843","extensions.html":"11e3b75b","ressources.html":"75e7efc2","ecole.html":"dd33277d","style.css":"77066cb9","site.js":"a2998fa8","visuels.js":"b0db8909","essai.js":"3741be6c","outil-tournoi.js":"1947c0e7","outil-analyse.js":"c65ffc64","outil-partie.js":"ef40f1ea","outil-defi.js":"2b1e4d7b","outil-quiz.js":"d3ff0f49","outil-collection.js":"890c9508","icone-192.png":"0d5e4e2a","icone-512.png":"31a3675b","manjari-gras.woff2":"5a8c7ba6","ciel.svg":"bfb44502","manifest.webmanifest":"cb521cf9"};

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
