#!/usr/bin/env python3
"""0.953 : les flottants de 64 bits en code machine (la grille quaternaire tenue dans les registres du processeur), contre deux autres calculs.
  1. + - * / racine et les six comparaisons sur des nombres tirés au hasard (voisins, très grands, très petits, presque des puissances de 4,
     zéros des deux signes, infinis, inconnu, variable) : contre les fractions exactes de spu64/qflot.py ;
  2. des programmes tirés au hasard (variables, tableaux, champs, appels, boucles, conversions) : contre la machine Rust.
    python3 tests/test_virgule.py [PROGRAMMES] [GRAINE]"""
import os
import random
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici, os.path.join(racine, "spu64")]
from outil import outil  # noqa: E402
from qflot import Q64  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 24
GRAINE = int(sys.argv[2]) if len(sys.argv) > 2 else 953
R = random.Random(GRAINE)
V = outil()
EXE = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXE)
D = tempfile.mkdtemp(prefix="virgule-")
E = dict(os.environ, VTX_DRUIDE="non")
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def forger(src):
    f, x = os.path.join(D, "p.vtx"), os.path.join(D, "p" + EXE)
    open(f, "w", encoding="utf-8").write(src)
    if os.path.exists(x):
        os.remove(x)
    r = subprocess.run([V, "forger", f, "-o", x], capture_output=True, text=True, encoding="utf-8", env=E)
    return f, x if os.path.exists(x) else None, (r.stdout + r.stderr)[-600:]


# ---------------------------------------------------------------- 1. chaque opération
def nombre(large):
    s = R.getrandbits(1)
    k = R.random()
    if k < 0.04:
        return R.choice([Q64.signe(0), Q64.signe(1), Q64.inf(0), Q64.inf(1), Q64.INCONNU, Q64.VARIABLE, Q64.signe(s) | R.getrandbits(49), Q64.signe(s) | 1])
    ef = 512 + R.randint(-large, large)
    m = R.randint(1 << 50, (1 << 52) - 1)
    g = R.random()
    if g < 0.15:
        m &= -1 << R.randint(1, 50)
        m |= 1 << 50
    elif g < 0.3:
        m = (1 << 52) - 1 - R.randint(0, 5)
    elif g < 0.45:
        m = (1 << 50) + R.randint(0, 5)
    elif g < 0.6:
        m = R.choice([1, 2, 3]) << 50
    return Q64.signe(s) | (ef << 52) | m


def paires(n):
    p = []
    while len(p) < n:
        a = nombre(R.choice([1, 3, 28, 130, 510]))
        k = R.random()
        if k < 0.7:
            b = nombre(R.choice([1, 3, 28, 130, 510]))
        elif k < 0.8:
            b = a
        elif k < 0.9:
            b = Q64.neg(a)
        else:
            b = a + R.randint(-3, 3) if Q64.est_nombre(a) and a & Q64.mant > 9 else a
        p.append((a, b))
    return p


def attendu(a, b):
    c = Q64.cmp(a, b)
    return [Q64.add(a, b), Q64.sub(a, b), Q64.mul(a, b), Q64.div(a, b), Q64.racine(a), Q64.add(Q64.mul(a, b), a), Q64.sub(Q64.signe(0), Q64.add(a, b)),
            Q64.neg(Q64.add(a, b)), Q64.racine(Q64.mul(a, a))], c


