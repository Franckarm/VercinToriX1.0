#!/usr/bin/env python3
"""0.957 : une variable se lit quand elle a sûrement une valeur (docs/vtx-langage.md, section 46). Avant, « si c { soit r = 1; } afficher(r); » montrait 0 quand
c est faux, sans un mot. Et un nom que rien ne déclare se dit même dans une fonction que rien n'appelle ; « t[i] sinon 0 == y » demande des parenthèses.
Les deux compilateurs : les mêmes refus, les mêmes mots.

    python3 tests/test_inconnues.py"""
import os
import random
import re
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
D = tempfile.mkdtemp(prefix="inconnues-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1")
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def python(src):
    try:
        return vtx128.assembler(vtx128.compiler(src, dossier=D), True)[0], ""
    except vtx128.VtxError as e:
        return None, str(e)


def vtx(src, *a):
    p = os.path.join(D, "p.vtx")
    open(p, "w", encoding="utf-8").write(src)
    r = subprocess.run([V, *a, p], capture_output=True, cwd=D, env=ENV, timeout=300)
    return (r.stdout + r.stderr).decode("utf-8", "replace")


def refus(nom, src, attendu, aide=""):
    """le même refus, mot pour mot (sauf « erreur » devant)"""
    m, e = python(src)
    s = vtx(src)
    dire(m is None and e == attendu and s.startswith("erreur " + attendu + "\n") and aide in s, nom, e + "\n      " + s)


def permis(nom, src, sortie):
    m, e = python(src)
    s = vtx(src)
    dire(m is not None and s == sortie, nom, e + "\n      " + s)


ENCORE = "ligne %d : « %s » est encore inconnue ici : elle ne reçoit sa valeur qu'à la ligne %d"
CERTAINS = "ligne %d : « %s » est inconnue dans certains cas : elle ne reçoit sa valeur que si l'on passe par la ligne %d ; donnez-lui une valeur avant"
refus("lue avant son soit", "afficher(x);\nsoit x = 3;\n", ENCORE % (1, "x", 2))
refus("lue avant son soit, dans une fonction", "fonction f(a) {\n    afficher(x);\n    soit x = 3;\n    retour x;\n}\nafficher(f(1));\n", ENCORE % (2, "x", 3))
refus("posée dans un si, lue après", "fonction f(a) {\n    si a { soit r = 5; }\n    retour r;\n}\nafficher(f(1), f(0));\n", CERTAINS % (3, "r", 2))
refus("la première faute du texte, pas celle de la première fonction", "fonction g() { retour 1; }\nfonction f(a) {\n    si a { soit r = 5; }\n    retour r;\n}\nafficher(z);\nsoit z = f(1);\n",
      CERTAINS % (4, "r", 3))
refus("d'un tour de boucle à l'autre", "soit t = 0;\npour i dans 0..4 {\n    si i > 0 { t += p; }\n    soit p = i;\n}\nafficher(t);\n", CERTAINS % (3, "p", 4))
refus("posée dans une boucle, lue après", "soit k = 0;\ntantque k < 3 {\n    soit z = k;\n    k += 1;\n}\nafficher(z);\n", CERTAINS % (6, "z", 3))
refus("répéter", "fonction h(n) {\n    répéter n fois { soit q = 1; }\n    retour q;\n}\nafficher(h(2));\n", CERTAINS % (3, "q", 2))
refus("essayer", "essayer { soit a = 5; } sinon (e) { afficher(e); }\nafficher(a);\n", CERTAINS % (2, "a", 1))
refus("les phrases", "x est 4\nsi x > 3 : y est 5\nafficher y\n", CERTAINS % (3, "y", 2))
refus("un tableau", "si 2 > 1 { soit t = [1, 2]; }\nafficher(t[0]);\n", CERTAINS % (2, "t", 1))
permis("une sortie avant : la suite est sûre", "fonction f(a) {\n    si a > 1 { retour 0; } sinon { a = 2; }\n    soit r = a;\n    retour r;\n}\nafficher(f(1), f(3));\n", "2 0\n")
permis("donnée dans chaque branche", "fonction f(a) {\n    soit r = \"\";\n    si a > 1 { r = \"un\"; } sinon { r = \"deux\"; }\n    retour longueur(r);\n}\nafficher(f(1), f(3));\n", "4 2\n")
permis("la variable d'une boucle, après elle", "pour i dans 0..3 { }\nafficher(i);\n", "3\n")
permis("une boucle sans fin, la valeur donnée avant", "soit v = 1;\ntantque vrai { soit w = v; si w > 3 { arrêter; } v += 1; }\nafficher(v);\n", "4\n")
permis("les quatre valeurs font le tour",
       "fonction g(l: logique) {\n    soit m = 0;\n    selon l { vrai { m = 1; } faux { m = 2; } inconnu { m = 3; } variable { m = 4; } }\n    retour m;\n}\n"
       "afficher(g(vrai), g(faux), g(inconnu), g(variable));\n", "1 2 3 4\n")
