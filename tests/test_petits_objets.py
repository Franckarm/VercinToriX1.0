#!/usr/bin/env python3
"""0.951 : les petits objets, les divisions par un nombre écrit et le tri par casiers, en code machine, contre une autre façon de les calculer.
  1. des objets tirés au hasard (créés, gardés, rendus, oubliés, dans des boucles) : ce qu'un tour de boucle prend et ne garde pas est rendu
     d'un coup (l'ARN d'un moment) ; rien de ce qui reste ne doit en souffrir : la même sortie que la machine Rust ;
  2. a / d, a % d, a ./ d, a .% d pour des dizaines de d écrits, en 128 et 64 bits, avec et sans « hex; » : contre Python ;
  3. trier : des entiers de toutes les largeurs, des flottants : contre Python ;
  4. un fichier écrit de plus de 64 Mo est entier (avant la 0.951, la suite se perdait sans un mot).
    python3 tests/test_petits_objets.py [PROGRAMMES] [GRAINE]"""
import os
import random
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 24
GRAINE = int(sys.argv[2]) if len(sys.argv) > 2 else 951
R = random.Random(GRAINE)
V = outil()
EXE = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXE)
D = tempfile.mkdtemp(prefix="objets-")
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
    return f, x if os.path.exists(x) else None, (r.stdout + r.stderr)[-400:]


