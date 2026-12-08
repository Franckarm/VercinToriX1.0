#!/usr/bin/env python3
"""0.860 : recopie ogmios/ogmios.vtx dans vtxc128.vtx (la fonction texte_ogmios) : la graine (vtx seul) porte Ogmios et
l'écrit à l'installation (vtx installer).

    python3 vtxc/ogmios_embarque.py"""
import os

ici = os.path.dirname(os.path.abspath(__file__))
chemin = os.path.join(ici, "vtxc128.vtx")
src = open(chemin, encoding="utf-8").read()
og = open(os.path.join(os.path.dirname(ici), "ogmios", "ogmios.vtx"), encoding="utf-8").read()
# 0.861 : Lugus écrit en vtx (le pas à pas) est recopié à la place de son importer : l'Ogmios de la graine est d'un seul
# fichier
imp = 'importer "../lugus/lugus.vtx";'
if imp in og:
    lg = open(os.path.join(os.path.dirname(ici), "lugus", "lugus.vtx"), encoding="utf-8").read()
    og = og.replace(imp, "// lugus/lugus.vtx, recopié :\n" + lg)
imp2 = 'importer "police.vtx";'
if imp2 in og:
    og = og.replace(imp2, open(os.path.join(os.path.dirname(ici), "ogmios", "police.vtx"), encoding="utf-8").read())
lit = og.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
nouveau = 'fonction texte_ogmios() {\n    retour "' + lit + '";\n}\n'
if "fonction texte_ogmios() {" in src:
    debut = src.index("fonction texte_ogmios() {")
    fin = src.index("\n}\n", debut) + 3
else:
    debut = fin = src.index("// 0.859m : le runtime du code machine, écrit en vtx")
    nouveau = "// 0.860 : Ogmios, porté par la graine (ogmios/ogmios.vtx, recopié par vtxc/ogmios_embarque.py)\n" + nouveau + "\n"
if src[debut:fin] != nouveau:
    open(chemin, "w", encoding="utf-8").write(src[:debut] + nouveau + src[fin:])
    print("vtxc128.vtx : Ogmios recopié")
else:
    print("vtxc128.vtx : Ogmios déjà à jour")
