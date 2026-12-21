#!/usr/bin/env python3
"""0.852 : la forge écrite en vtx (forge_vtx.py : le Rust écrit par vtxc128) contre la machine émulée : chaque programme
que vtxc128 sait forger doit rendre les mêmes sorties, le même texte et le même état final que Lugus émulé (lugus
corpus) sur ses propres mots. Ceux qu'il ne sait pas encore forger sont comptés, par raison (l'ancienne forge les garde).

    python3 forge/test_forge_vtx.py [NOMBRE_DE_PROGRAMMES_AU_HASARD] [GRAINE]"""
import collections
import os
import random
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path.insert(0, racine)
sys.path.insert(0, ici)
sys.path.insert(0, os.path.join(racine, "vtxc"))
import vtx128  # noqa: E402  (seulement pour ses programmes d'essai)
import forge128  # noqa: E402
import forge_vtx  # noqa: E402
from hasard64 import G  # noqa: E402

rustc = shutil.which("rustc")
if not rustc:
    print("rustc absent : la forge en vtx n'est pas essayée")
    sys.exit(0)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
GRAINE = int(sys.argv[2]) if len(sys.argv) > 2 else 852
EXE = forge_vtx.LUGUS
TMP = tempfile.mkdtemp(prefix="forge-vtx-test-")

PROPRES = [
    ("entier_32 (0.877)", 'fonction f(x: entier_32): entier_32 { retour x * 3S; } fonction principal() {     soit a = 4000000000S;     soit b: entier_32 = a + a;     sortie(b);     sortie(f(b));     sortie(entier(b ./ 7S));     soit c: entier_32 = 0S - 5S;     sortie(c .< 0S);     afficher(c); } ', []),
    ("entier_32, dunon (0.877)", "dunon; " + 'fonction f(x: entier_32): entier_32 { retour x * 3S; } fonction principal() {     soit a = 4000000000S;     soit b: entier_32 = a + a;     sortie(b);     sortie(f(b));     sortie(entier(b ./ 7S));     soit c: entier_32 = 0S - 5S;     sortie(c .< 0S);     afficher(c); } ', []),
    ("carrés", "fonction carre(x) { retour x * x; } fonction principal() { soit s = 0; pour i dans 0..10 "
     "{ s = s + carre(i); } si s > 100 { sortie(s); } sinon { sortie(0); } }", []),
    ("fibonacci récursif", "fonction fib(n) { si n < 2 { retour n; } retour fib(n - 1) + fib(n - 2); } "
     "fonction principal() { sortie(fib(20)); }", []),
    ("tantque, arrêter, continuer", "fonction principal() { soit i = 0; soit s = 0; tantque i < 100 { i = i + 1; "
     "si i % 3 == 0 { continuer; } si i > 50 { arrêter; } s = s + i; } sortie(s); sortie(i); }", []),
    ("décalages et masques", "fonction principal() { soit x = 1; pour k dans 0..130 { x = (x << 1) | (k & 1); } "
     "sortie(x); sortie(x >> 100); sortie(x ^ 12345); sortie(x & 255); }", []),
    ("débordement de 128 bits", "fonction principal() { soit x = 1; pour k dans 0..200 { x = x * 3 + 1; } "
     "sortie(x); sortie(x / 7); sortie(x % 1000); soit z = 0; sortie(z - 1); }", []),
    ("entrées", "fonction principal() { sortie(entrée() + entrée()); }", [20, 22]),
    ("et, ou", "fonction principal() { soit n = 0; pour i dans 0..50 { si (i > 10 && i < 20) || i == 42 "
     "{ n = n + 1; } } sortie(n); }", []),
    ("ramasse-miettes : une liste gardée, des miettes", "structure N { v, s: N } fonction faire(n): N { soit l: N = nul; "
     "pour i dans 0..n { l = N { v: i, s: l }; soit m = N { v: 7, s: nul }; } retour l; } "
     "fonction somme(l: N) { soit s = 0; tantque l != nul { s = s + l.v; l = l.s; } retour s; } "
     "fonction principal() { soit a = faire(300); sortie(ramasser() > 0); soit b = faire(200); "
     "sortie(somme(a)); sortie(somme(b)); sortie(ramasser()); sortie(somme(a) + somme(b)); }", []),
    ("textes et logiques", "fonction principal() { soit t = \"bonjour\"; afficher(longueur(t)); soit l = vrai; "
     "selon l { vrai { sortie(1); } faux { sortie(2); } inconnu { sortie(3); } variable { sortie(4); } } "
     "afficher(t); }", []),
    ("le quaternaire (Dunon)", "dunon; fonction principal() { pour i dans 0..40 { soit a = comme_logique(i % 4); "
     "soit b = comme_logique((i / 4) % 4); soit x = i * 11400714819323198485; soit y = (i + 7) * 14029467366897019727; "
     "soit r = 0; selon a { vrai { r = 1; } faux { r = 2; } inconnu { r = 3; } variable { r = 4; } } "
     "si et4(a, b) == vrai { r = r + 8; } sortie(entier(et4(a, b)) + 4 * entier(ou4(a, b)) + 16 * entier(non4(a)) "
     "+ 64 * entier(anti(b)) + 256 * entier(fusion(a, b)) + 1024 * entier(consensus(a, b)) + 4096 * r); "
     "sortie(min4(x, y) ^ max4(x, y) ^ addm4(x, y) ^ qegal(x, y) ^ gdot(x, y) ^ et4(x, y) ^ anti(y) ^ nb_bits(x)); } }", []),
    ("le quaternaire (Lugus)", "fonction principal() { pour i dans 0..40 { soit a = comme_logique(i % 4); "
     "soit b = logique(i % 3); soit x = i * 11400714819323198485 * 340282366920938463463; "
     "sortie(entier(et4(a, b)) + 4 * entier(ou4(a, b)) + 16 * entier(non4(a)) + 64 * entier(anti(b))); "
     "sortie(min4(x, x >> 3) ^ addm4(x, i) ^ qegal(x, 5) ^ et4(x, 7) ^ anti(x) ^ nb_bits(x)); } }", []),
    ("pas de boucle", "fonction principal() { soit s = 0; pour i dans 0..100 pas 7 { s = s + i; } sortie(s); }", []),
]

