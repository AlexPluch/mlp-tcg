// Tests du moteur de « Ta première vraie partie » : node tests/moteur-partie.mjs [nombre de parties]
import fs from 'node:fs'; import assert from 'node:assert/strict'; import { fileURLToPath } from 'node:url';
const A = fileURLToPath(new URL('../assets/', import.meta.url)), M = new Function(`${fs.readFileSync(A + 'moteur-partie.js', 'utf8')}\nreturn MOTEUR;`)();
const { CARTES, DECKS } = M, N = +process.argv[2] || 200;

// 1. Coûts, Inspirations, noms et listes : identiques aux données du site
const base = Object.fromEntries(JSON.parse(fs.readFileSync(A + 'cartes-chapitre1.json')).map(c => [c.num, c])), boites = JSON.parse(fs.readFileSync(A + 'starters.json'));
for (const [n, c] of Object.entries(CARTES)) { const b = base[n]; assert(b, n); assert.equal(c.n, b.nom, n); assert.equal(c.t === 'p' ? `${c.c}/${c.i}` : `${c.c}`, `${b.cout_insp}`, n); assert.equal(!!c.x, !!b.effet, n); }
assert.deepEqual(DECKS.twilight.liste, boites['twilight-sparkle'].cartes); assert.deepEqual(DECKS.pinkie.liste, boites['pinkie-pie'].cartes);

// 2. Situations écrites à la main
const vide = (a = 'twilight', b = 'pinkie') => { const G = M.creer([a, b]); G.tour = 5; G.actif = 0; G.phase = 'main'; G.j.forEach(m => { m.main = []; m.plans = ['SD01A-C01', 'SD01A-C01', 'SD01A-C01', 'SD01A-C01']; m.scenes = Array.from({ length: 6 }, () => ({ v: true, incl: false })); }); return G; };
const p = (num, objet = null) => ({ num, plus: 0, boost: 0, protege: false, objet });
{ const G = vide(); G.j[0].cases = [p('SD01A-C04'), p('SD01A-C01', 'SD01A-SPR04'), p('SD01A-C02')]; assert.deepEqual([0, 1, 2].map(i => M.insp(G, 0, i)), [3, 5, 5], 'Guiding Tome : les voisins, pas elle'); }
{ const G = vide(); G.j[1].cases = [p('SD01C-SR01'), p('SD01C-C05', 'SD01C-SPR03'), p('SD01C-U02')]; assert.deepEqual([0, 1, 2].map(i => M.insp(G, 1, i)), [5, 4, 4], 'pendant le tour adverse'); G.actif = 1; assert.deepEqual([0, 1, 2].map(i => M.insp(G, 1, i)), [5, 2, 4], 'pendant son tour'); G.j[1].defausse.push('SD01C-SPR02'); assert.equal(M.insp(G, 1, 2), 6, 'Objet en défausse'); }
{ const G = vide(); G.j[0].cases[0] = p('SD01A-C04'); G.j[0].cases[0].plus = -5; assert.equal(M.insp(G, 0, 0), 0, 'jamais sous 0'); assert.equal(M.peutBoost(G, 0, 0), false, 'Spike ne profite pas de Golden Oak Library'); }
{ const G = vide(); assert(M.empeche(G, 0, 'SD01A-SPR01') && M.empeche(G, 0, 'SD01A-SPR04')); G.j[0].cases[1] = p('SD01A-C04'); assert(M.empeche(G, 0, 'SD01A-SPR04')); assert(!M.empeche(G, 0, 'SD01A-SPR03')); G.j[0].cases[1] = p('SD01A-C01'); assert(!M.empeche(G, 0, 'SD01A-SPR04')); }
{ const G = vide(); assert(!M.peutPromote(G, 0)); G.j[1].plans[0] = null; assert(M.peutPromote(G, 0)); G.j[0].stade = 1; assert(!M.peutPromote(G, 0)); }

for (let k = 0; k < 300; k++) { const G = M.creer(['twilight', 'pinkie'], true); assert.equal(M.repondre(G, { q: 'mulligan', j: 0 }), 'garder', 'main guidée'); assert.equal(G.j[0].main.length + G.j[0].deck.length, 50); }

// 3. Des parties entières, avec un contrôle de l'état à chaque pas
const compte = m => m.main.length + m.deck.length + m.defausse.length + m.plans.filter(Boolean).length + m.cases.reduce((n, o) => n + (o ? 1 + !!o.objet : 0), 0);
const hasard = q => q.options[Math.floor(Math.random() * q.options.length)];
function jouer(decks, cerveaux) {
  const G = M.creer(decks), g = M.partie(G); let r = g.next(), pas = 0, tour = 0, actions = 0;
  while (!r.done) { const v = r.value; let x;
    if (v.q) { assert(v.options.length, `aucune option : ${v.q}`); const avant = JSON.stringify(G); if (cerveaux[v.j] === 'bot') { x = M.repondre(G, v); if (Math.random() < .05) assert(typeof M.conseil(G, v) === 'string'); } else x = cerveaux[v.j] === 'facile' ? M.facile(G, v) : hasard(v); assert.equal(JSON.stringify(G), avant, 'réfléchir ne doit rien changer'); assert(v.options.includes(x), `réponse hors liste : ${v.q}`);
      if (v.q === 'main') for (const m of G.j) { assert.equal(compte(m), 50, 'toujours 50 cartes'); assert.equal(m.scenes.length + m.reste, 15); }
      if (v.q === 'action') assert(!G.j[1 - v.j].cases[v.i] && G.tour > 2); }
    else { assert(v.texte && !/undefined|NaN|null/.test(v.texte + (v.texteLui || '')), v.texte); if (v.pause) actions++; if (v.fx) assert(v.fx.every(z => z != null), v.fx[0]); }
    assert(++pas < 20000, 'partie sans fin'); r = g.next(x); }
  assert(G.fini); return G;
}
for (const [nom, c] of [['conseils suivis contre facile', ['bot', 'facile']], ['hasard contre facile', ['hasard', 'facile']], ['facile contre facile', ['facile', 'facile']], ['bot contre bot', ['bot', 'bot']], ['bot contre hasard', ['bot', 'hasard']], ['hasard contre bot', ['hasard', 'bot']], ['hasard contre hasard', ['hasard', 'hasard']]]) for (const d of [['twilight', 'pinkie'], ['pinkie', 'twilight']]) {
  let v = 0, t = 0, deck = 0, max = 0; for (let i = 0; i < N; i++) { const G = jouer(d, c); v += G.fini.gagnant === 0; t += G.tour; max = Math.max(max, G.tour); deck += G.fini.raison === 'deck'; }
  console.log(`${nom}, ${d[0]} commence : ${Math.round(v / N * 100)} % pour le premier, ${(t / N / 2).toFixed(1)} tours chacun (max ${Math.ceil(max / 2)}), ${deck} fins par deck vide`); }
console.log('ok');
