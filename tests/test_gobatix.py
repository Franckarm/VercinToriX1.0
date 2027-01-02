#!/usr/bin/env python3
"""Le nouveau Gobatix (0.958), sans fenêtre. Ses modules (tests/gobatix/epreuve.vtx), ses maillages fermés, le tissu et la peau Hex (0.959 :
tests/gobatix/tissu.vtx), ses recettes, son scénario (la
souris et les touches rejouées), et l'image de la carte graphique, pareille à celle du processeur quand une carte est là.

    python3 tests/test_gobatix.py"""
import collections
import os
import shutil
import subprocess
import sys
import tempfile

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = ".exe" if os.name == "nt" else ""
sys.path[:0] = [os.path.join(racine, "tests")]
from outil import outil  # noqa: E402

VTX = os.environ.get("VTX") or outil()
T = tempfile.mkdtemp(prefix="gobatix-")
ENV = dict(os.environ, VTX_DRUIDE="non")
rate = 0


def dire(ok, nom, plus=""):
    global rate
    rate += not ok
    print(("OK   " if ok else "RATÉ ") + nom + ("" if ok else " : " + str(plus)[-600:]), flush=True)


def jouer(*a, env=ENV):
    return subprocess.run(list(a), capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env=env, cwd=T)


def forger(source, sortie):
    r = jouer(VTX, "forger", os.path.join(racine, *source), "-o", sortie)
    dire(r.returncode == 0 and os.path.exists(sortie), "forgé en code machine : " + "/".join(source), r.stdout + r.stderr)


# 1. ses modules
epreuve = os.path.join(T, "epreuve" + EXT)
forger(("tests", "gobatix", "epreuve.vtx"), epreuve)
r = jouer(epreuve, T + os.sep)
lignes = [l for l in r.stdout.splitlines() if l[:2] in ("0 ", "1 ")]
for l in lignes:
    dire(l[0] == "1", l[2:])
dire(r.returncode == 0 and len(lignes) == 46, "l'épreuve est allée au bout", "%d lignes\n%s%s" % (len(lignes), r.stdout, r.stderr))

# 2. les maillages : fermés (chaque arête entre deux faces, dans les deux sens)
for fichier, quoi in (("adapte.obj", "les polygones adaptés"), ("regulier.obj", "les polygones réguliers"), ("coque.obj", "la coque, sans les creux")):
    som, aretes, mauvais = 0, collections.Counter(), 0
    chemin = os.path.join(T, fichier)
    for l in open(chemin, encoding="utf-8") if os.path.exists(chemin) else ():
        m = l.split()
        if m[0] == "v":
            som += 1
        elif m[0] == "f":
            f = [int(x.split("/")[0]) for x in m[1:]]
            mauvais += min(f) < 1 or len(set(f)) < len(f)
            for a, b in zip(f, f[1:] + f[:1]):
                aretes[(a, b)] += 1
    ouvertes = sum(1 for (a, b), n in aretes.items() if aretes[(b, a)] != n)
    dire(mauvais == 0 and som > 800, "%s : %d sommets, chaque face les a" % (quoi, som), mauvais)
    dire(bool(aretes) and ouvertes == 0, quoi + " : fermé, ses faces tournées du même côté", ouvertes)

# le tissu qui suit les formes, et sa peau Hex (0.959)
tissu = os.path.join(T, "tissu" + EXT)
forger(("tests", "gobatix", "tissu.vtx"), tissu)
r = jouer(tissu, T + os.sep)
lignes = [l for l in r.stdout.splitlines() if l[:2] in ("0 ", "1 ")]
for l in lignes:
    dire(l[0] == "1", l[2:])
dire(r.returncode == 0 and len(lignes) == 41, "l'épreuve du tissu est allée au bout", "%d lignes\n%s%s" % (len(lignes), r.stdout, r.stderr))

# le tissu tendu sur l'ossature : des pièces anguleuses (0.961)
angles = os.path.join(T, "angles" + EXT)
forger(("tests", "gobatix", "angles.vtx"), angles)
r = jouer(angles)
lignes = [l for l in r.stdout.splitlines() if l[:2] in ("0 ", "1 ")]
for l in lignes:
    dire(l[0] == "1", l[2:])
dire(r.returncode == 0 and len(lignes) == 20, "l'épreuve des angles est allée au bout", "%d lignes\n%s%s" % (len(lignes), r.stdout, r.stderr))

symetrie = os.path.join(T, "symetrie" + EXT)
forger(("tests", "gobatix", "symetrie.vtx"), symetrie)
r = jouer(symetrie)
lignes = [l for l in r.stdout.splitlines() if l[:2] in ("0 ", "1 ")]
for l in lignes:
    dire(l[0] == "1", l[2:])
dire(r.returncode == 0 and len(lignes) == 14, "l'épreuve de la symétrie est allée au bout", "%d lignes\n%s%s" % (len(lignes), r.stdout, r.stderr))

# les nids d'abeille (0.962)
nids = os.path.join(T, "nids" + EXT)
forger(("tests", "gobatix", "nids.vtx"), nids)
r = jouer(nids, os.path.join(T, "traits.gob"))
lignes = [l for l in r.stdout.splitlines() if l[:2] in ("0 ", "1 ")]
for l in lignes:
    dire(l[0] == "1", l[2:])