cas = list(PROPRES)
cas += [(nom, src, list(e)) for nom, src, e, _ in vtx128.TESTS + vtx128.TESTS_128]
for k in range(N):
    cas.append((f"hasard {k}", G(random.Random(GRAINE * 7919 + k)).programme(), []))

modules, gardes, mots_de = [], [], []
laisses = collections.Counter()
for nom, src, e in cas:
    prog, mots = forge_vtx.programme_rust_vtx(src, None, nom)
    if prog is None:
        laisses[mots.split(" (ligne")[0]] += 1
        continue
    modules.append(f"mod p{len(gardes)} {{\nuse super::*;\n{prog}\n}}\n")
    gardes.append((nom, e))
    mots_de.append(mots)
print(f"{len(gardes)} programmes forgés par vtxc128, {sum(laisses.values())} laissés à l'ancienne forge :")
for r, n in laisses.most_common(30):
    print(f"  {n:4d}  {r}")
if not gardes:
    print("aucun programme forgé")
    sys.exit(1)
appels = "\n".join(f"        {k} => p{k}::lancer(&a[2..])," for k in range(len(gardes)))
main = f"fn main() {{\n    let a: Vec<String> = std::env::args().collect();\n    match a[1].parse::<usize>().unwrap() {{\n{appels}\n        _ => {{}}\n    }}\n}}\n"
rs = os.path.join(TMP, "tous.rs")
open(rs, "w", encoding="utf-8").write(forge128.noyau() + "\n" + "\n".join(modules) + main)
exe = os.path.join(TMP, "tous" + (".exe" if os.name == "nt" else ""))
r = subprocess.run([rustc] + forge128.rustc_options() + ["-o", exe, rs], capture_output=True, text=True)
if r.returncode:
    print("rustc a refusé les programmes forgés :\n" + r.stderr[-4000:])
    sys.exit(1)

with open(os.path.join(TMP, "corpus.txt"), "w") as f:
    for (nom, e), m in zip(gardes, mots_de):
        f.write(",".join(map(str, m)) + ";" + ",".join(map(str, e)) + "\n")
emul = subprocess.run([EXE, "corpus", os.path.join(TMP, "corpus.txt")], capture_output=True, text=True).stdout.split("\n")

