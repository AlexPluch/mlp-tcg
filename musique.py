"""Musique originale des vidéos, composée et synthétisée ici (numpy). Appelé par recap_video.py et tuto_video.py.

Quatre styles qui alternent à chaque publication (« style » dans VIDEOS) : epique (par défaut), taverne (folk celtique), duel (rock), velours (groove feutré).

Aucun échantillon, aucune musique de la série. L'identité du site : une signature de quatre notes (ré la sol ré)
et un rythme de galop (ta-ta-TOUM). Une mesure dure 1,5 s à partir de 1 s : les coupes des vidéos tombent sur un premier temps.
"""
import wave
from pathlib import Path

import numpy as np

F, MESURE, DEBUT = 44100, 1.5, 1.0
PAS = MESURE / 12                                                 # la mesure en 12 : le galop est ternaire
SIGNATURE = (62, 69, 67, 74)                                      # ré la sol ré
ACCORDS = {"rem": (50, 53, 57), "sib": (46, 50, 53), "fa": (53, 57, 60), "do": (48, 52, 55), "solm": (43, 46, 50), "la": (45, 49, 52)}
CYCLE = ["rem", "sib", "fa", "do", "rem", "sib", "fa", "do", "solm", "sib"]
FINALE = ["solm", "la", "rem", "sib", "rem"]                      # deux mesures qui retiennent, deux qui éclatent, la dernière note
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
temps = lambda d: np.arange(int(d * F)) / F


def filtre(x, bas=0., haut=20000., pente=4):
    """Passe-bande doux, par la transformée de Fourier."""
    s, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / F)
    s *= 1 / (1 + (f / haut) ** pente)
    if bas:
        s *= 1 - 1 / (1 + (f / bas) ** pente)
    return np.fft.irfft(s, len(x))


