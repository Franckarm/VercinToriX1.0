#!/usr/bin/env python3
"""0.941 : l'ordre des déclarations ne compte pas (docs/vtx-langage.md, section 28) : une constante, une structure, une
énumération, un tableau se nomment avant d'être écrits, dans une fonction comme dans une autre déclaration ; une constante qui se
définit par elle-même, une structure ou une constante écrites deux fois sont refusées. Les deux compilateurs : les mêmes mots, les
mêmes refus ; la machine Rust et le code machine : la même sortie."""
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
T = tempfile.mkdtemp(prefix="ordre-")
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


open(os.path.join(T, "reglages.vtx"), "w", encoding="utf-8").write("""fonction taille(): entier { retour LARGE * HAUT; }
constante HAUT = LARGE + 2;
constante LARGE = 6;
structure Cadre { coin: Coin, nom: texte }
structure Coin { x: entier, y: entier }
""")
BONS = {
    "tout est nommé avant d'être écrit": ("""fonction principal() {
    afficher(couleurs, PREMIER, Mode.dur, Mode.mou, TABLES[1][0]);
    soit s = Salle { nom: "a", mode: Mode.mou, notes: [1.5] };
    s.voisine = Salle { nom: "b", voisine: s };
    s.coins = [Coin { x: 2.5 }];
    afficher(s.voisine.nom, s.voisine.voisine.mode, s.mode, s.notes, s.coins);
    cases[2] = 7;
    afficher(cases[2] + cases[LARGE - 1], suivant(Mode.dur), double(4));
}
fonction suivant(m: Mode): Mode { si m == Mode.dur { retour Mode.mou; } retour Mode.dur; }
constante PREMIER = Mode.mou;
enumeration Mode { dur = DEPART, mou }
constante DEPART = 7;
constante TABLES = [LIGNE, [5, 6]];
constante LIGNE = [DEPART, 2];
structure Salle { nom: texte, mode: Mode, notes: flottant[], voisine: Salle, coins: Coin[] }
structure Coin { x: flottant }
tableau cases[LARGE * 2] @1[BASE];
constante LARGE = 4;
constante BASE = 100;
constante couleurs = ["rouge", "bleu"];
reaction double(x) -> y { = x * 2 -> y }
""", '["rouge", "bleu"] mou dur mou 5\nb mou mou [1.5] [Coin { x: 2.5 }]\n7 mou 8\n'),
    "« dunon; » avant les constantes, où qu'elles soient": ("""constante GROS = 1 << 63;
dunon;
fonction principal() { afficher(GROS * 2 + DEMI, moitie(3)); }
constante DEMI = 1;
fonction moitie(k) { retour (1 << 62) + k; }
""", "1 4611686018427387907\n"),
    "un module écrit dans le désordre": ("""importer "reglages.vtx" comme r;
fonction principal() {
    afficher(r.taille(), r.HAUT, SOMME);
    soit c = r.Cadre { coin: r.Coin { x: 1, y: r.LARGE }, nom: "c" };
    afficher(c.coin.y, c);
}
constante SOMME = r.HAUT + 1;
""", None),
    "une constante d'énumération garde son type": ("""fonction principal() {
    soit o = DEPART;
    o = Outil.gomme;
    afficher(DEPART, o, suivre(DEPART));
}
fonction suivre(o: Outil): Outil { retour o; }
constante DEPART = Outil.pinceau;
enumeration Outil { pinceau, gomme }
""", "pinceau gomme pinceau\n"),
    "une constante du langage se remplace, une valeur se répète": ("""constante DISQUE = 24;
constante N = 3;
constante N = 3;
fonction principal() { afficher(DISQUE, N); }
""", "24 3\n"),
}
for nom, (src, attendu) in BONS.items():
    for dunon in (("", "dunon;\n") if "dunon" not in src else ("",)):
        t = f"{nom}{' (dunon)' if dunon else ''}"
        p = os.path.join(T, "p.vtx")
        open(p, "w", encoding="utf-8").write(dunon + src)
        m = os.path.join(T, "p.mots")
        if os.path.exists(m):
            os.remove(m)
        c, s = jouer(V, "compiler", "p.vtx", "p.mots")
        mv = [int(x) for x in open(m).read().split(";")[0].split(",") if x] if c == 0 and os.path.exists(m) else None
        mp, e = mots_python(dunon + src)
        dire(mv is not None and mv == mp, f"{t} : les mêmes mots par les deux compilateurs", (s[-300:], e))
        _, sl = jouer(L, "p.vtx")
        _, sx = jouer(V, "p.vtx")
        dire(sl == sx and (attendu is None or sx == attendu) and "erreur" not in sx, f"{t} : la même sortie, la bonne", (sl, sx, attendu))

REFUS = {
    "une constante qui se définit par elle-même": ("""constante A = B + 1;
constante B = C * 2;
constante C = A;
fonction principal() { afficher(A); }
""", "ligne 1", "« A » se définit par elle-même"),
    "une structure écrite deux fois": ("""structure P { x: entier }
fonction principal() { soit p = P { x: 2 }; afficher(p); }
structure P { y: entier }
""", "ligne 3", "la structure P est écrite deux fois"),
    "un champ écrit deux fois": ("""structure P { x: entier, y: entier, x: flottant }
fonction principal() { soit p = P { y: 2 }; afficher(p); }
""", "ligne 1", "le champ « x » est écrit deux fois dans la structure P"),
    "une constante écrite deux fois, avec deux valeurs": ("""constante C = 1;
fonction principal() { afficher(C); }
constante C = 2;
""", "ligne 3", "la constante « C » est écrite deux fois, avec deux valeurs"),
    "une constante tableau écrite deux fois": ("""constante D = [1];
constante D = [1];
fonction principal() { afficher(D); }
""", "ligne 2", "la constante « D » est écrite deux fois"),
}
for nom, (src, ligne, dit) in REFUS.items():
    open(os.path.join(T, "f.vtx"), "w", encoding="utf-8").write(src)
    c, s = jouer(V, "compiler", "f.vtx", "f.mots")
    m, e = mots_python(src)
    dire(c != 0 and dit in s and ligne in s and m is None and dit in e and ligne in e, f"{nom} : refusée par les deux", (s[-300:], e))

print("l'ordre des déclarations : " + ("tout est conforme" if not echecs else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