def seule_horloge(nom, em, fo):
    """0.937 : une fermeture « dure D » range l'heure de sa naissance (__fermer : horloge(), en ms depuis le début du
    programme) : 0 d'ordinaire, quelques-unes sur une machine chargée. Pour ce programme seul, un mot au plus peut
    différer, et des deux côtés c'est une durée de moins d'une minute ; tout autre écart reste un échec"""
    if "trois phases d'une fermeture" not in nom:
        return False
    x, y = ([dict(c.split(":", 1) for c in p.split(",") if ":" in c) if not p.startswith("T:") else p for p in z.split("|")]
            for z in (em, fo))
    if len(x) != len(y):
        return False
    diff = []
    for p, q in zip(x, y):
        if isinstance(p, dict) and isinstance(q, dict):
            diff += [(p.get(c, "0"), q.get(c, "0")) for c in set(p) | set(q) if p.get(c, "0") != q.get(c, "0")]
        elif p != q:
            return False
    return len(diff) == 1 and all(v.isdigit() and int(v) < 60000 for v in diff[0])


ecarts, memoire, sans_fin = [], [], 0
env = dict(os.environ, FORGE_LIGNE="1")
for k, (nom, e) in enumerate(gardes):
    em = emul[k].strip()
    if em.startswith("ERREUR limite"):
        sans_fin += 1
        continue
    fo = subprocess.run([exe, str(k)] + [str(x) for x in e], capture_output=True, text=True, env=env, cwd=TMP,
                        timeout=120, stdin=subprocess.DEVNULL).stdout.strip()
    if em.startswith("ERREUR") or fo.startswith("ERREUR"):
        if not (em.startswith("ERREUR") and fo.startswith("ERREUR")):
            ecarts.append((nom, em[:200], fo[:200]))
        continue
    em = em[em.index("|"):]
    a, b = em.split("|"), fo.split("|")
    if a[1] != b[1] or [x for x in a if x.startswith("T:")] != [x for x in b if x.startswith("T:")]:
        ecarts.append((nom, em[:200], fo[:200]))
    elif em != fo and not seule_horloge(nom, em, fo):
        memoire.append(nom)
# le ramasse-miettes lit la pile de Lugus, que la forge ne tient pas mot pour mot (comme la forge Python) : ce qu'il
# garde peut différer, pas les sorties
memoire_pile = [n for n in memoire if n.startswith("ramasse-miettes")]
memoire = [n for n in memoire if n not in memoire_pile]
if memoire_pile:
    print(f"  la mémoire après le ramasse-miettes diffère (permis, comme pour la forge Python) : {memoire_pile}")
for x in ecarts[:6]:
    print("  ÉCART", x)
if memoire:
    print(f"  mémoire finale différente (sorties identiques) : {len(memoire)} : {memoire[:5]}")
print(f"{len(gardes) - sans_fin} programmes forgés en vtx : {len(gardes) - sans_fin - len(ecarts)} rendent les mêmes sorties "
      f"et le même texte que Lugus émulé ; {len(gardes) - sans_fin - len(ecarts) - len(memoire)} aussi la même mémoire"
      + (f" ({sans_fin} sans fin, écartés)" if sans_fin else ""))

# la fin commune embarquée par lugus (forge/queue_vtx.rs) : la même que forge128.queue_programme
queue_ok = open(forge_vtx.QUEUE, encoding="utf-8").read() == forge_vtx.queue_fixe() + "\n"
print(("OK  " if queue_ok else "ÉCART ") + "forge/queue_vtx.rs = forge128.queue_programme (sinon : forge_vtx.py --queue)")

# lugus forger (sans Python) : Gergovie (l'orage, demi-échelle, peu d'images) donne le même Rust que forge_vtx.py, et
# l'exécutable les mêmes empreintes et les mêmes images que celui de la forge Python
G_OK = True
gd = os.path.join(TMP, "gergovie")
os.makedirs(gd)
for f in ("gergovie_scene.vtx",):
    shutil.copy(os.path.join(racine, "belenos", f), gd)
src = open(os.path.join(racine, "belenos", "gergovie_orage.vtx"), encoding="utf-8").read()
src = src.replace("constante RD = 1;", "constante RD = 2;").replace("epreuve_orage(240, 120, 120, 240, 1)",
                                                                  "epreuve_orage(6, 3, 3, 6, 1)")
go = os.path.join(gd, "go.vtx")
open(go, "w", encoding="utf-8").write(src)
r = subprocess.run([EXE, "forger", go, "-o", os.path.join(gd, "gl"), "--rs", os.path.join(gd, "gl.rs")],
                   capture_output=True, text=True)
