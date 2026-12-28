#!/usr/bin/env python3
"""0.943 : une valeur à sa place (docs/vtx-langage.md, section 34) : chaque ligne de tests/ecriture/places.lst est le corps d'un programme
où une valeur n'est pas du type attendu (ou l'est, pour les témoins) ; les deux compilateurs disent la même chose, celle de places.txt.
« --refaire » : réécrire places.txt ; le lire avant de le garder."""
import os
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, ici]
import vtx128  # noqa: E402
from outil import outil  # noqa: E402

vtx128.COMPAT_64 = False
V = outil()
AVANT = """enumeration E { a, b }
structure P { x }
structure S { nom: texte, n: entier, t: texte[], noms: texte[], ns: entier[], p: P, k: flottant, e: E }
fonction ft(t: texte) { afficher(t); }
fonction fn(n: entier) { afficher(n); }
fonction fa(t: texte[]) { afficher(t); }
fonction fp(p: P) { afficher(p); }
"""
liste = [l for l in open(os.path.join(ici, "ecriture", "places.lst"), encoding="utf-8").read().split("\n") if l]
attendus = os.path.join(ici, "ecriture", "places.txt")
T = tempfile.mkdtemp(prefix="places-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))


def message(t):
    i = t.find("ligne ")
    m = t[i:].split("\n")[0].strip() if i >= 0 else t.strip()
    return m.split(" : ", 1)[1] if " : " in m else m


dits, echecs = [], 0
NEUVES = {"afficher([1] == [1]);"}                       # 0.960 : vtx compare le contenu de deux tableaux ; vtx128.py, témoin, le refuse toujours
for l in liste:
    p, m = os.path.join(T, "p.vtx"), os.path.join(T, "p.mots")
    src = AVANT + "fonction principal() { " + l + " }\n"
    open(p, "w", encoding="utf-8").write(src)
    if os.path.exists(m):
        os.remove(m)
    r = subprocess.run([V, "compiler", p, m], capture_output=True, cwd=T, env=ENV, timeout=600)
    sortie = (r.stdout + r.stderr).decode("utf-8", "replace")
    vt = [int(x) for x in open(m).read().split(";")[0].split(",") if x] if r.returncode == 0 and os.path.exists(m) else None
    try:
        py, dit = vtx128.assembler(vtx128.compiler(src, dossier=T), True)[0], "accepté"
    except vtx128.VtxError as e:
        py, dit = None, message(str(e))
    v = "accepté" if vt is not None else message(sortie)
    if (py != vt or dit != v) and not (l in NEUVES and py is None and vt is not None):
        # (une opération sur une référence : les deux le disent autrement, depuis toujours)
        if not (py is None and vt is None and "référence" in dit and "référence" in v):
            echecs += 1
            print(f"ÉCHEC {l}\n      vtx128.py : {dit}\n      vtx : {v}", flush=True)
    dits.append(v)
if "--refaire" in sys.argv:
    open(attendus, "w", encoding="utf-8", newline="").write("\n".join(dits) + "\n")
a = open(attendus, encoding="utf-8").read().split("\n")[:-1]
for l, d, x in zip(liste, dits, a):
    if d != x:
        echecs += 1
        print(f"ÉCHEC {l}\n      attendu : {x}\n      dit : {d}", flush=True)
print(f"{len(liste)} valeurs : {sum(d != 'accepté' for d in dits)} refusées, {sum(d == 'accepté' for d in dits)} acceptées")
print("une valeur à sa place : " + ("tout est conforme" if not echecs and len(a) == len(dits) else f"{echecs} échec(s)"))
sys.exit(1 if echecs or len(a) != len(dits) else 0)
