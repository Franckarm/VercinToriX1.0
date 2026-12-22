#!/usr/bin/env python3
"""0.940 : un tableau se montre comme il s'écrit (afficher, ecrire, texte, « + » avec un texte) : entiers, flottants (128 bits, et
64 sous « dunon; »), textes, logiques, tableaux de tableaux ; par une variable, un paramètre, un résultat, une case, une boucle.
Les deux compilateurs : les mêmes mots ; Lugus et le code machine : la même sortie. Un entier reste un entier."""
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
T = tempfile.mkdtemp(prefix="montrer-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


CORPS = """fonction moities(n): flottant[] {
    soit r: flottant[] = [];
    pour i dans 0..n { ajouter(r, i / 2.0); }
    retour r;
}
fonction dire(t: flottant[], m: texte[]) { afficher("dedans", t, m); }
fonction principal() {
    soit t = [1, 2, 3];
    ajouter(t, 0 - 4);
    afficher(t);
    soit v = [];
    afficher(v);
    ajouter(v, 7);
    afficher("v =", v, "et", longueur(v));
    soit f = [1.5, 2.0, 3.25];
    dire(f, ["a"]);
    afficher(moities(4));
    soit s = ["un", "deux \\"mots\\"", "li\\ngne", "é\\\\"];
    afficher(s);
    afficher([vrai, faux, inconnu, variable]);
    soit m = [[1.0, 2.0], [3.5]];
    afficher(m, m[1]);
    soit g = [["a", "b"], ["c"]];
    afficher(g, g[0]);
    soit e: entier[][] = [[1, 2], [3], []];
    afficher(e, e[0]);
    soit w = [];
    pour q dans 0..3 { ajouter(w, [q, q * q]); }
    afficher(w, w[2]);
    pour z dans w { ecrire(z); }
    afficher("");
    soit d = "t = " + t + " ; f = " + f + " ; s = " + s;
    afficher(d, longueur(d));
    afficher(texte(copie(t)), tableau(3));
    pour i, x dans m { afficher(i, x); }
    afficher(decouper("a b c", " "));
    soit n = t[0] + 41;
    soit h = 13835058055290552321;
    afficher(n, t[1], h);
}
"""
ATTENDU = """[1, 2, 3, -4]
[]
v = [7] et 1
dedans [1.5, 2.0, 3.25] ["a"]
[0.0, 0.5, 1.0, 1.5]
["un", "deux \\"mots\\"", "li\\ngne", "é\\\\"]
[vrai, faux, inconnu, variable]
[[1.0, 2.0], [3.5]] [3.5]
[["a", "b"], ["c"]] ["a", "b"]
[[1, 2], [3], []] [1, 2]
[[0, 0], [1, 1], [2, 4]] [2, 4]
[0, 0][1, 1][2, 4]
t = [1, 2, 3, -4] ; f = [1.5, 2.0, 3.25] ; s = ["un", "deux \\"mots\\"", "li\\ngne", "é\\\\"] 88
[1, 2, 3, -4] [0, 0, 0]
0 [1.0, 2.0]
1 [3.5]
["a", "b", "c"]
42 2 13835058055290552321
"""
for nom, src in (("128 bits", CORPS), ("« dunon; »", "dunon;\n" + CORPS.replace("afficher(n, t[1], h)", "afficher(n, t[1])"))):
    attendu = ATTENDU if nom == "128 bits" else ATTENDU.replace("42 2 13835058055290552321", "42 2")
    open(os.path.join(T, "p.vtx"), "w", encoding="utf-8").write(src)
    c1, t1 = jouer(V, "p.vtx")
    c2, t2 = jouer(L, "p.vtx")
    jouer(V, "compiler", "p.vtx", "p.mots")
    mv = [int(x) for x in open(os.path.join(T, "p.mots")).read().split(";")[0].split(",") if x]
    mp = vtx128.assembler(vtx128.compiler(src, dossier=T), True)[0]
    dire(c1 == 0 and t1 == attendu, nom + " : le code machine", t1)
    dire(c2 == 0 and t2 == attendu, nom + " : la machine Rust", t2)
    dire(mv == mp, nom + " : les mêmes mots par les deux compilateurs", (len(mv), len(mp)))
print("montrer un tableau : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
