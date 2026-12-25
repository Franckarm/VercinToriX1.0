#!/usr/bin/env python3
"""0.940 : les valeurs se montrent comme elles s'écrivent (afficher, ecrire, texte, « + » avec un texte).
1. un tableau : entiers, flottants (128 bits, et 64 sous « dunon; »), textes, logiques, tableaux de tableaux ; par une variable, un
   paramètre, un résultat, une case, une boucle ; « entier[] » écrit suffit ; une constante ; un entier reste un entier ;
2. une structure : chaque genre de champ, une structure dans une autre (quatre, puis « Noeud { … } »), une boucle de structures, nul,
   un tableau de structures (« [p, q] » en est un), une structure d'un module ;
3. une valeur d'une énumération : son nom ; entier(o) son nombre.
Les deux compilateurs : les mêmes mots ; Lugus et le code machine : la même sortie."""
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
STRUCTURES = """importer "forme.vtx" comme fo;
enumeration Outil { crayon, gomme, pinceau = 10 }
structure Centre { x: flottant, y: flottant }
structure Cercle { centre: Centre, rayon: flottant, plein: logique, outil: Outil, nom: texte, tags: texte[], notes: entier[][],
                   autres: Centre[], mesures: flottant[], etats: logique[], ecart: relatif, petit: entier_64, court: flottant_64,
                   f: fonction(entier): entier, r2: relatif[], n; nm: texte[][] }
structure Noeud { v, suivant: Noeud }
structure Vide { }
constante PAIRS = [2, 4, 6];
constante GRILLE = [[1, 2], [3]];
fonction double(x) { retour 2 * x; }
fonction faire(x: flottant): Cercle {
    retour Cercle { centre: Centre { x: x, y: 2.0 }, rayon: 3.5, plein: vrai, outil: Outil.gomme, nom: "un \\"beau\\" cercle",
                    tags: ["a", "b"], notes: [[1, 2], [3]], mesures: [0.5, 1.5], etats: [vrai, inconnu], ecart: 0 - 7, petit: 12,
                    court: flottant_64(1.5), f: double, r2: [0 - 1, 2], n: 5, nm: [["x"], ["y", "z"]] };
}
fonction liste_de(n): Noeud {
    soit t: Noeud = nul;
    pour i dans 0..n { t = Noeud { v: i, suivant: t }; }
    retour t;
}
fonction dire(c: Cercle, t: entier[], u: relatif[]) { afficher("le cercle :", c.centre, c.outil, c.notes, t, u); }
fonction rend(): entier[] { retour [7, 8]; }
fonction choisir(n): Outil { si n == 0 { retour Outil.gomme; } retour Outil.de(n); }
fonction principal() {
    soit c = faire(1.0);
    afficher(c);
    c.autres = [Centre { x: 9.0 }, c.centre];
    afficher(c.autres, c.centre);
    dire(c, [1, 2], [0 - 3]);
    afficher("centre = " + c.centre + " !");
    soit t = texte(c.centre);
    afficher(t, longueur(t));
    ecrire(c.centre);
    ecrire("\\n");
    afficher(liste_de(2));
    afficher(liste_de(9));
    soit boucle = Noeud { v: 1 };
    boucle.suivant = boucle;
    afficher(boucle);
    soit m = [[c.centre], [Centre { x: 1.0, y: 1.0 }, c.centre]];
    afficher(m);
    pour p dans m[1] { afficher(p); }
    pour i, p dans c.autres { afficher(i, p); }
    soit rien: Cercle = nul;
    soit v: Centre[] = [];
    afficher(rien, v, Vide { });
    soit q = c.autres[0];
    afficher(q, q.x, retirer(c.autres));
    afficher(PAIRS, GRILLE, GRILLE[0], GRILLE[1][0], rend());
    soit g: entier[] = rend();
    afficher(g);
    afficher(fo.carre(2), [fo.carre(3)]);
    fo.montre(fo.Forme { cote: 1 });
    // les énumérations
    soit o = c.outil;
    afficher(o, "et", choisir(0), choisir(1), choisir(7), Outil.gomme);
    afficher("outil : " + o + " (" + entier(o) + ")", texte(Outil.pinceau) + "!");
    ecrire(o);
    ecrire("\\n");
    soit n = o + 1;
    afficher(n, o == Outil.gomme, Outil.nom(o));
    si n == 3 { soit x: Outil = Outil.crayon; afficher(x); }
    si n == 3 { soit x = 3; afficher(x); }
}
"""
FORME = """structure Forme { cote, dit: texte }
fonction carre(n): Forme { retour Forme { cote: n, dit: "carré " + n }; }
fonction montre(f: Forme) { afficher("forme :", f); }
"""
ATTENDU_S = """Cercle { centre: Centre { x: 1.0, y: 2.0 }, rayon: 3.5, plein: vrai, outil: gomme, nom: "un \\"beau\\" cercle", tags: ["a", "b"], \
notes: [[1, 2], [3]], autres: nul, mesures: [0.5, 1.5], etats: [vrai, inconnu], ecart: -7, petit: 12, court: 1.5, f: fonction, \
r2: [-1, 2], n: 5, nm: [["x"], ["y", "z"]] }
[Centre { x: 9.0, y: inconnu }, Centre { x: 1.0, y: 2.0 }] Centre { x: 1.0, y: 2.0 }
le cercle : Centre { x: 1.0, y: 2.0 } gomme [[1, 2], [3]] [1, 2] [-3]
centre = Centre { x: 1.0, y: 2.0 } !
Centre { x: 1.0, y: 2.0 } 25
Centre { x: 1.0, y: 2.0 }
Noeud { v: 1, suivant: Noeud { v: 0, suivant: nul } }
Noeud { v: 8, suivant: Noeud { v: 7, suivant: Noeud { v: 6, suivant: Noeud { v: 5, suivant: Noeud { … } } } } }
Noeud { v: 1, suivant: Noeud { v: 1, suivant: Noeud { v: 1, suivant: Noeud { v: 1, suivant: Noeud { … } } } } }
[[Centre { x: 1.0, y: 2.0 }], [Centre { x: 1.0, y: 1.0 }, Centre { x: 1.0, y: 2.0 }]]
Centre { x: 1.0, y: 1.0 }
Centre { x: 1.0, y: 2.0 }
0 Centre { x: 9.0, y: inconnu }
1 Centre { x: 1.0, y: 2.0 }
nul [] Vide { }
Centre { x: 9.0, y: inconnu } 9.0 Centre { x: 1.0, y: 2.0 }
[2, 4, 6] [[1, 2], [3]] [1, 2] 3 [7, 8]
[7, 8]
Forme { cote: 2, dit: "carré 2" } [Forme { cote: 3, dit: "carré 3" }]
forme : Forme { cote: 1, dit: nul }
gomme et gomme crayon inconnu gomme
outil : gomme (2) pinceau!
gomme
3 1 gomme
crayon
3
"""
open(os.path.join(T, "forme.vtx"), "w", encoding="utf-8").write(FORME)
for nom, src in (("128 bits", CORPS), ("« dunon; »", "dunon;\n" + CORPS.replace("afficher(n, t[1], h)", "afficher(n, t[1])")),
                 ("les structures et les énumérations", STRUCTURES), ("les structures, « dunon; »", "dunon;\n" + STRUCTURES)):
    attendu = ATTENDU_S if src.endswith(STRUCTURES) else ATTENDU if nom == "128 bits" else ATTENDU.replace("42 2 13835058055290552321", "42 2")
    open(os.path.join(T, "p.vtx"), "w", encoding="utf-8").write(src)
    c1, t1 = jouer(V, "p.vtx")
    c2, t2 = jouer(L, "p.vtx")
    jouer(V, "compiler", "p.vtx", "p.mots")
    mv = [int(x) for x in open(os.path.join(T, "p.mots")).read().split(";")[0].split(",") if x]
    mp = vtx128.assembler(vtx128.compiler(src, dossier=T), True)[0]
    dire(c1 == 0 and t1 == attendu, nom + " : le code machine", t1)
    dire(c2 == 0 and t2 == attendu, nom + " : la machine Rust", t2)
    dire(mv == mp, nom + " : les mêmes mots par les deux compilateurs", (len(mv), len(mp)))
print("montrer une valeur : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
