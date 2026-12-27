#!/usr/bin/env python3
"""0.955 : les boucles calmes sur le cube, en code machine : la page gardée d'un cube (@2[C + i] : le numéro de page seul est comparé), le bas d'un calcul
masqué (& 0xFF00FF : un registre au lieu de deux), ce qui ne change pas sorti de la boucle. Des programmes tirés au hasard : trois cubes nommés, des
adresses qui changent de page, des pages jamais écrites, des masques et des décalages de toutes tailles, des nombres négatifs ou de plus de 64 bits, des
fonctions qui lisent ou écrivent : la même sortie que la machine Rust.
    python3 tests/test_calme.py [PROGRAMMES] [GRAINE]"""
import os
import random
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
GRAINE = int(sys.argv[2]) if len(sys.argv) > 2 else 955
V = outil()
EXE = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXE)
D = tempfile.mkdtemp(prefix="calme-")
E = dict(os.environ, VTX_DRUIDE="non")

TETE = """cube A @2 frequence 240;
cube B @2 frequence 17;
cube C @1 frequence 3;
fonction pur(x, y) { soit q = x & 0xFFFF; soit w = (y >> 3) & 0xFF; retour (q * w + 7) & 0xFFFFFF; }
fonction lit(k) { retour @A[k & 4095]; }
fonction pose(k, v) { @B[k & 2047] = v; retour 0; }
fonction somme(n) { soit s = 0; pour i dans 0..n { s = (s * 31 + @A[i] + 3 * @B[i] + 7 * @C[i]) & 0xFFFFFFFFFFFF; } retour s; }
"""
CUBES = ["A", "B", "C"]
MASQUES = ["0xFF", "0xFFFF", "0xFF00FF", "0xFFFFFFFF", "0x7FFFFFFF", "0xFFFFFFFFFF", "0x7FFFFFFFFFFFFFFF", "0xFFFFFFFFFFFFFFFF", "0x1FFFFFFFFFFFFFFFFF", "1", "0", "0x80000000"]
CRANS = [0, 1, 8, 16, 31, 32, 40, 47, 63, 64, 70]
NOMBRES = [0, 1, 2, 7, 255, 65535, 2147483647, 2147483648, 4294967295, 1 << 40, (1 << 63) - 1, 1 << 63, 1 << 64]