code_py, _ = forge_vtx.source_rust_vtx(src, gd, "go", None)
meme_rust = r.returncode == 0 and open(os.path.join(gd, "gl.rs"), encoding="utf-8").read() == code_py
print(("OK  " if meme_rust else "ÉCART ") + "lugus forger (sans Python) : le même Rust que forge_vtx.py, pour Gergovie"
      + ("" if r.returncode == 0 else " : " + r.stderr[-300:]))
env = dict(os.environ, VTX_GRENIER="0")
f = subprocess.run([sys.executable, os.path.join(ici, "forge128.py"), go, "-o", os.path.join(gd, "gp")],
                   capture_output=True, text=True, env=env)
sorties = []
for exe_g in ("gl", "gp"):
    im = os.path.join(gd, "im_" + exe_g)
    os.makedirs(im)
    o = subprocess.run([os.path.join(gd, exe_g)], capture_output=True, text=True, cwd=gd, timeout=900,
                       env=dict(os.environ, VTX_IMAGES=im)).stdout
    imgs = [open(os.path.join(im, x), "rb").read() for x in sorted(os.listdir(im))]
    sorties.append((o, imgs))
meme_g = meme_rust and f.returncode == 0 and sorties[0] == sorties[1] and "empreinte" in sorties[0][0]
G_OK = meme_rust and meme_g
print(("OK  " if meme_g else "ÉCART ") + f"Gergovie forgé par vtxc128 : les mêmes empreintes et les mêmes images "
      f"({len(sorties[0][1])}) que la forge Python")

# 0.853 : Taranis écrit par vtxc128 : chaque noyau de la carte (NoyauTaranis : les régions du lot, le noyau fondu et sa
# garde) est mot pour mot celui de taranis/noyau_vtx.py, et vtxc128 fait les mêmes lots, fond les mêmes et choisit
# comme la forge la fenêtre ou les pages ; Gergovie et les cubes (aucune carte ici : les noyaux se comparent)
import struct  # noqa: E402
import re  # noqa: E402
sys.path.insert(0, os.path.join(racine, "taranis"))
import noyau_vtx  # noqa: E402
os.environ["VTX_EPISSAGE"] = "rapide"
T_OK = True
_comp = noyau_vtx.NoyauTaranis.compiler
py_k = []


