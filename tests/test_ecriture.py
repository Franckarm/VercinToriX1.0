#!/usr/bin/env python3
"""0.943 : écrire comme en Rust, et les types que l'on n'écrit pas (docs/vtx-langage.md, sections 33 et 34). Chaque programme de
tests/ecriture : les deux compilateurs, les mêmes mots ; la machine Rust et le code machine, la sortie attendue (NOM.txt). Ceux qui
commencent par « refus_ » : le même refus, à la même ligne (NOM.txt). « --refaire » : réécrire les sorties attendues, par le code
machine ; les lire avant de les garder."""
import os
import shutil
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
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
D = os.path.join(ici, "ecriture")
T = tempfile.mkdtemp(prefix="ecriture-")
E = os.path.join(T, "e")                      # vtx garde le programme forgé à côté du texte : jouer une copie
shutil.copytree(D, E)
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
REFAIRE = "--refaire" in sys.argv
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600, stdin=subprocess.DEVNULL)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")


def refus(t):
    """« ligne 3 : … » : la ligne et le message, sans le reste"""
    i = t.find("ligne ")
    return t[i:].split("\n")[0].strip() if i >= 0 else t.strip()[:200]


noms = sorted(f[:-4] for f in os.listdir(D) if f.endswith(".vtx") and f not in ("geo.vtx", "couleur_hex.vtx", "brosses.vtx"))
for n in noms:
    p, attendu = os.path.join(E, n + ".vtx"), os.path.join(D, n + ".txt")
    src = open(p, encoding="utf-8").read()
    try:
        py, dit = vtx128.assembler(vtx128.compiler(src, dossier=E), True)[0], ""
    except vtx128.VtxError as e:
        py, dit = None, str(e)
    m = os.path.join(T, "x.mots")
    if os.path.exists(m):
        os.remove(m)
    code, sortie = jouer(V, "compiler", p, m)
    if n.startswith("refus_"):
        if REFAIRE:
            open(attendu, "w", encoding="utf-8", newline="").write(refus(dit) + "\n" + refus(sortie) + "\n")
        a = open(attendu, encoding="utf-8").read().split("\n")
        dire(py is None and code != 0 and refus(dit) == a[0] and refus(sortie) == a[1], f"{n} : le même refus",
             f"attendu {a[:2]}\n      vtx128.py : {refus(dit)}\n      vtx : {refus(sortie)}")
        continue
    vt = [int(x) for x in open(m).read().split(";")[0].split(",") if x] if code == 0 and os.path.exists(m) else None
    # 0.960 : ces deux-là comparent ou copient des structures : vtx regarde leur contenu, vtx128.py leur place ; la sortie, elle, est la même
    dire(py is not None and (py == vt or (vt and n in ("biblio_a", "biblio_s"))), f"{n} : les mêmes mots", dit or sortie or f"{len(py or [])} et {len(vt or [])} mots")
    code, natif = jouer(V, p)
    if REFAIRE:
        open(attendu, "w", encoding="utf-8", newline="").write(natif)
    a = open(attendu, encoding="utf-8").read()
    dire(natif == a, f"{n} : la sortie, en code machine", natif)
    if os.path.exists(L):
        code, rust = jouer(L, p)
        dire(rust == a, f"{n} : la sortie, sur la machine Rust", rust)
shutil.rmtree(T, ignore_errors=True)
print("Tout est conforme." if not echecs else f"{echecs} échec(s).")
sys.exit(1 if echecs else 0)
