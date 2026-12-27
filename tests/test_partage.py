#!/usr/bin/env python3
"""0.954 : le Druide partage le travail. En code machine, une boucle « pour » dont les tours ne se gênent pas se joue sur tous les cœurs.
  1. ce qui se partage, ce qui ne se partage pas, et la raison dite (vtx druide) ;
  2. des programmes tirés au hasard : l'équipe pour chaque boucle partageable (l'ARN « partager * 2 »), la mesure, et un seul fil (« partager * 0 ») :
     la même sortie, la même erreur ;
  3. l'erreur dite est celle du premier tour fautif, même si un tour plus loin tombe avant ;
  4. les sommes, les extrêmes, les cubes, les régions, en 128 et en 64 bits.
    python3 tests/test_partage.py [PROGRAMMES]"""
import os
import random
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
EXE = ".exe" if os.name == "nt" else ""
L = os.path.join(os.path.dirname(ici), "vtx-rs", "target", "release", "lugus" + EXE)       # la machine Rust : un autre témoin, s'il est là
D = tempfile.mkdtemp(prefix="partage-")
E = dict(os.environ, VTX_DRUIDE="non")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:1500]), flush=True)
    echecs += not ok


def forger(src, arn, nom="p"):
    """l'exécutable de src, avec cet ARN du Druide ; et combien de boucles partageables (code.xd)"""
    open(os.path.join(D, nom + ".vtx"), "w", encoding="utf-8").write(src)
    open(os.path.join(D, "druide.arn"), "w").write(arn)
    x = os.path.join(D, nom + EXE)
    if os.path.exists(x):
        os.remove(x)
    r = subprocess.run([V, "forger", nom + ".vtx", "-o", x], capture_output=True, text=True, encoding="utf-8", env=E, cwd=D)
    n = 0
    if "dire" in arn and os.path.exists(os.path.join(D, "code.xd")):
        n = open(os.path.join(D, "code.xd"), encoding="utf-8").read().count("partager ")
    return (x if os.path.exists(x) else None), n, r.stdout + r.stderr


def jouer(src, arn, *a):
    x, n, dit = forger(src, arn)
    if x is None:
        return ("refusé", dit), n
    r = subprocess.run([x, *a], capture_output=True, text=True, encoding="utf-8", env=E, cwd=D, timeout=300)
    return (r.returncode, r.stdout, r.stderr), n


# 1. ce qui se partage
CAS = [
    ("t[i] = i;", 1, ""), ("t[i + 2] = i; t[i + 2] += 1;", 1, ""), ("t[n - 1 - i] = i;", 0, "la même case de t"),
    ("t[i] = t[i] * 2 + 1;", 1, ""), ("t[i] = t[(i + 1) % n];", 0, "la même case de t"), ("t[0] = i;", 0, "la même case de t"),
    ("pour x dans 0..l { t[i * l + x] = x; }", 1, ""), ("pour x dans 1..l - 1 { t[x + l * i] = x; }", 1, ""),
    ("pour x dans 0..l { t[(i * l + x) * 3 + 1] = x; t[(i * l + x) * 3 + 1] += 2; }", 1, ""),
    ("pour x dans 0..l + 1 { t[i * l + x] = x; }", 0, "la même case de t"), ("pour x dans 0..l { t[i * l + x] = x; x += 1; }", 0, "la même case de t"),
    ("s += t[i];", 1, ""), ("s = s * 2 + t[i];", 0, "s garde sa valeur"), ("s -= u[i]; m += 1;", 1, ""), ("s += m; m += 1;", 0, "m garde sa valeur"),
    ("si t[i] > m { m = t[i]; }", 1, ""), ("si t[i] > m { m = u[i]; }", 0, "m garde sa valeur"), ("si t[i] > m { m = t[i]; s = i; }", 0, "s'écrit"),
    ("soit z = i; z = z * 2; t[i] = z;", 1, ""), ("afficher(i);", 0, "elle appelle afficher"), ("ajouter(t, i);", 0, "elle appelle ajouter"),
    ("si i == 7 { arreter; }", 0, "en sort au milieu"), ("si i % 7 == 0 { continuer; } t[i] = carre(i);", 1, ""), ("t[i] = lu(u, i);", 1, ""),
    ("t[i] = lu(t, i);", 0, "la même case de t"), ("f += 1.5D;", 0, "somme à virgule"), ("g[i] = flottant_64(i) * 0.5D;", 1, ""),
    ("@grille[i * 3 + 1] = i;", 1, ""), ("@grille[i / 2] = i;", 0, "la même case"), ("@grille[i] = 1; s += @grille[i];", 1, ""),
]
TETE = """cube grille @2 frequence 61;
fonction carre(x) { retour x * x; }
fonction lu(q: entier[], i) { soit r = 0; pour j dans 0..3 { r += q[(i + j) % longueur(q)]; } retour r; }
fonction principal() {
    soit n = 40; soit l = 5; soit s = 0; soit m = 0; soit f = 0.0D;
    soit t = tableau(1000); soit u = tableau(1000); soit g: flottant_64[] = [];
    pour k dans 0..1000 { ajouter(g, 0.0D); }
    pour i dans 0..n { CORPS }
    afficher(s, m, f, somme(t), t[5], g[7], @grille[4]);
}
"""
faux = []
for corps, oui, dit in CAS:
    src = TETE.replace("CORPS", corps)
    open(os.path.join(D, "c.vtx"), "w", encoding="utf-8").write(src)
    open(os.path.join(D, "druide.arn"), "w").write("")
    r = subprocess.run([V, "druide", "c.vtx"], capture_output=True, text=True, encoding="utf-8", env=E, cwd=D)
    lig = [x for x in r.stdout.split("\n") if x.startswith("    ligne 8 ")]
    if not lig or ("partagée entre les cœurs" in lig[0]) != bool(oui) or (dit and dit != "s'écrit" and dit not in lig[0]):
        faux.append((corps, r.stdout[:400] + r.stderr[:300]))
