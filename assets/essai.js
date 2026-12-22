// Main d'essai : 5 cartes au hasard, garder ou mulligan, puis piocher tour par tour.
// Copié de assets/ vers docs/ par site.py : modifier la version de assets/.
// Mulligan MLP (103.4.1) : toute la main sous le deck, on repioche 5, une seule fois, sans mélanger.
// Une fois la main gardée, les 4 cartes du dessus deviennent les Plans (103.4.2) : elles quittent la pioche.
(() => {
  const zone = document.getElementById('essai');
  const decks = JSON.parse(document.getElementById('donnees').textContent);
  const $ = s => zone.querySelector(s);
  const main = $('.main-essai'), etat = $('.etat-essai'), avis = $('.avis-essai');
  let pioche = [], tenues = [], etape = 'choix', mulligan = false, tirees = 0;

  const s = n => n > 1 ? 's' : '';
  const personnages = max => tenues.filter(c => c.perso && c.cout <= max).length;
  const jouable = () => personnages(3) >= 2 && personnages(2) >= 1;

  function melanger(t) {
    for (let k = t.length - 1; k > 0; k--) { const j = Math.floor(Math.random() * (k + 1)); [t[k], t[j]] = [t[j], t[k]]; }
    return t;
  }

  function carte(c) {
    const li = document.createElement('li'), lien = document.createElement('a'), nom = document.createElement('div'), effet = document.createElement('div');
    lien.href = c.lien; lien.target = '_blank'; lien.rel = 'noopener'; lien.className = 'visuel';
    const img = document.createElement('img');
    img.src = c.image; img.alt = `${c.nom} ${c.num}`;
    lien.append(img);
    nom.className = 'nom'; nom.textContent = c.nom;
    effet.className = 'effet'; effet.textContent = [c.valeurs, c.effet].filter(Boolean).join(' · ');
    li.append(lien, nom, effet);
    return li;
  }

  function dessiner() {
    main.replaceChildren(...tenues.map(carte));
    etat.textContent = `${tenues.length} carte${s(tenues.length)} en main : ${personnages(2)} personnage${s(personnages(2))} à 1 ou 2, ${personnages(3)} à 3 ou moins. `
      + (etape === 'choix' ? (mulligan ? 'Mulligan utilisé : tu gardes cette main.' : 'Tu gardes, ou tu renvoies les 5 cartes ?')
        : `4 cartes sont devenues tes Plans, ${pioche.length} dans la pioche, ${tirees} piochée${s(tirees)}.`);
    $('[data-essai="garder"]').disabled = etape !== 'choix';
    $('[data-essai="mulligan"]').disabled = etape !== 'choix' || mulligan;
    $('[data-essai="piocher"]').disabled = etape === 'choix' || !pioche.length;
  }

  function nouvelle() {
    pioche = melanger(decks[$('select').value].flatMap(c => Array(c.qte).fill(c)));
    tenues = pioche.splice(0, 5); etape = 'choix'; mulligan = false; tirees = 0; avis.textContent = '';
    dessiner();
  }

  const actions = {
    nouvelle,
    garder() {
      avis.textContent = jouable() ? 'Main jouable : tu as de quoi remplir au moins deux couloirs tôt.'
        : mulligan ? 'Main difficile, mais tu n\'avais plus le choix.' : 'Main risquée : il manque des personnages pas chers. Le mulligan était conseillé.';
      etape = 'partie'; pioche.splice(0, 4); dessiner();
    },
    mulligan() {
      const bonne = jouable();
      pioche.push(...tenues); tenues = pioche.splice(0, 5); mulligan = true;
      avis.textContent = bonne ? 'La main renvoyée était jouable : tu pouvais la garder.' : 'Bon choix : la main renvoyée manquait de personnages pas chers.';
      dessiner();
    },
    piocher() { tenues.push(pioche.shift()); tirees++; dessiner(); },
  };
  zone.addEventListener('click', ev => actions[ev.target.closest('button')?.dataset.essai]?.());
  $('select').addEventListener('change', nouvelle);
  zone.hidden = false;
  nouvelle();
})();
