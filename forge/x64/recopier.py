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