PROG = """%s
fonction principal() {
    soit a = [%s];
    soit b = [%s];
    pour i dans 0..longueur(a) {
        soit x = @CF@(a[i]);
        soit y = @CF@(b[i]);
        soit s = x + y;
        soit m = x * y;
        soit z = 0;
        si s + 0.0D == x + y { z = z + 1; }
        si x < y { z = z + 2; }
        si x <= y { z = z + 4; }
        si x > y { z = z + 8; }
        si x >= y { z = z + 16; }
        si x == y { z = z + 32; }
        si x != y { z = z + 64; }
        afficher(bits(x + y), bits(x - y), bits(x * y), bits(x / y), bits(racine(x)), bits(m + x), bits(0.0D - (x + y)), bits(-(x + y)), bits(racine(x * x)), z);
    }
}
"""
OPS = ["x + y", "x - y", "x * y", "x / y", "racine(x)", "x * y + x", "0.0 - (x + y)", "-(x + y)", "racine(x * x)", "les comparaisons"]
for tete in ("", "dunon;"):
    fautes, n = [], 0
    for tour in range(5):
        ps = paires(500)
        f, x, err = forger((PROG % (tete, ", ".join(str(a) for a, _ in ps), ", ".join(str(b) for _, b in ps))).replace("@CF@", "comme_flottant" if tete else "comme_flottant_64"))
        if x is None:
            fautes.append(err)
            break
        r = subprocess.run([x], capture_output=True, text=True, encoding="utf-8", timeout=60)
        for (a, b), l in zip(ps, r.stdout.split("\n") + [""] * 500):
            v = [int(k) for k in l.split()]
            if len(v) != 10:
                fautes.append((hex(a), hex(b), l, r.stderr[-200:]))
                break
            w, c = attendu(a, b)
            sup = Q64.add(a, b)
            z = (Q64.cmp(Q64.add(sup, Q64.signe(0)), sup) == 0) + 2 * (c == 1) + 4 * (c in (0, 1)) + 8 * (c == 2) + 16 * (c in (0, 2)) + 32 * (c == 0) + 64 * (c != 0)
            for q, (g, h) in enumerate(zip(v, w + [z])):
                n += 1
                if g & Q64.masque != h:
                    fautes.append((OPS[q], hex(a), hex(b), "rendu", hex(g & Q64.masque), "juste", hex(h)))
    dire(not fautes, "%d résultats de + - * / racine et des comparaisons%s : ceux des fractions exactes" % (n, " avec « dunon; »" if tete else ""), (len(fautes), fautes[:4]))


# ---------------------------------------------------------------- 2. des programmes
TETE = """structure M { x: flottant_64, y: flottant_64, n: entier }
fonction carre(x: flottant_64): flottant_64 { retour x * x; }
fonction moitie(x: flottant_64, y: flottant_64): flottant_64 { retour (x + y) / 2.0D; }
fonction pousse(t: flottant_64[], i, v: flottant_64): flottant_64 { t[i] = t[i] * 0.5D + v; retour t[i] - v; }
fonction avance(m: M, d: flottant_64): flottant_64 { m.x = m.x + d * m.y; m.n = m.n + 1; retour m.x; }
fonction compte(m: M) { m.n = m.n + 3; retour m.n; }
fonction serie(x: flottant_64, n): flottant_64 { si n == 0 { retour x; } soit y = x * 0.5D + 1.0D / (x + 3.0D); soit z = serie(y, n - 1); retour z + y * 0.001D - x * x / 1000.0D; }
fonction queue(x: flottant_64, s: flottant_64, n): flottant_64 { si n == 0 { retour s + x; } retour queue(x * 0.75D, s + x / 3.0D, n - 1); }
"""


def expr(vs, p):
    k = R.random()
    if p == 0 or k < 0.25:
        return R.choice(vs + vs + vs + ["t[%d]" % R.randint(0, 5), "t[i %% 6]", "o.x", "o.y", "flottant_64(i)", "flottant_64(i * 3 - 7)", "flottant_64(o.n)", "i",
                         "%sD" % R.choice(["0.5", "2.0", "3.0", "0.1", "1.0", "1e30", "1e-30", "0.0", "7.25"]),
                         "carre(%s)" % R.choice(vs), "pousse(t, %d, %s)" % (R.randint(0, 5), R.choice(vs)), "avance(o, %s)" % R.choice(vs),
                         "flottant_64(compte(o))", "t[entier(abs(%s)) %% 6]" % R.choice(vs), "abs(%s)" % R.choice(vs), "flottant_64(entier(%s * 0.001D))" % R.choice(vs)]).replace("%%", "%")
    if k < 0.33:
        return "racine(abs(%s * 1.0D))" % expr(vs, p - 1)
    if k < 0.36:
        return "racine(%s + 0.0D)" % expr(vs, p - 1)
    if k < 0.42:
        return "moitie(%s * 1.0D, %s - 0.0D)" % (expr(vs, p - 1), expr(vs, p - 1))
    if k < 0.46:
        return "(0.0D - %s)" % expr(vs, p - 1)
    return "(%s %s %s)" % (expr(vs, p - 1), R.choice("++--**/"), expr(vs, p - 1))


