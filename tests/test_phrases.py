#!/usr/bin/env python3
"""0.944 : la grammaire de vtx (docs/vtx-langage.md, section 35) : dire, changer, transformer, demander ; la fin de la ligne finit la phrase ;
les majuscules et les accents ne comptent pas ; vtx corriger.
1. Chaque programme de tests/phrases : les deux compilateurs, les mêmes mots ; la sortie attendue (NOM.txt). « refus_ » : les deux messages.
2. exemples128/phrases : dix programmes d'avant réécrits à la main : la même sortie que l'original.
3. les programmes d'avant, réécrits par tests/moderne.py : exactement les mêmes mots ; avec des majuscules au hasard : les mêmes mots, ou
   un refus qui nomme les deux mots possibles, jamais un autre programme.
4. le mot voulu, retrouvé dans des fautes de frappe tirées au hasard ; vtx corriger, défait, et ce qu'il retient.
5. des programmes abîmés au hasard, corrigés : la même sortie qu'avant ; un programme qui compile n'est pas touché.
6. d'autres, abîmés n'importe où, leurs marges aussi : les deux compilateurs disent la même chose.
« --refaire » : réécrire les sorties attendues ; les lire avant de les garder."""
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, ici]
import vtx128  # noqa: E402
from moderne import convertir, en_retrait  # noqa: E402
from outil import outil  # noqa: E402

vtx128.COMPAT_64 = False
V = outil()
D = os.path.join(ici, "phrases")
T = tempfile.mkdtemp(prefix="phrases-")
E = os.path.join(T, "e")
shutil.copytree(D, E)
ENV = dict(os.environ, VTX_DRUIDE="non", PYTHONUTF8="1", VTX_UTILISATEUR=os.path.join(T, "u"))
REFAIRE = "--refaire" in sys.argv
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, env=ENV, ou=T):
    r = subprocess.run(a, capture_output=True, cwd=ou, env=env, timeout=600, stdin=subprocess.DEVNULL)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")


def mots(p):
    m = os.path.join(T, "x.mots")
    if os.path.exists(m):
        os.remove(m)
    code, dit = jouer(V, "compiler", p, m)
    return ([int(x) for x in open(m).read().split(";")[0].split(",") if x] if code == 0 and os.path.exists(m) else None), dit


def refus(t):
    i = t.find("ligne ")
    return t[i:].split("\n")[0].strip() if i >= 0 else t.strip()[:200]


# 1. les programmes de tests/phrases
for n in sorted(f[:-4] for f in os.listdir(D) if f.endswith(".vtx")):
    p, attendu = os.path.join(E, n + ".vtx"), os.path.join(D, n + ".txt")
    try:
        py, dit = vtx128.assembler(vtx128.compiler(open(p, encoding="utf-8").read(), dossier=E), True)[0], ""
    except vtx128.VtxError as e:
        py, dit = None, str(e)
    vt, sortie = mots(p)
    if n.startswith("refus_"):
        propose = re.search(r"vouliez-vous dire « (.*) »", sortie)
        dits = [refus(dit), refus(sortie), propose.group(1) if propose else ""]
        if REFAIRE:
            open(attendu, "w", encoding="utf-8", newline="").write("\n".join(dits) + "\n")
        a = open(attendu, encoding="utf-8").read().split("\n")
        dire(py is None and vt is None and dits == a[:3], f"{n} : le même refus", f"attendu {a[:3]}\n      {dits}")
        continue
    dire(py is not None and py == vt, f"{n} : les mêmes mots", dit or sortie)
    _, natif = jouer(V, p)
    if REFAIRE:
        open(attendu, "w", encoding="utf-8", newline="").write(natif)
    dire(natif == open(attendu, encoding="utf-8").read(), f"{n} : la sortie attendue", natif)

# 2. les dix programmes réécrits à la main ; et ceux qui n'ont pas d'original : ce qu'ils disent (0.960 : vtx128.py et la machine Rust ne les lisent pas)
SANS_ORIGINAL = {"deviner.vtx": "c'était", "carnet_de_notes.vtx": "moyenne 13.5", "formes.vtx": "rectangle(2.0, 3.5) a une aire de 7.0",
                 "broches.vtx": "plus de clavier", "ensemble.vtx": "la digue lâche, 3 coudées de trop"}
X = os.path.join(T, "x")
shutil.copytree(os.path.join(racine, "exemples128"), os.path.join(X, "exemples128"),
                ignore=lambda d, fs: [f for f in fs if "." not in f and f != "phrases"])
shutil.copytree(os.path.join(racine, "bibliotheque"), os.path.join(X, "bibliotheque"))
for f in sorted(os.listdir(os.path.join(X, "exemples128", "phrases"))):
    if not f.endswith(".vtx"):
        continue
    neuf, vieux = os.path.join(X, "exemples128", "phrases", f), os.path.join(X, "exemples128", f)
    code, a = jouer(V, neuf)
    if os.path.exists(vieux):
        code2, b = jouer(V, vieux)
        dire(code == 0 and a == b, f"exemples128/phrases/{f} : la même sortie que l'original", a)
    else:
        dire(code == 0 and SANS_ORIGINAL.get(f, "danger est variable") in a, f"exemples128/phrases/{f}", a)

