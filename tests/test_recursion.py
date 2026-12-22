#!/usr/bin/env python3
"""0.940 : une récursion sans fin s'arrête avec un message et sa ligne, et ce que le programme avait écrit sort : le code machine
(la pile du processeur), la machine Rust et la machine écrite en vtx (la pile de Lugus). Une récursion profonde mais finie passe ;
dans les fils d'une boucle « en bandes », la pile d'un fil n'est pas prise pour celle du programme."""
import os
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
T = tempfile.mkdtemp(prefix="recursion-")
ENV = dict(os.environ, VTX_DRUIDE="non", VTX_UTILISATEUR=os.path.join(T, "u"))
echecs = 0
DIT = "erreur : trop d'appels les uns dans les autres (une récursion sans fin ?)"


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, avant=None):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600, preexec_fn=avant)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def ecrire(nom, t):
    open(os.path.join(T, nom), "w", encoding="utf-8").write(t)


ecrire("sans_fin.vtx", """fonction f(n) {
    si n == 0 - 5 { retour 0; }
    retour f(n + 1) * 2 + 1;
}
fonction principal() {
    afficher("avant");
    afficher(f(1));
}
""")
c, t = jouer(V, "sans_fin.vtx")
dire(c == 1 and t == f"avant\n{DIT}\n  ligne 3\n", "le code machine : ce qui était écrit, l'erreur, la ligne, une seule fois", (c, t))
c, t = jouer(L, "sans_fin.vtx")
dire(c == 1 and "avant\n" in t and DIT in t, "la machine Rust", (c, t[-300:]))
jouer(V, "ranger", "sans_fin.vtx")
jouer(V, "hex", "sans_fin.adn", "seuls.hex")
c, t = jouer(V, "seuls.hex")
dire(c == 1 and "avant\n" in t and DIT in t, "la machine écrite en vtx", (c, t))
ecrire("croisee.vtx", """fonction pair(n) { si n == 0 { retour 1; } retour impair(n - 1); }
fonction impair(n) { retour pair(n - 1); }
fonction appliquer(f, n) { retour f(f, n) + 1; }
fonction principal() {
    soit g = fonction(f, n) { retour appliquer(f, n + 1); };
    afficher(pair(1000));
    afficher(appliquer(g, 1));
}
""")
c, t = jouer(V, "croisee.vtx")
dire(c == 1 and t.startswith("1\n" + DIT), "deux fonctions qui se rappellent l'une l'autre ; une fonction appelée par valeur", (c, t))
ecrire("profonde.vtx", """tableau r[64] @1[0];
fonction fib(n) { si n < 2 { retour n; } retour fib(n - 1) + fib(n - 2); }
fonction profond(n) { si n == 0 { retour 0; } retour 1 + profond(n - 1); }
fonction principal() {
    pour i dans 0..64 en bandes { r[i] = fib(18 + i % 4) + profond(1000); }
    soit s = 0;
    pour i dans 0..64 { s = s + r[i]; }
    afficher(profond(50000), s);
}
""")
c, t = jouer(V, "profonde.vtx")
c2, t2 = jouer(L, "profonde.vtx")
dire(c == c2 == 0 and t == t2 == "50000 " + str(16 * sum([2584, 4181, 6765, 10946]) + 64000) + "\n",
     "50 000 appels, et des récursions dans les fils : rien n'est arrêté", (c, t, t2[-200:]))
if os.name != "nt":
    import resource
    for octets, nom in ((256 * 1024, "256 Ko"), (64 * 1024 * 1024, "64 Mo")):
        c, t = jouer(os.path.join(T, "sans_fin"), avant=lambda: resource.setrlimit(resource.RLIMIT_STACK, (octets, resource.RLIM_INFINITY)))
        dire(c == 1 and t == f"avant\n{DIT}\n  ligne 3\n", f"une pile de {nom}", (c, t))
print("la récursion : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
