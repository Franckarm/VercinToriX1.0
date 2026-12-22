#!/usr/bin/env python3
"""0.940 : les fonctions en valeur gardent tout leur type. Avant, sans rien dire : « soit g = moitie; g(5.0) » passait et rendait les
bits d'un flottant (un nombre faux) ; « f(3) » d'une fonction sans nom dont le paramètre est un flottant y passait l'entier ; un
tableau ou un texte rendu par une fonction en valeur devenait un nombre. Une variable qui reçoit une fonction, nommée ou sans nom,
prend maintenant son type ; ses arguments sont convertis, son résultat garde le sien. Et : une fonction sans nom appelle les fonctions
que tiennent les variables d'autour ; une fonction à état rend un tableau, un texte, une structure ; vrai(v) vit dans sa branche.
Les deux compilateurs : les mêmes mots, les mêmes refus ; Lugus et le code machine : la même sortie."""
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
T = tempfile.mkdtemp(prefix="valeurs-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


CORPS = """structure P { x: flottant, nom: texte }
structure Boite { mesures: flottant[], noms: texte[], etats: logique[], coins: P[], rel: relatif, dit: texte }
fonction moitie(x: flottant): flottant { retour x / 2.0; }
fonction total(t: flottant[]): flottant { retour t[0] + t[1]; }
fonction noms(n): texte[] { retour ["a" + n, "b"]; }
fonction mes(n): flottant[] { retour [n / 2.0, 1.25]; }
fonction pt(n): P { retour P { x: n / 4.0, nom: "p" + n }; }
fonction neg(n): relatif { retour 0 - n; }
fonction salut(m: texte): texte { retour "salut " + m; }
fonction dit(t: flottant[], m: texte): texte { retour m + " " + t[0]; }
fonction applique(f: fonction(entier): P, n): P { retour f(n); }
structure Bouton { titre: texte, geste: fonction(flottant): texte, taille: fonction(entier): flottant }
fonction en_texte(x: flottant): texte { retour "x = " + x; }
fonction large(n): flottant { retour n * 1.5; }
fonction choisir(): fonction(flottant): texte { retour en_texte; }
fonction plus1(x) { retour x + 1; }
fonction double(x) { retour x * 2; }
fonction compose(f, g) { retour fonction(x) { retour f(g(x)); }; }
fonction composef(f: fonction(flottant): flottant, g: fonction(flottant): flottant): fonction(flottant): flottant {
    retour fonction(x: flottant): flottant { retour f(g(x)); };
}
fonction repete(n, geste) { pour i dans 0..n { geste(i); } }
fonction peut_etre(n): flottant[]? { si n == 0 { retour inconnu; } retour [n / 2.0]; }
fonction peut_texte(n): texte? { si n == 0 { retour inconnu; } retour "t" + n; }
fonction peut_p(n): P? { si n == 0 { retour inconnu; } retour pt(n); }
fonction principal() {
    // une variable qui reçoit une fonction prend tout son type
    soit g = moitie;
    afficher(g(5.0), g(5));
    soit s = salut;
    soit q = s("toi");
    afficher(s("moi"), q, q + " !");
    soit tt = total;
    afficher(tt([1, 2]), tt([1.5, 2.0]));
    soit r = noms;
    afficher(r(3)[0], r(4));
    soit m: fonction(entier): flottant[] = mes;
    soit m3 = m(3);
    afficher(m3[0] + 1.0, m(3)[0] + 1.0, m(3));
    soit k = neg;
    si k(5) < 0 { afficher("négatif", k(5) / 2); }
    soit d: fonction(flottant[], texte): texte = dit;
    afficher(d([1.5], "d"));
    soit p = pt;
    afficher(p(3), p(3).x, p(3).nom, applique(pt, 5));
    // une fonction sans nom aussi : ses paramètres, son résultat
    soit f1 = fonction(x: flottant) { afficher(x * 2.0); };
    f1(3.0);
    f1(3);
    soit f2 = fonction(t: flottant[]) { afficher(t[0] * 2.0, t); };
    f2([1, 2]);
    soit f3 = fonction(): texte[] { retour ["u", "v"]; };
    soit f4 = fonction(): texte { retour "abc"; };
    soit v3 = f3();
    afficher(f3()[0], f3(), v3[1], f4() + "!");
    // elle appelle les fonctions que tiennent les variables d'autour
    soit h = fonction() { afficher(g(7.0), g(5), s("dedans")); };
    h();
    afficher(g(3.0));
    soit c = compose(plus1, double);
    soit cf = composef(moitie, moitie);
    afficher(c(10), cf(10.0), cf(10));
    soit somme_i = 0;
    soit ajoute = fonction(x) { somme_i = somme_i + x; };
    repete(5, fonction(i) { ajoute(i); ajoute(1); });
    afficher(somme_i);
    soit fib = plus1;
    soit niveau = fonction(n) { soit k2 = fonction() { retour fib(n); }; retour k2(); };
    afficher(niveau(41));
    soit longueur = 3;
    soit u = fonction(w: texte) { retour longueur(w) + longueur; };       // la fonction, puis la variable
    afficher(u("abcd"));
    // une fonction à état rend un tableau, un texte, une structure ; vrai(v) vit dans sa branche
    selon peut_etre(3) { vrai(v) { afficher(v[0], v); } autre { afficher("rien"); } }
    selon peut_texte(3) { vrai(v) { afficher(v, v + "!"); } autre { afficher("rien"); } }
    selon peut_p(3) { vrai(v) { afficher(v, v.x, v.nom); } autre { afficher("rien"); } }
    selon peut_p(0) { vrai(v) { afficher(v); } inconnu { afficher("rien"); } autre { } }
    champs();
    // l'appel d'une fonction que tient un champ, un résultat ; « rangez-la » pour une case
    soit bouton = Bouton { titre: "ok", geste: en_texte, taille: large };
    afficher(bouton.geste(2.0), bouton.geste(3), bouton.taille(3) + 1.0, choisir()(4.0), bouton);
    soit pris = fonction() { afficher(bouton.geste(5.0)); };
    pris();
    soit ca = choisir();
    soit cb = bouton.geste;
    soit cases = [en_texte, en_texte];
    soit cc: fonction(flottant): texte = cases[1];
    afficher(ca(6.0), cb(7), cc(8.0));
}
fonction champs() {
    soit b = Boite { mesures: [1.5, 2.5], noms: ["u", "v"], etats: [vrai], coins: [pt(1), pt(2)], rel: 0 - 9, dit: "d" };
    afficher(b.mesures[1], b.noms[1], b.etats[0], b.coins[1].x, b.coins[1].nom, b.rel / 2, b.dit);
    b.coins[0].x = 7.5;
    b.mesures[0] = 8.5;
    soit bs = [b, b];
    afficher(b.coins[0].x + b.mesures[0], bs[1].mesures[0], bs[1].coins[0].nom, bs[0].noms[0]);
    pour c dans b.coins { afficher(c.nom, c.x); }
    pour i, m dans b.mesures { afficher(i, m + 1.0); }
    soit z = copie(b.mesures);
    ajouter(z, 3.75);
    afficher(z, retirer(z), retirer(z) + 1.0);
}
"""
ATTENDU = """2.5 2.5
salut moi salut toi salut toi !
3.0 3.5
a3 ["a4", "b"]
2.5 2.5 [1.5, 1.25]
négatif -2
d 1.5
P { x: 0.75, nom: "p3" } 0.75 p3 P { x: 1.25, nom: "p5" }
6.0
6.0
2.0 [1.0, 2.0]
u ["u", "v"] v abc!
3.5 2.5 salut dedans
1.5
21 2.5 2.5
15
42
7
1.5 [1.5]
t3 t3!
P { x: 0.75, nom: "p3" } 0.75 p3
rien
2.5 v vrai 0.5 p2 -4 d
16.0 8.5 p1 u
p1 7.5
p2 0.5
0 9.5
1 3.5
[8.5, 2.5, 3.75] 3.75 3.5
x = 2.0 x = 3.0 5.5 x = 4.0 Bouton { titre: "ok", geste: fonction, taille: fonction }
x = 5.0
x = 6.0 x = 7.0 x = 8.0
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
# les refus : les deux compilateurs disent la même chose
F = "fonction f(x: flottant): flottant { retour x; }\nfonction a(g: fonction(flottant): flottant) { afficher(g(1.0)); }\n"
for corps, ligne, mot in (
        ("a(fonction(x) { retour x; });", 4, "cette fonction sans nom ne convient pas à fonction(flottant): flottant : elle est fonction(entier): entier"),
        ("soit g = f; g(1.0, 2.0);", 4, "attend 1 argument(s), pas 2"),
        ("soit g = f; g = e;", 4, "« e » ne convient pas à fonction(flottant): flottant : elle est fonction(entier): entier"),
        ("soit n = 3; n = f(1.0);", 4, "une valeur de type flottant ne va pas là où l'on attend un entier : entier(…) la convertit"),
        ("soit fs = [f, f]; afficher(fs[1](2.0));", 4, "le type de cette fonction n'est pas connu : rangez-la dans une variable qui le dit"),
        ("afficher(1 2);", 4, "« , » ou « ) » attendu après un argument"),
        ("soit x = f(1.0); soit h = fonction() { afficher(x); };", 4, "une fonction sans nom prend « x » : écrivez son type (soit x: flottant = …)")):
    src = F + "fonction e(n) { retour n; }\nfonction principal() { " + corps + " }\n"
    open(os.path.join(T, "r.vtx"), "w", encoding="utf-8").write(src)
    c1, t1 = jouer(V, "r.vtx")
    try:
        vtx128.compiler(src, dossier=T)
        t2 = "accepté"
    except vtx128.VtxError as ex:
        t2 = str(ex)
    dire(c1 != 0 and f"ligne {ligne} : " in t1 and mot in t1 and mot in t2, "refusé : " + mot, (t1, t2))
print("les fonctions en valeur : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