def instr(vs, ind, p):
    b = "    " * ind
    k = R.random()
    if k < 0.5:
        return b + "%s = %s;\n" % (R.choice(vs), expr(vs, R.randint(1, 3)))
    if k < 0.56:
        return b + "%s = %s;\n" % (R.choice(vs), R.choice(vs + ["t[1]", "o.x", "1.5D", "carre(%s)" % R.choice(vs)]))
    if k < 0.62:
        return b + "t[%d] = %s;\n" % (R.randint(0, 5), expr(vs, 2))
    if k < 0.68:
        return b + "o.%s = %s;\n" % (R.choice("xy"), expr(vs, 2))
    if k < 0.72:
        return b + "afficher(bits(%s));\n" % R.choice(vs)
    if k < 0.76:
        return b + "n = n + entier(%s) %% 1000;\n" % R.choice(vs)
    if p == 0:
        return b + "%s = %s * 0.5D + 1.0D;\n" % (R.choice(vs), R.choice(vs))
    if k < 0.9:
        c = "%s %s %s" % (expr(vs, 1), R.choice(["<", "<=", ">", ">=", "==", "!="]), expr(vs, 1))
        if R.random() < 0.3:
            c += R.choice([" && ", " || "]) + "i %% %d == 1" % R.randint(2, 4)
        return b + "si %s {\n" % c + suite(vs, ind + 1, p - 1, 2) + b + ("}\n" if R.random() < 0.5 else "} sinon {\n" + suite(vs, ind + 1, p - 1, 2) + b + "}\n")
    return b + "pour j%d dans 0..%d {\n" % (ind, R.randint(2, 6)) + suite(vs, ind + 1, p - 1, 3) + b + "}\n"


def suite(vs, ind, p, n):
    return "".join(instr(vs, ind, p) for _ in range(R.randint(1, n)))


def programme():
    vs = ["abcdefghklm"[k] for k in range(R.randint(2, 11))]
    s = R.choice(["", "", "dunon;\n"]) + TETE + "fonction principal() {\n    soit n = 0;\n    soit t: flottant_64[] = [0.5D, 1.25D, 3.0D, 0.1D, 100.0D, 1e-3D];\n    soit o = M { x: 1.5D, y: 0.25D, n: 4 };\n"
    for v in vs:
        s += "    soit %s = %s;\n" % (v, R.choice(["0.0D", "1.0D", "0.3D", "2.5D", "1e10D", "0.0D - 7.5D", "flottant_64(12)", "racine(2.0D)"]))
    s += "    pour i dans 0..%d {\n" % R.choice([5, 40, 200]) + suite(vs, 2, 2, 8)
    for v in vs:
        if R.random() < 0.8:
            s += "        si !(abs(%s) < 1e60D) || abs(%s) < 1e-60D { %s = %s; }\n" % (v, v, v, R.choice(["1.0D", "flottant_64(i + 1)", "0.7D"]))
    s += "    }\n    afficher(n, o.n, bits(o.x), bits(o.y), bits(serie(%s, 20)), bits(queue(%s, 1.0D, 30)));\n" % (vs[0], vs[1])
    s += "    pour i dans 0..6 { afficher(bits(t[i])); }\n"
    return s + "".join("    afficher(bits(%s));\n" % v for v in vs) + "}\n"


fautes, longs = [], 0
for k in range(N):
    src = programme()
    f, x, err = forger(src)
    if x is None:
        fautes.append((k, "pas forgé", err))
        open(os.path.join(D, "faute%d.vtx" % k), "w", encoding="utf-8").write(src)
        continue
    r = subprocess.run([x], capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        l = subprocess.run([L, f], capture_output=True, text=True, encoding="utf-8", timeout=240, env=E)
    except subprocess.TimeoutExpired:
        longs += 1
        continue
    if r.stdout != l.stdout or r.returncode != l.returncode:
        p = os.path.join(D, "faute%d.vtx" % k)
        open(p, "w", encoding="utf-8").write(src)
        d = next((i for i, (g, h) in enumerate(zip(r.stdout.split("\n"), l.stdout.split("\n"))) if g != h), "?")
        fautes.append((p, "ligne", d, r.stdout.split("\n")[d][:100] if d != "?" else r.stderr[-200:], l.stdout.split("\n")[d][:100] if d != "?" else l.stderr[-200:]))
dire(not fautes, "%d programmes à virgule (graine %d) : la sortie de la machine Rust%s" % (N, GRAINE, " (%d trop longs)" % longs if longs else ""), (len(fautes), fautes[:4]))
print("Tout est conforme." if not echecs else "%d ÉCHEC(S)" % echecs)
sys.exit(1 if echecs else 0)
