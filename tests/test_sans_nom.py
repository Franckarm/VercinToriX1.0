#!/usr/bin/env python3
"""0.940 : ce qu'une fonction sans nom prend autour d'elle garde ce qu'il tient. Depuis la 0.859n, une variable prise vivait dans une
boîte comme un entier : la case d'un tableau de flottants ou de textes y rendait ses bits (un nombre faux, sans rien dire), un relatif
se comparait sans son signe, une structure était refusée. Les tableaux (entiers, flottants, textes, logiques, structures, tableaux de
tableaux), les textes, les relatifs, les structures, les énumérations ; lus et écrits des deux côtés ; à deux niveaux ; la variable
d'une boucle, par valeur. Les deux compilateurs : les mêmes mots ; Lugus et le code machine : la même sortie."""
import os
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
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
T = tempfile.mkdtemp(prefix="sans-nom-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


CORPS = """structure P { a, b }
enumeration Outil { crayon, gomme }
fonction noms(): texte[] { retour ["x", "y"]; }
fonction principal() {
    soit t = [1.5, 2.5];
    soit m = ["a", "b"];
    soit n = [1, 2];
    soit p = P { a: 1, b: 2 };
    soit s = "texte";
    soit s2 = noms()[1];
    soit o = Outil.gomme;
    soit l = [vrai, faux];
    soit r = [P { a: 5 }, p];
    soit f = fonction() {
        afficher(t[0], m[1], s, s2, n[0], p.a, o, l[1]);
        afficher(t, m, n, p, l, r, r[0].a);
        t[0] = t[1] + 7.0;
        p.a = 40;
        p = P { a: p.a + 2, b: 3 };
        ajouter(m, s + s2);
        r[0] = p;
        o = Outil.crayon;
    };
    f();
    afficher(t[0], m[0], s, n[1], p.b);
    afficher(t, m, n, p, o, r);
    // la variable d'une boucle, prise par valeur ; deux niveaux
    pour q dans r {
        soit g = fonction() { afficher("q :", q, q.a); };
        g();
    }
    pour w dans m {
        soit g = fonction(x) { soit h = fonction() { afficher("w :", w, x, t[1], p); }; h(); };
        g(3);
    }
    suite();
}
fonction suite() {
    soit r: relatif = 0 - 5;
    soit t: relatif[] = [0 - 3, 4];
    soit m = [[1.5, 2.0], [3.0]];
    soit k = 0;
    soit vide: flottant[] = [];
    soit deux: flottant[] = [1, 2];
    soit zero: flottant[] = tableau(2);
    soit f = fonction(n: relatif) {
        si r < 0 { afficher("négatif", r / 2, r % 3); }
        si t[0] < n { afficher("t[0] < n", t[0] / 2); }
        afficher(m[1][0] + 1.0, m[0], longueur(m), deux[1], zero);
        ajouter(vide, m[0][1]);
        k = k + 1;
        r = r + 1;
        t[1] = 0 - 9;
    };
    f(0 - 1);
    f(0 - 4);
    afficher(r, r / 2, t, m, k, vide, deux);
    si t[1] < 0 { afficher("t[1] est négatif"); }
    soit bas: relatif = 0 - 2;
    pour i dans bas..1 {
        soit g = fonction() { si i < 0 { afficher(i, i / 2); } };
        g();
    }
    // une fonction sans nom a ses variables à elle, même si elles portent le nom de celles d'à côté
    soit x = [1, 2];
    soit h1 = fonction(x: Outil) { soit y = x; afficher(x, y); };
    soit h2 = fonction(x: P) { soit y = [x, x]; afficher(x, y); };
    h1(Outil.gomme);
    h2(P { a: 1 });
    afficher(x);
}
"""
ATTENDU = """1.5 b texte y 1 1 gomme faux
[1.5, 2.5] ["a", "b"] [1, 2] P { a: 1, b: 2 } [vrai, faux] [P { a: 5, b: 0 }, P { a: 1, b: 2 }] 5
9.5 a texte 2 3
[9.5, 2.5] ["a", "b", "textey"] [1, 2] P { a: 42, b: 3 } crayon [P { a: 42, b: 3 }, P { a: 40, b: 2 }]
q : P { a: 42, b: 3 } 42
q : P { a: 40, b: 2 } 40
w : a 3 2.5 P { a: 42, b: 3 }
w : b 3 2.5 P { a: 42, b: 3 }
w : textey 3 2.5 P { a: 42, b: 3 }
négatif -2 -2
t[0] < n -1
4.0 [1.5, 2.0] 2 2.0 [0.0, 0.0]
négatif -2 -1
4.0 [1.5, 2.0] 2 2.0 [0.0, 0.0]
-3 -1 [-3, -9] [[1.5, 2.0], [3.0]] 2 [2.0, 2.0] [1.0, 2.0]
t[1] est négatif
-2 -1
-1 0
gomme gomme
P { a: 1, b: 0 } [P { a: 1, b: 0 }, P { a: 1, b: 0 }]
[1, 2]
"""
for nom, src in (("128 bits", CORPS), ("« dunon; »", "dunon;\n" + CORPS)):
    open(os.path.join(T, "p.vtx"), "w", encoding="utf-8").write(src)
    c1, t1 = jouer(V, "p.vtx")
    c2, t2 = jouer(L, "p.vtx")
    jouer(V, "compiler", "p.vtx", "p.mots")
    mv = [int(x) for x in open(os.path.join(T, "p.mots")).read().split(";")[0].split(",") if x]
    mp = vtx128.assembler(vtx128.compiler(src, dossier=T), True)[0]
    dire(c1 == 0 and t1 == ATTENDU, nom + " : le code machine", t1)
    dire(c2 == 0 and t2 == ATTENDU, nom + " : la machine Rust", t2)
    dire(mv == mp, nom + " : les mêmes mots par les deux compilateurs", (len(mv), len(mp)))
print("ce qu'une fonction sans nom prend : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
