// Généré par site.py : ne pas modifier à la main.
const cartes = [...document.querySelectorAll('.carte')].filter(c => c.querySelector('.visuel a img'));
const apercu = document.createElement('dialog');
apercu.id = 'apercu';
apercu.setAttribute('aria-label', 'Carte en grand');
apercu.innerHTML = `<img alt=""><p class="nom"></p><p class="num"></p><p class="effet"></p>
<div class="commandes"><button type="button" data-pas="-1" aria-label="Carte précédente">←</button>
<a target="_blank" rel="noopener">Fiche PonyRec</a>
<button type="button" data-pas="1" aria-label="Carte suivante">→</button>
<button type="button" data-fermer>Fermer</button></div>`;
document.body.append(apercu);
let position = 0;

function montrer(i) {
  position = (i + cartes.length) % cartes.length;
  const carte = cartes[position], image = carte.querySelector('img'), grande = apercu.querySelector('img');
  grande.src = image.src;
  grande.alt = image.alt;
  for (const classe of ['nom', 'num', 'effet'])
    apercu.querySelector('.' + classe).textContent = carte.querySelector('.' + classe)?.textContent ?? '';
  apercu.querySelector('a').href = carte.querySelector('.visuel a').href;
}

cartes.forEach((carte, i) => carte.querySelector('.visuel a').addEventListener('click', ev => {
  if (ev.ctrlKey || ev.metaKey || ev.shiftKey) return;   // Ctrl+clic ouvre toujours PonyRec
  ev.preventDefault();
  montrer(i);
  apercu.showModal();
}));
apercu.addEventListener('click', ev => {
  const bouton = ev.target.closest('button');
  if (bouton?.dataset.pas) montrer(position + Number(bouton.dataset.pas));
  else if (bouton || ev.target === apercu) apercu.close();   // bouton Fermer, ou clic hors de la fenêtre
});
apercu.addEventListener('keydown', ev => {
  if (ev.key === 'ArrowLeft') montrer(position - 1);
  if (ev.key === 'ArrowRight') montrer(position + 1);
});

for (const bouton of document.querySelectorAll('.copier')) {
  const libelle = bouton.textContent;
  bouton.hidden = false;
  bouton.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(bouton.dataset.texte);
      bouton.textContent = 'Copié ✓';
    } catch {
      bouton.textContent = 'Copie refusée par le navigateur';
    }
    setTimeout(() => { bouton.textContent = libelle; }, 2500);
  });
}

for (const bouton of document.querySelectorAll('.imprimer')) {
  bouton.hidden = false;
  bouton.addEventListener('click', () => print());
}

// Un lien du sommaire vers une section repliée l'ouvre
function deplier() {
  const cible = document.getElementById(location.hash.slice(1));
  if (cible?.tagName === 'DETAILS') { cible.open = true; cible.scrollIntoView(); }
}
addEventListener('hashchange', deplier);
deplier();
