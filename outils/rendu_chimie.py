#!/usr/bin/env python3
"""0.923 : le vocabulaire du rendu et de la chimie (demande du créateur, 20 décembre : « vocabulaire étendu, et va aussi
dans le domaine de la chimie »). Ce programme écrit le bloc du prélude (vtxc/prelude.vtx, après la gravité) : les
tables des éléments (le symbole, la masse, l'électronégativité) sont tirées d'ici, le reste est le texte RENDU_CHIMIE.
Les variantes __mot_f et __mot_s sont écrites par vtxc/vocabulaire.py (variantes()).

    python3 outils/rendu_chimie.py

Les règles du vocabulaire étendu : le flottant principal s'écrit flottant_petuar et ses nombres 1.0Q ; les tableaux de
flottants se lisent et s'écrivent par leurs bits (__vt_lire, __vt_ecrire) ; pas de texte entre guillemets ; pas de
tableau écrit (le prélude n'en a pas) : les tables se remplissent par ajouter."""
import importlib.util
import os

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)

# les éléments : symbole, masse atomique (poids standard abrégé de l'IUPAC ; entre crochets, le nombre de masse de
# l'isotope le plus stable, pour un élément sans poids standard), électronégativité de Pauling (0 : sans valeur)
ELEMENTS = """H 1.008 2.20|He 4.0026 0|Li 6.94 0.98|Be 9.0122 1.57|B 10.81 2.04|C 12.011 2.55|N 14.007 3.04|O 15.999 3.44|
F 18.998 3.98|Ne 20.180 0|Na 22.990 0.93|Mg 24.305 1.31|Al 26.982 1.61|Si 28.085 1.90|P 30.974 2.19|S 32.06 2.58|
Cl 35.45 3.16|Ar 39.95 0|K 39.098 0.82|Ca 40.078 1.00|Sc 44.956 1.36|Ti 47.867 1.54|V 50.942 1.63|Cr 51.996 1.66|
Mn 54.938 1.55|Fe 55.845 1.83|Co 58.933 1.88|Ni 58.693 1.91|Cu 63.546 1.90|Zn 65.38 1.65|Ga 69.723 1.81|Ge 72.630 2.01|
As 74.922 2.18|Se 78.971 2.55|Br 79.904 2.96|Kr 83.798 3.00|Rb 85.468 0.82|Sr 87.62 0.95|Y 88.906 1.22|Zr 91.224 1.33|
Nb 92.906 1.6|Mo 95.95 2.16|Tc 98 1.9|Ru 101.07 2.2|Rh 102.91 2.28|Pd 106.42 2.20|Ag 107.87 1.93|Cd 112.41 1.69|
In 114.82 1.78|Sn 118.71 1.96|Sb 121.76 2.05|Te 127.60 2.1|I 126.90 2.66|Xe 131.29 2.60|Cs 132.91 0.79|Ba 137.33 0.89|
La 138.91 1.10|Ce 140.12 1.12|Pr 140.91 1.13|Nd 144.24 1.14|Pm 145 1.13|Sm 150.36 1.17|Eu 151.96 1.2|Gd 157.25 1.2|
Tb 158.93 1.1|Dy 162.50 1.22|Ho 164.93 1.23|Er 167.26 1.24|Tm 168.93 1.25|Yb 173.05 1.1|Lu 174.97 1.27|Hf 178.49 1.3|
Ta 180.95 1.5|W 183.84 2.36|Re 186.21 1.9|Os 190.23 2.2|Ir 192.22 2.20|Pt 195.08 2.28|Au 196.97 2.54|Hg 200.59 2.00|
Tl 204.38 1.62|Pb 207.2 2.33|Bi 208.98 2.02|Po 209 2.0|At 210 2.2|Rn 222 2.2|Fr 223 0.79|Ra 226 0.9|Ac 227 1.1|
Th 232.04 1.3|Pa 231.04 1.5|U 238.03 1.38|Np 237 1.36|Pu 244 1.28|Am 243 1.13|Cm 247 1.28|Bk 247 1.3|Cf 251 1.3|
Es 252 1.3|Fm 257 1.3|Md 258 1.3|No 259 1.3|Lr 266 1.3|Rf 267 0|Db 268 0|Sg 269 0|Bh 270 0|Hs 277 0|Mt 278 0|Ds 281 0|
Rg 282 0|Cn 285 0|Nh 286 0|Fl 289 0|Mc 290 0|Lv 293 0|Ts 294 0|Og 294 0"""

ELTS = [e.split() for e in ELEMENTS.replace("\n", "").split("|")]
assert len(ELTS) == 118