# 3. les programmes d'avant, réécrits par la machine
shutil.copytree(os.path.join(ici, "ecriture"), os.path.join(T, "v", "tests", "ecriture"))
for casse in (False, True):              # (« neuf » : sans accolades aussi)
    N = os.path.join(T, "casse" if casse else "neuf")
    for d in ("exemples128", "bibliotheque", "tests/ecriture"):
        os.makedirs(os.path.join(N, d))
        for f in os.listdir(os.path.join(racine, d)):
            if f.endswith((".vtx", ".cub")):
                q = os.path.join(N, d, f)
                shutil.copy(os.path.join(racine, d, f), q)
                if f.endswith(".vtx") and d != "bibliotheque":
                    s = en_retrait(convertir(open(q, encoding="utf-8").read(), casse, 7))
                    open(q, "w", encoding="utf-8", newline="").write(s)
    n, memes, montres, refuses, autres = 0, 0, 0, 0, []
    for d in ("exemples128", "tests/ecriture"):
        for f in sorted(os.listdir(os.path.join(N, d))):
            if not f.endswith(".vtx") or f.startswith("refus"):
                continue
            a, _ = mots(os.path.join(racine, d, f))
            if a is None:
                continue
            b, dit = mots(os.path.join(N, d, f))
            n += 1
            if a == b:
                memes += 1
            elif casse and b is None:
                refuses += 1
            else:
                # (un nom de type, de champ, de fonction se montre comme il est écrit : ses majuscules changent un texte, pas le programme)
                if casse and b is not None:
                    c = [jouer(V, os.path.join(x, d, f), ou=os.path.join(x, d)) for x in (X if d == "exemples128" else os.path.join(T, "v"), N)]
                    if c[0][0] == c[1][0] and re.sub(r"\d+ ms", "", c[0][1]).lower() == re.sub(r"\d+ ms", "", c[1][1]).lower():
                        montres += 1
                        continue
                autres.append(f + (" : " + refus(dit) if b is None else ""))
    if casse:
        dire(not autres and refuses <= n // 10, f"{n} programmes réécrits, des majuscules au hasard : {memes} aux mêmes mots, {montres} "
             f"où seul un nom montré change, {refuses} refusés", autres)
    else:
        dire(not autres, f"{n} programmes d'avant réécrits dans la grammaire neuve, leurs blocs en retrait : exactement les mêmes mots", autres)

# 4. les mots mal écrits
R = random.Random(944)
VOIS = {"a": "zq", "e": "zr", "i": "uo", "o": "ip", "r": "et", "s": "qd", "n": "b", "t": "ry", "u": "yi", "l": "km", "c": "xv", "d": "sf", "p": "o", "m": "l"}
voulus = "distance panier guetteur montant village potion habitant courage remparts chaudron".split()
bons = 0
for m in voulus * 3:
    i, k = R.randrange(1, len(m)), R.randrange(4)
    t = m[:i] + m[i + 1:] if k == 0 else m[:i] + m[i] + m[i:] if k == 1 else m[:i - 1] + m[i] + m[i - 1] + m[i + 1:] if k == 2 \
        else m[:i] + VOIS.get(m[i], m[i] + "x")[0] + m[i + 1:]
    if t == m:
        t = m + "e"
    p = os.path.join(T, "f.vtx")
    autres = "\n".join(f"{x} est {j}" for j, x in enumerate(voulus))
    open(p, "w", encoding="utf-8").write(f"{autres}\nafficher {t} + 1\n")
    _, dit = mots(p)
    bons += f"vouliez-vous dire « {m} »" in dit
dire(bons >= 28, f"le mot voulu, retrouvé : {bons} fautes de frappe sur 30")

M = os.path.join(T, "maison")
os.makedirs(os.path.join(M, ".vercintorix", "nemeton"))
AVEC = dict(ENV, HOME=M, USERPROFILE=M)
del AVEC["VTX_DRUIDE"]
p = os.path.join(T, "guet.vtx")
faux = open(os.path.join(D, "a_corriger.lst"), encoding="utf-8").read()
for fin in ("\n", "\r\n"):
    open(p, "w", encoding="utf-8", newline="").write(faux.replace("\n", fin))
    _, dit = jouer(V, "guet.vtx", env=AVEC)
    dire("vtx corriger guet.vtx" in dit, "un programme mal écrit : refusé, et le verbe qui le corrige est dit", dit)
    code, dit = jouer(V, "corriger", "guet.vtx", env=AVEC)
    dire(code == 0 and "8 mots corrigés" in dit, "vtx corriger : huit mots", dit)
    t = open(p, encoding="utf-8", newline="").read()
    dire(t.count(fin) == t.count("\n") and open(p + ".avant", encoding="utf-8", newline="").read() == faux.replace("\n", fin),
         "les fins de ligne gardées, l'original à côté")
    code, dit = jouer(V, "guet.vtx", env=AVEC)
    dire(code == 0 and dit == "Salut Ana\nSalut Bel\nle conseil\n", "corrigé, il tourne", dit)
    jouer(V, "corriger", "guet.vtx", "--annuler", env=AVEC)
    dire(open(p, encoding="utf-8", newline="").read() == faux.replace("\n", fin), "--annuler : comme avant")