dire(not faux, f"{len(CAS)} boucles : partagée, ou seule, et pourquoi (vtx druide)", faux[:3])

# (0.959) les boucles « en bandes » aussi : sur tous les cœurs, ou dans un seul fil, et ce qui l'y garde
BANDES = """cube grille @2 frequence 61;
fonction carre(x) { retour x * x; }
fonction deux(i) { soit t = [i, i + 1]; retour t[0] + t[1]; }
fonction par(i) { retour deux(i) * 2; }
fonction principal() {
    pour i dans 0..400 en bandes { @grille[i] = carre(i); }
    pour i dans 0..400 en bandes { @grille[400 + i] = par(i); }
    afficher(@grille[20], @grille[420]);
}
"""
open(os.path.join(D, "b.vtx"), "w", encoding="utf-8").write(BANDES)
r = subprocess.run([V, "druide", "b.vtx"], capture_output=True, text=True, encoding="utf-8", env=E, cwd=D)
dire("ligne 6 : « en bandes », sur tous les cœurs" in r.stdout and "ligne 7 : « en bandes », mais dans un seul fil : deux prend dans la mémoire" in r.stdout
     and "(ligne 3)" in r.stdout, "une boucle « en bandes » : sur tous les cœurs, ou dans un seul fil, et pourquoi", r.stdout[:600] + r.stderr[:300])

# 3. la première erreur
SRC = """fonction lourd(n) { soit k = 0; pour j dans 0..n { k = (k * 7 + j) % 1000003; } retour k; }
fonction principal() {
    soit t = tableau(512); soit u = tableau(1000);
    pour i dans 0..512 {
        t[i] = lourd(3000 + 20000000 * (i == 100)) % 7;
        si i == 100 || i == 101 || i == 300 { t[i] = u[5000 + i]; }
        tantque i == 400 { t[i] = t[i] + 1; }
    }
}
"""
for tete in ("", "dunon;\n"):
    rs = [jouer(tete + SRC, "partager * 2\n")[0] for _ in range(3)]
    dire(all(r[0] == 1 and "indice 5100, tableau de 1000" in r[2] and r[2].count("vtx :") == 1 for r in rs),
         "le tour 100 est lent, puis fautif ; 101, 300 aussi, et 400 ne finit jamais : c'est l'erreur du tour 100" + (" (64 bits)" if tete else ""), rs)