TETE='''structure P { x, y: entier, s: P, n: texte }
fonction neuf(a, b): P { retour P { x: a, y: b, n: "p" }; }
fonction chaine(n): P { soit r: P = nul; pour i dans 0..n { r = P { x: i, y: n, s: r }; } retour r; }
fonction somme_p(p: P) { soit s = 0; tantque p != nul { s += p.x * 3 + p.y; p = p.s; } retour s; }
fonction prof(p: P) { si p == nul { retour 0; } retour 1 + prof(p.s); }
fonction double(p: P): P { retour P { x: p.x * 2, y: p.y + 1, s: p.s, n: p.n }; }
fonction garde(o: P, p: P) { o.s = p; retour o.x; }
fonction monte(o: P, v) { o.x = (o.x + v) % 100003; retour o.x; }
fonction meme(p: P): P { retour p; }
fonction dit(p: P): texte { retour "<" + texte(p.x) + "," + texte(p.y) + ">"; }
fonction arbre(n): P { si n == 0 { retour P { x: 1, y: 0 }; } soit a = arbre(n - 1); retour P { x: a.x + n, y: a.y, s: a }; }
fonction trouve(n) { pour i dans 0..n { soit q = neuf(i, n); si q.x * q.x > n { retour q.x; } } retour -1; }
fonction garde_un(n): P { soit m = neuf(-1, 0); pour i dans 0..n { soit q = neuf(i * 7 % 13, i); si q.x > m.x { m = q; } } retour m; }
fonction premier_grand(n): P { pour i dans 0..n { soit q = neuf(i, i * 3); si q.y > n { retour q; } } retour nul; }
'''
def corps(R,p,outer,ind,prof):
    l=[]; loc=[]; pad='    '*ind
    for _ in range(R.randrange(2,6)):
        x=R.random(); o=R.choice(['a','b','c']); i=R.choice(outer)
        if x<.12: v=f'q{R.randrange(10**6)}'; loc.append(v); l.append(f'{pad}soit {v} = neuf({i} % 17, {R.randrange(9)});')
        elif x<.2: v=f'q{R.randrange(10**6)}'; l.append(f'{pad}soit {v} = double({R.choice(loc) if loc else o});'); loc.append(v)
        elif x<.3: l.append(f'{pad}t = (t + somme_p(chaine({i} % {R.randrange(1,9)}))) % 1000003;')
        elif x<.38: l.append(f'{pad}t = (t + prof(arbre({i} % 6)) * 7) % 1000003;')
        elif x<.44: l.append(f'{pad}{o} = {R.choice(loc) if loc and R.random()<.7 else f"neuf({i} % 11, 4)"};')
        elif x<.5: l.append(f'{pad}garde({o}, {R.choice(loc) if loc and R.random()<.7 else f"neuf({i} % 5, 2)"});')
        elif x<.57: l.append(f'{pad}monte({o}, {i});')
        elif x<.63: l.append(f'{pad}{o}.y = {i} % 31;')
        elif x<.67: l.append(f'{pad}{o}.s = {R.choice(loc) if loc else "nul"};')
        elif x<.72: l.append(f'{pad}si {i} % {R.randrange(5,40)} == 3 {{ {R.choice(["continuer","arrêter"])}; }}')
        elif x<.77: l.append(f'{pad}si {i} % 50 == 7 {{ m = m + dit({R.choice(loc) if loc else o}); }}')
        elif x<.82: l.append(f'{pad}t = (t + longueur(dit({R.choice(loc) if loc else o}))) % 1000003;')
        elif x<.86: l.append(f'{pad}si longueur(tab) < 40 {{ ajouter(tab, {R.choice(loc) if loc else f"neuf({i} % 19, 8)"}); }}')
        elif x<.89: l.append(f'{pad}tab[{i} % longueur(tab)] = {R.choice(loc) if loc and R.random()<.6 else f"neuf({i} % 23, 1)"};')
        elif x<.92: l.append(f'{pad}t = (t + trouve({i} % 30) + garde_un({i} % 9).x) % 1000003;')
        elif x<.94: l.append(f'{pad}{o} = garde_un({i} % 14);')
        elif x<.96: l.append(f'{pad}soit w{R.randrange(10**6)} = meme({o});')
        elif x<.965: l.append(f'{pad}t = (t + longueur(texte(flottant_64({i} % 97 + 1) * 1.7e{R.randrange(-300,300)}D))) % 1000003;')
        elif x<.975:
            # posé un tour sur k, lu à tous les autres : il garde sa valeur d'un tour à l'autre (0.957 : déclaré avant les boucles)
            v=f'v{R.randrange(10**6)}'; k=R.randrange(2,5)
            AVANT.append(v); l.append(f'{pad}si {i} % {k} == 0 {{ {v} = neuf({i} % 101, 3); }}'); l.append(f'{pad}soit x{v} = neuf(7777, 7);')
            l.append(f'{pad}si {v} != nul {{ t = (t + {v}.x + x{v}.y) % 1000003; }}')
        elif prof>0:
            j=f'j{R.randrange(10**6)}'; l.append(f'{pad}pour {j} dans 0..{R.randrange(1,12)} {{'); l+=corps(R,p,outer+[j],ind+1,prof-1); l.append(pad+'}')
        if R.random()<.12 and prof>0:
            j=f'j{R.randrange(10**6)}'; l.append(f'{pad}soit {j} = {R.randrange(1,9)}; tantque {j} > 0 {{'); l.append(f'{pad}    {j} -= 1;'); l+=corps(R,p,outer+[j],ind+1,prof-1); l.append(pad+'}')
    return l
AVANT = []
def prog():
    AVANT.clear()
    l=['fonction principal() {','    soit a = neuf(1, 2); soit b = neuf(3, 4); soit c = neuf(5, 6); soit t = 0; soit m = "";','    soit tab = [neuf(7, 7)];']
    for _ in range(R.randrange(1,4)):
        i=f'i{R.randrange(10**6)}'; n=R.choice([5,60,400,3000]+([60000] if R.random()<.35 else []))
        l.append(f'    pour {i} dans 0..{n} {{'); l+=corps(R,None,[i],2,2); l.append('    }')
        l.append('    afficher(t, a.x, a.y, b.x, b.y, c.x, c.y, longueur(m)); pour z dans tab { ecrire(z.x, z.y, ""); } afficher();')
        l.append('    si a.s != nul { afficher(a.s.x, a.s.y); } si b.s != nul { afficher(b.s.x, b.s.y); }')
    l[2:2] = [f'    soit {v}: P = nul;' for v in AVANT]
    l.append('    afficher(m);'); l.append('}')
    return ('dunon;\n' if R.random()<.3 else '')+TETE+'\n'.join(l)+'\n'

