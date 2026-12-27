#!/usr/bin/env python3
"""0.957 : un « si » ou un « selon » en valeur dans la tête d'un « si », d'un « pour », d'un « selon » : il se calcule avant, une fois ; là où
il ne se calculerait pas toujours (après « && », dans un « tantque »), il est refusé, et la faute dit quoi écrire. Et le signe d'un entier de
« dunon; » (64 bits) quand le programme touche aussi à des mots de 128 bits : le code machine le lisait positif. Un nom « matiere » ou
« point » qui n'est pas un type ne fait plus passer tout un programme en 128 bits. « continuer dehors; » quitte les boucles du dedans. Les deux compilateurs : les mêmes mots, les mêmes refus ;
Lugus et le code machine : la même sortie."""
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
T = tempfile.mkdtemp(prefix="tetes-")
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


JUSTES = {
    "dans un appel": ("""fonction f(a, b) { retour a * 10 + b; }
soit c = 1;
si f(si c == 1 { 4 } sinon { 5 }, 2) == 42 { afficher("oui"); } sinon { afficher("non"); }""", "oui\n"),
    "un tableau, juste après « dans »": ("""soit c = 0;
pour x dans si c == 1 { [1, 2] } sinon { [7, 8, 9] } { afficher(x); }""", "7\n8\n9\n"),
    "la borne d'une boucle": ("""soit c = 2;
pour i dans 0..(si c > 1 { 3 } sinon { 5 }) { afficher(i); }""", "0\n1\n2\n"),
    "la question d'un selon": ("""soit c = 2;
selon (si c > 1 { 3 } sinon { 5 }) { 3 { afficher("trois"); } autre { afficher("autre"); } }""", "trois\n"),
    "une étiquette, un selon en valeur": ("""soit c = 2;
dehors: pour i dans 0..max(1, si c > 1 { 3 } sinon { 5 }) {
    pour j dans 0..3 { si j == max(1, selon i { 0 { 2 } autre { 1 } }) { continuer dehors; } afficher(i, j); }
}""", "0 0\n0 1\n1 0\n2 0\n"),
    "continuer dehors quitte les boucles du dedans": ("""a: pour i dans 0..4 {
    pour j dans 0..3 {
        soit k = 0;
        tantque k < 3 { k += 1; si k == 2 && j == 1 { continuer a; } si i == 2 { arreter a; } ecrire(f"{i}{j}{k} "); }
    }
    ecrire("| ");
}
afficher("fin");""", "001 002 003 011 101 102 103 111 fin\n"),
    "à droite d'une comparaison": ("""soit m = "a";
si m == si 1 > 0 { "a" } sinon { "b" } { afficher("même"); }""", "même\n"),
    "des textes": ("""fonction g(c) {
    soit r = si c > 3 { "grand" } sinon { "petit" };
    si longueur(r + si c > 4 { "!" } sinon { "" }) == 6 { retour 1; }
    retour 0;
}
afficher(g(3), g(4), g(5));""", "0 0 1\n"),
    "matiere et point, des noms comme les autres": ("""dunon;
enumeration Mode { matiere, point }
soit a = -28;
afficher(flottant(a) * 0.5, flottant_64(a), racine(flottant(4 - 5 * a)), Mode.matiere, Mode.point);""", "-14.0 -28.0 12.0 matiere point\n"),
    "le signe, avec des mots de 128 bits": ("""dunon;
soit a = -28;
soit k: flottant_petuar = 1.5Q;
afficher(flottant(a) * 0.5, flottant_64(a) + 1.0D, flottant_petuar(a) * k, flottant(a) < 0.0, a / 3, abs(a), min(a, 2));
fonction f(x) { soit s = 0.0; pour i dans 0..x { s += flottant(i - 5) * 0.25; } retour s; }
afficher(f(9), arrondi(flottant(a) / 3.0), entier(flottant(a) * 0.5), a * 0.5);""", "-14.0 -27.0 -42.0 1 -9 28 -28\n-2.25 -9 -14 -14.0\n"),
}
REFUS = {
    "tantque": ("soit c = 2;\ntantque c < max(1, si c > 1 { 3 } sinon { 5 }) { c += 1; }",
                "la condition d'un « tantque » se relit à chaque tour : rangez d'abord ce « si » dans une variable"),
    "après « && »": ("soit c = 2; soit t = [1, 2];\nsi c < 2 && t[si c > 1 { 3 } sinon { 5 }] == 1 { afficher(1); }",
                     "ce « si » ne se calculerait que selon ce qui le précède : rangez-le d'abord dans une variable"),
}
for nom, (src, attendu) in JUSTES.items():
    p = os.path.join(T, "p.vtx")
    open(p, "w", encoding="utf-8").write(src + "\n")
    c1, t1 = jouer(V, "p.vtx")
    c2, t2 = jouer(L, "p.vtx")
    jouer(V, "compiler", "p.vtx", "p.mots")
    mv = [int(x) for x in open(os.path.join(T, "p.mots")).read().split(";")[0].split(",") if x]
    mp, e = mots_python(src + "\n")
    dire(c1 == c2 == 0 and t1 == t2 == attendu and mv == mp, nom + " : la même sortie, les mêmes mots", (t1, t2, attendu, e))
for nom, (src, mot) in REFUS.items():
    open(os.path.join(T, "p.vtx"), "w", encoding="utf-8").write(src + "\n")
    c, t = jouer(V, "p.vtx")
    mp, e = mots_python(src + "\n")
    dire(c == 1 and mot in t and mp is None and mot in e, "refusé : " + nom, (t, e))
print("les valeurs dans une tête : " + ("tout est conforme" if not echecs else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