# 0.924 : le vivant : le code génétique standard (l'ordre T C A G des trois bases), les vingt acides aminés (masses
# moyennes des résidus, en dix-millièmes ; l'hydrophobie de Kyte et Doolittle, dixièmes + 100)
CODE = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
ACIDES = "ARNDCQEGHILKMFPSTWYV"
MASSES_RESIDUS = [71.0788, 156.1875, 114.1038, 115.0886, 103.1388, 128.1307, 129.1155, 57.0519, 137.1411, 113.1594,
                  113.1594, 128.1741, 131.1926, 147.1766, 97.1167, 87.0782, 101.1051, 186.2132, 163.1760, 99.1326]
KYTE = [1.8, -4.5, -3.5, -3.5, 2.5, -3.5, -3.5, -0.4, -3.2, 4.5, 3.8, -3.9, 1.9, 2.8, -1.6, -0.8, -0.7, -0.9, -1.3, 4.2]


def table(nom, valeurs, quoi):
    lignes = [f"// {quoi}", f"fonction {nom}() {{", "    soit t = tableau(0);", "    ajouter(t, 0);"]
    for i in range(0, len(valeurs), 10):
        lignes.append("    " + " ".join(f"ajouter(t, {v});" for v in valeurs[i:i + 10]))
    lignes += ["    retour t;", "}"]
    return "\n".join(lignes)


def symbole_code(s):
    return ord(s[0]) * 256 + (ord(s[1]) if len(s) > 1 else 0)


def table0(nom, valeurs, quoi):
    """une table qui commence à 0 (pas à 1, comme celles des éléments)"""
    t = table(nom, valeurs, quoi)
    return t.replace("    ajouter(t, 0);\n", "", 1)


TABLES = "\n".join([
    table0("__vi_code_genetique", [ord(c) for c in CODE], "le code génétique standard (64 codons, l'ordre T C A G ; 42 : « * », le stop)"),
    table0("__vi_lettres", [ord(c) for c in ACIDES], "les vingt acides aminés (une lettre)"),
    table0("__vi_masses_residus", [round(v * 10000) for v in MASSES_RESIDUS], "leurs masses moyennes de résidu, en dix-millièmes de g/mol"),
    table0("__vi_kyte", [round(v * 10) + 100 for v in KYTE], "leur hydrophobie (Kyte et Doolittle), en dixièmes, plus 100"),
    table("__ch_symboles", [symbole_code(e[0]) for e in ELTS],
          "les symboles (deux lettres : la première * 256 + la seconde, 0 s'il n'y en a qu'une), par numéro atomique"),
    table("__ch_masses", [round(float(e[1]) * 10000) for e in ELTS],
          "les masses atomiques, en dix-millièmes de g/mol (IUPAC ; un élément sans poids standard : son nombre de masse)"),
    table("__ch_pauling", [round(float(e[2]) * 100) for e in ELTS],
          "les électronégativités de Pauling, en centièmes (0 : sans valeur, les gaz nobles légers et les plus lourds)"),
])

RENDU_CHIMIE = (open(os.path.join(ici, "rendu_chimie.vtx"), encoding="utf-8").read()
                + open(os.path.join(ici, "vivant.vtx"), encoding="utf-8").read())


DEBUT = "// ---- 0.923 : le vocabulaire du rendu et de la chimie (écrit par outils/rendu_chimie.py)\n"
FIN = "// ---- fin du vocabulaire du rendu et de la chimie\n"


def bloc():
    spec = importlib.util.spec_from_file_location("voc", os.path.join(racine, "vtxc", "vocabulaire.py"))
    voc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(voc)
    corps = RENDU_CHIMIE + "\n" + TABLES + "\n"
    var = voc.variantes(corps, (("f", "flottant", "flottant_64"), ("s", "flottant_32", "flottant_32")))
    return DEBUT + corps + "// les variantes pour le flottant de 64 et de 32 bits\n" + var + FIN


if __name__ == "__main__":
    chemin = os.path.join(racine, "vtxc", "prelude.vtx")
    src = open(chemin, encoding="utf-8").read()
    if DEBUT in src:
        a = src.index(DEBUT)
        b = src.index(FIN, a) + len(FIN)
        src = src[:a] + src[b:]
    repere = "// ---- fin de la gravité\n"
    i = src.index(repere) + len(repere)
    nouveau = src[:i] + "\n" + bloc() + src[i:]
    if nouveau != open(chemin, encoding="utf-8").read():
        open(chemin, "w", encoding="utf-8").write(nouveau)
        print("vtxc/prelude.vtx : le vocabulaire du rendu et de la chimie posé")
    else:
        print("vtxc/prelude.vtx : déjà à jour")