# 1. les objets
justes, ecarts = 0, []
for i in range(N):
    src = prog()
    f, x, dit = forger(src)
    if x is None:
        ecarts.append((i, dit))
        continue
    a = subprocess.run([x], capture_output=True, text=True, encoding="utf-8", env=E, timeout=300)
    b = subprocess.run([L, f], capture_output=True, text=True, encoding="utf-8", env=E, timeout=900)
    if a.stdout == b.stdout and (a.returncode == 0) == (b.returncode == 0):
        justes += 1
    else:
        ecarts.append((i, a.stdout[-150:] + a.stderr[-150:], b.stdout[-150:] + b.stderr[-150:]))
        open(os.path.join(ici, "petits_objets_echec.vtx"), "w", encoding="utf-8").write(src)
dire(not ecarts, f"{N} programmes de petits objets (graine {GRAINE}) : la sortie de la machine Rust", ecarts[:3])
f, x, dit = forger("structure P { v: entier, s: P }\nfonction liste_(n): P { soit r: P = nul; pour i dans 0..n { r = P { v: i, s: r }; } retour r; }\n"
                   "fonction compte(p: P) { soit n = 0; tantque p != nul { n += p.v; p = p.s; } retour n; }\n"
                   "fonction principal() { soit s = 0; pour i dans 0..20000 { s += compte(liste_(100)); } afficher(s, purges()); }\n")
s = subprocess.run([x], capture_output=True, text=True, env=E).stdout if x else dit
dire(s == "99000000 0\n", "deux millions d'objets d'un moment : le ramasse-miettes ne passe pas une fois", s)


# 1 bis. le tas est commun à tous les fils : une boucle « en bandes » qui y prend se joue sur un seul
f, x, dit = forger("""structure P { x, y: entier, s: P }
fonction objets(i) { soit n = 0; pour j dans 0..200 { soit p: P = P { x: i + j, y: j }; soit q: P = P { x: p.x * 2, y: j, s: p }; n += q.s.x + q.x; } retour n; }
fonction tableaux(i) { soit t = tableau(8); pour j dans 0..8 { t[j] = i * j; } retour somme(t) + longueur("n" + texte(i)); }
fonction principal() {
    soit r = tableau(1200); soit r2 = tableau(3000);
    pour i dans 0..1200 en bandes { r[i] = objets(i); }
    pour i dans 0..3000 en bandes { r2[i] = tableaux(i); }
    afficher(somme(r), somme(r2));
}
""")
s = [subprocess.run([x], capture_output=True, text=True, env=E).stdout for _ in range(12)] if x else [dit]
dire(set(s) == {"503280000 125971890\n"}, "deux boucles en bandes qui prennent dans le tas, douze fois : toujours juste", set(s))

# 2. les divisions
def tronc(a, b):
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