code, dit = jouer(V, "corriger", "guet.vtx", "--sauf", "danger", env=AVEC)
dire(code != 0 and "7 mots corrigés" in dit and "« danger »" in dit.split("il reste")[1], "--sauf danger : pas celui-là", dit)
code, dit = jouer(V, "corriger", "guet.vtx", env=AVEC)
dire(code != 0 and "corrigé" not in dit, "il s'en souvient", dit)

# 5. vtx corriger, de bout en bout : une à trois fautes au hasard dans les dix programmes ; corrigés, ils disent ce qu'ils disaient
JETON = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|#[0-9A-Fa-f_]+|[dDnN][\'’]\w+|[^\W\d]\w*|.', re.S)
L = [os.path.join(X, "exemples128", "phrases", f) for f in sorted(os.listdir(os.path.join(X, "exemples128", "phrases"))) if f.endswith(".vtx")]
juste = {q: jouer(V, q) for q in L}
q = os.path.join(T, "faute.vtx")
bons, tours, manques = 0, 0, []
while tours < 40:
    prog = R.choice(L)
    t = JETON.findall(open(prog, encoding="utf-8").read())
    places = [i for i, x in enumerate(t) if re.match(r"[^\W\d]\w{3,}$", x)]
    fautes = []
    for i in R.sample(places, R.choice((1, 1, 2, 3))):
        m, k, g = t[i], R.randrange(1, len(t[i])), R.randrange(4)
        t[i] = m[:k] + m[k + 1:] if g == 0 else m[:k] + m[k] + m[k:] if g == 1 else m[:k - 1] + m[k] + m[k - 1] + m[k + 1:] if g == 2 \
            else m[:k] + VOIS.get(m[k], m[k] + "x")[0] + m[k + 1:]
        fautes.append((m, t[i]))
    open(q, "w", encoding="utf-8", newline="").write("".join(t))
    code, dit = jouer(V, q)
    if code == 0:
        continue                                 # (la faute ne se voit pas : un nom changé partout, un texte)
    tours += 1
    jouer(V, "corriger", q)
    if jouer(V, q) == juste[prog]:
        bons += 1
    else:
        manques.append((os.path.basename(prog), fautes))
dire(bons >= 35, f"vtx corriger : {bons} programmes abîmés sur {tours} disent de nouveau ce qu'ils disaient", manques)
n = 0
for prog in L:
    avant = open(prog, "rb").read()
    code, dit = jouer(V, "corriger", prog)
    n += code == 0 and "rien à corriger" in dit and open(prog, "rb").read() == avant and not os.path.exists(prog + ".avant")
dire(n == len(L), f"un programme qui compile n'est pas touché ({n} sur {len(L)})")

# 6. des programmes abîmés au hasard (un mot, un signe, une marge) : les deux compilateurs disent la même chose, et finissent toujours
MORCEAU = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|#[0-9A-Fa-f_]+|[^\W\d]\w*|\d+|->|\.\.=?|[=<>!]=|\s+|.', re.S)
SIGNES = ["{", "}", "(", ")", "->", "?", ":", ",", ";", "est", "devient", "rend", "\n", "si", "sinon", "pour", "alors", "de", "à", "fois", '"']
MARGES = ["", " ", "  ", "    ", "     ", "        ", "\t", "\t\t"]
sources = [f for f in L if os.path.basename(f) not in SANS_ORIGINAL] + [os.path.join(E, f) for f in ("en_retrait.vtx", "tournures.vtx")]
q = os.path.join(E, "abime.vtx")
ecarts = []
for z in range(60):
    j = MORCEAU.findall(open(R.choice(sources), encoding="utf-8").read())
    for _ in range(R.choice((1, 1, 2))):
        i, g = R.randrange(len(j)), R.randrange(5)
        bouts = [a for a, x in enumerate(j) if "\n" in x and not x.startswith("\"")]
        if g == 0:
            j[R.choice(bouts)] = "\n" + R.choice(MARGES)
        elif g == 1:
            j[i] = ""
        elif g == 2:
            j.insert(i, R.choice(SIGNES))
        elif g == 3:
            j[i], j[i - 1] = j[i - 1], j[i]
        else:
            j[i] = j[R.randrange(len(j))]
    open(q, "w", encoding="utf-8", newline="").write("".join(j))
    try:
        py, dit = vtx128.assembler(vtx128.compiler("".join(j), dossier=E), True)[0], ""
    except vtx128.VtxError as e:
        py, dit = None, str(e)
    vt, sortie = mots(q)
    if py != vt or py is None and "erreur" not in sortie:
        ecarts.append((z, refus(dit), refus(sortie)))
dire(not ecarts, "60 programmes abîmés au hasard : le même verdict des deux compilateurs", ecarts)
print("Tout est conforme." if echecs == 0 else f"{echecs} écart(s).")
sys.exit(echecs != 0)
