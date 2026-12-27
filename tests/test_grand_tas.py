#!/usr/bin/env python3
"""0.952 : le grand tas : les cubes 64 à 127 de l'étage 3 (un milliard de mots), et celui du compilateur. En code machine :
  1. des arbres, des dictionnaires, des tableaux de douze et de vingt millions de cases, des ramassages au milieu : contre Python ;
  2. l'ADN : un objet, un tableau fixés ne s'écrivent plus ; les brins se lisent ; après des ramassages, rien n'a changé ;
  3. une image du tas (sauver_tas, charger_tas) au-delà des anciens 5,7 millions de mots ;
  4. la mémoire qui manque se dit ; une région du programme ne recouvre pas le tas ; le compilateur se compile avec le sien.
    python3 tests/test_grand_tas.py"""
import os
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
EXE = ".exe" if os.name == "nt" else ""
D = tempfile.mkdtemp(prefix="grand-tas-")
E = dict(os.environ, VTX_DRUIDE="non")
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(src, avant=None, nom="p", dossier=D):
    f, x = os.path.join(D, nom + ".vtx"), os.path.join(D, nom + EXE)
    open(f, "w", encoding="utf-8").write(src)
    if os.path.exists(x):
        os.remove(x)
    r = subprocess.run([V, "forger", f, "-o", x], capture_output=True, text=True, encoding="utf-8", env=E)
    if not os.path.exists(x):
        return None, r.stdout + r.stderr
    c = [x] if not avant else ["sh", "-c", avant + "; exec " + x]
    r = subprocess.run(c, capture_output=True, text=True, encoding="utf-8", env=E, cwd=dossier, timeout=600)
    return r.returncode, r.stdout + r.stderr