n, faux = 0, []
for w in (128, 64):
    M = (1 << w) - 1
    ds = [1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 60, 64, 100, 127, 128, 255, 641, 1000, 3600, 65535, 65536, 65537, 1000003, 1 << 30, 2147483645] \
        + [R.randrange(2, 1 << R.randrange(2, 31)) for _ in range(20)]
    aa = [0, 1, 2, 6, 7, 9, 10, M, M - 1, M >> 1, (M >> 1) + 1, (1 << 32) - 1, 1 << 32, (1 << 63) - 1, 1 << 63, (1 << 64) - 1, M - 6, M - 99] \
        + [R.getrandbits(R.randrange(1, w + 1)) for _ in range(40)] + [(d * R.randrange(1, 1 << 30) + e) & M for d in ds[:20] for e in (-1, 0, 1)]
    aa = [a & M for a in aa]
    for hexa in (False, True):
        src = ("dunon;\n" if w == 64 else "") + ("hex;\n" if hexa else "") + "\n".join(
            f"fonction f{k}(a) {{ sortie(a / {d}); sortie(a % {d}); sortie(a ./ {d}); sortie(a .% {d}); }}" for k, d in enumerate(ds)) \
            + "\nfonction principal() { soit n = entrée(); pour i dans 0..n { soit a = entrée(); " + " ".join(f"f{k}(a);" for k in range(len(ds))) + " } }\n"
        f, x, dit = forger(src)
        r = subprocess.run([x, str(len(aa))] + [str(a) for a in aa], capture_output=True, text=True, env=E) if x else None
        s = [int(v) for v in r.stdout.replace(",", " ").split()] if r else []
        att = []
        for a in aa:
            sa = a - (1 << w) if a >> (w - 1) else a
            for d in ds:
                sg = (tronc(sa, d) & M, (sa - d * tronc(sa, d)) & M)
                att += [*((a // d, a % d) if hexa else sg), *sg]
        n += len(att)
        if s != att:
            faux.append((w, hexa, len(s), len(att), dit))
dire(not faux, f"{n} divisions par un nombre écrit, en 128 et 64 bits : le résultat de Python", faux)

# 3. les tris
n, faux = 0, []
for w in (128, 64):
    f, x, dit = forger(("dunon;\n" if w == 64 else "") + "fonction principal() { soit n = entrée(); soit t = tableau(n); pour i dans 0..n { t[i] = entrée(); } "
                       "trier(t); pour i dans 0..n { sortie(t[i]); } }\n")
    for _ in range(30):
        c, b = R.choice([0, 1, 2, 31, 33, 100, 500, 3000]), R.choice([1, 4, 8, 9, 16, 31, 33, 63, 64, w - 1, w])
        v = [R.getrandbits(b) if R.random() < .7 else (-R.getrandbits(b)) & ((1 << w) - 1) for _ in range(c)]
        if c > 5:
            v[:4] = [1 << (w - 1), (1 << (w - 1)) - 1, 0, (1 << w) - 1] if R.random() < .3 else v[:4]
        s = subprocess.run([x, str(c)] + [str(y) for y in v], capture_output=True, text=True, env=E).stdout
        n += 1
        if [int(y) for y in s.replace(",", " ").split()] != sorted(v, key=lambda y: y - (1 << w) if y >> (w - 1) else y):
            faux.append((w, c, b))
f, x, dit = forger("fonction principal() { pour n dans [40, 700, 50000] { soit t: flottant[] = [0.0; n]; soit v: flottant_64[] = [0.0; n]; graine(n);\n"
                   "    pour i dans 0..n { t[i] = flottant(hasard(2001) - 1000) / 7.0; v[i] = flottant_64(hasard(2001) - 1000) / 7.0; }\n"
                   "    soit st = somme(t); trier(t); trier(v); soit bon = 1;\n"
                   "    pour i dans 1..n { si t[i] < t[i - 1] || v[i] < v[i - 1] { bon = 0; } } afficher(bon, abs(st - somme(t)) < 0.000001); } }\n")
s = subprocess.run([x], capture_output=True, text=True, env=E).stdout if x else dit
dire(not faux and s == "1 1\n" * 3, f"{n} tris d'entiers, et des flottants : l'ordre de Python", (faux, s))
# 4. un gros fichier
f, x, dit = forger("""fonction principal() {
    soit c = ouvrir_ecriture("octets:gros.bin"); pour i dans 0..70000000 { ecrire_car(c, i & 255); } afficher(fermer(c));
    soit d = ouvrir_lecture("octets:gros.bin"); soit n = 0; soit s = 0; soit v = lire_car(d); tantque v != -1 { n += 1; s += v; v = lire_car(d); }
    afficher(n, s);
}
""")
s = subprocess.run([x], capture_output=True, text=True, env=E, cwd=D).stdout if x else dit
dire(s == "0\n70000000 8924991808\n", "un fichier de soixante-dix millions d'octets, écrit puis relu : entier", s)
print("Tout est conforme." if not echecs else f"{echecs} échec(s).")
sys.exit(1 if echecs else 0)
