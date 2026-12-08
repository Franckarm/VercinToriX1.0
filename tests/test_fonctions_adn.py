#!/usr/bin/env python3
"""0.862 : les fonctions ADN (« adn fonction »), le partage des boucles « en bandes » entre les fils du code machine, et
le commentaire après un import. Un seul test : les mêmes mots par les deux compilateurs, la même sortie sur Lugus, en
code machine (sans Rust), et les mêmes refus."""
import os
import subprocess
import sys
import tempfile

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, racine)
import vtx128  # noqa: E402

vtx128.COMPAT_64 = False
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
ADN = """importer "m.vtx"; // un commentaire
adn fonction fib(n) { si n < 2 { retour n; } retour fib(n - 1) + fib(n - 2); }
adn fonction quatre(a, b, c, d) { sortie(7); retour a * 1000 + b * 100 + c * 10 + d; }
adn fonction zero(n) { sortie(8); retour n - n; }
fonction principal() {
    sortie(fib(90)); sortie(double(21));
    sortie(quatre(1, 2, 3, 4)); sortie(quatre(1, 2, 3, 4)); sortie(quatre(4, 3, 2, 1));
    sortie(zero(5)); sortie(zero(5)); sortie(zero(0 - 1));
    soit s = 0;
    pour i dans 0..70000 { s = s + carre(i); }
    pour j dans 0..70000 { s = s + carre(j); }
    sortie(s);
}
adn fonction carre(x) { retour x * x; }
"""
BANDES = """fonction lot(a, b) {
    pour i dans a..b en bandes {
        soit x = i;
        pour j dans 0..(i % 7) { si j == 5 { continuer; } x = x * 3 + j; }
        @2[(700 << 24) + i] = @2[(700 << 24) + i] + x;
    }
    soit s = 0;
    pour k dans 0..b { s = (s * 31 + @2[(700 << 24) + k]) & 0xFFFFFFFFFFFF; }
    sortie(s);
}
fonction principal() { lot(0, 100000); lot(0, 3); lot(5, 6); lot(9, 9); lot(0, 257); lot(1000, 70000); }
"""
CAS = [("fonctions ADN", ADN), ("fonctions ADN, dunon", "dunon;\n" + ADN), ("le partage", BANDES),
       ("le partage, dunon", "dunon;\n" + BANDES)]
REFUS = ["adn fonction f(a: flottant) { retour 1; }\nfonction principal() { }",
         "adn fonction f() { retour 1; }\nfonction principal() { }",
         "adn fonction f(a, b, c, d, e) { retour 1; }\nfonction principal() { }"]
rate = 0


def dire(ok, nom, plus=""):
    global rate
    rate += not ok
    print(("OK   " if ok else "RATÉ ") + nom + ("" if ok else " : " + str(plus)[:300]))


with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "m.vtx"), "w", encoding="utf-8").write("fonction double(x) { retour x * 2; }\n")
    f, mots, exe = (os.path.join(d, x) for x in ("p.vtx", "p.mots", "p.exe"))

    def lancer(*a):
        return subprocess.run(a, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)

    for nom, src in CAS:
        open(f, "w", encoding="utf-8").write(src)
        m, _ = vtx128.assembler(vtx128.compiler(src, dossier=d), True)
        lancer(L, "compiler", f, mots)
        ml = [int(x) for x in open(mots).read().split(";")[0].split(",") if x]
        dire(m == ml, nom + " : les mêmes mots")
        a = lancer(L, f)
        r = lancer(L, "forger", f, "--x64", "--seul", "-o", exe)
        lignes = {lancer(exe).stdout for _ in range(5)} if r.returncode == 0 else {r.stdout + r.stderr}
        dire(a.returncode == 0 and lignes == {a.stdout} and len(a.stdout) > 5, nom + " : Lugus et le code machine",
             (a.stdout + a.stderr, lignes))
        if "ADN" in nom:
            # 7 et 8 (écrits par le calcul) ne sortent qu'une fois par jeu de paramètres
            dire(a.stdout.strip() == "2880067194370816120,42,7,1234,1234,7,4321,8,0,0,8,0,%d"
                 % (2 * sum(i * i for i in range(70000))), nom + " : une réponse ne se calcule qu'une fois", a.stdout)
    for src in REFUS:
        open(f, "w", encoding="utf-8").write(src)
        try:
            vtx128.compiler(src, dossier=d)
            e = ""
        except vtx128.VtxError as x:
            e = str(x)
        r = lancer(L, "compiler", f, mots)
        dire("de un à quatre" in e and e.split(" : ")[-1] in r.stdout + r.stderr, "refus : " + src[:34], (e, r.stdout + r.stderr))
print("les fonctions ADN et le partage : " + ("tout est conforme" if not rate else "%d raté(s)" % rate))
sys.exit(1 if rate else 0)