permis("une réaction, dans le désordre", "reaction r(a) -> b {\n    x * 2 -> b\n    a + 1 -> x\n}\nafficher(r(2));\n", "6\n")

# ---- une fonction que rien n'appelle est lue aussi
for src, py, vt in (("fonction f() { retour zzz; }\nafficher(1);\n", "ligne 1 : variable « zzz » inconnue", "erreur ligne 1 : variable inconnue : « zzz »"),
                    ("fonction f(nombre_) { retour nombe_; }\nafficher(1);\n", "ligne 1 : variable « nombe_ » inconnue", "vouliez-vous dire « nombre_ » ?"),
                    ("fonction f(a) { b = a; retour b; }\nafficher(1);\n", "ligne 1 : variable « b » inconnue", "erreur ligne 1 : « b » n'est pas encore dit")):   # (0.960 : dit autrement par vtx)
    m, e = python(src)
    s = vtx(src)
    dire(e == py and vt in s, "jamais appelée : " + py, e + "\n      " + s)

# ---- « sinon » suivi d'une comparaison
DEUX = "ligne 2 : « … sinon … %s … » se lit de deux façons : écrivez « (… sinon …) %s … », ou « … sinon (… %s …) »"
T = "soit t = [4, 5]; soit y = 5;\n"
for q, o in (("afficher(t[1] sinon 0 == y);", "=="), ("si t[7] sinon 0 > 3 { afficher(1); }", ">"), ("soit b = t[7] sinon 1 ou t[0] == 4;", "ou"), ("afficher(t[7] sinon 1 && y);", "et")):
    refus("deux lectures : " + q, T + q + "\n", DEUX % (o, o, o))
permis("avec ses parenthèses, et sans comparaison", T + "afficher((t[1] sinon 0) == y, t[7] sinon (0 == y), t[7] sinon t[9] sinon 3 + 4 * 2, t[8] sinon 1 | 6);\n", "1 0 11 7\n")


# ---- au hasard : ce que le compilateur accepte ne lit jamais une variable sans valeur (la valeur 0 d'une place vide se verrait : aucune valeur posée n'est nulle)
def bloc(r, prof, noms, b):
    """des instructions au hasard ; noms : ceux que l'on peut écrire ; « v(x) » arrête le programme si x vaut 0"""
    l = []
    for _ in range(r.randint(1, 4)):
        k = r.random()
        x = r.choice(noms)
        if k < .35:
            l.append(b + f"{x} = {r.randint(1, 9)};")
        elif k < .6:
            l.append(b + f"v({x}, {ord(x)});")
        elif k < .85 and prof < 3:
            l.append(b + f"si g({r.randint(0, 3)}) {{")
            l += bloc(r, prof + 1, noms, b + "    ")
            if r.random() < .6:
                l.append(b + "} sinon {")
                l += bloc(r, prof + 1, noms, b + "    ")
            l.append(b + "}")
        elif prof < 3:
            l.append(b + f"pour i{prof} dans 0..g({r.randint(0, 3)}) {{")
            l += bloc(r, prof + 1, noms, b + "    ")
            l.append(b + "}")
    return l


def programme(r):
    noms = ["a", "b", "c"]
    corps = []
    # chaque nom a un « soit » quelque part : en tête, ou dans un bloc
    for x in noms:
        corps.append(r.choice([f"soit {x} = {r.randint(1, 9)};", f"si g({r.randint(0, 3)}) {{ soit {x} = {r.randint(1, 9)}; }}",
                               f"si g({r.randint(0, 3)}) {{ soit {x} = 1; }} sinon {{ {x} = 2; }}"]))
    r.shuffle(corps)
    return ("fonction g(k) { retour (@2[7] >> k) & 1; }\nfonction v(x, n) { si x == 0 { afficher(\"VIDE\", n); quitter(3); } }\n"
            "fonction f() {\n    " + "\n    ".join(corps) + "\n" + "\n".join(bloc(r, 0, noms, "    ")) + "\n    retour 1;\n}\n"
            "pour m dans 0..16 { @2[7] = m; f(); }\nafficher(\"fini\");\n")


r = random.Random(957)
acceptes = refuses = 0
faux_, autres = [], []
for k in range(160):
    src = programme(r)
    m, e = python(src)
    s = vtx(src)
    if m is None:
        refuses += 1
        if not s.startswith("erreur " + e + "\n"):
            autres.append((e, s[:200], src))
    else:
        acceptes += 1
        if s != "fini\n":
            faux_.append((s[:200], src))
dire(not autres, f"cent soixante programmes au hasard : les mêmes refus ({refuses})", autres[:1])
dire(not faux_ and acceptes > 15 and refuses > 15, f"ce qui est accepté ({acceptes}) ne lit jamais une place vide, par aucun chemin", faux_[:1])

shutil.rmtree(D, ignore_errors=True)
print("les valeurs inconnues : " + ("tout est conforme" if not echecs else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
