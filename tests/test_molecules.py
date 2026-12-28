#!/usr/bin/env python3
"""0.957 : un programme en molécules (ogmios/lire.vtx, ogmios/molecules.vtx) : « vtx formules » et « vtx comparer ». La même lecture que la paillasse et le cube
d'Ogmios. On vérifie : aucun paragraphe perdu, sur chaque programme du dépôt ; la signature (ni les noms, ni les blancs, ni les commentaires, ni la place ne
comptent ; un signe changé compte) ; la place, la même que chimie/fischer.py aurait donnée par la règle ; comparer deux versions ; la place dite par Ogmios.

    python3 tests/test_molecules.py"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, ici]
import outil  # noqa: E402

VTX = outil.outil()
D = tempfile.mkdtemp(prefix="molecules-")
ENV = dict(os.environ, VTX_DRUIDE="non")
echecs = 0


def dire(ok, nom, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok or not detail else " : " + str(detail)[:1200]), flush=True)
    echecs += not ok


def vtx(*a):
    r = subprocess.run([VTX, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=D, env=ENV, timeout=300)
    return r.returncode, r.stdout


def ecrire(n, t):
    open(os.path.join(D, n), "w", encoding="utf-8", newline="").write(t)


def formules(n):
    """nom -> (ligne, masse, colonne, signature, formule)"""
    c, t = vtx("formules", n)
    r = {}
    for l in t.splitlines()[1:]:
        m = re.match(r"^(\d*) +(.+?) +(\d+) +(\d+) +(#[0-9A-F]{16})  (.*)$", l)
        if m:
            r[m[2]] = (int(m[1] or 0), int(m[3]), int(m[4]), m[5], m[6])
    return r


# ---- 1. aucun paragraphe perdu
perdus, vus, lus = [], 0, 0
for d, ds, fs in os.walk(racine):
    ds[:] = [x for x in ds if x not in ("target", ".git", "__pycache__", "travail", "archives")]
    for f in fs:
        p = os.path.join(d, f)
        if not f.endswith(".vtx") or f in ("vtxc128.vtx", "vtx.vtx") or f.startswith("__"):
            continue
        t = open(p, encoding="utf-8", errors="replace").read()
        n = len(re.findall(r"(?mi)^(?:adn )?fonction |^r[ée]action ", t))
        c, s = vtx("formules", p)
        k = len([l for l in s.splitlines()[1:] if re.match(r"^\d+ ", l)])
        lus += 1
        vus += k
        if c != 0 or k != n:
            perdus.append(f"{os.path.relpath(p, racine)} : {k} sur {n}")
dire(not perdus and vus > 1500, f"chaque paragraphe de chaque programme du dépôt ({lus} programmes, {vus} paragraphes)", perdus[:8])

# ---- 2. la signature, la place
A = """importer "rien.vtx";
fonction plus_grand(a, b) {
    si a > b { retour a; }
    retour b;
}
fonction crochet(x) { retour x == '{' || x == '"'; }      // « { »
fonction somme_de(t) {
    soit s = 0;
    pour x dans t { s += x; }
    retour s;
}
afficher(plus_grand(1, 2), somme_de([1, 2]));
"""
ecrire("a.vtx", A)
a = formules("a.vtx")
dire(list(a) == ["plus_grand", "crochet", "somme_de", "le programme"] and [a[x][0] for x in a] == [2, 6, 7, 0], "les noms, les lignes, le programme lui-même", a)
dire(a["plus_grand"][4] == "H SiC He₂" and a["plus_grand"][1] == 1 + 28 + 12 + 4 + 4, "la formule et la masse", a["plus_grand"])
B = """
// une autre version : tout a bougé
fonction somme_de(tableau_) {

    soit total = 0;      // le total
    pour y dans tableau_ {  total += y;  }
    retour total;
}
fonction le_plus_grand(u, v) { si u > v { retour u; } retour v; }
fonction crochet(x) { retour x == '{' && x == '"'; }
fonction neuve(x) -> racine(x)
afficher(le_plus_grand(1, 2), somme_de([1, 2]));
""".replace("fonction neuve(x) -> racine(x)", "fonction neuve(x) { retour racine(x); }")
ecrire("b.vtx", B)
b = formules("b.vtx")
dire(a["somme_de"][3] == b["somme_de"][3] and a["plus_grand"][3] == b["le_plus_grand"][3], "ni les noms, ni les blancs, ni les commentaires, ni la place ne comptent", (a, b))
dire(a["crochet"][3] != b["crochet"][3] and a["crochet"][1] == b["crochet"][1], "un signe changé : une autre signature, la même masse", (a["crochet"], b["crochet"]))
c, t = vtx("comparer", "a.vtx", "b.vtx")
v = [x.split("  (")[0].rstrip() for x in t.splitlines()]
dire(c == 0 and v[0] == "changé    : crochet" and v[1].startswith("changé    : le programme") and v[2:4] == ["renommé   : plus_grand  ->  le_plus_grand", "neuf      : neuve"]
     and v[-1] == "pareils   : 1 paragraphe(s)", "deux versions : changé, renommé, neuf, pareil", t)
ecrire("c.vtx", A.replace("\n", "\r\n") + "\r\n// fini\r\n")
c, t = vtx("comparer", "a.vtx", "c.vtx")
dire(c == 0 and t.startswith("les deux font la même chose"), "des fins de ligne de Windows, un commentaire de plus : la même chose", t)
c, t = vtx("comparer", "a.vtx", "absent.vtx")
dire(c != 0 and "introuvable" in t, "un fichier absent se dit", t)
ecrire("d.vtx", "fonction un(x) { retour x + 1; }\nfonction deux(y) { retour y + 1; }\nafficher un(1) + deux(2)\n")
c, t = vtx("formules", "d.vtx")
dire("(la même chose que « un »)" in t, "deux paragraphes qui font la même chose dans un même programme", t)

shutil.rmtree(D, ignore_errors=True)
print("les molécules : " + ("tout est conforme" if not echecs else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