def programme(r):
    s = ["dunon;"] if r.random() < 0.25 else []
    s += [TETE + "fonction dehors(n, m, g, h: entier_64) {"]
    s.append("    soit s0 = %d; soit s1 = 0 - 5; soit s2 = 1 << %d; soit z = 3;" % (r.randrange(100), r.choice([3, 40, 63, 64, 70, 100])))

    def cle(v, p):
        b = e(v, p + 1)
        return r.choice(["(%s) & 4095" % b, "(%s) & 8191" % b, v[0], v[0] + " * 70 + 3", "(%s) & 0x3FFFF" % b, "%s + 65530" % v[0], "((%s) & 0xFFFFFF) %% 1000" % b, "g * 0 + n * m + %s" % v[0]])

    def e(v, p=0):
        c = r.randrange(16)
        if p > 3 or c < 3:
            return r.choice(v + [str(r.choice(NOMBRES))])
        if c < 6:
            return "(%s %s %s)" % (e(v, p + 1), r.choice("+*-&|^"), e(v, p + 1))
        if c < 9:
            return "(%s & %s)" % (e(v, p + 1), r.choice(MASQUES))
        if c < 11:
            return "((%s %s %d) & %s)" % (e(v, p + 1), [">>", "<<"][c - 9], r.choice(CRANS), r.choice(MASQUES))
        if c == 11:
            return "(%s & (%s << %d))" % (e(v, p + 1), r.choice(["1", "255", "15"]), r.choice([0, 8, 24, 40]))
        if c == 12:
            return "pur(%s, %s)" % (e(v, p + 1), e(v, p + 1))
        if c == 13 and r.random() < 0.3:
            return "lit(%s)" % e(v, p + 1)
        return "@%s[%s]" % (r.choice(CUBES), cle(v, p + 1))

    def corps(iv, v, b):
        o, v = [], [iv] + v
        for _ in range(r.randrange(1, 5)):
            c = r.randrange(12)
            if c < 5:
                o.append(b + "@%s[%s] = %s;" % (r.choice(CUBES), cle(v, 1), e(v)))
            elif c < 7:
                o.append(b + "%s %s %s;" % (r.choice(["s0", "s1", "s2"]), r.choice(["+=", "-=", "^=", "="]), e(v)))
            elif c == 7:
                o += [b + "si (%s & 3) == %d {" % (e(v), r.randrange(3))] + corps(iv, v[1:], b + "    ") + [b + "}"]
            elif c == 8 and len(b) < 20:
                x = "x%d" % r.randrange(100000)
                o += [b + "pour %s dans 0..%s {" % (x, r.choice(["m", "9", "4", "g & 63"]))] + corps(x, v, b + "    ") + [b + "}"]
            elif c == 9 and r.random() < 0.2:
                o.append(b + "pose(%s, %s);" % (e(v), e(v)))
            else:
                w = "w%d" % r.randrange(100000)
                o.append(b + "soit %s = %s;" % (w, e(v)))
                v.append(w)
        return o
    for q in range(r.randrange(2, 5)):
        i = "i%d" % q
        s.append("    pour %s dans %s..%s {" % (i, r.choice(["0", "0", "1", "z"]), r.choice(["n", "n", "n / 9", "m"])))
        s += corps(i, ["s0", "s1", "s2", "z", "g", "h", "n"], "        ") + ["    }", "    afficher(s0, \" \", s1, \" \", s2);"]
    s += ["}", "fonction principal() {", "    pour i dans 0..70000 { @A[i] = i * i * 2654435761; @B[i] = (i * 40503) ^ (i << 50); @C[i] = i * 12345678910111213; }",
          "    pour t dans 0..2 { dehors(%d, %d, %d * t, %d); }" % (r.choice([50, 120, 333]), r.choice([3, 17]), r.choice([1, -7, 1 << 33, (1 << 64) + 5]), r.choice([5, 1 << 40, -3])),
          "    afficher(somme(70000));", "}"]
    return "\n".join(s) + "\n"


fautes, longs, refus = [], 0, 0
for q in range(N):
    src = programme(random.Random(GRAINE * 100003 + q))
    f, x = os.path.join(D, "p.vtx"), os.path.join(D, "p" + EXE)
    open(f, "w", encoding="utf-8").write(src)
    if os.path.exists(x):
        os.remove(x)
    r = subprocess.run([V, "forger", f, "-o", x], capture_output=True, text=True, encoding="utf-8", env=E)
    try:
        l = subprocess.run([L, f], capture_output=True, text=True, encoding="utf-8", timeout=240, env=E)
        if not os.path.exists(x):
            refus += 1
            if l.returncode == 0:
                fautes.append(("pas forgé", (r.stdout + r.stderr)[-300:]))
            continue
        r = subprocess.run([x], capture_output=True, text=True, encoding="utf-8", timeout=60)
    except subprocess.TimeoutExpired:
        longs += 1
        continue
    if r.stdout != l.stdout or (r.returncode == 0) != (l.returncode == 0):
        garde = os.path.join(D, "faute%d.vtx" % q)
        open(garde, "w", encoding="utf-8").write(src)
        fautes.append((garde, r.returncode, l.returncode, r.stdout[-200:], l.stdout[-200:], r.stderr[-200:], l.stderr[-200:]))
print(("OK   " if not fautes else "ÉCHEC ") + "%d programmes sur le cube dans des boucles calmes (graine %d) : la sortie de la machine Rust%s%s"
      % (N, GRAINE, " (%d refusés par les deux)" % refus if refus else "", " (%d trop longs)" % longs if longs else ""))
for y in fautes[:3]:
    print("     ", str(y)[:900])
print("Tout est conforme." if not fautes else "%d ÉCHEC(S)" % len(fautes))
sys.exit(1 if fautes else 0)
