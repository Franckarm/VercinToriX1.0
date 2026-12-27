#!/usr/bin/env python3
"""0.945 : écrire un programme, comme quelqu'un qui commence. Dans Ogmios (joué sans fenêtre, 0.956) : la page neuve n'écrase aucun
fichier, les signes vont par deux, Tab finit le mot proposé, chaque tournure du menu « Phrases » donne un programme qui tourne. Avec
l'outil : « vtx corriger » remet les signes oubliés, un « ; » de trop ne dit rien, « Bonjour » et “Bonjour” sont des textes, un
programme que rien ne lance le dit ; la question est écrite avant que la réponse soit lue ; « vtx souffler » porte les réponses.

    python3 tests/test_ecrire.py"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, ici]
from atelier import FIN, SAUVER, Atelier, frappe  # noqa: E402

D = tempfile.mkdtemp(prefix="ecrire-")
A = Atelier(D)
VTX, ENV = A.vtx, A.env
echecs = []


def dire(ok, nom, detail=""):
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok or not detail else " : " + detail), flush=True)
    if not ok:
        echecs.append(nom)


def lire(n):
    p = os.path.join(D, n)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else None


def ecrire(n, t):
    open(os.path.join(D, n), "w", encoding="utf-8").write(t)


def vtx(*a, entree=""):
    r = subprocess.run([VTX, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=D, env=ENV, input=entree, timeout=120)
    return r.returncode, r.stdout + r.stderr


# ---- Ogmios
dire(A.la, "Ogmios, forgé par vtx", A.dit)
ecrire("p.vtx", "\n")
e = A.jouer("p.vtx", frappe('nom est demander("Ton nom ? ') + ["touche %d" % FIN, "touche 13"] + frappe("affi") + ["touche 9"] + frappe(' "Salut,", nom') + ["touche 13"]
            + frappe("pour i de 1 à 3 :\nafficher(i") + ["touche %d" % FIN] + SAUVER + ["dire"])
t = lire("p.vtx")
dire(t.rstrip("\n") == 'nom est demander("Ton nom ? ")\nafficher "Salut,", nom\npour i de 1 à 3 :\n    afficher(i)',
     "les guillemets et les parenthèses vont par deux, Tab finit « afficher », « : » ouvre le bloc", repr(t) + str(e)[-300:])
c, s = vtx("p.vtx", entree="Ana\n")
dire(c == 0 and s == "Ton nom ? Salut, Ana\n1\n2\n3\n", "et ce programme tourne", repr(s))
ecrire("q.vtx", 'afficher\n')
A.jouer("q.vtx", ["touche %d" % FIN] + frappe(' (\b"ab" ') + SAUVER)
dire(lire("q.vtx") == 'afficher "ab" \n', "Retour arrière efface les deux d'un coup ; un guillemet déjà là est passé", repr(lire("q.vtx")))

# une seule séance : « Nouveau » donne une page par tournure du menu « Phrases », sous un nom que personne n'a
NPHR = 14
ecrire("mon_programme.vtx", "ne pas toucher\n")
ecrire("r.vtx", "afficher 1\n")
AVANT = 'x est 4\nfruits est ["pomme", "poire"]\n'
g = []
for k in range(NPHR):
    g += ["menu 101"] + ([] if k in (9, 13) else frappe(AVANT)) + ["menu %d" % (501 + k), "menu 103", "attendre"]
A.jouer("r.vtx", g)
dire(lire("mon_programme.vtx") == "ne pas toucher\n" and lire("r.vtx") == "afficher 1\n" and lire(f"mon_programme_{NPHR + 1}.vtx") is not None
     and lire(f"mon_programme_{NPHR + 2}.vtx") is None, "« Nouveau » : une page neuve, sous un nom que personne n'a", str(os.listdir(D)))
rates = []
for k in range(NPHR):
    t = lire(f"mon_programme_{k + 2}.vtx") or ""
    neuf = t[len(AVANT):] if t.startswith(AVANT) else t
    ecrire("ph.vtx", t + {9: "\nafficher fruits\n", 13: '\nsaluer "Ana"\n'}.get(k, ""))
    c, s = vtx("ph.vtx", entree="7\n8\n")
    if c != 0 or not neuf.strip():
        rates.append((k, t, s[-200:]))
dire(not rates, f"les {NPHR} tournures du menu « Phrases » : chacune tourne", repr(rates)[:900])

# ---- l'outil : ce que l'on oublie
CAS = [
    ("le premier programme du créateur", '// Mon premier programme vtx\nfonction afficher() {\n    ;ecrire texte("Bonjour, Vercintorix !);\n\n}\n',
     "Bonjour, Vercintorix !"),
    ("un guillemet", 'afficher "Bonjour, toi\n', "Bonjour, toi"),
    ("un guillemet au milieu", 'du est 3\nafficher "à payer :, du\n', "à payer : 3"),
    ("un guillemet, deux lignes", 'afficher "Bonjour\nafficher "b"\n', "Bonjour\nb"),
    ("une parenthèse", "afficher(1 + 2\nafficher 4\n", "3\n4"),
    ("une parenthèse au milieu", "fonction d(x) rend x * 2\nafficher d(3, d(4)\n", "6 8"),
    ("un crochet", "x est [1, 2\nafficher x\n", "[1, 2]"),
    ("une liste de plusieurs lignes", 'x est [\n    1\n    2\nafficher longueur(x)\n', "2"),
    ("tout à la fois", 'nom est "Ana\nsi nom est "Ana :\n    afficher "salut (toi)\n    afficher(texte(4)\nt est [1, 2\nafficer t[0]\n',
     "salut (toi)\n4\n1"),
    ("une fonction que rien n'appelle", 'fonction salut :\n    afficher "ici"\n', "ici"),
]
for nom, prog, attendu in CAS:
    ecrire("c.vtx", prog)
    c1, s1 = vtx("corriger", "c.vtx")
    c, s = vtx("c.vtx")
    dire(c == 0 and s.strip() == attendu, "corriger : " + nom, repr((lire("c.vtx"), s1, s)))
    vtx("corriger", "c.vtx", "--annuler")
    if lire("c.vtx") != prog:
        dire(False, "corriger --annuler : " + nom, repr(lire("c.vtx")))
ecrire("c.vtx", 'fonction double(x) rend x * 2\n')
c, s = vtx("corriger", "c.vtx")
dire(c != 0 and "écrivez « double(…) »" in s and lire("c.vtx") == 'fonction double(x) rend x * 2\n',
     "une fonction qui demande des valeurs : dit, et rien n'est inventé", repr(s))

JUSTES = [('afficher « Bonjour »\nafficher «Et “toi” ?», “oui”\n', "Bonjour\nEt “toi” ? oui\n"),
          ('afficher "a";;\n;afficher "b";\nsi 1 < 2 :\n    ;afficher "c"\n', "a\nb\nc\n"),
          ('fonction principal() {\n    afficher "a";\n    ;ecrire "b";\n}\n', "a\nb")]
for prog, attendu in JUSTES:
    ecrire("j.vtx", prog)
    c, s = vtx("j.vtx")
    dire(c == 0 and s == attendu, "permis : " + prog.split("\n")[0], repr(s))
for prog, faute in [("\n", "ligne 1 : le programme est vide"), ("fonction f(a) :\n    afficher a\n", "ligne 1 : il n'y a rien à lancer : « f »"),
                    ('x est 1\nafficher "un\nafficher x\nafficher "deux"\n', "ligne 2 : un texte s'ouvre ici")]:
    ecrire("j.vtx", prog)
    c, s = vtx("j.vtx")
    dire(c != 0 and faute in s, "dit : " + faute, repr(s))

# ---- la question d'abord, la réponse ensuite ; ce qui s'écrit part ligne par ligne
ecrire("q.vtx", 'pour i de 1 à 2 :\n    afficher "pas", i\n    dormir(300)\nnom est demander("Ton nom ? ")\nafficher "Salut,", nom\n')
vtx("forger", "q.vtx", "-o", "q.exe")
p = subprocess.Popen([os.path.join(D, "q.exe")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=D, env=ENV)
t0, vu = time.time(), b""
while not vu.endswith(b"nom ? ") and time.time() - t0 < 20:
    m = os.read(p.stdout.fileno(), 100)
    if not m:
        break
    if not vu:
        t1 = time.time()
    vu += m
t2 = time.time()
p.stdin.write(b"Ana\n")
p.stdin.close()
vu += p.stdout.read()
p.wait()
dire(vu.decode() == "pas 1\npas 2\nTon nom ? Salut, Ana\n" and t2 - t1 > 0.25, "ce qui s'écrit paraît à mesure ; la question avant la réponse",
     repr(vu) + f" {t2 - t1:.2f} s")
ecrire("g.vtx", "pour i de 1 à 3000000 : afficher i\n")
vtx("forger", "g.vtx", "-o", "g.exe")
r = subprocess.run([os.path.join(D, "g.exe")], capture_output=True, env=ENV, cwd=D)
dire(r.returncode == 0 and r.stdout == b"".join(b"%d\n" % i for i in range(1, 3000001)), "plus de 16 Mo de texte : tout sort", repr(r.stderr[-200:]))
if os.name != "nt":
    ecrire("rep.txt", "")
    ecrire("fini.txt", "")
    p = subprocess.Popen(f'"{VTX}" souffler rep.txt fini.txt | ( ./q.exe > sortie.txt ; echo fini > fini.txt )', shell=True, cwd=D, env=ENV)
    t0 = time.time()
    while "nom ? " not in (lire("sortie.txt") or "") and time.time() - t0 < 20:
        time.sleep(0.05)
    ecrire("rep.txt", "Brennos\n")
    p.wait(timeout=20)
    dire(lire("sortie.txt") == "pas 1\npas 2\nTon nom ? Salut, Brennos\n", "vtx souffler : la réponse tapée plus tard arrive au programme",
         repr(lire("sortie.txt")))

shutil.rmtree(D, ignore_errors=True)
print("Écrire : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
sys.exit(1 if echecs else 0)
