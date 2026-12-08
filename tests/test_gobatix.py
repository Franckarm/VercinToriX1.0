#!/usr/bin/env python3
"""0.866 : Gobatix : sculpter, creuser par l'antimatière, peindre, annuler, refaire, rendre, enregistrer, relire, mailler.

    python3 tests/test_gobatix.py"""
import collections
import os
import re
import shutil
import subprocess
import sys
import tempfile

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXT)
T = tempfile.mkdtemp(prefix="gobatix-")
rate = 0


def dire(ok, nom, plus=""):
    global rate
    rate += not ok
    print(("OK   " if ok else "RATÉ ") + nom + ("" if ok else " : " + str(plus)[-600:]), flush=True)


exe = os.path.join(T, "gobatix" + EXT)
r = subprocess.run([L, "forger", os.path.join(racine, "gobatix", "gobatix.vtx"), "--x64", "--seul", "-o", exe],
                   capture_output=True, text=True, encoding="utf-8")
dire(r.returncode == 0, "Gobatix, forgé en code machine", r.stdout + r.stderr)
r = subprocess.run([exe, "--essai", T + os.sep], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
s = r.stdout + r.stderr
for t in ("annuler change la vue : 1 ; refaire la rend : 1", "enregistrer : 1", "rendre l'antimatière change la vue : 1",
          "relu : 1 ; la même vue : 1", "affiné : 1, 1024 points de côté"):
    dire(t in s, t, s)
m = re.search(r"les pinceaux :((?: \d)+)", s)
dire(bool(m) and all(x in "23" for x in m.group(1).split()) and len(m.group(1).split()) == 10, "les dix pinceaux changent la matière", s)


# les maillages : fermés (chaque arête entre deux faces, dans les deux sens)
for fichier, quoi, peu in (("essai.obj", "le maillage fin", 10000), ("maille.obj", "les polygones de la maille 64", 2000)):
    som, aretes, mauvais = 0, collections.Counter(), 0
    for l in open(os.path.join(T, fichier), encoding="utf-8"):
        m = l.split()
        if m[0] == "v":
            som += 1
        elif m[0] == "f":
            f = [int(x) for x in m[1:]]
            mauvais += min(f) < 1 or max(f) > som or len(set(f)) < 4
            for a, b in zip(f, f[1:] + f[:1]):
                aretes[(a, b)] += 1
    ouvertes = sum(1 for (a, b), n in aretes.items() if aretes[(b, a)] != n)
    dire(mauvais == 0 and som > peu, "%s : %d sommets, chaque face les a" % (quoi, som), mauvais)
    dire(ouvertes == 0, quoi + " : fermé, ses faces tournées du même côté", ouvertes)
# 0.867 : le Druide : chaque recette se joue sans erreur ; une recette fausse est dite
R = os.path.join(racine, "gobatix", "recettes")
for f in sorted(os.listdir(R)):
    r = subprocess.run([exe, "--potion", os.path.join(R, f), os.path.join(T, "o")], capture_output=True, text=True, encoding="utf-8",
                       stdin=subprocess.DEVNULL)
    png = open(os.path.join(T, "o.png"), "rb").read()
    dire(r.returncode == 0 and "tient debout" in r.stdout and png[:4] == b"\x89PNG", "la recette " + f, r.stdout + r.stderr)
faux = os.path.join(T, "faux.potion")
open(faux, "w", encoding="utf-8").write("matiere bois\nboule 60 60 128 20\nbulle 3\nboule 200 200 128 20\n")
r = subprocess.run([exe, "--potion", faux, os.path.join(T, "o")], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
dire(r.returncode == 1 and "ligne 3" in r.stdout and "faux, 2 morceaux" in r.stdout, "le Druide juge une recette fausse", r.stdout)
shutil.rmtree(T, ignore_errors=True)
print("Gobatix : " + ("tout est conforme" if not rate else "%d raté(s)" % rate))
sys.exit(1 if rate else 0)