class Epique:
    def __init__(self, video: dict):
        self.v, self.duree, self.ton = video, video.get("duree", 26), video["ton"]
        self.n = int((self.duree + 3) * F)
        self.sec, self.echo, self.pompe = np.zeros((2, self.n)), np.zeros((2, self.n)), np.ones(self.n)
        self.rng = np.random.default_rng(7)

    # ---------- Poser un son ----------
    def poser(self, t, onde, vol, pan=0., reverb=.15):
        i = int(t * F)
        if i < 0 or i >= self.n:
            return
        onde = onde[:self.n - i] * vol
        for c, g in enumerate((np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2))):
            self.sec[c, i:i + len(onde)] += onde * g
            self.echo[c, i:i + len(onde)] += onde * g * reverb

    def baisser(self, t, d=.16, creux=.6):                        # la musique s'efface un instant sous le tambour : c'est ce qui donne l'impact
        i, x = int(t * F), temps(d)
        zone = self.pompe[i:i + len(x)]
        np.minimum(zone, (creux + (1 - creux) * (x / d) ** 1.5)[:len(zone)], out=zone)

    # ---------- Instruments ----------
    def bruit(self, x):
        return self.rng.normal(0, 1, len(x))

    def scie(self, m, d, ecarts=(0,)):
        x = temps(d)
        return sum(2 * ((hz(m + self.ton + e) * x + self.rng.random()) % 1) - 1 for e in ecarts) / len(ecarts) ** .5

    def tambour(self, m=38, d=.8):                                # grand tambour : peau grave, attaque de bois
        x, f = temps(d), hz(m)
        corps = sum(a * np.sin(2 * np.pi * (f * r * x + 1.6 * r * (1 - np.exp(-30 * x)))) * np.exp(-x * k) for r, a, k in ((1, 1, 4.5), (1.59, .5, 8), (2.14, .3, 12)))
        return np.tanh(1.8 * corps) + .5 * filtre(self.bruit(x), 200, 2600) * np.exp(-x * 45)

    def claque(self, d=.28):
        x = temps(d)
        env = sum(np.exp(-np.maximum(0, x - r) * 60) * (x >= r) for r in (0, .011, .023)) * .5 + np.exp(-x * 16) * .5
        return filtre(self.bruit(x), 900, 7000) * env

    def montee(self, d):
        x = temps(d)
        return filtre(self.bruit(x), 500, 9000) * (x / d) ** 2.6

    def impact(self, d=2.6):
        x = temps(d)
        grave = np.sin(2 * np.pi * (34 * x + 3.2 * (1 - np.exp(-9 * x)))) * np.exp(-x * 1.7)
        return np.tanh(2.4 * grave) + .3 * filtre(self.bruit(x), 80, 5000) * np.exp(-x * 4)

    def cuivre(self, m, d, force=1.):
        x = temps(d)
        env = np.minimum(1, x / .035) * np.minimum(1, (d - x) / .08) * (.72 + .28 * np.exp(-x * 5))
        son = self.scie(m, d, (-.06, 0, .07)) + .6 * self.scie(m - 12, d, (0, .04))
        clair, sombre, e = filtre(son, 90, 1700 + 1900 * force), filtre(son, 90, 850), np.exp(-x * 3)
        return (clair * e + sombre * (1 - e)) * env

    def archet(self, m, d=.17):                                   # cordes courtes, pour l'ostinato
        x = temps(d)
        return filtre(self.scie(m, d, (-.05, .05)), 160, 3800) * np.minimum(1, x / .008) * np.exp(-x * 13)

    def nappe(self, notes, d, haut=900):
        x = temps(d)
        return filtre(sum(self.scie(m, d, (-.09, -.03, .04, .1)) for m in notes), 140, haut) * np.minimum(1, x / .12) * np.minimum(1, (d - x) / .15)

    def signature(self, t, vol, ecart, tenue):
        for k, m in enumerate(SIGNATURE):
            self.poser(t + k * ecart, self.cuivre(m, tenue if k == 3 else ecart * .95), vol, -.15 + .1 * k, .35)

    def generique(self, t):                                       # « La licorne bondit » : une mesure, calée sur assets/generique.js
        self.poser(t, self.montee(.5), .16, 0, .3)
        for k, vol, m in ((0, .34, 43), (1, .42, 43), (2, .72, 38)):                       # ta-ta-TOUM : la carte tremble
            self.poser(t + k * PAS, self.tambour(m, .6), vol, 0, .25)
        self.poser(t + .5, self.impact(1.6), .55, 0, .3)                                   # la licorne sort
        self.poser(t + .5, self.claque(.3), .22, 0, .5)
        self.signature(t + 1 - 3 * PAS, .30, PAS, 1.1)                                     # la dernière note tombe à 1 s
        for m in (50, 57, 66):
            self.poser(t + 1, self.cuivre(m, 1.1, .8), .13, 0, .5)
        self.poser(t + 1, self.tambour(38, .9), .5, 0, .35)
        x = temps(1.4)
        for k, m in enumerate((86, 93, 98)):                                               # la corne brille : trois clochettes
            cloche = sum(a * np.sin(2 * np.pi * hz(m + self.ton) * r * x) * np.exp(-x * c) for r, a, c in ((1, 1, 4), (2.76, .35, 9)))
            self.poser(t + 1 + .045 * k, cloche, .05, -.3 + .3 * k, .6)

    # ---------- Composition ----------
    def composer(self):
        n = round((self.duree - 1 - DEBUT) / MESURE) + 1          # la dernière note tombe une seconde avant la fin
        grille = ["rem", "rem"] + [CYCLE[i % 10] for i in range(n - 7)] + FINALE
        mesure = lambda t: (t - DEBUT) / MESURE
        coupes = {round(mesure(t)) for t in self.v["coupes"]}
        attente = {i for a, b in self.v.get("attente", []) for i in range(n) if a - .01 <= DEBUT + MESURE * i < b - .01}
        calme = {i for a, b in self.v.get("calme", []) for i in range(n) if a - .01 <= DEBUT + MESURE * i < b - .01}      # vidéo longue : en retrait pendant la lecture
        generique = round(mesure(self.v["generique"])) if self.v.get("generique") else None
        retenue = {0, 1, n - 5, n - 4} | attente | calme
        self.poser(0, self.montee(1.0), .10, 0, .3)
        self.poser(DEBUT, self.impact(), .42, 0, .3)
        for i, nom in enumerate(grille):
            t, a, plein = DEBUT + MESURE * i, ACCORDS[nom], i not in retenue
            if i == n - 1:
                self.poser(t, self.impact(), .62, 0, .3)
                self.signature(t - MESURE / 2, .30, PAS, 1.0)
                self.poser(t, self.cuivre(50, 1.0), .3, 0, .5)
                break
            if i == generique:
                self.generique(t)
                continue
            if i in coupes:
                self.poser(t, self.impact(1.8), .6 if i in (2, n - 3) else .42, 0, .3)
            if i in calme:
                self.poser(t, self.nappe([m + 12 for m in a], MESURE * 1.06, 700), .075, 0, .6)
                for k in range(0, 12, 3):
                    self.poser(t + k * PAS, self.archet((a[0], a[2], a[1] + 12, a[2])[k // 3] + 12, .3), .07, .35 if k % 2 else -.35, .5)
                if i % 2 == 0:
                    self.poser(t, self.tambour(36, 1.2), .14, 0, .5)
                if i % 8 == 4:
                    self.signature(t, .045, PAS * 3, MESURE)
                if i + 1 not in calme:                            # on remonte vers le titre suivant
                    self.poser(t, self.montee(MESURE), .12, 0, .3)
                continue
            for k in range(12):                                   # ostinato de cordes
                if k % 3 != 1 or plein:
                    self.poser(t + k * PAS, self.archet((a[0], a[2], a[0] + 12, a[1] + 12)[k % 4] + 12), .11 if plein else .15, .35 if k % 2 else -.35, .25)
            if plein:
                for k, f in ((0, 1), (2, .45), (3, .8), (5, .45), (6, 1), (8, .45), (9, .8), (11, .55)):
                    self.poser(t + k * PAS, self.tambour(38 if k % 6 == 0 else 43), .46 * f, .2 if k % 6 else 0, .3)
                    if k % 6 == 0:
                        self.baisser(t + k * PAS)
                for m in a:
                    self.poser(t, self.cuivre(m, MESURE * .92, .5), .085, 0, .35)
                self.poser(t, self.cuivre(a[0] - 12, MESURE * .92, .3), .15, 0, .2)
                self.poser(t + 6 * PAS, self.claque(), .16, 0, .5)
            else:
                self.poser(t, self.nappe([m + 12 for m in a], MESURE), .05, 0, .5)
                self.poser(t, self.tambour(36, 1.2), .4, 0, .4)
            if i in (0, 2, n - 3) or plein and i % 4 == 2:
                self.signature(t, .22 if plein else .12, PAS * 3, MESURE)
            if i == n - 4 or i in attente and i + 1 not in attente:   # roulement avant l'éclat ou la réponse
                for k in range(12):
                    self.poser(t + k * PAS, self.tambour(43, .4), .08 + .032 * k, 0, .2)
                self.poser(t, self.montee(MESURE), .16, 0, .3)
        for t in self.v["coups"]:                                 # ce qui tombe à l'image : tambour et claque
            doux = .35 if any(a <= t < b for a, b in self.v.get("calme", [])) else 1
            self.poser(t, self.tambour(41, .7), .5 * doux, 0, .35)
            self.poser(t, self.claque(.2), .14 * doux, 0, .4)
        for t in self.v["eclats"]:                                # révélation : accord de cuivres bref et aigu
            for m in (62, 69, 74):
                self.poser(t, self.cuivre(m, .42, 1), .15, 0, .5)
            self.poser(t, self.claque(.35), .2, 0, .5)

    def mixer(self) -> np.ndarray:
        d, n = int(1.8 * F), self.n
        # Équilibre pour un téléphone, qui ne rend presque rien sous 200 Hz : graves retenus et doublés par leurs harmoniques, médiums en avant
        f = np.fft.rfftfreq(n, 1 / F)
        courbe = np.interp(np.log10(np.maximum(f, 1)), np.log10([1, 30, 45, 110, 220, 500, 1500, 4000, 9000, 22050]), [0, .1, .42, .5, .9, 1.7, 2.3, 2.6, 2.2, 1.2])
        for c in range(2):
            rep = filtre(self.rng.normal(0, 1, d), 200, 5000) * np.exp(-np.arange(d) / F * 3.8)          # réverbération : bruit qui s'éteint
            voie = self.sec[c] * self.pompe + np.fft.irfft(np.fft.rfft(self.echo[c], n + d) * np.fft.rfft(rep / np.sqrt((rep ** 2).sum()), n + d), n + d)[:n] * .7
            grave = filtre(voie, 0, 140)
            fort = np.percentile(abs(grave), 99)
            self.sec[c] = np.fft.irfft(np.fft.rfft(voie) * courbe, n) + .28 * fort * filtre(np.tanh(3 * grave / fort), 180, 900)
        fin = int(self.duree * F)
        x = self.sec[:, :fin] * np.minimum(1, (fin - np.arange(fin)) / (.5 * F))
        return np.tanh(x / np.percentile(abs(x), 99.7) * 1.15) * .9


C = MESURE / 8                                                    # la mesure en 8 croches
ACC = {"rem": (50, 57, 62, 65), "do": (48, 55, 60, 64), "fa": (53, 57, 60, 65), "sol": (43, 50, 59, 62), "lam": (45, 52, 60, 64), "sib": (46, 53, 58, 62), "la": (45, 52, 57, 61)}


class Style(Epique):
    """Base des trois autres styles : mêmes repères que l'épique (coupes, coups, éclats, attente, générique), autres instruments."""
    TEINTE = None                                                 # correction avant le mixage commun : ((fréquences), (gains))

    def __init__(self, video):
        super().__init__(video)
        if video.get("calme"):
            raise SystemExit("« calme » (vidéo longue) n'existe que dans le style épique")
        mesure = lambda t: round((t - DEBUT) / MESURE)
        self.nb, self.coupes = mesure(self.duree - 1) + 1, {mesure(t) for t in video["coupes"]}
        self.att = {i for a, b in video.get("attente", []) for i in range(self.nb) if a - .01 <= DEBUT + MESURE * i < b - .01}
        self.gen = mesure(video["generique"]) if video.get("generique") else None

    def special(self, i, t):                                      # générique ou attente : le même traitement dans tous les styles
        if i == self.gen:
            self.generique(t)
        elif i in self.att:                                       # la musique retient son souffle, le compte à rebours s'entend
            self.poser(t, self.nappe((62, 69, 74), MESURE * 1.05, 900), .055, 0, .6)
            self.poser(t, self.tambour(36, 1.2), .3, 0, .4)
            if i + 1 not in self.att:
                for k in range(8):
                    self.poser(t + k * C, self.tambour(43, .35), .08 + .045 * k, 0, .2)
                self.poser(t, self.montee(MESURE), .14, 0, .3)
        return i == self.gen or i in self.att

    def mixer(self):
        if self.TEINTE:
            courbe = np.interp(np.fft.rfftfreq(self.n, 1 / F), *self.TEINTE)
            for piste in (self.sec, self.echo):
                piste[:] = np.fft.irfft(np.fft.rfft(piste) * courbe, self.n)
        return super().mixer()

    def corde(self, m, d, brillance=.5, tenue=.996):              # corde pincée (Karplus-Strong) : un bruit qui tourne en boucle et s'adoucit
        f = hz(m + self.ton)
        p = int(F / f)
        tour = self.rng.uniform(-1, 1, p)
        for _ in range(int((1 - brillance) * 6)):
            tour = .5 * (tour + np.roll(tour, 1))
        tours = []
        for _ in range(int(d * f) + 3):
            tours.append(tour)
            tour = tenue * ((1 - brillance * .5) * tour + brillance * .5 * np.roll(tour, 1))
        x = temps(d)
        son = np.interp(x * f * p, np.arange(p * len(tours)), np.concatenate(tours))               # accord juste, même si la période n'est pas entière
        return son / (abs(son).max() + 1e-9) * np.minimum(1, (d - x) / .03)

    def caisse(self, d=.35, haut=130, bas=48):
        x = temps(d)
        return np.tanh(2.2 * np.sin(2 * np.pi * (bas * x + (haut - bas) / 30 * (1 - np.exp(-30 * x)))) * np.exp(-x * 8)) + .25 * filtre(self.bruit(x), 1500, 9000) * np.exp(-x * 200)

    def claire(self, d=.24):
        x = temps(d)
        return .6 * np.sin(2 * np.pi * (185 * x + 1.5 * (1 - np.exp(-40 * x)))) * np.exp(-x * 22) + filtre(self.bruit(x), 1200, 9500) * np.exp(-x * 17)

    def metal(self, d=.05):                                       # charley, cymbale si d est long
        x = temps(d)
        return filtre(self.bruit(x), 6500) * np.exp(-x * 3.2 / d)

    def grille(self, cycle, finale):
        return [cycle[0]] * 2 + [cycle[i % len(cycle)] for i in range(self.nb - 2 - len(finale))] + finale

    def images(self, son, vol):                                   # ce qui tombe à l'écran
        for t in [*self.v["coups"], *self.v["eclats"]]:
            self.poser(t, son(), vol, 0, .4)


class Taverne(Style):
    """Folk celtique : violon, flûte, guitare et tambour sur cadre. Une auberge de conte, chaleureuse et entraînante."""
    TEINTE = ((0, 250, 700, 1500, 3500, 22050), (1.9, 1.7, 1., .5, .33, .3))      # le violon et la flûte étaient criards
    # les temps forts de la première mesure jouent la signature : ré la sol ré
    AIR = [(62, 65, 69, 72, 67, 69, 74, 72), (72, 67, 64, 67, 72, 74, 76, 72), (77, 76, 74, 72, 69, 72, 74, 69), (67, 71, 74, 71, 69, 67, 64, 67),
           (77, 0, 77, 76, 77, 79, 81, 79), (76, 72, 67, 72, 76, 77, 79, 76), (74, 81, 79, 81, 77, 76, 74, 72), (69, 72, 76, 72, 74, 72, 69, 67)]

    def violon(self, m, d):
        x = temps(d)
        vib = .0035 * np.sin(2 * np.pi * 5.8 * x) * np.minimum(1, x / .2)
        son = sum(np.sin(2 * np.pi * hz(m + self.ton) * k * (x + vib / 36)) * a for k, a in enumerate((1, .75, .6, .42, .38, .22, .18, .12, .08), 1)) + .06 * filtre(self.bruit(x), 2000, 7000)
        return son * np.minimum(1, x / .022) * np.minimum(1, (d - x) / .03) * (.75 + .25 * np.exp(-x * 9)) * .5

    def flute(self, m, d):
        x = temps(d)
        vib = .003 * np.sin(2 * np.pi * 5.2 * x) * np.minimum(1, x / .15)
        son = sum(a * np.sin(2 * np.pi * hz(m + self.ton) * k * (x + vib / 33)) for k, a in ((1, 1), (2, .28), (3, .1)))
        return (son + .12 * filtre(self.bruit(x), 1500, 6000) * (.3 + np.exp(-x * 30))) * np.minimum(1, x / .018) * np.minimum(1, (d - x) / .025)

    def air(self, i, t, jouer, vol, pan, octave=0):
        for k, m in enumerate(self.AIR[i % 8]):
            if m:
                long = k + 1 < 8 and not self.AIR[i % 8][k + 1]
                self.poser(t + k * C, jouer(m + octave, C * (1.95 if long else .96)), vol * (1.15 if k % 2 == 0 else .85), pan, .28)

    def composer(self):
        cycle, fin = ["rem", "do", "rem", "sol", "fa", "do", "rem", "lam"], ["sib", "do", "rem"]
        g, coupes = self.grille(cycle, fin), self.coupes
        for k, m in enumerate(SIGNATURE):                         # accroche : la signature à la guitare seule
            self.poser(.25 + k * C, self.corde(m, 1.2, .35), .3, 0, .5)
        for i, nom in enumerate(g):
            t, a = DEBUT + MESURE * i, ACC[nom]
            if i == self.nb - 1:
                for k, m in enumerate((38, 50, 57, 62, 66, 69)):  # dernier accord, en majeur
                    self.poser(t + .012 * k, self.corde(m, 1.0, .3, .998), .3, 0, .5)
                self.poser(t, self.violon(74, .9), .2, -.2, .5)
                self.poser(t, self.flute(86, .9), .12, .25, .5)
                self.poser(t, self.tambour(38, .9), .6, 0, .3)
                break
            if self.special(i, t):
                continue
            plein = i >= 2
            for k, f in ((0, 1), (2, .5), (3, .6), (4, .85), (6, .55), (7, .65)):                  # guitare grattée, au galop binaire
                for j, m in enumerate(a if k % 4 == 0 else a[1:]):
                    self.poser(t + k * C + .007 * (j if k % 2 == 0 else 3 - j), self.corde(m, C * 2.4, .3), .17 * f, -.25, .18)
            self.poser(t, self.corde(a[0] - 12 if a[0] > 46 else a[0], MESURE * .5, .55), .34)
            self.poser(t + 4 * C, self.corde(a[1] - 12, MESURE * .45, .55), .28)
            if plein:
                for k, f in ((0, 1), (2, .35), (3, .45), (4, .8), (6, .4), (7, .55)):              # tambour sur cadre
                    self.poser(t + k * C, self.tambour(40 if k % 4 == 0 else 47, .35), .5 * f, .15, .2)
                for k in (2, 6):
                    self.poser(t + k * C, self.claque(.2), .17, 0, .35)
                for k in range(8):
                    self.poser(t + k * C, self.metal(.05), .05 if k % 2 else .03, .4, .1)
            j = i - 2 if plein else 0
            if i != 1:
                self.air(j, t, self.violon, .26 if plein else .16, -.15)
            if j >= 4 or i >= self.nb - 3:
                self.air(j, t, self.flute, .13, .3, 12)
            if i in coupes:
                self.poser(t, self.metal(.9), .11, .2, .4)
            if i == 1:
                for k in range(8):
                    self.poser(t + k * C, self.tambour(45, .3), .1 + .05 * k, 0, .2)
        self.images(lambda: self.claque(.25), .22)


class Duel(Style):
    """Rock de duel : guitares saturées au galop, batterie, solo en tierces. L'énergie d'un combat de cartes animé."""
    SOLO = [((0, 74, 2), (2, 77, 1), (3, 76, 1), (4, 74, 2), (6, 72, 2)), ((0, 74, 3), (3, 70, 1), (4, 77, 4)), ((0, 76, 2), (2, 79, 1), (3, 77, 1), (4, 76, 2), (6, 72, 2)), ((0, 74, 1), (1, 76, 1), (2, 77, 1), (3, 79, 1), (4, 81, 4))]
    TIERCE = {69: 65, 67: 64, 70: 67, 72: 69, 74: 70, 76: 72, 77: 74, 79: 76, 81: 77, 62: 57}

    def guitare(self, m, d, etouffe=False, gain=7.):
        x = temps(d)
        son = sum(self.scie(m + e, d, (-.03, .03)) * a for e, a in ((0, 1), (7, .8), (12, .5)))
        env = np.exp(-x * (16 if etouffe else .8)) * np.minimum(1, x / .003) * np.minimum(1, (d - x) / .012)
        return filtre(np.tanh(gain * filtre(son * env, 90, 2500)), 95, 3000 if etouffe else 3900) * np.minimum(1, (d - x) / .012)

    def solo(self, m, d):
        x = temps(d)
        phase = 2 * np.pi * np.cumsum(hz(m + self.ton) * (1 + .009 * np.sin(2 * np.pi * 5.8 * x) * np.minimum(1, x / .3))) / F
        son = sum(np.sin(k * phase) / k for k in range(1, 9))
        return filtre(np.tanh(3.2 * son), 250, 4200) * np.minimum(1, x / .006) * np.minimum(1, (d - x) / .02)

    def chant(self, t, notes, vol):
        for k, m, d in notes:
            self.poser(t + k * C, self.solo(m, d * C * .97), vol, -.2, .35)
            self.poser(t + k * C, self.solo(self.TIERCE[m], d * C * .97), vol * .6, .3, .35)

    def composer(self):
        cycle, fin = ["rem", "sib", "do", "rem"], ["sib", "do", "la", "rem"]
        g, coupes = self.grille(cycle, fin), self.coupes
        sign = tuple((2 * k, m, 2) for k, m in enumerate(SIGNATURE))
        self.poser(0, self.montee(1.0), .12, 0, .3)
        for i, nom in enumerate(g):
            t, r = DEBUT + MESURE * i, ACC[nom][0]
            r = r - 12 if r > 50 else r
            if i == self.nb - 1:
                self.poser(t, self.guitare(38, 1.0), .36, -.4, .3), self.poser(t, self.guitare(38, 1.0), .36, .4, .3)
                self.poser(t, self.solo(74, .95), .2, 0, .5), self.poser(t, self.caisse(), .8), self.poser(t, self.metal(1.0), .22, 0, .4), self.poser(t, self.claire(), .4)
                break
            if self.special(i, t):
                continue
            plein = i >= 2
            for c, pan in enumerate((-.55, .55)):                 # deux guitares, une de chaque côté
                if i in coupes or i == 0:
                    self.poser(t, self.guitare(r, C * 3.8), .24, pan, .15)
                debut = 4 if i in coupes or i == 0 else 0
                for k in range(debut, 8, 2):                      # croche, deux doubles : le galop
                    for e, d in ((0, .9), (1, .45), (1.5, .45)):
                        if k < 7:
                            self.poser(t + (k + e) * C, self.guitare(r, C * d, True), .24 if e == 0 else .18, pan, .08)
            for k in range(8):
                x = temps(C * .9)
                self.poser(t + k * C, np.tanh(2 * filtre(self.scie(r - 12 if r >= 46 else r, C * .9), 0, 600)) * np.minimum(1, (C * .9 - x) / .01), .26 if plein else .15)
            if plein:
                for k in (0, 3, 4, 7) if i % 2 == 0 else (0, 1.5, 4, 5):
                    self.poser(t + k * C, self.caisse(), .62)
                    self.baisser(t + k * C, .12, .7)
                for k in (2, 6):
                    self.poser(t + k * C, self.claire(), .42, 0, .25)
                for k in range(8):
                    self.poser(t + k * C, self.metal(.07), .10 if k % 2 == 0 else .06, .35, .05)
                self.chant(t, sign if i in (2, self.nb - 4) else self.SOLO[(i - 2) % 4], .15)
            else:
                self.poser(t, self.caisse(), .5)
                if i == 0:
                    self.chant(t, sign, .12)
            if i in coupes:
                self.poser(t, self.metal(1.1), .2, -.3, .35)
            if i in (1, self.nb - 2):                             # roulement avant l'entrée et avant la fin
                for k in range(8):
                    self.poser(t + (4 + k / 2) * C, self.claire(.16), .18 + .035 * k, -.3 + .08 * k, .2)
        self.images(lambda: self.claire(), .3)


class Velours(Style):
    """Groove feutré : piano électrique, basse ronde, batterie qui balance. Posé et malin, laisse de la place à une voix."""
    SUITE = [(38, (65, 69, 72, 76)), (43, (65, 69, 71, 76)), (36, (64, 67, 71, 74)), (45, (61, 67, 70, 76))]       # rém9 sol13 do7M la7 : une mesure chacun

    def rhodes(self, m, d, dur=1.):
        x, f = temps(d), hz(m + self.ton)
        son = np.sin(2 * np.pi * f * x + 1.5 * dur * np.exp(-x * 5) * np.sin(2 * np.pi * f * x)) + .22 * dur * np.sin(2 * np.pi * f * 7 * x) * np.exp(-x * 26)
        return son * np.minimum(1, x / .004) * np.minimum(1, (d - x) / .05) * np.exp(-x * 1.5) * (1 + .12 * np.sin(2 * np.pi * 4.6 * x))

    def basse(self, m, d):
        x, f = temps(d), hz(m + self.ton)
        return np.tanh(1.6 * (np.sin(2 * np.pi * f * x) + .4 * np.sin(4 * np.pi * f * x) * np.exp(-x * 7))) * np.minimum(1, x / .006) * np.minimum(1, (d - x) / .03) * np.exp(-x * 1.4)

    def composer(self):
        coupes, s = self.coupes, lambda k: (k + (.28 if k % 2 else 0)) * C       # les croches paires en retard : le balancement
        for i in range(self.nb):
            t = DEBUT + MESURE * i
            if i == self.nb - 1:
                for k, m in enumerate((50, 57, 65, 69, 72, 76)):
                    self.poser(t + .02 * k, self.rhodes(m, 1.0), .15, -.2 + .08 * k, .5)
                self.poser(t, self.basse(38, .95), .36), self.poser(t, self.caisse(), .5)
                break
            b, notes = self.SUITE[(i - 2) % 4 if i >= 2 else 0]
            if self.special(i, t):
                continue
            plein = i >= 2
            for k, d, f in ((0, 2.6, 1), (3, 1.5, .7), (5, 2.4, .8)) if i % 2 == 0 else ((1, 2.2, .85), (4, 3.4, 1)):
                for j, m in enumerate(notes):
                    self.poser(t + s(k) + .006 * j, self.rhodes(m, d * C), .115 * f, -.3 + .15 * j, .25)
            if plein:
                for k, e, d in ((0, 0, 1.8), (3, 12, .8), (4, 7, 1.6), (7, 10 if i % 4 != 2 else 11, .8)):
                    self.poser(t + s(k), self.basse(b + e, d * C), .36)
                for k in (0, 3, 5) if i % 2 == 0 else (0, 5, 6):
                    self.poser(t + s(k), self.caisse(.3, 110, 50), .48)
                    self.baisser(t + s(k), .12, .75)
                self.poser(t + 4 * C, self.claire(.2), .3, 0, .3), self.poser(t + 4 * C, self.claque(.2), .15, 0, .35)
                for k in range(8):
                    self.poser(t + s(k), self.metal(.045 if k != 6 else .14), .085 if k % 2 == 0 else .055, .3, .06)
            if i in (0, 2, self.nb - 5) or plein and i % 4 == 2:  # la signature à la guitare
                for k, m in enumerate(SIGNATURE):
                    self.poser(t + s((0, 2, 3, 5)[k]), self.corde(m + 12, C * (4 if k == 3 else 2), .55, .998), .26, .15, .4)
            elif plein and i % 4 == 0:
                for k, m in ((1, 79), (2, 76), (3, 74), (5, 71), (6, 74)):
                    self.poser(t + s(k), self.corde(m, C * 2, .55, .998), .2, .15, .4)
            if i in coupes:
                self.poser(t, self.metal(.7), .09, -.3, .4)
        self.images(lambda: self.claque(.2), .2)


STYLES = {c.__name__.lower(): c for c in (Epique, Taverne, Duel, Velours)}    # dans l'ordre où ils alternent d'une publication à l'autre


def ecrire(chemin: Path, video: dict) -> None:
    m = STYLES[video.get("style", "epique")](video)
    m.composer()
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(F)
        w.writeframes((m.mixer().T * 32767).astype("<i2").tobytes())
