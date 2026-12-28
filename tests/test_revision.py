#!/usr/bin/env python3
"""0.960 : la révision du langage. Un seul compilateur évolue, celui qui est écrit en vtx : ces essais ne passent que par l'outil (vtx128.py ne connaît pas ces
nouveautés, et reste comme témoin de ce qu'il connaît).
1. tests/revision/NOM.vtx : la sortie attendue (NOM.txt) : le contenu et non la place ; les dictionnaires écrits ; les tournures ; les formes ; deux modules qui
   s'importent l'un l'autre.
2. ce qui ne va pas se dit clairement.
3. le Passeur : du C, du Python, du JavaScript, du Rust, un cahier de cours (tests/revision/ailleurs) : « vtx corriger » les dit en vtx, et ils tournent ;
   « --annuler » les rend.
4. la carte garde le plus proche, le plus grand, et ajoute, d'un seul geste (taranis/carte_gestes.vtx) : le processeur trouve les mêmes nombres.
« --refaire » : réécrire les sorties attendues ; les lire avant de les garder."""
import os
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
D = os.path.join(ici, "revision")
T = tempfile.mkdtemp(prefix="revision-")
E = os.path.join(T, "e")
shutil.copytree(D, E)
ENV = dict(os.environ, VTX_DRUIDE="non", VTX_UTILISATEUR=os.path.join(T, "u"))
REFAIRE = "--refaire" in sys.argv
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, ou=E, entree=""):
    r = subprocess.run([V, *a], capture_output=True, cwd=ou, env=ENV, timeout=600, input=entree.encode())
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")


# 1. les programmes
for n in sorted(f[:-4] for f in os.listdir(D) if f.endswith(".vtx") and not f.startswith("croise_")):
    _, t = jouer(n + ".vtx")
    attendu = os.path.join(D, n + ".txt")
    if REFAIRE:
        open(attendu, "w", encoding="utf-8", newline="").write(t)
    dire(t == open(attendu, encoding="utf-8").read(), n + " : la sortie attendue", t)

# 2. ce qui ne va pas se dit
for nom, src, dits in [
        ("une valeur jamais dite", "x = 5\nafficher x\n", ["ligne 1", "x est"]),
        ("un logique n'est pas une condition", "x est faux\nrépéter jusqu'à x :\n    x devient vrai\n", ["ligne 2", "quatre valeurs"]),
        ("une forme sans l'un de ses cas", "forme F { a(x), b }\nf est a(1)\nf ?\n    a(x) : afficher x\n", ["b"]),
        ("« fin » mal aligné", "si 1 > 0 :\n    afficher 1\n  fin\n", ["ligne 3", "fin"]),
        ("du C dans un .vtx", "#include <stdio.h>\nint main() {\n    printf(\"a\");\n    return 0;\n}\n", ["comme en C", "vtx corriger"])]:
    open(os.path.join(E, "faute.vtx"), "w", encoding="utf-8").write(src)
    code, t = jouer("faute.vtx")
    dire(code != 0 and all(d in t for d in dits), nom + " : c'est dit", t)

# 3. le Passeur
A = os.path.join(E, "ailleurs")
for f in sorted(x for x in os.listdir(A) if x.endswith(".txt") and not x.endswith(".sortie.txt")):
    n = f[:-4]
    source = open(os.path.join(A, f), encoding="utf-8").read()
    open(os.path.join(A, n + ".vtx"), "w", encoding="utf-8", newline="").write(source)
    code, dit = jouer("corriger", n + ".vtx", ou=A)
    _, t = jouer(n + ".vtx", ou=A, entree="4\n5\n6\n7\n")
    attendu = os.path.join(D, "ailleurs", n + ".sortie.txt")
    if REFAIRE:
        open(attendu, "w", encoding="utf-8", newline="").write(t)
    langue = dit.split("c'est écrit comme ")[-1].split(" :")[0] if "comme" in dit else "?"
    dire("se compile" in dit and t == open(attendu, encoding="utf-8").read(), f"{n} ({langue}) : traduit, et il tourne", dit + t)
    jouer("corriger", n + ".vtx", "--annuler", ou=A)
    dire(open(os.path.join(A, n + ".vtx"), encoding="utf-8", newline="").read() == source, f"{n} : rendu comme il était")

# 4. les gestes de la carte, joués par le processeur
shutil.copy(os.path.join(racine, "taranis", "carte_gestes.vtx"), T)
_, t = jouer("carte_gestes.vtx", ou=T)
lignes = [x for x in t.split("\n") if x and not x.startswith("taranis")]
dire(len(lignes) == 4 and all(x.split()[1] == "1" for x in lignes) and "promesse 10995" in t, "le plus proche, le plus grand, l'ajout : les mêmes nombres que par une seule boucle ; la promesse est faite à la carte", t)

shutil.rmtree(T, ignore_errors=True)
print("la révision du langage : " + ("tout est conforme" if not echecs else f"{echecs} échec(s)"))
sys.exit(echecs != 0)