dire(r.returncode == 0 and len(lignes) == 14, "l'épreuve des nids est allée au bout", "%d lignes\n%s%s" % (len(lignes), r.stdout, r.stderr))

# 3. le Druide : chaque recette se joue sans faute ; une recette fausse est dite, à sa ligne
exe = os.path.join(T, "gobatix" + EXT)
forger(("gobatix", "gobatix.vtx"), exe)
R = os.path.join(racine, "gobatix", "recettes")
for f in sorted(os.listdir(R)):
    r = jouer(exe, "--potion", os.path.join(R, f), os.path.join(T, "o"))
    png = open(os.path.join(T, "o.png"), "rb").read() if os.path.exists(os.path.join(T, "o.png")) else b""
    dire(r.returncode == 0 and "tient debout" in r.stdout and png[:4] == b"\x89PNG", "la recette " + f, r.stdout + r.stderr)
faux = os.path.join(T, "faux.potion")
open(faux, "w", encoding="utf-8").write("matiere bois\nboule 60 60 128 20\nbulle 3\nboule 200 200 128 20\n")
r = jouer(exe, "--potion", faux, os.path.join(T, "o"))
dire(r.returncode == 1 and "ligne 3" in r.stdout and "2 morceaux" in r.stdout, "le Druide juge une recette fausse", r.stdout)
mauvais = os.path.join(T, "mauvais.potion")
open(mauvais, "w", encoding="utf-8").write("finesse 256\nobjet licorne 128 0 128 0.5\nobjet\n")
r = jouer(exe, "--potion", mauvais, os.path.join(T, "o"))
dire("ligne 2" in r.stdout and "licorne" in r.stdout and "ligne 3" in r.stdout, "le Druide dit un objet inconnu", r.stdout)


# 4. l'atelier entier, sans l'ouvrir : la souris et les touches rejouées, au processeur
g = os.path.join(T, "gestes.txt")
open(g, "w", encoding="utf-8").write("""souris 10 10 0
photo un.ppm
souris 300 300 0
souris 300 300 1
souris 330 310 1
souris 330 310 0
photo deux.ppm
touche 26
souris 10 10 0
photo trois.ppm
druide un casque gaulois en or
dire
druide deux menhirs et une maison
dire
druide un dragon
dire
druide apprends hameau
dire
druide un hameau
dire
enregistrer essai
druide un hameau
dire
druide oublie hameau
dire
""")
r = jouer(exe, "-", "--scenario", g, "brut")
for t in ("voici : casque (or)", "voici : menhir, menhir, maison", "inconnu : je n'ai pas cette recette", "je sais maintenant faire : hameau", "Ctrl+S d'abord",
          "voici : hameau, appris de vous", "j'ai oublié : hameau"):
    dire(t in r.stdout, "le Druide répond « %s »" % t, r.stdout + r.stderr)
a, b = (jouer(exe, "--comparer", "un.ppm", x) for x in ("deux.ppm", "trois.ppm"))
dire(a.returncode == 1 and "points" in a.stdout, "un coup de pinceau, à la souris, change la vue", a.stdout + a.stderr)
haut = [open(os.path.join(T, x), "rb").read()[15:15 + 900 * 560 * 3] for x in ("un.ppm", "trois.ppm")]      # sans le pied : il dit ce qu'on vient de faire
dire(len(haut[0]) == 900 * 560 * 3 and haut[0] == haut[1], "Ctrl+Z rend la vue d'avant, au point près", b.stdout + b.stderr)

# 5. la Vannerie, à la souris : la peau Hex montrée, écrite, puis rouverte sans la matière (0.959)
def clic(x, y):
    return "".join("souris %d %d %d\n" % (x, y, k) for k in (0, 1, 0))


open(g, "w", encoding="utf-8").write("druide un menhir\n" + clic(759, 24) + clic(938, 153) + "dire\n" + clic(1144, 312) + "souris 500 400 0\ndire\nphoto peau1.ppm\n" + clic(1030, 657) + "dire\n" + clic(1030, 489)
                                     + "dire\nsouris 500 400 0\nouvrir modele.peau\nsouris 500 400 0\ndire\n")
r = jouer(exe, "-", "--scenario", g, "brut", "large", "plein")
dites = [l for l in r.stdout.splitlines() if "; gestes" in l]
for k, t in enumerate((" ; écart à la peau : ", "la peau Hex : ", "modele.peau écrit", "modele.glb écrit", "la peau Hex : ")):
    dire(len(dites) == 5 and t in dites[k], "la Vannerie, %d : « %s »" % (k + 1, t), r.stdout + r.stderr)
petit, gros = (os.path.getsize(os.path.join(T, "modele" + e)) if os.path.exists(os.path.join(T, "modele" + e)) else 0 for e in (".peau", ".glb"))
dire(0 < petit * 20 < gros, "la peau pèse vingt fois moins que le même détail en triangles (%d octets, %d)" % (petit, gros))

r = jouer(exe, "--essai", "ailleurs")
dire(r.returncode == 1 and "je ne connais pas" in r.stdout, "une option inconnue se dit, et la fenêtre ne s'ouvre pas", r.stdout + r.stderr)

print("Gobatix : " + ("tout est conforme" if not rate else "%d raté(s)" % rate))
shutil.rmtree(T, ignore_errors=True)
sys.exit(1 if rate else 0)
