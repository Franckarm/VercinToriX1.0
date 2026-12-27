#!/usr/bin/env python3
"""0.953 : les vues des tableaux en code machine (dans une boucle calme, la taille d'un tableau et la place de ses cases ne se lisent qu'une fois).
Des programmes tirés au hasard : des tableaux d'entiers, de flottants, de textes, lus et écrits dans des boucles emboîtées, qui grandissent, rétrécissent,
changent de nom, se partagent, passent par des fonctions qui les changent ou non, vides, lus hors de leurs bords : la sortie de la machine Rust, et la
même erreur à la même ligne.
    python3 tests/test_vues.py [PROGRAMMES] [GRAINE]"""
import os
import random
import re
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
GRAINE = int(sys.argv[2]) if len(sys.argv) > 2 else 953
R = random.Random(GRAINE)
V = outil()
EXE = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXE)
D = tempfile.mkdtemp(prefix="vues-")
E = dict(os.environ, VTX_DRUIDE="non")

TETE = """structure O { t, n }
fonction somme_de(t) { soit s = 0; pour i dans 0..longueur(t) { s = s + t[i] * (i + 1); } retour s; }
fonction lire_un(t, i) { retour t[i %% longueur(t)]; }
fonction poser_un(t, i, v) { t[i %% longueur(t)] = v; retour v; }
fonction grandir(t, v) { ajouter(t, v); retour longueur(t); }
fonction neuf(n) { soit r = tableau(n); pour i dans 0..n { r[i] = i * 3; } retour r; }
fonction retourner(t) { soit i = 0; soit j = longueur(t) - 1; tantque i < j { soit x = t[i]; t[i] = t[j]; t[j] = x; i = i + 1; j = j - 1; } }
fonction tri_lent(t) { pour i dans 0..longueur(t) { pour j dans 0..longueur(t) - 1 { si t[j] > t[j + 1] { soit x = t[j]; t[j] = t[j + 1]; t[j + 1] = x; } } } }
fonction somme_f(f: flottant_64[]): flottant_64 { soit s = 0.0D; pour i dans 0..longueur(f) { s = s + f[i] * 0.5D; } retour s; }
""".replace("%%", "%")
T = ["a", "b", "c", "d"]


def ind_(t, vs):
    k = R.random()
    if k < 0.6:
        return "(%s + %d) %% longueur(%s)" % (R.choice(vs), R.randint(0, 5), t)
    if k < 0.9:
        return "%s %% longueur(%s)" % (R.choice(vs), t)
    return "%s[%s %% longueur(%s)] %% longueur(%s)" % (t, R.choice(vs), t, t)


def e(vs, p):
    k = R.random()
    if p == 0 or k < 0.25:
        return R.choice(vs + ["k", "s", str(R.randint(0, 9))])
    if k < 0.65:
        t = R.choice(T)
        return "%s[%s]" % (t, ind_(t, vs))
    if k < 0.7:
        return "lire_un(%s, %s)" % (R.choice(T), R.choice(vs))
    if k < 0.73:
        return "longueur(%s)" % R.choice(T)
    if k < 0.76:
        return "somme_de(%s) %% 1000" % R.choice(T)
    if k < 0.78:
        return "o.t[%s %% longueur(o.t)]" % R.choice(vs)
    if k < 0.8:
        return "poser_un(%s, %s, %d)" % (R.choice(T), R.choice(vs), R.randint(0, 99))
    return "(%s %s %s)" % (e(vs, p - 1), R.choice("+-*&^"), e(vs, p - 1))


