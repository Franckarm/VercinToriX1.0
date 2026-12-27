#!/usr/bin/env python3
"""0.940 : la portée d'une variable, son bloc (docs/vtx-langage.md, section 23). Un nom se reprend une fois son bloc fermé, avec
un autre type s'il le faut ; deux « soit » dont le premier vit encore sont refusés ; une variable lue hors de son bloc est
refusée si elle peut n'avoir rien reçu (0.957), sauf celle d'une boucle. Les deux compilateurs : les mêmes mots, les mêmes refus ; Lugus et le code machine : la même sortie."""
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
T = tempfile.mkdtemp(prefix="portee-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def mots_python(src):
    try:
        return vtx128.assembler(vtx128.compiler(src, dossier=T), True)[0], ""
    except vtx128.VtxError as e:
        return None, str(e)


BONS = {
    "un type par bloc": ("""structure Pt { x, y }
fonction signe(n): texte {
    si n == 0 { soit t = "zéro"; retour t; }
    si n > 5 { soit t = 2 * n; retour "grand " + t; }
    soit t = 1.5;
    retour "petit " + t;
}
fonction principal() {
    afficher(signe(0), signe(3), signe(9));
    si 1 == 1 { soit p = Pt { x: 3, y: 4 }; soit x = p.x + p.y; afficher(x); }
    si 1 == 1 { soit p = "p"; soit x = p + 1; afficher(x); }
}
""", "zéro petit 1.5 grand 18\n7\np1\n"),
    "les boucles": ("""fonction principal() {
    soit s = "";
    pour i dans 0..3 { soit c = i * i; s = s + c; }
    pour i dans 0..3 { soit c = "c" + i; s = s + c; }
    pour x dans [1, 2] { s = s + x; }
    pour x dans [1.5, 2.5] { s = s + x; }
    pour x dans ["a", "b"] { s = s + x; }
    pour i, x dans ["u", "v"] { s = s + i + x; }
    soit i = 100;
    afficher(s, i);
}
""", "014c0c1c2121.52.5ab0u1v 100\n"),
    "les branches de selon": ("""fonction principal() {
    pour k dans 0..3 {
        selon k {
            0 { soit m = "non"; afficher(m); }
            1 { soit m = 7; afficher(m); }
            autre { soit m = 2.5; afficher(m); }
        }
    }
}
""", "non\n7\n2.5\n"),
    "les fonctions sans nom": ("""fonction principal() {
    si 1 == 1 { soit p = 7; soit f = fonction(x) { soit q = x + p; retour q; }; afficher(f(1)); }
    si 1 == 1 { soit p = 70; soit f = fonction(x) { soit q = 2 * x; soit p2 = p; retour q + p2; }; afficher(f(1)); }
    soit g = fonction(p) { si p > 1 { soit z = p; retour z; } soit z = 0 - p; retour z; };
    afficher(g(5), g(1));
}
""", "8\n72\n5 -1\n"),
    # la variable d’une boucle se lit après elle ; les autres se déclarent dehors (0.957)
    "lue hors de son bloc": ("""fonction principal() {
    soit y = 0;
    si 1 == 1 { y = 5; }
    afficher(y);
    pour i dans 0..4 { }
    afficher(i);
    pour i dans 0..2 { }
    afficher(i);
}
""", "5\n4\n2\n"),
}
for nom, (src, attendu) in BONS.items():
    p = os.path.join(T, "p.vtx")
    open(p, "w", encoding="utf-8").write(src)
    c1, t1 = jouer(V, "p.vtx")
    c2, t2 = jouer(L, "p.vtx")
    jouer(V, "compiler", "p.vtx", "p.mots")
    mv = [int(x) for x in open(os.path.join(T, "p.mots")).read().split(";")[0].split(",") if x]
    mp, e = mots_python(src)
    dire(c1 == c2 == 0 and t1 == t2 == attendu and mv == mp, nom + " : la même sortie, les mêmes mots", (t1, t2, attendu, e))

REFUS = {
    "deux « soit », le premier vit encore": "fonction principal() { soit a = 1; soit a = 2; }",
    "dans un bloc intérieur": "fonction principal() { soit a = 1; si a == 1 { soit a = 2; afficher(a); } }",
    "un paramètre": "fonction f(x) { si x > 0 { soit x = 3; afficher(x); } } fonction principal() { f(1); }",
    "deux fois, et lue hors de ses blocs": "fonction principal() { si 1 == 1 { soit y = 5; } si 1 == 0 { soit y = 6; } afficher(y); }",
    "elle-même dans son calcul": "fonction principal() { si 1 == 1 { soit x = 1; } si 1 == 1 { soit x = x + 1; afficher(x); } }",
}
for nom, src in REFUS.items():
    open(os.path.join(T, "p.vtx"), "w", encoding="utf-8").write(src + "\n")
    c, t = jouer(V, "p.vtx")
    mp, e = mots_python(src)
    mot = "est inconnue dans certains cas" if nom in ("deux fois, et lue hors de ses blocs", "elle-même dans son calcul") else "déjà déclarée"
    dire(c == 1 and mot in t and mp is None and mot in e, "refusé : " + nom, (t, e))
open(os.path.join(T, "p.vtx"), "w", encoding="utf-8").write(
    "fonction principal() {\n    si 1 == 1 { soit nombre_de = 1; }\n    si 1 == 1 { soit nombre_de = 2; afficher(nombr_de); }\n}\n")
c, t = jouer(V, "p.vtx")
dire(c == 1 and "vouliez-vous dire « nombre_de » ?" in t and "·" not in t, "un nom repris se dit comme il est écrit", t)
print("la portée : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