# 4. les grandes sommes, les extrêmes, les cubes
SRC = """cube image @2 frequence 49;
region notes @1[1000..9000];
fonction f(x) { soit k = 0; tantque x > 0 { k += x % 10; x = x / 10; } retour k; }
fonction principal() {
    soit n = 60000; soit a = tableau(n);
    soit s = 5; soit haut = 0 - 1000000; soit bas = 1000000; soit z = 0;
    pour i dans 0..n { a[i] = (i * 7919 + i * i) % 1000003 - 500000; }
    pour i dans 0..n { s += a[i] * 3; si a[i] > haut { haut = a[i]; } si bas >= a[i] { bas = a[i]; } z -= f(i); }
    pour y dans 0..200 { pour x dans 0..300 { @image[y * 300 + x] = f(a[y * 300 + x] + 500000); } }
    pour i dans 0..8000 { @notes[1000 + i] = i * 3; }
    pour y dans 0..200 { pour x dans 0..300 { s += @image[y * 300 + x]; } }
    pour i dans 0..8000 { z += @notes[1000 + i]; }
    afficher(s, haut, bas, z);
}
"""
a = [(i * 7919 + i * i) % 1000003 - 500000 for i in range(60000)]


def chiffres(x):
    return sum(map(int, str(x)))


att = f"{5 + 3 * sum(a) + sum(chiffres(v + 500000) for v in a)} {max(a)} {min(a)} {3 * sum(range(8000)) - sum(chiffres(i) for i in range(60000))}\n"
for tete in ("", "dunon;\n"):
    for arn in ("dire\npartager * 2\n", "dire\n", "partager * 0\n"):
        r, n = jouer(tete + SRC, arn)
        dire(r[:2] == (0, att) and (n == 6 or "dire" not in arn), "sommes, extrêmes, cube, région" + (", en 64 bits" if tete else "")
             + (" : " + {"dire\npartager * 2\n": "l'équipe", "dire\n": "la mesure", "partager * 0\n": "un seul fil"}[arn]), (r, n, att))