def ins(vs, n, p, calme):
    b = "    " * n
    k = R.random()
    t = R.choice(T)
    if k < 0.35:
        return b + "%s[%s] = %s;\n" % (t, ind_(t, vs), "(%s) %% 100003" % e(vs, 2) if R.random() < 0.8 else R.choice(vs))
    if k < 0.5:
        return b + "s = (s + %s) %% 1000003;\n" % e(vs, 2)
    if k < 0.56:
        return b + "f[%s %% longueur(f)] = f[%s %% longueur(f)] * 0.5D + flottant_64(%s %% 100);\n" % (R.choice(vs), R.choice(vs), R.choice(vs))
    if k < 0.6:
        return b + "m[%s %% longueur(m)] = m[%s %% longueur(m)] + \"%s\"; si longueur(m[0]) > 40 { m[0] = \"z\"; }\n" % (R.choice(vs), R.choice(vs), R.choice("xyz"))
    if not calme:
        if k < 0.64:
            return b + "ajouter(%s, %s);\n" % (t, e(vs, 1))
        if k < 0.67:
            return b + "si longueur(%s) > 3 { k = retirer(%s) %% 1000; }\n" % (t, t)
        if k < 0.7:
            return b + "%s = %s;\n" % (t, R.choice([R.choice(T), "neuf(%d)" % R.randint(1, 9), "[4, 5, 6]", "copie(%s)" % R.choice(T)]))
        if k < 0.72:
            return b + "k = grandir(%s, %s);\n" % (t, R.choice(vs))
        if k < 0.74:
            return b + "%s(%s);\n" % (R.choice(["retourner", "tri_lent"]), t)
        if k < 0.76:
            return b + "o.t = %s;\n" % t
        if k < 0.77:
            return b + "afficher(s, k);\n"
    if p == 0:
        return b + "k = %s %% 977;\n" % e(vs, 1)
    if k < 0.85:
        return b + "si %s %s %s {\n" % (e(vs, 1), R.choice(["<", ">", "==", "!="]), e(vs, 1)) + suite(vs, n + 1, p - 1, 2, calme) + b + "}\n"
    v = "ijhg"[len(vs)] if len(vs) < 4 else None
    if v is None:
        return b + "k = k + 1;\n"
    if R.random() < 0.8:
        return b + "pour %s dans 0..%s {\n" % (v, R.choice(["3", "7", "longueur(%s)" % t, "12"])) + suite(vs + [v], n + 1, p - 1, 4, calme or R.random() < 0.5) + b + "}\n"
    return b + "soit %s_ = 0; tantque %s_ < %d { soit %s = %s_ * 2;\n" % (v, v, R.randint(1, 9), v, v) + suite(vs + [v], n + 1, p - 1, 3, calme or R.random() < 0.5) + b + "    %s_ = %s_ + 1; }\n" % (v, v)


def suite(vs, n, p, m, calme):
    return "".join(ins(vs, n, p, calme) for _ in range(R.randint(1, m)))


def programme():
    s = R.choice(["", "", "dunon;\n"]) + TETE + "fonction principal() {\n"
    for t in T:
        s += "    soit %s = %s;\n" % (t, R.choice(["[1, 2, 3]", "[7, 1, 9, 4, 4, 2, 8]", "neuf(%d)" % R.randint(1, 30), "tableau(5)", "a" if t != "a" else "[5]"]))
    s += "    soit f: flottant_64[] = [1.0D, 2.5D, 0.125D];\n    soit m = [\"a\", \"b\", \"c\"];\n    soit o = O { t: a, n: 0 };\n    soit s = 0;\n    soit k = 1;\n"
    s += "    pour i dans 0..%d {\n" % R.choice([3, 20, 60]) + suite(["i"], 2, 3, 6, R.random() < 0.3)
    for t in T:
        s += "        si longueur(%s) > 60 { %s = neuf(4); }\n" % (t, t)
    s += "    }\n"
    if R.random() < 0.3:
        t = R.choice(T)
        s += R.choice(["    pour i dans 0..longueur(%s) + 1 { s = s + %s[i]; }\n" % (t, t), "    pour i dans 0..5 { %s[longueur(%s) - 2 + i] = i; }\n" % (t, t),
                       "    soit z = []; pour i dans 0..3 { s = s + z[i]; }\n", "    pour i dans 0..4 { s = s + %s[-1]; }\n" % t])
    for t in T:
        s += "    afficher(%s, somme_de(%s));\n" % (t, t)
    return s + "    afficher(m, bits(somme_f(f)), s, k, longueur(o.t));\n}\n"


