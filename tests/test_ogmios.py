#!/usr/bin/env python3
"""Ogmios écrit en vtx (ogmios/ogmios.vtx, l'étape 6, premier temps) : Ogmios tourne sur Lugus, dessine dans la toile
et lit le clavier et la souris. Sans écran : « vtx toile128 … --scenario » rejoue des touches image par image, et les
images sont écrites en PNG. On vérifie : les deux compilateurs donnent les mêmes mots ; une édition (flèches, Fin,
caractères accentués, Entrée qui garde le retrait, retour arrière, Suppr, Tab, Début, la souris) puis Ctrl+S donnent le
fichier attendu, fins de ligne \\r\\n gardées ; F5 lance le programme sur une machine fille (vtxc128, exemples rejoués) et
son compte rendu est écrit en bas ; un exemple faux y est dit ; la durée d'une touche, mesurée.

    python3 tests/test_ogmios.py"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path.insert(0, racine)

EXE = os.path.join(racine, "vtx-rs", "target", "release", "vtx" + (".exe" if os.name == "nt" else ""))
LUGUS = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
D = tempfile.mkdtemp(prefix="ogmios-")
for d in ("ogmios", "lugus"):                    # 0.945 : Ogmios écrit à côté de lui (le dernier fichier ouvert) : une copie
    shutil.copytree(os.path.join(racine, d), os.path.join(D, d))
OGMIOS = os.path.join(D, "ogmios", "ogmios.vtx")
echecs = []


def verifier(nom, ok, detail=""):
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok or not detail else " : " + detail), flush=True)
    if not ok:
        echecs.append(nom)


def jouer(fichier, gestes, images=30):
    """Ogmios sur fichier, avec des gestes (image, geste, valeurs…) ; rend la durée"""
    sc = os.path.join(D, "gestes.scenario")
    with open(sc, "w", encoding="utf-8") as f:
        for g in gestes:
            f.write(" ".join(str(x) for x in g) + "\n")
    im = os.path.join(D, "images")
    shutil.rmtree(im, ignore_errors=True)
    t0 = time.time()
    r = subprocess.run([EXE, "toile128", OGMIOS, "--fichier", fichier, "--images", im, "--max", str(images), "--pas",
                        str(images), "--scenario", sc], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=D)
    return time.time() - t0, r


# 1. vtxc128 le compile (0.851 : un seul compilateur)
src = open(OGMIOS, encoding="utf-8").read()
r = subprocess.run([LUGUS, "compiler", OGMIOS, os.path.join(D, "o.mots")], capture_output=True, text=True)
b = [int(x) for x in open(os.path.join(D, "o.mots")).read().split(";")[0].split(",") if x] if r.returncode == 0 else None
verifier(f"ogmios.vtx : compilé par vtxc128 ({len(b or [])} mots)", b is not None, r.stdout + r.stderr)

# 2. une édition, puis Ctrl+S
ESSAI = ("// un essai pour Ogmios\r\nreaction moyenne(a, b) -> m {\r\n    total = a + b     -> t\r\n    = t / 2           -> m\r\n"
         "}\r\nexemple moyenne(4, 6) == 5\r\nfonction principal() {\r\n    afficher(\"bonjour\");\r\n    sortie(moyenne(10, 20));\r\n}\r\n")
f = os.path.join(D, "essai.vtx")
open(f, "w", encoding="utf-8", newline="").write(ESSAI)
BAS, FIN, DEBUT, GAUCHE, SUPPR = 65576, 65571, 65572, 65573, 65582
gestes = [(1, "touche", BAS), (2, "touche", BAS), (3, "touche", FIN)]
gestes += [(4 + i, "touche", ord(c)) for i, c in enumerate(" // été")]
gestes += [(12, "touche", 13), (13, "touche", ord("x")), (14, "touche", 8), (15, "touche", ord("="))]
gestes += [(16, "touche", 32), (17, "touche", ord("7")), (18, "touche", DEBUT), (19, "touche", 9), (20, "touche", SUPPR),
           (21, "touche", SUPPR), (22, "touche", SUPPR), (23, "touche", SUPPR)]
# la souris : un clic sur la ligne 1, colonne 3 (0.4 : la gouttière fait 5 colonnes de 8 points, une ligne 17 points ; le
# texte commence à 64 points)
gestes += [(24, "souris", (5 + 3) * 8, 64 + 6, 1), (25, "souris", 64, 70, 0), (25, "touche", ord("!")), (26, "touche", 19)]
duree, r = jouer(f, gestes)
attendu = ESSAI.replace("-> t\r\n", "-> t // été\r\n    = 7\r\n", 1).replace("// un", "// !un", 1)
obtenu = open(f, encoding="utf-8", newline="").read()
verifier("une édition puis Ctrl+S : le fichier attendu, fins de ligne \\r\\n gardées", obtenu == attendu,
         repr(obtenu[:200]) + " / " + r.stderr[-200:])

# 2 bis. 0.944 : un bloc en retrait : « : » puis Entrée, un cran de plus ; Retour arrière dans la marge, un cran de moins
g2 = os.path.join(D, "retrait.vtx")
open(g2, "w", encoding="utf-8").write("\n")
frappe = [ord(c) for c in "x est 4\rsi x > 3 :\rx ?\r4 : ecrire 1\r\b\bafficher x\rsinon :\rafficher 0"]
_, r = jouer(g2, [(1 + i, "touche", k) for i, k in enumerate(frappe + [19])], images=len(frappe) + 4)
obtenu = open(g2, encoding="utf-8").read()
verifier("« : » puis Entrée ouvre un retrait, Retour arrière le ferme",
         obtenu.rstrip("\n") == "x est 4\nsi x > 3 :\n    x ?\n        4 : ecrire 1\nafficher x\nsinon :\n    afficher 0", repr(obtenu) + r.stderr[-200:])

# 3. F5 : la machine fille compile (vtxc128, exemples rejoués) et lance ; le compte rendu vient en bas
open(f, "w", encoding="utf-8", newline="").write(ESSAI)
duree5, r = jouer(f, [(2, "touche", 65652)], images=6)
im = os.path.join(D, "images")
verifier("F5 : la machine fille compile et lance ; son compte rendu (aussi écrit dans la console) : bonjour, 15",
         r.returncode == 0 and os.listdir(im) and r.stdout.splitlines()[:2] == ["bonjour", "sorties : 15"], r.stdout + r.stderr[-300:])
faux = ESSAI.replace("== 5", "== 6")
open(f, "w", encoding="utf-8", newline="").write(faux)
_, r = jouer(f, [(2, "touche", 65652)], images=6)
verifier("un exemple faux : F5 le dit, la compilation s'arrête", "l'exemple « moyenne(4, 6) == 6 » est faux : le côté gauche vaut 5"
         in r.stdout and "sorties" not in r.stdout, r.stdout + r.stderr)

# 4. la paillasse (0.4) : chaque geste réécrit le texte
PAIL = ("reaction chute(h, g) -> t {\n    = 2 * h -> double\n    = double / g -> carre\n    = carre + 1 -> t\n}\n"
        "fonction principal() {\n    sortie(chute(8, 2));\n}\n")


def geste(nom, gestes, avant, apres):
    open(f, "w", encoding="utf-8", newline="").write(PAIL)
    n, g = 2, []
    for x in gestes:
        for y in ([x] if isinstance(x, tuple) else [("touche", x)]):
            g.append((n,) + y)
            n += 1
    _, r = jouer(f, g + [(n, "touche", 19)], images=n + 3)
    obtenu = open(f, encoding="utf-8").read()
    verifier("la paillasse : " + nom, obtenu == PAIL.replace(avant, apres, 1), repr(obtenu) + r.stderr[-200:])


def tire(x, y, x2, y2):
    return [("souris", x, y, 0), ("souris", x, y, 1), ("souris", (x + x2) // 2, (y + y2) // 2, 1), ("souris", x2, y2, 1),
            ("souris", x2, y2, 0)]


def clic(x, y, b=1):
    return [("souris", x, y, 0), ("souris", x, y, b), ("souris", x, y, 0)]


geste("tirer une liaison sur une entrée", tire(834, 182, 896, 200), "double / g", "double / double")
geste("délier une entrée", tire(896, 200, 700, 500), "double / g", "double / _")
geste("délier, puis annuler", tire(896, 200, 700, 500) + [26], "", "")
geste("poser une case (clic droit, la palette, Entrée)", clic(850, 560, 2) + clic(900, 668) + [13], "-> t\n}", "-> t\n    = racine(_) -> l1\n}")
geste("retirer une case (Suppr)", clic(740, 142) + [SUPPR], "    = 2 * h -> double\n", "")
geste("éditer une case (double clic)", clic(740, 142) + clic(740, 142) + [ord("s"), 13], "-> double\n", "-> doubles\n")

# 5. le chat du Druide (0.906) : l'onglet « Druide », la phrase (jamais écrite, son empreinte seule), une question ; les
# questions sont posées dans le parloir du nemeton (~/.vercintorix/nemeton/parloir/), signées ; le Druide les accepte


def f64(t):
    h = 14695981039346656037
    for c in t:
        h = ((h ^ ord(c)) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def f32(t):
    h = 2166136261
    for c in t:
        h = ((h ^ ord(c)) * 16777619) % 4294967296
    return h


maison = os.path.join(D, "maison")
boite = os.path.join(maison, ".vercintorix", "nemeton", "parloir")
os.makedirs(boite, exist_ok=True)
for n in (1, 2):
    corps = "parloir 1\nde druide\nnumero %d\netat vrai\nréponse %d du Druide\n" % (n, n)
    open(os.path.join(boite, "r-%04d.txt" % n), "w", encoding="utf-8").write(corps + "somme %d\n" % f32(corps))
g = clic(340, 644) + clic(100, 858) + [("touche", ord(c)) for c in "phrase x"] + [("touche", 13)]
g += [("souris", 600 + k % 7, 400, 0) for k in range(90)]
g += [("touche", ord(c)) for c in "aide"] + [("touche", 13)] + [("souris", 600 + k % 7, 400, 0) for k in range(90)]
sc = os.path.join(D, "chat.scenario")
with open(sc, "w", encoding="utf-8") as fsc:
    for k, x in enumerate(g):
        fsc.write(" ".join(str(v) for v in (k + 1,) + x) + "\n")
im = os.path.join(D, "images_chat")
r = subprocess.run([EXE, "toile128", OGMIOS, "--fichier", f, "--images", im, "--max", str(len(g) + 3), "--pas",
                    str(len(g) + 3), "--scenario", sc], capture_output=True, text=True, encoding="utf-8", errors="replace",
                   cwd=D, env=dict(os.environ, HOME=maison, USERPROFILE=maison))
q1 = open(os.path.join(boite, "q-0001.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(boite, "q-0001.txt")) else ""
q2 = open(os.path.join(boite, "q-0002.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(boite, "q-0002.txt")) else ""
H = f64("x")
c1 = "parloir 1\nde createur\nnumero 1\ndemande cle %d\n" % H
c1 += "preuve %d\n" % f64("%d|1|cle %d" % (H, H))
c2 = "parloir 1\nde createur\nnumero 2\ndemande aide\npreuve %d\n" % f64("%d|2|aide" % H)
verifier("le chat du Druide : la phrase devient sa seule empreinte, chaque question est signée et porte la preuve",
         q1 == c1 + "somme %d\n" % f32(c1) and q2 == c2 + "somme %d\n" % f32(c2) and "phrase" not in q1 + q2,
         repr(q1) + repr(q2) + r.stderr[-300:])
# le Druide les accepte (le parloir, sur une copie sans les réponses)
b2 = os.path.join(D, "boite2")
os.makedirs(b2, exist_ok=True)
for n in ("q-0001.txt", "q-0002.txt"):
    if os.path.exists(os.path.join(boite, n)):
        shutil.copy(os.path.join(boite, n), b2)
nem2 = os.path.join(D, "nem2")
os.makedirs(nem2, exist_ok=True)
subprocess.run([LUGUS, os.path.join(racine, "druide", "parloir.vtx")], input=nem2 + "/\n" + b2 + "/\n--essai\n",
               capture_output=True, text=True, timeout=600)
ra = open(os.path.join(b2, "r-0001.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(b2, "r-0001.txt")) else ""
rb = open(os.path.join(b2, "r-0002.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(b2, "r-0002.txt")) else ""
verifier("le Druide accepte le chat : la clé posée, l'aide", "ta clé est posée" in ra and "ce que je comprends" in rb, ra + rb)

print("Ogmios : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
sys.exit(1 if echecs else 0)
