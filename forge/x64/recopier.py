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
for f in ["f", "x"]:
    for o in OPS:
        sym = f + "_" + o
        if f == "x" and o in ("ftoi64", "round64"):
            sym = "x_" + o.replace("64", "128")      # le 128 bits n'a que des entiers de 128 bits
        ENTREES.append(("XF_%s_%s" % (f.upper(), o.upper()), sym))
for a, b in [("f", "x"), ("x", "f")]:
    ENTREES.append(("XF_%s_VERS_%s" % (a.upper(), b.upper()), a + "_vers_" + b))
ENTREES.append(("XF_UTF8", "f_utf8"))
DEB = ["d", "pack", "add_d", "sub_d", "mul_d", "div_d"]
for o in DEB:
    ENTREES.append(("XF_F_%s" % o.upper(), "f_" + o))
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
# 0.947 : le tas d'un seul tenant (tas.s) : une fonction x_tas_NOM par étiquette ; les adresses 0x7A5… à 0x7AF… rendues à x_abs, les sauts vers
# les étiquettes de la fin rendus aux routines de vtxc128 (forge/construire.vtx fait le même travail, en vtx)
TAS = "lire ecrire page brins adn marquer marquer_un brin brin_un zero grandir ramasser case case_mot case_haut case_adresse direct poser poser_libre loin loin3 case_longue rangee jeter fin".split()
TAS_LOIN = "froid froid2 c_radn c_rbrins c_rlire c_rpage c_rborne c_rjete c_rreserver c_rdonner c_rtaille c_rgrandir".split()
TAS_FIXES = ["6, ", "6, X_TAS_OCTETS + ", "6, X_TAS_VUES + ", "6, X_TAS_RANGEE + ", "1, XB_BORNE + ", "5, XB_FILS + ", "6, 1048576 + ", "6, X_TAS_LIM + ", "6, X_TAS_LIM + 16 + ", "5, XB_PILEH + ", "6, 234880000 + "]
with tempfile.TemporaryDirectory() as d:
    o = os.path.join(d, "t.o")
    b = os.path.join(d, "t.bin")
    subprocess.check_call(["as", "-o", o, os.path.join(ici, "tas.s")])
    subprocess.check_call(["objcopy", "-O", "binary", "-j", ".text", o, b])
    to = open(b, "rb").read()
    tsyms = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.check_output(["nm", o], text=True).splitlines()}
loin = {tsyms[n]: n if n.startswith("froid") else "c.x_" + n[2:] for n in TAS_LOIN}
tas = []
for nom, apres in zip(TAS, TAS[1:]):
    tas.append("fonction x_tas_%s(c: Ctx, froid, froid2) {" % nom)
    de, a = tsyms[nom], tsyms[apres]

    def octets_t(jusque):
        for i in range(de, jusque, 32):
            tas.append('    x_hex(c, "' + " ".join("%02X" % x for x in to[i:min(jusque, i + 32)]) + '");')
    q = de
    # 0.952 : un appel ou un saut lointain commence-t-il à k ? (ses octets, pris de travers, peuvent ressembler à une adresse fixe)
    def saut(k):
        v = lambda j: int.from_bytes(to[j:j + 4], "little")                  # noqa: E731
        return (to[k] in (0xE8, 0xE9) and (k + 5 + v(k + 1)) & 0xFFFFFFFF in loin) or (to[k] == 0x0F and to[k + 1] >> 4 == 8 and (k + 6 + v(k + 2)) & 0xFFFFFFFF in loin)
    while q < a:
        u = lambda k: int.from_bytes(to[k:k + 4], "little")                  # noqa: E731
        ligne = None
        if to[q] in (0xE8, 0xE9) and (q + 5 + u(q + 1)) & 0xFFFFFFFF in loin:
            ligne, n = "    %s(c, %s);" % ("x_call" if to[q] == 0xE8 else "x_jmp", loin[(q + 5 + u(q + 1)) & 0xFFFFFFFF]), 5
        elif to[q] == 0x0F and to[q + 1] >> 4 == 8 and (q + 6 + u(q + 2)) & 0xFFFFFFFF in loin:
            ligne, n = "    x_jcc(c, %d, %s);" % (to[q + 1] & 15, loin[(q + 6 + u(q + 2)) & 0xFFFFFFFF]), 6
        elif 0x7A5 <= u(q) >> 20 <= 0x7AF and not any(saut(q + j) for j in (1, 2, 3)):
            ligne, n = "    x_abs(c, %s%d);" % (TAS_FIXES[(u(q) >> 20) - 0x7A5], u(q) & 0xFFFFF), 4
        if ligne:
            octets_t(q)
            tas.append(ligne)
            de = q = q + n
        else:
            q += 1
    octets_t(a)
    tas.append("}")
p = os.path.join(racine, "vtxc", "vtxc128.vtx")
s = open(p, encoding="utf-8").read()
m1 = "// ---- 0.859g : les routines du flottant (forge/x64/recopier.py écrit ce qui suit, depuis qflot.s)\n"
m2 = "// ---- fin des routines du flottant\n"
i, j = s.index(m1) + len(m1), s.index(m2)
s = s[:i] + "\n".join(lignes) + "\n" + s[j:]
t1, t2 = "// ---- 0.947 : le tas d'un seul tenant (forge/x64/recopier.py écrit ce qui suit, depuis tas.s)\n", "// ---- fin du tas\n"
i, j = s.index(t1) + len(t1), s.index(t2)
s = s[:i] + "\n".join(tas) + "\n" + s[j:]
c1 = "// ---- 0.859g : les entrées des routines du flottant (recopier.py)\n"
c2 = "// ---- fin des entrées\n"
if c1 not in s:
    k = s.index("constante XB_OUTN")
    s = s[:k] + c1 + c2 + s[k:]
i, j = s.index(c1) + len(c1), s.index(c2)
s = s[:i] + "\n".join(consts) + "\n" + s[j:]
open(p, "w", encoding="utf-8").write(s)
print("%d octets, %d entrées recopiés dans vtxc128.vtx" % (len(octets), len(ENTREES)))
