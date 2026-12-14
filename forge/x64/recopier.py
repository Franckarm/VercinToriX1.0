"""0.859g : assemble forge/x64/qflot.s (as, l'assembleur de GNU) et recopie ses octets dans vtxc/vtxc128.vtx
(x_flot_routines, entre ses deux marques) : vtxc128 les écrit ensuite lui-même dans chaque exécutable qui calcule en
flottants. Le texte de l'assembleur est la source ; les octets n'en sont que la traduction.

    python3 forge/x64/recopier.py"""
import os
import subprocess
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(os.path.dirname(ici))
OPS = ["add", "sub", "mul", "div", "cmp", "neg", "racine", "itof", "stof64", "stof128", "ftoi64", "round64", "ftoi128",
       "round128"]
ENTREES = []          # (le nom de la constante dans vtxc128, le symbole de qflot.s)
for f in ["q32", "f", "x"]:
    for o in OPS:
        sym = f + "_" + o
        if f == "x" and o in ("ftoi64", "round64"):
            sym = "x_" + o.replace("64", "128")      # le 128 bits n'a que des entiers de 128 bits
        ENTREES.append(("XF_%s_%s" % (f.upper(), o.upper()), sym))
for a, b in [("q32", "f"), ("q32", "x"), ("f", "q32"), ("f", "x"), ("x", "q32"), ("x", "f")]:
    ENTREES.append(("XF_%s_VERS_%s" % (a.upper(), b.upper()), a + "_vers_" + b))
ENTREES.append(("XF_UTF8", "f_utf8"))
DEB = ["d", "pack", "add_d", "sub_d", "mul_d", "div_d"]
for f in ["q32", "f"]:
    for o in DEB:
        ENTREES.append(("XF_%s_%s" % (f.upper(), o.upper()), f + "_" + o))
with tempfile.TemporaryDirectory() as d:
    o = os.path.join(d, "q.o")
    b = os.path.join(d, "q.bin")
    subprocess.check_call(["as", "-o", o, os.path.join(ici, "qflot.s")])
    subprocess.check_call(["objcopy", "-O", "binary", "-j", ".text", o, b])
    octets = open(b, "rb").read()
    syms = {}
    for l in subprocess.check_output(["nm", o], text=True).splitlines():
        a, _, n = l.split()
        syms[n] = int(a, 16)
coupes = sorted((syms[sym], k) for k, (_, sym) in enumerate(ENTREES))
lignes = ["fonction x_flot_routines(c: Ctx) {", "    si c.x_flot == 0 {", "        retour;", "    }"]


def hexa(de, a):
    for i in range(de, a, 32):
        lignes.append('    x_hex(c, "' + " ".join("%02X" % x for x in octets[i:min(a, i + 32)]) + '");')


pos = 0
for off, k in coupes:
    hexa(pos, off)
    lignes.append("    x_ici(c, elem(c.x_rf, %d));   // %s" % (k, ENTREES[k][1]))
    pos = off
hexa(pos, len(octets))
lignes.append("}")
consts = ["constante %s = %d;" % (n, k) for k, (n, _) in enumerate(ENTREES)]
consts += ["constante XO_%s = %d;" % (o.upper(), k) for k, o in enumerate(OPS)]
consts += ["constante XD_%s = %d;" % (o.upper(), k) for k, o in enumerate(DEB)]
consts.append("constante XF_N = %d;" % len(ENTREES))
# 0.859i : les morceaux en ligne (enligne.s : NOM_debut … NOM_fin)
MORCEAUX = [("XL_GRILLE", "g"), ("XL_SOMME", "a"), ("XL_SIGNE", "n"), ("XL_FMA", "f"), ("XL_DEKKER", "d"),
            ("XL_PACK", "p"), ("XL_CPUID", "c")]
with tempfile.TemporaryDirectory() as d:
    o = os.path.join(d, "l.o")
    b = os.path.join(d, "l.bin")
    subprocess.check_call(["as", "-o", o, os.path.join(ici, "enligne.s")])
    subprocess.check_call(["objcopy", "-O", "binary", "-j", ".text", o, b])
    lo = open(b, "rb").read()
    lsyms = {}
    for l in subprocess.check_output(["nm", o], text=True).splitlines():
        a, _, n = l.split()
        lsyms[n] = int(a, 16)
