#!/usr/bin/env python3
"""0.880 : le côté de Claude du parloir du Druide (druide/parloir.vtx) : écrire une question signée, lire une réponse et
vérifier sa somme (FNV-1a de 32 bits de tout ce qui précède « somme », chaque ligne suivie de son retour).

    python3 outils/parloir.py question N "DEMANDE" [-o DOSSIER]      écrit DOSSIER/q-NNNN.txt
    python3 outils/parloir.py lire FICHIER                          dit l'état, les lignes, et si la somme est juste"""
import os
import sys


def empreinte(t):
    h = 2166136261
    for ch in t:
        h = ((h ^ ord(ch)) * 16777619) % 4294967296
    return h


def signe(corps):
    return corps + "somme %d\n" % empreinte(corps)


def question(n, demande):
    return signe("parloir 1\nde claude\nnumero %d\ndemande %s\n" % (n, demande))


def lire(t):
    corps, somme = "", None
    for l in t.replace("\r", "").split("\n"):
        l = l.rstrip(" ")
        if l.startswith("somme ") and somme is None:
            somme = l[6:]
        elif l and somme is None:
            corps += l + "\n"
    juste = somme == str(empreinte(corps))
    etat = next((l[5:] for l in corps.split("\n") if l.startswith("etat ")), "?")
    return juste, etat, corps


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "question":
        d = sys.argv[sys.argv.index("-o") + 1] if "-o" in sys.argv else "."
        n = int(sys.argv[2])
        p = os.path.join(d, "q-%04d.txt" % n)
        open(p, "w", encoding="utf-8", newline="\n").write(question(n, sys.argv[3]))
        print(p)
    elif len(sys.argv) == 3 and sys.argv[1] == "lire":
        juste, etat, corps = lire(open(sys.argv[2], encoding="utf-8").read())
        print("somme " + ("juste" if juste else "FAUSSE : le message est abîmé") + " ; état : " + etat)
        print(corps, end="")
    else:
        print(__doc__)
