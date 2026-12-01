#!/usr/bin/env python3
"""0.859m : recopie vtxc/runtime_x64.vtx (le runtime du code machine, écrit en vtx) dans vtxc128.vtx (la fonction
texte_runtime_x64), mot pour mot.

    python3 vtxc/runtime_x64.py"""
import os

ici = os.path.dirname(os.path.abspath(__file__))
chemin = os.path.join(ici, "vtxc128.vtx")
src = open(chemin, encoding="utf-8").read()
rt = open(os.path.join(ici, "runtime_x64.vtx"), encoding="utf-8").read()
# les commentaires de tête restent dans le fichier : le texte commence à la première fonction
rt = rt[rt.index("\nfonction "):]
lit = rt.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
nouveau = 'fonction texte_runtime_x64() {\n    retour "' + lit + '";\n}\n'
if "fonction texte_runtime_x64() {" in src:
    debut = src.index("fonction texte_runtime_x64() {")
    fin = src.index("\n}\n", debut) + 3
else:
    # juste avant le prélude
    debut = fin = src.index("// Le prélude de vtx64.py, mot pour mot")
    nouveau = ("// 0.859m : le runtime du code machine, écrit en vtx (vtxc/runtime_x64.vtx, recopié par vtxc/runtime_x64.py)\n"
               + nouveau + "\n")
if src[debut:fin] != nouveau:
    open(chemin, "w", encoding="utf-8").write(src[:debut] + nouveau + src[fin:])
    print("vtxc128.vtx : runtime du code machine recopié")
else:
    print("vtxc128.vtx : runtime du code machine déjà à jour")
