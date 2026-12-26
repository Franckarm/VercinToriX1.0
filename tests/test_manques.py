#!/usr/bin/env python3
"""0.950 : ce qui manque sans qu'on l'ait demandé arrête le programme et dit la ligne (docs/vtx-langage.md, section 39) : une division par
zéro, un tableau vide, un texte qui n'est pas un nombre. Sur les deux machines des mots (Rust, Python) et en code machine ; dans un fichier
« hex; », rien ne change. Ce qui se demande : tests/ecriture/manques.vtx et tests/phrases/manques.vtx (test_ecriture, test_phrases)."""
import os
import re
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, os.path.join(racine, "spu128"), ici]
import vtx128  # noqa: E402
from outil import outil  # noqa: E402

vtx128.COMPAT_64 = False
V = outil()
EXE = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXE)
T = tempfile.mkdtemp(prefix="manques-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
ZERO, VIDE, NOMBRE = "une division par zéro", "rien à prendre dans un tableau vide", "ce texte n'est pas un nombre"
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=300, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), r.stderr.decode("utf-8", "replace").replace("\r\n", "\n")


CAS = [  # ce qu'on écrit, ce que dit la machine (None : rien, la valeur)
    ("10 / n", ZERO), ("10 % n", ZERO), ("moitie(4, n)", ZERO), ("(10 / (n + 1))", None), ("somme([]) / longueur([])", ZERO),
    ("premier([])", VIDE), ("dernier([])", VIDE), ("maximum([])", VIDE), ("minimum([])", VIDE), ("retirer([])", VIDE), ("premier([7])", None),
    ('nombre("abc")', NOMBRE), ('nombre("12x")', NOMBRE), ('nombre("")', NOMBRE), ('nombre("-")', NOMBRE), ('nombre(" +12 ")', None),
    ("10 / n sinon 3", None), ("premier([]) sinon 4", None), ('nombre("abc") sinon 5', None), ("1.0 / 0.0", None),
]
for dunon in ("", "dunon;\n"):
    for quoi, attendu in CAS:
        src = dunon + "fonction moitie(a, b) { retour a / b; }\nfonction principal() {\n    soit n = 0;\n    afficher(\"avant\");\n" \
            + f"    afficher({quoi});\n    afficher(\"apres\");\n}}\n"
        ligne = (1 if "moitie" in quoi else 5) + bool(dunon)
        f = os.path.join(T, "p.vtx")
        open(f, "w", encoding="utf-8").write(src)
        exe = os.path.join(T, "p" + EXE)
        if os.path.exists(exe):
            os.remove(exe)
        d = f"{quoi}{' (64 bits)' if dunon else ''}"
        rend = []
        code, s, e = jouer(L, f)
        rend.append(("la machine Rust", code, s, e))
        jouer(V, "forger", f, "-o", exe)
        rend.append(("le code machine",) + (jouer(exe) if os.path.exists(exe) else (-1, "", "pas forgé")))
        for qui, code, s, e in rend:
            if attendu is None:
                dire(code == 0 and s.startswith("avant\n") and s.endswith("apres\n"), f"{d} : une valeur, sur {qui}", (code, s, e))
            else:
                dire(code != 0 and s == "avant\n" and attendu in e and re.search(rf"ligne {ligne}\b", e) is not None,
                     f"{d} : arrêté, ligne {ligne}, sur {qui}", (code, s, e))
# la machine Python, et un module : la ligne et le fichier
open(os.path.join(T, "m.vtx"), "w", encoding="utf-8").write("fonction part(a, b) {\n    retour a / b;\n}\n")
open(os.path.join(T, "h.vtx"), "w", encoding="utf-8").write("hex;\nfonction part(a, b) { retour a / b; }\nfonction un(t) { retour premier(t) + nombre(\"x\"); }\n")
f = os.path.join(T, "q.vtx")
open(f, "w", encoding="utf-8").write('importer "m.vtx" comme m;\nfonction principal() { afficher(m.part(6, 0)); }\n')
r = jouer(L, f)
dire(r[0] != 0 and ZERO in r[2] and "ligne 2 du module 1" in r[2], "dans un module : sa ligne, son numéro, sur la machine Rust", r)
exe = os.path.join(T, "q" + EXE)
jouer(V, "forger", f, "-o", exe)
r = jouer(exe) if os.path.exists(exe) else (-1, "", "pas forgé")
dire(r[0] != 0 and ZERO in r[2] and "ligne 2" in r[2] and "m.vtx" in r[2], "dans un module : sa ligne, son nom, en code machine", r)
r = jouer(sys.executable, os.path.join(racine, "vtx128.py"), "run", f)
dire(ZERO in r[1] + r[2] and "ligne 2" in r[1] + r[2], "dans un module, sur la machine Python", r)
open(f, "w", encoding="utf-8").write('importer "h.vtx" comme h;\nfonction principal() { afficher(h.part(6, 0), h.un([])); }\n')
r = jouer(L, f)
dire(r[0] == 0 and r[1] == "-1 0\n", "un module écrit avec « hex; » : rien ne change", r)
print("Tout est conforme." if not echecs else f"{echecs} échec(s).")
sys.exit(1 if echecs else 0)