# 1. beaucoup d'objets, et des ramassages
def arbre(p, v):
    return v * (2 ** (p + 1) - 1) + sum((2 ** k - 1) * 2 ** k // 2 for k in range(p + 1)) if v == 0 else sum(
        (v << k) * (1 << k) + ((1 << k) - 1) * (1 << k) // 2 for k in range(p + 1))


SRC = """structure N { g: N, d: N, v }
fonction arbre(p, v): N { si p == 0 { retour N { v: v }; } retour N { g: arbre(p - 1, 2 * v), d: arbre(p - 1, 2 * v + 1), v: v }; }
fonction total(n: N) { si n == nul { retour 0; } retour n.v + total(n.g) + total(n.d); }
fonction principal() {
    soit garde: N[] = [];
    pour i dans 0..10 { ajouter(garde, arbre(18, i)); soit poub = arbre(17, 1000 + i); si i == 9 { afficher(total(poub)); } }
    soit t = 0; pour g dans garde { t += total(g); } afficher(t);
    soit d = dico();
    pour i dans 0..200000 { ranger(d, "cle" + texte(i), i); }
    soit s = 0; pour i dans 0..200000 { s += trouver(d, "cle" + texte(i)); }
    afficher(s, longueur(cles(d)));
    soit x = []; pour i dans 0..12000000 { ajouter(x, (i * 7919) % 1000003); }
    afficher(longueur(x), somme(x)); trier(x); afficher(x[0], x[6000000], x[11999999]);
    garde = nul; x = nul; s = 0;
    pour i dans 0..4 { soit y = tableau(20000000); y[19999999 - i] = i + 1; s += y[19999999 - i] + y[i]; }
    afficher(s, purges() > 0);
}
"""
x = sorted((i * 7919) % 1000003 for i in range(12000000))
att = (f"{arbre(17, 1009)}\n{sum(arbre(18, i) for i in range(10))}\n{sum(range(200000))} 200000\n12000000 {sum(x)}\n"
       f"{x[0]} {x[6000000]} {x[11999999]}\n10 1\n")
del x
for t in ("", "dunon;\n"):
    c, s = jouer(t + SRC)
    dire(c == 0 and s == att, "cinq millions d'objets, douze millions de cases triées, vingt millions quatre fois"
         + (", en 64 bits" if t else ""), (s, att))

# 2. l'ADN
SRC2 = """structure P { x, y, s: P }
fonction principal() {
    soit bruit = tableau(7000000);
    soit p: P = P { x: 5, y: 6 }; soit q: P = P { x: 7, s: p };
    soit t = [1, 2, 3];
    fixer(bits(q)); fixer_tableau(t);
    pour i dans 0..3 { soit z = tableau(3000000); z[i] = i; }
    ramasser();
    afficher(est_fixe(bits(q)), est_fixe(bits(p)), est_fixe(bits(t)), q.x, q.s.y, t);
    p.x = 9; afficher(q.s.x);
    CE_QUI_S_ECRIT
    afficher("pas arrêté");
}
"""
for quoi, ok_ in (("q.x = 8;", 0), ("t[1] = 8;", 0), ("q.s.x = 8;", 1)):
    c, s = jouer(SRC2.replace("CE_QUI_S_ECRIT", quoi))
    lig = s.split("\n")
    dire(lig[:2] == ["1 0 1 7 6 [1, 2, 3]", "9"] and (("pas arrêté" in s and c == 0) if ok_ else ("pas arrêté" not in s and c != 0 and "ADN" in s)),
         f"fixé, puis « {quoi} » : " + ("un objet qui ne l'est pas s'écrit" if ok_ else "la machine s'arrête"), (c, s))

# 3. une image du tas
c, s = jouer("""structure N { s: N, v }
fonction principal() {
    soit r: N = charger_tas("image.tas");
    si r == nul {
        soit l: N = nul; pour i dans 0..3000000 { l = N { s: l, v: i }; }
        afficher(sauver_tas("image.tas", entier(l)));
    } sinon {
        soit n = 0; soit t = 0; tantque r != nul { n += 1; t += r.v; r = r.s; }
        soit apres = tableau(1000000); apres[5] = 1; afficher(n, t, somme(apres));
    }
}
""", nom="image")
r2 = subprocess.run([os.path.join(D, "image" + EXE)], capture_output=True, text=True, encoding="utf-8", cwd=D, env=E)
dire(c == 0 and s.strip().isdigit() and r2.stdout == f"3000000 {sum(range(3000000))} 1\n", "une image de neuf millions de mots, relue par un autre lancement", (s, r2.stdout, r2.stderr))

# 4. ce qui manque se dit
if os.name != "nt":
    c, s = jouer("fonction principal() { soit l = []; tantque vrai == vrai { ajouter(l, tableau(10000000)); } }", avant="ulimit -v 6000000")
    dire(c != 0 and "mémoire pleine" in s and "ligne 1" in s, "plus de mémoire : la machine le dit, avec la ligne", (c, s))
    c, s = jouer("fonction principal() { soit t = [1, 2]; ajouter(t, 3); afficher(t); }", avant="ulimit -v 700000")
    dire(c == 0 and s == "[1, 2, 3]\n", "peu d'adresses permises (700 Mo) : la fenêtre se fait plus petite, le programme tourne", (c, s))
for r, qui in (("region a @3[1100000000..1100000010];", "son tas"), ("region a @3[14680000..14680100];", "ses mots de contrôle")):
    c, s = jouer(r + "\nfonction principal() { afficher(1); }\n")
    dire(c is None and "recouvre ce qui appartient au prélude" in s and qui in s, f"« {r} » : refusé", s)
c, s = jouer("region a @3[9000000..9000100];\nfonction principal() { @a[5] = 7; soit t = [1]; afficher(@a[5], t); }\n")
dire(c == 0 and s == "7 [1]\n", "l'ancienne place du tas (le cube 0) est rendue au programme", (c, s))

# 5. le tas ne prend que les siens : les mêmes cubes des autres étages, et les autres cubes du sien, restent au programme
OU = ["@1[(64 << 24) + i]", "@2[(64 << 24) + i]", "@2[(100 << 24) + 16776000 + i]", "@2[(159 << 24) + i]", "@3[(10 << 24) + i]", "@3[(63 << 24) + i]",
      "@3[(160 << 24) + i]", "@3[(3000 << 24) + i]"]
for t in ("", "dunon;\n"):
    SRC5 = t + "fonction principal() {\n    soit l = []; pour i dans 0..5000 { ajouter(l, i * 3); }\n"
    SRC5 += "".join(f"    pour i dans 0..3000 {{ {o} = i * {k + 2} + 1; }}\n" for k, o in enumerate(OU)) + "    soit m = copie(l); ramasser(); soit s = 0;\n"
    SRC5 += "".join(f"    s = 0; pour i dans 0..3000 {{ s += {o}; }} afficher(s);\n" for o in OU) + "    afficher(longueur(m), somme(l), somme(m));\n}\n"
    c, s = jouer(SRC5)
    att = "".join(f"{sum(i * (k + 2) + 1 for i in range(3000))}\n" for k in range(len(OU))) + f"5000 {3 * sum(range(5000))} {3 * sum(range(5000))}\n"
    dire(c == 0 and s == att, "les cubes 64 à 159 des étages 1 et 2, les autres cubes de l'étage 3 : au programme, le tas intact" + (", en 64 bits" if t else ""), (c, s, att))
print("Tout est conforme." if not echecs else f"{echecs} échec(s).")
sys.exit(1 if echecs else 0)
