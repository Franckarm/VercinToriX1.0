#!/usr/bin/env python3
"""0.960 : le dictionnaire (druide/dictionnaire.vtx). Le français est la langue de vtx ; le Druide dit un programme en anglais ou en norvégien quand on le lui
demande, sur une feuille à part, et le remet en français.
1. la table : trois mots par ligne, aucun deux fois dans une même langue ; docs/vtx-dictionnaire.md la montre telle qu'elle est.
2. un programme qui a de tout (remarques, textes, trous de f"…", noms qui sont des mots de l'autre langue, majuscules, tournures) : ce qu'il devient, mot pour mot.
3. chaque programme du dépôt, aller et retour, par l'anglais, par le norvégien, de l'un à l'autre.
4. « vtx traduire » : à côté, l'original intact ; une feuille traduite ne se lance pas, et vtx dit pourquoi ; remise en français, elle rend la même chose.
« --refaire » : réécrire ce qui est attendu (et la table du document) ; le lire avant de le garder."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
D = os.path.join(ici, "dictionnaire")
T = tempfile.mkdtemp(prefix="dictionnaire-")
ENV = dict(os.environ, VTX_DRUIDE="non", VTX_UTILISATEUR=os.path.join(T, "u"))
REFAIRE = "--refaire" in sys.argv
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, ou=T):
    r = subprocess.run([V, *a], capture_output=True, cwd=ou, env=ENV, timeout=900)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")


def lire(f):
    return open(f, encoding="utf-8", newline="").read().replace("\r\n", "\n")


# 1. la table
src = lire(os.path.join(racine, "druide", "dictionnaire.vtx"))
table = re.findall(r'"((?:[^"\\]|\\.)*)"', src[src.index("rend ["):src.index("\n    ]\n")])
mots = [m.split("|") for m in table if not m.startswith("#")]
dire(len(mots) > 300 and all(len(m) == 3 and all(m) for m in mots), f"{len(mots)} mots, chacun dans les trois langues")
for k, nom in enumerate(("français", "anglais", "norvégien")):
    c = [m[k] for m in mots]
    dire(len(set(c)) == len(c), f"en {nom}, aucun mot deux fois", [x for x in c if c.count(x) > 1])
doc = os.path.join(racine, "docs", "vtx-dictionnaire.md")
lignes = []
for m in table:
    if m.startswith("#"):
        lignes += ["", "## " + m[2:3].upper() + m[3:], "", "| français | English | norsk |", "|---|---|---|"]
    else:
        lignes.append("| " + " | ".join("`" + x + "`" for x in m.split("|")) + " |")
corps = "\n".join(lignes) + "\n"
if REFAIRE:
    t = lire(doc) if os.path.exists(doc) else "<!-- la table -->\n"
    open(doc, "w", encoding="utf-8", newline="").write(t[:t.index("<!-- la table -->")] + "<!-- la table -->\n" + corps)
dire(lire(doc).split("<!-- la table -->\n")[1] == corps, "docs/vtx-dictionnaire.md montre la même table")

# 2. et 4. un programme qui a de tout
shutil.copy(os.path.join(D, "tout.vtx"), T)
source = lire(os.path.join(T, "tout.vtx"))
_, attendu = jouer("tout.vtx")
for langue, suffixe in (("anglais", "english"), ("norvégien", "norsk")):
    code, dit = jouer("traduire", "tout.vtx", langue)
    f = os.path.join(T, f"tout.{suffixe}.vtx")
    g = os.path.join(D, f"tout.{suffixe}.txt")
    if REFAIRE:
        open(g, "w", encoding="utf-8", newline="").write(lire(f))
    dire(code == 0 and lire(f) == lire(g), f"en {langue}, mot pour mot", dit + lire(f))
    dire(lire(os.path.join(T, "tout.vtx")) == source, "l'original n'a pas changé")
    code, dit = jouer(f"tout.{suffixe}.vtx")
    dire(code != 0 and "vtx traduire" in dit and langue in dit, f"la feuille en {langue} ne se lance pas : c'est dit, avec ce qu'il faut faire", dit)
    code, dit = jouer("traduire", f"tout.{suffixe}.vtx")
    r = os.path.join(T, "tout.francais.vtx")
    dire(code == 0 and lire(r) == source, "remise en français : la même", dit)
    dire(jouer("tout.francais.vtx")[1] == attendu, "et elle rend la même chose")
    os.remove(r)
code, dit = jouer("traduire", "tout.vtx", "gaulois")
dire(code != 0 and "en quelle langue" in dit, "une langue qu'il ne connaît pas : il demande laquelle", dit)
code, dit = jouer("dictionnaire", "afficher")
dire("show" in dit and "vis" in dit, "« vtx dictionnaire afficher »", dit)

# 3. tout le dépôt
l = []
for d, x, fs in os.walk(racine):
    x[:] = [k for k in x if k not in (".git", "target", "__pycache__")]
    l += [os.path.join(d, f).replace("\\", "/") for f in fs if f.endswith(".vtx") and f not in ("vtx.vtx", "vtxc.vtx", "vtxc64.vtx", "vtxc128.vtx", "runtime_x64.vtx")]
open(os.path.join(T, "liste.txt"), "w", encoding="utf-8").write("\n".join(sorted(l)))
code, dit = jouer(os.path.join(D, "allers.vtx"), os.path.join(T, "liste.txt"))
dire(dit.strip().endswith("programmes, 0 mauvais") and len(l) > 300, f"{len(l)} programmes : à l'aller et au retour, les mêmes", dit[-900:])

shutil.rmtree(T, ignore_errors=True)
print("Tout est conforme." if echecs == 0 else f"{echecs} écarts")
sys.exit(echecs != 0)
