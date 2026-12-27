"""0.956 : Ogmios (ogmios/ogmios.vtx) forgé pour les essais, joué sans fenêtre (« ogmios_vtx FICHIER VTX --gestes SCENARIO ») ; il dit ce qu'il a : le texte, les
marques, les cases de la paillasse, ce que le programme a écrit.

    from atelier import Atelier
    a = Atelier(dossier)
    t = a.jouer("p.vtx", ["touche 65", "menu 103", "attendre", "dire"])"""
import os
import re
import subprocess

import outil

BAS, HAUT, FIN, DEBUT, SUPPR = 65576, 65574, 65571, 65572, 65582
SAUVER = ["menu 103", "attendre"]


def frappe(t):
    """un texte frappé, touche après touche"""
    return ["touche %d" % (13 if c == "\n" else ord(c)) for c in t]


def cases(t):
    """les cases dites : (ligne, atome, vague, entrées, sorties, texte, x, y, l, h)"""
    return [(int(a), b, int(v), e.split(), s.split(), q, *(int(z) for z in p.split(",")))
            for a, b, v, e, s, q, p in re.findall(r"^case (\d+) (\S+) \[.*?\] vague (\d+) :(.*?) ->(.*?) \| (.*) @([\d,-]+)$", t, re.M)]


class Atelier:
    def __init__(self, dossier):
        self.d = dossier
        self.vtx = outil.outil()
        self.maison = os.path.join(dossier, "maison")
        os.makedirs(self.maison, exist_ok=True)
        self.env = dict(os.environ, VTX_DRUIDE="non", HOME=self.maison, USERPROFILE=self.maison)
        self.exe = os.path.join(dossier, "ogmios_vtx" + (".exe" if os.name == "nt" else ""))
        r = subprocess.run([self.vtx, "forger", os.path.join(outil.racine, "ogmios", "ogmios.vtx"), "-o", self.exe], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=self.env)
        self.dit = r.stdout + r.stderr
        self.la = r.returncode == 0 and os.path.exists(self.exe)

    def lire(self, n):
        p = os.path.join(self.d, n)
        return open(p, encoding="utf-8", newline="").read() if os.path.exists(p) else None

    def ecrire(self, n, t):
        open(os.path.join(self.d, n), "w", encoding="utf-8", newline="").write(t)

    def jouer(self, fichier, gestes):
        """les gestes ; ce que l'atelier a dit, un morceau par « dire »"""
        self.ecrire("g.txt", "taille 1700 940\n" + "\n".join(gestes) + "\n")
        r = subprocess.run([self.exe, fichier, self.vtx, "--gestes", "g.txt"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=self.d,
                           env=self.env, timeout=300)
        return [x for x in ("\n" + r.stdout).split("\n---- ") if x.strip()] or [r.stdout + r.stderr]
