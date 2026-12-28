#!/usr/bin/env python3
"""0.956 : les fichiers d'Ogmios, de Sucellos et de Lugus (LIVRES), recopiés dans vtxc/vtx.vtx, l'outil : la graine (vtx seul) les porte et les écrit à
l'installation (vtx installer), puis forge Ogmios. forge/construire.vtx fait le même travail en vtx : la liste est la même dans les deux.

    python3 vtxc/ogmios_embarque.py"""
import os

LIVRES = ["ogmios/ogmios.vtx",
          "ogmios/marche.vtx",
          "ogmios/pas.vtx",
          "ogmios/paillasse.vtx",
          "ogmios/atomes.vtx",
          "ogmios/fischer.vtx",
          "ogmios/lire.vtx",
          "ogmios/molecules.vtx",
          "ogmios/cube.vtx",
          "ogmios/chat.vtx",
          "druide/passeur.vtx",
          "druide/dictionnaire.vtx",
          "sucellos/su.vtx",
          "sucellos/page.vtx",
          "sucellos/orfevre.vtx",
          "sucellos/gravure.vtx",
          "sucellos/chasse.vtx",
          "sucellos/lettres.vtx",
          "lugus/lugus.vtx",
          "exemples128/phrases/broches.vtx",
          "exemples128/phrases/carnet_de_notes.vtx",
          "exemples128/phrases/composer.vtx",
          "exemples128/phrases/conseil.vtx",
          "exemples128/phrases/deviner.vtx",
          "exemples128/phrases/ensemble.vtx",
          "exemples128/phrases/enumerations.vtx",
          "exemples128/phrases/formes.vtx",
          "exemples128/phrases/freinage.vtx",
          "exemples128/phrases/guet.vtx",
          "exemples128/phrases/quatre_verites.vtx",
          "exemples128/phrases/remise.vtx",
          "exemples128/phrases/supposons.vtx",
          "exemples128/phrases/valeurs.vtx",
          "exemples128/phrases/village.vtx"]      # (les exemples : dans exemples/)
MARQUE = "// 0.956 : les livres : Ogmios, Sucellos, Lugus, portés par la graine (vtxc/ogmios_embarque.py et forge/construire.vtx écrivent ce qui suit)\n"
FIN = "// ---- fin des livres\n"
ici = os.path.dirname(os.path.abspath(__file__))
chemin = os.path.join(ici, "vtx.vtx")
src = open(chemin, encoding="utf-8").read()
neuf = MARQUE + "fonction livre(k): texte {\n"
for k, nom in enumerate(LIVRES):
    t = open(os.path.join(os.path.dirname(ici), *nom.split("/")), encoding="utf-8").read()
    t = t.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    neuf += f'    si k == {k} {{ retour "{t}"; }}\n'
neuf += '    retour "";\n}\nfonction livre_nom(k): texte {\n'
for k, nom in enumerate(LIVRES):
    neuf += f'    si k == {k} {{ retour "{nom.replace("exemples128/phrases/", "exemples/")}"; }}\n'
neuf += '    retour "";\n}\n' + FIN
debut = src.index(MARQUE)
fin = src.index(FIN, debut) + len(FIN)
if src[debut:fin] != neuf:
    open(chemin, "w", encoding="utf-8").write(src[:debut] + neuf + src[fin:])
    print("vtx.vtx : les livres recopiés")
else:
    print("vtx.vtx : les livres déjà à jour")
