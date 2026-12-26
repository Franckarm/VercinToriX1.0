#!/usr/bin/env python3
"""0.860 : recopie ogmios/ogmios.vtx dans vtxc/vtx.vtx, l'outil (la fonction texte_ogmios ; 0.939, avant dans vtxc128.vtx) : la graine (vtx seul) porte Ogmios et
l'écrit à l'installation (vtx installer).

    python3 vtxc/ogmios_embarque.py"""
import os

ici = os.path.dirname(os.path.abspath(__file__))
chemin = os.path.join(ici, "vtx.vtx")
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
# 0.949 : un seul « hex; », celui d'Ogmios, en tête : ceux des modules recopiés s'en vont
tete, reste_ = og.split("\nhex;", 1)
og = tete + "\nhex;" + "\n".join(l for l in reste_.split("\n") if not l.startswith("hex;"))
lit = og.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
nouveau = 'fonction texte_ogmios() {\n    retour "' + lit + '";\n}\n'
if "fonction texte_ogmios() {" in src:
    debut = src.index("fonction texte_ogmios() {")
    fin = src.index("\n}\n", debut) + 3
else:
    debut = fin = len(src)
    nouveau = "// 0.860 : Ogmios, porté par la graine (ogmios/ogmios.vtx, recopié par vtxc/ogmios_embarque.py)\n" + nouveau
if src[debut:fin] != nouveau:
    open(chemin, "w", encoding="utf-8").write(src[:debut] + nouveau + src[fin:])
    print("vtx.vtx : Ogmios recopié")
else:
    print("vtx.vtx : Ogmios déjà à jour")