def _c(self):
    r = _comp(self)
    py_k.append(tuple(struct.unpack("<%dI" % (len(r[0]) // 4), r[0])))
    return r


noyau_vtx.NoyauTaranis.compiler = _c
# 0.855 : vtxc128 divise en 64 bits sur la carte (sans le chemin de 32 bits de noyau_vtx.py) : le noyau Python comparé
# fait de même (la constante d'abord, puis la division de 64 bits)
_div = noyau_vtx.NoyauTaranis.diviser


def _d64(self, op, a, b):
    d = self.valeur_de.get(b)
    if d is not None and d != 0:
        r = self.par_constante(op, a, d)
        if r is not None:
            return r
    return noyau_vtx.NoyauI64.diviser(self, op, a, b)


noyau_vtx.NoyauTaranis.diviser = _d64
LOT = r"taranis_boucle_pages\([^;]*, (?:true|false), [1-9]\d*\)"
for nomp, chemin in (("Gergovie (l'orage)", go), ("les cubes sur la carte", os.path.join(racine, "belenos", "cubes_carte_mesure.vtx"))):
    py_k.clear()
    s_ = open(chemin, encoding="utf-8").read()
    dd = os.path.dirname(os.path.abspath(chemin))
    code_py, _ = forge128.source_rust(s_, dd, "p", None)
    # les lots comme la forge Python (l'entrée rust = 2) : les noyaux se comparent mot pour mot
    rs_, _m = forge_vtx.passer_vtxc128(s_, dd, lots_python=True)
    miens = [tuple(int(x) for x in m.group(1).split(",")) for m in re.finditer(r"static SPV: \[u32; \d+\] = \[([0-9,]+)\];", rs_)]
    pyd = set(py_k)
    memes = sum(1 for w in miens if w in pyd)
    lots = (len(re.findall(LOT, code_py)), len(re.findall(LOT, rs_)))
    fond = (code_py.count("gene_fondre_debut(") - 1, rs_.count("gene_fondre_debut("))
    pages = (code_py.count("CHOIX_") // 3, rs_.count("CHOIX.carte_voulue"))
    bon = bool(miens) and memes == len(miens) and len(pyd) == len(set(miens)) and lots[0] == lots[1] and fond[0] == fond[1]
    T_OK &= bon
    print(("OK  " if bon else "ÉCART ") + f"Taranis écrit par vtxc128, {nomp} : {memes}/{len(miens)} noyaux mot pour mot ceux de "
          f"noyau_vtx.py ({len(pyd)} chez la forge Python) ; lots {lots[1]} (Python {lots[0]}), fondus {fond[1]} (Python {fond[0]})")
noyau_vtx.NoyauTaranis.compiler = _comp
noyau_vtx.NoyauTaranis.diviser = _div

# 0.855 : les étages d'un seul envoi : dans le Gergovie de lugus forger, image_etages est un seul lot (les matériaux en
# tête, dans leur « si » ; le noyau fondu ou les trois étages ; le cache, dans le sien), régions 0 à 4
ge = open(os.path.join(racine, "belenos", "gergovie_etages.vtx"), encoding="utf-8").read()
rs_e, _ = forge_vtx.passer_vtxc128(ge, os.path.join(racine, "belenos"))
i0 = rs_e.find("fn f_image_etages")
fe = rs_e[i0:rs_e.find("\nfn ", i0 + 10)]
regions = re.findall(r"taranis_boucle_pages\(c, &\[\], &\[\], &SPV, ta, tb, &\[[^\]]*\], (\d+), (true|false|suite_f), (\d+)\)", fe)
un_envoi = ([r[0] for r in regions[:5]] == ["0", "1", "2", "3", "4"] and regions[4][1] == "false"
            and len({r[2] for r in regions[:5]}) == 1 and "taranis_fondre_lot(" in fe)
T_OK &= un_envoi
print(("OK  " if un_envoi else "ÉCART ") + "les étages d'un seul envoi : un lot de cinq places (régions "
      + ", ".join(r[0] for r in regions[:5]) + "), le noyau fondu dedans")
# 0.858b : les zones (les tableaux serrés) : vtxc128 les planifie comme la forge Python ; la même sortie que Lugus
ZSRC = ("tableau t[100000] @1[0];\nfonction principal() {\n    pour k dans 0..7 {\n        pour i dans 0..100000 { t[i] = t[i] + i * k; }\n"
        "    }\n    soit s = 0;\n    pour i dans 0..100000 { s = s ^ t[i]; }\n    sortie(s);\n}\n")
zf = os.path.join(TMP, "zones.vtx")
open(zf, "w", encoding="utf-8").write(ZSRC)
code_z, _ = forge_vtx.source_rust_vtx(ZSRC, TMP, "zones")
zexe = os.path.join(TMP, "zones" + (".exe" if os.name == "nt" else ""))
zrs = os.path.join(TMP, "zones.rs")
open(zrs, "w", encoding="utf-8").write(code_z or "")
rz = subprocess.run(["rustc"] + forge128.rustc_options(False) + ["-o", zexe, zrs], capture_output=True, text=True)
zl = subprocess.run([EXE, zf], capture_output=True, text=True).stdout.strip()
zo = subprocess.run([zexe], capture_output=True, text=True).stdout.strip() if rz.returncode == 0 else rz.stderr[-300:]
Z_OK = code_z is not None and "static mut Z0" in code_z and zo == zl and zl != ""
print(("OK  " if Z_OK else "ÉCART ") + f"les zones : le tableau serré de vtxc128, la sortie de Lugus ({zl} ; forgé {zo[:80]})")
# 0.858c : la largeur des cases (les bornes : masques, variables bornées, échanges, ce qui monte sans fin) : la sortie
# de Lugus, et la largeur attendue
ZB = [("u8", "a[i] = i & 255;", "sortie(a[300] + a[7]);"),
      ("u16", "soit y = (i * 3) & 65535; a[i] = y;", "sortie(a[999] + a[1]);"),
      ("u32", "x = (x ^ (x << 13)) & 4294967295; x = x ^ (x >> 17); a[i] = x & 16777215;", "sortie(a[999]);"),
      ("u64", "a[i] = a[i] + i * 1000000007; a[(i + 1) % 1000] = a[i] + a[(i + 1) % 1000];", "sortie(a[999] & 4294967295);"),
      ("u8", "a[i] = i & 127; soit t = a[i]; a[i] = a[999 - i]; a[999 - i] = t;", "sortie(a[0] + a[999] + a[500]);"),
      ("u64", "soit k = 1; tantque k < i { k = k * 3; } a[i] = k;", "sortie(a[999] & 4294967295);")]
for largeur, corps, fin in ZB:
    src = ("dunon;\ntableau a[1000] @1[0];\nfonction principal() {\n    soit x = 7;\n    pour i dans 0..1000 { " + corps + " }\n    "
           + fin + "\n}\n")
    open(zf, "w", encoding="utf-8").write(src)
    cz, _ = forge_vtx.source_rust_vtx(src, TMP, "zones")
    open(zrs, "w", encoding="utf-8").write(cz or "")
    rz = subprocess.run(["rustc"] + forge128.rustc_options(False) + ["-o", zexe, zrs], capture_output=True, text=True)
    zl = subprocess.run([EXE, zf], capture_output=True, text=True).stdout.strip()
    zo = subprocess.run([zexe], capture_output=True, text=True).stdout.strip() if rz.returncode == 0 else rz.stderr[-200:]
    bon = cz is not None and f"static mut Z0: *mut {largeur} " in cz and zo == zl and zl != ""
    Z_OK &= bon
    print(("OK  " if bon else "ÉCART ") + f"les zones, la largeur {largeur} : {corps[:50]} : Lugus {zl}, forgé {zo[:60]}")
# 0.858e : les flottants quaternaires (Q32, Q64, Q128 de qflot128.rs) : la sortie de Lugus
FL = [("mandel", "soit total = 0;\n    pour py dans 0..30 {\n        soit ci = flottant(py) * 0.08 - 1.2;\n        pour px dans 0..40 {\n"
       "            soit cr = flottant(px) * 0.075 - 2.1;\n            soit x = 0.0;\n            soit y = 0.0;\n            soit k = 0;\n"
       "            tantque k < 100 && x * x + y * y <= 4.0 {\n                soit t = x * x - y * y + cr;\n"
       "                y = 2.0 * x * y + ci;\n                x = t;\n                k = k + 1;\n            }\n"
       "            total = total + k;\n        }\n    }\n    sortie(total);"),
      ("64 bits", "soit a: flottant = flottant(7) / flottant(3);\n    soit b: flottant = a * a - flottant(5);\n"
       "    sortie(entier(b * flottant(1000)));\n    sortie(arrondi(a * flottant(100)));\n    sortie(entier(racine(flottant(1000000))));"),
      ("32 bits", "soit a: flottant_32 = flottant_32(10) / flottant_32(4);\n    sortie(entier(a * flottant_32(100)));"),
      ("comparer", "soit n = 0;\n    pour i dans 0..50 { si flottant(i) * 0.5 >= 12.25 { n = n + 1; } }\n    sortie(n);"),
      ("négatif", "soit x = 0.0 - 2.5;\n    soit y = 0.0 - x * 3.0;\n    sortie(entier(y * 10.0));\n    sortie(entier(flottant(4) - 1.5));")]
for nom, corps in FL:
    for dunon in ("", "dunon;\n"):
        src = dunon + "fonction principal() {\n    " + corps + "\n}\n"
        open(zf, "w", encoding="utf-8").write(src)
        cz, raison = forge_vtx.source_rust_vtx(src, TMP, "zones")
        open(zrs, "w", encoding="utf-8").write(cz or "")
        rz = subprocess.run(["rustc"] + forge128.rustc_options(False) + ["-o", zexe, zrs], capture_output=True, text=True)
        zl = subprocess.run([EXE, zf], capture_output=True, text=True).stdout.strip()
        zo = subprocess.run([zexe], capture_output=True, text=True).stdout.strip() if rz.returncode == 0 else rz.stderr[-200:]
        bon = cz is not None and zo == zl and zl != ""
        Z_OK &= bon
        print(("OK  " if bon else "ÉCART ") + f"les flottants, {nom}{' (dunon)' if dunon else ''} : Lugus {zl}, forgé "
              f"{zo[:80] if cz else raison}")
shutil.rmtree(TMP, ignore_errors=True)
ok = Z_OK and not ecarts and not memoire and queue_ok and G_OK and T_OK
print("La forge en vtx : conforme." if ok else f"{len(ecarts)} écart(s), {len(memoire)} mémoire(s)")
sys.exit(0 if ok else 1)
