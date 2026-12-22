#!/usr/bin/env python3
"""0.939 : la signature des mots de vtxc128 (vtxc/vtxc128.mots) écrite dans vtxc/vtx.vtx (la constante SIGNATURE_COMPILATEUR) :
l'intron « compilateur » des ADN que range l'outil vtx, le même que celui de la machine Rust. À lancer après « lugus renouveler »
(« vtx construire » fait la même chose, sans Python : vtx signer).

    python3 vtxc/signature_vtx.py [--verifier]"""
import os
import re
import sys

ici = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ici), "chimie"))
import adn  # noqa: E402

chemin = os.path.join(ici, "vtx.vtx")
src = open(chemin, encoding="utf-8").read()
s = str(adn.signature_compilateur())
m = re.search(r"\nconstante SIGNATURE_COMPILATEUR = (\d+);", src)
if m.group(1) == s:
    print("vtx.vtx : la signature du compilateur, déjà à jour")
elif "--verifier" in sys.argv:
    sys.exit("vtx.vtx : la signature du compilateur n'est pas celle de vtxc128.mots (python3 vtxc/signature_vtx.py)")
else:
    open(chemin, "w", encoding="utf-8", newline="\n").write(src[:m.start(1)] + s + src[m.end(1):])
    print("vtx.vtx : la signature du compilateur écrite :", s)
