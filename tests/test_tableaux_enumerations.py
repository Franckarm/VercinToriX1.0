#!/usr/bin/env python3
"""0.942 : le tableau d'une énumération, Outil[] (docs/vtx-langage.md, section 30) : dans les mots, un tableau d'entiers ; ses cases
sont des Outil, vérifiées à l'écriture, montrées par leur nom. Les deux compilateurs : les mêmes mots, les mêmes refus ; la machine
Rust et le code machine : la même sortie."""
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
T = tempfile.mkdtemp(prefix="tabenum-")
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


PROG = """enumeration Outil { pinceau, gomme, pipette }
enumeration Salle { forge, atelier }
structure Boite { nom: texte, outils: Outil[], pile: Outil[][] }
constante DEPART = [Outil.gomme, Outil.pipette];
constante TOUS: Outil[] = [Outil.pinceau, Outil.gomme, Outil.pipette];
fonction double(os: Outil[]): Outil[] { soit r: Outil[] = []; pour o dans os { ajouter(r, o); ajouter(r, o); } retour r; }
fonction compte(os: Outil[], quoi: Outil) { soit n = 0; pour o dans os { si o == quoi { n = n + 1; } } retour n; }
fonction principal() {
    soit os = [Outil.pinceau, Outil.gomme];
    afficher(os);
    afficher(os[1], longueur(os), DEPART, DEPART[0], TOUS);
    ajouter(os, Outil.pipette);
    os[0] = Outil.gomme;
    afficher("j'ai " + os + " et " + os[0]);
    pour o dans os { selon o { pinceau { ecrire("p "); } gomme { ecrire("g "); } pipette { ecrire("i "); } inconnu { ecrire("? "); } } }
    pour i, o dans double(os) { ecrire(texte(i) + Outil.nom(o) + " "); }
    afficher("");
    soit dernier = retirer(os);
    afficher(dernier, os, compte(double(os), Outil.gomme));
    soit b = Boite { nom: "b", outils: copie(os), pile: [[Outil.gomme], []] };
    ajouter(b.outils, dernier);
    afficher(b, b.outils[2], b.pile[0][0]);
    soit vide: Outil[] = tableau(3);
    vide[1] = Outil.pinceau;
    afficher(vide, contient(os, Outil.gomme), indice(os, Outil.gomme));
    soit f = fonction() { afficher(os, os[0]); };
    f();
    soit v2: Outil[] = nul;
    afficher(v2, Boite { });
}
"""
ATTENDU = """[pinceau, gomme]
gomme 2 [gomme, pipette] gomme [pinceau, gomme, pipette]
j'ai [gomme, gomme, pipette] et gomme
g g i 0gomme 1gomme 2gomme 3gomme 4pipette 5pipette 
pipette [gomme, gomme] 4
Boite { nom: "b", outils: [gomme, gomme, pipette], pile: [[gomme], []] } pipette gomme
[inconnu, pinceau, inconnu] 1 0
[gomme, gomme] gomme
nul Boite { nom: nul, outils: nul, pile: nul }
"""
for dunon in ("", "dunon;\n"):
    open(os.path.join(T, "p.vtx"), "w", encoding="utf-8").write(dunon + PROG)
    m = os.path.join(T, "p.mots")
    if os.path.exists(m):
        os.remove(m)
    c, s = jouer(V, "compiler", "p.vtx", "p.mots")
    mv = [int(x) for x in open(m).read().split(";")[0].split(",") if x] if c == 0 and os.path.exists(m) else None
    mp, e = mots_python(dunon + PROG)
    dire(mv is not None and mv == mp, f"les mêmes mots par les deux compilateurs{' (dunon)' if dunon else ''}", (s[-300:], e))
    sl, sx = jouer(L, "p.vtx")[1], jouer(V, "p.vtx")[1]
    dire(sl == sx == ATTENDU, f"la même sortie, la bonne{' (dunon)' if dunon else ''}", (sl, sx))

TETE = """enumeration Outil { pinceau, gomme }
enumeration Salle { forge }
fonction f(t: Outil[]) { retour longueur(t); }
fonction g(): Outil[] { retour [Outil.gomme]; }
structure B { outils: Outil[] }
fonction principal() { soit os = [Outil.gomme]; """
REFUS = {
    "ajouter(os, 3);": "ajouter(…) attend un Outil (Outil.… ou Outil.inconnu), pas un entier",
    "ajouter(os, Salle.forge);": "ajouter(…) attend un Outil (Outil.… ou Outil.inconnu), pas une valeur de Salle",
    "os[0] = 2;": "une case attend un Outil (Outil.… ou Outil.inconnu), pas un entier",
    "soit x: Outil[] = [Outil.gomme, 0];": "dans « x », une case attend un Outil (Outil.… ou Outil.inconnu), pas un entier",
    "soit x: Outil[] = [Salle.forge];": "dans « x », une case attend un Outil (Outil.… ou Outil.inconnu), pas une valeur de Salle",
    "soit x: Outil[] = 3;": "« x » attend un Outil[] (un tableau de Outil), pas un entier",
    "soit x: Outil = os;": "« x » attend un Outil (Outil.… ou Outil.inconnu), pas un Outil[]",
    "soit x: Salle = os[0];": "« x » attend un Salle (Salle.… ou Salle.inconnu), pas une valeur de Outil",
    "afficher(f(os[0]));": "l'argument 1 de f attend un Outil[] (un tableau de Outil), pas un Outil",
    "soit x: Salle[] = g();": "« x » attend un Salle[] (un tableau de Salle), pas un Outil[]",
    "soit b = B { outils: [Salle.forge] };": "dans le champ « outils », une case attend un Outil",
    "selon os { gomme { } autre { } }": "un « selon » ne porte pas sur un tableau (Outil[])",
    "pour o dans os { soit s: Salle = o; }": "« s » attend un Salle (Salle.… ou Salle.inconnu), pas une valeur de Outil",
}
for corps, dit in REFUS.items():
    src = TETE + corps + " }\n"
    open(os.path.join(T, "r.vtx"), "w", encoding="utf-8").write(src)
    c, s = jouer(V, "compiler", "r.vtx", "r.mots")
    mp, e = mots_python(src)
    dire(c != 0 and mp is None and dit in s and dit in e and "ligne 6" in s and "ligne 6" in e, f"refusé de même : {corps}", (s[-300:], e))

print("les tableaux d'énumération : " + ("tout est conforme" if not echecs else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
