#!/usr/bin/env python3
"""0.941 : une référence nulle s'arrête et dit sa ligne (docs/vtx-langage.md, section 29) : lire ou écrire un champ de nul, la
longueur d'un texte jamais posé. Avant, Lugus y lisait le code du programme (un nombre faux, en silence), et le code machine zéro.
La machine Rust, sa traduction, la machine Python, la machine écrite en vtx, le code machine, la forge : la même erreur. Un texte nul se
montre (« nul »), se compare (il n'est égal qu'à nul)."""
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
T = tempfile.mkdtemp(prefix="nul-")
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
DIT = "une référence nulle : nul n'a ni champ, ni case, ni longueur"
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, env=ENV):
    r = subprocess.run(a, capture_output=True, cwd=T, env=env, timeout=600)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def ecrire(nom, t):
    open(os.path.join(T, nom), "w", encoding="utf-8").write(t)


TETE = "structure P { nom: texte, age: entier, amis: texte[], suite: P }\n"
# 1. ce qui s'arrête : (la fin du programme, ce qu'il avait écrit, la ligne)
FAUTES = {
    "lire un champ": ('    afficher("avant");\n    afficher(p.suite.age);\n', "avant\n", 5),
    "écrire un champ": ('    soit q = p.suite;\n    afficher("avant");\n    q.age = 7;\n    afficher(q.age);\n', "avant\n", 6),
    "le premier champ": ('    soit q = p.suite;\n    si q.nom == nul { afficher("lu"); }\n', "", 5),
    "la longueur d'un texte": ('    afficher("avant", p.nom);\n    afficher(longueur(p.nom));\n', "avant nul\n", 5),
    "un caractère d'un texte": ('    afficher(car(p.nom, 0));\n', "", 4),
    "ajouter à un texte": ('    soit t = p.nom + "a";\n    afficher(t);\n', "", 4),
}
for nom, (corps, avant, ligne) in FAUTES.items():
    for dunon in ("", "dunon;\n"):
        t = f"{nom}{' (dunon)' if dunon else ''}"
        n = ligne + (1 if dunon else 0)
        ecrire("p.vtx", dunon + TETE + "fonction principal() {\n    soit p = P { age: 3 };\n" + corps + "}\n")
        c, s = jouer(V, "p.vtx")
        dire(c == 1 and s == f"{avant}erreur : {DIT}\n  ligne {n}\n", f"{t} : le code machine s'arrête et dit la ligne {n}", (c, s))
        c, s = jouer(L, "p.vtx")
        dire(c == 1 and s.startswith(avant) and DIT in s, f"{t} : la machine Rust aussi", (c, s))

ecrire("p.vtx", TETE + "fonction principal() {\n    soit p = P { age: 3 };\n" + FAUTES["lire un champ"][0] + "}\n")
# la machine Python, la machine écrite en vtx, la forge en Rust
r = subprocess.run([sys.executable, os.path.join(racine, "vtx128.py"), "run", os.path.join(T, "p.vtx")], capture_output=True, text=True,
                   encoding="utf-8", env=ENV)
dire(DIT in r.stdout + r.stderr, "la machine Python : la même erreur", (r.stdout + r.stderr)[-300:])
jouer(V, "compiler", "p.vtx", "p.mots")
c, s = jouer(V, "ranger", "p.vtx", "p.adn")
c, s = jouer(V, "hex", "p.adn", "p.hex")
c, s = jouer(V, "p.hex")
dire("avant" in s and DIT in s, "la machine écrite en vtx (un hex, sans texte) : la même erreur", (c, s[-400:]))
c, s = jouer(L, "forger", "p.vtx", "-o", "p_forge")
if os.path.exists(os.path.join(T, "p_forge")):
    c, s = jouer(os.path.join(T, "p_forge"))
    dire(c == 1 and "avant" in s and DIT in s, "la forge en Rust : la même erreur", (c, s))

# 2. ce qui ne s'arrête pas : un texte nul se montre et se compare ; un programme tout petit lit ses textes
BONS = {
    "nul se montre, nul se compare": (TETE + """fonction principal() {
    soit p = P { age: 3 };
    afficher(p.nom);
    afficher("nom :", p.nom, "age :", p.age);
    afficher(p, p.suite);
    si p.nom == "Paul" { afficher("Paul"); } sinon { afficher("pas Paul"); }
    si p.nom == nul { afficher("sans nom"); }
    si p.nom != "" { afficher("pas vide non plus"); }
    p.amis = ["a", p.nom, "b"];
    afficher("amis : " + p.amis);
    p.nom = "Zoé";
    si p.nom == "Zoé" { afficher(p.nom + " !"); }
}
""", 'nul\nnom : nul age : 3\nP { nom: nul, age: 3, amis: nul, suite: nul } nul\npas Paul\nsans nom\npas vide non plus\n'
     'amis : ["a", nul, "b"]\nZoé !\n'),
    "un programme tout petit": ('fonction principal() { ecrire_car(1, car("abc", 1)); ecrire_car(1, 48 + longueur("abc")); ecrire_car(1, 10); }\n', "b3\n"),
}
for nom, (src, attendu) in BONS.items():
    ecrire("b.vtx", src)
    m = os.path.join(T, "b.mots")
    if os.path.exists(m):
        os.remove(m)
    jouer(V, "compiler", "b.vtx", "b.mots")
    mv = [int(x) for x in open(m).read().split(";")[0].split(",") if x] if os.path.exists(m) else None
    mp = vtx128.assembler(vtx128.compiler(src, dossier=T), True)[0]
    dire(mv == mp, f"{nom} : les mêmes mots par les deux compilateurs", (mv and len(mv), len(mp)))
    sorties = [jouer(L, "b.vtx")[1], jouer(V, "b.vtx")[1]]
    dire(all(s == attendu for s in sorties), f"{nom} : la même sortie, la bonne", sorties)

print("les références nulles : " + ("tout est conforme" if not echecs else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