fautes, longs, avec = [], 0, 0
for q in range(N):
    src = programme()
    f, x = os.path.join(D, "p.vtx"), os.path.join(D, "p" + EXE)
    open(f, "w", encoding="utf-8").write(src)
    if os.path.exists(x):
        os.remove(x)
    r = subprocess.run([V, "forger", f, "-o", x], capture_output=True, text=True, encoding="utf-8", env=E)
    garde = os.path.join(D, "faute%d.vtx" % q)
    if not os.path.exists(x):
        fautes.append((garde, "pas forgé", (r.stdout + r.stderr)[-300:]))
        open(garde, "w", encoding="utf-8").write(src)
        continue
    try:
        r = subprocess.run([x], capture_output=True, text=True, encoding="utf-8", timeout=60)
        l = subprocess.run([L, f], capture_output=True, text=True, encoding="utf-8", timeout=240, env=E)
    except subprocess.TimeoutExpired:
        longs += 1
        continue
    ligne = [re.findall(r"ligne (\d+)", y.stderr)[:1] for y in (r, l)]
    avec += r.returncode != 0
    if r.stdout != l.stdout or (r.returncode == 0) != (l.returncode == 0) or ligne[0] != ligne[1]:
        open(garde, "w", encoding="utf-8").write(src)
        fautes.append((garde, r.returncode, l.returncode, r.stdout[-200:], l.stdout[-200:], r.stderr[-200:], l.stderr[-200:]))
print(("OK   " if not fautes else "ÉCHEC ") + "%d programmes de tableaux dans des boucles (graine %d), dont %d qui sortent d'un tableau : la sortie de la machine Rust, la même erreur%s"
      % (N, GRAINE, avec, " (%d trop longs)" % longs if longs else ""))
for y in fautes[:3]:
    print("     ", str(y)[:900])
# une petite fonction recopiée à la place de son appel : une erreur dit sa ligne à elle
SRC = """fonction moitie(a, b) { retour a / b; }
fonction tete(t: entier[]) {
    retour premier(t) + 1;
}
fonction lu(t: entier[], i) {
    retour t[i] * 2;
}
fonction principal() {
    soit n = CAS; soit v: entier[] = [];
    si n == 1 { afficher(moitie(4, n - 1)); }
    si n == 2 { afficher(tete(v)); }
    si n == 3 { afficher(lu(v, 7) + 1 / (n - 3)); }
    si n == 4 { afficher(lu([1, 2], 1)); afficher(1 / (n - 4)); }
}
"""
for tete in ("", "dunon;\n"):
    for cas, ligne in ((1, 1), (2, 3), (3, 6), (4, 13)):
        f, x = os.path.join(D, "l.vtx"), os.path.join(D, "l" + EXE)
        open(f, "w", encoding="utf-8").write(tete + SRC.replace("CAS", str(cas)))
        subprocess.run([V, "forger", f, "-o", x], capture_output=True, env=E)
        r = subprocess.run([x], capture_output=True, text=True, encoding="utf-8")
        ok = r.returncode != 0 and ("ligne %d\n" % (ligne + bool(tete))) in r.stderr
        print(("OK   " if ok else "ÉCHEC ") + "une fonction recopiée, cas %d%s : l'erreur dit la ligne %d" % (cas, ", en 64 bits" if tete else "", ligne + bool(tete)))
        if not ok:
            fautes.append((cas, r.stderr))
print("Tout est conforme." if not fautes else "%d ÉCHEC(S)" % len(fautes))
sys.exit(1 if fautes else 0)