lignes.append("")
lignes.append("// 0.859i : un morceau écrit en ligne (forge/x64/enligne.s)")
lignes.append("fonction x_en_ligne(c: Ctx, k) {")
for k, (nom, m) in enumerate(MORCEAUX):
    de, a = lsyms[m + "_debut"], lsyms[m + "_fin"]
    lignes.append("    si k == %d {" % k)
    for i in range(de, a, 32):
        lignes.append('        x_hex(c, "' + " ".join("%02X" % x for x in lo[i:min(a, i + 32)]) + '");')
    lignes.append("    }")
lignes.append("}")
consts += ["constante %s = %d;" % (nom, k) for k, (nom, _) in enumerate(MORCEAUX)]

# 0.859k : les fichiers (fichiers.s : la variante l de Linux, w de Windows) ; leurs entrées et les deux mots posés par
# vtxc128 (l'adresse du bloc, celle de l'IAT)
IO = ["ouvrir", "lire", "ecrire", "fermer", "fin", "nombre", "horloge", "cadence", "lister", "page", "lire_page", "argument", "lancer", "connecter", "fenetre", "fil", "attendre", "fil_fin", "equipe", "part", "dormir", "natif"]
with tempfile.TemporaryDirectory() as d:
    o = os.path.join(d, "f.o")
    b = os.path.join(d, "f.bin")
    subprocess.check_call(["as", "-o", o, os.path.join(ici, "fichiers.s")])
    subprocess.check_call(["objcopy", "-O", "binary", "-j", ".text", o, b])
    fo = open(b, "rb").read()
    fsyms = {}
    for l in subprocess.check_output(["nm", o], text=True).splitlines():
        a, _, n = l.split()
        fsyms[n] = int(a, 16)
lignes.append("")
lignes.append("// 0.859k : les fichiers (forge/x64/fichiers.s) : w = 1 pour Windows ; les entrées dans c.x_rio")
lignes.append("fonction x_io_routines(c: Ctx, w) {")
for w, suf in [(0, "l"), (1, "w")]:
    de = fsyms["io_debut_" + suf]
    a = fsyms["io_debut_w"] if suf == "l" else len(fo)
    coupes = [(fsyms["io_%s_%s" % (n, suf)], "e", k) for k, n in enumerate(IO)]
    coupes.append((fsyms["io_bloc_" + suf], "b", 0))
    if suf == "w":
        coupes.append((fsyms["io_iat_w"], "i", 0))
    coupes.sort()
    lignes.append("    si w == %d {" % w)
    pos = de
    for off, genre, k in coupes:
        for i in range(pos, off, 32):
            lignes.append('        x_hex(c, "' + " ".join("%02X" % x for x in fo[i:min(off, i + 32)]) + '");')
        if genre == "e":
            lignes.append("        x_ici(c, elem(c.x_rio, %d));   // io_%s" % (k, IO[k]))
            pos = off
        else:
            lignes.append("        x_abs(c, %s);" % ("5, XB_IO" if genre == "b" else "3, X_IAT_REF"))
            lignes.append('        x_hex(c, "00 00 00 00");')
            pos = off + 8
    for i in range(pos, a, 32):
        lignes.append('        x_hex(c, "' + " ".join("%02X" % x for x in fo[i:min(a, i + 32)]) + '");')
    lignes.append("    }")
lignes.append("}")
consts += ["constante XIO_%s = %d;" % (n.upper(), k) for k, n in enumerate(IO)]
consts.append("constante XIO_N = %d;" % len(IO))
p = os.path.join(racine, "vtxc", "vtxc128.vtx")
s = open(p, encoding="utf-8").read()
m1 = "// ---- 0.859g : les routines du flottant (forge/x64/recopier.py écrit ce qui suit, depuis qflot.s)\n"
m2 = "// ---- fin des routines du flottant\n"
i, j = s.index(m1) + len(m1), s.index(m2)
s = s[:i] + "\n".join(lignes) + "\n" + s[j:]
c1 = "// ---- 0.859g : les entrées des routines du flottant (recopier.py)\n"
c2 = "// ---- fin des entrées\n"
if c1 not in s:
    k = s.index("constante XB_OUTN")
    s = s[:k] + c1 + c2 + s[k:]
i, j = s.index(c1) + len(c1), s.index(c2)
s = s[:i] + "\n".join(consts) + "\n" + s[j:]
open(p, "w", encoding="utf-8").write(s)
print("%d octets, %d entrées recopiés dans vtxc128.vtx" % (len(octets), len(ENTREES)))
