"""Musique originale des vidéos : style « épique », composée et synthétisée ici (numpy). Appelé par recap_video.py.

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


def ecrire(chemin: Path, video: dict) -> None:
    m = Epique(video)
    m.composer()
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(F)
        w.writeframes((m.mixer().T * 32767).astype("<i2").tobytes())
