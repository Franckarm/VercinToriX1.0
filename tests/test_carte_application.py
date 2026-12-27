#!/usr/bin/env python3
"""0.958 : la carte graphique dans une application (docs/vtx-langage.md, section 47) : carte_ouverte, carte_lit, carte_ecrit, carte_change. Sans
carte : les mêmes nombres, en code machine et sur la machine Rust. Pour Windows : chaque boucle « en segments » va à la carte, celles de Gobatix
aussi, et leur noyau ne grossit pas sans qu'on le voie. Sous Windows, avec une carte : les nombres, et l'erreur d'un fil qui lit une page partie.

    python3 tests/test_carte_application.py"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, ici]
from outil import outil  # noqa: E402

V = os.environ.get("VTX") or outil()
EXT = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXT)
T = tempfile.mkdtemp(prefix="carte-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1")
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[-900:]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600, stdin=subprocess.DEVNULL)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")


p = os.path.join(T, "carte_application.vtx")
shutil.copy(os.path.join(racine, "taranis", "carte_application.vtx"), p)
ATTENDU = "0 1 345572727564\n1 1 551030859400\n2 1 1046147463534\n33\n50\n"
exe = os.path.join(T, "a" + EXT)
code, dit = jouer(V, "forger", p, "-o", exe)
dire(code == 0, "forgé en code machine", dit)
code, dit = jouer(exe)
dire(code == 0 and dit == ATTENDU, "les nombres, en code machine", dit)
if os.path.exists(L):
    code, dit = jouer(L, p)
    dire(code == 0 and dit == ATTENDU, "les mêmes, sur la machine Rust", dit)
code, dit = jouer(V, "forger", p, "--windows", "-o", os.path.join(T, "w.exe"))
dire(code == 0 and dit.count(": sur la carte (") == 3 and "au processeur" not in dit, "pour Windows : les trois boucles à la carte", dit)
if os.name == "nt":
    code, dit = jouer(exe, "erreur")
    if "carte : 1" in dit:
        dire(code != 0 and dit.startswith(ATTENDU) and "lit une page qui est sur la carte graphique" in dit, "un fil qui lit une page partie : l'erreur le dit", dit)
        q = os.path.join(T, "oubli.vtx")
        open(q, "w", encoding="utf-8").write("dunon;\ntaranis;\ncube a @2 frequence 40; cube b @2 frequence 41; cube c @2 frequence 42;\n"
                                             "pour i dans 0..70000 { @a[i] = i; @b[i] = 5; }\ncarte_ouverte(); carte_lit(40, 70000); carte_ecrit(42, 70000);\n"
                                             "pour i dans 0..70000 en segments { @c[i] = @a[i] + @b[i]; }\nafficher(@c[10]);\n")
        code, dit = jouer(V, q)
        dire(code != 0 and "ligne 6" in dit and "carte_lit(41, taille)" in dit, "un cube que rien n'annonce : l'erreur le dit", dit)
    else:
        print("     (pas de carte graphique ici : l'erreur du fil n'est pas essayée)")

# Gobatix : ses trois noyaux (où le rayon touche, la vue, la somme des images)
code, dit = jouer(V, "forger", os.path.join(racine, "gobatix", "gobatix.vtx"), "--windows", "-o", os.path.join(T, "g.exe"))
mots = [int(x) for x in re.findall(r"carte\.vtx, ligne \d+ : sur la carte \((\d+) mots", dit)]
dire(code == 0 and len(mots) == 3 and "au processeur" not in dit, "Gobatix : ses trois boucles à la carte", dit)
dire(max(mots or [10 ** 9]) < 60000, "Gobatix : ses noyaux font %s mots (60 000 au plus)" % ", ".join(map(str, mots)))

shutil.rmtree(T, ignore_errors=True)
print("la carte dans une application : " + ("tout est conforme" if not echecs else "%d échec(s)" % echecs))
sys.exit(1 if echecs else 0)