# 2. au hasard
def programme(r):
    L = ["dunon;"] if r.random() < .3 else []
    L += ["fonction f1(x, y) { retour (x * 31 + y * 7) % 1009; }",
          "fonction f2(t: entier[], i) { soit s = 0; pour q dans 0..3 { s += t[(i + q) % longueur(t)] * (q + 1); } retour s; }",
          "fonction f3(x) { soit k = 0; tantque x > 0 { k += x % 10; x = x / 10; } retour k; }",
          "fonction g1(x: flottant_64): flottant_64 { retour x * 0.5D + 1.25D; }",
          "fonction dehors(a: entier[], b: entier[], c: entier[], u: flottant_64[], n, m) {",
          f"    soit s0 = {r.randrange(100)}; soit s1 = 5; soit s2 = 0; soit z = 3; soit m0 = 0 - 1000000; soit m1 = 1000000; soit m2 = 0 - 9; soit m3 = 9;"]
    ns = ["a", "b", "c"]

    def ex(v, d=0):
        c = r.randrange(14)
        if d > 2 or c < 3:
            return r.choice(v + [str(r.randrange(50))])
        if c < 6:
            return f"({ex(v, d + 1)} {r.choice('+*-')} {ex(v, d + 1)})"
        if c == 6:
            return f"f1({ex(v, d + 1)}, {ex(v, d + 1)})"
        if c == 7:
            return f"f3({ex(v, d + 1)} % 1000)"
        if c == 8:
            return f"f2({r.choice(ns)}, {ex(v, d + 1)} % 97)"
        if c < 12:
            return f"{r.choice(ns)}[({ex(v, d + 1)} % 97 + 97) % 97]"
        return f"({ex(v, d + 1)} % 13)"

    def corps(iv, xv, vars_, p, ecrit):
        o, v = [], [iv] + ([xv] if xv else []) + vars_
        for _ in range(r.randrange(1, 4)):
            c = r.randrange(12)
            t = r.choice(ecrit) if r.random() < .85 else r.choice(ns)
            if c < 4:
                i = (r.choice([f"{iv} * m + {xv}", f"{xv} + m * {iv}", f"{iv} * m + {xv}", f"{iv} * 9 + {xv}"]) if xv else
                     r.choice([iv, iv, iv, f"{iv} + 2", f"({iv} + 1) % n", f"3 * {iv} + {r.randrange(3)}", f"n - 1 - {iv}"]))
                o.append(p + f"{t}[{i}] {r.choice(['=', '=', '+='])} {ex(v)};")
            elif c < 6:
                o.append(p + f"{r.choice(['s0', 's1', 's2'])} {r.choice(['+=', '+=', '-='])} {ex(v)};")
            elif c == 6:
                o += [p + f"si {ex(v)} % 3 == {r.randrange(3)} {{"] + corps(iv, xv, vars_, p + "    ", ecrit) + [p + "}"]
            elif c == 7 and not xv:
                x = f"x{r.randrange(100000)}"
                o += [p + f"pour {x} dans {r.choice(['0..m', '0..m', '0..9', '0..4', '1..m - 1'])} {{"] + corps(iv, x, vars_, p + "    ", ecrit) + [p + "}"]
            elif c == 8 and r.random() < .3:
                o.append(p + f"z = {ex(v)};")
                v.append("z")
            elif c == 8:
                e, q = ex(v), r.randrange(4)
                op = [">", "<", ">=", "<="][q]
                o.append(p + (f"si {e} {op} m{q} {{ m{q} = {e}; }}" if r.random() < .5 else
                              f"si m{q} { {'>': '<', '<': '>', '>=': '<=', '<=': '>='}[op]} {e} {{ m{q} = {e}; }}"))
            elif c == 9:
                o.append(p + f"u[{iv}] = g1(u[{r.choice([iv, iv, iv, f'({iv} + 1) % n'])}]) + flottant_64(({ex(v)} % 100 + 100) % 100) / 7.0D;")
            elif c == 10:
                o.append(p + f"si {ex(v)} % 7 == 1 {{ continuer; }}")
            else:
                w = f"w{r.randrange(100000)}"
                o.append(p + f"soit {w} = {ex(v)};")
                v.append(w)
                vars_ = vars_ + [w]
        return o
    for q in range(r.randrange(2, 5)):
        i, tour = f"i{q}", r.random() < .15
        if tour:
            L.append(f"    pour k{q} dans 0..3 {{")
        L.append(f"    pour {i} dans {r.choice(['0', '0', '0', '1', 'z'])}..{r.choice(['n', 'n', 'n / 9', 'longueur(a) / 12', 'm'])} {{")
        L += corps(i, None, [], "        ", [r.choice(ns)]) + ["    }"] + ["    }"] * tour
        if r.random() < .3:
            L.append("    afficher(z, s0);")
    L += ["    afficher(s0, s1, s2, z, m0, m1, m2, m3);", "}", "fonction principal() {", f"    soit n = {r.randrange(9, 300)}; soit m = {r.randrange(1, 12)};",
          "    soit a = tableau(n * 12 + 20); soit b = tableau(n * 12 + 20); soit c = tableau(n * 12 + 20); soit u: flottant_64[] = [];",
          "    pour i dans 0..longueur(a) { a[i] = i * 17 % 101; b[i] = i * i % 97; c[i] = i; ajouter(u, flottant_64(i) / 3.0D); }",
          f"    dehors({r.choice(['a, b, c', 'a, b, c', 'a, b, c', 'a, a, c', 'b, c, b'])}, u, n, m);", "    dehors(a, b, c, u, n / 2, m);",
          "    afficher(somme(a), somme(b), somme(c)); soit h = 7;",
          "    pour i dans 0..longueur(a) { h = (h * 31 + a[i] * 3 + b[i] * 5 + c[i]) % 1000000007; } afficher(h, a[1], c[n]);",
          "    soit e = 0.0D; pour i dans 0..longueur(u) { e = e * 0.99D + u[i]; } afficher(e);", "}"]
    return "\n".join(L) + "\n"


parts = arrets = refus = 0
ecarts = []
for k in range(N):
    src = programme(random.Random(954000 + k))
    seul, _ = jouer(src, "partager * 0\n")
    equipe, n = jouer(src, "dire\npartager * 2\n")
    mesure, _ = jouer(src, "")
    parts += n
    if os.path.exists(L):
        rust = subprocess.run([L, "p.vtx"], capture_output=True, text=True, encoding="utf-8", env=E, cwd=D, timeout=600)
        if (rust.returncode == 0) != (seul[0] == 0) or (seul[0] == 0 and rust.stdout != seul[1]):
            ecarts.append((k, "la machine Rust", rust.returncode, rust.stdout[:600] + rust.stderr[:200], seul))
    refus += seul[0] == "refusé"
    arrets += seul[0] == 1
    if not seul == equipe == mesure:
        ecarts.append((k, seul, equipe, mesure))
dire(not ecarts and parts > N / 3 and refus == 0, f"{N} programmes au hasard : {parts} boucles partagées, {arrets} arrêtés sur une erreur : comme sur un seul fil",
     (refus, parts, ecarts[:2]))
print("Tout est conforme." if not echecs else f"{echecs} échec(s).")
sys.exit(1 if echecs else 0)
