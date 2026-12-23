// Quiz « Quel poney es-tu ? » : chaque réponse donne 2 points à un deck et 1 à un autre. Rien n'est gardé.
const T = 'twilight-sparkle', RD = 'rainbow-dash', F = 'fluttershy', A = 'applejack', R = 'rarity', P = 'pinkie-pie';
const QUESTIONS = [
  ['Ton premier tour idéal ?', [["J'attaque dès que possible", RD, P], ['Je pioche, je verrai après', T, R], ["Je me mets à l'abri", F, A], ['Je garde de quoi répondre', A, T]]],
  ["L'adversaire pose un personnage énorme.", [['Je change de couloir', RD, F], ['Je le retire au bon moment', T, RD], ['J\'équipe le mien pour le dépasser', P, A], ['Il va tomber dans mon piège', R, T]]],
  ['Quel proverbe te ressemble ?', [['Rira bien qui rira le dernier', F, R], ['Plus on est de fous, plus on rit', P, F], ['Qui veut aller loin ménage sa monture', A, F], ['Tout vient à point à qui sait attendre', T, A]]],
  ["Qu'aimes-tu voir sur la table ?", [['Des bonus qui restent', P, A], ['Des animaux qui reviennent', F, P], ['Des cartes cachées', R, T], ['Un emplacement vide, pour bouger', RD, R]]],
  ['Comment préfères-tu gagner ?', [["Avant que l'autre soit prêt", RD, P], ["Avec plus d'énergie que lui", A, RD], ['Par surprise', R, P], ['En renversant tout à la fin', F, T]]],
  ['Après la partie, on dit de toi…', [['« Toujours un nouveau gadget ! »', P, R], ['« Tout était calculé. »', T, A], ['« Toujours une réserve quelque part. »', A, T], ["« Je n'ai rien vu venir ! »", R, RD]]],
];
const COULEURS_REPONSES = ['#ff7d9c', '#ffab6b', '#7cc8f5', '#8fe3a4'];

// Le gagnant ; à égalité, celui des deux que la dernière réponse à 2 points a choisi
function gagnant(choix) {
  const points = {}, vu = {};
  choix.forEach((c, i) => { const [, un, deux] = QUESTIONS[i][1][c]; points[un] = (points[un] ?? 0) + 2; points[deux] = (points[deux] ?? 0) + 1; vu[un] = i; });
  return Object.keys(points).sort((a, b) => points[b] - points[a] || (vu[b] ?? -1) - (vu[a] ?? -1))[0];
}

if (typeof document !== 'undefined') {
  const quiz = document.querySelector('#quiz'), $ = s => quiz.querySelector(s), boutons = $('.boutons');
  let choix = [];
  quiz.hidden = false;
  $('.avance-quiz').innerHTML = '<i></i>'.repeat(QUESTIONS.length);
  function afficher(focus = true) {
    const n = choix.length, fini = n === QUESTIONS.length;
    quiz.querySelectorAll('.avance-quiz i').forEach((x, i) => x.classList.toggle('fait', i < n));
    $('.questions').hidden = fini; boutons.hidden = !fini; $('.etat-quiz').textContent = '';
    for (const r of quiz.querySelectorAll('.resultat')) r.classList.toggle('gagne', fini && r.dataset.deck === gagnant(choix));
    if (fini) { $('.resultats').focus({ preventScroll: true }); quiz.scrollIntoView({ block: 'nearest' }); window.lancerEclats?.($('.resultat.gagne'), 26); return; }
    $('.numero').textContent = `Question ${n + 1} sur ${QUESTIONS.length}`;
    $('.question').textContent = QUESTIONS[n][0];
    $('.reponses').replaceChildren(...QUESTIONS[n][1].map(([texte], i) => {
      const b = document.createElement('button');
      b.type = 'button'; b.textContent = texte; b.style.setProperty('--c', COULEURS_REPONSES[i]);
      b.onclick = () => { choix.push(i); afficher(); };
      return b;
    }));
    if (focus) $('.question').focus({ preventScroll: true });
  }
  boutons.addEventListener('click', async ev => {
    const action = ev.target.dataset.q;
    if (action === 'refaire') { choix = []; afficher(); }
    if (action !== 'partager') return;
    const nom = $('.resultat.gagne').dataset.nom, texte = `Au My Little Pony TCG, je joue comme ${nom} ! Et toi, quel poney es-tu ?`, url = location.href.split('#')[0];
    try {
      if (navigator.share) await navigator.share({ text: texte, url });
      else { await navigator.clipboard.writeText(`${texte} ${url}`); $('.etat-quiz').textContent = 'Texte copié : colle-le où tu veux.'; }
    } catch (err) { if (err.name !== 'AbortError') $('.etat-quiz').textContent = `Copie impossible. Le texte : ${texte} ${url}`; }
  });
  afficher(false);
}
