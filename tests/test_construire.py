#!/usr/bin/env python3
"""0.865 : vtx se construit lui-même. 1. L'assembleur écrit en vtx rend les octets de l'assembleur de GNU. 2. « vtx
construire » refait vtxc128.vtx et vtx.vtx (l'outil, 0.939) comme les outils Python, et atteint le point fixe : le vtx né de
vtx est celui de Lugus, octet pour octet. 3. Une source changée (le prélude) est reprise, la signature du compilateur aussi, et
l'ancien vtx en tire le nouveau.

    python3 tests/test_construire.py"""
import os
import shutil
import subprocess
import sys
import tempfile

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXT)
T = tempfile.mkdtemp(prefix="construire-")
rate = 0


def dire(ok, nom, plus=""):
    global rate
    rate += not ok
    print(("OK   " if ok else "RATÉ ") + nom + ("" if ok else " : " + str(plus)[-600:]), flush=True)


def jouer(*a, **k):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, **k)
    return r.returncode, r.stdout + r.stderr


d = os.path.join(T, "vtx")
for x in ("forge", "vtxc", "ogmios", "sucellos", "lugus", "chimie", "exemples128", "druide"):
    shutil.copytree(os.path.join(racine, x), os.path.join(d, x), ignore=shutil.ignore_patterns("*.mots", "__pycache__", "*.py"))
vtx = os.path.join(T, "vtx" + EXT if os.name == "nt" else "vtx0")
sys.path.insert(0, os.path.join(racine, "tests"))
from outil import outil  # noqa: E402
shutil.copy(outil(), vtx)
dire(os.path.exists(vtx), "vtx, forgé par Lugus")
# (0.959) un programme qui ne peut pas s'écrire se dit : l'outil qui tourne ne se remplace pas lui-même, et un dossier absent ne s'invente pas
p = os.path.join(T, "petit.vtx")
open(p, "w", encoding="utf-8").write('fonction principal() { afficher("bonjour"); }\n')
avant = open(vtx, "rb").read()
c, s = jouer(vtx, "forger", p, "-o", vtx)
dire(c == 1 and "ne peut pas s'écrire" in s and "tourne encore" in s and open(vtx, "rb").read() == avant, "forger par-dessus un programme qui tourne : refusé, et dit", s)
c, s = jouer(vtx, "forger", p, "-o", os.path.join(T, "pas_la", "x" + EXT))
dire(c == 1 and "son dossier existe-t-il" in s, "forger dans un dossier absent : refusé, et dit", s)

if shutil.which("as") and shutil.which("objcopy"):
    p = os.path.join(T, "as.vtx")
    open(p, "w", encoding="utf-8").write('importer "vtx/forge/assembleur.vtx";\n' + """fonction principal() {
    soit a = assembler_s(argument(0));
    soit s = ouvrir_ecriture("octets:" + argument(1));
    soit im = a.image;
    pour i dans 0..longueur(im) { ecrire_car(s, im[i]); }
    fermer(s);
    quitter(a.erreurs);
}
""")
    ass = os.path.join(T, "as_vtx")
    c, s = jouer(vtx, "forger", p, "-o", ass)
    dire(c == 0, "l'assembleur de vtx, forgé par vtx", s)
    for f in ("qflot", "enligne", "fichiers", "tas"):
        g, o, b = (os.path.join(T, f + x) for x in (".o", ".gnu", ".vtxb"))
        src = os.path.join(racine, "forge", "x64", f + ".s")
        subprocess.check_call(["as", "-o", g, src])
        subprocess.check_call(["objcopy", "-O", "binary", "-j", ".text", g, o])
        c, s = jouer(ass, src, b)
        x = open(o, "rb").read()
        dire(c == 0 and x == open(b, "rb").read(), "%s.s : les %d octets de l'assembleur de GNU" % (f, len(x)), s)

c, s = jouer(vtx, "construire", d, "--verifier")
dire(c == 0 and "vtxc128.vtx : déjà à jour" in s and "vtx.vtx : déjà à jour" in s,
     "vtxc128.vtx et vtx.vtx : ce qu'en font les outils Python, vtx le refait au caractère près", s)
c, s = jouer(vtx, "construire", d)
neuf = os.path.join(d, "vtx_neuf" + EXT)
dire(c == 0 and "la signature du compilateur : déjà " in s and "le point fixe : la génération 1" in s and open(neuf, "rb").read() == open(vtx, "rb").read(),
     "vtx né de vtx : identique à celui de Lugus", s)
# 0.878 : la graine sans Rust : « vtx graine » rend les mots de vtxc128 (la graine de Lugus) octet pour octet ceux que
# « lugus renouveler » a écrits
g = os.path.join(T, "graine.mots")
c, s = jouer(vtx, "graine", os.path.join(d, "vtxc", "vtxc128.vtx"), "-o", g)
dire(c == 0 and os.path.exists(g) and open(g, "rb").read() == open(os.path.join(racine, "vtxc", "vtxc128.mots"), "rb").read(),
     "la graine sans Rust : vtx graine rend vtxc128.mots octet pour octet", s)
p = os.path.join(d, "vtxc", "prelude.vtx")
t = open(p, encoding="utf-8").read()
k = t.index("fonction signe(x)")
open(p, "w", encoding="utf-8").write(t[:k] + "fonction essai_construire(x) { retour x * 3 + 1; }\n" + t[k:])
c, s = jouer(vtx, "construire", d)
sig = lambda q: open(q, encoding="utf-8").read().split("constante SIGNATURE_COMPILATEUR = ", 1)[1].split(";", 1)[0]
s0 = sig(os.path.join(racine, "vtxc", "vtx.vtx"))
dire(c == 0 and "vtxc128.vtx : refait" in s and "le point fixe : la génération 3" in s, "une fonction ajoutée au prélude : le nouveau vtx", s)
dire(sig(os.path.join(d, "vtxc", "vtx.vtx")) != s0 and "écrite dans" in s, "la signature du compilateur a suivi, dans vtx.vtx", s)
p = os.path.join(T, "e.vtx")
open(p, "w", encoding="utf-8").write("fonction principal() { sortie(essai_construire(13)); }\n")
c, s = jouer(neuf, p)
dire("40" in s, "le nouveau vtx connaît la fonction ajoutée", s)
shutil.rmtree(T, ignore_errors=True)
print("vtx construit par vtx : " + ("tout est conforme" if not rate else "%d raté(s)" % rate))
sys.exit(1 if rate else 0)
