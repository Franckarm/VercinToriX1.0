#!/usr/bin/env python3
"""vtx128 : le compilateur de Vercintorix pour Lugus, le SPU-128 (point de matière, deux instructions par mot, la
largeur dans chaque instruction). Spécification : docs/specification-spu128.md ; conception : docs/archives/vtx-spu128-conception.md.

Premier temps (celui-ci) : le langage du SPU-64, tel quel, sur Lugus. L'entier a 64 bits, chaque opération entière est
jouée à la largeur 64 (w = 1) ; l'adresse courte de Lugus (64 bits hauts nuls) est celle du SPU-64, si bien que le tas,
les textes, le ramasse-miettes et le brin gardent leurs adresses ; le flottant de 64 bits et celui de 32 bits sont ceux
de Lugus aux largeurs 64 et 32. Le générateur écrit l'assembleur du SPU-64, que `lugus_asm` traduit instruction par
instruction (ADD -> ADD.64, SADD -> FADD.32, STOF -> FCONV.64 …). Deuxième temps : les types natifs de 128 bits (le
flottant de 128 bits par défaut, l'entier_128 en un mot, le point de matière).

Utilisation :
  python3 vtx128.py run prog.vtx [entrées...]     compile et lance sur la machine de référence (Python, lente)
  python3 vtx128.py mots prog.vtx [prog.mots]     écrit les mots pour la machine Rust : lugus lancer prog.mots
  python3 vtx128.py compile prog.vtx              l'assembleur de Lugus
  python3 vtx128.py asm prog.vtx                  les mots, en hexadécimal et en quits
  python3 vtx128.py partition prog.vtx            les accords trouvés (sans les jouer)
  python3 vtx128.py test                          la suite de tests
"""
import bisect
import math
import itertools
import os
import random
import re
import struct
import sys
from collections import deque, Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "spu64"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "spu128"))
import spu64 as _spu64  # noqa: E402
import spu128 as _spu128  # noqa: E402
from qflot import Q32, Q64, Q128  # noqa: E402
from fractions import Fraction  # noqa: E402

# 0.833 : l'entier par défaut a 128 bits (ENTIER_LARGE, plus bas : lugus_asm) ; MASK est le masque de l'entier
ENTIER_LARGE_DEFAUT = True
MASK = (1 << 128) - 1 if ENTIER_LARGE_DEFAUT else (1 << 64) - 1
MASK64 = (1 << 64) - 1
MASK32 = 0xFFFFFFFF
STACK_TOP = _spu64.PILE
FLAG = 16777215  # drapeau d'initialisation des données : étage 3, dernière case du cube 0
ETAGE = 62       # l'étage est dans les bits 63-62 de l'adresse longue
OPS = _spu64.OPS
NOMS = _spu64.NOMS


class VtxError(Exception):
    pass


DIRECTIVES = (".LIGNE", ".FONCTION", ".VAR", ".TACHE", ".ACCORD_FIN")


def entier(s):
    return _spu64.entier(s)


# ---- de l'assembleur du SPU-64 à celui de Lugus : les opérations entières à la largeur 64, les flottants du SPU-64 à
# leur largeur (64, et 32 pour la famille S), les conversions par FCONV.
A_LA_LARGEUR_64 = {"ADD", "SUB", "MUL", "SHL4", "SHR4", "ADDI", "SUBI", "SHL", "SHR", "DIV", "MOD", "CMP", "CMPI", "MIN",
                   "MAX", "CMP3", "ADDM4", "AND", "OR", "XOR", "SAR", "LDIS", "LDIU", "DIVS", "MODS", "MULHS", "ETG",
                   "ETGX", "ADC", "SBC", "MULHU", "QEGAL", "COMPTE", "ENTC", "SYS", "LDQ", "STQ", "ET4", "OU4", "NON4",
                   "ANTI", "EXQ", "GDOT", "GEMV", "FADD", "FSUB", "FMUL", "FDIV", "FEQ", "FLT", "FLE", "FSQRT", "FNEG",
                   "FETAT", "FCMP", "FVIEEE", "FDIEEE"}
FAMILLE_S = {"SADD": "FADD", "SSUB": "FSUB", "SMUL": "FMUL", "SDIV": "FDIV", "SEQ": "FEQ", "SLT": "FLT", "SLE": "FLE",
             "SSQRT": "FSQRT", "SNEG": "FNEG"}
CONVERSIONS = {"ITOF": "ITOF.64 {},#1", "ITOFS": "ITOFS.64 {},#1", "FTOI": "FTOI.64 {},#1", "FROUND": "FROUND.64 {},#1",
               "STOF": "FCONV.64 {},#2", "FTOS": "FCONV.32 {},#1", "ZEXT32": "ZEXT.32 {}"}


# 0.833 : l'entier par défaut de Lugus a 128 bits (la décision du créateur, 24 novembre) : ses opérations se font à
# toute la largeur ; restent à 64 bits ce qui porte une adresse courte (l'étage dans les bits 63-62 : ETG, ETGX), les
# quits (LDQ, STQ, ET4…, rangés 32 par mot), les produits scalaires des voies (GDOT, GEMV) et les flottants de 64 bits.
# ENTIER_LARGE = False rend l'entier de 64 bits d'avant (pour comparer).
ENTIER_LARGE = ENTIER_LARGE_DEFAUT
ENTIERS_LARGES = {"ADD", "SUB", "MUL", "SHL4", "SHR4", "ADDI", "SUBI", "SHL", "SHR", "DIV", "MOD", "CMP", "CMPI", "MIN",
                  "MAX", "CMP3", "ADDM4", "AND", "OR", "XOR", "SAR", "LDIS", "LDIU", "DIVS", "MODS", "MULHS", "ADC",
                  "SBC", "MULHU", "COMPTE", "QEGAL", "ET4", "OU4", "NON4", "ANTI",
                  "SYS", "ENTC"}   # 0.833 : le résultat d'un service sur tout le mot (-1 inconnu, -2 faux, comme la machine)
# le flottant de 64 bits depuis ou vers l'entier de 128 bits (#0) ; avec « dunon; », CONVERSIONS (l'entier de 64 bits, #1)
CONVERSIONS_LARGES = {"ITOF": "ITOF.64 {},#0", "ITOFS": "ITOFS.64 {},#0", "FTOI": "FTOI.64 {},#0", "FROUND": "FROUND.64 {},#0"}


def lugus_asm(texte):
    """L'assembleur du SPU-64 (celui du générateur) traduit pour Lugus, ligne à ligne ; les étiquettes, les mots (.mot)
    et les instructions sans largeur (MOV, LD, ST, sauts, pile…) passent tels quels."""
    sortie = []
    large = ENTIER_LARGE_DEFAUT and not texte.lstrip().startswith("; dunon")
    for l in texte.splitlines():
        code = l.split(";")[0]
        tete = ""
        while ":" in code:
            e, code = code.split(":", 1)
            tete += e.strip() + ": "
        parts = code.split(None, 1)
        if not parts:
            sortie.append(l)
            continue
        mn, args = parts[0].upper(), (parts[1].strip() if len(parts) > 1 else "")
        if "." in mn and not mn.startswith("."):
            # écrite par le générateur pour Lugus : .L toute la largeur (128 bits), .64 et .32 telles quelles
            sortie.append(f"{tete}    {mn[:-2] if mn.endswith('.L') else mn} {args}")
        elif large and mn in ENTIERS_LARGES:
            sortie.append(f"{tete}    {mn} {args}")
        elif large and mn in CONVERSIONS_LARGES:
            sortie.append(f"{tete}    " + CONVERSIONS_LARGES[mn].format(args))
        elif mn in A_LA_LARGEUR_64:
            sortie.append(f"{tete}    {mn}.64 {args}")
        elif mn in FAMILLE_S:
            sortie.append(f"{tete}    {FAMILLE_S[mn]}.32 {args}")
        elif mn in CONVERSIONS:
            sortie.append(f"{tete}    " + CONVERSIONS[mn].format(args))
        elif mn == "SEXT32":
            # étendu par le signe de 32 bits ; 0.833 : à toute la largeur (avant : à 64, les 64 bits hauts nuls)
            d = args.split(",")[0].strip()
            sortie.append(f"{tete}    SEXT.32 {args}")
            if not large:
                sortie.append(f"    ZEXT.64 {d},{d}")
        else:
            sortie.append(f"{tete}    {mn} {args}")
    return "\n".join(sortie) + "\n"


def assembler(texte, avec_etiquettes=False):
    lignes = [l for l in texte.splitlines() if not (l.split(";")[0].strip() and
                                                     l.split(";")[0].split()[0].upper() in DIRECTIVES)]
    try:
        return _spu128.assembler(lugus_asm("\n".join(lignes)), avec_etiquettes)
    except (_spu128.Erreur, KeyError, ValueError) as e:
        raise VtxError(f"assembleur de Lugus : {e}")


def decimal_exact(t):
    """Un nombre décimal écrit (sans suffixe ni « _ ») en fraction exacte."""
    m = re.fullmatch(r"(\d+)(?:\.(\d+))?(?:[eE]([-+]?\d+))?", t)
    k = int(m.group(3) or 0) - len(m.group(2) or "")
    return Fraction(int(m.group(1) + (m.group(2) or ""))) * Fraction(10) ** k


def bits_quaternaire(F, t, ligne=0):
    """Les bits du flottant quaternaire F le plus proche du décimal t (positif)."""
    m = re.fullmatch(r"(\d+)(?:\.(\d+))?(?:[eE]([-+]?\d+))?", t)
    k = int(m.group(3) or 0) - len(m.group(2) or "")
    n = int(m.group(1) + (m.group(2) or ""))
    if n == 0:
        return F.signe(0)
    ordre = k + len(str(n))
    if ordre > 5000:
        raise VtxError(f"ligne {ligne} : nombre {F.nom} trop grand")
    if ordre < -5000:
        return F.signe(0)
    b = F.depuis(Fraction(n) * Fraction(10) ** k)
    if F.est_inf(b):
        raise VtxError(f"ligne {ligne} : nombre {F.nom} trop grand")
    return b


# ---- flottant_petuar : le flottant quaternaire de 128 bits (4 points du cube #RRGGBBAA, 32 chiffres hex, 64 quits)
# quit 63 : l'état en logique de Belnap (A 0 inconnu, C 1 négatif, G 2 positif, T/U 3 variable) ; quits 62 à 56 :
# l'exposant en base 4 (biais 8192 ; 16383 : l'infini) ; quits 55 à 0 : la mantisse, 56 chiffres en base 4, le premier
# non nul (sauf à l'exposant 0, les sous-normaux). Valeur : mantisse × 4^(exposant − 8247).
PQ_VARIABLE = 3 << 126


def petuar_signe(s):
    return (1 if s else 2) << 126


def petuar_arrondi(v):
    """Fraction v > 0 -> exposant << 112 | mantisse, au plus proche (pair au milieu)."""
    from fractions import Fraction
    q = (v.numerator.bit_length() - v.denominator.bit_length()) // 2 - 56
    while Fraction(4) ** (q + 56) <= v:
        q += 1
    while Fraction(4) ** (q + 55) > v:
        q -= 1
    q = max(q, 1 - 8247)
    t = v / Fraction(4) ** q
    n = t.numerator // t.denominator
    r = t - n
    if r > Fraction(1, 2) or (r == Fraction(1, 2) and n & 1):
        n += 1
    if n == 1 << 112:
        n, q = 1 << 110, q + 1
    if n < 1 << 110:
        return n
    if q + 8247 >= 16383:
        return 16383 << 112
    return ((q + 8247) << 112) | n


def bits_petuar_decimal(t, ligne=0):
    """Nombre décimal écrit (sans le Q) -> les 128 bits du flottant_petuar le plus proche."""
    from fractions import Fraction
    m = re.fullmatch(r"(\d+)(?:\.(\d+))?(?:[eE]([-+]?\d+))?", t)
    chiffres = m.group(1) + (m.group(2) or "")
    k = int(m.group(3) or 0) - len(m.group(2) or "")
    n = int(chiffres)
    if n == 0:
        return petuar_signe(0)
    ordre = k + len(str(n))
    if ordre > 5000:
        raise VtxError(f"ligne {ligne} : nombre flottant_petuar trop grand")
    if ordre < -5000:
        return petuar_signe(0)
    v = Fraction(n) * Fraction(10) ** k
    b = petuar_arrondi(v)
    if b >> 112 == 16383:
        raise VtxError(f"ligne {ligne} : nombre flottant_petuar trop grand")
    return petuar_signe(0) | b


def petuar_neg(b):
    return b ^ (3 << 126) if (b >> 126) in (1, 2) else b


def petuar_valeur(b):
    """Les 128 bits -> (état, Fraction ou None) : pour le débogueur et les tests."""
    from fractions import Fraction
    et, e, m = b >> 126, (b >> 112) & 16383, b & ((1 << 112) - 1)
    if et in (0, 3):
        return et, None
    if e == 16383:
        return et, None
    v = Fraction(m) * Fraction(4) ** (max(e, 1) - 8247)
    return et, (-v if et == 1 else v)


CPU = _spu128.CPU


MOTS_CLES = {"fonction", "soit", "si", "sinon", "tantque", "retour", "constante", "pour", "dans", "donnees", "arrêter", "continuer", "hypothèse", "annuler", "valider", "selon"}
# alias lisibles : et, ou, non pour && || ! ; entree, données, arreter pour les formes accentuées ou ASCII
ALIAS = {"et": ("op", "&&"), "ou": ("op", "||"), "non": ("op", "!"), "entree": ("id", "entrée"),
         "données": ("kw", "donnees"), "arreter": ("kw", "arrêter"), "hypothese": ("kw", "hypothèse")}
JETON = re.compile(
    r"""(?P<ws>\s+)|(?P<comment>//[^\n]*)
    |(?P<cube4>\#[0-9A-Fa-f]{8}(?:_[0-9A-Fa-f]{8}){3})(?![0-9A-Za-z_])
    |(?P<cube2>\#[0-9A-Fa-f]{16}_[0-9A-Fa-f]{16})(?![0-9A-Za-z_])
    |(?P<profond>\#[0-9A-Fa-f]{16})(?![0-9A-Za-z_])
    |(?P<cube>\#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}))(?![0-9A-Za-z_])
    |(?P<quat>0q[0-3_]+)
    |(?P<sflt>(?:\d[\d_]*\.\d[\d_]*(?:[eE][-+]?\d+)?|\d[\d_]*[eE][-+]?\d+)S)(?![0-9A-Za-z_])
    |(?P<num32>(?:0x[0-9A-Fa-f_]+|0q[0-3_]+|\d[\d_]*)S)(?![0-9A-Za-z_])
    |(?P<dbl>(?:\d[\d_]*\.\d[\d_]*(?:[eE][-+]?\d+)?|\d[\d_]*[eE][-+]?\d+|\d[\d_]*)D)(?![0-9A-Za-z_])
    |(?P<pqf>(?:\d[\d_]*\.\d[\d_]*(?:[eE][-+]?\d+)?|\d[\d_]*[eE][-+]?\d+|\d[\d_]*)Q)(?![0-9A-Za-z_])
    |(?P<wlg>(?:0x[0-9A-Fa-f_]+|\d[\d_]*)LL)(?![0-9A-Za-z_])
    |(?P<lng>(?:0x[0-9A-Fa-f_]+|\d[\d_]*)L)(?![0-9A-Za-z_])|(?P<hex>0x[0-9A-Fa-f_]+)
    |(?P<flt>\d[\d_]*\.\d[\d_]*(?:[eE][-+]?\d+)?|\d[\d_]*[eE][-+]?\d+)|(?P<dec>\d[\d_]*)
    |(?P<car>'(?:\\.|[^'\\\n])')|(?P<str>"(?:\\.|[^"\\\n])*")
    |(?P<id>[^\W\d]\w*)
    |(?P<op><<q|>>q|->|<<|>>|<=|>=|==|!=|&&|\|\||\.>>|\.<=|\.>=|\.<|\.>|\./|\.%|\.\.|[-+*/%&|^~<>=@\[\](){};,.!:?×÷°·])""",
    re.X,
)


# ---- le point de matière de Lugus : #RRRRRRRR_VVVVVVVV_BBBBBBBB_MMMMMMMM
COMPAT_64 = False          # vrai : les couleurs écrites gardent leur sens du SPU-64 (pour comparer les deux machines)
MATIERE_DEFAUT = (2 << 30) | (63 << 12)     # une couleur écrite : état vrai, transparence entièrement à 1, le reste à 0
CHAMPS_POINT = {"r": ("v", 3), "v": ("v", 2), "b": ("v", 1), "etat": ("m", 0), "reflet": ("m", 1), "lumiere": ("m", 2),
                "transparence": ("m", 3), "profondeur": ("m", 4), "rugosite": ("m", 5)}
CODONS_AVEC = {"avec_etat": 0, "avec_reflet": 1, "avec_lumiere": 2, "avec_transparence": 3, "avec_profondeur": 4,
               "avec_rugosite": 5}


def point_de_couleur(c):
    """#RRGGBB -> le point de matière : chaque octet sur 32 bits (c × 16 843 009 : #FF donne #FFFFFFFF), la matière par
    défaut (état vrai, transparence à 1)."""
    v = 0
    for k, dec in ((2, 96), (1, 64), (0, 32)):
        v |= (((c >> (8 * k)) & 255) * 0x01010101) << dec
    return v | MATIERE_DEFAUT


def approfondir(c):
    """#RRGGBBAA (8 bits par canal) -> point profond #RRRRGGGGBBBBAAAA (16 bits par canal : c × 257)."""
    return sum((((c >> (8 * k)) & 255) * 257) << (16 * k) for k in range(4))


ADN_LIT = re.compile(r'adn"([ACGTUacgtu]{1,64})"')


def _adn_valeur(m):
    """adn"ACGT" : lettres vers quits (A = 0, C = 1, G = 2, T = U = 3), la première lettre est la plus forte."""
    v = 0
    for lettre in m.group(1).upper():
        v = v * 4 + "ACGT".index("T" if lettre == "U" else lettre)
    return str(v) + ("LL" if len(m.group(1)) > 32 else "")       # plus de 32 bases : un entier_petuar (64 au plus)


ECHAPPEMENTS = {"n": "\n", "t": "\t", "\\": "\\", "'": "'", '"': '"', "0": "\0"}


def echappements(t, ligne):
    """Texte entre guillemets ou apostrophes : \\n, \\t, \\\\, \\', \\", \\0."""
    out, i = [], 0
    while i < len(t):
        if t[i] == "\\":
            if i + 1 >= len(t) or t[i + 1] not in ECHAPPEMENTS:
                raise VtxError(f"ligne {ligne} : échappement inconnu dans « {t} »")
            out.append(ECHAPPEMENTS[t[i + 1]])
            i += 2
        else:
            out.append(t[i])
            i += 1
    return "".join(out)


def lexer(src, compat=None, prelude=False):
    """Les jetons. compat : les couleurs écrites au sens du SPU-64 (le prélude, et COMPAT_64)."""
    compat = COMPAT_64 if compat is None else compat
    src = ADN_LIT.sub(_adn_valeur, src)
    jetons, pos, ligne = Jetons(), 0, 1
    while pos < len(src):
        if len(jetons.bruts) < len(jetons):
            jetons.bruts.append(texte)
        m = JETON.match(src, pos)
        if not m:
            raise VtxError(f"ligne {ligne} : caractère inattendu {src[pos]!r}")
        genre, texte = m.lastgroup, m.group()
        pos = m.end()
        if genre in ("ws", "comment"):
            ligne += texte.count("\n")
            continue
        if genre == "id":
            if texte in ALIAS:
                k2, v2 = ALIAS[texte]
                jetons.append((k2, v2, ligne))
            else:
                jetons.append(("kw" if texte in MOTS_CLES else "id", texte, ligne))
        elif genre == "op":
            jetons.append(("op", {"×": "*", "÷": "/"}.get(texte, texte), ligne))
        elif genre == "car":
            jetons.append(("num", ord(echappements(texte[1:-1], ligne)), ligne))
        elif genre == "str":
            jetons.append(("str", echappements(texte[1:-1], ligne), ligne))
        elif genre == "flt" and not compat:
            # Lugus : un nombre à virgule est un flottant de 128 bits (le flottant par défaut) ; 1.5D en garde 64
            jetons.append(("pqf", bits_petuar_decimal(texte.replace("_", ""), ligne), ligne))
        elif genre in ("flt", "dbl"):
            jetons.append(("flt", bits_quaternaire(Q64, texte.rstrip("D").replace("_", ""), ligne), ligne))
        elif genre == "sflt":
            jetons.append(("sflt", bits_quaternaire(Q32, texte[:-1].replace("_", ""), ligne), ligne))     # 1.5S
        elif genre == "num32":
            t = texte[:-1].replace("_", "")
            v = int(t[2:], 16) if t.startswith("0x") else int(t[2:], 4) if t.startswith("0q") else int(t)
            if v > MASK32:
                raise VtxError(f"ligne {ligne} : nombre trop grand pour 32 bits")
            jetons.append(("num32", v, ligne))
        elif genre == "pqf":
            jetons.append(("pqf", bits_petuar_decimal(texte[:-1].replace("_", ""), ligne), ligne))
        elif genre == "cube4" and not compat:
            jetons.append(("pnt", int(texte[1:].replace("_", ""), 16), ligne))     # un point de matière, tel quel
        elif genre == "cube" and len(texte) == 7 and not compat:
            jetons.append(("pnt", point_de_couleur(int(texte[1:], 16)), ligne))  # #RRGGBB : la couleur, la matière par défaut
        elif genre in ("cube4", "cube2"):
            jetons.append(("wlg", int(texte[1:].replace("_", ""), 16), ligne))
        elif genre == "wlg":
            t = texte[:-2].replace("_", "")
            v = int(t[2:], 16) if t.startswith("0x") else int(t)
            if v >= 2 ** 128:
                raise VtxError(f"ligne {ligne} : nombre trop grand pour 128 bits")
            jetons.append(("wlg", v, ligne))
        elif genre == "lng":
            t = texte[:-1].replace("_", "")
            v = int(t[2:], 16) if t.startswith("0x") else int(t)
            if v >= 2 ** 64:
                raise VtxError(f"ligne {ligne} : nombre trop grand pour 64 bits")
            jetons.append(("num", v, ligne))                 # 5L : un entier de 64 bits (l'entier par défaut)
        else:
            if genre == "cube":
                v = approfondir(int(texte[1:], 16) << (8 if len(texte) == 7 else 0))
            elif genre == "profond":
                v = int(texte[1:], 16)
            elif genre == "quat":
                v = int(texte[2:].replace("_", ""), 4)
            elif genre == "hex":
                v = int(texte[2:].replace("_", ""), 16)
            else:
                v = int(texte.replace("_", ""))
            if v > (1 << 128) - 1:
                raise VtxError(f"ligne {ligne} : nombre trop grand pour 128 bits")
            jetons.append(("num", v, ligne))
    if len(jetons.bruts) < len(jetons):
        jetons.bruts.append(texte)
    jetons.append(("eof", None, ligne))
    jetons.bruts.append("")
    if not prelude and src is not PRELUDE:
        jetons = modules(jetons)
        jetons = fonctions_adn(jetons)
        jetons = regions(jetons)
    return cubes_nommes(jetons)


MODULE_DEBUT, MODULE_FIN = "__module", "__fin_module"


def modules(jetons):
    """0.859n : les espaces de noms (point 4 de la revue). « importer "geometrie.vtx" comme geo; » : le fichier est
    inséré entre « __module geo; » et « __fin_module; » ; ses noms du niveau du programme (fonction, constante,
    structure, tableau, reaction) y sont renommés geo__NOM, et, partout, « geo.NOM » devient le jeton geo__NOM. Un
    module dans un module : le plus profond d'abord (geo__m__f). Les deux compilateurs font la même réécriture."""
    t = list(jetons)
    if not any(k == "id" and v == MODULE_DEBUT for k, v, _ in t):
        return jetons
    bruts = list(getattr(jetons, "bruts", [str(x[1]) for x in t]))
    alias = {t[i + 1][1] for i in range(len(t) - 1) if t[i][:2] == ("id", MODULE_DEBUT)}
    # 1. « geo.NOM » : un seul jeton
    i = 0
    while i + 2 < len(t):
        if (t[i][0] == "id" and t[i][1] in alias and t[i + 1][:2] == ("op", ".") and t[i + 2][0] == "id"
                and not (i > 0 and t[i - 1][:2] == ("op", "."))):
            n = t[i][1] + "__" + t[i + 2][1]
            t[i:i + 3] = [("id", n, t[i][2])]
            bruts[i:i + 3] = [n]
        i += 1

    # 2. les modules, le plus profond d'abord
    while True:
        debut = None
        for i, x in enumerate(t):
            if x[:2] == ("id", MODULE_DEBUT):
                debut = i
            elif x[:2] == ("id", MODULE_FIN):
                fin = i
                break
        else:
            break
        if debut is None:
            raise VtxError(f"ligne {t[fin][2]} : « {MODULE_FIN} » sans module")
        a = t[debut + 1][1]
        corps = t[debut + 3:fin]
        noms, prof = set(), 0
        for q, (k, v, _) in enumerate(corps):
            if k == "op" and v in ("{", "(", "["):
                prof += 1
            elif k == "op" and v in ("}", ")", "]"):
                prof -= 1
            elif (prof == 0 and q + 1 < len(corps) and corps[q + 1][0] == "id"
                  and ((k == "kw" and v in ("fonction", "constante"))
                       or (k == "id" and v in ("structure", "tableau", "reaction")))):
                noms.add(corps[q + 1][1])
        pile, nouveau = [], []
        for q, (k, v, l) in enumerate(corps):
            if k == "op" and v in ("{", "(", "["):
                dans_structure = v == "{" and q >= 2 and corps[q - 2][:2] == ("id", "structure") and not pile
                pile.append((v, dans_structure))
            elif k == "op" and v in ("}", ")", "]") and pile:
                pile.pop()
            if k == "id" and v in noms:
                avant = corps[q - 1][:2] if q > 0 else None
                apres = corps[q + 1][:2] if q + 1 < len(corps) else None
                champ = (avant == ("op", ".")
                         or (pile and pile[-1][1] and avant != ("op", ":"))
                         or (pile and pile[-1][0] == "{" and apres == ("op", ":") and avant in (("op", "{"), ("op", ","))))
                if not champ:
                    v = a + "__" + v
                    bruts[debut + 3 + q] = v
            nouveau.append((k, v, l))
        t[debut:fin + 2] = nouveau
        bruts[debut:fin + 2] = bruts[debut + 3:fin]
    r = Jetons()
    r.extend(t)
    r.bruts = bruts
    return r


def fonctions_adn(jetons):
    """0.862 : les fonctions ADN. « adn fonction f(a, b) { … } » : chaque réponse n'est calculée qu'une fois. Le chemin du
    créateur : les paramètres donnent une adresse (le hex) dans un cube, la réponse y est rangée et fixée (l'ADN : aucun
    programme ne peut plus l'écrire), les appels suivants n'en reçoivent que la copie (l'ARN). La fonction écrite devient
    f__adn ; f cherche, calcule s'il le faut, fixe. De un à quatre paramètres entiers, une réponse entière. Les deux
    compilateurs font la même réécriture des jetons."""
    t = list(jetons)
    if not any(t[i][:2] == ("id", "adn") and t[i + 1][:2] == ("kw", "fonction") for i in range(len(t) - 1)):
        return jetons
    bruts = list(getattr(jetons, "bruts", [str(x[1]) for x in t]))
    i = numero = prof = 0
    while i + 3 < len(t):
        k, v, l = t[i]
        if k == "op" and v in ("{", "("):
            prof += 1
        elif k == "op" and v in ("}", ")"):
            prof -= 1
        if not (prof == 0 and t[i][:2] == ("id", "adn") and t[i + 1][:2] == ("kw", "fonction") and t[i + 2][0] == "id"):
            i += 1
            continue
        nom, j, params = t[i + 2][1], i + 3, []
        bon = t[j][:2] == ("op", "(")
        j += 1
        while bon and t[j][0] == "id":
            params.append(t[j][1])
            j += 1
            if t[j][:2] != ("op", ","):
                break
            j += 1
        if not bon or not 1 <= len(params) <= 4 or t[j][:2] != ("op", ")") or t[j + 1][:2] != ("op", "{"):
            raise VtxError(f"ligne {l} : une fonction ADN a de un à quatre paramètres entiers et rend un entier « {nom} »")
        q, ouvertes = j + 1, 0
        while t[q][0] != "eof":
            if t[q][:2] == ("op", "{"):
                ouvertes += 1
            elif t[q][:2] == ("op", "}"):
                ouvertes -= 1
                if ouvertes == 0:
                    break
            q += 1
        numero += 1
        p, p4 = " , ".join(params), " , ".join(params + ["0"] * (4 - len(params)))
        gabarit = (f"fonction {nom} ( {p} ) {{ soit __c = __adn_chercher ( {numero} , {p4} ) ; si @ 2 [ __c ] == {numero} "
                   f"{{ retour @ 2 [ __c + 5 ] ; }} soit __r = {nom}__adn ( {p} ) ; "
                   f"retour __adn_fixer ( {numero} , {p4} , __r ) ; }}").split()
        neufs = [("kw", m, l) if m in MOTS_CLES else ("num", int(m), l) if m.isdigit()
                 else ("id", m, l) if (m[0].isalpha() or m[0] == "_") else ("op", m, l) for m in gabarit]
        t[q + 1:q + 1] = neufs
        bruts[q + 1:q + 1] = gabarit
        t[i + 2] = ("id", nom + "__adn", t[i + 2][2])
        bruts[i + 2] = nom + "__adn"
        del t[i], bruts[i]
        i = q + len(neufs)
    r = Jetons()
    r.extend(t)
    r.bruts = bruts
    return r


# 0.859l : les régions réservées du prélude et du compilateur (étage 3), avec leur propriétaire ; voir
# docs/vtx-carte-des-roles.md. Une région du programme ne les recouvre pas, et le programme n'y écrit pas à une adresse
# écrite.
RESERVES = [(3, 8388608, 14680256, "au prélude (son tas et ses mots de contrôle)"),
            (3, 15728640, 16777202, "au prélude (le journal des hypothèses)"),
            (3, 0x1000000, 0x1100000, "au compilateur (les copies des tableaux cumulés)")]


def reserve_de(etage, a, b):
    for e, x, y, qui in RESERVES:
        if e == etage and a < y and x < b:
            return (x, y, qui)
    return None


def regions(jetons):
    """0.859l : les régions nommées (la propriété, décidée avec le créateur le 30 novembre). Au niveau du programme,

        region journal @3[16000000..16100000];

    réserve une suite d'adresses d'un étage au programme ; `@journal[i]` lit et écrit son mot i (les jetons sont
    réécrits en `@3[(16000000) + (i)]`, comme les cubes nommés ; les deux compilateurs font la même réécriture). Le
    compilateur refuse deux régions du même nom, deux régions qui se recouvrent, une région sur une réserve du prélude
    ou du compilateur ; et, dans tout programme, une écriture à une adresse écrite (`@3[14680056] = …`) dans une
    réserve."""
    t = list(jetons)
    bruts = getattr(jetons, "bruts", None)
    # une écriture à une adresse écrite dans une réserve : refusée (seul son propriétaire y écrit)
    for i in range(len(t) - 5):
        if (t[i][:2] == ("op", "@") and t[i + 1][0] == "num" and t[i + 2][:2] == ("op", "[") and t[i + 3][0] == "num"
                and t[i + 4][:2] == ("op", "]") and t[i + 5][:2] == ("op", "=")):
            r = reserve_de(t[i + 1][1], t[i + 3][1], t[i + 3][1] + 1)
            if r is not None:
                raise VtxError(f"ligne {t[i][2]} : @{t[i + 1][1]}[{t[i + 3][1]}] appartient {r[2]} "
                               f"(@{t[i + 1][1]}[{r[0]}..{r[1]}]) : le programme n'y écrit pas")
    if not any(k == "id" and v == "region" for k, v, _ in t):
        return jetons
    decl, garde, gbruts = [], [], []
    prof, i = 0, 0
    while i < len(t):
        k, v, l = t[i]
        avant = t[i - 1][:2] if i > 0 else ("op", ";")
        if (prof == 0 and k == "id" and v == "region" and i + 2 < len(t) and t[i + 1][0] == "id"
                and t[i + 2][:2] == ("op", "@") and avant in (("op", ";"), ("op", "}"))):
            nom, j = t[i + 1][1], i + 2
            if t[j + 1][0] != "num" or t[j + 1][1] not in (1, 2, 3):
                raise VtxError(f"ligne {l} : l'étage d'une région s'écrit @1, @2 ou @3 (l'étage 0 porte le code) « {nom} »")
            etage, j = t[j + 1][1], j + 2
            if (t[j][:2] != ("op", "[") or t[j + 1][0] != "num" or t[j + 2][:2] != ("op", "..") or t[j + 3][0] != "num"
                    or t[j + 4][:2] != ("op", "]") or t[j + 5][:2] != ("op", ";")):
                raise VtxError(f"ligne {l} : une région s'écrit « region NOM @E[A..B]; » (A et B des nombres écrits) « {nom} »")
            a, b = t[j + 1][1], t[j + 3][1]
            if not a < b or b > (1 << 48):
                raise VtxError(f"ligne {l} : une région va de A à B (A plus petit que B, B au plus 2^48) « {nom} »")
            if any(d[0] == nom for d in decl):
                raise VtxError(f"ligne {l} : cette région est déjà déclarée « {nom} »")
            for d in decl:
                if d[1] == etage and a < d[3] and d[2] < b:
                    raise VtxError(f"ligne {l} : cette région recouvre la région « {d[0]} » « {nom} »")
            r = reserve_de(etage, a, b)
            if r is not None:
                raise VtxError(f"ligne {l} : cette région recouvre ce qui appartient {r[2]} (@{etage}[{r[0]}..{r[1]}]) « {nom} »")
            decl.append((nom, etage, a, b))
            i = j + 6
            continue
        if k == "op" and v in ("{", "(", "["):
            prof += 1
        elif k == "op" and v in ("}", ")", "]"):
            prof -= 1
        garde.append(t[i])
        if bruts is not None:
            gbruts.append(bruts[i])
        i += 1
    if not decl:
        return jetons
    noms = {d[0]: d for d in decl}
    paires = [(garde[q], gbruts[q] if bruts is not None and q < len(gbruts) else str(garde[q][1])) for q in range(len(garde))]

    def fermer(seq, q):
        p_ = 0
        while q < len(seq):
            if seq[q][0][:2] == ("op", "["):
                p_ += 1
            elif seq[q][0][:2] == ("op", "]"):
                p_ -= 1
                if p_ == 0:
                    return q
            elif seq[q][0][0] == "eof":
                break
            q += 1
        raise VtxError(f"ligne {seq[max(q - 1, 0)][0][2]} : « ] » attendu")

    def recrire(seq):
        sortie, i = [], 0
        while i < len(seq):
            (k, v, l), _ = seq[i]
            if (k, v) == ("op", "@") and i + 1 < len(seq) and seq[i + 1][0][0] == "id" and seq[i + 1][0][1] in noms:
                nom, etage, a, _ = noms[seq[i + 1][0][1]]
                j = i + 2
                if j >= len(seq) or seq[j][0][:2] != ("op", "["):
                    raise VtxError(f"ligne {l} : « [ » attendu après la région « {nom} »")
                fj = fermer(seq, j)
                x = recrire(seq[j + 1:fj])

                def o(c):
                    return (("op", c, l), c)

                def num(c):
                    return (("num", c, l), str(c))
                sortie += [o("@"), num(etage), o("["), o("("), num(a), o(")"), o("+"), o("(")] + x + [o(")"), o("]")]
                i = fj + 1
                continue
            sortie.append(seq[i])
            i += 1
        return sortie

    neuf = recrire(paires)
    r = Jetons()
    r.extend(j for j, _ in neuf)
    r.bruts = [b for _, b in neuf]
    return r


def cubes_nommes(jetons):
    """0.845 : les cubes nommés. Une déclaration au niveau du programme,

        cube ombre @2;                    // le compilateur choisit sa fréquence (de 199 en descendant)
        cube passage @2 arn;              // un cube de l'ARN (de 255 en descendant : 200 et plus vivent sur la carte)
        cube sol[16] @2 frequence 49;     // une famille de 16 cubes, aux fréquences 49 à 64
        cube lumiere @2 frequence 203;    // sa fréquence, écrite

    nomme un cube de l'étage (1, 2 ou 3) ; `@ombre[i]` lit et écrit son point i, `@sol(t)[i]` le point i du cube t de la
    famille. C'est une écriture : les jetons sont réécrits dès la lecture en `@2[(F << 24) + (i)]` (et
    `@2[((F + (t)) << 24) + (i)]`), comme les appels en série ; les deux compilateurs font la même réécriture. Le
    compilateur refuse deux cubes du même nom, deux cubes qui se recouvrent, un étage autre que 1, 2 ou 3."""
    t = list(jetons)
    if not any(k == "id" and v == "cube" for k, v, _ in t):
        return jetons
    bruts = getattr(jetons, "bruts", None)
    decl, garde, gbruts = [], [], []
    prof, i = 0, 0
    while i < len(t):
        k, v, l = t[i]
        avant = t[i - 1][:2] if i > 0 else ("op", ";")
        if (prof == 0 and k == "id" and v == "cube" and i + 2 < len(t) and t[i + 1][0] == "id"
                and t[i + 2][:2] in (("op", "@"), ("op", "[")) and avant in (("op", ";"), ("op", "}"))):
            nom, j, n = t[i + 1][1], i + 2, 1
            if t[j][:2] == ("op", "["):
                if t[j + 1][0] != "num" or t[j + 2][:2] != ("op", "]") or not 1 <= t[j + 1][1] <= 4096:
                    raise VtxError(f"ligne {l} : le nombre de cubes d'une famille, un nombre écrit de 1 à 4096 « {nom} »")
                n, j = t[j + 1][1], j + 3
            if t[j][:2] != ("op", "@") or t[j + 1][0] != "num" or t[j + 1][1] not in (1, 2, 3):
                raise VtxError(f"ligne {l} : l'étage d'un cube s'écrit @1, @2 ou @3 (l'étage 0 porte le code) « {nom} »")
            etage, j = t[j + 1][1], j + 2
            freq, arn = None, False
            if t[j][:2] == ("id", "frequence"):
                if t[j + 1][0] != "num" or not 1 <= t[j + 1][1] < (1 << 24):
                    raise VtxError(f"ligne {l} : la fréquence d'un cube, un nombre écrit de 1 à 16777215 « {nom} »")
                freq, j = t[j + 1][1], j + 2
            elif t[j][:2] == ("id", "arn"):
                arn, j = True, j + 1
            if t[j][:2] != ("op", ";"):
                raise VtxError(f"ligne {l} : « ; » attendu à la fin de la déclaration du cube « {nom} »")
            if any(d[0] == nom for d in decl):
                raise VtxError(f"ligne {l} : ce cube est déjà déclaré « {nom} »")
            decl.append([nom, n, etage, freq, arn, l])
            i = j + 1
            continue
        if k == "op" and v in ("{", "(", "["):
            prof += 1
        elif k == "op" and v in ("}", ")", "]"):
            prof -= 1
        garde.append(t[i])
        if bruts is not None:
            gbruts.append(bruts[i])
        i += 1
    if not decl:
        return jetons
    # les fréquences : les écrites d'abord, puis les autres, de 199 (ou 255 pour l'ARN) en descendant, sans recouvrir
    pris = {}
    for d in decl:
        if d[3] is not None:
            for f in range(d[3], d[3] + d[1]):
                if (d[2], f) in pris:
                    raise VtxError(f"ligne {d[5]} : ce cube recouvre les fréquences d'un autre « {d[0]} »")
                pris[(d[2], f)] = d[0]
    for d in decl:
        if d[3] is None:
            haut = 255 if d[4] else 199
            bas = 200 if d[4] else 1
            f = haut - d[1] + 1
            while f >= bas and any((d[2], g) in pris for g in range(f, f + d[1])):
                f -= 1
            if f < bas:
                raise VtxError(f"ligne {d[5]} : plus de fréquence libre pour le cube « {d[0]} »")
            d[3] = f
            for g in range(f, f + d[1]):
                pris[(d[2], g)] = d[0]
    cubes = {d[0]: d for d in decl}
    # chaque jeton garde son texte écrit (pour les messages)
    paires = [(garde[q], gbruts[q] if bruts is not None and q < len(gbruts) else str(garde[q][1])) for q in range(len(garde))]

    def fermer(seq, q, ouvre, ferme):
        p_ = 0
        while q < len(seq):
            if seq[q][0][:2] == ("op", ouvre):
                p_ += 1
            elif seq[q][0][:2] == ("op", ferme):
                p_ -= 1
                if p_ == 0:
                    return q
            elif seq[q][0][0] == "eof":
                break
            q += 1
        raise VtxError(f"ligne {seq[max(q - 1, 0)][0][2]} : « {ferme} » attendu")

    def recrire(seq):
        sortie, i = [], 0
        while i < len(seq):
            (k, v, l), _ = seq[i]
            if (k, v) == ("op", "@") and i + 1 < len(seq) and seq[i + 1][0][0] == "id" and seq[i + 1][0][1] in cubes:
                nom, n, etage, freq, _, _ = cubes[seq[i + 1][0][1]]
                j, tt = i + 2, None
                if j < len(seq) and seq[j][0][:2] == ("op", "("):
                    if n == 1:
                        raise VtxError(f"ligne {l} : ce cube n'est pas une famille (il se lit @nom[i]) « {nom} »")
                    fj = fermer(seq, j, "(", ")")
                    tt, j = recrire(seq[j + 1:fj]), fj + 1
                elif n > 1:
                    raise VtxError(f"ligne {l} : une famille de cubes se lit @nom(t)[i] « {nom} »")
                if j >= len(seq) or seq[j][0][:2] != ("op", "["):
                    raise VtxError(f"ligne {l} : « [ » attendu après le cube « {nom} »")
                fj = fermer(seq, j, "[", "]")
                x = recrire(seq[j + 1:fj])

                def o(c):
                    return (("op", c, l), c)

                def num(c):
                    return (("num", c, l), str(c))
                if tt is None:
                    sortie += [o("@"), num(etage), o("["), o("("), num(freq), o("<<"), num(24), o(")"), o("+"), o("(")]
                else:
                    sortie += ([o("@"), num(etage), o("["), o("("), o("("), num(freq), o("+"), o("(")] + tt +
                               [o(")"), o(")"), o("<<"), num(24), o(")"), o("+"), o("(")])
                sortie += x + [o(")"), o("]")]
                i = fj + 1
                continue
            sortie.append(seq[i])
            i += 1
        return sortie

    neuf = recrire(paires)
    r = Jetons()
    r.extend(j for j, _ in neuf)
    r.bruts = [b for _, b in neuf]
    return r


class Jetons(list):
    """les jetons, et le texte écrit de chacun (pour les messages : un flottant y est écrit comme dans le source)"""
    def __init__(self):
        super().__init__()
        self.bruts = []


# priorité (du plus faible au plus fort) : comme en Rust, le bit à bit lie plus fort que les comparaisons
NIVEAUX = [["||"], ["&&"], ["==", "!=", "<", "<=", ">", ">=", ".<", ".<=", ".>", ".>="], ["|"], ["^"], ["&"],
           ["<<", ">>", "<<q", ">>q", ".>>"], ["+", "-"], ["*", "/", "%", "./", ".%"]]


# SPU-64 : l'entier et le flottant ont 64 bits (un mot, un point profond) ; entier_32 et flottant_32 se choisissent à la
# main (suffixe S), entier_petuar et flottant_petuar (128 bits) occupent deux mots. Tout est quaternaire : le flottant est
# un flottant quaternaire (état Belnap, exposant en base 4, mantisse en quits).
TYPES = {"entier": "e", "entier_64": "e", "long": "e", "entier_32": "i", "flottant": "f", "flottant_64": "f",
         "flottant_32": "s", "logique": "q", "texte": "t",
         "entier_128": "w", "petuar": "w", "entier_petuar": "w", "flottant_petuar": "x", "flottant_128": "x",
         "point": "p", "point_de_matiere": "p"}
# types de deux mots (paire R1:R4, deuxième opérande R2:R5, le mot bas d'abord)
LARGES2 = ()          # Lugus : l'entier_128 et le flottant_petuar tiennent en un mot
QUATRE = ()
REGS_T = {"w": ("R1", "R4"), "x": ("R1", "R4")}
REGS_B = {"w": ("R2", "R5"), "x": ("R2", "R5")}
FLOTTANTS = ("f", "s", "x")
ENTIERS = ("e", "i", "l")   # 0.859n : l, l'entier_64 de Lugus (rangé sans signe dans 64 bits, comme i dans 32)


class _NomsTypes(dict):
    def __missing__(self, t):
        return f"référence à {t[2:]}" if isinstance(t, str) and t.startswith("r:") else str(t)


NOM_TYPE = _NomsTypes({"e": "entier", "i": "entier_32", "l": "entier_64", "f": "flottant", "s": "flottant_32", "q": "logique",
                       "w": "entier_petuar", "x": "flottant_petuar", "p": "point"})
TAS_DEBUT, TAS_FIN, TAS_POINTEUR = 0x800000, 0xDFFFF0, 0xDFFFF8   # étage 3 : le tas (nouveau, nouveau_de)


def est_ref(t):
    return isinstance(t, str) and t.startswith("r:")

# Logique à quatre valeurs (Belnap) : un quit = deux bits de preuve, v (bit 1 : preuve du vrai) et f (bit 0 : preuve du faux).
LOGIQUES = {"inconnu": 0, "faux": 1, "vrai": 2, "variable": 3}
NOM_LOGIQUE = {v: k for k, v in LOGIQUES.items()}
OPS_LOGIQUES = {"et4": 2, "ou4": 2, "non4": 1, "anti": 1, "fusion": 2, "consensus": 2}
BITS_V, BITS_F = 0xAAAAAAAAAAAAAAAA, 0x5555555555555555
RANGES = ("quits", "logique")      # tableaux rangés 32 par mot
QPM, QSH = 64, 6                   # quits par mot (le mot de Lugus entier : 128 bits), et son logarithme
VECTORISER = True                  # réécrire les boucles élément par élément en boucles de 32 éléments d'un coup
SIGNE = 1 << (MASK.bit_length() - 1)


def regler_largeur(large):
    """0.833 : la largeur de l'entier par défaut du programme compilé : 128 bits (Lugus), ou 64 avec « dunon; » (le
    passage au graphique : Taranis compte en 64, le C++ de référence aussi). Chaque compilation repart de 128."""
    global ENTIER_LARGE, MASK, SIGNE
    ENTIER_LARGE = large
    MASK = (1 << 128) - 1 if large else (1 << 64) - 1
    SIGNE = 1 << (MASK.bit_length() - 1)


def contient_appel(e):
    if isinstance(e, tuple):
        return (bool(e) and e[0] == "appel") or any(contient_appel(x) for x in e[1:])
    if isinstance(e, list):
        return any(contient_appel(x) for x in e)
    return False


class Fonction:
    def __init__(self, nom, params, corps, ligne, ptypes=None, rtype="e"):
        self.nom, self.params, self.corps, self.ligne = nom, params, corps, ligne
        self.ptypes = ptypes or ["e"] * len(params)
        self.rtype = rtype


# ------------------------------------------------------------------------------------------------ les unités physiques
# Dans une réaction, un nombre peut porter son unité (« 9.81 m/s² », « 30 °/s », « 2 km ») ; le compilateur suit les
# unités le long des liaisons et refuse d'additionner des mètres et des secondes. La valeur est rangée dans l'unité de
# base (2 km devient 2000, en mètres) ; à l'exécution, plus rien ne reste des unités : leur vérification ne coûte rien.
BASES = ("kg", "m", "s", "A", "K", "mol", "cd", "°")
UNITES = {   # symbole -> (facteur vers la base, {base: exposant})
    "m": (1, {"m": 1}), "kg": (1, {"kg": 1}), "s": (1, {"s": 1}), "A": (1, {"A": 1}), "K": (1, {"K": 1}),
    "mol": (1, {"mol": 1}), "cd": (1, {"cd": 1}), "°": (1, {"°": 1}),
    "km": (1000, {"m": 1}), "cm": (0.01, {"m": 1}), "mm": (0.001, {"m": 1}), "g": (0.001, {"kg": 1}),
    "ms": (0.001, {"s": 1}), "min": (60, {"s": 1}), "h": (3600, {"s": 1}),
    "N": (1, {"kg": 1, "m": 1, "s": -2}), "J": (1, {"kg": 1, "m": 2, "s": -2}), "W": (1, {"kg": 1, "m": 2, "s": -3}),
    "Pa": (1, {"kg": 1, "m": -1, "s": -2}), "Hz": (1, {"s": -1}), "C": (1, {"A": 1, "s": 1}),
    "V": (1, {"kg": 1, "m": 2, "s": -3, "A": -1}), "Ω": (1, {"kg": 1, "m": 2, "s": -3, "A": -2}),
}
EXPOSANTS = {"²": 2, "³": 3}
QUELCONQUE = None           # l'unité d'une valeur qu'on ne connaît pas (un appel de fonction ordinaire, le zéro) : tout lui va


def unite_texte(u):
    if u is QUELCONQUE:
        return "?"
    if not u:
        return "sans unité"
    haut = [b + ("" if u[b] == 1 else "²" if u[b] == 2 else "³" if u[b] == 3 else f"^{u[b]}") for b in BASES if u.get(b, 0) > 0]
    bas = [b + ("" if -u[b] == 1 else "²" if -u[b] == 2 else "³" if -u[b] == 3 else f"^{-u[b]}") for b in BASES if u.get(b, 0) < 0]
    return ("·".join(haut) or "1") + ("/" + "·".join(bas) if bas else "")


def unite_produit(a, b, signe=1):
    if a is QUELCONQUE or b is QUELCONQUE:
        return QUELCONQUE
    r = dict(a)
    for k, v in b.items():
        r[k] = r.get(k, 0) + signe * v
        if r[k] == 0:
            del r[k]
    return r


def symbole_unite(k, v):
    """(symbole, exposant) si le jeton commence une unité (m, s², km, °…), sinon None"""
    if k == "op" and v == "°":
        return "°", 1
    if k != "id":
        return None
    exp = 1
    while v and v[-1] in EXPOSANTS:
        exp *= EXPOSANTS[v[-1]]
        v = v[:-1]
    return (v, exp) if v in UNITES else None


# ------------------------------------------------------------------------------------------------ les souvenirs
# Le calcul incrémental : un atome lourd (l'appel d'une fonction pure du programme) garde le souvenir de sa dernière
# réaction, ses entrées et ce qu'il a donné, dans le cube 1 de l'étage 3 (@3[#1000000..#1FFFFFF] : le cube 0 garde le tas,
# les copies et le journal des hypothèses, qui commence à #F00000). Quand la réaction est rappelée avec
# les mêmes entrées pour lui, il ne réagit pas : il redonne son souvenir ; et ce qui en dépend voit les mêmes entrées.
SOUVENIRS = os.environ.get("VTX_SOUVENIRS", "1") != "0"     # VTX_SOUVENIRS=0 : sans (pour mesurer)
SOUVENIRS_DEBUT, SOUVENIRS_FIN = 0x1000000, 0x2000000
ENV_COURANT = 16777211       # 0.859n : @3[…] : la fermeture appelée (lue à l'entrée de sa fonction)
TYPES_BOITE = ("e", "i", "l", "f", "s", "x", "w", "p", "q", "t")   # 0.859n : __boite_lire_T, __boite_ecrire_T du prélude
TYPE_LITTERAL = {"fnombre": "f", "snombre": "s", "inombre": "i", "wnombre": "w", "xnombre": "x", "qnombre": "q",
                 "pnombre": "p", "etiq": "t"}   # 0.859n : le type d'une variable capturée déclarée sans type, d'après sa valeur écrite
ETAT_RESULTAT = 16777210     # 0.859n : @3[…] : l'état du dernier résultat d'une fonction à état (« : entier? »)
ERREUR_MESSAGE = 16777209    # 0.859t : @3[…] : la voie B : le message de l'erreur qui remonte (0 : pas d'erreur)
RESULTATS_DEBUT = 0x3000000  # @3[…] : les résultats d'une réaction après le premier (-> q, r), lus par l'atome qui l'appelle
SOUVENIR_BITS = 4
SOUVENIR_PLACES = 1 << SOUVENIR_BITS     # la colonne des souvenirs d'un atome : seize places
TYPES_SOUVENIR = {"e", "i", "l", "f", "s", "x", "w", "p"}
EFFETS_PURS = {"__rompre", "sortie", "afficher", "entrée", "lire_car", "ecrire_car", "__service", "ouvrir_lecture",
               "ouvrir_ecriture", "fermer", "fin_de", "bruit", "pile", "marquer_adn", "marquer_arn", "liberer_brin", "brin",
               "gemv", "tableau", "nouveau", "nouveau_de", "ecrire", "texte", "presenter", "presenter_cube", "ecran", "pixel"}
NOEUDS_IMPURS = {"appelv", "lire", "ecrire", "mem", "champ_ref", "ecrire_champ", "asm", "accord", "segments", "rangee_lire",
                 "rangee_ecrire", "hyp", "etiq"}


def est_pure(nom, fonctions, vus=None):
    """une fonction du programme qui ne lit ni n'écrit la mémoire et ne touche pas le monde (ni ce qu'elle appelle) :
    pour les mêmes entrées, elle donne toujours la même chose"""
    vus = vus if vus is not None else set()
    if nom in vus:
        return True
    vus.add(nom)
    f = fonctions.get(nom)
    if f is None:
        return False
    m = getattr(f, "molecule", None)
    corps = [(a.quoi if a.genre != "pont" else None) for a in m.atomes] if m is not None else f.corps
    if m is not None and any(a.genre == "pont" or a.genre == "garder" or (a.genre == "chaque" and (a.quoi[0] is None or a.quoi[3] is None))
                             for a in m.atomes):
        return False                      # un pont touche le monde ; un tableau neuf ou lu passe par le tas
    ok = [True]

    def voir(n):
        if not ok[0]:
            return
        if isinstance(n, list):
            for x in n:
                voir(x)
            return
        if not isinstance(n, tuple) or not n:
            return
        if isinstance(n[0], str):
            if n[0] in NOEUDS_IMPURS:
                ok[0] = False
                return
            if n[0] == "appel" and len(n) > 2 and isinstance(n[1], str):
                if n[1] in EFFETS_PURS or (n[1] not in INTEGRES and n[1] not in OPS_LOGIQUES
                                           and not est_pure(n[1], fonctions, vus)):
                    ok[0] = False
                    return
        for x in n[1:] if isinstance(n[0], str) else n:
            if isinstance(x, (tuple, list)):
                voir(x)
    voir(corps)
    return ok[0]


def est_lourde(nom, fonctions, vus=None):
    """une fonction qui fait une boucle (pour, tantque), ou qui s'appelle elle-même, ou qui appelle une fonction lourde"""
    vus = vus if vus is not None else set()
    if nom in vus:
        return True                       # la récursion
    vus = vus | {nom}
    f = fonctions.get(nom)
    if f is None:
        return False
    m = getattr(f, "molecule", None)
    corps = [a.quoi for a in m.atomes] + [("chaque",) for a in m.atomes if a.genre in ("chaque", "garder")] if m is not None else f.corps
    trouve = [False]

    def voir(n):
        if trouve[0] or not isinstance(n, (tuple, list)) or not n:
            return
        if isinstance(n, tuple) and isinstance(n[0], str):
            if n[0] in ("pour", "tantque", "segments", "chaque"):
                trouve[0] = True
                return
            if n[0] == "appel" and isinstance(n[1], str) and n[1] in fonctions and est_lourde(n[1], fonctions, vus):
                trouve[0] = True
                return
        for x in (n[1:] if isinstance(n, tuple) and isinstance(n[0], str) else n):
            voir(x)
    voir(corps)
    return trouve[0]


# ------------------------------------------------------------------------------------------------ la provenance
# « pourquoi cette valeur vaut 42 ? » : compilé avec PROVENANCE, chaque réaction range, avant de rendre, la dernière valeur
# de chacune de ses liaisons dans le cube 2 de l'étage 3 (trois cases : la valeur, le nombre de réactions, 1 si elle est
# là ou 0 si sa branche n'a pas réagi) ; « vtx128.py pourquoi » remonte ensuite les atomes jusqu'aux constantes.
PROVENANCE = False
PROVENANCE_DEBUT = 0x2000000
PROVENANCE_PLACE = [PROVENANCE_DEBUT]


def valeur_affichee(v, t):
    """une valeur rangée (un mot) écrite selon son type"""
    v &= (1 << 128) - 1
    if t == "x":
        et, fr = petuar_valeur(v)
        return {0: "inconnu", 3: "variable"}.get(et, "?") if fr is None else f"{float(fr):.15g}"
    if t == "f":
        from qflot import Q64 as _Q64
        try:
            return f"{float(_Q64.valeur(v & ((1 << 64) - 1))):.15g}"
        except (TypeError, ValueError, OverflowError):
            return f"#{v:016X}"
    if t == "q":
        return ["inconnu", "faux", "vrai", "variable"][v & 3]
    if t == "p":
        return f"#{v:032X}"
    v64 = v & ((1 << 64) - 1) if t in ("e", "i", "l", None) else v
    if t in ("e", None) and v64 >> 63:
        return f"{v64} ({v64 - (1 << 64)})"
    return str(v64)


def pourquoi(mol, liaison, memoire, prefixe="", vus=None, sortie=None):
    """l'arbre de provenance d'une liaison : l'atome qui la donne, ses entrées, jusqu'aux constantes et aux entrées de la
    réaction"""
    sortie = sortie if sortie is not None else []
    vus = vus if vus is not None else set()
    types = getattr(mol, "vtypes", {})
    unites = getattr(mol, "unites", None) or {}

    def avec_unite(v, nom):
        u = unites.get(nom)
        return v if not u else f"{v} {unite_texte(u)}"
    if liaison in mol.params:
        b = mol.traces[liaison]
        vu = f" = {avec_unite(valeur_affichee(memoire(b), types.get(liaison)), liaison)}" if memoire(b + 2) else ""
        sortie.append(f"{prefixe}{liaison}{vu}   ← une entrée de la réaction {mol.nom}")
        return sortie
    a = mol.donne[liaison]
    base = mol.traces[liaison]
    val, nb, la = memoire(base), memoire(base + 1), memoire(base + 2)
    el = dict(mol.elements()).get(a.nom_affiche(), "?")
    if nb == 0:
        quoi = "jamais calculée"
    elif la == 0:
        quoi = f"porte faux (sa branche n'a pas réagi ; la valeur calculée : {valeur_affichee(val, types.get(liaison))})"
    elif la == 3:
        quoi = f"variable (une erreur, une division par zéro, non réparée ; la valeur calculée : {valeur_affichee(val, types.get(liaison))})"
    else:
        quoi = f"= {avec_unite(valeur_affichee(val, types.get(liaison)), liaison)}"
    appels = memoire(mol.trace_appels)
    if liaison in getattr(mol, "au_souvenir", ()):
        fois = f", souvenir : réagi {nb} fois sur {appels} appels"
    else:
        fois = "" if nb <= 1 else f", réagi {nb} fois"
    nom = f"{a.nom} : " if a.nom else ""
    sortie.append(f"{prefixe}{liaison} {quoi}   ← {nom}{a.texte}   (ligne {a.ligne}, {el}{fois})")
    if liaison in vus:
        sortie[-1] += "   [vu plus haut]"
        return sortie
    vus.add(liaison)
    for e in a.entrees:
        pourquoi(mol, e, memoire, prefixe + "    ", vus, sortie)
    return sortie


REACTIONS = {}          # nom -> Molecule : la dernière compilation (pour le rapport « molecule »)
MASSE_ATOME = {"H": 1, "C": 12, "N": 14, "O": 16}
ELEMENT_VALENCE = {1: "H", 2: "O", 3: "N", 4: "C"}


def variables_de(e, acc):
    """Les noms lus par une expression."""
    if isinstance(e, tuple):
        if len(e) >= 2 and e[0] == "var" and isinstance(e[1], str):
            acc.append(e[1])
        for x in (e[1:] if e and isinstance(e[0], str) else e):
            variables_de(x, acc)
    elif isinstance(e, list):
        for x in e:
            variables_de(x, acc)
    return acc


class Atome:
    def __init__(self, nom, genre, quoi, sorties, ligne):
        self.nom, self.genre, self.quoi, self.sorties, self.ligne = nom, genre, quoi, sorties, ligne
        self.entrees = []
        self.vague = 0
        self.apres = []           # les atomes (par leur nom) qui doivent avoir réagi avant celui-ci
        self.avant = []           # les mêmes, et ceux que le compilateur ajoute (deux ponts sur la même chose)

    def cibles(self):
        """ce que touche un atome hors de ses liaisons : [(genre, étage, adresse)] ; vide pour un atome pur. Une
        lecture du cube (@2[5]) compte : elle doit venir après le pont qui écrit la même case."""
        c = []
        lectures = []

        def voir(n):
            if isinstance(n, tuple) and n and n[0] in ("mem", "lire") and len(n) > 2:
                lectures.append(n)
            if isinstance(n, (tuple, list)):
                for x in (n[1:] if isinstance(n, tuple) and n and isinstance(n[0], str) else n):
                    voir(x)
        voir(self.quoi if self.genre != "pont" else self.quoi[0])
        for m in lectures:
            et = m[1] if isinstance(m[1], int) else None
            c.append(("cube", et, m[2][1] if isinstance(m[2], tuple) and m[2][0] == "nombre" and et is not None else None))
        if self.genre == "pont":
            m = self.quoi[1]
            et = m[1] if isinstance(m[1], int) else None
            c.append(("cube", et, m[2][1] if m[2][0] == "nombre" and et is not None else None))
        elif self.genre == "calcul" and not self.sorties and self.quoi[0] == "appel":
            n = self.quoi[1]
            c.append(("ecran", None, None) if n in ("afficher", "ecrire", "texte", "ecrire_car")
                     else ("sortie", None, None) if n == "sortie" else ("monde", None, None))
        return c

    def nom_affiche(self):
        return self.nom or f"ligne {self.ligne}"


class Molecule:
    """Une réaction : ses atomes, leurs liaisons, leurs vagues, sa formule."""

    def __init__(self, nom, params, atomes, ligne, contrats=(), resultat=None):
        self.nom, self.params, self.atomes, self.ligne = nom, params, atomes, ligne
        self.contrats = list(contrats)
        self.resultat = resultat
        self.unites_entrees, self.unite_declaree, self.unites = {}, None, None
        donne = {}
        for a in atomes:
            if a.genre == "rendezvous" and len(a.sorties) != len(a.quoi):
                raise VtxError(f"ligne {a.ligne} : un rendez-vous de {len(a.quoi)} liaisons en donne autant ({len(a.sorties)} écrites)")
            if a.genre not in ("rendezvous",) and len(a.sorties) > 1 and not (a.genre == "calcul" and a.quoi[0] == "appel"):
                raise VtxError(f"ligne {a.ligne} : seul un rendez-vous (ou l'appel d'une réaction à plusieurs résultats) donne "
                               f"plusieurs liaisons")
            for s_ in a.sorties:
                if s_ in donne or s_ in params:
                    raise VtxError(f"ligne {a.ligne} : la liaison « {s_} » est déjà donnée (ligne {donne[s_].ligne if s_ in donne else ligne})")
                donne[s_] = a
        self.donne = donne
        # les contrats : exige ne parle que des entrées (il est vérifié avant toute réaction) ; garantit, de ce que la
        # réaction donne (vérifié à la fin)
        for c in self.contrats:
            for v in variables_de(c[2], []):
                if c[1] == "exige" and v not in params:
                    raise VtxError(f"ligne {c[4]} : « exige » ne parle que des entrées de la réaction ({', '.join(params) or 'aucune'}) : "
                                   f"« {v} » n'en est pas une")
                if c[1] == "garantit" and v not in params and v not in donne and v != resultat:
                    raise VtxError(f"ligne {c[4]} : « garantit » parle de « {v} », qu'aucun atome ne donne")
        for a in atomes:
            lus = variables_de(a.quoi, [])
            if a.genre in ("chaque", "garder"):
                var_ = a.quoi[1] if a.genre == "chaque" else a.quoi[0]
                if var_ in donne or var_ in params:
                    raise VtxError(f"ligne {a.ligne} : la variable de « {'pour chaque' if a.genre == 'chaque' else 'garder'} » ({var_}) "
                                   f"porte le nom d'une liaison")
                lus = [v for v in lus if v != var_]
            a.entrees = []
            for v in lus:
                if v in donne or v in params:
                    if v not in a.entrees:
                        a.entrees.append(v)
        # l'ordre des ponts : ils réagissent ensemble, sauf deux atomes qui touchent la même chose (la même case du cube,
        # l'écran, la sortie) : le second attend le premier (dans l'ordre des lignes) ; et ce que le programme écrit
        # (« apres nom »)
        noms = {a.nom: a for a in atomes if a.nom}
        for a in atomes:
            for n in a.apres:
                if n not in noms:
                    raise VtxError(f"ligne {a.ligne} : « apres {n} » : aucun atome ne s'appelle {n}")
                a.avant.append(noms[n])
        def attend(a, b, vus=None):
            """a attend-il b (directement ou de proche en proche, par les ordres et les liaisons) ?"""
            vus = vus if vus is not None else set()
            if id(a) in vus:
                return False
            vus.add(id(a))
            prec = list(a.avant) + [donne[e] for e in a.entrees if e in donne]
            return any(p is b or attend(p, b, vus) for p in prec)

        def heurte(ca, cb):
            if ca[0] == "monde" or cb[0] == "monde":
                return True
            if ca[0] != cb[0]:
                return False
            if ca[0] != "cube":
                return True
            if ca[1] is None or cb[1] is None:
                return True
            return ca[1] == cb[1] and (ca[2] is None or cb[2] is None or ca[2] == cb[2])

        effets = [a for a in sorted(atomes, key=lambda x: x.ligne) if a.cibles()]
        for i, a in enumerate(effets):
            for b in effets[:i]:
                conflit = any(heurte(x, y) for x in a.cibles() for y in b.cibles())
                # dans l'ordre des lignes, sauf si l'ordre écrit (apres) ou les liaisons disent le contraire
                if conflit and b not in a.avant and not attend(b, a):
                    a.avant.append(b)
        # les vagues : un atome réagit quand toutes ses liaisons d'entrée sont arrivées (et ceux qu'il attend)
        restants, faits, vague = list(atomes), set(params), 0
        reagis = set()
        self.vagues = []
        while restants:
            prets = [a for a in restants if all(e in faits for e in a.entrees) and all(id(b) in reagis for b in a.avant)]
            if not prets:
                bloque = restants[0]
                manque = [e for e in bloque.entrees if e not in faits] or [b.nom_affiche() for b in bloque.avant]
                raise VtxError(f"ligne {bloque.ligne} : la liaison « {manque[0]} » revient sur elle-même (un cycle) : une "
                               f"réaction n'a pas de cycle sans « cycle » écrit")
            vague += 1
            for a in prets:
                a.vague = vague
                reagis.add(id(a))
            self.vagues.append(prets)
            faits |= {s_ for a in prets for s_ in a.sorties}
            restants = [a for a in restants if a not in prets]
        # les copies implicites : une liaison lue par plusieurs atomes
        lecteurs = {}
        for a in atomes:
            for e in a.entrees:
                lecteurs[e] = lecteurs.get(e, 0) + 1
        self.copies = {e: n for e, n in lecteurs.items() if n > 1}

    CONVERSIONS = {"flottant", "flottant_64", "flottant_32", "flottant_petuar", "flottant_128", "entier", "entier_32",
                   "entier_128", "entier_petuar", "arrondi", "plancher", "plafond", "abs", "valeur_absolue"}

    def verifier_unites(self, molecules, en_cours=None):
        """Suit les unités le long des liaisons, vague après vague ; refuse ce qui ne s'accorde pas ; puis efface les
        unités des expressions (à l'exécution, il n'en reste rien)."""
        if getattr(self, "unites", None) is not None:
            return
        en_cours = en_cours or set()
        if self.nom in en_cours:            # une réaction qui s'appelle elle-même : son unité est celle déclarée
            return
        en_cours.add(self.nom)
        env = {p: self.unites_entrees.get(p, QUELCONQUE) for p in self.params}

        def des(x):
            return "des nombres sans unité" if x == {} else f"des {unite_texte(x)}"

        def accord(a, b, quoi, l):
            if a is not QUELCONQUE and b is not QUELCONQUE and a != b:
                raise VtxError(f"ligne {l} : « {quoi} » entre {des(a)} et {des(b)} : les unités ne s'accordent pas")
            return b if a is QUELCONQUE else a

        def u(e, l):
            if not isinstance(e, tuple) or not e:
                return QUELCONQUE
            g = e[0]
            if g in ("nombre", "fnombre", "xnombre"):
                zero = {"nombre": 0, "fnombre": bits_quaternaire(Q64, "0.0", l), "xnombre": bits_petuar_decimal("0.0", l)}[g]
                return QUELCONQUE if e[1] in (0, zero) else {}
            if g == "unite":
                return e[2]
            if g == "var":
                return env.get(e[1], QUELCONQUE)
            if g == "bin":
                op, a, b = e[1], u(e[2], l), u(e[3], l)
                if op in ("+", "-"):
                    return accord(a, b, op, l)
                if op in ("*",):
                    return unite_produit(a, b)
                if op in ("/", "./"):
                    return unite_produit(a, b, -1)
                if op in ("%", ".%"):
                    accord(a, b, "%", l)
                    return a
                if op in ("<", ">", "<=", ">=", "==", "!=", ".<", ".>", ".<=", ".>="):
                    accord(a, b, op, l)
                    return {}
                if op in ("&&", "||"):
                    return {}
                return QUELCONQUE
            if g == "appel":
                nom, args = e[1], e[2]
                ua = [u(x, l) for x in args]
                if nom in molecules and nom != self.nom:
                    m = molecules[nom]
                    m.verifier_unites(molecules, en_cours)
                    for p, x in zip(m.params, ua):
                        if p in m.unites_entrees and x is not QUELCONQUE and x != m.unites_entrees[p]:
                            raise VtxError(f"ligne {l} : « {nom} » attend des {unite_texte(m.unites_entrees[p])} pour {p}, "
                                           f"et reçoit des {unite_texte(x)}")
                    return m.unite_resultat
                if nom in self.CONVERSIONS and len(ua) == 1:
                    return ua[0]
                if nom in ("min", "max") and len(ua) == 2:
                    return accord(ua[0], ua[1], nom, l)
                if nom == "racine" and len(ua) == 1 and ua[0] is not QUELCONQUE:
                    if any(v % 2 for v in ua[0].values()):
                        raise VtxError(f"ligne {l} : la racine de {unite_texte(ua[0])} ne tombe pas juste (un exposant impair)")
                    return {k: v // 2 for k, v in ua[0].items()}
                return QUELCONQUE
            for x in e[1:]:
                if isinstance(x, (tuple, list)):
                    for y in (x if isinstance(x, list) else [x]):
                        u(y, l)
            return QUELCONQUE

        for vague in self.vagues:
            for a in vague:
                l = a.ligne
                if a.genre == "calcul":
                    sorties = [u(a.quoi, l)] + [QUELCONQUE] * (len(a.sorties) - 1)
                elif a.genre == "si":
                    cond, x, y = a.quoi
                    u(cond, l)
                    ux = u(x, l)
                    sorties = [accord(ux, u(y, l), "si … sinon", l) if y is not None else ux]
                elif a.genre == "rendezvous":
                    sorties = [u(x, l) for x in a.quoi]
                elif a.genre == "chaque":
                    red, var, a_, b_, corps_ = a.quoi
                    env[var] = {}
                    uc = u(corps_, l)
                    sorties = [uc if red is not None else QUELCONQUE]     # un tableau : son unité n'est pas suivie
                    del env[var]
                elif a.genre == "garder":
                    env[a.quoi[0]] = {}
                    u(a.quoi[2], l)
                    sorties = [QUELCONQUE]
                    del env[a.quoi[0]]
                elif a.genre == "pont":
                    sorties = [u(a.quoi[0], l)]
                elif a.genre == "reparer":
                    sorties = [accord(u(a.quoi[0], l), u(a.quoi[1], l), "reparer … par", l)]
                elif a.genre == "selon":
                    e_, cas_, autre_, _ = a.quoi
                    u(e_, l)
                    valeurs = [v for _, v in cas_] + ([autre_] if autre_ is not None else [])
                    uv = u(valeurs[0], l)
                    for v in valeurs[1:]:
                        uv = accord(uv, u(v, l), "selon", l)
                    sorties = [uv]
                else:
                    sorties = [QUELCONQUE]
                for s_, us in zip(a.sorties, sorties):
                    dec = getattr(a, "unites_declarees", {}).get(s_)
                    if dec is not None and us is not QUELCONQUE and us != dec:
                        raise VtxError(f"ligne {l} : la liaison « {s_} » est déclarée en {unite_texte(dec)}, et porte des "
                                       f"{unite_texte(us)}")
                    env[s_] = dec if dec is not None else us
        for c in self.contrats:
            u(c[2], c[4])
        self.unites = env
        if self.resultat is not None:
            r = env.get(self.resultat, QUELCONQUE)
            if self.unite_declaree is not None and r is not QUELCONQUE and r != self.unite_declaree:
                raise VtxError(f"ligne {self.ligne} : la réaction {self.nom} rend des {unite_texte(self.unite_declaree)} "
                               f"(déclaré), et son résultat porte des {unite_texte(r)}")
            self.unite_resultat = self.unite_declaree if self.unite_declaree is not None else r
        else:
            self.unite_resultat = QUELCONQUE
        # à l'exécution, plus rien ne reste des unités

        def effacer(e):
            if isinstance(e, list):
                return [effacer(x) for x in e]
            if not isinstance(e, tuple) or not e:
                return e
            if e[0] == "unite":
                return effacer(e[1])
            return tuple(effacer(x) if isinstance(x, (tuple, list)) else x for x in e)
        for a in self.atomes:
            a.quoi = effacer(a.quoi)
        self.contrats = [c[:2] + (effacer(c[2]),) + c[3:] for c in self.contrats]

    def elements(self):
        """(atome ou copie, élément) d'après la valence : 1 H, 2 O, 3 N, 4 C ; au-delà, une chaîne de C"""
        el = []
        for a in self.atomes:
            v = len(a.entrees) + len(a.sorties)
            el.append((a.nom_affiche(), ELEMENT_VALENCE.get(max(1, v), "C" * ((v + 1) // 2))))
        for e, n in self.copies.items():
            el.append((f"copie de {e}", ELEMENT_VALENCE.get(1 + n, "C" * ((n + 2) // 2))))
        return el

    def formule(self):
        compte = {"C": 0, "H": 0, "N": 0, "O": 0}
        for _, el in self.elements():
            for c in el:
                compte[c] += 1
        indice = lambda k: "" if k == 1 else str(k).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))  # noqa: E731
        f = "".join(e + indice(compte[e]) for e in "CHNO" if compte[e])
        return f, sum(MASSE_ATOME[e] * k for e, k in compte.items())

    def corps(self, resultat, rtype="e"):
        """La fonction ordinaire : les atomes dans l'ordre des vagues. Une liaison qui peut porter « faux » (un si sans
        sinon, et ce qui en dépend) a son drapeau __ok ; les atomes qui touchent le monde ne réagissent que s'il est vrai."""
        st = []
        ok = {}                      # liaison -> nom de son drapeau, si elle peut porter faux
        err = {}                     # liaison -> nom de son drapeau d'erreur (0 : aucune ; k : la cause numéro k)
        self.causes = []             # les causes d'erreur (k = 1, 2…) : le message de chacune
        n_err = [0]
        if PROVENANCE:
            # trois cases par liaison (la valeur, le nombre de réactions, présente ou non), une pour les appels
            self.traces = {}
            self.trace_appels = PROVENANCE_PLACE[0]
            PROVENANCE_PLACE[0] += 1
            for nom_ in list(self.params) + [s_ for a in self.atomes for s_ in a.sorties]:
                self.traces[nom_] = PROVENANCE_PLACE[0]
                PROVENANCE_PLACE[0] += 3
        self.au_souvenir = set()

        def verifier(c, garde=None):
            """si la condition est fausse : le message, puis la machine s'arrête"""
            _, _, cond, msg, l, _ = c
            rompu = [("expr", ("appel", "afficher", [msg], l), l), ("expr", ("appel", "__rompre", [], l), l)]
            test = ("si", cond, [], rompu, l)
            return test if garde is None else ("si", ("bin", "!=", garde, ("nombre", 0)), [test], None, l)
        for c in self.contrats:
            if c[1] == "exige":
                st.append(verifier(c))
        def appelle(e):
            """l'expression appelle-t-elle une fonction du programme (un atome lourd) ?"""
            trouve = []

            def voir(n):
                if isinstance(n, tuple) and n and n[0] == "appel" and isinstance(n[1], str) and n[1] in self.fonctions_connues:
                    trouve.append(n)
                if isinstance(n, (tuple, list)):
                    for x in (n[1:] if isinstance(n, tuple) and n and isinstance(n[0], str) else n):
                        voir(x)
            voir(e)
            return bool(trouve)

        # les erreurs (2.8) : une division (ou un reste) par zéro donne une liaison variable, avec sa cause ; elle se
        # propage le long des liaisons ; erreur(x) la regarde, « reparer x par v » la répare ; un atome qui touche le monde
        # (un effet, un pont) ou le résultat entier d'une réaction l'arrête, avec son message
        def non_nul(d):
            # une valeur écrite non nulle (le zéro d'un flottant a son état : 1 << 63 pour le flottant de 64 bits)
            return (d[0] in ("nombre", "inombre") and d[1] != 0 or d[0] == "snombre" and d[1] not in (0, 1 << 31)
                    or d[0] == "fnombre" and d[1] not in (0, 1 << 63) or d[0] == "xnombre" and d[1] not in (0, 1 << 127))

        def diviseurs(e, acc):
            if isinstance(e, tuple) and e and isinstance(e[0], str):
                if e[0] == "bin" and e[1] in ("/", "%") and not non_nul(e[3]):
                    acc.append((e[1], e[3]))
                for x in e[1:]:
                    diviseurs(x, acc)
            elif isinstance(e, (list, tuple)):
                for x in e:
                    diviseurs(x, acc)
            return acc

        def traites(e, acc):
            """les liaisons regardées par erreur(x) : l'atome traite leur erreur"""
            if isinstance(e, tuple) and e and isinstance(e[0], str):
                if e[0] == "appel" and e[1] == "erreur" and len(e[2]) == 1 and e[2][0][0] == "var":
                    acc.add(e[2][0][1])
                for x in e[1:]:
                    traites(x, acc)
            elif isinstance(e, (list, tuple)):
                for x in e:
                    traites(x, acc)
            return acc

        def sans_erreur(e):
            """erreur(x) devient « le drapeau de x n'est pas nul » (faux si x ne peut pas porter d'erreur)"""
            if isinstance(e, tuple) and e and isinstance(e[0], str):
                if e[0] == "appel" and e[1] == "erreur":
                    if len(e[2]) != 1 or e[2][0][0] != "var":
                        raise VtxError(f"ligne {e[3]} : erreur() regarde une liaison : erreur(x)")
                    x = e[2][0][1]
                    return ("bin", "!=", ("var", err[x], e[3]), ("nombre", 0)) if x in err else ("nombre", 0)
                return tuple(sans_erreur(x) if isinstance(x, (tuple, list)) else x for x in e)
            if isinstance(e, list):
                return [sans_erreur(x) for x in e]
            if isinstance(e, tuple):
                return tuple(sans_erreur(x) if isinstance(x, (tuple, list)) else x for x in e)
            return e

        def drapeau_err(nom_, lus, divs, a, l):
            """les instructions qui calculent le drapeau nom_ : la première erreur lue, sinon un diviseur nul"""
            out = [("soit", nom_, ("var", lus[0], l) if lus else ("nombre", 0), l, None)]
            for f in lus[1:]:
                out.append(("si", ("bin", "==", ("var", nom_, l), ("nombre", 0)), [("affecter", nom_, ("var", f, l), l)], None, l))
            for op, d in divs:
                self.causes.append(self.texte_de(f"erreur non réparée dans {self.nom} : {'division' if op == '/' else 'reste d’une division'} "
                                                 f"par zéro, ligne {l} ({a.texte})"))
                k = len(self.causes)
                out.append(("si", ("bin", "&&", ("bin", "==", ("var", nom_, l), ("nombre", 0)), ("bin", "==", d, ("nombre", 0))),
                            [("affecter", nom_, ("nombre", k), l)], None, l))
            return out

        def rompre_si(nom_, l):
            """si le drapeau nom_ porte une erreur : son message, puis la machine s'arrête"""
            corps_ = [("si", ("bin", "==", ("var", nom_, l), ("nombre", k)), [("expr", ("appel", "afficher", [m], l), l)], None, l)
                      for k, m in enumerate(self.causes, 1)]
            corps_.append(("expr", ("appel", "__rompre", [], l), l))
            return ("si", ("bin", "!=", ("var", nom_, l), ("nombre", 0)), corps_, None, l)

        def lus_err(e, a, sauf=()):
            vus = []
            for v in variables_de(e, []):
                if v in err and v not in sauf and err[v] not in vus:
                    vus.append(err[v])
            return vus

        frontiere = {}               # atome qui touche le monde -> l'instruction qui l'arrête sur une erreur
        for vague in self.vagues:
            for a in vague:
                l = a.ligne
                gardees = traites(a.quoi, set())
                if a.genre == "reparer":
                    x, v = a.quoi
                    fx, dx = lus_err(x, a), diviseurs(x, [])
                    if fx or dx:
                        n_err[0] += 1
                        tmp = f"__err{n_err[0]}"
                        st.extend(drapeau_err(tmp, fx, dx, a, l))
                        a.repare = tmp
                    else:
                        a.repare = None
                    fv, dv = lus_err(v, a), diviseurs(v, [])
                    if a.sorties and (fv or dv):
                        st.extend(drapeau_err(f"{a.sorties[0]}__err", fv, dv, a, l))
                        err[a.sorties[0]] = f"{a.sorties[0]}__err"
                    a.quoi = sans_erreur(a.quoi)
                    continue
                if a.genre == "rendezvous":
                    for s_, x in zip(a.sorties, a.quoi):
                        f_, d_ = lus_err(x, a, gardees), diviseurs(x, [])
                        if f_ or d_:
                            st.extend(drapeau_err(f"{s_}__err", f_, d_, a, l))
                            err[s_] = f"{s_}__err"
                    a.quoi = sans_erreur(a.quoi)
                    continue
                corps_q = (a.quoi[2], a.quoi[3]) if a.genre == "chaque" else a.quoi[1] if a.genre == "garder" else a.quoi
                f_ = lus_err(a.quoi, a, gardees)
                d_ = diviseurs(corps_q, [])
                touche = a.genre == "pont" or (a.genre == "calcul" and not a.sorties)
                if f_ or d_:
                    if touche:
                        n_err[0] += 1
                        tmp = f"__err{n_err[0]}"
                        frontiere[id(a)] = drapeau_err(tmp, f_, d_, a, l) + [rompre_si(tmp, l)]
                    elif a.sorties:
                        st.extend(drapeau_err(f"{a.sorties[0]}__err", f_, d_, a, l))
                        for s_ in a.sorties:
                            err[s_] = f"{a.sorties[0]}__err"
                a.quoi = sans_erreur(a.quoi)

            # les atomes lourds d'une même vague (des calculs qui appellent une fonction du programme) : marqués pour que
            # la forge les fasse réagir sur plusieurs cœurs ; hors de principal (qui ne réagit qu'une fois), ceux qui peuvent
            # garder un souvenir le gardent plutôt : rappelés avec les mêmes entrées, ils ne coûtent plus rien
            lourds = [a for a in vague if a.genre == "calcul" and len(a.sorties) == 1 and not any(e in ok for e in a.entrees)
                      and appelle(a.quoi)]
            # les souvenirs et les cœurs ensemble : quand plusieurs atomes lourds d'une vague gardent un souvenir, chacun
            # regarde d'abord le sien ; la forge fait réagir sur plusieurs cœurs ceux qui l'ont oublié (la machine
            # émulée, elle, les fait réagir l'un après l'autre : le code émis ne change pas)
            souv_vague = [a for a in lourds if self.souvenir_possible(a)] if len(lourds) >= 2 else []
            groupe_souv = [] if len(souv_vague) >= 2 else None
            if len(lourds) >= 2:
                lourds = [a for a in lourds if not self.souvenir_possible(a)]
            if len(lourds) >= 2:
                st.append(("bloc", [("soit", a.sorties[0], a.quoi, a.ligne, None) for a in lourds],
                           ("vague", [(a.sorties[0], a.quoi) for a in lourds])))
                vague = [a for a in vague if a not in lourds]
            for a in vague:
                l = a.ligne
                drapeaux = sorted({ok[e] for e in a.entrees if e in ok})
                garde = None
                if drapeaux:
                    garde = ("var", drapeaux[0], l)
                    for d in drapeaux[1:]:
                        garde = ("bin", "&", garde, ("var", d, l))
                if a.genre == "si":
                    cond, x, y = a.quoi
                    s_ = a.sorties[0] if a.sorties else None
                    if y is not None:
                        if s_:
                            st.append(("soit", s_, y, l, None))
                            st.append(("si", cond, [("affecter", s_, x, l)], None, l))
                    else:
                        d = f"{s_ or 'si'}__ok"
                        c = ("bin", "!=", cond, ("nombre", 0))
                        st.append(("soit", d, c if garde is None else ("bin", "&", garde, c), l, None))
                        if s_:
                            st.append(("soit", s_, x, l, None))
                            ok[s_] = d
                    if s_ and y is not None and garde is not None:
                        ok[s_] = drapeaux[0] if len(drapeaux) == 1 else self._drapeau(st, s_, garde, l)
                    continue
                if a.genre == "rendezvous":
                    for s_, x in zip(a.sorties, a.quoi):
                        st.append(("soit", s_, x, l, None))
                        if garde is not None:
                            ok[s_] = self._drapeau(st, s_, garde, l)
                    continue
                if a.genre == "garder":
                    # une copie de t (elle garde son genre : des flottants restent des flottants), où l'on range les cases
                    # retenues, puis sa longueur
                    var, t_, cond = a.quoi
                    s_ = a.sorties[0] if a.sorties else f"__garder{l}"
                    tt, kk, cc = f"{s_}__t", f"{s_}__k", f"{s_}__c"
                    v_ = lambda n: ("var", n, l)  # noqa: E731
                    st.extend([("soit", tt, t_, l, None), ("soit", s_, ("appel", "copie", [v_(tt)], l), l, None),
                               ("soit", cc, ("nombre", 0), l, None),
                               ("pour", kk, ("nombre", 0), ("appel", "longueur", [v_(tt)], l),
                                [("soit", var, Analyseur.element(v_(tt), v_(kk)), l, None, "chaque"),
                                 ("si", cond, [("ecrire", 3, Analyseur.element(v_(s_), v_(cc))[2], v_(var), l),
                                               ("affecter", cc, ("bin", "+", v_(cc), ("nombre", 1)), l)], None, l)], l, 1),
                               ("ecrire", 3, ("bin", "&", v_(s_), ("nombre", 16777215)), v_(cc), l)])
                    if garde is not None and a.sorties:
                        ok[s_] = self._drapeau(st, s_, garde, l)
                    continue
                if a.genre == "chaque" and (a.quoi[0] is None or a.quoi[3] is None):
                    red, var, a_, b_, corps_ = a.quoi
                    s_ = a.sorties[0] if a.sorties else f"__chaque{l}"
                    v_ = lambda n: ("var", n, l)  # noqa: E731
                    # le genre du tableau neuf : écrit sur sa liaison (-> t: flottant[]), sinon des entiers
                    ctor = "tableau_flottants" if getattr(a, "types_declares", {}).get(s_) == "F" else "tableau"
                    if red is None and b_ is not None:
                        # pour chaque i dans a..b : un tableau de b - a cases
                        sa, sn = f"{s_}__a", f"{s_}__n"
                        st.extend([("soit", sa, a_, l, None), ("soit", sn, ("nombre", 0), l, None),
                                   ("si", ("bin", ">", b_, v_(sa)), [("affecter", sn, ("bin", "-", b_, v_(sa)), l)], None, l),
                                   ("soit", s_, ("appel", ctor, [v_(sn)], l), l, None),
                                   ("pour", var, v_(sa), b_,
                                    [("ecrire", 3, Analyseur.element(v_(s_), ("bin", "-", v_(var), v_(sa)))[2], corps_, l)], l, 1)])
                    else:
                        tt, kk = f"{s_}__t", f"{s_}__k"
                        lire_x = ("soit", var, Analyseur.element(v_(tt), v_(kk)), l, None, "chaque")
                        if red is None:
                            # pour chaque x dans t : une case par case de t
                            corps_boucle = [lire_x, ("ecrire", 3, Analyseur.element(v_(s_), v_(kk))[2], corps_, l)]
                            debut = [("soit", tt, a_, l, None),
                                     ("soit", s_, ("appel", ctor, [("appel", "longueur", [v_(tt)], l)], l), l, None)]
                        else:
                            # somme (min, max) pour chaque x dans t : une liaison
                            init = {"somme": 0, "min": MASK, "max": 0}[red]
                            if red == "somme":
                                tour = [("affecter", s_, ("bin", "+", v_(s_), corps_), l)]
                            else:
                                tmp = f"{s_}__x"
                                tour = [("soit", tmp, corps_, l, None),
                                        ("si", ("bin", "<" if red == "min" else ">", v_(tmp), v_(s_)), [("affecter", s_, v_(tmp), l)], None, l)]
                            corps_boucle = [lire_x] + tour
                            debut = [("soit", s_, ("nombre", init), l, None), ("soit", tt, a_, l, None)]
                        st.extend(debut + [("pour", kk, ("nombre", 0), ("appel", "longueur", [v_(tt)], l), corps_boucle, l, 1)])
                    if garde is not None and a.sorties:
                        ok[s_] = self._drapeau(st, s_, garde, l)
                    continue
                if a.genre == "chaque":
                    red, var, a_, b_, corps_ = a.quoi
                    s_ = a.sorties[0] if a.sorties else f"__chaque{l}"
                    init = {"somme": 0, "min": MASK, "max": 0}[red]
                    tmp = f"{s_}__x"
                    if red == "somme":
                        tour = [("affecter", s_, ("bin", "+", ("var", s_, l), corps_), l)]
                    else:
                        cmp_ = "<" if red == "min" else ">"
                        tour = [("soit", tmp, corps_, l, None),
                                ("si", ("bin", cmp_, ("var", tmp, l), ("var", s_, l)), [("affecter", s_, ("var", tmp, l), l)], None, l)]
                    st.append(("bloc", [("soit", s_, ("nombre", init), l, None), ("pour", var, a_, b_, tour, l, 1)],
                               ("chaque", red, var, a_, b_, corps_, s_)))
                    if garde is not None and a.sorties:
                        ok[s_] = self._drapeau(st, s_, garde, l)
                    continue
                if a.genre == "selon":
                    # selon c { 1: x ; vrai: y ; autre: z } : la valeur de la première branche qui convient ; sans « autre »,
                    # quand aucune ne convient, la liaison porte faux
                    e_, cas_, autre_, logique_ = a.quoi
                    s_ = a.sorties[0] if a.sorties else f"__selon{l}"
                    tmp = f"{s_}__c"
                    st.append(("soit", tmp, e_, l, "q" if logique_ else None))

                    def condition(labs):
                        c_ = None
                        for lab in labs:
                            t_ = ("bin", "==", ("var", tmp, l), lab)
                            c_ = t_ if c_ is None else ("bin", "||", c_, t_)
                        return c_
                    st.append(("soit", s_, autre_ if autre_ is not None else cas_[0][1], l, None))
                    chaine = None
                    for labs, v in reversed(cas_):
                        chaine = [("si", condition(labs), [("affecter", s_, v, l)], chaine, l)]
                    st.extend(chaine or [])
                    if autre_ is None:
                        une = condition([lab for labs, _ in cas_ for lab in labs])
                        d = f"{s_}__ok"
                        c_ = ("bin", "!=", une, ("nombre", 0))
                        st.append(("soit", d, c_ if garde is None else ("bin", "&", garde, c_), l, None))
                        ok[s_] = d
                    elif garde is not None and a.sorties:
                        ok[s_] = self._drapeau(st, s_, garde, l)
                    continue
                if a.genre == "reparer":
                    x, v = a.quoi
                    if a.sorties:
                        st.append(("soit", a.sorties[0], x, l, None))
                        if a.repare is not None:
                            st.append(("si", ("bin", "!=", ("var", a.repare, l), ("nombre", 0)), [("affecter", a.sorties[0], v, l)], None, l))
                        if garde is not None:
                            ok[a.sorties[0]] = self._drapeau(st, a.sorties[0], garde, l)
                    continue
                if a.genre == "pont":
                    x, m = a.quoi
                    ecr = frontiere.get(id(a), []) + [("ecrire", m[1], m[2], x, l)]
                    if garde is None:
                        st.extend(ecr)
                    else:
                        st.append(("si", ("bin", "!=", garde, ("nombre", 0)), ecr, None, l))
                    for s_ in a.sorties:
                        st.append(("soit", s_, x, l, None))
                        if garde is not None:
                            ok[s_] = self._drapeau(st, s_, garde, l)
                    continue
                # un calcul
                if a.sorties and garde is None and self.souvenir_possible(a):
                    corps_s = self.souvenir(a)
                    if groupe_souv is not None and a in souv_vague:
                        groupe_souv.append(self.dernier_souvenir)
                        st.append(("bloc", corps_s, ("souvenirs", groupe_souv, len(groupe_souv) - 1)))
                    else:
                        st.extend(corps_s)
                    continue
                if len(a.sorties) > 1:
                    # l'appel d'une réaction à plusieurs résultats : le premier rendu, les autres lus dans @3[RESULTATS…]
                    f_ = self.fonctions.get(a.quoi[1])
                    n_res = len(getattr(f_, "resultats", []) or []) if f_ is not None else 0
                    if n_res < len(a.sorties):
                        raise VtxError(f"ligne {l} : « {a.quoi[1]} » rend {n_res or 1} résultat(s), et l'atome en attend "
                                       f"{len(a.sorties)}")
                    st.append(("soit", a.sorties[0], a.quoi, l, None))
                    for i, s_ in enumerate(a.sorties[1:], 1):
                        lu = ("lire", 3, ("nombre", RESULTATS_DEBUT + i - 1))
                        t_ = f_.rtypes[i]
                        if t_ in ("f", "x"):
                            lu = ("appel", "comme_flottant" if t_ == "f" else "comme_flottant_petuar", [lu], l)
                        elif t_ == "q":
                            lu = ("appel", "comme_logique", [lu], l)
                        elif t_ not in ("e", "i", "l"):
                            raise VtxError(f"ligne {l} : un résultat de genre {NOM_TYPE[t_]} après le premier : pas encore")
                        st.append(("soit", s_, lu, l, None))
                    if garde is not None:
                        for s_ in a.sorties:
                            ok[s_] = self._drapeau(st, s_, garde, l)
                elif a.sorties:
                    st.append(("soit", a.sorties[0], a.quoi, l, None))
                    if garde is not None:
                        ok[a.sorties[0]] = self._drapeau(st, a.sorties[0], garde, l)
                else:
                    ins = frontiere.get(id(a), []) + [("expr", a.quoi, l)]
                    if garde is None:
                        st.extend(ins)
                    else:
                        st.append(("si", ("bin", "!=", garde, ("nombre", 0)), ins, None, l))
        if PROVENANCE:
            # la provenance : la dernière valeur de chaque liaison, le nombre de réactions (un atome à souvenir le compte
            # lui-même, quand il réagit vraiment), et si elle porte faux
            l = self.ligne
            plus_un = lambda b: ("ecrire", 3, ("nombre", b), ("bin", "+", ("lire", 3, ("nombre", b)), ("nombre", 1)), l)  # noqa: E731
            st.append(plus_un(self.trace_appels))
            for p_ in self.params:
                st.append(("ecrire", 3, ("nombre", self.traces[p_]), ("var", p_, l), l))
                st.append(("ecrire", 3, ("nombre", self.traces[p_] + 2), ("nombre", 1), l))
            for a in self.atomes:
                for s_ in a.sorties:
                    base = self.traces[s_]
                    st.append(("ecrire", 3, ("nombre", base), ("var", s_, l), l))
                    if s_ not in self.au_souvenir:
                        st.append(plus_un(base + 1))
                    st.append(("ecrire", 3, ("nombre", base + 2), ("var", ok[s_], l) if s_ in ok else ("nombre", 1), l))
                    if s_ in err:
                        # une erreur : la liaison est variable (3)
                        st.append(("si", ("bin", "!=", ("var", err[s_], l), ("nombre", 0)),
                                   [("ecrire", 3, ("nombre", base + 2), ("nombre", 3), l)], None, l))
        for c in self.contrats:
            if c[1] == "garantit":
                # une liaison qui porte faux (la branche n'a pas réagi) ne promet rien : vérifié seulement si elle est là
                drapeaux = sorted({ok[v] for v in variables_de(c[2], []) if v in ok})
                garde = None
                for d in drapeaux:
                    garde = ("var", d, c[4]) if garde is None else ("bin", "&", garde, ("var", d, c[4]))
                # une liaison qui porte une erreur ne promet rien non plus
                for f in sorted({err[v] for v in variables_de(c[2], []) if v in err}):
                    t = ("bin", "==", ("var", f, c[4]), ("nombre", 0))
                    garde = t if garde is None else ("bin", "&", garde, t)
                st.append(verifier(c, garde))
        for i, r_ in enumerate(getattr(self, "resultats", [])[1:], 1):
            # les résultats après le premier : rangés dans @3[RESULTATS…], avec la même règle que le premier (une logique
            # rend faux, un flottant inconnu ; une erreur : variable, ou l'arrêt pour un entier)
            l = self.ligne
            if r_ not in self.donne and r_ not in self.params:
                raise VtxError(f"ligne {l} : la réaction rend « {r_} », qu'aucun atome ne donne")
            t_ = self.rtypes[i]
            case = ("nombre", RESULTATS_DEBUT + i - 1)
            st.append(("ecrire", 3, case, ("var", r_, l), l))
            if r_ in ok:
                absent = {"q": ("qnombre", 1), "f": ("fnombre", 0), "s": ("snombre", 0), "x": ("xnombre", 0)}.get(t_)
                if absent is None:
                    raise VtxError(f"ligne {l} : la réaction rend « {r_} », qui peut porter faux (sa branche peut ne pas réagir) ; "
                                   f"un {NOM_TYPE[t_]} ne sait pas le dire : écrivez un sinon, ou rendez une logique (faux) ou un "
                                   f"flottant (inconnu)")
                st.append(("si", ("bin", "==", ("var", ok[r_], l), ("nombre", 0)), [("ecrire", 3, case, absent, l)], None, l))
            if r_ in err:
                variable = {"q": ("qnombre", 3), "f": ("fnombre", 3 << 62), "s": ("snombre", 3 << 30),
                            "x": ("xnombre", 3 << 126)}.get(t_)
                if variable is None:
                    st.append(rompre_si(err[r_], l))
                else:
                    st.append(("si", ("bin", "!=", ("var", err[r_], l), ("nombre", 0)), [("ecrire", 3, case, variable, l)], None, l))
        if resultat is not None:
            if resultat not in self.donne and resultat not in self.params:
                raise VtxError(f"ligne {self.ligne} : la réaction rend « {resultat} », qu'aucun atome ne donne")
            l = self.ligne
            if resultat in err:
                # le résultat porte une erreur : un flottant ou une logique rendent variable ; un entier ne sait pas le dire,
                # la machine s'arrête avec le message
                variable = {"q": ("qnombre", 3), "f": ("fnombre", 3 << 62), "s": ("snombre", 3 << 30),
                            "x": ("xnombre", 3 << 126)}.get(rtype)
                if variable is None:
                    st.append(rompre_si(err[resultat], l))
                else:
                    st.append(("si", ("bin", "!=", ("var", err[resultat], l), ("nombre", 0)), [("retour", variable, l)], None, l))
            if resultat in ok:
                # le résultat peut porter faux (sa branche n'a pas réagi) : la réaction le dit avec son type, une logique
                # rend faux, un flottant rend inconnu (la valeur n'est jamais arrivée, 2.8) ; un entier ne sait pas le dire
                absent = {"q": ("qnombre", 1), "f": ("fnombre", 0), "s": ("snombre", 0), "x": ("xnombre", 0)}.get(rtype)
                if absent is None:
                    raise VtxError(f"ligne {l} : la réaction rend « {resultat} », qui peut porter faux (sa branche peut ne "
                                   f"pas réagir) ; un {NOM_TYPE[rtype]} ne sait pas le dire : écrivez un sinon, ou rendez "
                                   f"une logique (faux) ou un flottant (inconnu)")
                st.append(("si", ("bin", "!=", ("var", ok[resultat], l), ("nombre", 0)),
                           [("retour", ("var", resultat, l), l)], None, l))
                st.append(("retour", absent, l))
            else:
                st.append(("retour", ("var", resultat, l), l))
        return st

    def souvenir_possible(self, a):
        """un atome lourd : l'appel d'une fonction pure du programme, aux entrées et au résultat d'un type rangé en un mot"""
        q = a.quoi
        if not SOUVENIRS or q[0] != "appel" or not isinstance(q[1], str) or q[1] not in getattr(self, "fonctions", {}) \
                or len(a.sorties) != 1:
            return False
        f = self.fonctions[q[1]]
        if self.nom == "principal" or not est_lourde(f.nom, self.fonctions):
            return False                  # principal ne réagit qu'une fois ; une fonction sans boucle coûte moins que son souvenir
        if f.nom == self.nom or len(q[2]) != len(f.params) or f.rtype not in TYPES_SOUVENIR \
                or any(t not in TYPES_SOUVENIR for t in f.ptypes):
            return False
        if self.souvenir_place + SOUVENIR_PLACES * (len(f.params) + 2) > SOUVENIRS_FIN:
            return False
        return est_pure(f.nom, self.fonctions)

    def souvenir(self, a):
        """La colonne des souvenirs de l'atome (comme Fischer : la colonne est l'atome, l'empreinte des entrées choisit la
        place, et la place miroir sert de second choix, comme la pièce du puzzle qui essaie l'autre sens). Les entrées
        sont converties comme pour l'appel ; si l'une des deux places garde ces entrées, le résultat est relu ; sinon
        l'atome réagit, et son souvenir est rangé à la première place libre des deux (ou à la première, qu'il remplace)."""
        _, nom, args, lc = a.quoi
        f = self.fonctions[nom]
        l, s_ = a.ligne, a.sorties[0]
        n = len(args)
        large = n + 2                                 # une place : la validité, les entrées, le résultat
        base = self.souvenir_place
        self.souvenir_place += SOUVENIR_PLACES * large
        self.souvenirs = getattr(self, "souvenirs", []) + [(a.nom_affiche(), base)]
        nom_p, nom_q, nom_t = f"__souv{base}_p", f"__souv{base}_q", f"__souv{base}_t"

        def case(place, k):
            return ("lire", 3, ("bin", "+", ("var", place, l), ("nombre", k)))

        def relu(t, place, k):
            lecture = {"i": "entier_32", "l": "entier_64", "f": "comme_flottant", "s": "comme_flottant_32", "x": "comme_flottant_petuar",
                       "p": "comme_point"}
            return ("appel", lecture[t], [case(place, k)], l) if t in lecture else case(place, k)

        def egal(t, x, y):
            if t in ("f", "s", "x", "p"):      # les bits : -0 n'est pas +0, et NaN redonne son souvenir
                return ("bin", "==", ("appel", "bits", [x], l), ("appel", "bits", [y], l))
            return ("bin", "==", x, y)

        def empreinte(t, x):
            """64 bits de l'entrée, pour l'empreinte"""
            if t == "i":
                return ("appel", "entier", [x], l)
            if t in ("f", "s"):
                return ("appel", "bits", [x], l)
            if t in ("x", "p"):
                b = ("appel", "bits", [x], l)
                return ("bin", "^", ("appel", "bas", [b], l), ("appel", "haut", [b], l))
            if t == "w":
                return ("bin", "^", ("appel", "bas", [x], l), ("appel", "haut", [x], l))
            return x
        st, tmp = [], []
        h = ("nombre", 0xCBF29CE484222325)
        for i, (x, t) in enumerate(zip(args, f.ptypes)):
            v = f"__souv{base}_{i}"
            tmp.append(v)
            st.append(("soit", v, x, l, t))
            h = ("bin", "*", ("bin", "^", h, empreinte(t, ("var", v, l))), ("nombre", 0x100000001B3))
        # les deux places : l'empreinte mélangée (le nombre d'or) ; la première, ses quatre bits forts ; la seconde, les
        # quatre suivants (une seconde pièce, indépendante de la première) ; si elles tombent au même endroit, le miroir
        nom_m, nom_r, nom_r2 = f"__souv{base}_m", f"__souv{base}_r", f"__souv{base}_r2"
        # 0.833 : l'empreinte ramenée à 64 bits (ses bits forts donnent la place : l'entier a 128 bits)
        st.append(("soit", nom_m, ("bin", "&", ("bin", "*", h, ("nombre", 0x9E3779B97F4A7C15)), ("nombre", MASK64)), l, "e"))
        st.append(("soit", nom_r, ("bin", ">>", ("var", nom_m, l), ("nombre", 64 - SOUVENIR_BITS)), l, "e"))
        st.append(("soit", nom_r2, ("bin", "&", ("bin", ">>", ("var", nom_m, l), ("nombre", 64 - 2 * SOUVENIR_BITS)),
                                    ("nombre", SOUVENIR_PLACES - 1)), l, "e"))
        st.append(("si", ("bin", "==", ("var", nom_r2, l), ("var", nom_r, l)),
                   [("affecter", nom_r2, ("bin", "^", ("var", nom_r, l), ("nombre", SOUVENIR_PLACES - 1)), l)], None, l))
        st.append(("soit", nom_p, ("bin", "+", ("nombre", base), ("bin", "*", ("var", nom_r, l), ("nombre", large))), l, "e"))
        st.append(("soit", nom_q, ("bin", "+", ("nombre", base), ("bin", "*", ("var", nom_r2, l), ("nombre", large))), l, "e"))

        def garde_ces_entrees(place):
            c = ("bin", "!=", case(place, 0), ("nombre", 0))
            for i, (v, t) in enumerate(zip(tmp, f.ptypes)):
                c = ("bin", "&&", c, egal(t, ("var", v, l), relu(t, place, 1 + i)))
            return c
        st.append(("soit", s_, relu(f.rtype, nom_p, 1 + n), l, f.rtype))
        st.append(("soit", nom_t, ("var", nom_p, l), l, "e"))
        reagir = [("affecter", s_, ("appel", nom, [("var", v, l) for v in tmp], lc), l),
                  ("si", ("bin", "&&", ("bin", "!=", case(nom_p, 0), ("nombre", 0)), ("bin", "==", case(nom_q, 0), ("nombre", 0))),
                   [("affecter", nom_t, ("var", nom_q, l), l)], None, l)]
        ecrire = lambda k, val: ("ecrire", 3, ("bin", "+", ("var", nom_t, l), ("nombre", k)), val, l)  # noqa: E731
        reagir += [ecrire(1 + i, ("var", v, l)) for i, v in enumerate(tmp)]
        reagir += [ecrire(1 + n, ("var", s_, l)), ecrire(0, ("nombre", 1))]
        if PROVENANCE:
            t = self.traces[s_] + 1
            reagir.append(("ecrire", 3, ("nombre", t), ("bin", "+", ("lire", 3, ("nombre", t)), ("nombre", 1)), l))
            self.au_souvenir.add(s_)
        # la même chose en trois temps, pour la forge (les souvenirs et les cœurs) : regarder (oublié : __souv…_h = 1),
        # réagir (sur un cœur), ranger
        nom_h = f"__souv{base}_h"
        regarder = list(st) + [("soit", nom_h, ("nombre", 0), l, "e"),
                               ("si", garde_ces_entrees(nom_p), [],
                                [("si", garde_ces_entrees(nom_q), [("affecter", s_, relu(f.rtype, nom_q, 1 + n), l)],
                                  [("affecter", nom_h, ("nombre", 1), l)], l)], l)]
        ranger = [("si", ("bin", "!=", ("var", nom_h, l), ("nombre", 0)), reagir[1:], None, l)]
        self.dernier_souvenir = {"sortie": s_, "appel": reagir[0][2], "oublie": nom_h, "regarder": regarder,
                                 "ranger": ranger, "type": f.rtype, "ligne": l}
        st.append(("si", garde_ces_entrees(nom_p), [],
                   [("si", garde_ces_entrees(nom_q), [("affecter", s_, relu(f.rtype, nom_q, 1 + n), l)], reagir, l)], l))
        return st

    @staticmethod
    def _drapeau(st, s_, garde, l):
        d = f"{s_}__ok"
        st.append(("soit", d, garde, l, None))
        return d

    def rapport(self):
        f, m = self.formule()
        t = [f"réaction {self.nom} : {len(self.atomes)} atomes, {len(self.copies)} copie(s) implicite(s) ; formule {f}, "
             f"masse {m} hex ; {len(self.vagues)} vague(s)"]
        el = dict(self.elements())
        for k, v in enumerate(self.vagues, 1):
            t.append(f"  vague {k} : " + ", ".join(f"{a.nom_affiche()} ({el[a.nom_affiche()]})" for a in v))
        if self.copies:
            t.append("  copies : " + ", ".join(f"{e} ({el['copie de ' + e]}, lue {n} fois)" for e, n in self.copies.items()))
        if getattr(self, "souvenirs", None):
            t.append(f"  souvenirs (calcul incrémental, {SOUVENIR_PLACES} places chacun) : "
                     + ", ".join(f"{n} en @3[#{b:06X}]" for n, b in self.souvenirs))
        lourdes = [x for a in self.atomes for x in getattr(a, "lourdes", [])]
        if lourdes:
            t.append("  isotope lourd (ses neutrons gardés dans l'ADN, relu par la patrouille à chaque entrée et sortie) : "
                     + ", ".join(lourdes))
        if self.contrats:
            t.append("  contrats : " + " ; ".join(f"{c[1]} {c[5]}" for c in self.contrats))
        connues = {k: v for k, v in (self.unites or {}).items() if v is not QUELCONQUE and v != {}}
        if connues:
            t.append("  unités : " + ", ".join(f"{k} en {unite_texte(v)}" for k, v in connues.items()))
        return "\n".join(t)


class Analyseur:
    def __init__(self, jetons):
        self.t, self.i = jetons, 0
        self.en_prelude = False      # 0.69b : le prélude ne vérifie pas ses t[i]
        self.consts, self.donnees = {"vrai": 1, "faux": 0, "CPU": 0, "GPU": 1, "PARTAGE": 2, "DISQUE": 3, "nul": 0}, []
        self.textes = {}                  # texte littéral -> numéro de son étiquette
        self.types_champs = {}            # structure -> {champ : type}
        self.structs, self.tableaux = {}, {}
        self.ctx, self.nhyp = [], 0
        self.exemples = []                # (expression, ligne, texte) : rejoués à chaque compilation
        # 0.859t : la voie B (echouer, essayer … sinon) : active si le programme les nomme ; f_nom : la fonction écrite
        self.mode_b, self.f_nom, self.nappels, self.ness, self.vars_essai = False, None, 0, 0, set()

    def regard(self, k=0):
        return self.t[min(self.i + k, len(self.t) - 1)]

    def suivant(self):
        j = self.t[self.i]
        self.i += 1
        return j

    def est_op(self, *ops):
        k, v, _ = self.regard()
        return k == "op" and v in ops

    def attendre(self, op):
        k, v, l = self.suivant()
        if not (k == "op" and v == op):
            raise VtxError(f"ligne {l} : « {op} » attendu")

    def fin_possible(self):
        return self.est_op(";")

    def fin(self):
        """Fin d'une instruction : « ; »."""
        self.attendre(";")

    def selon_plusieurs(self):
        """« selon (a, b, c) » ou « selon {a, b, c} » : de 2 à 4 lectures d'un coup (0.6l). Rend None si ce n'est pas le
        cas (un selon ordinaire, même « selon (x) »)."""
        if self.est_op("{"):
            ordre = False
        elif self.est_op("("):
            # une virgule au premier niveau des parenthèses : plusieurs lectures ; sinon une seule expression
            prof, k, virgule = 0, 0, False
            while True:
                kk, vv, _ = self.regard(k)
                if kk == "op" and vv in ("(", "[", "{"):
                    prof += 1
                elif kk == "op" and vv in (")", "]", "}"):
                    prof -= 1
                    if prof == 0:
                        break
                elif kk == "op" and vv == "," and prof == 1:
                    virgule = True
                elif kk == "eof":
                    break
                k += 1
            if not virgule:
                return None
            ordre = True
        else:
            return None
        ferme = ")" if ordre else "}"
        l0 = self.suivant()[2]
        es = [self.expr()]
        while self.est_op(","):
            self.suivant()
            es.append(self.expr())
        self.attendre(ferme)
        if not 2 <= len(es) <= 4:
            raise VtxError(f"ligne {l0} : « selon » lit de 2 à 4 valeurs à la fois")
        return ordre, es

    def motif_selon(self, ordre, n):
        """(vrai, faux|variable, _) avec ordre ; {vrai, vrai, _} sans ordre : pour chaque place, l'ensemble des codes
        permis (tous pour _)"""
        ouvre, ferme = ("(", ")") if ordre else ("{", "}")
        l = self.regard()[2]
        if not self.est_op(ouvre):
            raise VtxError(f"ligne {l} : branche de « selon » attendue : {ouvre}…{ferme} ou autre")
        self.suivant()
        places = []
        while True:
            codes = set()
            while True:
                k2, v2, l2 = self.suivant()
                if k2 == "id" and v2 == "_":
                    codes = {0, 1, 2, 3}
                elif k2 == "id" and v2 in LOGIQUES:
                    codes.add(LOGIQUES[v2])
                else:
                    raise VtxError(f"ligne {l2} : dans une branche de « selon » : vrai, faux, inconnu, variable ou _")
                if not self.est_op("|"):
                    break
                if not ordre:
                    raise VtxError(f"ligne {l2} : sans ordre, chaque place nomme une seule valeur (ou _)")
                self.suivant()
            places.append(codes)
            if self.est_op(","):
                self.suivant()
                continue
            break
        self.attendre(ferme)
        if len(places) != n:
            raise VtxError(f"ligne {l} : cette branche de « selon » a {len(places)} places au lieu de {n}")
        return places

    def selon(self, l):
        """selon x { vrai { … } faux, inconnu { … } autre { … } } : la valeur est calculée une fois, puis une branche au plus
        est jouée ; « autre » prend les valeurs non nommées. Rendu comme une suite de si / sinon si.

        selon (a, b, c) { (vrai, faux|variable, _) { … } (_, vrai, _), (vrai, _, _) { … } autre { … } } : plusieurs
        lectures dont la place compte ; selon {a, b, c} { {vrai, vrai, _} { … } } : des témoins de même rang, sans ordre
        (la branche convient si les valeurs nommées se trouvent parmi les lectures, _ prenant le reste). La première
        branche qui convient est jouée ; une branche que les précédentes rendent inatteignable est refusée (0.6l)."""
        pl = self.selon_plusieurs()
        if pl is not None:
            ordre, es = pl
            n = len(es)
            self.attendre("{")
            branches, autre, couverts = [], None, set()
            tous = list(itertools.product(range(4), repeat=n))
            while not self.est_op("}"):
                k2, v2, l2 = self.regard()
                if k2 == "id" and v2 == "autre":
                    self.suivant()
                    if autre is not None:
                        raise VtxError(f"ligne {l2} : « autre » apparaît deux fois")
                    autre = self.bloc()
                    continue
                motifs = [self.motif_selon(ordre, n)]
                while self.est_op(","):
                    self.suivant()
                    motifs.append(self.motif_selon(ordre, n))
                pris = set()
                for m in motifs:
                    for t in tous:
                        if ordre:
                            ok = all(t[i] in m[i] for i in range(n))
                        else:
                            ok = all(t.count(v) >= sum(1 for c in m if c == {v}) for v in range(4))
                        if ok:
                            pris.add(t)
                if not pris - couverts:
                    raise VtxError(f"ligne {l2} : cette branche de « selon » n'est jamais atteinte (les précédentes "
                                   f"prennent tous ses cas)")
                couverts |= pris
                branches.append((motifs, self.bloc(), l2))
            self.attendre("}")
            self.nselon = getattr(self, "nselon", 0) + 1
            tmps = [f"__selon{self.nselon}_{i}" for i in range(n)]
            chaine = autre
            for motifs, corps, lb in reversed(branches):
                cond = None
                for m in motifs:
                    c1 = None
                    if ordre:
                        for i in range(n):
                            if len(m[i]) == 4:
                                continue
                            ci = None
                            for c in sorted(m[i]):
                                t = ("bin", "==", ("var", tmps[i], lb), ("qnombre", c))
                                ci = t if ci is None else ("bin", "||", ci, t)
                            c1 = ci if c1 is None else ("bin", "&&", c1, ci)
                    else:
                        nommes = [next(iter(c)) for c in m if len(c) == 1]
                        libre = len(nommes) < n
                        for v in sorted(set(nommes)):
                            compte = None
                            for i in range(n):
                                t = ("bin", "==", ("var", tmps[i], lb), ("qnombre", v))
                                compte = t if compte is None else ("bin", "+", compte, t)
                            t = ("bin", ">=" if libre else "==", compte, ("nombre", nommes.count(v)))
                            c1 = t if c1 is None else ("bin", "&&", c1, t)
                    if c1 is None:
                        c1 = ("nombre", 1)
                    cond = c1 if cond is None else ("bin", "||", cond, c1)
                chaine = [("si", cond, corps, chaine, lb)]
            return [("soit", tmps[i], es[i], l, "q") for i in range(n)] + (chaine or [])
        e = self.expr()
        self.attendre("{")
        branches, vus, autre, liens = [], set(), None, []
        if not hasattr(self, "declarees"):
            self.declarees = {}
        while not self.est_op("}"):
            k2, v2, l2 = self.suivant()
            if k2 == "id" and v2 == "autre":
                if autre is not None:
                    raise VtxError(f"ligne {l2} : « autre » apparaît deux fois")
                autre = self.bloc()
                continue
            lien = None
            if k2 == "id" and v2 == "vrai" and self.est_op("("):
                # 0.859n : vrai(v) : le résultat d'une fonction à état, nommé v dans la branche (vrai(_) : sans nom)
                self.suivant()
                k3, v3, l3 = self.suivant()
                if k3 != "id":
                    raise VtxError(f"ligne {l3} : vrai(nom) : un nom de variable attendu")
                self.attendre(")")
                lien = (v3, l3)
            noms = [(v2, l2, k2)]
            while self.est_op(","):
                self.suivant()
                noms.append(self.suivant()[1:] + (None,))
                noms[-1] = (noms[-1][0], noms[-1][1], "id")
            codes = []
            for n_, ln, kn in noms:
                if kn != "id" or n_ not in LOGIQUES:
                    raise VtxError(f"ligne {ln} : branche de « selon » attendue : vrai, faux, inconnu, variable ou autre")
                if n_ in vus:
                    raise VtxError(f"ligne {ln} : la valeur « {n_} » a déjà sa branche")
                vus.add(n_)
                codes.append(LOGIQUES[n_])
            corps_b = self.bloc()
            if 3 in codes and self.b_actif():
                # 0.859t : la branche variable d'un selon prend l'erreur qui remonte (elle est rattrapée là)
                corps_b.insert(0, ("expr", ("appel", "__vb_prendre", [], l2), l2))
            if lien is not None:
                liens.append((lien, corps_b))
            branches.append((codes, corps_b, l2))
        self.attendre("}")
        self.nselon = getattr(self, "nselon", 0) + 1
        tmp = f"__selon{self.nselon}"
        avant = []
        if liens:
            # 0.859n : selon f(x) { vrai(v) { … } inconnu { … } } : la valeur, puis l'état rangé par la fonction à état
            tmpv = tmp + "_v"
            avant = [("soit", tmpv, e, l, None)]
            e = ("appel", "comme_logique", [("lire", 3, ("nombre", ETAT_RESULTAT))], l)
            for (nom_, ln), corps_b in liens:
                if nom_ == "_":
                    continue
                if nom_ in self.declarees:
                    corps_b.insert(0, ("affecter", nom_, ("var", tmpv, ln), ln))
                else:
                    self.declarees[nom_] = None
                    corps_b.insert(0, ("soit", nom_, ("var", tmpv, ln), ln, None))
        chaine = autre
        for codes, corps, lb in reversed(branches):
            cond = None
            for c in codes:
                t = ("bin", "==", ("var", tmp, lb), ("qnombre", c))
                cond = t if cond is None else ("bin", "||", cond, t)
            chaine = [("si", cond, corps, chaine, lb)]
        return avant + [("soit", tmp, e, l, "q")] + (chaine or [])

    def fonction_sans_nom(self, l):
        """0.859n : « fonction(a, b) { … } » dans une expression : une fonction sans nom, écrite à part (__fermeN) ; les
        variables de la fonction autour qu'elle nomme sont partagées et vivantes : elles vivent dans une boîte d'ARN (un
        bloc du tas) que la fonction autour et la fonction sans nom lisent et écrivent toutes deux. « vit N » : la boîte
        est effacée après N appels (la fermeture est alors morte : 0, et l'état inconnu) ; confirmer(f) la fixe en ADN
        (elle vit alors toujours, et ne s'écrit plus). La valeur : un bloc [la fonction, les appels qui restent, la
        boîte], appelé par le trampoline après __resoudre."""
        if not hasattr(self, "declarees"):
            raise VtxError(f"ligne {l} : une fonction sans nom s'écrit dans une fonction")
        self.suivant()
        self.attendre("(")
        params, ptypes = [], []
        while not self.est_op(")"):
            params.append(self.nom_variable())
            ptypes.append(self.type_opt() or "e")
            if self.est_op(","):
                self.suivant()
        self.attendre(")")
        rtype = self.type_opt(False) or "e"
        vit = dure = 0
        while self.regard()[:2] in (("id", "vit"), ("id", "dure")):
            quoi = self.suivant()[1]
            k2, n, l2 = self.suivant()
            if k2 != "num" or n < 1 or (vit if quoi == "vit" else dure):
                raise VtxError(f"ligne {l2} : « vit N » (un nombre d'appels) ou « dure D » (des millisecondes) : un "
                               f"nombre écrit, 1 ou plus, une fois")
            if quoi == "vit":
                vit = n
            else:
                dure = n
        # 0.859u : une fonction sans nom dans une fonction sans nom : chacune a sa boîte pour les fonctions sans nom
        # qu'elle écrit ; la boîte de la fonction autour (son « __b ») se range dans la sienne, pour les variables de
        # deux niveaux au-dessus (une chaîne de boîtes)
        prof = getattr(self, "prof_lambda", 0) + 1
        env = "__b" if prof == 1 else f"__b{prof}"
        autour, etat_autour, dans_autour = self.declarees, self.f_etat, getattr(self, "dans_lambda", False)
        caps_autour, masques_autour, tpour_autour = self.captures, self.masques, self.types_pour
        if not hasattr(self, "pile_lambda"):
            self.pile_lambda = []
        self.pile_lambda.append((autour, caps_autour, tpour_autour))
        self.declarees, self.f_etat, self.dans_lambda = dict(zip(params, ptypes)), False, True
        self.declarees[env] = "e"
        self.captures, self.masques, self.types_pour, self.prof_lambda = [], [], {}, prof
        dessous_autour = getattr(self, "pour_dessous", [])
        self.pour_dessous = []        # 0.859v : les variables de boucle d'autour que ses fonctions sans nom prennent
        nom_autour, vars_autour = self.f_nom, self.vars_essai
        self.f_nom, self.vars_essai = "fonction sans nom", set()
        self.ctx.append(("lambda",))
        try:
            corps = self.bloc()
            siennes = self.declarees
            siennes_caps, siennes_masques = self.captures, self.masques
            dessous = self.pour_dessous
        finally:
            self.pour_dessous = dessous_autour
            self.declarees, self.f_etat, self.dans_lambda = autour, etat_autour, dans_autour
            self.captures, self.masques, self.types_pour, self.prof_lambda = caps_autour, masques_autour, tpour_autour, prof - 1
            self.f_nom, self.vars_essai = nom_autour, vars_autour
            self.ctx.pop()
            self.pile_lambda.pop()
        # les variables de la fonction autour qu'elle nomme : capturées (une place chacune dans la boîte)
        noms, ecrits, pvars = [], set(), []

        def chercher(n):
            if isinstance(n, tuple) and n:
                if n[0] in ("var", "affecter") and isinstance(n[1], str):
                    noms.append(n[1])
                    if n[0] == "affecter":
                        ecrits.add(n[1])
                for x in n[1:]:
                    chercher(x)
            elif isinstance(n, list):
                for x in n:
                    chercher(x)
        chercher(corps)
        # les variables de deux niveaux au-dessus (la fonction autour de la fonction autour) : par la boîte autour, rangée
        # dans celle de la fonction autour (sa place env), puis la place de la variable
        grand, gvars = (self.pile_lambda[-1] if self.pile_lambda else None), []
        for x in noms:
            if x in siennes or x in autour or grand is None or x not in grand[0] or x in [g_[0] for g_ in gvars]:
                continue
            if grand[0][x] == "pour":
                # 0.859v : la variable de boucle de deux niveaux au-dessus : la fonction autour la prend par valeur et en
                # fait une variable à elle (son prologue), que celle-ci prend comme les autres
                if x in ecrits:
                    raise VtxError(f"ligne {l} : une fonction sans nom ne change pas la variable de boucle « {x} »")
                if x not in self.pour_dessous:
                    self.pour_dessous.append(x)
                autour[x] = grand[2].get(x, "e")
                continue
            if x not in [c[0] for c in grand[1]]:
                t = grand[0][x] or "e"
                grand[1].append((x, t if t in TYPES_BOITE else "e"))
            gvars.append((x, None))
        for x in noms:
            if x not in siennes and x not in autour and (grand is None or x not in grand[0]) \
                    and any(x in niv[0] for niv in self.pile_lambda[:-1]):
                raise VtxError(f"ligne {l} : la variable « {x} » de plus de deux niveaux au-dessus : pas encore")
        if gvars and len(self.pile_lambda) >= 1:
            env_autour = "__b" if prof == 2 else f"__b{prof - 1}"
            if env_autour not in [c[0] for c in self.captures]:
                self.captures.append((env_autour, "e"))
        for x in noms:
            if x in siennes or x not in autour:
                continue
            if autour[x] == "pour":
                # 0.859u : une variable de boucle est prise par valeur : sa valeur du tour où la fonction sans nom est
                # née, rangée dans la fermeture (après ses neuf mots) ; pas de partage, elle ne l'écrit pas
                if x in ecrits:
                    raise VtxError(f"ligne {l} : une fonction sans nom ne change pas la variable de boucle « {x} »")
                if x not in [p_[0] for p_ in pvars]:
                    t = self.types_pour.get(x, "e")
                    pvars.append((x, t if t in TYPES_BOITE else "e"))
                continue
            if x not in [c[0] for c in self.captures]:
                t = autour[x] or "e"
                self.captures.append((x, t if t in TYPES_BOITE else "e"))
        for x in dessous:
            if x not in [p_[0] for p_ in pvars]:
                t = self.types_pour.get(x, "e")
                pvars.append((x, t if t in TYPES_BOITE else "e"))
        place = {c[0]: (k, c[1]) for k, c in enumerate(self.captures)}
        if len(self.captures) > 64:
            raise VtxError(f"ligne {l} : plus de 64 variables prises par des fonctions sans nom dans une fonction")
        masque = 0
        for x in noms:
            if x in place and x not in siennes:
                masque |= 1 << place[x][0]
        self.nlambda = getattr(self, "nlambda", 0) + 1
        nom = f"__ferme{self.nlambda}"
        lue = ("lire", None, ("bin", "+", ("lire", 3, ("nombre", ENV_COURANT)), ("nombre", 2)))
        prologue = [("soit", env, lue, l, None)]
        if pvars:
            prologue.append(("soit", "__f", ("lire", 3, ("nombre", ENV_COURANT)), l, None))
            corps = self.reboiter(corps, {x: (9 + j, t) for j, (x, t) in enumerate(pvars)}, "__f")
            for j, (x, t) in enumerate(pvars):
                if x in dessous:
                    prologue.append(("soit", x, ("appel", f"__boite_lire_{t}", [("bin", "+", ("var", "__f", l),
                                                                                 ("nombre", 9 + j))], l), l, None))
        if gvars:
            env_autour = "__b" if prof == 2 else f"__b{prof - 1}"
            gplace = {c[0]: (k, c[1]) for k, c in enumerate(grand[1])}
            base = ("appel", "__boite_lire_e", [("bin", "+", ("var", env, l), ("nombre", place[env_autour][0]))], l)
            corps = self.reboiter(corps, {x: gplace[x] for x, _ in gvars}, base)
        corps = self.reboiter(corps, {x: pl for x, pl in place.items() if x in noms and x not in siennes}, env)
        # sa propre boîte, si des fonctions sans nom écrites en elle prennent ses variables (comme une fonction)
        if siennes_caps:
            sauve = (self.captures, self.masques)
            self.captures, self.masques = siennes_caps, siennes_masques
            if self.masques:
                corps = self.effacables(corps)
            corps = self.boiter(corps, list(params) + [env] + list(dessous), l, garder=[env] + list(dessous))
            self.captures, self.masques = sauve
        corps = prologue + corps
        f = Fonction(nom, params, self.abaisser(corps), l, ptypes, rtype)
        f.touche = None
        self.lambdas.append(f)
        boite = ("var", "__boite", l) if self.captures else ("nombre", 0)
        self.masques.append(masque)
        # 0.859v : une fonction sans nom qui rend autre chose qu'un entier donne son type à la variable qui la reçoit
        # (soit f = fonction(): flottant { … } : f() est un flottant)
        sig = faire_sig(ptypes, rtype, None) if rtype != "e" else None
        if not pvars:
            e = ("appel", "__fermer", [("fref", nom, l), ("nombre", vit), ("nombre", dure), boite, ("nombre", masque),
                                       ("emasque", len(self.masques) - 1)], l)
            self.lambda_sig = (e, sig)
            return e
        e = ("appel", "__fermer_n", [("fref", nom, l), ("nombre", vit), ("nombre", dure), boite, ("nombre", masque),
                                     ("emasque", len(self.masques) - 1), ("nombre", len(pvars))], l)
        for j, (x, t) in enumerate(pvars):
            e = ("appel", f"__fermer_v_{t}", [e, ("nombre", 9 + j), ("var", x, l)], l)
        self.lambda_sig = (e, sig)
        return e

    def effacables(self, corps):
        """0.859n : les places qu'une fermeture efface à sa mort : les siennes seules (ni la fonction autour ni une autre
        fermeture ne les nomme) ; une mort n'efface rien d'autre (pas d'effet de bord)"""
        place = {c[0]: k for k, c in enumerate(self.captures)}
        autour = 0

        def chercher(n):
            nonlocal autour
            if isinstance(n, tuple) and n:
                if n[0] in ("var", "affecter") and isinstance(n[1], str) and n[1] in place:
                    autour |= 1 << place[n[1]]
                for x in n[1:]:
                    chercher(x)
            elif isinstance(n, list):
                for x in n:
                    chercher(x)
        chercher(corps)
        eff = []
        for i, m in enumerate(self.masques):
            autres = autour
            for j, m2 in enumerate(self.masques):
                if j != i:
                    autres |= m2
            eff.append(m & ~autres)

        def poser(n):
            if isinstance(n, list):
                return [poser(x) for x in n]
            if not isinstance(n, tuple) or not n:
                return n
            if n[0] == "emasque":
                return ("nombre", eff[n[1]])
            return tuple(poser(x) if isinstance(x, (list, tuple)) else x for x in n)
        return poser(corps)

    def reboiter(self, n, place, b):
        """0.859n : les variables capturées lues et écrites dans la boîte b (une place, son type)"""
        if isinstance(n, list):
            return [self.reboiter(x, place, b) for x in n]
        if not isinstance(n, tuple) or not n:
            return n
        if n[0] == "var" and len(n) == 3 and n[1] in place:
            k, t = place[n[1]]
            return ("appel", f"__boite_lire_{t}", [("bin", "+", ("var", b, n[2]) if isinstance(b, str) else b,
                                                     ("nombre", k))], n[2])
        if n[0] in ("affecter", "soit") and isinstance(n[1], str) and n[1] in place:
            k, t = place[n[1]]
            v = self.reboiter(n[2], place, b)
            return ("expr", ("appel", f"__boite_ecrire_{t}", [("bin", "+", ("var", b, n[3]) if isinstance(b, str) else b,
                                                               ("nombre", k)), v], n[3]), n[3])
        return tuple(self.reboiter(x, place, b) if isinstance(x, (list, tuple)) else x for x in n)

    def boiter(self, corps, params, l, garder=None):
        """0.859n : dans la fonction autour : la boîte d'ARN créée d'abord, les paramètres capturés rangés dedans, chaque
        variable capturée lue et écrite dans la boîte"""
        place = {c[0]: (k, c[1]) for k, c in enumerate(self.captures)}
        tete = [("soit", "__boite", ("appel", "__boite_neuve", [("nombre", len(self.captures))], l), l, None)]
        for x in params:
            if x in place:
                k, t = place[x]
                tete.append(("expr", ("appel", f"__boite_ecrire_{t}", [("bin", "+", ("var", "__boite", l), ("nombre", k)),
                                                               ("var", x, l)], l), l))
        return tete + self.reboiter(corps, {x: pl for x, pl in place.items() if x not in (garder or [])}, "__boite")

    def identifiant(self):
        k, v, l = self.suivant()
        if k != "id":
            raise VtxError(f"ligne {l} : identifiant attendu")
        if v in LOGIQUES or v in OPS_LOGIQUES or v in ("logique", "comme_logique"):
            raise VtxError(f"ligne {l} : « {v} » est un nom réservé de la logique à quatre valeurs")
        return v

    def nom_variable(self):
        """Le nom d'une variable ou d'un paramètre : ni un nom réservé, ni celui d'une constante (sinon chaque lecture
        rendrait la constante, pas la variable)."""
        l = self.regard()[2]
        v = self.identifiant()
        if v in self.consts:
            raise VtxError(f"ligne {l} : « {v} » est une constante : une variable ne peut pas porter son nom")
        return v

    def unite_ecrite(self):
        """m, m/s², kg·m/s², °/s : (facteur vers la base, {base: exposant}) ; après un nombre, « / » suivi d'une unité fait
        partie de l'unité (pour diviser par une liaison qui porte un nom d'unité : « (2 m) / h »)"""
        facteur, dims, signe = Fraction(1), {}, 1
        while True:
            k, v, l = self.suivant()
            sym, exp = symbole_unite(k, v)
            f, d = UNITES[sym]
            facteur *= Fraction(f).limit_denominator(1000) ** (exp * signe)     # exact : 0.001 est 1/1000
            dims = unite_produit(dims, {b: e * exp for b, e in d.items()}, signe)
            k, v, _ = self.regard()
            if k == "op" and v in ("/", "·") and symbole_unite(*self.regard(1)[:2]):
                signe = -1 if v == "/" else 1
                self.suivant()
                continue
            return facteur, dims

    def avec_unite(self, e):
        l = self.regard()[2]
        i0 = self.i
        facteur, dims = self.unite_ecrite()
        ecrite = self.texte_jetons(i0).replace(" ", "")
        if facteur != 1:
            if e[0] == "nombre" and facteur.denominator == 1:
                e = ("nombre", e[1] * facteur.numerator)
            elif e[0] == "nombre":
                raise VtxError(f"ligne {l} : {e[1]} {ecrite} n'est pas un nombre entier dans l'unité de base "
                               f"({unite_texte(dims)}) : écrivez-le à virgule ({e[1]}.0)")
            else:
                # le facteur, écrit en décimal exact (n × 10^-k) ; un facteur qui n'a pas d'écriture décimale finie
                # (km/h : 5/18) est refusé plutôt qu'arrondi en silence
                k, n_ = 0, facteur
                while n_.denominator != 1 and k < 40:
                    n_ *= 10
                    k += 1
                if n_.denominator != 1:
                    raise VtxError(f"ligne {l} : {ecrite} : ce facteur ({facteur}) n'a pas d'écriture décimale : écrivez la "
                                   f"valeur dans l'unité de base ({unite_texte(dims)})")
                ft = f"{n_.numerator}e-{k}" if k else f"{n_.numerator}.0"
                e = ("bin", "*", e, ("xnombre", bits_petuar_decimal(ft, l)) if e[0] == "xnombre"
                     else ("fnombre", bits_quaternaire(Q64, ft, l)))
        return ("unite", e, dims)

    def type_et_unite(self):
        """« : type », « : unité » ou « : type unité » ; (type ou None, unité ou None)"""
        if not self.est_op(":"):
            return None, None
        if symbole_unite(*self.regard(1)[:2]):
            self.suivant()
            return None, self.unite_ecrite()[1]
        t = self.type_opt()
        return t, (self.unite_ecrite()[1] if symbole_unite(*self.regard()[:2]) else None)

    def type_opt(self, touche_ok=True):
        """Annotation de type facultative : « : flottant », « : long » ou « : entier »."""
        if not self.est_op(":"):
            return None
        self.suivant()
        return self.un_type(touche_ok)

    def un_type(self, touche_ok=True):
        """Un type écrit ; 0.6w bis : « fonction(T1, T2): R », le type d'une fonction passée en valeur (« g:T1,T2>R »)."""
        k, v, l = self.suivant()
        if k == "kw" and v == "fonction":
            self.attendre("(")
            ps = []
            if not self.est_op(")"):
                ps.append(self.un_type())
                while self.est_op(","):
                    self.suivant()
                    ps.append(self.un_type())
            self.attendre(")")
            r = "e"
            if self.est_op(":"):
                self.suivant()
                r = self.un_type()
            # 0.849 : un type de fonction dans un type de fonction (rangé entre parenthèses : « g:(g:e>e),e>e »)
            # 0.6y : la promesse dans le type (« fonction(entier): entier touche rien ») ; dans l'en-tête d'une fonction,
            # « touche » après le type du résultat reste la promesse de la fonction elle-même
            k = self.promesse_touche(l) if touche_ok else None
            return faire_sig(ps, r, k)
        if k == "id" and v in self.structs:
            return "r:" + v                    # référence à une structure : adresse d'un bloc (le tas)
        if k != "id" or v not in TYPES:
            raise VtxError(f"ligne {l} : type attendu (entier, flottant, entier_32, flottant_32, entier_petuar, "
                           f"flottant_petuar, logique, texte ou nom de structure)")
        if v == "flottant" and self.est_op("["):
            # flottant[] : un tableau dynamique de flottants
            self.suivant()
            self.attendre("]")
            return "F"
        if v == "logique" and self.est_op("["):
            # logique[] : un tableau dynamique de logiques (chaque case : le code 0 inconnu, 1 faux, 2 vrai, 3 variable)
            self.suivant()
            self.attendre("]")
            return "L"
        if v == "flottant" and not getattr(self, "compat", True):
            return "x"                         # Lugus : le flottant par défaut a 128 bits
        if v in ("entier_64", "long") and ENTIER_LARGE and (not getattr(self, "compat", True)
                                                          or (getattr(self, "en_prelude", False) and not COMPAT_64)):
            # (le prélude aussi : ses boîtes d'entier_64, __boite_lire_l, comme vtxc128)
            return "l"                         # 0.859n : Lugus : l'entier_64 coupe à 64 bits (avec « dunon; » : l'entier)
        return TYPES[v]

    def cval(self, e, l):
        """Valeur d'une constante : entier, ou (type, bits) pour un flottant, un entier_32 ou un 128 bits."""
        neg = e[0] == "bin" and e[1] == "-" and e[2] == ("nombre", 0)
        x = e[3] if neg else e
        if x[0] == "fnombre":
            return ("f", x[1] ^ (3 << 62) if neg else x[1])
        if x[0] == "snombre":
            return ("s", x[1] ^ (3 << 30) if neg else x[1])
        if x[0] == "inombre":
            return ("i", ((-x[1]) if neg else x[1]) % 2 ** 32)
        if x[0] == "wnombre":
            return ("w", ((-x[1]) if neg else x[1]) % 2 ** 128)
        if x[0] == "xnombre":
            return ("x", petuar_neg(x[1]) if neg else x[1])
        if x[0] == "pnombre" and not neg:
            return ("p", x[1])
        return self.ce(e, l)

    def ce(self, e, l=0):
        """Évalue une expression constante."""
        g = e[0]
        if g == "nombre":
            return e[1]
        if g == "blit":
            return e[2]
        if g in ("fnombre", "snombre", "inombre"):
            return e[1]
        if g == "bin" and e[1] == "-" and e[2] == ("nombre", 0) and e[3][0] == "fnombre":
            return e[3][1] ^ (3 << 62)
        if g == "non":
            return (~self.ce(e[1], l)) & MASK
        if g == "bin":
            a, b, op = self.ce(e[2], l), self.ce(e[3], l), e[1]
            f = {"+": lambda: (a + b) & MASK, "-": lambda: (a - b) & MASK, "*": lambda: (a * b) & MASK,
                 "/": lambda: a // b if b else MASK, "%": lambda: a % b if b else a,
                 "<<": lambda: (a << (b & (MASK.bit_length() - 1))) & MASK, ">>": lambda: a >> (b & (MASK.bit_length() - 1)),
                 "&": lambda: a & b, "|": lambda: a | b, "^": lambda: a ^ b,
                 "<<q": lambda: (a << (2 * b)) & MASK, ">>q": lambda: a >> (2 * b)}
            if op in f:
                return f[op]()
        raise VtxError(f"ligne {l} : expression constante attendue")

    def programme(self):
        fonctions = []
        if not self.en_prelude:
            self.mode_b = any(j[0] == "id" and j[1] in ("echouer", "échouer", "essayer") for j in self.t)
            # les fonctions du programme (« fonction NOM ( » hors de toute accolade) : leurs appels sont vérifiés
            self.b_fonctions, self.nsortis, prof = set(), 0, 0
            for q in range(len(self.t) - 2):
                if self.t[q][:2] == ("op", "{"):
                    prof += 1
                elif self.t[q][:2] == ("op", "}"):
                    prof -= 1
                elif prof == 0 and self.t[q][:2] == ("kw", "fonction") and self.t[q + 1][0] == "id" \
                        and self.t[q + 2][:2] == ("op", "("):
                    self.b_fonctions.add(self.t[q + 1][1])
        while self.regard()[0] != "eof":
            k, v, l = self.regard()
            if k == "kw" and v == "constante":
                self.suivant()
                self.une_constante(l)
                continue
            if k == "kw" and v == "donnees":
                self.suivant()
                m = self.acces()
                if not isinstance(m[1], int):
                    raise VtxError(f"ligne {l} : étage constant attendu dans donnees")
                self.attendre("=")
                self.attendre("{")
                vals = []
                while not self.est_op("}"):
                    vals.append(self.ce(self.expr(), l))
                    if self.est_op(","):
                        self.suivant()
                self.attendre("}")
                self.fin()
                self.donnees.append((m[1], self.ce(m[2], l), vals))
                continue
            if k == "id" and v == "dunon" and self.regard(1)[:2] == ("op", ";"):
                # 0.833 : « dunon; » : tout le programme (prélude compris) compte en 64 bits, comme Taranis et le C++
                if fonctions:
                    raise VtxError(f"ligne {l} : « dunon; » se met au début du programme, avant les fonctions")
                self.suivant()
                self.fin()
                regler_largeur(False)
                continue
            if k == "id" and v == "structure":
                self.suivant()
                nom = self.identifiant()
                self.attendre("{")
                champs = []
                self.structs[nom] = champs        # connue dès maintenant : un champ peut désigner la structure elle-même
                types = self.types_champs.setdefault(nom, {})
                while not self.est_op("}"):
                    c = self.identifiant()
                    champs.append(c)
                    types[c] = self.type_opt() or "e"
                    if self.est_op(";", ","):
                        self.suivant()
                self.attendre("}")
                if self.est_op(";"):
                    self.suivant()
                self.structs[nom] = champs
                continue
            if k == "id" and v == "tableau":
                self.suivant()
                self.un_tableau(l)
                continue
            if k == "id" and v == "reaction":
                self.suivant()
                fonctions.append(self.reaction(l))
                continue
            if k == "id" and v == "exemple":
                # exemple moyenne(4, 6) == 5 : une preuve de bon fonctionnement, rejouée à chaque compilation
                self.suivant()
                i0 = self.i
                e = self.expr()
                self.exemples.append((e, l, self.texte_jetons(i0)))
                if self.est_op(";"):
                    self.suivant()
                continue
            self.suivant()
            if not (k == "kw" and v == "fonction"):
                raise VtxError(f"ligne {l} : « fonction » attendu")
            nom = self.identifiant()
            self.attendre("(")
            params, ptypes = [], []
            while not self.est_op(")"):
                params.append(self.nom_variable())
                ptypes.append(self.type_opt() or "e")
                if self.est_op(","):
                    self.suivant()
            self.attendre(")")
            rtype = self.type_opt(False) or "e"
            # 0.859n : « : T? » : une fonction à état ; son résultat a un état (vrai : là ; inconnu : absent ; variable :
            # une contradiction, une erreur ; faux : refusé), rangé à part (ETAT_RESULTAT), lu par « selon … vrai(v) »
            self.f_etat = False
            if self.est_op("?"):
                self.suivant()
                self.f_etat = True
            self.declarees = dict(zip(params, ptypes))
            self.captures, self.lambdas, self.masques = [], [], []
            self.types_pour = {}
            touche = self.promesse_touche(l)
            self.f_nom, self.vars_essai = nom, set()
            corps = self.bloc()
            self.f_nom = None
            if self.f_etat:
                corps = [("ecrire", 3, ("nombre", ETAT_RESULTAT), ("nombre", 0), l)] + corps
                self.f_etat = False
            if self.masques:
                corps = self.effacables(corps)
            if self.captures:
                corps = self.boiter(corps, params, l)
            if VECTORISER:
                corps = self.vectoriser(corps)
            fonctions.append(Fonction(nom, params, self.abaisser(corps), l, ptypes, rtype))
            fonctions[-1].touche = touche
            # 0.859n : les fonctions sans nom écrites dans celle-ci, à sa suite (comme vtxc128)
            fonctions.extend(self.lambdas)
            self.lambdas = []
            # un tableau rangé (32 quits par mot) est traduit ici en lectures de mots ; vtxc le traduit à la génération :
            # une telle fonction n'est pas recopiée en ligne (voir ENLIGNE), pour que les deux compilateurs en décident
            # de même
            fonctions[-1].rangee = not el_parcourir(corps, lambda n: n[0] not in ("rangee_lire", "rangee_ecrire"))
        connues = {f.nom for f in fonctions}
        molecules = {f.nom: f.molecule for f in fonctions if getattr(f, "molecule", None) is not None}
        for m in molecules.values():
            m.verifier_unites(molecules)
        par_nom = {f.nom: f for f in fonctions}
        for f in fonctions:
            if getattr(f, "molecule", None) is not None:
                f.molecule.fonctions_connues = connues
                f.molecule.fonctions = par_nom
                f.molecule.souvenir_place = getattr(self, "souvenir_place", SOUVENIRS_DEBUT)
                f.molecule.texte_de = lambda t: ("etiq", f"TEXTE{self.textes.setdefault(t, len(self.textes))}")
                f.corps = self.abaisser(f.molecule.corps(f.resultat, f.rtype))
                self.souvenir_place = f.molecule.souvenir_place
        if getattr(self, "cumul_utilise", False):
            for nom, (et, base, taille, struct) in self.tableaux.items():
                n_mots = self.mots_tableau(taille, struct)
                if et == 3 and base < COPIES_FIN and base + n_mots > COPIES_DEBUT:
                    raise VtxError(f"le tableau « {nom} » occupe @3[{COPIES_DEBUT}..{COPIES_FIN}], réservé aux copies des "
                                   f"tableaux cumulés")
        return fonctions

    # ------------------------------------------------------------------------------------------------ les réactions
    # docs/vtx-reactions.md : un bloc où chaque ligne est un atome (le code) qui donne des liaisons (les données) ; l'ordre
    # des lignes ne compte pas, les atomes sont rangés par vagues d'après les liaisons. Premier temps : la réaction est
    # traduite en une fonction ordinaire, ses atomes dans l'ordre des vagues (chaque instruction garde la ligne de son
    # atome : le pas à pas va de vague en vague).
    # « touche rien », « touche lecture », « touche memoire », « touche monde » (0.6r) : ce que la fonction promet de
    # toucher au plus, elle et ses appels. Le code n'en change pas ; la promesse est vérifiée par la carte (le lecteur
    # d'ADN en vtx), contre ce que les mots touchent vraiment. Rend 0 à 3, ou None sans promesse.
    def promesse_touche(self, l):
        k, v, _ = self.regard()
        if not (k == "id" and v == "touche"):
            return None
        self.suivant()
        k, v, l2 = self.suivant()
        niveaux = {"rien": 0, "lecture": 1, "memoire": 2, "mémoire": 2, "monde": 3}
        if k != "id" or v not in niveaux:
            raise VtxError(f"ligne {l2} : après « touche », rien, lecture, memoire ou monde est attendu")
        return niveaux[v]

    def reaction(self, l):
        nom = self.identifiant()
        self.attendre("(")
        params, ptypes, unites = [], [], {}
        while not self.est_op(")"):
            params.append(self.nom_variable())
            t, u = self.type_et_unite()
            ptypes.append(t or "e")
            if u is not None:
                unites[params[-1]] = u
            if self.est_op(","):
                self.suivant()
        self.attendre(")")
        resultat, rtype, runite = None, "e", None
        resultats, rtypes = [], []
        if self.est_op("->"):
            self.suivant()
            resultat = self.identifiant()
            t, runite = self.type_et_unite()
            rtype = t or "e"
            resultats, rtypes = [resultat], [rtype]
            while self.est_op(","):
                # plusieurs résultats : -> q, r
                self.suivant()
                resultats.append(self.identifiant())
                t2, _u2 = self.type_et_unite()
                rtypes.append(t2 or "e")
        touche = self.promesse_touche(l)
        self.attendre("{")
        atomes, contrats = [], []
        self.dans_reaction = True
        try:
            while not self.est_op("}"):
                x = self.atome(nom)
                (contrats if isinstance(x, tuple) else atomes).append(x)
        finally:
            self.dans_reaction = False
        self.attendre("}")
        mol = Molecule(nom, params, atomes, l, contrats, resultat)
        mol.unites_entrees, mol.unite_declaree = unites, runite
        mol.resultats, mol.rtypes = resultats, rtypes
        REACTIONS[nom] = mol
        # le corps est écrit à la fin du programme (programme()) : toutes les fonctions sont alors connues
        f = Fonction(nom, params, [], l, ptypes, rtype)
        f.rangee = False
        f.molecule = mol
        f.resultat = resultat
        f.resultats, f.rtypes = resultats, rtypes
        return f

    def texte_jetons(self, i0, beau=False):
        """le texte des jetons lus depuis i0 (pour les messages : la condition d'un contrat, un exemple). beau : aussi
        @2[0] et t[i] collés (le texte d'un atome, pour la provenance ; les messages des contrats gardent l'ancienne
        règle, que vtxc128 suit)"""
        morceaux = []
        bruts = getattr(self.t, "bruts", None)
        for j, (k, v, _) in enumerate(self.t[i0:self.i], i0):
            v = f'"{v}"' if k == "str" else bruts[j] if bruts is not None and j < len(bruts) else str(v)
            colle = morceaux and (v in (")", "]", ",", ".") or morceaux[-1] in ("(", "[", "."))
            if morceaux and v == "(" and morceaux[-1][-1:].isalnum():
                colle = True
            if beau and morceaux and (morceaux[-1].strip() == "@" or (v == "[" and morceaux[-1][-1:].isalnum())):
                colle = True
            morceaux.append(v if not morceaux else (v if colle else " " + v))
        return "".join(morceaux)

    def contrat(self, genre, l, nom):
        """exige / garantit : la condition, et le message écrit si elle est fausse"""
        i0 = self.i
        cond = self.expr()
        texte = self.texte_jetons(i0)
        if self.est_op(";"):
            self.suivant()
        msg = f"contrat rompu : {nom} {genre} {texte} (ligne {l})"
        n = self.textes.setdefault(msg, len(self.textes))
        return ("contrat", genre, cond, ("etiq", f"TEXTE{n}"), l, texte)

    def atome(self, nom_reaction="?"):
        """[nom =] ce que fait l'atome [-> liaison, …] [;] ; ou un contrat : exige / garantit condition"""
        i_atome = self.i
        k, v, l = self.regard()
        if k == "id" and v in ("exige", "garantit") and self.regard(1)[:2] != ("op", "="):
            self.suivant()
            return self.contrat(v, l, nom_reaction)
        nom = None
        if k == "id" and self.regard(1)[:2] == ("op", "="):
            nom = v
            self.suivant()
            self.suivant()
        elif self.est_op("="):
            self.suivant()
        i_atome = self.i                  # le texte de l'atome : ce qu'il fait, sans son nom ni ses liaisons
        k, v, _ = self.regard()
        if k == "kw" and v == "si":
            self.suivant()
            cond = self.expr()
            if self.regard()[:2] != ("id", "alors"):
                raise VtxError(f"ligne {l} : « alors » attendu dans « si … alors … »")
            self.suivant()
            x = self.expr()
            y = None
            if self.regard()[:2] == ("kw", "sinon"):
                self.suivant()
                y = self.expr()
            genre, quoi = "si", (cond, x, y)
        elif (k == "id" and v == "rendez" and self.regard(1)[:2] == ("op", "-") and self.regard(2)[:2] == ("id", "vous")) \
                or (k == "id" and v == "rendezvous"):
            self.suivant()
            if v == "rendez":
                self.suivant()
                self.suivant()
            self.attendre("(")
            args = []
            while not self.est_op(")"):
                args.append(self.expr())
                if self.est_op(","):
                    self.suivant()
            self.attendre(")")
            genre, quoi = "rendezvous", args
        elif (k == "id" and v in ("somme", "min", "max") and self.regard(1)[:2] == ("kw", "pour")) or (k == "kw" and v == "pour"):
            # somme pour chaque i dans a..b : expression -> s : une vague de b - a atomes, réduite en une liaison
            reduction = None
            if k == "id":
                reduction = v
                self.suivant()
            self.suivant()
            if self.regard()[:2] != ("id", "chaque"):
                raise VtxError(f"ligne {l} : « pour chaque » attendu")
            self.suivant()
            var = self.nom_variable()
            if self.regard()[:2] != ("kw", "dans"):
                raise VtxError(f"ligne {l} : « dans » attendu dans « pour chaque … dans a..b »")
            self.suivant()
            a_ = self.expr()
            b_ = None                         # pour chaque x dans t : chaque case du tableau t
            if self.est_op(".."):
                self.suivant()
                b_ = self.expr()
            self.attendre(":")
            corps_ = self.expr()
            # sans réduction : un tableau (une case par élément) ; avec : une liaison
            genre, quoi = "chaque", (reduction, var, a_, b_, corps_)
        elif k == "id" and v == "garder":
            # garder x dans t si condition : les cases de t qui tiennent la condition, dans l'ordre
            self.suivant()
            var = self.nom_variable()
            if self.regard()[:2] != ("kw", "dans"):
                raise VtxError(f"ligne {l} : « dans » attendu dans « garder … dans … si … »")
            self.suivant()
            t_ = self.expr()
            if self.regard()[:2] != ("kw", "si"):
                raise VtxError(f"ligne {l} : « si » attendu dans « garder … dans … si … »")
            self.suivant()
            genre, quoi = "garder", (var, t_, self.expr())
        elif k == "id" and v == "pont":
            self.suivant()
            x = self.expr()
            if self.regard()[:2] != ("id", "vers"):
                raise VtxError(f"ligne {l} : « vers » attendu dans « pont … vers @étage[adresse] »")
            self.suivant()
            m = self.acces()
            genre, quoi = "pont", (x, m)
        elif k == "kw" and v == "selon":
            # selon c { 1: x ; 2, 3: y ; vrai: z ; autre: w } : la valeur de la première branche qui convient
            self.suivant()
            e_ = self.expr()
            self.attendre("{")
            cas_, autre_, logique_ = [], None, False
            while not self.est_op("}"):
                k2, v2, l2 = self.regard()
                if k2 == "id" and v2 == "autre":
                    self.suivant()
                    self.attendre(":")
                    autre_ = self.expr()
                else:
                    labs = []
                    while True:
                        lab = self.expr()
                        if variables_de(lab, []):
                            raise VtxError(f"ligne {l2} : une branche de « selon » est une valeur écrite (un nombre, vrai, faux…)")
                        if lab[0] == "blit":
                            lab = ("qnombre", lab[1])
                        if lab[0] == "qnombre":
                            logique_ = True
                        labs.append(lab)
                        if not self.est_op(","):
                            break
                        self.suivant()
                    self.attendre(":")
                    cas_.append((labs, self.expr()))
                if self.est_op(";"):
                    self.suivant()
            self.attendre("}")
            if not cas_:
                raise VtxError(f"ligne {l} : « selon » sans branche")
            genre, quoi = "selon", (e_, cas_, autre_, logique_)
        elif k == "id" and v == "reparer":
            # reparer x par v : x s'il n'a pas d'erreur, sinon v (docs/vtx-reactions.md, 2.8)
            self.suivant()
            x = self.expr()
            if self.regard()[:2] != ("id", "par"):
                raise VtxError(f"ligne {l} : « par » attendu dans « reparer … par … »")
            self.suivant()
            genre, quoi = "reparer", (x, self.expr())
        else:
            genre, quoi = "calcul", self.expr()
        texte = self.texte_jetons(i_atome, True).replace("rendez - vous", "rendez-vous")
        sorties, declarees, types_, lourdes = [], {}, {}, []
        if self.est_op("->"):
            self.suivant()
            while True:
                sorties.append(self.nom_variable())
                t_decl, u = self.type_et_unite()
                if t_decl is not None:
                    types_[sorties[-1]] = t_decl
                if u is not None:
                    declarees[sorties[-1]] = u
                if self.regard()[:2] == ("id", "lourd"):
                    # l'isotope lourd : la liaison est critique ; la molécule (la réaction) garde ses neutrons dans l'ADN,
                    # frontière ou non (docs/vtx-reactions.md, l'ADN v3). Le code ne change pas.
                    self.suivant()
                    lourdes.append(sorties[-1])
                if not self.est_op(","):
                    break
                self.suivant()
        apres = []
        if self.regard()[:2] == ("id", "apres"):
            self.suivant()
            apres.append(self.identifiant())
            while self.est_op(","):
                self.suivant()
                apres.append(self.identifiant())
        if self.est_op(";"):
            self.suivant()
        a_ = Atome(nom, genre, quoi, sorties, l)
        a_.texte = texte
        a_.apres = apres
        a_.unites_declarees = declarees
        a_.types_declares = types_
        a_.lourdes = lourdes
        return a_

    def une_constante(self, l):
        nom = self.identifiant()
        self.attendre("=")
        e = self.expr()
        self.fin()
        self.consts[nom] = self.cval(e, l)

    def un_tableau(self, l):
        nom = self.identifiant()
        self.attendre("[")
        taille = self.ce(self.expr(), l)
        self.attendre("]")
        struct = None
        k2, v2, l2 = self.regard()
        if k2 == "id" and v2 == "de":
            self.suivant()
            if self.regard()[0] == "id" and self.regard()[1] in RANGES:
                struct = self.suivant()[1]       # 16 quits ou 16 logiques par mot
            else:
                struct = self.identifiant()
            if struct not in self.structs and struct not in RANGES:
                raise VtxError(f"ligne {l2} : structure « {struct} » inconnue")
        m = self.acces()
        if not isinstance(m[1], int):
            raise VtxError(f"ligne {l} : étage constant attendu pour un tableau")
        self.fin()
        self.tableaux[nom] = (m[1], self.ce(m[2], l), taille, struct)

    def bloc(self):
        self.attendre("{")
        instr = []
        while not self.est_op("}"):
            if self.regard()[0] == "eof":
                raise VtxError("« } » manquant en fin de fichier")
            n0, l0 = self.nappels, self.regard()[2]
            selon_ = self.regard()[:2] == ("kw", "selon")
            st = self.instruction()
            if not isinstance(st, list):
                st = [st]
            if self.nappels != n0 and self.b_actif():
                if not selon_:
                    st = [y for x in st for y in self.b_sortir_appels(x)]
                instr.extend(st)
                instr.append(self.b_verifier(l0))
            else:
                instr.extend(st)
        self.attendre("}")
        return instr

    # ---- 0.859t : la voie B : une erreur qui remonte. echouer(m) pose le message (@3[ERREUR_MESSAGE]) ; après chaque
    # instruction qui appelle une fonction, une vérification : l'erreur posée, la fonction rend tout de suite (sa ligne
    # notée dans la trace ; une fonction à état rend l'état variable), ou, dans un essayer (une boucle d'un tour), en
    # sort ; principal écrit l'erreur qui n'a pas été rattrapée. Seulement dans un programme qui nomme echouer ou
    # essayer : les autres ne changent pas d'un mot.
    def b_actif(self):
        return self.mode_b and self.f_nom is not None and not any(c[0] in ("hyp", "sup", "segment") for c in self.ctx)

    def b_dans_essayer(self):
        for c in reversed(self.ctx):
            if c[0] == "lambda":
                return False
            if c[0] == "essayer":
                return True
        return False

    def b_texte(self, t):
        n = self.textes.setdefault(t, len(self.textes))
        return ("etiq", f"TEXTE{n}")

    def b_action(self, l, trace):
        if self.b_dans_essayer():
            return [("arreter", l)]
        lst = []
        if trace:
            lst.append(("expr", ("appel", "__vb_ligne", [self.b_texte(f"  dans {self.f_nom} (ligne {l})")], l), l))
        if self.f_nom == "principal":
            lst.append(("expr", ("appel", "__vb_fin", [self.b_texte("erreur : ")], l), l))
        if self.f_etat:
            lst.append(("ecrire", 3, ("nombre", ETAT_RESULTAT), ("nombre", 3), l))
            lst.append(("retour", ("nombre", 0), l))
        else:
            lst.append(("retour", None, l))
        return lst

    def b_verifier(self, l):
        return ("si", ("bin", "!=", ("lire", 3, ("nombre", ERREUR_MESSAGE)), ("nombre", 0)), self.b_action(l, True), None, l)

    def b_sortir_appels(self, st):
        """les appels des fonctions du programme (et d'une variable qui tient une fonction) faits avant l'instruction,
        chacun dans une variable et vérifié aussitôt (une erreur arrête l'instruction avant la suite de son calcul) ; pas
        dans la droite de && et ||"""
        avant = []

        def sortir(e):
            if isinstance(e, list):
                return [sortir(x) for x in e]
            if not isinstance(e, tuple) or not e:
                return e
            if e[0] == "appel":
                e = ("appel", e[1], sortir(e[2])) + e[3:]
                if e[1] in self.b_fonctions or e[1] in getattr(self, "declarees", {}):
                    self.nsortis += 1
                    tmp = f"__sorti{self.nsortis}"
                    avant.append(("soit", tmp, e, e[3], None))
                    avant.append(self.b_verifier(e[3]))
                    return ("var", tmp, e[3])
                return e
            if e[0] == "bin" and e[1] in ("&&", "||"):
                return ("bin", e[1], sortir(e[2]), e[3]) + e[4:]
            return tuple(sortir(x) for x in e)

        g = st[0]
        if g in ("soit", "affecter"):
            st = st[:2] + (sortir(st[2]),) + st[3:]
        elif g == "retour" and st[1] is not None:
            st = (g, sortir(st[1])) + st[2:]
        elif g == "si":
            st = (g, sortir(st[1])) + st[2:]
        elif g == "expr" and st[1][0] == "appel":
            st = (g, ("appel", st[1][1], sortir(st[1][2])) + st[1][3:]) + st[2:]
        elif g == "expr":
            st = (g, sortir(st[1])) + st[2:]
        return avant + [st]

    def b_echouer(self, l):
        self.suivant()
        self.attendre("(")
        m = self.expr()
        self.attendre(")")
        self.fin()
        if not self.b_actif():
            raise VtxError(f"ligne {l} : « echouer » s'écrit dans une fonction, hors d'une hypothèse, d'un « supposons » "
                           f"ou d'une boucle en segments")
        return [("expr", ("appel", "__vb_echouer", [m, self.b_texte(f"  dans {self.f_nom} (ligne {l})")], l), l)] + \
            self.b_action(l, False)

    def b_essayer(self, l):
        self.suivant()
        if not self.b_actif():
            raise VtxError(f"ligne {l} : « essayer » s'écrit dans une fonction, hors d'une hypothèse, d'un « supposons » "
                           f"ou d'une boucle en segments")
        self.ness += 1
        n = self.ness
        self.ctx.append(("essayer", n))
        corps = self.bloc()
        self.ctx.pop()
        nom, attrape = None, []
        if self.regard()[:2] == ("kw", "sinon"):
            self.suivant()
            if self.est_op("("):
                self.suivant()
                nom = self.nom_variable()
                self.attendre(")")
            attrape = self.bloc()
        prendre = ("appel", "__vb_prendre", [], l)
        if nom is None:
            tete = [("expr", prendre, l)]
        elif nom in self.vars_essai:
            tete = [("affecter", nom, prendre, l)]
        else:
            self.vars_essai.add(nom)
            if hasattr(self, "declarees"):
                self.declarees[nom] = "t"
            tete = [("soit", nom, prendre, l, None)]
        return [("pour", f"__ess{n}", ("nombre", 0), ("nombre", 1), corps, l, 1),
                ("si", ("bin", "!=", ("lire", 3, ("nombre", ERREUR_MESSAGE)), ("nombre", 0)), tete + attrape, None, l)]

    def serie(self):
        """« f(a): x, y, z; » : des appels en série. Les jetons sont réécrits en « f(a, x); f(a, y); f(a, z); », chaque
        appel portant la ligne de sa valeur ; sans arguments fixes, « f(): x, y; » donne « f(x); f(y); »."""
        t, i = self.t, self.i
        if not (t[i][0] == "id" and i + 1 < len(t) and t[i + 1][:2] == ("op", "(")):
            return
        prof, q = 0, i + 1
        while True:
            k, v, _ = t[q]
            if k == "eof":
                return
            if k == "op" and v in ("(", "[", "{"):
                prof += 1
            elif k == "op" and v in (")", "]", "}"):
                prof -= 1
                if prof == 0:
                    break
            q += 1
        if t[q + 1][:2] != ("op", ":"):
            return
        fixes = t[i + 2:q]
        nouveaux, debut, k_, prof = [], q + 2, q + 2, 0
        while True:
            k, v, l = t[k_]
            if k == "eof":
                raise VtxError(f"ligne {t[i][2]} : « ; » attendu à la fin des appels en série")
            if prof == 0 and k == "op" and v in (",", ";"):
                if k_ == debut:
                    raise VtxError(f"ligne {l} : une valeur attendue dans les appels en série (« f(a): x, y; »)")
                lv = t[debut][2]
                nouveaux += [("id", t[i][1], lv), ("op", "(", lv)] + [(a, b, lv) for a, b, _ in fixes]
                if fixes:
                    nouveaux.append(("op", ",", lv))
                nouveaux += list(t[debut:k_]) + [("op", ")", lv), ("op", ";", lv)]
                if v == ";":
                    break
                debut = k_ + 1
            elif k == "op" and v in ("(", "[", "{"):
                prof += 1
            elif k == "op" and v in (")", "]", "}"):
                prof -= 1
            k_ += 1
        bruts = getattr(t, "bruts", None)
        self.t = Jetons()
        self.t.extend(t[:i] + nouveaux + t[k_ + 1:])
        if bruts is not None:
            self.t.bruts = bruts[:i] + [str(v) for _, v, _ in nouveaux] + bruts[k_ + 1:]

    def instruction(self):
        self.serie()
        k, v, l = self.regard()
        if self.mode_b and k == "id" and v in ("echouer", "échouer") and self.regard(1)[:2] == ("op", "("):
            return self.b_echouer(l)
        if self.mode_b and k == "id" and v == "essayer" and self.regard(1)[:2] == ("op", "{"):
            return self.b_essayer(l)
        if k == "kw":
            self.suivant()
            if v == "soit":
                nom = self.nom_variable()
                t = self.type_opt()
                self.attendre("=")
                e = self.expr()
                self.fin()
                ls_ = getattr(self, "lambda_sig", None)
                if t is None and ls_ is not None and ls_[0] is e and ls_[1] is not None:
                    t = ls_[1]
                if hasattr(self, "declarees"):
                    self.declarees[nom] = t or TYPE_LITTERAL.get(e[0])
                return ("soit", nom, e, l, t)
            if v == "si":
                n0 = self.nappels
                cond = self.expr()
                nc = self.nappels != n0
                alors = self.bloc()
                sinon = None
                if self.regard()[:2] == ("kw", "sinon"):
                    self.suivant()
                    sinon = [self.instruction()] if self.regard()[:2] == ("kw", "si") else self.bloc()
                if nc and self.b_actif():
                    # 0.859t : la condition a appelé une fonction : vérifiée avant chaque branche
                    alors = [self.b_verifier(l)] + alors
                    sinon = [self.b_verifier(l)] + (sinon or [])
                return ("si", cond, alors, sinon, l)
            if v == "selon":
                return self.selon(l)
            if v == "tantque":
                n0 = self.nappels
                cond = self.expr()
                nc = self.nappels != n0
                self.ctx.append(("boucle",))
                corps = self.bloc()
                if nc and self.b_actif():
                    corps = [self.b_verifier(l)] + corps
                self.ctx.pop()
                return ("tantque", cond, corps, l)
            if v == "pour":
                nom = self.nom_variable()
                if hasattr(self, "declarees"):
                    self.declarees[nom] = "pour"
                annot = self.type_opt()
                if hasattr(self, "types_pour"):
                    self.types_pour[nom] = annot or "e"     # 0.859u : le type d'une variable de boucle capturée
                k2, v2, l2 = self.suivant()
                if not (k2 == "kw" and v2 == "dans"):
                    raise VtxError(f"ligne {l2} : « dans » attendu")
                a = self.expr()
                if not self.est_op(".."):
                    # pour x dans t { … } : chaque case d'un tableau dynamique, dans l'ordre
                    self.niter = getattr(self, "niter", 0) + 1
                    tt, kk = f"__it{self.niter}", f"__ik{self.niter}"
                    self.ctx.append(("boucle",))
                    corps = self.bloc()
                    self.ctx.pop()
                    if annot not in (None, "t", "f", "x"):
                        raise VtxError(f"ligne {l} : la variable d'une boucle « pour … dans » est un entier, un flottant ou un texte")
                    el = self.element(("var", tt, l), ("var", kk, l))
                    if annot == "f":
                        el = ("appel", "comme_flottant", [el], l)
                    elif annot == "x":
                        el = ("appel", "comme_flottant_petuar", [el], l)
                    x = ("soit", nom, el, l, annot, "chaque")
                    return [("soit", tt, a, l, None),
                            ("pour", kk, ("nombre", 0), ("appel", "longueur", [("var", tt, l)], l), [x] + corps, l, 1)]
                if annot is not None:
                    raise VtxError(f"ligne {l} : une boucle entre deux bornes compte en entiers : pas de type ici")
                self.attendre("..")
                b = self.expr()
                pas = 1
                if self.regard()[:2] == ("id", "par"):
                    self.suivant()
                    pas = self.ce(self.expr(), l)
                    if not 1 <= pas <= 0x7FFFFFFF:
                        raise VtxError(f"ligne {l} : pas de boucle invalide")
                nseg = 0
                if self.regard()[:2] == ("id", "en"):
                    self.suivant()
                    nseg = SEGMENTS_DEFAUT
                    if self.regard()[0] == "num":
                        nseg = self.suivant()[1]
                    k3, v3, l3 = self.suivant()
                    if not (k3 == "id" and v3 in ("segments", "bandes")):
                        raise VtxError(f"ligne {l3} : « segments » attendu après « en »")
                    # 0.77 : « en bandes » : les mêmes mots qu'« en segments » ; la promesse (chaque cœur n'écrit que
                    # dans sa part du cube, sans lire celle d'un autre) est notée pour la forge, qui la vérifie
                    if v3 == "bandes":
                        LIGNES_BANDES.add(l)
                    if not 2 <= nseg <= MAX_SEGMENTS:
                        raise VtxError(f"ligne {l} : nombre de segments entre 2 et {MAX_SEGMENTS}")
                    nseg = -(-nseg // CANAUX) * CANAUX   # multiple du nombre de cylindres : pas de cylindre à vide
                    if pas != 1:
                        raise VtxError(f"ligne {l} : une boucle en segments avance de 1 en 1")
                cumul = []
                if nseg and self.regard()[:2] == ("id", "cumulant"):
                    self.suivant()
                    while True:
                        k4, v4, l4 = self.suivant()
                        if k4 != "id" or v4 not in self.tableaux:
                            raise VtxError(f"ligne {l4} : nom de tableau attendu après « cumulant »")
                        et, base, taille, struct = self.tableaux[v4]
                        if struct in RANGES:
                            raise VtxError(f"ligne {l4} : un tableau de quits ou de logiques ne peut pas être cumulé")
                        n_mots = self.mots_tableau(taille, struct)
                        cumul.append((v4, (et, base, base + n_mots), et, base, n_mots))
                        if not self.est_op(","):
                            break
                        self.suivant()
                self.ctx.append(("segment",) if nseg else ("boucle",))
                corps = self.bloc()
                self.ctx.pop()
                if nseg:
                    self.verifier_segment(nom, corps, l)
                    if cumul:
                        verifier_cumul(corps, cumul, l)
                        self.cumul_utilise = True
                    self.nseg_id = getattr(self, "nseg_id", 0) + 1
                    return ("segments", nom, a, b, corps, l, nseg, self.nseg_id, tuple(cumul))
                return ("pour", nom, a, b, epissage_sur(nom, b, corps), l, pas)
            if v == "arrêter" or v == "continuer":
                self.fin()
                if self.ctx and self.ctx[-1][0] == "hyp":
                    raise VtxError(f"ligne {l} : « {v} » ne peut pas sortir d'une hypothèse : utilisez annuler ou valider")
                if self.ctx and self.ctx[-1][0] == "sup":
                    raise VtxError(f"ligne {l} : « {v} » ne peut pas sortir d'une lecture de « supposons » : utilisez écarter")
                if self.ctx and self.ctx[-1][0] == "essayer":
                    raise VtxError(f"ligne {l} : « {v} » ne peut pas sortir d'un « essayer » (une boucle autour : arrêtez-la "
                                   f"après)")
                return ("arreter" if v == "arrêter" else "continuer", l)
            if v == "hypothèse":
                if any(c[0] == "segment" for c in self.ctx):
                    raise VtxError(f"ligne {l} : pas d'hypothèse dans une boucle en segments")
                self.nhyp += 1
                n = self.nhyp
                self.ctx.append(("hyp", n))
                corps = self.bloc()
                self.ctx.pop()
                return self.abaisser_hypothese(n, self.abaisser(corps), l)
            if v == "annuler" or v == "valider":
                self.fin()
                if not (self.ctx and self.ctx[-1][0] == "hyp"):
                    raise VtxError(f"ligne {l} : « {v} » doit être directement dans une hypothèse, hors de toute boucle")
                return (v, l)
            if v == "retour":
                if any(c[0] == "hyp" for c in self.ctx):
                    raise VtxError(f"ligne {l} : « retour » interdit dans une hypothèse : validez ou annulez d'abord")
                if any(c[0] == "sup" for c in self.ctx):
                    raise VtxError(f"ligne {l} : « retour » interdit dans « supposons » : la supposition doit finir")
                e = None if self.fin_possible() else self.expr()
                self.fin()
                if getattr(self, "f_etat", False):
                    # 0.859n : dans une fonction à état : « retour inconnu; », « retour variable; », « retour faux; » rendent
                    # cet état (et 0) ; « retour x; » rend x, vrai (x calculé d'abord : il peut appeler une autre
                    # fonction à état)
                    place = ("nombre", ETAT_RESULTAT)
                    if e is None or e[0] == "qnombre" or (e[0] == "blit" and e[1] == 1):
                        code = 0 if e is None else e[1]
                        return [("ecrire", 3, place, ("nombre", code), l), ("retour", ("nombre", 0), l)]
                    self.netat = getattr(self, "netat", 0) + 1
                    tmp = f"__etat{self.netat}"
                    return [("soit", tmp, e, l, None), ("ecrire", 3, place, ("nombre", 2), l),
                            ("retour", ("var", tmp, l), l)]
                return ("retour", e, l)
            raise VtxError(f"ligne {l} : « {v} » inattendu ici")
        if k == "id" and v == "supposons" and self.regard(1)[0] == "id" and self.regard(2)[:2] == ("id", "parmi"):
            self.suivant()
            return self.supposons(l)
        if k == "id" and v in ("ecarter", "écarter") and self.regard(1)[:2] == ("op", ";"):
            ns = next((c[1] for c in reversed(self.ctx) if c[0] == "sup"), None)
            if ns is None:
                raise VtxError(f"ligne {l} : « écarter » n'a de sens que dans une lecture de « supposons »")
            self.suivant()
            self.fin()
            return [("affecter", f"__sup{ns}_e", ("nombre", 1), l), ("arreter", l)]
        if k == "id" and v == "exige" and any(c[0] == "sup" for c in self.ctx) and self.regard(1)[:2] != ("op", "="):
            # dans une lecture : un contrat ; s'il ne tient pas pour ce candidat, le candidat est écarté
            ns = next(c[1] for c in reversed(self.ctx) if c[0] == "sup")
            self.suivant()
            e = self.expr()
            self.fin()
            return [("si", e, [], [("affecter", f"__sup{ns}_e", ("nombre", 1), l), ("arreter", l)], l)]
        if k == "id" and v == "noter" and any(c[0] == "sup" for c in self.ctx) and self.regard(1)[:2] != ("op", "="):
            ns = next(c[1] for c in reversed(self.ctx) if c[0] == "sup")
            self.suivant()
            e = self.expr()
            self.fin()
            return [("affecter", f"__sup{ns}_n", e, l), ("affecter", f"__sup{ns}_o", ("nombre", 1), l)]
        if k == "id" and v == "tableau" and self.regard(1)[0] == "id" and self.regard(2)[:2] == ("op", "["):
            # tableau t[n]; dans une fonction : un tableau dynamique de n cases (sur le tas)
            self.suivant()
            nom = self.nom_variable()
            self.attendre("[")
            n = self.expr()
            self.attendre("]")
            self.fin()
            return ("soit", nom, ("appel", "tableau", [n], l), l, None)
        if k == "op" and v == "@":
            m = self.acces()
            self.attendre("=")
            e = self.expr()
            self.fin()
            return ("ecrire", m[1], m[2], e, l)
        if k == "id" and v in self.tableaux and self.regard(1)[:2] == ("op", "[") and self.tableaux[v][3] in RANGES:
            self.suivant()
            return self.ecrire_rangee(v, l)
        if k == "id" and v in self.tableaux and self.regard(1)[:2] == ("op", "["):
            self.suivant()
            et, adr, zone = self.case_tableau(v, l)
            self.attendre("=")
            e = self.expr()
            self.fin()
            return ("ecrire", et, adr, e, l, zone)
        if k == "id" and self.regard(1)[:2] == ("op", "="):
            self.suivant()
            self.suivant()
            e = self.expr()
            self.fin()
            return ("affecter", v, e, l)
        e = self.expr()
        if self.est_op("="):
            self.suivant()
            val = self.expr()
            self.fin()
            if e[0] == "champ_ref" or (e[0] == "champ" and len(e) == 3):
                return ("ecrire_champ", e[1], e[2], val, l)
            if e[0] == "lire" and len(e) == 3:
                return ("ecrire", e[1], e[2], val, l)
            raise VtxError(f"ligne {l} : on ne peut affecter qu'une variable, une case, un champ ou @étage[adresse]")
        self.fin()
        return ("expr", e, l)

    def verifier_segment(self, var, corps, l):
        """Un segment doit être indépendant des autres : il ne modifie aucune variable déclarée hors de la boucle,
        ni sa variable de boucle, et n'en sort pas (arrêter, retour, hypothèse)."""
        internes = set()

        def declarees(lst):
            for st in lst:
                if st[0] == "soit":
                    internes.add(st[1])
                elif st[0] in ("pour", "segments"):
                    internes.add(st[1])
                    declarees(st[4])
                elif st[0] == "si":
                    declarees(st[2])
                    if st[3]:
                        declarees(st[3])
                elif st[0] == "tantque":
                    declarees(st[2])

        def verifier(lst, profondeur):
            for st in lst:
                g = st[0]
                if g == "affecter" and (st[1] not in internes or st[1] == var):
                    raise VtxError(f"ligne {st[3]} : un segment ne peut pas modifier « {st[1]} », déclarée hors de la boucle "
                                   f"(chaque segment doit être indépendant : écrivez plutôt dans un tableau, à la case de l'indice)")
                if g == "arreter" and profondeur == 0:
                    raise VtxError(f"ligne {st[1]} : « arrêter » ne peut pas sortir d'une boucle en segments")
                if g == "retour":
                    raise VtxError(f"ligne {st[2]} : « retour » interdit dans une boucle en segments")
                if g == "si":
                    verifier(st[2], profondeur)
                    if st[3]:
                        verifier(st[3], profondeur)
                elif g in ("tantque",):
                    verifier(st[2], profondeur + 1)
                elif g in ("pour", "segments"):
                    verifier(st[4], profondeur + 1)

        declarees(corps)
        internes.discard(var)
        verifier(corps, 0)

    def supposons(self, l):
        """supposons X parmi [E1, …, En] { CORPS } [retenir R;] : chaque candidat est essayé à tour de rôle dans X ; le
        corps le lit dans une hypothèse (ce qu'il écrit en mémoire est défait), et peut l'écarter (écarter;) ou lui
        donner une note (noter E;). Après : X garde le candidat retenu, et R (un logique) dit comment : faux aucun
        survivant, vrai un seul (ou une meilleure note unique), inconnu plusieurs sans note, variable des ex aequo.
        Rendu en instructions ordinaires, les mêmes que vtxc128."""
        if any(c[0] == "segment" for c in self.ctx):
            raise VtxError(f"ligne {l} : pas de « supposons » dans une boucle en segments")
        x = self.nom_variable()
        self.suivant()                      # parmi
        self.attendre("[")
        cands = [self.expr()]
        while self.est_op(","):
            self.suivant()
            cands.append(self.expr())
        self.attendre("]")
        if len(cands) > 64:
            raise VtxError(f"ligne {l} : « supposons » essaie au plus 64 candidats")
        self.nsup = getattr(self, "nsup", 0) + 1
        ns = self.nsup
        self.nhyp += 1
        nh = self.nhyp
        self.ctx.append(("sup", ns))
        corps = self.bloc()
        self.ctx.pop()
        retenu = None
        alors = sinon = None
        if self.regard()[:2] == ("id", "retenir"):
            self.suivant()
            retenu = self.nom_variable()
            if not (self.regard()[:2] == ("id", "alors") and self.regard(1)[:2] == ("op", "{")):
                self.fin()
        if self.regard()[:2] == ("id", "alors") and self.regard(1)[:2] == ("op", "{"):
            # alors { … } : ce que le choix construit, joué une fois, pour le retenu, si le verdict est vrai ;
            # sinon { … } : dans les trois autres cas
            self.suivant()
            alors = self.bloc()
            if self.regard()[:2] == ("kw", "sinon"):
                self.suivant()
                sinon = self.bloc()
        h = lambda s_: f"__sup{ns}_{s_}"
        V = lambda s_: ("var", h(s_), l)
        N = lambda v_: ("nombre", v_)
        aff = lambda s_, e_: ("affecter", h(s_), e_, l)
        eq = lambda a_, b_: ("bin", "==", a_, b_)
        n = len(cands)

        def choisir(idx):
            # X = le candidat d'indice idx (une expression) : une chaîne de si sur l'indice
            ch = None
            for i in reversed(range(n)):
                br = [("affecter", x, V(f"c{i}"), l)]
                ch = ("si", eq(idx, N(i)), br, None if ch is None else [ch], l)
            return ch

        out = [("soit", h(f"c{i}"), c, l, None) for i, c in enumerate(cands)]
        out.append(("soit", x, V("c0"), l, None))
        for s_ in ("m", "max", "eg", "s", "f", "e", "o", "n"):
            out.append(("soit", h(s_), N(0), l, None))
        if retenu is not None:
            out.append(("soit", retenu, ("qnombre", 0), l, "q"))
        if alors is not None:
            out.append(("soit", h("ok"), N(0), l, None))
        meilleur = [aff("m", ("bin", "+", V("k"), N(1))), aff("max", V("n")), aff("eg", N(1))]
        noter = ("si", eq(V("m"), N(0)), list(meilleur),
                 [("si", ("bin", ".>", V("n"), V("max")), list(meilleur),
                   [("si", eq(V("n"), V("max")), [aff("eg", ("bin", "+", V("eg"), N(1)))], None, l)], l)], l)
        survit = [aff("s", ("bin", "+", V("s"), N(1))),
                  ("si", eq(V("s"), N(1)), [aff("f", V("k"))], None, l),
                  ("si", eq(V("o"), N(1)), [noter], None, l)]
        def ecrit(bloc):
            # une écriture en mémoire que l'hypothèse noterait (même parcours que abaisser_hypothese)
            for st in bloc:
                g = st[0]
                if g == "ecrire":
                    return True
                if g == "si" and (ecrit(st[2]) or (st[3] is not None and ecrit(st[3]))):
                    return True
                if (g == "tantque" and ecrit(st[2])) or (g == "pour" and ecrit(st[4])):
                    return True
            return False
        lire = self.abaisser([("pour", h("t"), N(0), N(1), corps, l, 1)])
        if ecrit(lire):
            # la lecture écrit en mémoire : elle est jouée dans une hypothèse, qui défait ces écritures
            lecture = self.abaisser_hypothese(nh, lire + [("annuler", l)], l)
        else:
            lecture = lire[0]
        tour = [choisir(V("k")), aff("e", N(0)), aff("o", N(0)), aff("n", N(0)), lecture,
                ("si", eq(V("e"), N(0)), survit, None, l)]
        out.append(("pour", h("k"), N(0), N(n), tour, l, 1))

        def verdict(q):
            v = [("affecter", retenu, ("qnombre", q), l)] if retenu is not None else []
            if alors is not None and q == 2:
                v.append(aff("ok", N(1)))
            return v
        fin = ("si", eq(V("s"), N(0)), [choisir(N(0))] + verdict(1),
               [("si", eq(V("s"), N(1)), [choisir(V("f"))] + verdict(2),
                 [("si", eq(V("m"), N(0)), [choisir(V("f"))] + verdict(0),
                   [("si", eq(V("eg"), N(1)), [choisir(("bin", "-", V("m"), N(1)))] + verdict(2),
                     [choisir(("bin", "-", V("m"), N(1)))] + verdict(3), l)], l)], l)], l)
        out.append(fin)
        if alors is not None:
            out.append(("si", eq(V("ok"), N(1)), alors, sinon, l))
        return out

    def abaisser_hypothese(self, n, corps, l):
        """Bloc d'hypothèse -> boucle à un tour. Les écritures mémoire écrites dans le bloc sont journalisées :
        annuler les défait, valider (ou la fin du bloc) les garde. Les variables locales ne sont pas défaites."""
        cpt = [0]

        def tmp():
            cpt[0] += 1
            return f"__t{n}_{cpt[0]}"

        def liste(bloc):
            out = []
            for st in bloc:
                out.extend(stm(st))
            return out

        def stm(st):
            g = st[0]
            if g == "ecrire":
                et, adr, v, ll = st[1], st[2], st[3], st[4]
                if isinstance(et, int) and et == 0:
                    raise VtxError(f"ligne {ll} : écriture dans l'étage 0 interdite dans une hypothèse")
                ta = tmp()
                out = [("soit", ta, adr, ll)]
                if et is None:
                    et = ("bin", ">>", ("var", ta, ll), ("nombre", 62))
                if isinstance(et, int):
                    out.append(("expr", ("appel", "__hyp_noter", [("nombre", et), ("var", ta, ll)], ll), ll))
                    out.append(("ecrire", et, ("var", ta, ll), v, ll))
                else:
                    te = tmp()
                    out.append(("soit", te, et, ll))
                    out.append(("expr", ("appel", "__hyp_noter", [("var", te, ll), ("var", ta, ll)], ll), ll))
                    out.append(("ecrire", ("var", te, ll), ("var", ta, ll), v, ll))
                return out
            if g == "annuler":
                return [("expr", ("appel", "__hyp_annuler", [("var", f"__h{n}", st[1])], st[1]), st[1]), ("arreter", st[1])]
            if g == "valider":
                return [("expr", ("appel", "__hyp_valider", [], st[1]), st[1]), ("arreter", st[1])]
            if g == "si":
                return [("si", st[1], liste(st[2]), None if st[3] is None else liste(st[3]), st[4])]
            if g == "tantque":
                return [("tantque", st[1], liste(st[2]), st[3])]
            if g == "pour":
                return [("pour", st[1], st[2], st[3], liste(st[4]), st[5], st[6] if len(st) > 6 else 1)]
            return [st]

        entree = ("soit", f"__h{n}", ("appel", "__hyp_debut", [], l), l)
        fin = ("expr", ("appel", "__hyp_valider", [], l), l)
        return ("pour", f"__hk{n}", ("nombre", 0), ("nombre", 1), [entree] + liste(corps) + [fin], l, 1)

    def mots_tableau(self, taille, struct):
        if struct in RANGES:
            return (taille + QPM - 1) // QPM
        return taille * (len(self.structs[struct]) if struct else 1)

    def case_rangee(self, nom, l):
        """Case d'un tableau de quits ou de logiques (32 par mot) : rend (étage, adresse du mot, décalage, zone, indice)."""
        et, base, taille, struct = self.tableaux[nom]
        zone = (et, base, base + self.mots_tableau(taille, struct))
        self.attendre("[")
        idx = self.expr()
        self.attendre("]")
        if idx[0] == "nombre" and idx[1] >= taille:
            raise VtxError(f"ligne {l} : indice {idx[1]} hors du tableau {nom} (taille {taille})")
        return et, base, zone, idx

    @staticmethod
    def mot_et_decalage(base, idx):
        adr = ("bin", ">>", idx, ("nombre", QSH))
        if base:
            adr = ("bin", "+", ("nombre", base), adr)
        return adr, ("bin", "*", ("bin", "&", idx, ("nombre", QPM - 1)), ("nombre", 2))

    def lire_rangee(self, nom, l):
        """Forme haute ("rangee_lire", nom, indice, ligne) : traduite après la lecture de la fonction (abaisser), une fois
        les boucles réécrites 32 éléments à la fois (vectoriser)."""
        _et, _base, _zone, idx = self.case_rangee(nom, l)
        if contient_appel(idx):
            raise VtxError(f"ligne {l} : l'indice d'un tableau de {self.tableaux[nom][3]} ne doit pas appeler de fonction : "
                           f"rangez-le d'abord dans une variable")
        return ("rangee_lire", nom, idx, l)

    def lire_rangee_basse(self, nom, idx, l):
        et, base, taille, struct = self.tableaux[nom]
        zone = (et, base, base + self.mots_tableau(taille, struct))
        if contient_appel(idx):
            raise VtxError(f"ligne {l} : l'indice d'un tableau de {self.tableaux[nom][3]} ne doit pas appeler de fonction : "
                           f"rangez-le d'abord dans une variable")
        adr, dec = self.mot_et_decalage(base, idx)
        v = ("appel", "__large", [("bin", "&", ("bin", ">>", ("lire", et, adr, zone), dec), ("nombre", 3))], l)
        return ("appel", "comme_logique", [v], l) if self.tableaux[nom][3] == "logique" else v

    def ecrire_rangee(self, nom, l):
        _et, _base, _zone, idx = self.case_rangee(nom, l)
        self.attendre("=")
        v = self.expr()
        self.fin()
        return ("rangee_ecrire", nom, idx, v, l)

    def ecrire_rangee_basse(self, nom, idx, v, l):
        """t[i] = v pour un tableau de quits ou de logiques : lecture du mot, remplacement du quit, écriture."""
        et, base, taille, struct = self.tableaux[nom]
        zone = (et, base, base + self.mots_tableau(taille, struct))
        if self.tableaux[nom][3] == "logique":
            v = ("appel", "__code_logique", [v], l)
        self.nrangee = getattr(self, "nrangee", 0) + 1
        qi, qv = f"__qi{self.nrangee}", f"__qv{self.nrangee}"
        adr, dec = self.mot_et_decalage(base, ("var", qi, l))
        nouveau = ("bin", "|", ("bin", "&", ("lire", et, adr, zone), ("non", ("bin", "<<", ("nombre", 3), dec))),
                   ("bin", "<<", ("bin", "&", ("var", qv, l), ("nombre", 3)), dec))
        return [("soit", qi, idx, l, "e"), ("soit", qv, v, l, "e"),
                ("ecrire", et, adr, ("appel", "__large", [nouveau], l), l, zone)]

    def abaisser(self, x):
        """Traduit les accès aux tableaux rangés (32 par mot) en lectures et écritures de mots."""
        if isinstance(x, list):
            out = []
            for y in x:
                if isinstance(y, tuple) and y and y[0] == "rangee_ecrire":
                    out.extend(self.ecrire_rangee_basse(y[1], self.abaisser(y[2]), self.abaisser(y[3]), y[4]))
                else:
                    out.append(self.abaisser(y))
            return out
        if isinstance(x, tuple) and x:
            if x[0] == "rangee_lire":
                return self.lire_rangee_basse(x[1], self.abaisser(x[2]), x[3])
            return tuple(self.abaisser(y) for y in x)
        return x

    def vectoriser(self, x):
        """Réécrit les boucles « pour i dans a..b { T[i] = … ; } » sur des tableaux rangés, quand chaque élément ne dépend
        que des éléments de même indice par des opérations quit par quit : les mots entiers sont traités 16 éléments
        d'un coup, les éléments du début et de la fin qui ne remplissent pas un mot restent traités un par un."""
        if isinstance(x, list):
            out = []
            for y in self.fondre(x):
                v = self.vectoriser(y)
                out.extend(v) if isinstance(v, list) else out.append(v)
            return out
        if not (isinstance(x, tuple) and x):
            return x
        if x[0] == "pour" and len(x) == 7 and x[6] == 1:
            r = self.boucle_vectorielle(x)
            if r is not None:
                return r
        return tuple(self.vectoriser(y) if isinstance(y, (list, tuple)) else y for y in x)

    def vectorisable(self, st):
        """La boucle se réécrit-elle mot par mot ? (sans rien changer : le compteur des réécritures est remis)"""
        n = getattr(self, "nvect", 0)
        r = self.boucle_vectorielle(st) is not None
        self.nvect = n
        return r

    def fondre(self, liste):
        """Fond les boucles voisines « pour i dans a..b » de même variable et mêmes bornes (un nombre, ou la même
        variable) quand chacune et la boucle fondue se réécrivent mot par mot : chaque élément ne dépend que des
        éléments de même indice, l'ordre des calculs d'un même indice est gardé ; une seule passe sur la mémoire au lieu
        de plusieurs. Une borne ne doit pas être l'accumulateur d'une des boucles."""
        out = []
        for y in liste:
            p = out[-1] if out else None
            if (p is not None and isinstance(y, tuple) and y[0] == "pour" and len(y) == 7 and y[6] == 1
                    and isinstance(p, tuple) and p[0] == "pour" and len(p) == 7 and p[6] == 1 and p[1] == y[1]
                    and meme_borne(p[2], y[2]) and meme_borne(p[3], y[3]) and self.vectorisable(p) and self.vectorisable(y)):
                fondue = ("pour", p[1], p[2], p[3], list(p[4]) + list(y[4]), p[5], 1)
                bornes = {b[1] for b in (p[2], p[3]) if b[0] == "var"}
                accus = {r_[0] for s_ in fondue[4] for r_ in [self.reduction(s_, p[1]) if s_[0] != "rangee_ecrire" else None]
                         if r_}
                if not (bornes & accus) and self.vectorisable(fondue):
                    out[-1] = fondue
                    continue
            out.append(y)
        return out

    @staticmethod
    def noms_lus(x, acc):
        if isinstance(x, tuple) and x:
            if x[0] == "var":
                acc.add(x[1])
            for y in x[1:]:
                Analyseur.noms_lus(y, acc)
        elif isinstance(x, list):
            for y in x:
                Analyseur.noms_lus(y, acc)
        return acc

    def sortes_lues(self, x, acc):
        if isinstance(x, tuple) and x:
            if x[0] == "rangee_lire":
                acc.add(self.tableaux[x[1]][3])
            for y in x[1:]:
                self.sortes_lues(y, acc)
        elif isinstance(x, list):
            for y in x:
                self.sortes_lues(y, acc)
        return acc

    def reduction(self, s_, var):
        """Reconnaît « n = n + E » (somme des éléments) et « si E1 == E2 { n = n + 1; } » (ou !=) : rend
        (n, sorte d'opération, expressions) ou None."""
        if s_[0] == "affecter" and s_[2][0] == "bin" and s_[2][1] == "+" and s_[2][2][:2] == ("var", s_[1]):
            return s_[1], "somme", [s_[2][3]]
        if (s_[0] == "si" and s_[3] is None and len(s_[2]) == 1 and s_[1][0] == "bin" and s_[1][1] in ("==", "!=")
                and s_[2][0][0] == "affecter" and s_[2][0][2][0] == "bin" and len(s_[2][0][2]) == 4
                and isinstance(s_[2][0][2][2], tuple) and len(s_[2][0][2][2]) >= 3
                and s_[2][0][2] == ("bin", "+", ("var", s_[2][0][1], s_[2][0][2][2][2]), ("nombre", 1))):
            return s_[2][0][1], s_[1][1], [s_[1][2], s_[1][3]]
        return None

    def boucle_vectorielle(self, st):
        _g, var, a, b, corps, l, _pas = st
        if not corps:
            return None
        ecritures, reductions = [], []
        for s_ in corps:
            if s_[0] == "rangee_ecrire" and s_[2][:2] == ("var", var):
                ecritures.append(s_)
                continue
            r_ = self.reduction(s_, var)
            if r_ is None or r_[0] == var:
                return None
            reductions.append(r_)
        accus = [r_[0] for r_ in reductions]
        if len(set(accus)) != len(accus):
            return None
        for s_ in corps:                         # un accumulateur n'est lu que par sa propre mise à jour
            lus = self.noms_lus(s_, set())
            r_ = self.reduction(s_, var) if s_[0] != "rangee_ecrire" else None
            if any(n_ in lus for n_ in accus if not (r_ and r_[0] == n_)):
                return None
        sortes = {self.tableaux[s_[1]][3] for s_ in ecritures} | self.sortes_lues(corps, set())
        if len(sortes) != 1:
            return None
        sorte = sortes.pop()
        mots = []
        for s_ in ecritures:
            w = self.mot_vectoriel(s_[3], var, sorte)
            if w is None:
                return None
            mots.append((s_[1], w, s_[4]))
        sommes = []
        for n_, genre, es in reductions:
            ws = [self.mot_vectoriel(e_, var, sorte) for e_ in es]
            if None in ws or not any(self.sortes_lues(e_, set()) for e_ in es) or not all(self.propre(e_) for e_ in es):
                return None
            if genre == "somme":
                if sorte != "quits":
                    return None
                w = ws[0]                        # somme des 32 quits : bits bas + 2 × bits hauts
                c = ("bin", "+", ("appel", "nb_bits", [("bin", "&", w, ("nombre", BITS_F))], l),
                     ("bin", "*", ("nombre", 2), ("appel", "nb_bits", [("bin", "&", w, ("nombre", BITS_V))], l)))
            else:
                c = ("appel", "nb_bits", [("appel", "qegal", ws, l)], l)
            c = ("appel", "__large", [c], l)
            if genre == "!=":
                c = ("bin", "-", ("nombre", QPM), c)
            sommes.append(("affecter", n_, ("bin", "+", ("var", n_, l), c), l))
        self.nvect = getattr(self, "nvect", 0) + 1
        n = self.nvect
        va, vb, vh, vt, vk = (f"__v{c}{n}" for c in "abhtk")
        V = lambda nom: ("var", nom, l)
        # les écritures et les comptes dans l'ordre du corps : un compte qui lit un tableau écrit plus loin dans la
        # boucle lit l'ancien mot, comme l'élément lisait l'ancien élément
        corps_mots = []
        im, isom = iter(mots), iter(sommes)
        for s_ in corps:
            if s_[0] != "rangee_ecrire":
                corps_mots.append(next(isom))
                continue
            nom, w, ln = next(im)
            et, base, taille, struct = self.tableaux[nom]
            zone = (et, base, base + self.mots_tableau(taille, struct))
            corps_mots.append(("ecrire", et, ("bin", "+", ("nombre", base), V(vk)) if base else V(vk),
                               ("appel", "__large", [w], ln), ln, zone))
        return [
            ("soit", va, a, l, "e"),
            ("soit", vb, b, l, "e"),
            ("soit", vh, ("bin", "&", ("bin", "+", V(va), ("nombre", QPM - 1)), ("non", ("nombre", QPM - 1))), l, "e"),
            ("si", ("bin", ">", V(vh), V(vb)), [("affecter", vh, V(vb), l)], None, l),
            ("soit", vt, ("bin", "&", V(vb), ("non", ("nombre", QPM - 1))), l, "e"),
            ("si", ("bin", "<", V(vt), V(vh)), [("affecter", vt, V(vh), l)], None, l),
            ("pour", var, V(va), V(vh), corps, l, 1),
            ("pour", vk, ("bin", ">>", V(vh), ("nombre", QSH)), ("bin", ">>", V(vt), ("nombre", QSH)), corps_mots,
             l, 1),
            ("pour", var, V(vt), V(vb), corps, l, 1),   # abaisser en fait une copie distincte du corps
        ]

    def propre(self, e):
        """Vrai si la valeur d'un élément ne tient que dans son quit (les 31 autres quits du mot restent à 0) : condition
        pour qu'une somme ou une comparaison d'éléments se calcule 32 à la fois. cmp3 et qegal remplissent les autres
        quits (3 ou 1) ; une constante doit valoir 0 à 3."""
        g = e[0]
        if g in ("rangee_lire", "qnombre", "blit"):
            return True
        if g == "nombre":
            return e[1] <= 3
        if g == "appel":
            if e[1] == "comme_logique":
                return True
            if e[1] in ("cmp3", "qegal"):
                return False
            return all(self.propre(a_) for a_ in e[2])
        if g == "bin":
            return self.propre(e[2]) and self.propre(e[3])
        return False

    def mot_vectoriel(self, e, var, sorte):
        """Le même calcul sur 32 éléments à la fois, ou None si un élément pourrait dépendre d'un autre."""
        g = e[0]
        if g == "rangee_lire":
            if e[2][:2] != ("var", var) or self.tableaux[e[1]][3] != sorte:
                return None
            et, base, taille, struct = self.tableaux[e[1]]
            zone = (et, base, base + self.mots_tableau(taille, struct))
            k = ("var", f"__vk{getattr(self, 'nvect', 0) + 1}", e[3])
            return ("lire", et, ("bin", "+", ("nombre", base), k) if base else k, zone)
        if sorte == "logique" and g in ("qnombre", "blit"):
            return ("nombre", e[1] * BITS_F)
        if sorte == "quits" and g == "nombre":
            return ("nombre", (e[1] & 3) * BITS_F)
        if g == "appel":
            nom, args = e[1], e[2]
            if nom in ("comme_logique", "entier") and len(args) == 1:
                return self.mot_vectoriel(args[0], var, sorte)
            quit_par_quit = OPS_LOGIQUES if sorte == "logique" else ("min4", "max4", "addm4", "cmp3", "qegal")
            if nom in quit_par_quit:
                ws = [self.mot_vectoriel(a, var, sorte) for a in args]
                return None if None in ws else ("appel", nom, ws, e[3])
            return None
        if sorte == "quits" and g == "bin" and e[1] in ("&", "|", "^"):
            wa, wb = self.mot_vectoriel(e[2], var, sorte), self.mot_vectoriel(e[3], var, sorte)
            return None if None in (wa, wb) else ("bin", e[1], wa, wb)
        return None

    def case_tableau(self, nom, l):
        """Case de tableau (ou champ de structure) : rend (étage, expression d'adresse, zone (étage, début, fin))."""
        et, base, taille, struct = self.tableaux[nom]
        zone = (et, base, base + self.mots_tableau(taille, struct))
        self.attendre("[")
        idx = self.expr()
        self.attendre("]")
        if idx[0] == "nombre" and idx[1] >= taille:
            raise VtxError(f"ligne {l} : indice {idx[1]} hors du tableau {nom} (taille {taille})")
        if struct is None:
            return et, (idx if base == 0 else ("bin", "+", ("nombre", base), idx)), zone
        self.attendre(".")
        k, champ, l2 = self.suivant()
        champs = self.structs[struct]
        if k != "id" or champ not in champs:
            raise VtxError(f"ligne {l2} : champ inconnu « {champ} » dans la structure {struct}")
        pos = idx if len(champs) == 1 else ("bin", "*", idx, ("nombre", len(champs)))
        return et, ("bin", "+", ("nombre", base + champs.index(champ)), pos), zone

    def acces(self):
        self.attendre("@")
        if self.est_op("["):
            # @[a] : l'adresse longue a telle quelle (étage, fréquence et #RRGGBB dedans)
            l = self.regard()[2]
            self.suivant()
            a = self.expr()
            self.attendre("]")
            return ("mem", None, a, l)
        if self.est_op("("):
            self.suivant()
            e = self.expr()
            self.attendre(")")
            l = self.regard()[2]
        else:
            k, e, l = self.suivant()
            if k == "id" and e in self.consts:
                k, e = "num", self.consts[e]
            if k != "num" or e > 3:
                raise VtxError(f"ligne {l} : numéro d'étage attendu (0 à 3)")
        self.attendre("[")
        a = self.expr()
        self.attendre("]")
        return ("mem", e, a, l)

    def expr(self, niveau=0):
        if niveau == len(NIVEAUX):
            return self.unaire()
        gauche = self.expr(niveau + 1)
        while self.est_op(*NIVEAUX[niveau]):
            j = self.suivant()
            gauche = self.binaire(j[1], gauche, self.expr(niveau + 1), j[2])
        return gauche

    def binaire(self, op, a, b, l):
        """Opérateurs signés (complément à deux) : ./ .% .>> .< .<= .> .>= restent dans l'arbre ; le générateur les
        traduit selon le type (DIVS, MODS, SAR ; comparaisons par bascule du bit de signe)."""
        return ("bin", op, a, b)

    def unaire(self):
        if self.est_op("~"):
            self.suivant()
            return ("non", self.unaire())
        if self.est_op("!"):
            self.suivant()
            return ("non_log", self.unaire())
        if self.est_op("-"):
            self.suivant()
            return ("bin", "-", ("nombre", 0), self.unaire())
        e = self.primaire()
        if getattr(self, "dans_reaction", False) and e[0] in ("nombre", "fnombre", "xnombre") \
                and symbole_unite(*self.regard()[:2]):
            return self.avec_unite(e)
        while self.est_op(".", "["):
            if self.est_op("["):
                # t[i] d'un tableau dynamique (tableau(n), [a, b, c]) : la case i de son bloc de données
                lb = self.regard()[2]
                self.suivant()
                i = self.expr()
                self.attendre("]")
                # 0.69b : l'indice passe par __borne (hors du tableau : la machine s'arrête et dit la ligne), quand la
                # poignée se relit sans rien changer (une variable, ou la case d'un tableau : t[i][j]) ; pas dans le
                # prélude (son code est sûr, et le vérifier ralentirait tout)
                # 0.69c : « constante __SANS_BORNES = 1; » (l'épissage rapide, après l'épreuve) les retire toutes
                if not self.en_prelude and (LDT_STT or "__SANS_BORNES" not in self.consts) and (e[0] == "var" or (
                        e[0] == "champ_ref" and isinstance(e[1], tuple) and e[1][0] == "var") or (e[0] == "lire" and len(e) == 3 and e[1] == 3
                                                              and e[2][0] == "bin" and e[2][1] == "+"
                                                              and e[2][2][0] == "lire")):
                    i = ("appel", "__borne", [i, e, ("nombre", lb)], lb)
                e = self.element(e, i)
                continue
            self.suivant()
            k, v, l = self.suivant()
            if k != "id":
                raise VtxError(f"ligne {l} : champ attendu après « . »")
            if v == "q":
                self.attendre("(")
                i = self.expr()
                self.attendre(")")
                e = ("quit", e, i)
            elif v in ("r", "v", "b", "a"):
                e = ("champ", e, v)
            else:
                e = ("champ_ref", e, v, l)     # champ d'une structure désignée par une référence
        return e

    @staticmethod
    def element(h, i):
        """La case i d'un tableau dynamique : la poignée h (étage 3) contient la longueur, la capacité et l'adresse
        des données ; les données sont dans l'étage 3."""
        d = ("lire", 3, ("bin", "+", h, ("nombre", 2)))
        return ("lire", 3, ("bin", "+", d, i))

    def primaire(self):
        k, v, l = self.regard()
        if k == "kw" and v == "fonction" and self.regard(1)[:2] == ("op", "("):
            return self.fonction_sans_nom(l)
        if k == "num":
            self.suivant()
            if v > MASK:
                raise VtxError(f"ligne {l} : nombre trop grand pour 64 bits")   # 0.833 : « dunon; »
            return ("nombre", v)
        if k == "flt":
            self.suivant()
            return ("fnombre", v)
        if k == "sflt":
            self.suivant()
            return ("snombre", v)
        if k == "num32":
            self.suivant()
            return ("inombre", v)
        if k == "wlg":
            self.suivant()
            return ("wnombre", v)
        if k == "pqf":
            self.suivant()
            return ("xnombre", v)
        if k == "pnt":
            self.suivant()
            return ("pnombre", v)
        if k == "str":
            self.suivant()
            n = self.textes.setdefault(v, len(self.textes))
            return ("etiq", f"TEXTE{n}")
        if k == "id":
            self.suivant()
            if v in ("vrai", "faux"):
                # double sens : entier 1 / 0 (comme avant), ou logique là où un logique est attendu
                return ("blit", LOGIQUES[v], 1 if v == "vrai" else 0)
            if v in LOGIQUES:
                return ("qnombre", LOGIQUES[v])
            if v in self.tableaux and self.est_op("[") and self.tableaux[v][3] in RANGES:
                return self.lire_rangee(v, l)
            if v in self.tableaux and self.est_op("["):
                et, adr, zone = self.case_tableau(v, l)
                return ("lire", et, adr, zone)
            if v in self.structs and self.est_op("{"):
                # construction : Nom { champ: valeur, … } ; les champs non nommés valent 0 (nul)
                self.suivant()
                valeurs = []
                while not self.est_op("}"):
                    k3, champ, l3 = self.suivant()
                    if k3 != "id" or champ not in self.structs[v]:
                        raise VtxError(f"ligne {l3} : champ inconnu « {champ} » dans la structure {v}")
                    if champ in [c for c, _e in valeurs]:
                        raise VtxError(f"ligne {l3} : le champ « {champ} » est donné deux fois")
                    self.attendre(":")
                    valeurs.append((champ, self.expr()))
                    if self.est_op(","):
                        self.suivant()
                self.attendre("}")
                return ("construire", v, valeurs, ("appel", "nouveau", [("nombre", len(self.structs[v]))], l), l)
            if v == "nouveau_de" and self.est_op("("):
                self.suivant()
                k2, nom, l2 = self.suivant()
                if k2 != "id" or nom not in self.structs:
                    raise VtxError(f"ligne {l2} : nom de structure attendu dans nouveau_de()")
                self.attendre(")")
                return ("nouveau_de", nom, ("appel", "nouveau", [("nombre", len(self.structs[nom]))], l), l)
            if self.est_op("("):
                self.suivant()
                args = []
                while not self.est_op(")"):
                    args.append(self.expr())
                    if self.est_op(","):
                        self.suivant()
                self.attendre(")")
                self.nappels += 1
                return ("appel", v, args, l)
            if v in self.consts:
                c = self.consts[v]
                if isinstance(c, tuple):
                    return {"f": "fnombre", "s": "snombre", "i": "inombre", "w": "wnombre", "x": "xnombre",
                            "p": "pnombre"}[c[0]], c[1]
                return ("nombre", c)
            return ("var", v, l)
        if k == "op" and v == "(":
            self.suivant()
            e = self.expr()
            self.attendre(")")
            return e
        if k == "op" and v == "@":
            m = self.acces()
            return ("lire", m[1], m[2])
        if k == "op" and v == "[":
            # [a, b, c] : un tableau dynamique neuf, rempli
            self.suivant()
            vals = []
            while not self.est_op("]"):
                vals.append(self.expr())
                if self.est_op(","):
                    self.suivant()
            self.attendre("]")
            t = ("appel", "tableau", [("nombre", len(vals))], l)
            for j, x in enumerate(vals):
                t = ("appel", "__remplir", [t, ("nombre", j), x], l)
            return t
        raise VtxError(f"ligne {l} : expression attendue")


PRELUDE = """
// les constantes de la bibliothèque mathématique du flottant de 128 bits (maths/constantes128.py)
constante __X_LN2_HAUT = 6.9314718055994530941723154115927820850644e-1Q;
constante __X_LN2_BAS = 5.8029889835956905832474927907501940845467e-25Q;
constante __X_INV_LN2 = 1.4426950408889634073599246810018921374266e0Q;
constante __X_PI2_1 = 1.5707963267948966192313210548080350910036e0Q;
constante __X_PI2_2 = 6.3683171635109501396177662014579131818934e-25Q;
constante __X_PI2_3 = 5.5622711043168266913366080774328491080069e-50Q;
constante __X_DEUX_SUR_PI = 6.3661977236758134307553505349005744813784e-1Q;
constante __X_PI = 3.1415926535897932384626433832795028841972e0Q;
constante __X_PI2 = 1.5707963267948966192313216916397514420986e0Q;
constante __X_RACINE2 = 1.4142135623730950488016887242096980785697e0Q;
constante __X_ATAN_DEMI = 4.6364760900080611621425623146121440202854e-1Q;
constante __X_PI4 = 7.8539816339744830961566084581987572104929e-1Q;
constante __X_ATAN_3DEMIS = 9.8279372324732906798571061101466601449688e-1Q;
constante __X_EXP_MAX = 1.1355137111933024058873096613727848538020e4Q;
constante __X_EXP_MIN = 0 - 1.1431383301794618042908992147088247960701e4Q;
fonction abs(x) { si x .< 0 { retour 0 - x; } retour x; }
fonction inf(a, b) { retour a .< b; }
fonction sup(a, b) { retour a .> b; }
fonction __hyp_debut() {
    soit d = @3[16777201];
    si d == 0 { @3[16777200] = 15728640; }
    @3[16777201] = d + 1;
    retour @3[16777200];
}
fonction __hyp_noter(e, a) {
    soit p = @3[16777200];
    @3[p] = e;
    @3[p + 1] = a;
    @3[p + 2] = @(e)[a];
    @3[16777200] = p + 3;
}
fonction __hyp_valider() { @3[16777201] = @3[16777201] - 1; }
fonction __hyp_annuler(p0) {
    soit p = @3[16777200];
    tantque p > p0 {
        p = p - 3;
        @(@3[p])[@3[p + 1]] = @3[p + 2];
    }
    @3[16777200] = p0;
    @3[16777201] = @3[16777201] - 1;
}
fonction divs(a, b) { retour a ./ b; }
fonction mods(a, b) { retour a .% b; }
fonction asr(a, n) { retour a .>> n; }
fonction signe(x) { si x == 0 { retour 0; } si x .< 0 { retour 0 - 1; } retour 1; }
fonction min(a, b) { si a < b { retour a; } retour b; }
fonction max(a, b) { si a > b { retour a; } retour b; }
fonction poids(ecart, temperature) {
    soit d = ecart >> temperature;
    si d < 16 { retour 65536 >> d; }
    retour 0;
}
fonction gdotn(ea, a, eb, b, n) {
    soit s = 0;
    pour i dans 0..n { s = s + gdot(@(ea)[a + i], @(eb)[b + i]); }
    retour s;
}
fonction copier(ed, d, es, s, n) {
    pour i dans 0..n { @(ed)[d + i] = @(es)[s + i]; }
}
fonction melange(ev, bv, ep, bp, decalage, n) {
    soit s = 0;
    pour i dans 0..n { s = s + @(ep)[bp + i] * ((@(ev)[bv + i] >> decalage) & 65535); }
    retour s;
}
// une adresse longue : étage (bits 63-62), fréquence du cube (bits 47-24), #RRGGBB (bits 23-0)
fonction cube_adresse(etage, frequence, a) {
    retour (etage << 62) | ((frequence & 16777215) << 24) | (a & 16777215);
}
// un texte : l'adresse longue d'un bloc (longueur, puis un caractère par mot) ; écrit dans le programme, il est à
// l'étage 0 avec le code ; fabriqué, il est dans le tas (étage 3)
fonction longueur(t) {
    retour @[t];
}
fonction car(t, i) {
    retour @[t + 1 + i];
}
fonction changer_car(t, i, c) {
    @[t + 1 + i] = c;
}
fonction texte_egal(a, b) {
    soit n = longueur(a);
    si n != longueur(b) {
        retour 0;
    }
    pour i dans 0..n {
        si car(a, i) != car(b, i) {
            retour 0;
        }
    }
    retour 1;
}
fonction nouveau(n) {
    // chaque bloc a un mot d'en-tête (sa taille) juste avant lui ; un bloc libéré de la bonne taille est repris
    // d'abord (listes par taille en @3[14680064 + taille], la liste 0 pour les grands blocs). Rend l'adresse longue
    // du bloc (étage 3).
    si n == 0 {
        n = 1;
    }
    si n <= 64 {
        soit t = @3[14680064 + n];
        si t != 0 {
            @3[14680064 + n] = @3[t];
            @3[t - 1] = n;
            liberer_brin(0xC000000000000000 + t, n);
            __service(26, t + n * 16777216);
            retour 0xC000000000000000 + t;
        }
    }
    // un grand bloc libre (premier assez grand) ; ce qui dépasse redevient un bloc libre
    soit prec = 0;
    soit g = @3[14680064];
    tantque g != 0 {
        soit taille = @3[g - 1] & 16777215;
        si taille >= n {
            si prec == 0 {
                @3[14680064] = @3[g];
            } sinon {
                @3[prec] = @3[g];
            }
            si taille >= n + 2 {
                __rendre_suite(g + n, g + taille);
                taille = n;
            }
            @3[g - 1] = taille;
            liberer_brin(0xC000000000000000 + g, taille);
            __service(26, g + taille * 16777216);
            retour 0xC000000000000000 + g;
        }
        prec = g;
        g = @3[g];
    }
    soit p = @3[14680056];
    si p == 0 {
        p = 8388608;
    }
    si p + n + 1 > 14080048 {
        // le tas est plein (les 600 000 derniers mots restent au ramasse-miettes) : une purge, puis un second essai
        @3[14680056] = p;
        // pas de purge automatique si la dernière n'a rendu presque rien (le tas est vraiment plein : on ne s'acharne
        // pas, nouveau rend nul) ; une purge demandée (ramasser) lève cette interdiction
        si @3[14680252] == 0 && @3[14680253] == 0 {
            @3[14680252] = 1;
            soit libres = ramasser();
            @3[14680252] = 0;
            si libres < 355715 {
                @3[14680253] = 1;
            }
            si libres > n {
                retour nouveau(n);
            }
        }
        retour 0;
    }
    @3[p] = n;
    @3[14680056] = p + n + 1;
    liberer_brin(0xC000000000000001 + p, n);
    // le bloc remis à zéro par la machine, d'un coup (0.6k ; une boucle de neuf instructions par mot avant)
    __service(26, p + 1 + n * 16777216);
    retour 0xC000000000000001 + p;
}
// un bloc libre d'en-tête h0, qui s'étend jusqu'à h1 (exclu) : rangé dans la liste de sa taille
fonction __rendre_suite(h0, h1) {
    soit taille = h1 - h0 - 1;
    @3[h0] = taille | 2147483648;
    soit k = taille;
    si k > 64 {
        k = 0;
    }
    @3[h0 + 1] = @3[14680064 + k];
    @3[14680064 + k] = h0 + 1;
}
// le tas est plein : le programme s'arrête avec un message clair (au lieu d'écrire à l'adresse 0)
// 0.69b : l'indice d'un t[i] : hors du tableau, la machine s'arrête et dit la ligne (le service 32 retient l'indice,
// le 33 arrête : longueur << 24 | ligne) ; pour le juge, une lecture de l'étage 3, rien de plus
fonction __borne(i, h, ligne) {
    si i >= @3[h] {
        __service(32, i);
        __service(33, @3[h] * 16777216 + ligne);
    }
    retour i;
}
fonction __verifier(h) {
    si h == 0 {
        __service(10, 0);
    }
    retour h;
}
fonction liberer(h) {
    soit p = h & 16777215;
    si p <= 8388608 || p >= @3[14680056] {
        retour;
    }
    soit taille = @3[p - 1];
    si taille >= 2147483648 || brin(0xC000000000000000 + p) == 1 {
        retour;                    // déjà libre, ou fixé (ADN) : un bloc fixé ne se libère pas
    }
    liberer_brin(0xC000000000000000 + p, taille);
    @3[p - 1] = taille | 2147483648;
    soit k = taille;
    si k > 64 {
        k = 0;
    }
    @3[p] = @3[14680064 + k];
    @3[14680064 + k] = p;
}
// ---- le brin de chaque mot : 0 libre, 1 ADN (fixé : le résultat, en lecture seule), 2 ARN (le travail)
// fixer(h) : le bloc du tas désigné par h (texte, structure, poignée) devient de l'ADN ; une écriture dessus arrête la
// machine ; il ne sera jamais libéré. Rend h.
// 0.863 : le tas d'un moment. m = marquer_tas() ; … ; rendre_tas(m) : tout ce qui a été pris dans le tas depuis est rendu
// d'un coup (les textes d'une image, d'un tour de boucle). Rien de ce qui a été fait entre les deux ne doit plus servir.
fonction marquer_tas() {
    soit p = @3[14680056];
    si p == 0 {
        p = 8388608;
    }
    retour (@3[14680254] << 32) | p;
}
fonction rendre_tas(m0) {
    // 0.864 : un ramassage est passé entre les deux : la marque ne borne plus rien, le prochain ramassage rendra le reste
    si (m0 >> 32) != @3[14680254] {
        retour 0;
    }
    soit m = m0 & 4294967295;
    si m < 8388608 || m > @3[14680056] {
        retour 0;
    }
    // les blocs libres au-dessus de la marque quittent les listes
    pour t dans 0..65 {
        soit prec = 0;
        soit g = @3[14680064 + t];
        tantque g != 0 {
            soit suite = @3[g];
            si g >= m {
                si prec == 0 {
                    @3[14680064 + t] = suite;
                } sinon {
                    @3[prec] = suite;
                }
            } sinon {
                prec = g;
            }
            g = suite;
        }
    }
    @3[14680056] = m;
    retour 1;
}
fonction fixer(h) {
    soit p = h & 16777215;
    si (h >> 62) == 3 && p > 8388608 && p < @3[14680056] {
        marquer_adn(0xC000000000000000 + p, @3[p - 1] & 16777215);
    }
    retour h;
}
// copier_arn(h) : une copie de travail (ARN) du bloc h, modifiable ; un texte écrit dans le programme se copie aussi
fonction copier_arn(h) {
    soit n = 0;
    si (h >> 62) == 0 {
        n = @[h] + 1;
    } sinon {
        n = @3[(h & 16777215) - 1] & 16777215;
    }
    soit r = __verifier(nouveau(n));
    pour i dans 0..n {
        @[r + i] = @[h + i];
    }
    marquer_arn(r, n);
    retour r;
}
// les mêmes pour un tableau dynamique : la poignée et ses données
// 0.862 : les fonctions ADN : le cube des réponses (l'étage 2, la fréquence 5210 : 65536 places de 8 mots : la fonction,
// ses quatre paramètres, sa réponse). chercher : la place de la réponse, ou celle où l'écrire (ou une place toujours vide
// quand les seize essais sont pris : la réponse sera recalculée, jamais fausse)
fonction __adn_chercher(k, a, b, c, d) {
    soit h = ((k ^ a) * 11400714819323198485) & 18446744073709551615;
    h = (((h ^ (h >> 29)) ^ b) * 11400714819323198485) & 18446744073709551615;
    h = (((h ^ (h >> 29)) ^ c) * 11400714819323198485) & 18446744073709551615;
    h = (((h ^ (h >> 29)) ^ d) * 11400714819323198485) & 18446744073709551615;
    h = h >> 40;
    soit n = 0;
    tantque n < 16 {
        soit p = 87409295360 + ((h + n) & 65535) * 8;
        soit q = @2[p];
        si q == 0 {
            retour p;
        }
        si q == k && @2[p + 1] == a && @2[p + 2] == b && @2[p + 3] == c && @2[p + 4] == d {
            retour p;
        }
        n = n + 1;
    }
    retour 87409819648;
}
fonction __adn_fixer(k, a, b, c, d, r) {
    soit p = __adn_chercher(k, a, b, c, d);
    si @2[p] == 0 && p != 87409819648 {
        @2[p + 1] = a;
        @2[p + 2] = b;
        @2[p + 3] = c;
        @2[p + 4] = d;
        @2[p + 5] = r;
        @2[p] = k;
        marquer_adn(9223372036854775808 + p, 6);
    }
    retour r;
}
fonction fixer_tableau(t) {
    fixer(t);
    fixer(0xC000000000000000 + @3[(t & 16777215) + 2]);
    retour t;
}
fonction copier_arn_tableau(t) {
    soit r = copie(t);
    marquer_arn(r, 3);
    marquer_arn(0xC000000000000000 + @3[(r & 16777215) + 2], @3[(r & 16777215) + 1]);
    retour r;
}
// 0.859n : les fermetures (« fonction(a) { … } » dans une expression) : la boîte d'ARN des variables partagées (une
// par appel de la fonction qui en écrit) ; la fermeture : [0 sa fonction, 1 vit (appels par phase, 0 : sans compte),
// 2 sa boîte, 3 ses places (un bit chacune), 4 appels faits, 5 dure (millisecondes par phase, 0 : sans), 6 sa naissance,
// 7 son sort (0 en vie, 1 confirmée, 2 morte), 8 les places qu'elle efface à sa mort (les siennes seules)].
// Trois phases : vive (vrai), fanée (inconnu : elle travaille encore, sa mémoire vieillit), morte (faux : ses places
// effacées, l'appel ne fait rien) ; « vit N » : N appels par phase ; « dure D » : D millisecondes par phase.
fonction __boite_neuve(n) {
    soit b = __verifier(nouveau(n));
    marquer_arn(b, n);
    retour b;
}

fonction __fermer(code, vit, dure, boite, places, efface) {
    soit c = __verifier(nouveau(9));
    @[c] = code;
    @[c + 1] = vit;
    @[c + 2] = boite;
    @[c + 3] = places;
    @[c + 4] = 0;
    @[c + 5] = dure;
    @[c + 6] = 0;
    si dure > 0 {
        @[c + 6] = horloge();
    }
    @[c + 7] = 0;
    @[c + 8] = efface;
    marquer_arn(c, 9);
    retour c;
}

// 0.859u : une fermeture qui prend des variables de boucle : n mots de plus, leurs valeurs (__fermer_v_T)
fonction __fermer_n(code, vit, dure, boite, places, efface, n) {
    soit c = __verifier(nouveau(9 + n));
    @[c] = code;
    @[c + 1] = vit;
    @[c + 2] = boite;
    @[c + 3] = places;
    @[c + 4] = 0;
    @[c + 5] = dure;
    @[c + 6] = 0;
    si dure > 0 {
        @[c + 6] = horloge();
    }
    @[c + 7] = 0;
    @[c + 8] = efface;
    marquer_arn(c, 9 + n);
    retour c;
}
fonction __fermer_v_e(c, k, v) { @[c + k] = v; retour c; }
fonction __fermer_v_i(c, k, v: entier_32) { @[c + k] = v; retour c; }
fonction __fermer_v_l(c, k, v: entier_64) { @[c + k] = v; retour c; }
fonction __fermer_v_f(c, k, v: flottant_64) { @[c + k] = bits(v); retour c; }
fonction __fermer_v_s(c, k, v: flottant_32) { @[c + k] = bits(v); retour c; }
fonction __fermer_v_x(c, k, v: flottant_petuar) { @[c + k] = bits(v); retour c; }
fonction __fermer_v_w(c, k, v: entier_128) { @[c + k] = v; retour c; }
fonction __fermer_v_p(c, k, v: point) { @[c + k] = bits(v); retour c; }
fonction __fermer_v_q(c, k, v: logique) { @[c + k] = entier(v); retour c; }
fonction __fermer_v_t(c, k, v: texte) { @[c + k] = v; retour c; }

fonction __ferme_morte() {
    retour 0;
}

// la phase d'une fermeture en vie : 2 vive, 1 fanée, 0 morte (selon ses appels, puis selon son âge)
fonction __phase(v) {
    soit p = 2;
    soit n = @[v + 1];
    si n > 0 {
        si @[v + 4] >= n + n {
            p = 0;
        } sinon si @[v + 4] >= n {
            p = 1;
        }
    }
    soit d = @[v + 5];
    si d > 0 && p > 0 {
        soit age = horloge() - @[v + 6];
        si age >= d + d {
            p = 0;
        } sinon si age >= d {
            p = 1;
        }
    }
    retour p;
}

// l'appel d'une valeur de fonction : une fonction nommée (un mot de code) telle quelle ; une fermeture : son compte, sa
// phase, et sa boîte rangée pour son prologue (@3[16777211])
fonction __resoudre(v) {
    si (v >> 62) != 3 {
        retour v;
    }
    soit sort = @[v + 7];
    si sort == 0 {
        si __phase(v) == 0 {
            // morte : ses places à elle effacées (sauf une place fixée), une fois, et rendues : leur brin redevient libre
            // (ni ADN ni ARN : est_arn le dit)
            soit b = @[v + 2];
            si b != 0 {
                soit m = @[v + 8];
                pour k dans 0..64 {
                    si ((m >> k) & 1) == 1 && brin(b + k) != 1 {
                        @[b + k] = 0;
                        liberer_brin(b + k, 1);
                    }
                }
            }
            @[v + 7] = 2;
            sort = 2;
        } sinon {
            @[v + 4] = @[v + 4] + 1;
        }
    }
    si sort == 2 {
        @3[16777210] = 0;
        retour __ferme_morte;
    }
    @3[16777211] = v;
    retour @[v];
}

// la phase d'une valeur de fonction : vrai (vive, ou confirmée, ou une fonction nommée), inconnu (fanée), faux (morte)
fonction phase(f): logique {
    si (f >> 62) != 3 || @[f + 7] == 1 {
        retour vrai;
    }
    si @[f + 7] == 2 || __phase(f) == 0 {
        retour faux;
    }
    si __phase(f) == 1 {
        retour inconnu;
    }
    retour vrai;
}

// raviver(f) : une fermeture en vie (vive ou fanée) redevient vive : ses appels et son âge remis à zéro
fonction raviver(f) {
    si (f >> 62) == 3 && @[f + 7] == 0 && __phase(f) > 0 {
        @[f + 4] = 0;
        si @[f + 5] > 0 {
            @[f + 6] = horloge();
        }
    }
    retour f;
}

// confirmer(f) : la fermeture et ses places de la boîte fixées en ADN : elle vit toujours, et les variables qu'elle
// nomme ne s'écrivent plus (les autres places de la boîte restent de l'ARN)
fonction confirmer(f) {
    si (f >> 62) == 3 && @[f + 7] == 0 && __phase(f) > 0 {
        @[f + 7] = 1;
        soit b = @[f + 2];
        si b != 0 {
            soit m = @[f + 3];
            pour k dans 0..64 {
                si ((m >> k) & 1) == 1 {
                    marquer_adn(b + k, 1);
                }
            }
        }
        fixer(f);
    }
    retour f;
}

// 0.859t : la voie B (echouer, essayer … sinon) : @3[16777209] le message de l'erreur qui remonte (0 : pas d'erreur),
// @3[16777208] sa trace (les fonctions qu'elle a traversées, une par ligne). Les textes viennent du programme (un texte
// écrit dans le prélude serait rangé dans chaque programme) ; le prélude n'a pas les opérations des textes.
fonction __vb_echouer(m, t) {
    si @3[16777209] == 0 {
        si m == 0 {
            m = t;
        }
        @3[16777208] = __texte_tas(t);
        @3[16777209] = __texte_tas(m);
    }
}
fonction __vb_ligne(t) {
    soit nl = texte_neuf(1);
    changer_car(nl, 0, 10);
    @3[16777208] = __texte_plus(__texte_plus(__vb_lire(16777208), nl), t);
}
fonction __vb_lire(a) {
    si @3[a] == 0 {
        retour texte_neuf(0);
    }
    retour @3[a];
}
fonction __vb_prendre(): texte {
    soit m = __vb_lire(16777209);
    @3[16777209] = 0;
    retour m;
}
fonction __vb_fin(e) {
    __afficher_t(__texte_plus(e, __vb_lire(16777209)));
    __afficher_t(__vb_lire(16777208));
    __service(44, 1);
}
// 0.859w : quitter(code) : le programme s'arrête, ce qui est sorti écrit, avec ce code de sortie (0 : réussi)
fonction quitter(code) {
    __service(44, code);
}
// la trace de la dernière erreur (rattrapée ou non) : les fonctions qu'elle a traversées, une par ligne
fonction trace_erreur(): texte {
    retour __vb_lire(16777208);
}
fonction __boite_lire_e(a) { retour @[a]; }
fonction __boite_ecrire_e(a, v) { @[a] = v; }
fonction __boite_lire_i(a): entier_32 { retour entier_32(@[a]); }
fonction __boite_ecrire_i(a, v: entier_32) { @[a] = v; }
fonction __boite_lire_l(a): entier_64 { retour entier_64(@[a]); }
fonction __boite_ecrire_l(a, v: entier_64) { @[a] = v; }
fonction __boite_lire_f(a): flottant_64 { retour comme_flottant(@[a]); }
fonction __boite_ecrire_f(a, v: flottant_64) { @[a] = bits(v); }
fonction __boite_lire_s(a): flottant_32 { retour comme_flottant_32(@[a]); }
fonction __boite_ecrire_s(a, v: flottant_32) { @[a] = bits(v); }
fonction __boite_lire_x(a): flottant_petuar { retour comme_flottant_petuar(@[a]); }
fonction __boite_ecrire_x(a, v: flottant_petuar) { @[a] = bits(v); }
fonction __boite_lire_w(a): entier_128 { retour entier_128(@[a]); }
fonction __boite_ecrire_w(a, v: entier_128) { @[a] = v; }
fonction __boite_lire_p(a): point { retour comme_point(@[a]); }
fonction __boite_ecrire_p(a, v: point) { @[a] = bits(v); }
fonction __boite_lire_q(a): logique { retour comme_logique(@[a]); }
fonction __boite_ecrire_q(a, v: logique) { @[a] = entier(v); }
fonction __boite_lire_t(a): texte { retour @[a]; }
fonction __boite_ecrire_t(a, v: texte) { @[a] = v; }
fonction est_fixe(h) { retour brin(h) == 1; }
fonction est_arn(h) { retour brin(h) == 2; }
fonction tas_marque() {
    soit p = @3[14680056];
    si p == 0 {
        p = 8388608;
    }
    retour p;
}
fonction tas_retour(m) {
    @3[14680056] = m;
    pour k dans 0..65 {
        @3[14680064 + k] = 0;
    }
}
fonction tas_utilise() {
    soit p = @3[14680056];
    si p == 0 {
        retour 0;
    }
    retour p - 8388608;
}
// une valeur qui pourrait être l'adresse d'un bloc du tas : à l'étage 0 ou 3, au cube de fréquence 0
fonction __marquer(v, deb, mar, pil, np, cap, haut) {
    soit e = v >> 62;
    si (e != 3 && e != 0) || ((v >> 24) & 274877906943) != 0 {
        retour np;
    }
    soit p = v & 16777215;
    si p <= 8388608 || p >= haut {
        retour np;
    }
    soit k = p - 8388608;
    si ((@3[deb + k / 32] >> (k % 32)) & 1) == 0 || ((@3[mar + k / 32] >> (k % 32)) & 1) == 1 {
        retour np;
    }
    @3[mar + k / 32] = @3[mar + k / 32] | (1 << (k % 32));
    si np < cap {
        @3[pil + np] = p;
        retour np + 1;
    }
    @3[14680063] = 1;
    retour np;
}
fonction ramasser() {
    // ramasse-miettes : ce que tiennent les variables (la pile) et les poignées protégées reste ; tout bloc qu'on
    // ne peut plus atteindre est libéré. Rend le nombre de mots libérés.
    soit haut = @3[14680056];
    si haut == 0 {
        retour 0;
    }
    @3[14680254] = @3[14680254] + 1;
    si @3[14680252] == 0 {
        @3[14680253] = 0;
    }
    soit nm = (haut - 8388608) / 32 + 1;
    soit deb = haut;
    soit mar = haut + nm;
    soit pil = haut + 2 * nm;
    si pil + 1024 > 14680048 {
        retour 0;
    }
    soit cap = 14680048 - pil;
    pour i dans 0..(2 * nm) {
        @3[deb + i] = 0;
    }
    soit h = 8388608;
    tantque h < haut {
        soit kb = h + 1 - 8388608;
        @3[deb + kb / 32] = @3[deb + kb / 32] | (1 << (kb % 32));
        h = h + 1 + (@3[h] & 16777215);
    }
    @3[14680063] = 0;
    soit np = 0;
    // la pile du SPU-64 descend de 2147483647 (étage 0)
    pour a dans pile()..2147483647 {
        np = __marquer(@0[a], deb, mar, pil, np, cap, haut);
    }
    pour r dans 0..@3[14680200] {
        np = __marquer(@3[14680201 + r], deb, mar, pil, np, cap, haut);
    }
    // 0.864 : les zones protégées (proteger_zone) ; ce qu'elles tiennent est suivi tout de suite, la pile reste courte
    pour z dans 0..@3[14680130] {
        soit za = @3[14680131 + 2 * z];
        pour zj dans 0..@3[14680132 + 2 * z] {
            np = __marquer(@[za + zj], deb, mar, pil, np, cap, haut);
        }
    }
    tantque np > 0 {
        np = np - 1;
        soit p = @3[pil + np];
        soit taille = @3[p - 1];
        si taille < 2147483648 {
            pour j dans 0..taille {
                np = __marquer(@3[p + j], deb, mar, pil, np, cap, haut);
            }
        }
    }
    si @3[14680063] == 1 {
        retour 0;
    }
    // balayage : les listes de blocs libres sont refaites ; des blocs libres voisins sont fondus en un seul ; une suite
    // libre qui touche le sommet fait redescendre le tas
    pour k2 dans 0..65 {
        @3[14680064 + k2] = 0;
    }
    soit libres = 0;
    soit debut_libre = 0;
    h = 8388608;
    tantque h < haut {
        soit b = h + 1;
        soit t2 = @3[h];
        soit kb2 = b - 8388608;
        si t2 >= 2147483648 || (((@3[mar + kb2 / 32] >> (kb2 % 32)) & 1) == 0 && brin(0xC000000000000000 + b) != 1) {
            si t2 < 2147483648 {
                libres = libres + t2;
            }
            si debut_libre == 0 {
                debut_libre = h;
            }
        } sinon si debut_libre != 0 {
            __rendre_suite(debut_libre, h);
            debut_libre = 0;
        }
        h = b + (t2 & 16777215);
    }
    si debut_libre != 0 {
        @3[14680056] = debut_libre;
    }
    retour libres;
}
fonction purges() {
    retour @3[14680254];
}
fonction proteger(h) {
    soit n = @3[14680200];
    si n < 50 {
        @3[14680201 + n] = h;
        @3[14680200] = n + 1;
    }
}
// 0.864 : proteger_zone(adresse, n) : les n mots à partir de cette adresse longue (cube_adresse(étage, fréquence, place))
// tiennent des textes, des tableaux, des structures : le ramasse-miettes les garde. Huit zones au plus ; rend 1, ou 0
fonction proteger_zone(a, n) {
    soit k = @3[14680130];
    si k >= 8 {
        retour 0;
    }
    @3[14680131 + 2 * k] = a;
    @3[14680132 + 2 * k] = n;
    @3[14680130] = k + 1;
    retour 1;
}
fonction sauver_bloc(nom, adr, n) {
    @3[14680060] = nom;
    @3[14680061] = adr;
    @3[14680062] = n;
    retour __service(6, 0);
}
fonction charger_bloc(nom, adr, n) {
    @3[14680060] = nom;
    @3[14680061] = adr;
    @3[14680062] = n;
    retour __service(7, 0);
}
fonction __nom_ent(nom) {
    soit n = longueur(nom);
    soit t = texte_neuf(n + 4);
    pour i dans 0..n {
        changer_car(t, i, car(nom, i));
    }
    changer_car(t, n, 46);
    changer_car(t, n + 1, 101);
    changer_car(t, n + 2, 110);
    changer_car(t, n + 3, 116);
    retour t;
}
fonction sauver_tas(nom, racine) {
    // tout le tas dans le fichier « nom », et son en-tête (sommet, listes libres, racine, format) dans « nom.ent »
    @3[14680063] = racine;
    @3[14680255] = 64;
    soit haut = tas_marque();
    soit e = __nom_ent(nom);
    soit r = sauver_bloc(e, 0xC000000000000000 + 14680056, 200);
    si r == (0 - 1) {
        retour r;
    }
    retour sauver_bloc(nom, 0xC000000000000000 + 8388608, haut - 8388608);
}
fonction charger_tas(nom) {
    // rend la racine rangée par sauver_tas, ou 0 si le fichier n'existe pas
    // l'en-tête est lu à part (dans la réserve du ramasse-miettes) : un fichier absent, ou d'un autre format, ne
    // touche à rien et rend 0
    soit e = __nom_ent(nom);
    si charger_bloc(e, 0xC000000000000000 + 14400000, 200) != 200 || @3[14400199] != 64 {
        retour 0;
    }
    pour i dans 0..200 {
        @3[14680056 + i] = @3[14400000 + i];
    }
    charger_bloc(nom, 0xC000000000000000 + 8388608, @3[14680056] - 8388608);
    retour @3[14680063];
}
fonction ecrire_texte(c, t) {
    pour i dans 0..longueur(t) {
        ecrire_car(c, car(t, i));
    }
}
fonction ecrire_nombre(c, n) {
    si n >= 10 {
        ecrire_nombre(c, n / 10);
    }
    ecrire_car(c, 48 + n % 10);
}
fonction texte_neuf(n) {
    soit t = __verifier(nouveau(n + 1));
    @[t] = n;
    retour t;
}
fonction __texte_tas(t): texte {
    // un texte rangé dans le tas (champ, tableau, dictionnaire) : un texte écrit dans le programme (gardé avec le code, à
    // l'étage 0) est recopié dans le tas, pour qu'une mémoire sauvée (sauver_tas) reste juste quand le programme change
    si t == 0 || (t >> 62) != 0 {
        retour t;
    }
    soit n = longueur(t);
    soit r = texte_neuf(n);
    pour i dans 0..n {
        changer_car(r, i, car(t, i));
    }
    retour r;
}
// écrire un caractère : sur un canal (moins de 65536), ou au bout d'un texte du tas
fonction __mettre(c, x) {
    si c < 65536 {
        ecrire_car(c, x);
    } sinon {
        soit n = @[c];
        @[c + 1 + n] = x;
        @[c] = n + 1;
    }
}
fonction __mettre_nombre(c, n) {
    si n >= 10 {
        __mettre_nombre(c, n / 10);
    }
    __mettre(c, 48 + n % 10);
}
fonction ecrire_entier(c, n) {
    si n .< 0 {
        __mettre(c, 45);
        n = 0 - n;
    }
    __mettre_nombre(c, n);
}
fonction ecrire_hexa(c, n) {
    // 0.833 : l'entier a 128 bits ; seize chiffres s'il tient en 64 bits (comme avant), trente-deux sinon
    __mettre(c, 35);
    si n > 18446744073709551615 { __hexa16(c, n >> 64); }
    __hexa16(c, n);
}
fonction __hexa16(c, n) {
    pour i dans 0..16 {
        soit k = (n >> (60 - 4 * i)) & 15;
        si k < 10 { __mettre(c, 48 + k); } sinon { __mettre(c, 55 + k); }
    }
}
fonction __ecrire_chiffres(c, q, d) {
    si d > 1 {
        __ecrire_chiffres(c, q / 10, d - 1);
    }
    __mettre(c, 48 + q % 10);
}
// ---- grands entiers (limbes de 16 bits, mot bas d'abord) pour l'écriture décimale exacte des flottants
fonction __bn_neuf(v) {
    soit t = tableau(0);
    tantque v != 0 {
        ajouter(t, v & 65535);
        v = v >> 16;
    }
    retour t;
}
fonction __bn_copie(a) {
    soit r = tableau(0);
    pour i dans 0..longueur(a) { ajouter(r, a[i]); }
    retour r;
}
fonction __bn_mul(a, m) {
    soit c = 0;
    pour i dans 0..longueur(a) {
        soit p = a[i] * m + c;
        a[i] = p & 65535;
        c = p >> 16;
    }
    tantque c != 0 { ajouter(a, c & 65535); c = c >> 16; }
}
fonction __bn_mul10(a, n) {
    tantque n >= 4 { __bn_mul(a, 10000); n = n - 4; }
    tantque n > 0 { __bn_mul(a, 10); n = n - 1; }
}
fonction __bn_cmp(a, b) {
    soit na = longueur(a);
    soit nb = longueur(b);
    si na != nb {
        si na > nb { retour 1; }
        retour 2;
    }
    soit i = na;
    tantque i > 0 {
        i = i - 1;
        si a[i] != b[i] {
            si a[i] > b[i] { retour 1; }
            retour 2;
        }
    }
    retour 0;
}
fonction __bn_ajouter(a, b) {
    soit n = longueur(b);
    si longueur(a) > n { n = longueur(a); }
    soit c = 0;
    pour i dans 0..n {
        soit x = c;
        soit na = longueur(a);
        si i < na { x = x + a[i]; }
        si i < longueur(b) { x = x + b[i]; }
        si i < na { a[i] = x & 65535; } sinon { ajouter(a, x & 65535); }
        c = x >> 16;
    }
    si c != 0 { ajouter(a, c); }
}
fonction __bn_sub(a, b) {
    soit emprunt = 0;
    pour i dans 0..longueur(a) {
        soit y = emprunt;
        si i < longueur(b) { y = y + b[i]; }
        si a[i] >= y { a[i] = a[i] - y; emprunt = 0; } sinon { a[i] = a[i] + 65536 - y; emprunt = 1; }
    }
    tantque longueur(a) > 0 && a[longueur(a) - 1] == 0 { retirer(a); }
}
fonction __bn_decaler(a, k) {
    si longueur(a) == 0 { retour; }
    soit q = k >> 4;
    soit b = k & 15;
    si b != 0 {
        soit c = 0;
        pour i dans 0..longueur(a) {
            soit x = (a[i] << b) | c;
            a[i] = x & 65535;
            c = x >> 16;
        }
        si c != 0 { ajouter(a, c); }
    }
    si q != 0 {
        soit n = longueur(a);
        pour i dans 0..q { ajouter(a, 0); }
        soit j = n;
        tantque j > 0 { j = j - 1; a[j + q] = a[j]; }
        pour i dans 0..q { a[i] = 0; }
    }
}
fonction __bn_bits(a) {
    soit n = longueur(a);
    si n == 0 { retour 0; }
    soit h = a[n - 1];
    soit b = 0;
    tantque h != 0 { b = b + 1; h = h >> 1; }
    retour 16 * (n - 1) + b;
}
// chiffres décimaux les plus courts qui redonnent le flottant f * 2^e (Burger et Dybvig) : le tableau rendu contient
// k + 20000 (la valeur vaut 0,d1d2d3... fois 10^k) puis les chiffres ; bord vaut 1 si l'écart inférieur est la moitié,
// 2 s'il est le quart (le bas d'une puissance de 4 d'un flottant quaternaire)
fonction __dragon(f, e, bord) {
    soit pair = 1;
    si f[0] & 1 { pair = 0; }
    soit r = __bn_copie(f);
    soit s = __bn_neuf(1);
    soit mp = __bn_neuf(1);
    soit mm = __bn_neuf(1);
    si e .>= 0 {
        si bord == 0 {
            __bn_decaler(r, e + 1);
            s = __bn_neuf(2);
            __bn_decaler(mp, e);
            __bn_decaler(mm, e);
        } sinon si bord == 1 {
            __bn_decaler(r, e + 2);
            s = __bn_neuf(4);
            __bn_decaler(mp, e + 1);
            __bn_decaler(mm, e);
        } sinon {
            __bn_decaler(r, e + 3);
            s = __bn_neuf(8);
            __bn_decaler(mp, e + 2);
            __bn_decaler(mm, e);
        }
    } sinon {
        soit n = 0 - e;
        si bord == 0 {
            __bn_decaler(r, 1);
            __bn_decaler(s, n + 1);
        } sinon si bord == 1 {
            __bn_decaler(r, 2);
            __bn_decaler(s, n + 2);
            mp = __bn_neuf(2);
        } sinon {
            __bn_decaler(r, 3);
            __bn_decaler(s, n + 3);
            mp = __bn_neuf(4);
        }
    }
    // estimation par défaut de l'exposant décimal : log10(2) = 0,30103 ; le reste est corrigé par la boucle
    soit x = e + __bn_bits(f) - 1;
    soit est = 0;
    si x .>= 0 {
        est = x * 30102 / 100000;
        __bn_mul10(s, est);
    } sinon {
        soit m = 0 - x;
        est = (m * 30104 + 99999) / 100000;
        __bn_mul10(r, est);
        __bn_mul10(mp, est);
        __bn_mul10(mm, est);
        est = 0 - est;
    }
    soit k = est;
    soit encore = 1;
    tantque encore == 1 {
        soit t1 = __bn_copie(r);
        __bn_ajouter(t1, mp);
        soit c = __bn_cmp(t1, s);
        si (pair == 1 && c != 2) || (pair == 0 && c == 1) {
            __bn_mul(s, 10);
            k = k + 1;
        } sinon {
            encore = 0;
        }
    }
    __bn_mul(r, 10);
    __bn_mul(mp, 10);
    __bn_mul(mm, 10);
    soit dig = tableau(0);
    ajouter(dig, k + 20000);
    soit fini = 0;
    tantque fini == 0 {
        soit d = 0;
        tantque __bn_cmp(r, s) != 2 {
            __bn_sub(r, s);
            d = d + 1;
        }
        soit c1 = __bn_cmp(r, mm);
        soit tc1 = 0;
        si (pair == 1 && c1 != 1) || (pair == 0 && c1 == 2) { tc1 = 1; }
        soit t = __bn_copie(r);
        __bn_ajouter(t, mp);
        soit c2 = __bn_cmp(t, s);
        soit tc2 = 0;
        si (pair == 1 && c2 != 2) || (pair == 0 && c2 == 1) { tc2 = 1; }
        si tc1 == 0 && tc2 == 0 {
            ajouter(dig, d);
            __bn_mul(r, 10);
            __bn_mul(mp, 10);
            __bn_mul(mm, 10);
        } sinon {
            si tc1 == 1 && tc2 == 0 {
                ajouter(dig, d);
            } sinon si tc1 == 0 && tc2 == 1 {
                ajouter(dig, d + 1);
            } sinon {
                __bn_mul(r, 2);
                si __bn_cmp(r, s) == 2 { ajouter(dig, d); } sinon { ajouter(dig, d + 1); }
            }
            fini = 1;
        }
    }
    retour dig;
}
fonction __ecrire_chiffres_dec(c, dig, de, a) {
    pour i dans de..a { __mettre(c, 48 + dig[i]); }
}
fonction __bn_divpetit(a, m) {
    soit r = 0;
    soit i = longueur(a);
    tantque i > 0 {
        i = i - 1;
        soit x = (r << 16) | a[i];
        a[i] = x / m;
        r = x % m;
    }
    tantque longueur(a) > 0 && a[longueur(a) - 1] == 0 { retirer(a); }
    retour r;
}
fonction __bn_bit(a, i) {
    si (i >> 4) >= longueur(a) { retour 0; }
    retour (a[i >> 4] >> (i & 15)) & 1;
}
fonction __bn_bas_nul(a, n) {
    soit q = n >> 4;
    pour i dans 0..q {
        si i < longueur(a) && a[i] != 0 { retour 0; }
    }
    si (n & 15) != 0 && q < longueur(a) {
        si (a[q] & ((1 << (n & 15)) - 1)) != 0 { retour 0; }
    }
    retour 1;
}
fonction __bn_droite(a, n) {
    soit q = n >> 4;
    soit b = n & 15;
    soit m = longueur(a);
    pour i dans 0..m {
        soit lo = 0;
        si i + q < m { lo = a[i + q] >> b; }
        soit hi = 0;
        si b != 0 && i + q + 1 < m { hi = (a[i + q + 1] << (16 - b)) & 65535; }
        a[i] = lo | hi;
    }
    tantque longueur(a) > 0 && a[longueur(a) - 1] == 0 { retirer(a); }
}
// f * 2^e écrit avec d décimales exactes (arrondi au plus proche, pair en cas d'égalité, comme printf)
fonction __ecrire_fixe(c, f, e, d) {
    soit x = __bn_copie(f);
    __bn_mul10(x, d);
    si e .>= 0 {
        __bn_decaler(x, e);
    } sinon {
        soit n = 0 - e;
        soit demi = __bn_bit(x, n - 1);
        soit reste = 1 - __bn_bas_nul(x, n - 1);
        soit impair = __bn_bit(x, n);
        __bn_droite(x, n);
        si demi == 1 && (reste == 1 || impair == 1) { __bn_ajouter(x, __bn_neuf(1)); }
    }
    soit dd = tableau(0);
    tantque longueur(x) > 0 {
        soit q = __bn_divpetit(x, 10000);
        ajouter(dd, q % 10);
        ajouter(dd, (q / 10) % 10);
        ajouter(dd, (q / 100) % 10);
        ajouter(dd, q / 1000);
    }
    tantque longueur(dd) > d + 1 && dd[longueur(dd) - 1] == 0 { retirer(dd); }
    tantque longueur(dd) < d + 1 { ajouter(dd, 0); }
    soit i = longueur(dd);
    tantque i > d {
        i = i - 1;
        __mettre(c, 48 + dd[i]);
    }
    si d > 0 {
        __mettre(c, 46);
        tantque i > 0 {
            i = i - 1;
            __mettre(c, 48 + dd[i]);
        }
    }
}
// écrit les chiffres rendus par __dragon (en fixe de 10^-3 à 10^16, sinon avec un exposant)
fonction __ecrire_dragon(c, dig) {
    soit n = longueur(dig) - 1;
    soit k = dig[0];
    si k >= 19997 && k <= 20016 {
        si k <= 20000 {
            __mettre(c, 48); __mettre(c, 46);
            pour i dans 0..(20000 - k) { __mettre(c, 48); }
            __ecrire_chiffres_dec(c, dig, 1, n + 1);
        } sinon {
            soit ent = k - 20000;
            pour i dans 0..ent {
                si i < n { __mettre(c, 48 + dig[1 + i]); } sinon { __mettre(c, 48); }
            }
            __mettre(c, 46);
            si n > ent { __ecrire_chiffres_dec(c, dig, 1 + ent, n + 1); } sinon { __mettre(c, 48); }
        }
    } sinon {
        __mettre(c, 48 + dig[1]);
        __mettre(c, 46);
        si n > 1 { __ecrire_chiffres_dec(c, dig, 2, n + 1); } sinon { __mettre(c, 48); }
        __mettre(c, 101);
        si k < 20001 {
            __mettre(c, 45);
            __mettre_nombre(c, 20001 - k);
        } sinon {
            __mettre_nombre(c, k - 20001);
        }
    }
}
fonction __mettre_mot(c, a, b, d, e) {
    __mettre(c, a); __mettre(c, b); __mettre(c, d);
    si e != 0 { __mettre(c, e); }
}
// un flottant quaternaire écrit en décimal : st l'état (Belnap), ef l'exposant, m la mantisse de p bits, bi le biais,
// emax l'exposant de l'infini ; d décimales, ou (0 - 1) pour les chiffres les plus courts qui redonnent
// exactement le nombre
fonction __ecrire_quat(c, st, ef, m, p, bi, emax, d) {
    si st == 0 {
        __mettre_mot(c, 105, 110, 99, 111); __mettre_mot(c, 110, 110, 117, 0);
        retour;
    }
    si st == 3 {
        __mettre_mot(c, 118, 97, 114, 105); __mettre_mot(c, 97, 98, 108, 101);
        retour;
    }
    si st == 1 { __mettre(c, 45); }
    si ef == emax {
        __mettre_mot(c, 105, 110, 102, 0);
        retour;
    }
    soit f = __bn_neuf(m);
    soit e1 = ef;
    si e1 == 0 { e1 = 1; }
    soit e = 2 * (e1 - bi);
    si d != (0 - 1) {
        si d > 60 { d = 60; }
        __ecrire_fixe(c, f, e, d);
        retour;
    }
    si m == 0 {
        __mettre_mot(c, 48, 46, 48, 0);
        retour;
    }
    // au bas d'une puissance de 4, le voisin du dessous est quatre fois plus près
    soit bord = 0;
    si ef > 1 && m == (1 << (p - 2)) { bord = 2; }
    __ecrire_dragon(c, __dragon(f, e, bord));
}
fonction ecrire_flottant(c, x: flottant, d) {
    soit b = bits(x);
    __ecrire_quat(c, b >> 62, (b >> 52) & 1023, b & 4503599627370495, 52, 537, 1023, d);
}
fonction ecrire_flottant_32(c, x: flottant_32, d) {
    soit b = bits(x);
    __ecrire_quat(c, (b >> 30) & 3, (b >> 22) & 255, b & 4194303, 22, 138, 255, d);
}
fonction ecrire_logique(c, l: logique) {
    selon l {
        vrai { __mettre_mot(c, 118, 114, 97, 105); }
        faux { __mettre_mot(c, 102, 97, 117, 120); }
        inconnu { __mettre_mot(c, 105, 110, 99, 111); __mettre_mot(c, 110, 110, 117, 0); }
        variable { __mettre_mot(c, 118, 97, 114, 105); __mettre_mot(c, 97, 98, 108, 101); }
    }
}
// ---- la frontière avec le binaire : Belnap reste le cœur de Vercintorix ; binaire() donne le code d'échange
// 0 non, 1 oui, 2 inconnu, 3 variable (le bit fort dit « pas binaire ») ; quaternaire() fait le chemin inverse
fonction binaire(l: logique) {
    soit c = entier(l);
    soit v = c >> 1;
    retour ((((v ^ c) & 1) ^ 1) << 1) | v;
}
fonction quaternaire(b): logique {
    soit lo = b & 1;
    soit hi = (b >> 1) & 1;
    retour comme_logique((lo << 1) | (1 - (hi ^ lo)));
}
// les mêmes sur les 32 logiques rangés dans un mot (un par quit)
fonction binaire32(x) {
    soit v = (x >> 1) & 6148914691236517205;
    soit f = x & 6148914691236517205;
    retour ((~(v ^ f) & 6148914691236517205) << 1) | v;
}
fonction quaternaire32(b) {
    soit lo = b & 6148914691236517205;
    soit hi = (b >> 1) & 6148914691236517205;
    retour (lo << 1) | (~(hi ^ lo) & 6148914691236517205);
}
fonction afficher(x) {
    ecrire_entier(1, x);
    ecrire_car(1, 10);
}
fonction __signe32(x: entier_32) {
    soit v = entier(x);
    si v >= 2147483648 { retour v - 4294967296; }
    retour v;
}
fonction __afficher_i(x: entier_32) {
    ecrire_entier(1, __signe32(x));
    ecrire_car(1, 10);
}
fonction __afficher_f(x: flottant) {
    ecrire_flottant(1, x, (0 - 1));
    ecrire_car(1, 10);
}
fonction __afficher_s(x: flottant_32) {
    ecrire_flottant_32(1, x, (0 - 1));
    ecrire_car(1, 10);
}
fonction __afficher_q(x: logique) {
    ecrire_logique(1, x);
    ecrire_car(1, 10);
}
fonction __afficher_t(t) {
    ecrire_texte(1, t);
    ecrire_car(1, 10);
}
fonction ecrire(x) {
    ecrire_entier(1, x);
}
fonction __ecrire_i(x: entier_32) {
    ecrire_entier(1, __signe32(x));
}
fonction __ecrire_f(x: flottant) {
    ecrire_flottant(1, x, (0 - 1));
}
fonction __ecrire_s(x: flottant_32) {
    ecrire_flottant_32(1, x, (0 - 1));
}
fonction __ecrire_q(x: logique) {
    ecrire_logique(1, x);
}
fonction __ecrire_t(t) {
    ecrire_texte(1, t);
}
fonction __texte_t(t): texte {
    retour t;
}
fonction __texte_fin(t): texte {
    // le dernier bloc du tas prend juste la place du texte écrit ; un bloc repris ailleurs garde sa taille
    soit p = t & 16777215;
    si p + (@3[p - 1] & 16777215) == @3[14680056] {
        @3[p - 1] = 1 + longueur(t);
        @3[14680056] = p + 1 + longueur(t);
    }
    retour t;
}
fonction texte(n): texte {
    soit t = __verifier(nouveau(24));
    ecrire_entier(t, n);
    retour __texte_fin(t);
}
fonction __texte_i(x: entier_32): texte {
    soit t = __verifier(nouveau(16));
    ecrire_entier(t, __signe32(x));
    retour __texte_fin(t);
}
fonction __texte_f(x: flottant): texte {
    soit t = __verifier(nouveau(40));
    ecrire_flottant(t, x, (0 - 1));
    retour __texte_fin(t);
}
fonction __texte_s(x: flottant_32): texte {
    soit t = __verifier(nouveau(32));
    ecrire_flottant_32(t, x, (0 - 1));
    retour __texte_fin(t);
}
fonction __texte_q(x: logique): texte {
    soit t = __verifier(nouveau(12));
    ecrire_logique(t, x);
    retour __texte_fin(t);
}
fonction __texte_plus(a, b): texte {
    soit na = longueur(a);
    soit nb = longueur(b);
    soit t = texte_neuf(na + nb);
    pour i dans 0..na {
        changer_car(t, i, car(a, i));
    }
    pour i dans 0..nb {
        changer_car(t, na + i, car(b, i));
    }
    retour t;
}
fonction sous_texte(t, debut, fin): texte {
    si fin > longueur(t) {
        fin = longueur(t);
    }
    si debut >= fin {
        retour texte_neuf(0);
    }
    soit r = texte_neuf(fin - debut);
    pour i dans debut..fin {
        changer_car(r, i - debut, car(t, i));
    }
    retour r;
}
fonction position(t, motif) {
    soit n = longueur(t);
    soit m = longueur(motif);
    si m > n {
        retour (0 - 1);
    }
    pour i dans 0..n - m + 1 {
        soit k = 0;
        tantque k < m && car(t, i + k) == car(motif, k) {
            k = k + 1;
        }
        si k == m {
            retour i;
        }
    }
    retour (0 - 1);
}
fonction nombre(t) {
    soit r = 0;
    soit i = 0;
    soit neg = 0;
    si longueur(t) > 0 && car(t, 0) == 45 {
        neg = 1;
        i = 1;
    }
    tantque i < longueur(t) && car(t, i) >= 48 && car(t, i) <= 57 {
        r = r * 10 + car(t, i) - 48;
        i = i + 1;
    }
    si neg == 1 {
        retour 0 - r;
    }
    retour r;
}
// ---- flottants quaternaires de 64 bits : état (2 bits), exposant (10 bits, biais 537, 1023 : l'infini), mantisse
// (26 quits) ; valeur : mantisse × 4^(exposant − 537)
fonction __f_inf(s): flottant {
    si s == 1 { retour comme_flottant(0x7FF0000000000000); }
    retour comme_flottant(0xBFF0000000000000);
}
fonction __f_variable(): flottant { retour comme_flottant(0xC000000000000000); }
// le nombre de bits de v (0 pour 0)
fonction __nbits(v) {
    soit n = 0;
    si v >= 4294967296 { n = 32; v = v >> 32; }
    si v >= 65536 { n = n + 16; v = v >> 16; }
    si v >= 256 { n = n + 8; v = v >> 8; }
    si v >= 16 { n = n + 4; v = v >> 4; }
    si v >= 4 { n = n + 2; v = v >> 2; }
    si v >= 2 { retour n + 2; }
    retour n + v;
}
// 2^n (n signé), exact
fonction __p2(n): flottant {
    si n .> 1021 { retour __f_inf(0); }
    si n .< 0 - 1072 { retour 0.0; }
    si n .< 0 - 1022 { retour comme_flottant(9223372036854775808 | (1 << (n + 1072))); }
    soit r = n & 1;
    soit q = (n - r) ./ 2;
    retour comme_flottant(9223372036854775808 | ((q + 512) << 52) | (1 << (50 + r)));
}
// l'exposant binaire d'un flottant fini non nul : |x| = m × 2^e avec 1 <= m < 2 (rend -1100 pour zéro)
fonction __f_ex2(x: flottant) {
    soit b = bits(x);
    soit m = b & 4503599627370495;
    si m == 0 { retour 0 - 1100; }
    soit e = (b >> 52) & 1023;
    si e == 0 { e = 1; }
    retour __nbits(m) - 1 + 2 * (e - 537);
}
// la mantisse ramenée entre 1 et 4, exactement (le quaternaire garde 51 ou 52 bits selon le premier quit) : m, avec
// |x| = m × 4^__f_ex4(x), pour x fini non nul
fonction __f_decale4(m) {
    soit s = 52 - __nbits(m);
    retour s - (s & 1);
}
fonction __f_ex4(x: flottant) {
    soit b = bits(x);
    soit e = (b >> 52) & 1023;
    si e == 0 { e = 1; }
    retour e - 512 - __f_decale4(b & 4503599627370495) / 2;
}
fonction __f_mant4(x: flottant): flottant {
    soit m = bits(x) & 4503599627370495;
    retour comme_flottant(0xA000000000000000 | (m << __f_decale4(m)));
}
fonction pi(): flottant { retour 3.141592653589793; }
fonction plancher(x: flottant): flottant {
    si !(abs(x) < 2251799813685248.0) || x == 0.0 { retour x; }
    soit t = flottant_signe(entier(x));
    si t > x { t = t - 1.0; }
    retour t;
}
fonction plafond(x: flottant): flottant {
    soit t = plancher(x);
    si t < x { t = t + 1.0; }
    retour t;
}
fonction __sin_cos(x: flottant, decale): flottant {
    soit ax = abs(x);
    si !(ax < 1647099.0) { retour __f_variable(); }
    soit k = 0;
    soit y0 = x;
    soit y1 = 0.0;
    si ax > 0.7853981633974483 {
        k = arrondi(x * 0.6366197723675814);
        soit fk = flottant_signe(k);
        soit r = x - fk * 1.57079632673412561417;
        soit w = fk * 6.07710050650619224932e-11;
        y0 = r - w;
        soit j = __f_ex2(x);
        soit i = j - __f_ex2(y0);
        si i .> 16 {
            soit t = r;
            w = fk * 6.07710050630396597660e-11;
            r = t - w;
            w = fk * 2.02226624879595063154e-21 - ((t - r) - w);
            y0 = r - w;
            i = j - __f_ex2(y0);
            si i .> 49 {
                t = r;
                w = fk * 2.02226624871116645580e-21;
                r = t - w;
                w = fk * 8.47842766036889956997e-32 - ((t - r) - w);
                y0 = r - w;
            }
        }
        y1 = (r - y0) - w;
    }
    soit q = (k + decale) & 3;
    soit z = y0 * y0;
    soit v = 0.0;
    si (q & 1) == 0 {
        soit vv = z * y0;
        soit rr = 8.33333333332248946124e-03 + z * (-1.98412698298579493134e-04 + z * (2.75573137070700676789e-06
            + z * (-2.50507602534068634195e-08 + z * 1.58969099521155010221e-10)));
        v = y0 - ((z * (0.5 * y1 - vv * rr) - y1) - vv * -1.66666666666666324348e-01);
    } sinon {
        soit rc = z * (4.16666666666666019037e-02 + z * (-1.38888888888741095749e-03 + z * (2.48015872894767294178e-05
            + z * (-2.75573143513906633035e-07 + z * (2.08757232129817482790e-09 + z * -1.13596475577881948265e-11)))));
        soit hz = 0.5 * z;
        soit w1 = 1.0 - hz;
        v = w1 + (((1.0 - w1) - hz) + (z * rc - y0 * y1));
    }
    si q >= 2 { retour -v; }
    retour v;
}
fonction sinus(x: flottant): flottant { retour __sin_cos(x, 0); }
fonction cosinus(x: flottant): flottant { retour __sin_cos(x, 1); }
fonction tangente(x: flottant): flottant { retour __sin_cos(x, 0) / __sin_cos(x, 1); }
fonction exponentielle(x: flottant): flottant {
    si x != x { retour x; }
    si x > 708.3964185322641 { retour __f_inf(0); }
    si x < -743.7469 { retour 0.0; }
    si abs(x) < 3.725290298461914e-09 { retour 1.0 + x; }
    soit k = arrondi(x * 1.44269504088896338700);
    soit fk = flottant_signe(k);
    soit hi = x - fk * 6.93147180369123816490e-01;
    soit lo = fk * 1.90821492927058770002e-10;
    soit r = hi - lo;
    soit t = r * r;
    soit c = r - t * (1.66666666666666019037e-01 + t * (-2.77777777770155933842e-03 + t * (6.61375632143793436117e-05
        + t * (-1.65339022054652515390e-06 + t * 4.13813679705723846039e-08))));
    soit y = 1.0 - ((lo - (r * c) / (2.0 - c)) - hi);
    si k .> 1000 {
        retour y * __p2(1000) * __p2(k - 1000);
    }
    si k .< 0 - 1000 {
        retour y * __p2(k + 1000) * __p2(0 - 1000);
    }
    retour y * __p2(k);
}
fonction exp2(x: flottant): flottant {
    soit k = plancher(x);
    retour exponentielle((x - k) * 0.6931471805599453) * __p2(entier(k));
}
fonction logarithme(x: flottant): flottant {
    si x != x { retour x; }
    si x < 0.0 { retour __f_variable(); }
    si x == 0.0 { retour __f_inf(1); }
    si x == __f_inf(0) { retour x; }
    // x = m × 4^q, 1 <= m < 4 ; puis m ramené près de 1 par 1, 2 ou 4 (les soustractions sont exactes)
    soit k = 2 * __f_ex4(x);
    soit m = __f_mant4(x);
    soit f = m - 1.0;
    si m >= 2.8284271247461903 {
        f = (m - 4.0) * 0.25;
        k = k + 2;
    } sinon si m >= 1.4142135623730951 {
        f = (m - 2.0) * 0.5;
        k = k + 1;
    }
    soit s = f / (2.0 + f);
    soit dk = flottant_signe(k);
    soit z = s * s;
    soit w = z * z;
    soit t1 = w * (3.999999999940941908e-01 + w * (2.222219843214978396e-01 + w * 1.531383769920937332e-01));
    soit t2 = z * (6.666666666666735130e-01 + w * (2.857142874366239149e-01 + w * (1.818357216161805012e-01 + w * 1.479819860511658591e-01)));
    soit rr = t2 + t1;
    soit hfsq = 0.5 * f * f;
    retour dk * 6.93147180369123816490e-01 - ((hfsq - (s * (hfsq + rr) + dk * 1.90821492927058770002e-10)) - f);
}
fonction puissance(x: flottant, y: flottant): flottant {
    si y == 0.0 { retour 1.0; }
    si x != x || y != y { retour __f_variable(); }
    soit entiere = plancher(y) == y;
    soit impaire = 0;
    si entiere && abs(y) < 2251799813685248.0 {
        impaire = (entier(abs(y)) & 1) != 0;
    }
    si x == 0.0 {
        si y < 0.0 { retour __f_inf(0); }
        retour 0.0;
    }
    si entiere && abs(y) <= 1024.0 {
        soit n = entier(abs(y));
        soit b = x;
        soit r = 1.0;
        tantque n != 0 {
            si (n & 1) == 1 { r = r * b; }
            b = b * b;
            n = n >> 1;
        }
        si y < 0.0 { retour 1.0 / r; }
        retour r;
    }
    si x < 0.0 {
        si !entiere { retour __f_variable(); }
        soit e2 = exponentielle(y * logarithme(-x));
        si impaire { retour -e2; }
        retour e2;
    }
    retour exponentielle(y * logarithme(x));
}
fonction arctangente(x: flottant): flottant {
    si x != x { retour x; }
    soit ax = abs(x);
    soit id = 0 - 1;
    soit u = ax;
    si ax >= 7.378697629483821e+19 {
        si x < 0.0 { retour -1.5707963267948966; }
        retour 1.5707963267948966;
    }
    si ax >= 0.4375 {
        si ax < 1.1875 {
            si ax < 0.6875 {
                id = 0;
                u = (2.0 * ax - 1.0) / (2.0 + ax);
            } sinon {
                id = 1;
                u = (ax - 1.0) / (ax + 1.0);
            }
        } sinon {
            si ax < 2.4375 {
                id = 2;
                u = (ax - 1.5) / (1.0 + 1.5 * ax);
            } sinon {
                id = 3;
                u = -1.0 / ax;
            }
        }
    } sinon {
        si ax < 7.450580596923828e-09 { retour x; }
        u = x;
    }
    soit z = u * u;
    soit w = z * z;
    soit s1 = z * (3.33333333333329318027e-01 + w * (1.42857142725034663711e-01 + w * (9.09088713343650656196e-02
        + w * (6.66107313738753120669e-02 + w * (4.97687799461593236017e-02 + w * 1.62858201153657823623e-02)))));
    soit s2 = w * (-1.99999999998764832476e-01 + w * (-1.11111104054623557880e-01 + w * (-7.69187620504482999495e-02
        + w * (-5.83357013379057348645e-02 + w * -3.65315727442169155270e-02))));
    si id .< 0 { retour u - u * (s1 + s2); }
    soit hi = 0.0;
    soit lo = 0.0;
    si id == 0 { hi = 4.63647609000806093515e-01; lo = 2.26987774529616870924e-17; }
    si id == 1 { hi = 7.85398163397448278999e-01; lo = 3.06161699786838301793e-17; }
    si id == 2 { hi = 9.82793723247329054082e-01; lo = 1.39033110312309984516e-17; }
    si id == 3 { hi = 1.57079632679489655800e+00; lo = 6.12323399573676603587e-17; }
    soit r = hi - ((u * (s1 + s2) - lo) - u);
    si x < 0.0 { retour -r; }
    retour r;
}
fonction arctangente2(y: flottant, x: flottant): flottant {
    si x != x || y != y { retour __f_variable(); }
    si x == 0.0 {
        si y > 0.0 { retour 1.5707963267948966; }
        si y < 0.0 { retour -1.5707963267948966; }
        retour 0.0;
    }
    soit z = arctangente(abs(y / x));
    si x > 0.0 {
        si y < 0.0 { retour -z; }
        retour z;
    }
    si y < 0.0 { retour (z - 1.2246467991473531772e-16) - 3.141592653589793; }
    retour 3.141592653589793 - (z - 1.2246467991473531772e-16);
}
fonction arcsinus(x: flottant): flottant {
    si !(abs(x) <= 1.0) { retour __f_variable(); }
    retour arctangente2(x, racine((1.0 - x) * (1.0 + x)));
}
fonction arccosinus(x: flottant): flottant {
    si !(abs(x) <= 1.0) { retour __f_variable(); }
    retour 2.0 * arctangente2(racine(1.0 - x), racine(1.0 + x));
}
// ---- la bibliothèque mathématique du flottant de 128 bits (Lugus) : chaque opération est une instruction de la
// machine ; les séries sont évaluées par Horner, après une réduction de l'argument avec des constantes en deux ou trois
// parties (maths/constantes128.py). Vérifiée contre une référence à 80 chiffres (tests/test_maths128.py).
// 2^k, exact : la mantisse 2^110 ou 2^111 (normalisée : son quit de tête n'est pas nul), l'exposant en base 4
fonction __x_p2(k): flottant_petuar {
    si k .> 16381 { retour comme_flottant_petuar(0xBFFF0000000000000000000000000000LL); }
    si k .< 0 - 16382 { retour __x_p2(0 - 16382) * __x_p2(k + 16382); }
    soit r = (k + 110) & 1;
    soit q = (k - 110 - r) ./ 2;
    retour comme_flottant_petuar(entier_128_de(9223372036854775808 | ((q + 8247) << 48), 0) | (1LL << (110 + r)));
}
// l'exposant binaire : 2^e <= |x| < 2^(e+1)
fonction __x_ex2(x: flottant_petuar) {
    soit b = bits(x);
    soit m = b & 0x0000FFFFFFFFFFFFFFFFFFFFFFFFFFFFLL;
    si m == 0LL { retour 0 - 20000; }
    soit e = (haut(b) >> 48) & 16383;
    si e == 0 { e = 1; }
    retour __xbits(m) - 1 + 2 * (e - 8247);
}
fonction __x_signe(k): flottant_petuar { retour flottant_petuar(entier_petuar_signe(k)); }
fonction __x_variable(): flottant_petuar { retour comme_flottant_petuar(0xC0000000000000000000000000000000LL); }
fonction __x_inf(s): flottant_petuar {
    si s == 1 { retour comme_flottant_petuar(0x7FFF0000000000000000000000000000LL); }
    retour comme_flottant_petuar(0xBFFF0000000000000000000000000000LL);
}
fonction pi_128(): flottant_petuar { retour __X_PI; }
fonction plancher_128(x: flottant_petuar): flottant_petuar {
    si !(abs(x) < 2596148429267413814265248164610048.0Q) || x == 0.0Q { retour x; }
    soit t = flottant_petuar(entier_petuar(x));
    si t > x { t = t - 1.0Q; }
    retour t;
}
fonction plafond_128(x: flottant_petuar): flottant_petuar {
    soit t = plancher_128(x);
    si t < x { t = t + 1.0Q; }
    retour t;
}
fonction exponentielle_128(x: flottant_petuar): flottant_petuar { retour __x_exp_parties(x, 0.0Q); }
// exp(p + q), q petit devant p (puissance le donne en deux parties, pour ne pas perdre les bits bas de y log x)
fonction __x_exp_parties(p: flottant_petuar, q: flottant_petuar): flottant_petuar {
    soit x = p + q;
    si x != x { retour x; }
    si x > __X_EXP_MAX { retour __x_inf(0); }
    si x < __X_EXP_MIN { retour 0.0Q; }
    // x = k ln(4) + r : multiplier par 4^k est exact (le quaternaire), par 2^k ne l'est qu'une fois sur deux ;
    // p - 2k ln2 (partie haute) est exact : les deux sont proches, et 2k × la partie haute de ln 2 tient en 112 bits
    soit k = arrondi(x * __X_INV_LN2 * 0.5Q);
    soit fk = __x_signe(2 * k);
    soit r = ((p - fk * __X_LN2_HAUT) + q) - fk * __X_LN2_BAS;
    // |r| <= ln(2) : 36 termes de la série (le dernier vaut moins de 2^-125)
    soit s = 1.0Q;
    soit n = 36;
    tantque n > 0 {
        s = 1.0Q + s * r / flottant_petuar(n);
        n = n - 1;
    }
    si k .> 8000 { retour s * __x_p2(16000) * __x_p2(2 * k - 16000); }
    si k .< 0 - 8000 { retour s * __x_p2(0 - 16000) * __x_p2(2 * k + 16000); }
    retour s * __x_p2(2 * k);
}
// x tronqué à ses 56 bits de tête (la moitié basse de la mantisse effacée) : le produit de deux tels nombres est exact
fonction __x_tronque(x: flottant_petuar): flottant_petuar {
    retour comme_flottant_petuar(bits(x) & 0xFFFFFFFFFFFFFFFFFF00000000000000LL);
}
fonction exp2_128(x: flottant_petuar): flottant_petuar {
    soit k = plancher_128(x);
    retour exponentielle_128((x - k) * __X_LN2_HAUT + (x - k) * __X_LN2_BAS) * __x_p2(entier(k));
}
fonction logarithme_128(x: flottant_petuar): flottant_petuar { retour __x_log_parties(x, 0); }
// le logarithme en deux parties : partie 0 le résultat arrondi h, partie 1 ce qui lui manque (log x = h + b, à 2^-220
// près quand log x est grand) ; puissance s'en sert
fonction __x_log_parties(x: flottant_petuar, partie): flottant_petuar {
    si x != x { retour x; }
    si x < 0.0Q { retour __x_variable(); }
    si x == 0.0Q { retour __x_inf(1); }
    si x == __x_inf(0) { retour x; }
    // x = m × 4^q, 1 <= m < 4 (diviser par 4^q est exact ; par 2 ne l'est pas toujours, en quaternaire) ; puis
    // log m = j ln 2 + 2 artanh((m - 2^j) / (m + 2^j)), j = 0, 1 ou 2 selon m, et |s| <= 0,1716 : 24 termes
    soit q = __x_ex2(x);
    q = (q - (q & 1)) ./ 2;
    soit m = x * __x_p2(0 - 2 * q);
    soit e = 2 * q;
    soit c = 1.0Q;
    si m >= 2.0Q * __X_RACINE2 {
        c = 4.0Q;
        e = e + 2;
    } sinon si m >= __X_RACINE2 {
        c = 2.0Q;
        e = e + 1;
    }
    soit s = (m - c) / (m + c);
    soit z = s * s;
    // le facteur 2 est dans les coefficients (2 / (2n + 1)) : multiplier par 2 arrondit, en quaternaire
    soit t = 2.0Q / 49.0Q;
    soit n = 23;
    tantque n > 1 {
        t = 2.0Q / flottant_petuar(2 * n + 1) + z * t;
        n = n - 1;
    }
    // log m = 2s + s w, w = z (2/3 + z t) ; 2s en deux parties (s + s, et ce que l'arrondi a laissé : exact)
    soit w = z * (2.0Q / 3.0Q + z * t);
    soit d = s + s;
    soit db = (s - d) + s;
    soit fe = __x_signe(e);
    soit a = fe * __X_LN2_HAUT;
    soit reste = s * w + fe * __X_LN2_BAS + db;
    soit bh = d + reste;
    soit bb = (d - bh) + reste;
    si e == 0 {
        si partie == 0 { retour bh; }
        retour bb;
    }
    soit h = a + bh;
    si partie == 0 { retour h; }
    retour ((a - h) + bh) + bb;
}
fonction __x_sin_cos(x: flottant_petuar, decale): flottant_petuar {
    si x != x { retour x; }
    si !(abs(x) < 1000000000.0Q) { retour __x_variable(); }
    soit k = arrondi(x * __X_DEUX_SUR_PI);
    soit fk = __x_signe(k);
    soit r = ((x - fk * __X_PI2_1) - fk * __X_PI2_2) - fk * __X_PI2_3;
    soit z = r * r;
    soit q = (k + decale) & 3;
    // |r| <= pi / 4 : 18 termes
    soit v = 1.0Q;
    soit n = 18;
    si (q & 1) == 0 {
        tantque n > 0 {
            v = 1.0Q - z * v / flottant_petuar((2 * n) * (2 * n + 1));
            n = n - 1;
        }
        v = r * v;
    } sinon {
        tantque n > 0 {
            v = 1.0Q - z * v / flottant_petuar((2 * n - 1) * (2 * n));
            n = n - 1;
        }
    }
    si q >= 2 { retour -v; }
    retour v;
}
fonction sinus_128(x: flottant_petuar): flottant_petuar { retour __x_sin_cos(x, 0); }
fonction cosinus_128(x: flottant_petuar): flottant_petuar { retour __x_sin_cos(x, 1); }
fonction tangente_128(x: flottant_petuar): flottant_petuar { retour __x_sin_cos(x, 0) / __x_sin_cos(x, 1); }
fonction arctangente_128(x: flottant_petuar): flottant_petuar {
    si x != x { retour x; }
    soit ax = abs(x);
    si ax > 1.0e40Q {
        si x < 0.0Q { retour -__X_PI2; }
        retour __X_PI2;
    }
    // atan(ax) = atan(c) + atan(u), u = (ax - c) / (1 + c ax), c = 0, 1/2, 1, 3/2 ; au-delà, pi/2 - atan(1/ax)
    soit h = 0.0Q;
    soit u = ax;
    si ax >= 0.4375Q {
        si ax < 0.6875Q {
            h = __X_ATAN_DEMI;
            u = (ax - 0.5Q) / (1.0Q + 0.5Q * ax);
        } sinon si ax < 1.1875Q {
            h = __X_PI4;
            u = (ax - 1.0Q) / (ax + 1.0Q);
        } sinon si ax < 2.4375Q {
            h = __X_ATAN_3DEMIS;
            u = (ax - 1.5Q) / (1.0Q + 1.5Q * ax);
        } sinon {
            h = __X_PI2;
            u = -1.0Q / ax;
        }
    }
    // |u| <= 0,42 : 48 termes de la série
    soit z = u * u;
    soit t = 1.0Q / 97.0Q;
    soit n = 47;
    tantque n > 0 {
        soit c = 1.0Q / flottant_petuar(2 * n + 1);
        si (n & 1) == 1 { c = -c; }
        t = c + z * t;
        n = n - 1;
    }
    t = 1.0Q + z * t;
    soit r = h + u * t;
    si x < 0.0Q { retour -r; }
    retour r;
}
fonction arctangente2_128(y: flottant_petuar, x: flottant_petuar): flottant_petuar {
    si x != x || y != y { retour __x_variable(); }
    si x == 0.0Q {
        si y > 0.0Q { retour __X_PI2; }
        si y < 0.0Q { retour -__X_PI2; }
        retour 0.0Q;
    }
    soit z = arctangente_128(abs(y / x));
    si x > 0.0Q {
        si y < 0.0Q { retour -z; }
        retour z;
    }
    si y < 0.0Q { retour z - __X_PI; }
    retour __X_PI - z;
}
fonction arcsinus_128(x: flottant_petuar): flottant_petuar {
    si !(abs(x) <= 1.0Q) { retour __x_variable(); }
    retour arctangente2_128(x, racine((1.0Q - x) * (1.0Q + x)));
}
fonction arccosinus_128(x: flottant_petuar): flottant_petuar {
    si !(abs(x) <= 1.0Q) { retour __x_variable(); }
    retour arctangente2_128(racine((1.0Q - x) * (1.0Q + x)), x);
}
fonction puissance_128(x: flottant_petuar, y: flottant_petuar): flottant_petuar {
    si y == 0.0Q { retour 1.0Q; }
    si x != x || y != y { retour __x_variable(); }
    soit entiere = plancher_128(y) == y;
    soit impaire = 0;
    si entiere && abs(y) < 2596148429267413814265248164610048.0Q {
        impaire = (bas(entier_petuar(abs(y))) & 1) != 0;
    }
    si x == 0.0Q {
        si y < 0.0Q { retour __x_inf(0); }
        retour 0.0Q;
    }
    si entiere && abs(y) <= 1024.0Q {
        soit n = entier(abs(y));
        soit b = x;
        soit r = 1.0Q;
        tantque n != 0 {
            si (n & 1) == 1 { r = r * b; }
            b = b * b;
            n = n >> 1;
        }
        si y < 0.0Q { retour 1.0Q / r; }
        retour r;
    }
    si x < 0.0Q {
        si !entiere { retour __x_variable(); }
        soit e2 = __x_puissance(-x, y);
        si impaire { retour -e2; }
        retour e2;
    }
    retour __x_puissance(x, y);
}
// x^y = exp(y log x), x > 0, avec y log x en deux parties : y et log x coupés en 56 + 56 bits, le produit des parties
// hautes est exact, le reste ne compte que pour les bits bas
fonction __x_puissance(x: flottant_petuar, y: flottant_petuar): flottant_petuar {
    soit lh = __x_log_parties(x, 0);
    soit lb = __x_log_parties(x, 1);
    soit yh = __x_tronque(y);
    soit yb = y - yh;
    soit lhh = __x_tronque(lh);
    soit lhb = lh - lhh;
    soit p = yh * lhh;
    soit q = yh * lhb + yb * lh + y * lb;
    retour __x_exp_parties(p, q);
}
// les noms de la version 0.4 (le flottant de 64 bits y était à part)
fonction pi_64(): flottant { retour 3.141592653589793; }
fonction sinus_64(x: flottant): flottant { retour sinus(x); }
fonction cosinus_64(x: flottant): flottant { retour cosinus(x); }
fonction tangente_64(x: flottant): flottant { retour tangente(x); }
fonction exponentielle_64(x: flottant): flottant { retour exponentielle(x); }
fonction logarithme_64(x: flottant): flottant { retour logarithme(x); }
fonction puissance_64(x: flottant, y: flottant): flottant { retour puissance(x, y); }
fonction arctangente_64(x: flottant): flottant { retour arctangente(x); }
fonction arctangente2_64(y: flottant, x: flottant): flottant { retour arctangente2(y, x); }
fonction arcsinus_64(x: flottant): flottant { retour arcsinus(x); }
fonction arccosinus_64(x: flottant): flottant { retour arccosinus(x); }
fonction plancher_64(x: flottant): flottant { retour plancher(x); }
fonction plafond_64(x: flottant): flottant { retour plafond(x); }
// ---- entier_petuar (128 bits) : deux mots, le mot bas d'abord
fonction __qlt(a: entier_128, b: entier_128) {
    soit x = haut(a) ^ 9223372036854775808;
    soit y = haut(b) ^ 9223372036854775808;
    si x != y { retour x < y; }
    retour bas(a) < bas(b);
}
fonction __qltu(a: entier_128, b: entier_128) {
    soit x = haut(a);
    soit y = haut(b);
    si x != y { retour x < y; }
    retour bas(a) < bas(b);
}
fonction __qshl(a: entier_128, n): entier_128 {
    soit k = n & 127;
    soit lo = bas(a);
    soit hi = haut(a);
    si k >= 64 {
        hi = (lo << (k - 64)) & 18446744073709551615;
        lo = 0;
    } sinon si k > 0 {
        hi = (hi << k) | (lo >> (64 - k));
        lo = (lo << k) & 18446744073709551615;
    }
    retour entier_128_de(hi, lo);
}
fonction __qshr_rempli(a: entier_128, n, s): entier_128 {
    soit k = n & 127;
    soit lo = bas(a);
    soit hi = haut(a);
    si k >= 64 {
        soit j = k - 64;
        si j == 0 { lo = hi; } sinon { lo = ((hi >> j) | (s << (64 - j))) & 18446744073709551615; }
        hi = s;
    } sinon si k > 0 {
        lo = ((lo >> k) | (hi << (64 - k))) & 18446744073709551615;
        hi = ((hi >> k) | (s << (64 - k))) & 18446744073709551615;
    }
    retour entier_128_de(hi, lo);
}
fonction __qshr(a: entier_128, n): entier_128 { retour __qshr_rempli(a, n, 0); }
fonction __qsar(a: entier_128, n): entier_128 {
    si haut(a) >= 9223372036854775808 { retour __qshr_rempli(a, n, 18446744073709551615); }
    retour __qshr_rempli(a, n, 0);
}
fonction __qdivu(a: entier_128, b: entier_128, reste): entier_128 {
    si haut(a) == 0 && haut(b) == 0 && bas(b) != 0 {
        si reste == 1 { retour entier_128(bas(a) % bas(b)); }
        retour entier_128(bas(a) / bas(b));
    }
    soit q = 0LL;
    soit r = 0LL;
    pour i dans 0..128 {
        soit dessus = haut(a) >> 63;
        soit rtop = haut(r) >> 63;
        a = a + a;
        r = r + r + entier_128(dessus);
        q = q + q;
        si rtop == 1 || !__qltu(r, b) {
            r = r - b;
            q = q + 1;
        }
    }
    si reste == 1 { retour r; }
    retour q;
}
fonction __qdiv(a: entier_128, b: entier_128, reste): entier_128 {
    soit na = haut(a) >> 63;
    soit nb = haut(b) >> 63;
    si na == 1 { a = 0 - a; }
    si nb == 1 { b = 0 - b; }
    soit q = __qdivu(a, b, reste);
    si reste == 1 {
        si na == 1 { retour 0 - q; }
        retour q;
    }
    si na != nb { retour 0 - q; }
    retour q;
}
fonction __qabs(a: entier_128): entier_128 {
    si haut(a) >= 9223372036854775808 { retour 0 - a; }
    retour a;
}
fonction __qmin(a: entier_128, b: entier_128): entier_128 {
    si __qlt(b, a) { retour b; }
    retour a;
}
fonction __qmax(a: entier_128, b: entier_128): entier_128 {
    si __qlt(a, b) { retour b; }
    retour a;
}
fonction ecrire_entier_128(c, a: entier_128) {
    si a < 0 {
        __mettre(c, 45);
        a = 0 - a;
    }
    // par tranches de 10^18, la plus haute d'abord (trois tranches au plus)
    soit t0 = 0;
    soit t1 = 0;
    soit t2 = 0;
    soit k = 0;
    tantque k == 0 || a != 0 {
        soit q = __qdivu(a, 1000000000000000000, 0);
        soit r = bas(a - q * 1000000000000000000);
        si k == 0 { t0 = r; } sinon si k == 1 { t1 = r; } sinon { t2 = r; }
        a = q;
        k = k + 1;
    }
    soit premier = 1;
    tantque k > 0 {
        k = k - 1;
        soit v = t0;
        si k == 1 { v = t1; } sinon si k == 2 { v = t2; }
        si premier == 1 {
            __mettre_nombre(c, v);
            premier = 0;
        } sinon {
            __ecrire_chiffres(c, v, 18);
        }
    }
}
fonction ecrire_entier_petuar(c, a: entier_128) { ecrire_entier_128(c, a); }
// ---- le point de matière de Lugus, écrit en hex : #RRRRRRRR_VVVVVVVV_BBBBBBBB_MMMMMMMM
fonction ecrire_point(c, x: entier_128) {
    __mettre(c, 35);
    pour k dans 0..32 {
        si k > 0 && k % 8 == 0 { __mettre(c, 95); }
        soit d = bas((x >> (124 - 4 * k)) & 15LL);
        si d < 10 { __mettre(c, 48 + d); } sinon { __mettre(c, 55 + d); }
    }
}
fonction __afficher_p(x: point) {
    ecrire_point(1, bits(x));
    ecrire_car(1, 10);
}
fonction __ecrire_p(x: point) {
    ecrire_point(1, bits(x));
}
fonction __texte_p(x: point): texte {
    soit t = __verifier(nouveau(40));
    ecrire_point(t, bits(x));
    retour __texte_fin(t);
}
fonction __afficher_w(x: entier_128) {
    ecrire_entier_128(1, x);
    ecrire_car(1, 10);
}
fonction __ecrire_w(x: entier_128) {
    ecrire_entier_128(1, x);
}
fonction __texte_w(x: entier_128): texte {
    soit t = __verifier(nouveau(48));
    ecrire_entier_128(t, x);
    retour __texte_fin(t);
}
// ---- arrondis et produit de 64 bits (pour le flottant_petuar et ses échanges)
fonction __xbits(m: entier_128) {
    si haut(m) != 0 { retour 64 + __nbits(haut(m)); }
    retour __nbits(bas(m));
}
// arrondi binaire de m × 2^E (E signé) à p bits de mantisse (le binary128 de l'IEEE 754) ; b : le biais, emax :
// l'exposant de l'infini ; collant : des bits non nuls sous m. Rend les bits sans le signe : exposant << (p - 1), plus
// la fraction.
fonction __xarrondi(m: entier_128, ex, collant, p, b, emax): entier_128 {
    si m == 0LL { retour 0LL; }
    soit n = __xbits(m);
    soit qmin = 2 - b - p;
    soit k = n - p;
    si (ex + k) .< qmin { k = qmin - ex; }
    soit q = 0LL;
    si k .> 0 {
        si k <= 128 {
            soit bas_ = m;
            si k < 128 {
                q = __qshr(m, k);
                bas_ = m - __qshl(q, k);
            }
            soit demi = __qshl(1LL, k - 1);
            si __qltu(demi, bas_) || (bas_ == demi && (collant != 0 || (bas(q) & 1) == 1)) {
                q = q + 1LL;
            }
        }
        ex = ex + k;
        si q == __qshl(1LL, p) {
            q = __qshr(q, 1);
            ex = ex + 1;
        }
    } sinon {
        q = __qshl(m, 0 - k);
        ex = ex + k;
    }
    soit cache = __qshl(1LL, p - 1);
    si __qltu(q, cache) { retour q; }
    soit be = ex + p - 1 + b;
    si be .>= emax { retour __qshl(entier_128(emax), p - 1); }
    retour __qshl(entier_128(be), p - 1) | (q - cache);
}
// arrondi quaternaire de m × 2^ex (ex signé) à p bits de mantisse (p/2 quits, le premier non nul), de biais bi et
// d'exposant infini emax : rend exposant << p, plus la mantisse (sans l'état) ; collant : des bits non nuls sous m.
// Le même pour les trois flottants de Vercintorix : 32 (22 bits, biais 138), 64 (52, 537), petuar (112, 8247).
fonction __qa(m: entier_128, ex, collant, p, bi, emax): entier_128 {
    si m == 0LL { retour 0LL; }
    soit n = __xbits(m);
    soit k = n - p;
    si ((ex + k) & 1) == 1 { k = k + 1; }
    soit emin = 2 - 2 * bi;
    si (ex + k) .< emin { k = emin - ex; }
    soit q = 0LL;
    si k .> 0 {
        si k <= 128 {
            soit bas_ = m;
            si k < 128 {
                q = __qshr(m, k);
                bas_ = m - __qshl(q, k);
            }
            soit demi = __qshl(1LL, k - 1);
            si __qltu(demi, bas_) || (bas_ == demi && (collant != 0 || (bas(q) & 1) == 1)) {
                q = q + 1LL;
            }
        }
        ex = ex + k;
        si q == __qshl(1LL, p) {
            q = __qshl(1LL, p - 2);
            ex = ex + 2;
        }
    } sinon {
        q = __qshl(m, 0 - k);
        ex = ex + k;
    }
    si __qltu(q, __qshl(1LL, p - 2)) { retour q; }
    soit e = ex ./ 2 + bi;
    si e .>= emax { retour __qshl(entier_128(emax), p); }
    retour __qshl(entier_128(e), p) | q;
}
// produit de deux entiers de 64 bits sans signe, sur 128 bits
fonction __xmul64(a, b): entier_128 {
    retour entier_128_de(mul_haut(a, b), a * b);
}
// ---- flottant_petuar : le flottant quaternaire de 128 bits de Vercintorix (2 points profonds, 32 chiffres hex, 64 quits)
// quit 63 : l'état, en logique de Belnap (A 0 inconnu, C 1 négatif, G 2 positif, T/U 3 variable) ; quits 62 à 56 :
// l'exposant en base 4 (7 quits, biais 8247, 16383 : l'infini) ; quits 55 à 0 : la mantisse, 56 chiffres en base 4, le
// premier non nul (sauf sous l'exposant 0). Valeur : mantisse × 4^(exposant − 8247). Arrondi au plus proche, pair au milieu.
fonction __pq_etat(a: entier_128) { retour haut(a) >> 62; }
fonction __pq_ef(a: entier_128) { retour (haut(a) >> 48) & 16383; }
fonction __pq_mant(a: entier_128): entier_128 { retour a & 0x0000FFFFFFFFFFFFFFFFFFFFFFFFFFFFLL; }
// l'exposant binaire du quit 0 de la mantisse : 2 × (exposant − 8247), l'exposant 0 compté comme 1 (sous-normaux)
fonction __pq_ex2(a: entier_128) {
    soit e = __pq_ef(a);
    si e == 0 { e = 1; }
    retour 2 * (e - 8247);
}
fonction __pq_variable(): entier_128 { retour 0xC0000000000000000000000000000000LL; }
fonction __pq_signe(s): entier_128 {
    si s == 1 { retour 0x40000000000000000000000000000000LL; }
    retour 0x80000000000000000000000000000000LL;
}
fonction __pq_inf(s): entier_128 { retour __pq_signe(s) | 0x3FFF0000000000000000000000000000LL; }
// inconnu l'emporte sur un nombre, variable sur tout : 1LL quand les deux sont des nombres (zéros et infinis compris)
fonction __pq_special(a: entier_128, b: entier_128): entier_128 {
    soit ea = __pq_etat(a);
    soit eb = __pq_etat(b);
    si ea == 3 || eb == 3 { retour __pq_variable(); }
    si ea == 0 || eb == 0 { retour 0LL; }
    retour 1LL;
}
fonction __pq_arrondi(m: entier_128, ex, collant): entier_128 {
    retour __qa(m, ex, collant, 112, 8247, 16383);
}
fonction __pq_de_mag(m: entier_128, ex, s): entier_128 {
    retour __pq_signe(s) | __pq_arrondi(m, ex, 0);
}
// la mantisse ramenée à 112 bits, et son exposant binaire
fonction __pq_norm(m: entier_128) { retour 112 - __xbits(m); }
fonction __pq_add(a: entier_128, b: entier_128): entier_128 {
    soit sp = __pq_special(a, b);
    si sp != 1LL { retour sp; }
    soit sa = __pq_etat(a) & 1;
    soit sb = __pq_etat(b) & 1;
    soit fa = __pq_ef(a);
    soit fb = __pq_ef(b);
    si fa == 16383 || fb == 16383 {
        si fa == 16383 && fb == 16383 && sa != sb { retour __pq_variable(); }
        si fa == 16383 { retour a; }
        retour b;
    }
    soit ma = __pq_mant(a);
    soit mb = __pq_mant(b);
    si ma == 0LL {
        si mb == 0LL && sa != sb { retour __pq_signe(0); }
        retour b;
    }
    si mb == 0LL { retour a; }
    soit xa = __pq_ex2(a);
    soit xb = __pq_ex2(b);
    si xa .< xb {
        soit t = ma; ma = mb; mb = t;
        soit u = xa; xa = xb; xb = u;
        soit v = sa; sa = sb; sb = v;
    }
    ma = __qshl(ma, 4);
    mb = __qshl(mb, 4);
    soit d = xa - xb;
    si d > 120 {
        mb = 1LL;
    } sinon si d != 0 {
        soit q = __qshr(mb, d);
        si __qshl(q, d) != mb { q = q | 1LL; }
        mb = q;
    }
    soit s = sa;
    soit m = ma + mb;
    si sa != sb {
        si __qltu(ma, mb) {
            m = mb - ma;
            s = sb;
        } sinon {
            m = ma - mb;
        }
        si m == 0LL { retour __pq_signe(0); }
    }
    retour __pq_signe(s) | __pq_arrondi(m, xa - 4, 0);
}
fonction __pq_neg(a: entier_128): entier_128 {
    soit e = __pq_etat(a);
    si e == 1 || e == 2 { retour a ^ 0xC0000000000000000000000000000000LL; }
    retour a;
}
fonction __pq_sub(a: entier_128, b: entier_128): entier_128 { retour __pq_add(a, __pq_neg(b)); }
fonction __pq_mul(a: entier_128, b: entier_128): entier_128 {
    soit sp = __pq_special(a, b);
    si sp != 1LL { retour sp; }
    soit s = 1;
    si __pq_etat(a) == __pq_etat(b) { s = 0; }
    soit ma = __pq_mant(a);
    soit mb = __pq_mant(b);
    soit fa = __pq_ef(a);
    soit fb = __pq_ef(b);
    si fa == 16383 || fb == 16383 {
        si (fa != 16383 && ma == 0LL) || (fb != 16383 && mb == 0LL) { retour __pq_variable(); }
        retour __pq_inf(s);
    }
    si ma == 0LL || mb == 0LL { retour __pq_signe(s); }
    soit ka = __pq_norm(ma);
    soit kb = __pq_norm(mb);
    ma = __qshl(ma, ka);
    mb = __qshl(mb, kb);
    soit al = bas(ma);
    soit ah = haut(ma);
    soit bl = bas(mb);
    soit bh = haut(mb);
    soit lo = __xmul64(al, bl);
    soit mi = __xmul64(ah, bl) + __xmul64(al, bh);
    soit hi = __xmul64(ah, bh) + entier_128_de(0, haut(mi));
    soit lo2 = lo + entier_128_de(bas(mi), 0);
    si __qltu(lo2, lo) { hi = hi + 1LL; }
    soit m = __qshl(hi, 29) | __qshr(lo2, 99);
    soit collant = 0;
    si __qshl(lo2, 29) != 0LL { collant = 1; }
    retour __pq_signe(s) | __pq_arrondi(m, __pq_ex2(a) - ka + __pq_ex2(b) - kb + 99, collant);
}
fonction __pq_div(a: entier_128, b: entier_128): entier_128 {
    soit sp = __pq_special(a, b);
    si sp != 1LL { retour sp; }
    soit s = 1;
    si __pq_etat(a) == __pq_etat(b) { s = 0; }
    soit ma = __pq_mant(a);
    soit mb = __pq_mant(b);
    soit fa = __pq_ef(a);
    soit fb = __pq_ef(b);
    si fa == 16383 {
        si fb == 16383 { retour __pq_variable(); }
        retour __pq_inf(s);
    }
    si fb == 16383 { retour __pq_signe(s); }
    si mb == 0LL {
        si ma == 0LL { retour __pq_variable(); }
        retour __pq_inf(s);
    }
    si ma == 0LL { retour __pq_signe(s); }
    soit ka = __pq_norm(ma);
    soit kb = __pq_norm(mb);
    ma = __qshl(ma, ka);
    mb = __qshl(mb, kb);
    soit r = ma;
    soit q = 0LL;
    pour i dans 0..117 {
        q = q + q;
        si !__qltu(r, mb) {
            r = r - mb;
            q = q + 1LL;
        }
        r = r + r;
    }
    soit collant = 0;
    si r != 0LL { collant = 1; }
    retour __pq_signe(s) | __pq_arrondi(q, (__pq_ex2(a) - ka) - (__pq_ex2(b) - kb) - 116, collant);
}
fonction __pq_racine(a: entier_128): entier_128 {
    soit st = __pq_etat(a);
    si st == 0 || st == 3 { retour a; }
    soit m = __pq_mant(a);
    soit f0 = __pq_ef(a);
    si f0 != 16383 && m == 0LL { retour a; }
    si st == 1 { retour __pq_variable(); }
    si f0 == 16383 { retour a; }
    soit k = __pq_norm(m);
    m = __qshl(m, k);
    soit x = __pq_ex2(a) - k;
    si (x & 1) == 1 {
        m = m + m;
        x = x - 1;
    }
    soit nb = __xbits(m);
    soit paires = (nb + 121) / 2;
    soit f = __qshl(m, 248 - 2 * paires);
    soit res = 0LL;
    soit reste = 0LL;
    pour j dans 0..paires {
        soit deux = haut(f) >> 62;
        f = f + f;
        f = f + f;
        reste = reste + reste;
        reste = reste + reste + entier_128(deux);
        soit t = res + res;
        t = t + t + 1LL;
        res = res + res;
        si !__qltu(reste, t) {
            reste = reste - t;
            res = res + 1LL;
        }
    }
    soit collant = 0;
    si reste != 0LL { collant = 1; }
    soit y = x - 120;
    si y .< 0 { y = 0 - ((0 - y) >> 1); } sinon { y = y >> 1; }
    retour __pq_signe(0) | __pq_arrondi(res, y, collant);
}
// 0 : égaux, 1 : a < b, 2 : a > b, 3 : sans ordre (inconnu ou variable)
fonction __pq_cmp(a: entier_128, b: entier_128) {
    si __pq_special(a, b) != 1LL { retour 3; }
    soit ma = a & 0x3FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFLL;
    soit mb = b & 0x3FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFLL;
    soit na = __pq_etat(a) & 1;
    soit nb = __pq_etat(b) & 1;
    si ma == 0LL && mb == 0LL { retour 0; }
    si na != nb {
        si na == 1 { retour 1; }
        retour 2;
    }
    si ma == mb { retour 0; }
    si __qltu(ma, mb) != na { retour 1; }
    retour 2;
}
fonction __pq_lt(a: entier_128, b: entier_128) { retour __pq_cmp(a, b) == 1; }
fonction __pq_le(a: entier_128, b: entier_128) { retour __pq_cmp(a, b) < 2; }
fonction __pq_gt(a: entier_128, b: entier_128) { retour __pq_cmp(a, b) == 2; }
fonction __pq_ge(a: entier_128, b: entier_128) { retour (__pq_cmp(a, b) & 1) == 0; }
fonction __pq_eq(a: entier_128, b: entier_128) { retour __pq_cmp(a, b) == 0; }
fonction __pq_ne(a: entier_128, b: entier_128) { retour __pq_cmp(a, b) != 0; }
// conversions
fonction __pq_de_e(x): entier_128 {
    si x == 0 { retour __pq_signe(0); }
    retour __pq_de_mag(entier_128_de(0, x), 0, 0);
}
fonction __pq_de_w(w: entier_128): entier_128 {
    si w == 0LL { retour __pq_signe(0); }
    si (haut(w) >> 63) == 1 { retour __pq_de_mag(0LL - w, 0, 1); }
    retour __pq_de_mag(w, 0, 0);
}
// depuis le flottant de 64 bits : exact (52 bits de mantisse dans 112)
fonction __pq_de_f(dx: flottant): entier_128 {
    soit b = bits(dx);
    soit st = b >> 62;
    si st == 0 { retour 0LL; }
    si st == 3 { retour __pq_variable(); }
    soit s = st & 1;
    soit e = (b >> 52) & 1023;
    soit m = b & 4503599627370495;
    si e == 1023 { retour __pq_inf(s); }
    si m == 0 { retour __pq_signe(s); }
    si e == 0 { e = 1; }
    retour __pq_signe(s) | __pq_arrondi(entier_128_de(0, m), 2 * (e - 537), 0);
}
fonction __pq_de_s(x: flottant_32): entier_128 { retour __pq_de_f(flottant(x)); }
// vers le flottant de 64 bits, en un seul arrondi (quaternaire, 26 quits)
fonction __pq_vers_f(a: entier_128): flottant {
    soit st = __pq_etat(a);
    si st == 0 { retour comme_flottant(0); }
    si st == 3 { retour __f_variable(); }
    si __pq_ef(a) == 16383 { retour __f_inf(st & 1); }
    soit r = __qa(__pq_mant(a), __pq_ex2(a), 0, 52, 537, 1023);
    retour comme_flottant((st << 62) | bas(r));
}
// vers le flottant de 32 bits, en un seul arrondi (11 quits)
fonction __pq_vers_s(a: entier_128): flottant_32 {
    soit st = __pq_etat(a);
    si st == 0 { retour comme_flottant_32(0); }
    si st == 3 { retour comme_flottant_32(3221225472); }
    si __pq_ef(a) == 16383 { retour comme_flottant_32((st << 30) | 1069547520); }
    soit r = __qa(__pq_mant(a), __pq_ex2(a), 0, 22, 138, 255);
    retour comme_flottant_32((st << 30) | bas(r));
}
// vers entier_petuar en tronquant vers zéro, saturé aux bornes ; inconnu et variable donnent 0
fonction __pq_vers_w(a: entier_128): entier_128 {
    soit st = __pq_etat(a);
    si st == 0 || st == 3 { retour 0LL; }
    soit m = __pq_mant(a);
    soit x = __pq_ex2(a);
    si __pq_ef(a) == 16383 || (m != 0LL && x .>= 0 && x + __xbits(m) > 127) {
        si st == 1 { retour 0x80000000000000000000000000000000LL; }
        retour 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFLL;
    }
    si m == 0LL { retour 0LL; }
    si x .>= 0 {
        m = __qshl(m, x);
    } sinon si (0 - x) >= 128 {
        m = 0LL;
    } sinon {
        m = __qshr(m, 0 - x);
    }
    si st == 1 { retour 0LL - m; }
    retour m;
}
// échange avec le binary128 de l'IEEE 754 : vers lui c'est exact, depuis lui on arrondit (111 à 112 bits ici, 113 là-bas)
fonction __pq_vers_ieee(a: entier_128): entier_128 {
    soit st = __pq_etat(a);
    si st == 0 || st == 3 { retour 0x7FFF8000000000000000000000000000LL; }
    soit r = 0x7FFF0000000000000000000000000000LL;
    si __pq_ef(a) != 16383 { r = __xarrondi(__pq_mant(a), __pq_ex2(a), 0, 113, 16383, 32767); }
    si st == 1 { retour r | 0x80000000000000000000000000000000LL; }
    retour r;
}
fonction __pq_de_ieee(b: entier_128): entier_128 {
    soit s = haut(b) >> 63;
    soit e = (haut(b) >> 48) & 32767;
    soit f = b & 0x0000FFFFFFFFFFFFFFFFFFFFFFFFFFFFLL;
    si e == 32767 {
        si f != 0LL { retour __pq_variable(); }
        retour __pq_inf(s);
    }
    si e == 0 && f == 0LL { retour __pq_signe(s); }
    si e == 0 { retour __pq_de_mag(f, 0 - 16494, s); }
    retour __pq_de_mag(f | 0x00010000000000000000000000000000LL, e - 16495, s);
}
fonction __pq_abs(a: entier_128): entier_128 {
    si __pq_etat(a) == 1 { retour a ^ 0xC0000000000000000000000000000000LL; }
    retour a;
}
fonction __pq_min(a: entier_128, b: entier_128): entier_128 {
    soit sp = __pq_special(a, b);
    si sp != 1LL { retour sp; }
    si __pq_cmp(b, a) == 1 { retour b; }
    retour a;
}
fonction __pq_max(a: entier_128, b: entier_128): entier_128 {
    soit sp = __pq_special(a, b);
    si sp != 1LL { retour sp; }
    si __pq_cmp(a, b) == 1 { retour b; }
    retour a;
}
// l'état d'un flottant_petuar, en logique de Belnap : inconnu, faux (négatif), vrai (positif), variable (contradiction)
fonction etat(x: flottant_petuar): logique { retour comme_logique(__pq_etat(bits(x))); }
fonction pi_petuar(): flottant_petuar { retour 3.14159265358979323846264338327950288419716939937510582Q; }
fonction inconnu_petuar(): flottant_petuar { retour comme_flottant_petuar(0LL); }
fonction variable_petuar(): flottant_petuar { retour comme_flottant_petuar(0xC0000000000000000000000000000000LL); }
// écriture décimale : les chiffres les plus courts qui redonnent exactement le nombre (d = (0 - 1)), ou d
// décimales
fonction ecrire_flottant_petuar(c, x: flottant_petuar, d) {
    soit a = bits(x);
    soit st = __pq_etat(a);
    si st == 0 || st == 3 || __pq_ef(a) == 16383 {
        __ecrire_quat(c, st, __pq_ef(a), 0, 112, 8247, 16383, d);
        retour;
    }
    si st == 1 { __mettre(c, 45); }
    soit m = __pq_mant(a);
    soit f = __bn_neuf(bas(m));
    soit h = haut(m);
    si h != 0 {
        tantque longueur(f) < 4 { ajouter(f, 0); }
        ajouter(f, h & 65535); ajouter(f, (h >> 16) & 65535); ajouter(f, (h >> 32) & 65535);
        tantque longueur(f) > 0 && f[longueur(f) - 1] == 0 { retirer(f); }
    }
    soit e = __pq_ex2(a);
    si d != (0 - 1) {
        si d > 60 { d = 60; }
        __ecrire_fixe(c, f, e, d);
        retour;
    }
    si longueur(f) == 0 {
        __mettre_mot(c, 48, 46, 48, 0);
        retour;
    }
    // au bas d'une puissance de 4, le voisin du dessous est quatre fois plus près
    soit bord = 0;
    si __pq_ef(a) > 1 && m == 0x00004000000000000000000000000000LL { bord = 2; }
    __ecrire_dragon(c, __dragon(f, e, bord));
}
fonction __afficher_x(x: flottant_petuar) {
    ecrire_flottant_petuar(1, x, (0 - 1));
    ecrire_car(1, 10);
}
fonction __ecrire_x(x: flottant_petuar) {
    ecrire_flottant_petuar(1, x, (0 - 1));
}
fonction __texte_x(x: flottant_petuar): texte {
    soit t = __verifier(nouveau(48));
    ecrire_flottant_petuar(t, x, (0 - 1));
    retour __texte_fin(t);
}
// les 64 quits d'un entier_petuar en bases (A C G T, ou U pour l'ARN), le quit 63 d'abord ; et ses deux points profonds
fonction ecrire_adn(c, w: entier_128, arn) {
    pour i dans 0..64 {
        soit k = 63 - i;
        soit mot = bas(w);
        si k >= 32 { mot = haut(w); }
        soit q = (mot >> ((k & 31) * 2)) & 3;
        si q == 0 { __mettre(c, 65); } sinon si q == 1 { __mettre(c, 67); } sinon si q == 2 { __mettre(c, 71); }
        sinon si arn == 1 { __mettre(c, 85); } sinon { __mettre(c, 84); }
    }
}
fonction ecrire_cube(c, w: entier_128) {
    ecrire_hexa(c, haut(w));
    __mettre(c, 95);
    __hexa16(c, bas(w));
}
fonction texte_adn(w: entier_128): texte {
    soit t = __verifier(nouveau(68));
    ecrire_adn(t, w, 0);
    retour __texte_fin(t);
}
fonction texte_arn(w: entier_128): texte {
    soit t = __verifier(nouveau(68));
    ecrire_adn(t, w, 1);
    retour __texte_fin(t);
}
fonction texte_cube(w: entier_128): texte {
    soit t = __verifier(nouveau(40));
    ecrire_cube(t, w);
    retour __texte_fin(t);
}
// ---- hasard : xorshift de 64 bits (13, 7, 17)
fonction graine(n) {
    soit x = n ^ 88172645463325252;
    si x == 0 { x = 1; }
    @3[14680057] = x;
    pour i dans 0..8 { hasard_mot(); }
}
fonction hasard_mot() {
    soit x = @3[14680057];
    si x == 0 { x = 88172645463325252; }
    // le xorshift de 64 bits (0.833 : l'entier a 128 bits ; le générateur reste celui de 64 bits : la même graine, la
    // même suite qu'avant)
    x = (x ^ (x << 13)) & 18446744073709551615;
    x = x ^ (x >> 7);
    x = (x ^ (x << 17)) & 18446744073709551615;
    @3[14680057] = x;
    retour x;
}
fonction hasard(n) {
    si n == 0 { retour hasard_mot(); }
    retour hasard_mot() % n;
}
fonction hasard_entre(a, b) {
    retour a + hasard(b - a + 1);
}
fonction hasard_flottant(): flottant {
    retour flottant(hasard_mot() >> 11) * 1.1102230246251565e-16;
}
fonction graine_bruit() {
    graine(bruit());
}
fonction bruit_logique(): logique {
    retour comme_logique(bruit());
}
// ---- tableaux dynamiques : une poignée (étage 3) : longueur, capacité, indice des données (étage 3)
fonction tableau(n) {
    soit h = __verifier(nouveau(3));
    soit p = h & 16777215;
    soit cap = n;
    si cap < 4 {
        cap = 4;
    }
    @3[p] = n;
    @3[p + 1] = cap;
    @3[p + 2] = __verifier(nouveau(cap)) & 16777215;
    retour h;
}
fonction tableau_flottants(n): flottant[] {
    // un tableau dynamique de n flottants, 0.0 au départ (le zéro du flottant de 64 bits : son état « positif », 1 << 63)
    soit t = tableau(n);
    soit d = @3[(t & 16777215) + 2];
    pour i dans 0..n {
        @3[d + i] = 9223372036854775808;
    }
    retour t;
}
fonction __remplir(t, i, v) {
    @3[@3[(t & 16777215) + 2] + i] = v;
    retour t;
}
fonction __ajouter(t, v) {
    soit p = t & 16777215;
    soit n = @3[p];
    soit cap = @3[p + 1];
    soit d = @3[p + 2];
    si n == cap {
        soit d2 = __verifier(nouveau(2 * cap)) & 16777215;
        pour i dans 0..n {
            @3[d2 + i] = @3[d + i];
        }
        liberer(0xC000000000000000 + d);
        d = d2;
        @3[p + 1] = 2 * cap;
        @3[p + 2] = d;
    }
    @3[d + n] = v;
    @3[p] = n + 1;
}
fonction ajouter(t, v) {
    __ajouter(t, v);
}
fonction retirer(t) {
    soit p = t & 16777215;
    soit n = @3[p];
    si n == 0 {
        retour 0;
    }
    @3[p] = n - 1;
    retour @3[@3[p + 2] + n - 1];
}
fonction inserer(t, i, v) {
    __ajouter(t, 0);
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit k = @3[p] - 1;
    tantque k > i {
        @3[d + k] = @3[d + k - 1];
        k = k - 1;
    }
    @3[d + i] = v;
}
fonction enlever(t, i) {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit n = @3[p];
    soit v = @3[d + i];
    pour k dans i..n - 1 {
        @3[d + k] = @3[d + k + 1];
    }
    @3[p] = n - 1;
    retour v;
}
fonction vider(t) {
    @3[t & 16777215] = 0;
}
fonction indice(t, v) {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    pour k dans 0..@3[p] {
        si @3[d + k] == v {
            retour k;
        }
    }
    retour (0 - 1);
}
fonction contient(t, v) {
    retour indice(t, v) != (0 - 1);
}
fonction somme(t) {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit s = 0;
    pour k dans 0..@3[p] {
        s = s + @3[d + k];
    }
    retour s;
}
fonction presenter() {
    // la toile : montre l'image préparée par ecran(l, h) ; rend 0 tant que tout va bien (la machine sans fenêtre rend toujours 0),
    // 1 quand la fenêtre a été fermée, (0 - 1) si le programme n'a pas préparé d'image
    retour __service(12, 0);
}
// 0.859z : le titre de la fenêtre (le code machine sous Windows ; ailleurs, rien) ; rend 1 s'il est posé
fonction titre_fenetre(t: texte) {
    retour __service(48, t);
}
fonction presenter_cube(f) {
    // 0.849 : l'image rangée dans le cube de fréquence f de l'étage 2 (le point i : 0xRRGGBB, la taille d'ecran(l, h)),
    // posée à l'étage 1 et présentée ; rend l'empreinte de l'image (FNV-1a de 64 bits des points, dans l'ordre). Une
    // image que la carte vient de rendre se montre sans redescendre au processeur (la forge, Taranis)
    retour __service(34, f);
}
fonction gene(lieu) {
    // 0.849 : ce que le Vergobret a appris du gène « choix » de ce lieu (un nombre du programme), en valeur sue : vrai
    // (le choix s'exprime), faux (il se tait), inconnu ou variable (à mesurer : noter_gene) ; hors de la forge : inconnu
    retour __service(35, lieu);
}
fonction noter_gene(lieu, avec, sans) {
    // 0.849 : une mesure pour le Vergobret : le temps avec le choix exprimé et sans (en microsecondes, moins de 2^24)
    retour __service(36, (lieu & 65535) | ((avec & 16777215) << 16) | ((sans & 16777215) << 40));
}
fonction ranger_cube(etage, f) {
    // écrit sur disque le cube de fréquence f de l'étage (fichier cube64-ÉTAGE-FRÉQUENCE.cub, à côté du programme), avec le
    // brin de chaque mot ; ses pages sont relues d'elles-mêmes, à la demande, au premier accès ; rend le nombre de pages
    retour __service(11, cube_adresse(etage, f, 0));
}
fonction etat_disque(): logique {
    // l'état des cubes relus sur disque depuis le dernier appel : chaque cube y est écrit avec son anti-cube (le miroir
    // inversé) ; vrai : les deux copies s'accordent ; faux : une seule était lisible, le cube a été réparé à partir
    // d'elle ; variable : elles se contredisent (la première est gardée) ; inconnu : rien n'a été relu
    retour comme_logique(__service(22, 0));
}
// le cube de transfert jetable : un cube entier sert de brouillon (par exemple cube_adresse(2, f, i)) ; jeter_cube le
// vide d'un coup (ses pages quittent la mémoire, sans être relues du disque) ; rend le nombre de pages jetées
fonction jeter_cube(etage, f) {
    retour __service(13, cube_adresse(etage, f, 0));
}
fonction cube_mere(nom: texte) {
    // 0.63 : le cube mère du programme (un nom, comme un fichier ; il n'a pas de fréquence) : ensuite ranger_cube écrit
    // le sous-cube NOM-ÉTAGE-FRÉQUENCE et met à jour le cube mère NOM (son squelette : à l'adresse de chaque fréquence,
    // le sous-cube qu'elle porte), et les pages se relisent sous ce nom ; deux programmes ont chacun toutes leurs
    // fréquences. Rend l'indicatif (l'empreinte du nom) ; un nom vide : plus de cube mère ; un nom refusé : faux
    retour __service(30, nom);
}
fonction face(f, k) {
    // 0.64 : une face de la molécule f (une fonction passée en valeur), lue dans le cube du programme pendant qu'il
    // tourne ; k : 0 ce qu'elle est, 1 ce qu'elle touche, 2 ses racines, 3 ses branches, 4 ses promesses, 5 sa mémoire.
    // Le programme lancé depuis son cube (le code à l'étage Đ, les faces aux étages 1 à 3) ; sinon 0
    retour __service(31, (k << 32) | ((f >> 1) & 4294967295));
}
fonction centre(f): logique {
    // 0.64 : le centre de la molécule f, à cette lecture : vrai (son code est celui du cube), faux (le cube a été réparé
    // en le lisant), variable (son code n'est plus celui du cube), inconnu (pas de faces)
    retour comme_logique(__service(31, 25769803776 | ((f >> 1) & 4294967295)));
}
fonction parler(t) {
    soit c = ouvrir_ecriture("voix:");
    si c != (0 - 1) {
        ecrire_texte(c, t);
        fermer(c);
    }
}
// ---- la toile : l'image (étage 1), un point profond #RRRRGGGGBBBBAAAA par pixel
fonction ecran(l, h) {
    @3[14680058] = l;
    @3[14680059] = h;
    pour i dans 0..(l * h) {
        @1[i] = 0;
    }
}
// une couleur de 8 bits par canal, approfondie à 16 bits (c × 257), opaque
fonction rgb(r, g, b) {
    retour (((r & 255) * 257) << 48) | (((g & 255) * 257) << 32) | (((b & 255) * 257) << 16) | 65535;
}
// une couleur profonde : 16 bits par canal
fonction rgb16(r, g, b) {
    retour ((r & 65535) << 48) | ((g & 65535) << 32) | ((b & 65535) << 16) | 65535;
}
fonction pixel(x, y, c) {
    soit l = @3[14680058];
    si x < l && y < @3[14680059] {
        @1[y * l + x] = c;
    }
}
fonction rectangle(x, y, l, h, c) {
    pour j dans 0..h {
        pour i dans 0..l {
            pixel(x + i, y + j, c);
        }
    }
}
fonction disque(cx, cy, r, c) {
    pour j dans 0..(2 * r + 1) {
        pour i dans 0..(2 * r + 1) {
            soit dx = i - r;
            soit dy = j - r;
            si dx * dx + dy * dy <= r * r {
                pixel(cx + dx, cy + dy, c);
            }
        }
    }
}
fonction trait(x0, y0, x1, y1, c) {
    soit dx = abs(x1 - x0);
    soit dy = abs(y1 - y0);
    soit sx = 1;
    si x1 .< x0 {
        sx = 0 - 1;
    }
    soit sy = 1;
    si y1 .< y0 {
        sy = 0 - 1;
    }
    soit err = dx - dy;
    soit fini = 0;
    tantque fini == 0 {
        pixel(x0, y0, c);
        si x0 == x1 && y0 == y1 {
            fini = 1;
        } sinon {
            soit e2 = 2 * err;
            si e2 .> 0 - dy {
                err = err - dy;
                x0 = x0 + sx;
            }
            si e2 .< dx {
                err = err + dx;
                y0 = y0 + sy;
            }
        }
    }
}
// triangle plein dont la couleur se fond d'un sommet à l'autre (ombrage de Gouraud) : chaque sommet a sa couleur profonde
fonction triangle(x0, y0, c0, x1, y1, c1, x2, y2, c2) {
    soit l = @3[14680058];
    soit h = @3[14680059];
    soit aire = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0);
    si aire == 0 { retour; }
    si aire .< 0 {
        soit tx = x1; x1 = x2; x2 = tx;
        soit ty = y1; y1 = y2; y2 = ty;
        soit tc = c1; c1 = c2; c2 = tc;
        aire = 0 - aire;
    }
    // la boîte du triangle, coupée aux bords de l'image
    soit xa = x0; si x1 .< xa { xa = x1; } si x2 .< xa { xa = x2; } si xa .< 0 { xa = 0; }
    soit ya = y0; si y1 .< ya { ya = y1; } si y2 .< ya { ya = y2; } si ya .< 0 { ya = 0; }
    soit xb = x0; si x1 .> xb { xb = x1; } si x2 .> xb { xb = x2; } si xb .>= l { xb = l - 1; }
    soit yb = y0; si y1 .> yb { yb = y1; } si y2 .> yb { yb = y2; } si yb .>= h { yb = h - 1; }
    si xa .> xb || ya .> yb { retour; }
    // les trois poids (fonctions d'arête), qui avancent d'un pas constant d'un point au suivant
    soit r0 = c0 >> 48; soit g0 = (c0 >> 32) & 65535; soit b0 = (c0 >> 16) & 65535;
    soit r1 = c1 >> 48; soit g1 = (c1 >> 32) & 65535; soit b1 = (c1 >> 16) & 65535;
    soit r2 = c2 >> 48; soit g2 = (c2 >> 32) & 65535; soit b2 = (c2 >> 16) & 65535;
    soit a0 = y1 - y2; soit b0p = x2 - x1;
    soit a1 = y2 - y0; soit b1p = x0 - x2;
    soit a2 = y0 - y1; soit b2p = x1 - x0;
    soit w0l = (x2 - x1) * (ya - y1) - (y2 - y1) * (xa - x1);
    soit w1l = (x0 - x2) * (ya - y2) - (y0 - y2) * (xa - x2);
    soit w2l = (x1 - x0) * (ya - y0) - (y1 - y0) * (xa - x0);
    soit y = ya;
    tantque y .<= yb {
        soit w0 = w0l;
        soit w1 = w1l;
        soit w2 = w2l;
        soit p = y * l + xa;
        soit x = xa;
        tantque x .<= xb {
            si (w0 | w1 | w2) < 9223372036854775808 {
                soit r = (w0 * r0 + w1 * r1 + w2 * r2) / aire;
                soit g = (w0 * g0 + w1 * g1 + w2 * g2) / aire;
                soit b = (w0 * b0 + w1 * b1 + w2 * b2) / aire;
                @1[p] = (r << 48) | (g << 32) | (b << 16) | 65535;
            }
            w0 = w0 + a0;
            w1 = w1 + a1;
            w2 = w2 + a2;
            p = p + 1;
            x = x + 1;
        }
        w0l = w0l + b0p;
        w1l = w1l + b1p;
        w2l = w2l + b2p;
        y = y + 1;
    }
}
// ---- l'interactif (une fenêtre : la toile ou Ogmios ; sans fenêtre, souris, touche et molette rendent 0)
fonction cadence(ms) {
    // presenter() attend au moins ms millisecondes depuis l'image précédente (16 par défaut : 60 images par seconde ; 0 : sans
    // attendre) ; c'est aussi la durée de chaque image d'une animation GIF ; rend l'ancienne cadence
    retour __service(19, ms);
}
fonction horloge() {
    // les millisecondes écoulées depuis le lancement du programme
    retour __service(18, 0);
}
fonction horloge_us() {
    // 0.849 : les microsecondes écoulées depuis le lancement du programme
    retour __service(18, 1);
}
fonction souris() {
    // la souris dans l'image du programme, en un mot : x (bits 0 à 11), y (12 à 23), boutons (24 à 26 : gauche 1, droit 2,
    // milieu 4), dans l'image (27) ; voir souris_x, souris_y, souris_boutons, souris_dedans
    retour __service(16, 0);
}
fonction souris_x(m) {
    retour m & 4095;
}
fonction souris_y(m) {
    retour (m >> 12) & 4095;
}
fonction souris_boutons(m) {
    retour (m >> 24) & 7;
}
fonction souris_dedans(m) {
    retour (m >> 27) & 1;
}
// le déplacement de la souris depuis le dernier appel, en pixels de l'écran (même au-delà des bords de l'image tant
// qu'un bouton est tenu) : pour tourner la tête dans un jeu ; glisse_x(g), glisse_y(g) le lisent (signés)
fonction souris_glisse() {
    retour __service(23, 0);
}
fonction glisse_x(g) {
    soit v = g & 65535;
    si v >= 32768 { retour v - 65536; }
    retour v;
}
fonction glisse_y(g) {
    soit v = (g >> 16) & 65535;
    si v >= 32768 { retour v - 65536; }
    retour v;
}
fonction molette() {
    // les crans de molette depuis le dernier appel (vers l'avant : positif)
    retour __service(20, 0);
}
fonction touche() {
    // la prochaine touche appuyée, sans attendre : un caractère, ou 65536 + le code d'une touche sans caractère (les
    // flèches : touche_gauche()…) ; 0 s'il n'y en a pas
    retour __service(17, 0);
}
fonction appuyee(t) {
    // 1 si la touche t (un caractère, ou touche_gauche()…) est enfoncée en ce moment, sinon 0 : pour un jeu
    retour __service(21, t);
}
fonction touche_gauche() {
    retour 65573;
}
fonction touche_haut() {
    retour 65574;
}
fonction touche_droite() {
    retour 65575;
}
fonction touche_bas() {
    retour 65576;
}
fonction touche_entree() {
    retour 13;
}
fonction touche_echap() {
    retour 27;
}
fonction touche_espace() {
    retour 32;
}
// ---- l'anti-cube des couleurs : anti(c) = 65535 - c sur chaque voie (symétrie par le gris du centre du cube), l'alpha gardé ;
// anti(anti(c)) = c : un curseur ou une sélection se pose et s'enlève sans garder le fond
fonction anti_couleur(c) {
    retour c ^ 18446744073709486080;
}
fonction pixel_anti(x, y) {
    soit l = @3[14680058];
    si x < l && y < @3[14680059] {
        @1[y * l + x] = @1[y * l + x] ^ 18446744073709486080;
    }
}
fonction rectangle_anti(x, y, l, h) {
    pour j dans 0..h {
        pour i dans 0..l {
            pixel_anti(x + i, y + j);
        }
    }
}
// ---- le texte dans l'image : une police de 5 × 7 points, chaque glyphe en 5 colonnes de 7 points (bit 0 : la ligne du
// haut), les quatre premières dans un mot rendu par __glyphe_a, la cinquième par __glyphe_b (une recherche en arbre :
// rien n'est rangé en mémoire, et rien n'est ajouté à un programme qui n'écrit pas de texte) ; les lettres françaises ont leur accent (é è ê ë à â ç ù û ô î ï É È À Ç) ; un caractère inconnu
// laisse sa place vide
fonction __glyphe_a(k) {
    si k < 58 {
        si k < 29 {
            si k < 14 {
                si k < 7 {
                    si k < 3 {
                        si k < 1 {
                            retour 0;
                        }
                        si k < 2 {
                            retour 1556480;
                        }
                        retour 14680960;
                    }
                    si k < 5 {
                        si k < 4 {
                            retour 266682260;
                        }
                        retour 90166564;
                    }
                    si k < 6 {
                        retour 209848739;
                    }
                    retour 72705206;
                }
                si k < 10 {
                    si k < 8 {
                        retour 49664;
                    }
                    si k < 9 {
                        retour 136875520;
                    }
                    retour 59285632;
                }
                si k < 12 {
                    si k < 11 {
                        retour 17794068;
                    }
                    retour 17794056;
                }
                si k < 13 {
                    retour 796672;
                }
                retour 16909320;
            }
            si k < 21 {
                si k < 17 {
                    si k < 15 {
                        retour 1585152;
                    }
                    si k < 16 {
                        retour 8521760;
                    }
                    retour 145909950;
                }
                si k < 19 {
                    si k < 18 {
                        retour 136306944;
                    }
                    retour 154431682;
                }
                si k < 20 {
                    retour 158425249;
                }
                retour 266635800;
            }
            si k < 25 {
                si k < 23 {
                    si k < 22 {
                        retour 145842855;
                    }
                    retour 154297660;
                }
                si k < 24 {
                    retour 10647681;
                }
                retour 154297526;
            }
            si k < 27 {
                si k < 26 {
                    retour 87188614;
                }
                retour 891648;
            }
            si k < 28 {
                retour 895744;
            }
            retour 136874504;
        }
        si k < 43 {
            si k < 36 {
                si k < 32 {
                    si k < 30 {
                        retour 42273300;
                    }
                    si k < 31 {
                        retour 42508416;
                    }
                    retour 20201602;
                }
                si k < 34 {
                    si k < 33 {
                        retour 138306738;
                    }
                    retour 19023102;
                }
                si k < 35 {
                    retour 154297599;
                }
                retour 137388222;
            }
            si k < 39 {
                si k < 37 {
                    retour 72376575;
                }
                si k < 38 {
                    retour 154297599;
                }
                retour 19023103;
            }
            si k < 41 {
                si k < 40 {
                    retour 154296510;
                }
                retour 16909439;
            }
            si k < 42 {
                retour 138403968;
            }
            retour 133193760;
        }
        si k < 50 {
            si k < 46 {
                si k < 44 {
                    retour 71631999;
                }
                si k < 45 {
                    retour 135274623;
                }
                retour 4391295;
            }
            si k < 48 {
                si k < 47 {
                    retour 33686143;
                }
                retour 137388222;
            }
            si k < 49 {
                retour 19023103;
            }
            retour 70541502;
        }
        si k < 54 {
            si k < 52 {
                si k < 51 {
                    retour 86394111;
                }
                retour 154297542;
            }
            si k < 53 {
                retour 4178049;
            }
            retour 135274559;
        }
        si k < 56 {
            si k < 55 {
                retour 68161567;
            }
            retour 135143487;
        }
        si k < 57 {
            retour 42076771;
        }
        retour 18613255;
    }
    si k < 87 {
        si k < 72 {
            si k < 65 {
                si k < 61 {
                    si k < 59 {
                        retour 145909985;
                    }
                    si k < 60 {
                        retour 137396096;
                    }
                    retour 33686018;
                }
                si k < 63 {
                    si k < 62 {
                        retour 267411584;
                    }
                    retour 4210948;
                }
                si k < 64 {
                    retour 135274560;
                }
                retour 8421504;
            }
            si k < 68 {
                si k < 66 {
                    retour 177547808;
                }
                si k < 67 {
                    retour 143729791;
                }
                retour 143729208;
            }
            si k < 70 {
                si k < 69 {
                    retour 152117816;
                }
                retour 177547832;
            }
            si k < 71 {
                retour 2260744;
            }
            retour 177547784;
        }
        si k < 79 {
            si k < 75 {
                si k < 73 {
                    retour 8455295;
                }
                si k < 74 {
                    retour 136274432;
                }
                retour 129048608;
            }
            si k < 77 {
                si k < 76 {
                    retour 143263871;
                }
                retour 136306816;
            }
            si k < 78 {
                retour 8782460;
            }
            retour 8455292;
        }
        si k < 83 {
            si k < 81 {
                si k < 80 {
                    retour 143729208;
                }
                retour 42273404;
            }
            si k < 82 {
                retour 50661896;
            }
            retour 8455292;
        }
        si k < 85 {
            si k < 84 {
                retour 177547848;
            }
            retour 135339908;
        }
        si k < 86 {
            retour 68165692;
        }
        retour 68161564;
    }
    si k < 101 {
        si k < 94 {
            si k < 90 {
                si k < 88 {
                    retour 135012412;
                }
                si k < 89 {
                    retour 84153412;
                }
                retour 169093132;
            }
            si k < 92 {
                si k < 91 {
                    retour 160772676;
                }
                retour 137200640;
            }
            si k < 93 {
                retour 2080768;
            }
            retour 17670272;
        }
        si k < 97 {
            si k < 95 {
                retour 33686024;
            }
            si k < 96 {
                retour 179677752;
            }
            retour 177580728;
        }
        si k < 99 {
            si k < 98 {
                retour 181758776;
            }
            retour 179645112;
        }
        si k < 100 {
            retour 177580704;
        }
        retour 181758752;
    }
    si k < 108 {
        si k < 104 {
            si k < 102 {
                retour 207130908;
            }
            si k < 103 {
                retour 68198588;
            }
            retour 72376636;
        }
        si k < 106 {
            si k < 105 {
                retour 147940152;
            }
            retour 140403968;
        }
        si k < 107 {
            retour 138355328;
        }
        retour 158508414;
    }
    si k < 112 {
        si k < 110 {
            si k < 109 {
                retour 156411390;
            }
            retour 42306296;
        }
        si k < 111 {
            retour 205017246;
        }
        retour 42076706;
    }
    si k < 114 {
        si k < 113 {
            retour 131072;
        }
        retour 42633736;
    }
    si k < 115 {
        retour 42633762;
    }
    retour 4276866;
}
fonction __glyphe_b(k) {
    si k < 58 {
        si k < 29 {
            si k < 14 {
                si k < 7 {
                    si k < 3 {
                        si k < 1 {
                            retour 0;
                        }
                        si k < 2 {
                            retour 0;
                        }
                        retour 0;
                    }
                    si k < 5 {
                        si k < 4 {
                            retour 20;
                        }
                        retour 18;
                    }
                    si k < 6 {
                        retour 98;
                    }
                    retour 80;
                }
                si k < 10 {
                    si k < 8 {
                        retour 0;
                    }
                    si k < 9 {
                        retour 0;
                    }
                    retour 0;
                }
                si k < 12 {
                    si k < 11 {
                        retour 20;
                    }
                    retour 8;
                }
                si k < 13 {
                    retour 0;
                }
                retour 8;
            }
            si k < 21 {
                si k < 17 {
                    si k < 15 {
                        retour 0;
                    }
                    si k < 16 {
                        retour 2;
                    }
                    retour 62;
                }
                si k < 19 {
                    si k < 18 {
                        retour 0;
                    }
                    retour 70;
                }
                si k < 20 {
                    retour 49;
                }
                retour 16;
            }
            si k < 25 {
                si k < 23 {
                    si k < 22 {
                        retour 57;
                    }
                    retour 48;
                }
                si k < 24 {
                    retour 3;
                }
                retour 54;
            }
            si k < 27 {
                si k < 26 {
                    retour 30;
                }
                retour 0;
            }
            si k < 28 {
                retour 0;
            }
            retour 0;
        }
        si k < 43 {
            si k < 36 {
                si k < 32 {
                    si k < 30 {
                        retour 20;
                    }
                    si k < 31 {
                        retour 8;
                    }
                    retour 6;
                }
                si k < 34 {
                    si k < 33 {
                        retour 62;
                    }
                    retour 126;
                }
                si k < 35 {
                    retour 54;
                }
                retour 34;
            }
            si k < 39 {
                si k < 37 {
                    retour 28;
                }
                si k < 38 {
                    retour 65;
                }
                retour 1;
            }
            si k < 41 {
                si k < 40 {
                    retour 122;
                }
                retour 127;
            }
            si k < 42 {
                retour 0;
            }
            retour 1;
        }
        si k < 50 {
            si k < 46 {
                si k < 44 {
                    retour 65;
                }
                si k < 45 {
                    retour 64;
                }
                retour 127;
            }
            si k < 48 {
                si k < 47 {
                    retour 127;
                }
                retour 62;
            }
            si k < 49 {
                retour 6;
            }
            retour 94;
        }
        si k < 54 {
            si k < 52 {
                si k < 51 {
                    retour 70;
                }
                retour 49;
            }
            si k < 53 {
                retour 1;
            }
            retour 63;
        }
        si k < 56 {
            si k < 55 {
                retour 31;
            }
            retour 63;
        }
        si k < 57 {
            retour 99;
        }
        retour 7;
    }
    si k < 87 {
        si k < 72 {
            si k < 65 {
                si k < 61 {
                    si k < 59 {
                        retour 67;
                    }
                    si k < 60 {
                        retour 0;
                    }
                    retour 32;
                }
                si k < 63 {
                    si k < 62 {
                        retour 0;
                    }
                    retour 4;
                }
                si k < 64 {
                    retour 64;
                }
                retour 0;
            }
            si k < 68 {
                si k < 66 {
                    retour 120;
                }
                si k < 67 {
                    retour 56;
                }
                retour 32;
            }
            si k < 70 {
                si k < 69 {
                    retour 127;
                }
                retour 24;
            }
            si k < 71 {
                retour 2;
            }
            retour 60;
        }
        si k < 79 {
            si k < 75 {
                si k < 73 {
                    retour 120;
                }
                si k < 74 {
                    retour 0;
                }
                retour 0;
            }
            si k < 77 {
                si k < 76 {
                    retour 0;
                }
                retour 0;
            }
            si k < 78 {
                retour 120;
            }
            retour 120;
        }
        si k < 83 {
            si k < 81 {
                si k < 80 {
                    retour 56;
                }
                retour 8;
            }
            si k < 82 {
                retour 124;
            }
            retour 8;
        }
        si k < 85 {
            si k < 84 {
                retour 32;
            }
            retour 32;
        }
        si k < 86 {
            retour 124;
        }
        retour 28;
    }
    si k < 101 {
        si k < 94 {
            si k < 90 {
                si k < 88 {
                    retour 60;
                }
                si k < 89 {
                    retour 68;
                }
                retour 60;
            }
            si k < 92 {
                si k < 91 {
                    retour 68;
                }
                retour 0;
            }
            si k < 93 {
                retour 0;
            }
            retour 0;
        }
        si k < 97 {
            si k < 95 {
                retour 8;
            }
            si k < 96 {
                retour 24;
            }
            retour 24;
        }
        si k < 99 {
            si k < 98 {
                retour 24;
            }
            retour 24;
        }
        si k < 100 {
            retour 120;
        }
        retour 120;
    }
    si k < 108 {
        si k < 104 {
            si k < 102 {
                retour 16;
            }
            si k < 103 {
                retour 124;
            }
            retour 124;
        }
        si k < 106 {
            si k < 105 {
                retour 56;
            }
            retour 0;
        }
        si k < 107 {
            retour 0;
        }
        retour 66;
    }
    si k < 112 {
        si k < 110 {
            si k < 109 {
                retour 66;
            }
            retour 120;
        }
        si k < 111 {
            retour 18;
        }
        retour 34;
    }
    si k < 114 {
        si k < 113 {
            retour 0;
        }
        retour 34;
    }
    si k < 115 {
        retour 8;
    }
    retour 0;
}
// la place du caractère c dans la police (le nombre de glyphes s'il n'y est pas) : de l'espace au tilde par le calcul,
// les lettres françaises et quelques signes à partir de 95
fonction __glyphe(c) {
    si c >= 32 && c <= 126 { retour c - 32; }
    si c == 233 { retour 95; }          // é
    si c == 232 { retour 96; }          // è
    si c == 234 { retour 97; }          // ê
    si c == 235 { retour 98; }          // ë
    si c == 224 { retour 99; }          // à
    si c == 226 { retour 100; }          // â
    si c == 231 { retour 101; }          // ç
    si c == 249 { retour 102; }          // ù
    si c == 251 { retour 103; }          // û
    si c == 244 { retour 104; }          // ô
    si c == 238 { retour 105; }          // î
    si c == 239 { retour 106; }          // ï
    si c == 201 { retour 107; }          // É
    si c == 200 { retour 108; }          // È
    si c == 192 { retour 109; }          // À
    si c == 199 { retour 110; }          // Ç
    si c == 215 { retour 111; }          // ×
    si c == 183 { retour 112; }          // ·
    si c == 171 { retour 113; }          // «
    si c == 187 { retour 114; }          // »
    si c == 176 { retour 115; }          // °
    retour 116;
}
// écrit le texte t dans l'image, le coin haut gauche en (x, y), chaque point agrandi e fois (e = 1 : 6 points par
// caractère, 9 par ligne) ; un retour à la ligne revient sous x ; rend la largeur de la ligne la plus longue
fonction texte_image_grand(x, y, t, c, e) {
    soit nj = 116;
    soit n = longueur(t);
    soit cx = x;
    soit large = 0;
    pour i dans 0..n {
        soit ch = car(t, i);
        si ch == 10 {
            si cx - x > large { large = cx - x; }
            cx = x;
            y = y + 9 * e;
        } sinon {
            soit k = __glyphe(ch);
            si k < nj {
                soit ga = __glyphe_a(k);
                soit gb = __glyphe_b(k);
                pour col dans 0..5 {
                    soit v = gb;
                    si col < 4 { v = (ga >> (7 * col)) & 127; }
                    pour lig dans 0..7 {
                        si ((v >> lig) & 1) == 1 {
                            si e == 1 {
                                pixel(cx + col, y + lig, c);
                            } sinon {
                                rectangle(cx + col * e, y + lig * e, e, e, c);
                            }
                        }
                    }
                }
            }
            cx = cx + 6 * e;
        }
    }
    si cx - x > large { large = cx - x; }
    retour large;
}
fonction texte_image(x, y, t, c) {
    retour texte_image_grand(x, y, t, c, 1);
}
// la largeur en points qu'occupera le texte t (sa ligne la plus longue), pour centrer ou aligner à droite
fonction largeur_texte(t, e) {
    soit n = longueur(t);
    soit l = 0;
    soit large = 0;
    pour i dans 0..n {
        si car(t, i) == 10 {
            si l > large { large = l; }
            l = 0;
        } sinon {
            l = l + 6 * e;
        }
    }
    si l > large { large = l; }
    retour large;
}
fonction __somme_f(t): flottant {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit s = 0.0;
    pour k dans 0..@3[p] {
        s = s + comme_flottant(@3[d + k]);
    }
    retour s;
}
fonction __somme_x(t): flottant_petuar {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit s = 0.0Q;
    pour k dans 0..@3[p] {
        s = s + comme_flottant_petuar(entier_petuar(@3[d + k]));
    }
    retour s;
}
fonction __cle_x(b: entier_128): entier_128 {
    si (b >> 126) & 3LL == 1LL {
        retour 0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFLL - b;
    }
    retour b;
}
fonction __trier_x(t) {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit n = @3[p];
    soit ecart = n / 2;
    tantque ecart > 0 {
        pour i dans ecart..n {
            soit x = entier_petuar(@3[d + i]);
            soit j = i;
            tantque j >= ecart && __qltu(__cle_x(x), __cle_x(entier_petuar(@3[d + j - ecart]))) {
                @3[d + j] = @3[d + j - ecart];
                j = j - ecart;
            }
            @3[d + j] = x;
        }
        ecart = ecart / 2;
    }
}
// la clé de tri d'un flottant quaternaire : les négatifs (état 1) à l'envers et sous les positifs (état 2)
fonction __cle_f(b) {
    si (b >> 62) == 1 {
        retour 9223372036854775807 - b;
    }
    retour b;
}
fonction __trier_f(t) {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit n = @3[p];
    soit ecart = n / 2;
    tantque ecart > 0 {
        pour i dans ecart..n {
            soit x = @3[d + i];
            soit j = i;
            tantque j >= ecart && __cle_f(@3[d + j - ecart]) > __cle_f(x) {
                @3[d + j] = @3[d + j - ecart];
                j = j - ecart;
            }
            @3[d + j] = x;
        }
        ecart = ecart / 2;
    }
}
fonction inverser(t) {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit a = 0;
    soit b = @3[p] - 1;
    tantque a .< b {
        soit x = @3[d + a];
        @3[d + a] = @3[d + b];
        @3[d + b] = x;
        a = a + 1;
        b = b - 1;
    }
}
fonction copie(t) {
    soit n = @3[t & 16777215];
    soit r = tableau(n);
    soit ds = @3[(t & 16777215) + 2];
    soit dr = @3[(r & 16777215) + 2];
    pour k dans 0..n {
        @3[dr + k] = @3[ds + k];
    }
    retour r;
}
fonction trier(t) {
    soit p = t & 16777215;
    soit d = @3[p + 2];
    soit n = @3[p];
    soit ecart = n / 2;
    tantque ecart > 0 {
        pour i dans ecart..n {
            soit x = @3[d + i];
            soit j = i;
            tantque j >= ecart && @3[d + j - ecart] .> x {
                @3[d + j] = @3[d + j - ecart];
                j = j - ecart;
            }
            @3[d + j] = x;
        }
        ecart = ecart / 2;
    }
}
// FNV-1a de 64 bits
fonction __hache(t) {
    soit h = 14695981039346656037;
    pour i dans 0..longueur(t) {
        h = ((h ^ car(t, i)) * 1099511628211) & 18446744073709551615;
    }
    retour h;
}
fonction __dico(ouvert) {
    soit h = __verifier(nouveau(6));
    soit p = h & 16777215;
    @3[p + 1] = 16;
    @3[p + 2] = __verifier(nouveau(16)) & 16777215;
    @3[p + 3] = __verifier(nouveau(16)) & 16777215;
    @3[p + 4] = __verifier(nouveau(16)) & 16777215;
    @3[p + 5] = ouvert;
    retour h;
}
fonction dico() {
    retour __dico(0);
}
fonction dico_ouvert() {
    retour __dico(1);
}
fonction __place(d, cle) {
    soit p = d & 16777215;
    soit cap = @3[p + 1];
    soit ks = @3[p + 2];
    soit i = __hache(cle) & (cap - 1);
    tantque @3[ks + i] != 0 && texte_egal(@3[ks + i], cle) == 0 {
        i = (i + 1) & (cap - 1);
    }
    retour i;
}
fonction __remettre(d, cle, v, q) {
    soit p = d & 16777215;
    soit i = __place(d, cle);
    si @3[@3[p + 2] + i] == 0 {
        @3[@3[p + 2] + i] = cle;
        @3[p] = @3[p] + 1;
    }
    @3[@3[p + 3] + i] = v;
    @3[@3[p + 4] + i] = q;
}
fonction __case(d, cle) {
    soit p = d & 16777215;
    si (@3[p] + 1) * 4 > @3[p + 1] * 3 {
        soit cap = @3[p + 1];
        soit ks = @3[p + 2];
        soit vs = @3[p + 3];
        soit qs = @3[p + 4];
        @3[p] = 0;
        @3[p + 1] = 2 * cap;
        @3[p + 2] = __verifier(nouveau(2 * cap)) & 16777215;
        @3[p + 3] = __verifier(nouveau(2 * cap)) & 16777215;
        @3[p + 4] = __verifier(nouveau(2 * cap)) & 16777215;
        pour k dans 0..cap {
            si @3[ks + k] != 0 {
                __remettre(d, @3[ks + k], @3[vs + k], @3[qs + k]);
            }
        }
        liberer(0xC000000000000000 + ks);
        liberer(0xC000000000000000 + vs);
        liberer(0xC000000000000000 + qs);
    }
    soit i = __place(d, cle);
    si @3[@3[p + 2] + i] == 0 {
        @3[@3[p + 2] + i] = cle;
        @3[p] = @3[p] + 1;
    }
    retour i;
}
fonction ranger(d, cle, v) {
    soit p = d & 16777215;
    soit i = __case(d, cle);
    @3[@3[p + 3] + i] = v;
    @3[@3[p + 4] + i] = 2;
}
fonction affirmer(d, cle, v) {
    soit p = d & 16777215;
    soit neuf = existe(d, cle) == 0;
    soit i = __case(d, cle);
    soit q = @3[@3[p + 4] + i];
    si neuf {
        q = 2;
    } sinon si q == 1 || (q == 2 && @3[@3[p + 3] + i] != v) {
        q = 3;
    }
    @3[@3[p + 3] + i] = v;
    @3[@3[p + 4] + i] = q;
}
fonction nier(d, cle) {
    soit p = d & 16777215;
    soit neuf = existe(d, cle) == 0;
    soit i = __case(d, cle);
    soit q = @3[@3[p + 4] + i];
    si neuf {
        q = 1;
    } sinon si q == 2 {
        q = 3;
    }
    @3[@3[p + 4] + i] = q;
}
fonction trouver(d, cle) {
    soit p = d & 16777215;
    soit i = __place(d, cle);
    retour @3[@3[p + 3] + i];
}
fonction existe(d, cle) {
    soit p = d & 16777215;
    retour @3[@3[p + 2] + __place(d, cle)] != 0;
}
fonction savoir(d, cle): logique {
    si d == 0 {
        retour inconnu;
    }
    soit p = d & 16777215;
    soit i = __place(d, cle);
    si @3[@3[p + 2] + i] == 0 {
        si @3[p + 5] == 1 {
            retour inconnu;
        }
        retour faux;
    }
    retour comme_logique(@3[@3[p + 4] + i]);
}
fonction nommer(l: logique, noms): texte {
    retour @3[@3[(noms & 16777215) + 2] + entier(l)];
}
fonction cles(d) {
    soit p = d & 16777215;
    soit r = tableau(0);
    soit ks = @3[p + 2];
    pour k dans 0..@3[p + 1] {
        si @3[ks + k] != 0 {
            __ajouter(r, @3[ks + k]);
        }
    }
    retour r;
}
fonction majuscules(t): texte {
    soit n = longueur(t);
    soit r = texte_neuf(n);
    pour i dans 0..n {
        soit c = car(t, i);
        si (c >= 97 && c <= 122) || (c >= 224 && c <= 254 && c != 247) {
            c = c - 32;
        }
        changer_car(r, i, c);
    }
    retour r;
}
fonction minuscules(t): texte {
    soit n = longueur(t);
    soit r = texte_neuf(n);
    pour i dans 0..n {
        soit c = car(t, i);
        si (c >= 65 && c <= 90) || (c >= 192 && c <= 222 && c != 215) {
            c = c + 32;
        }
        changer_car(r, i, c);
    }
    retour r;
}
fonction commence_par(t, debut) {
    soit n = longueur(debut);
    si n > longueur(t) {
        retour 0;
    }
    pour i dans 0..n {
        si car(t, i) != car(debut, i) {
            retour 0;
        }
    }
    retour 1;
}
fonction finit_par(t, fin) {
    soit n = longueur(fin);
    soit m = longueur(t);
    si n > m {
        retour 0;
    }
    pour i dans 0..n {
        si car(t, m - n + i) != car(fin, i) {
            retour 0;
        }
    }
    retour 1;
}
fonction car_texte(c): texte {
    soit t = texte_neuf(1);
    changer_car(t, 0, c);
    retour t;
}
fonction repeter(t, n): texte {
    soit m = longueur(t);
    soit r = texte_neuf(m * n);
    pour k dans 0..n {
        pour i dans 0..m {
            changer_car(r, k * m + i, car(t, i));
        }
    }
    retour r;
}
fonction nettoyer(t): texte {
    soit a = 0;
    soit b = longueur(t);
    tantque a < b && (car(t, a) == 32 || car(t, a) == 9 || car(t, a) == 10 || car(t, a) == 13) {
        a = a + 1;
    }
    tantque b > a && (car(t, b - 1) == 32 || car(t, b - 1) == 9 || car(t, b - 1) == 10 || car(t, b - 1) == 13) {
        b = b - 1;
    }
    retour sous_texte(t, a, b);
}
fonction decouper(t, sep) {
    soit r = tableau(0);
    soit n = longueur(t);
    soit m = longueur(sep);
    soit debut = 0;
    soit i = 0;
    tantque i + m <= n && m > 0 {
        soit egal = 1;
        pour k dans 0..m {
            si car(t, i + k) != car(sep, k) {
                egal = 0;
            }
        }
        si egal == 1 {
            __ajouter(r, sous_texte(t, debut, i));
            i = i + m;
            debut = i;
        } sinon {
            i = i + 1;
        }
    }
    __ajouter(r, sous_texte(t, debut, n));
    retour r;
}
// 0.859n : la bibliothèque de base (une fois pour tous les programmes ; un programme peut toujours écrire la sienne,
// du même nom) : un fichier lu en entier (le texte vide s'il n'est pas là ; les retours chariot retirés), un texte écrit
// dans un fichier (0, ou -1), des textes joints, un modèle rempli ({} : le texte suivant)
fonction lire_fichier(nom: texte): texte {
    soit canal = ouvrir_lecture(nom);
    si canal == (0 - 1) {
        retour texte_neuf(0);
    }
    soit cs = tableau(0);
    soit ch = lire_car(canal);
    tantque ch != (0 - 1) {
        si ch != 13 {
            __ajouter(cs, ch);
        }
        ch = lire_car(canal);
    }
    fermer(canal);
    soit r = texte_neuf(longueur(cs));
    pour i dans 0..longueur(cs) {
        changer_car(r, i, cs[i]);
    }
    retour r;
}
fonction ecrire_fichier(nom: texte, t: texte) {
    soit canal = ouvrir_ecriture(nom);
    si canal == (0 - 1) {
        retour 0 - 1;
    }
    pour i dans 0..longueur(t) {
        ecrire_car(canal, car(t, i));
    }
    retour fermer(canal);
}
fonction joindre(morceaux, sep: texte): texte {
    soit n = longueur(morceaux);
    soit m = longueur(sep);
    soit total = 0;
    pour i dans 0..n {
        total = total + longueur(morceaux[i]);
    }
    si n > 1 {
        total = total + m * (n - 1);
    }
    soit r = texte_neuf(total);
    soit p = 0;
    pour i dans 0..n {
        si i > 0 {
            pour k dans 0..m {
                changer_car(r, p, car(sep, k));
                p = p + 1;
            }
        }
        soit x = morceaux[i];
        pour k dans 0..longueur(x) {
            changer_car(r, p, car(x, k));
            p = p + 1;
        }
    }
    retour r;
}
fonction formater(modele: texte, valeurs): texte {
    soit morceaux = tableau(0);
    soit n = longueur(modele);
    soit debut = 0;
    soit v = 0;
    soit i = 0;
    tantque i < n {
        si i + 1 < n && car(modele, i) == 123 && car(modele, i + 1) == 125 && v < longueur(valeurs) {
            __ajouter(morceaux, sous_texte(modele, debut, i));
            __ajouter(morceaux, valeurs[v]);
            v = v + 1;
            i = i + 2;
            debut = i;
        } sinon {
            i = i + 1;
        }
    }
    __ajouter(morceaux, sous_texte(modele, debut, n));
    retour joindre(morceaux, texte_neuf(0));
}
fonction assembler(tab, sep): texte {
    soit p = tab & 16777215;
    soit d = @3[p + 2];
    soit n = @3[p];
    soit total = 0;
    pour k dans 0..n {
        total = total + longueur(@3[d + k]);
    }
    si n > 0 {
        total = total + (n - 1) * longueur(sep);
    }
    soit r = texte_neuf(total);
    soit j = 0;
    pour k dans 0..n {
        si k > 0 {
            pour i dans 0..longueur(sep) {
                changer_car(r, j, car(sep, i));
                j = j + 1;
            }
        }
        soit x = @3[d + k];
        pour i dans 0..longueur(x) {
            changer_car(r, j, car(x, i));
            j = j + 1;
        }
    }
    retour r;
}
fonction remplacer(t, ancien, neuf): texte {
    retour assembler(decouper(t, ancien), neuf);
}
fonction lire_ligne(): texte {
    soit t = __verifier(nouveau(257));
    soit c = lire_car(1);
    si c == (0 - 1) {
        retour __texte_fin(t);
    }
    tantque c != 10 && c != (0 - 1) {
        si c != 13 {
            si longueur(t) < 256 {
                __mettre(t, c);
            }
        }
        c = lire_car(1);
    }
    retour __texte_fin(t);
}
// 0.859n : les arguments du programme en texte (ce qui suit le programme sur la ligne de commande ; entrée() n'en lit
// que les nombres) : leur nombre, et l'argument i (le premier : 0) ; un argument qui n'existe pas : le texte vide
fonction nombre_arguments() {
    retour __service(37, 0);
}
// 0.859n : la date (le point 8) : maintenant() rend les secondes écoulées depuis le 1er janvier 1970 à minuit, en temps
// universel (UTC) ; les fonctions date_… les découpent (le calendrier grégorien) ; l'heure locale : ajouter le décalage
// soi-même (Paris : 3600 en hiver, 7200 en été)
fonction maintenant() {
    retour __service(18, 2);
}
fonction __date_civile(s) {
    // l'année * 10000 + le mois * 100 + le jour (l'algorithme « civil_from_days » de H. Hinnant)
    soit z = s / 86400 + 719468;
    soit ere = z / 146097;
    soit jde = z - ere * 146097;
    soit ade = (jde - jde / 1460 + jde / 36524 - jde / 146096) / 365;
    soit a = ade + ere * 400;
    soit jda = jde - (365 * ade + ade / 4 - ade / 100);
    soit mp = (5 * jda + 2) / 153;
    soit j = jda - (153 * mp + 2) / 5 + 1;
    soit m = mp + 3;
    si mp >= 10 {
        m = mp - 9;
    }
    si m <= 2 {
        a = a + 1;
    }
    retour a * 10000 + m * 100 + j;
}
fonction date_annee(s) {
    retour __date_civile(s) / 10000;
}
fonction date_mois(s) {
    retour (__date_civile(s) / 100) % 100;
}
fonction date_jour(s) {
    retour __date_civile(s) % 100;
}
fonction date_heure(s) {
    retour (s % 86400) / 3600;
}
fonction date_minute(s) {
    retour (s % 3600) / 60;
}
fonction date_seconde(s) {
    retour s % 60;
}
fonction date_jour_semaine(s) {
    // 1 lundi … 7 dimanche (le 1er janvier 1970 était un jeudi)
    retour (s / 86400 + 3) % 7 + 1;
}
fonction __date_chiffres(t, i, v, n) {
    pour k dans 0..n {
        changer_car(t, i + n - 1 - k, 48 + v % 10);
        v = v / 10;
    }
}
fonction date_texte(s): texte {
    // « AAAA-MM-JJ hh:mm:ss »
    soit c = __date_civile(s);
    soit t = texte_neuf(19);
    __date_chiffres(t, 0, c / 10000, 4);
    changer_car(t, 4, 45);
    __date_chiffres(t, 5, (c / 100) % 100, 2);
    changer_car(t, 7, 45);
    __date_chiffres(t, 8, c % 100, 2);
    changer_car(t, 10, 32);
    __date_chiffres(t, 11, (s % 86400) / 3600, 2);
    changer_car(t, 13, 58);
    __date_chiffres(t, 14, (s % 3600) / 60, 2);
    changer_car(t, 16, 58);
    __date_chiffres(t, 17, s % 60, 2);
    retour t;
}
// 0.859n : lancer(commande) : la commande lancée par le système (Linux, macOS : sh -c ; Windows : cmd /c), attendue ;
// rend son code de sortie (0 : réussi), ou -1 si elle n'a pas pu être lancée. Comme pour les fichiers : refusé (-1)
// sans dossier de travail
fonction lancer(commande: texte) {
    retour __service(40, commande);
}
// 0.859n : le réseau : connecter("hôte:port") ouvre une liaison TCP (-1 si impossible) ; elle se lit (lire_car,
// lire_ligne_de) et s'écrit (ecrire_car, ecrire_texte) comme un fichier, et se ferme avec fermer ; le code machine aussi
// (0.859o : Linux, un DNS à lui ; Windows, ws2_32)
// 0.859o : le système : 1 Linux (et les autres Unix), 2 Windows
fonction systeme() {
    retour __service(43, 0);
}
fonction connecter(adresse: texte) {
    retour __service(42, adresse);
}
// une ligne lue d'un canal (un fichier ou une liaison), sans sa fin ; le texte vide à la fin
fonction lire_ligne_de(canal): texte {
    soit t = __verifier(nouveau(4097));
    soit c = lire_car(canal);
    tantque c != 10 && c != (0 - 1) {
        si c != 13 && longueur(t) < 4096 {
            __mettre(t, c);
        }
        c = lire_car(canal);
    }
    retour __texte_fin(t);
}
fonction argument(i): texte {
    soit n = 0;
    tantque __service(38, (i << 32) | n) != (0 - 1) {
        n = n + 1;
    }
    soit t = texte_neuf(n);
    pour k dans 0..n {
        changer_car(t, k, __service(38, (i << 32) | k));
    }
    retour t;
}
fonction pgcd(a, b) {
    tantque b != 0 {
        soit r = a % b;
        a = b;
        b = r;
    }
    retour a;
}
fonction borne(x, a, b) {
    si x .< a {
        retour a;
    }
    si x .> b {
        retour b;
    }
    retour x;
}
// ---- le vocabulaire de 0.5zr : tableaux, hasard, textes, entiers (inclus seulement s'ils sont appelés)
fonction maximum(t) {
    si longueur(t) == 0 {
        retour 0;
    }
    soit m = t[0];
    pour x dans t {
        si x .> m {
            m = x;
        }
    }
    retour m;
}
fonction minimum(t) {
    si longueur(t) == 0 {
        retour 0;
    }
    soit m = t[0];
    pour x dans t {
        si x .< m {
            m = x;
        }
    }
    retour m;
}
fonction combien(t, v) {
    soit n = 0;
    pour x dans t {
        si x == v {
            n = n + 1;
        }
    }
    retour n;
}
fonction tranche(t, a, b) {
    soit r = tableau(0);
    soit fin = b;
    si fin > longueur(t) {
        fin = longueur(t);
    }
    soit i = a;
    tantque i < fin {
        ajouter(r, t[i]);
        i = i + 1;
    }
    retour r;
}
fonction sans_doublons(t) {
    soit r = tableau(0);
    pour x dans t {
        si contient(r, x) == 0 {
            ajouter(r, x);
        }
    }
    retour r;
}
fonction brasser(t) {
    // le mélange de Fisher et Yates : chaque ordre a la même chance
    soit i = longueur(t);
    tantque i > 1 {
        soit j = hasard(i);
        i = i - 1;
        soit x = t[i];
        t[i] = t[j];
        t[j] = x;
    }
}
fonction piocher(t) {
    retour t[hasard(longueur(t))];
}
fonction tirage(k, a, b) {
    // k nombres différents de a à b, rangés dans l'ordre (le loto : tirage(5, 1, 49))
    soit r = tableau(0);
    si k > b - a + 1 {
        retour r;
    }
    tantque longueur(r) < k {
        soit x = hasard_entre(a, b);
        si contient(r, x) == 0 {
            ajouter(r, x);
        }
    }
    trier(r);
    retour r;
}
fonction inverser_texte(t: texte): texte {
    soit n = longueur(t);
    soit r = texte_neuf(n);
    pour i dans 0..n {
        changer_car(r, i, car(t, n - 1 - i));
    }
    retour r;
}
fonction combien_texte(t: texte, motif: texte) {
    // les apparitions de motif dans t, sans chevauchement
    soit n = 0;
    soit m = longueur(motif);
    si m == 0 {
        retour 0;
    }
    soit i = 0;
    tantque i + m <= longueur(t) {
        soit k = 0;
        tantque k < m && car(t, i + k) == car(motif, k) {
            k = k + 1;
        }
        si k == m {
            n = n + 1;
            i = i + m;
        } sinon {
            i = i + 1;
        }
    }
    retour n;
}
fonction aligner_droite(t: texte, n): texte {
    si longueur(t) >= n {
        retour t;
    }
    retour __texte_plus(repeter(" ", n - longueur(t)), t);
}
fonction aligner_gauche(t: texte, n): texte {
    si longueur(t) >= n {
        retour t;
    }
    retour __texte_plus(t, repeter(" ", n - longueur(t)));
}
fonction centrer(t: texte, n): texte {
    si longueur(t) >= n {
        retour t;
    }
    soit avant = (n - longueur(t)) / 2;
    retour __texte_plus(__texte_plus(repeter(" ", avant), t), repeter(" ", n - longueur(t) - avant));
}
fonction est_chiffre(c) {
    si c >= 48 && c <= 57 {
        retour 1;
    }
    retour 0;
}
fonction est_lettre(c) {
    // les lettres latines, accents compris (À à ÿ, sauf × et ÷), œ, Œ
    si (c >= 65 && c <= 90) || (c >= 97 && c <= 122) || (c >= 192 && c <= 255 && c != 215 && c != 247) || c == 338 || c == 339 {
        retour 1;
    }
    retour 0;
}
fonction factorielle(n) {
    soit r = 1;
    pour i dans 2..n + 1 {
        r = r * i;
    }
    retour r;
}
fonction parmi(k, n) {
    // k parmi n : les façons de choisir k objets parmi n, sans ordre (le produit reste petit : divisé à chaque pas)
    si k > n {
        retour 0;
    }
    soit r = 1;
    pour i dans 0..k {
        r = r * (n - i) / (i + 1);
    }
    retour r;
}
fonction est_premier(n) {
    si n < 2 {
        retour 0;
    }
    soit d = 2;
    tantque d * d <= n {
        si n % d == 0 {
            retour 0;
        }
        d = d + 1;
    }
    retour 1;
}
fonction ppcm(a, b) {
    si a == 0 || b == 0 {
        retour 0;
    }
    retour a / pgcd(a, b) * b;
}
fonction puissance_entiere(a, b) {
    soit r = 1;
    soit x = a;
    soit reste = b;
    tantque reste > 0 {
        si reste % 2 == 1 {
            r = r * x;
        }
        x = x * x;
        reste = reste / 2;
    }
    retour r;
}
// --- les quatre valeurs aux bords du monde (0.6) : ce qui vient du dehors dit s'il est su.
// Rien n'a été dit : inconnu ; un oui : vrai ; un non : faux ; les deux à la fois : variable.
fonction de_preuves(des_oui, des_non): logique {
    // deux comptes de preuves (des oui, des non) : la valeur de Belnap qu'ils font
    soit v = 0;
    si des_oui > 0 {
        v = 2;
    }
    soit f = 0;
    si des_non > 0 {
        f = 1;
    }
    retour comme_logique(v + f);
}
fonction __empreinte(t: texte) {
    // l'empreinte d'un mot (les lettres en base 257) : le prélude ne garde aucun texte, qui irait dans chaque programme
    // 0.833 : à 64 bits (les empreintes écrites plus bas sont celles de 64 bits ; l'entier a 128 bits)
    soit x = 0;
    pour i dans 0..longueur(t) {
        x = (x * 257 + car(t, i)) & 18446744073709551615;
    }
    retour x;
}
fonction vers_logique(t: texte): logique {
    // une réponse écrite : oui, o, vrai, 1, yes, ok… ; non, n, faux, 0, no ; les deux, oui et non, variable,
    // contradiction, ça dépend ; le reste (rien, ou ce qui n'est pas compris) reste inconnu
    soit h = __empreinte(minuscules(nettoyer(t)));
    si h == 7361613 || h == 111 || h == 2010556594 || h == 118 || h == 49 || h == 8018001 || h == 121 || h == 28634 || h == 7287381715945034520 || h == 7287381715945068958 {
        retour vrai;
    }
    si h == 7294027 || h == 110 || h == 1737845428 || h == 102 || h == 48 || h == 28381 {
        retour faux;
    }
    si h == 8026756121079349018 || h == 16253884254863074737 || h == 32114819366597816 || h == 8766114366418826310 || h == 17238292545346179953 || h == 9708051852539499092 || h == 13062394351231877980 {
        retour variable;
    }
    retour inconnu;
}
fonction lire_logique(): logique {
    // une ligne du clavier, comprise comme une réponse ; la fin de l'entrée ou une ligne vide : inconnu
    retour vers_logique(lire_ligne());
}
fonction nombre_su(t: texte): logique {
    // vrai : le texte est un nombre entier (un signe, des chiffres) ; faux : il y a autre chose ; inconnu : il est vide
    soit m = nettoyer(t);
    soit n = longueur(m);
    si n == 0 {
        retour inconnu;
    }
    soit i = 0;
    si car(m, 0) == 45 || car(m, 0) == 43 {
        i = 1;
    }
    si i == n {
        retour faux;
    }
    tantque i < n {
        si car(m, i) < 48 || car(m, i) > 57 {
            retour faux;
        }
        i = i + 1;
    }
    retour vrai;
}
fonction fichier_present(nom: texte): logique {
    // vrai : le fichier se lit ; faux : il ne se lit pas (absent, ou pas de dossier pour le chercher)
    soit c = ouvrir_lecture(nom);
    si c == (0 - 1) {
        retour faux;
    }
    fermer(c);
    retour vrai;
}
fonction dossier_present(nom: texte): logique {
    // 0.62 : vrai : un dossier qui se lit ; faux : le nom existe, mais ce n'est pas un dossier ; inconnu : il est absent
    // (ou la machine n'a pas de dossier où chercher). Le nom part du dossier du programme ; vide : ce dossier lui-même
    soit c = __service(28, nom);
    si c == (0 - 1) {
        retour inconnu;
    }
    si c == (0 - 1) - 1 {
        retour faux;
    }
    fermer(c);
    retour vrai;
}
fonction lister_dossier(nom: texte) {
    // 0.62 : les noms d'un dossier, triés, un texte chacun (un sous-dossier finit par « / ») ; absent, ou pas un
    // dossier : un tableau vide (dossier_present dit lequel)
    soit r = tableau(0);
    soit c = __service(28, nom);
    si c == (0 - 1) || c == (0 - 1) - 1 {
        retour r;
    }
    soit x = lire_car(c);
    tantque x != (0 - 1) {
        soit t = __verifier(nouveau(257));
        tantque x != 10 && x != (0 - 1) {
            si longueur(t) < 256 {
                __mettre(t, x);
            }
            x = lire_car(c);
        }
        __ajouter(r, __texte_fin(t));
        si x == 10 {
            x = lire_car(c);
        }
    }
    fermer(c);
    retour r;
}
fonction temoins(t): logique {
    // un tableau de réponses (0 rien, 1 non, 2 oui, 3 les deux) rassemblées : la fusion de tous les témoignages
    soit des_oui = 0;
    soit des_non = 0;
    pour x dans t {
        si x == 2 || x == 3 {
            des_oui = des_oui + 1;
        }
        si x == 1 || x == 3 {
            des_non = des_non + 1;
        }
    }
    retour de_preuves(des_oui, des_non);
}
fonction instructions() {
    // le nombre d'instructions que la machine a jouées depuis le lancement (pour mesurer un morceau de programme :
    // la différence de deux lectures ; la même avec ou sans la traduction en x86-64)
    retour __service(25, 0);
}
// ---- le vocabulaire des nombres (0.6z) : un mot pour tous les types. Sans suffixe : l'entier (lu signé) ; le
// compilateur choisit __mot_x, _f, _s (les flottants de 128, 64 et 32 bits), _w, _i (les entiers de 128 et 32 bits)
// d'après le type des arguments. Une question rend un logique : un flottant inconnu ou variable le reste (le doute ne
// se comble pas) ; un entier, lui, est toujours su.
fonction est_positif(x): logique { retour logique(x .> 0); }
fonction est_negatif(x): logique { retour logique(x .< 0); }
fonction est_nul(x): logique { retour logique(x == 0); }
fonction est_entier(x): logique { retour vrai; }
fonction est_infini(x): logique { retour faux; }
fonction est_su(x): logique { retour vrai; }
fonction partie_entiere(x) { retour x; }
fonction partie_decimale(x) { retour 0; }
fonction entre(x, a, b): logique { retour logique(x .>= a && x .<= b); }
fonction ecart(a, b) { si a .> b { retour a - b; } retour b - a; }
fonction __arrondi2(x, n) { retour x; }
fonction __pq_su(v: flottant_petuar) { soit e = __pq_etat(bits(v)); retour e == 1 || e == 2; }
fonction __pq_doute(v: flottant_petuar): logique { si __pq_etat(bits(v)) == 3 { retour variable; } retour inconnu; }
fonction __signe_x(v: flottant_petuar): flottant_petuar {
    si !__pq_su(v) || v == 0.0Q { retour v; }
    si v < 0.0Q { retour 0.0Q - 1.0Q; }
    retour 1.0Q;
}
fonction __est_positif_x(v: flottant_petuar): logique {
    si !__pq_su(v) { retour __pq_doute(v); }
    retour logique(v > 0.0Q);
}
fonction __est_negatif_x(v: flottant_petuar): logique {
    si !__pq_su(v) { retour __pq_doute(v); }
    retour logique(v < 0.0Q);
}
fonction __est_nul_x(v: flottant_petuar): logique {
    si !__pq_su(v) { retour __pq_doute(v); }
    retour logique(v == 0.0Q);
}
fonction __est_infini_x(v: flottant_petuar): logique {
    si !__pq_su(v) { retour __pq_doute(v); }
    retour logique(__pq_ef(bits(v)) == 16383);
}
fonction __est_entier_x(v: flottant_petuar): logique {
    si !__pq_su(v) { retour __pq_doute(v); }
    si __pq_ef(bits(v)) == 16383 { retour faux; }
    retour logique(__partie_entiere_x(v) == v);
}
fonction __est_su_x(v: flottant_petuar): logique { retour logique(__pq_su(v)); }
fonction __partie_entiere_x(v: flottant_petuar): flottant_petuar {
    si v < 0.0Q { retour plafond_128(v); }
    retour plancher_128(v);
}
fonction __partie_decimale_x(v: flottant_petuar): flottant_petuar {
    si __pq_su(v) && __pq_ef(bits(v)) == 16383 { retour 0.0Q; }
    retour v - __partie_entiere_x(v);
}
fonction __entre_x(v: flottant_petuar, a: flottant_petuar, b: flottant_petuar): logique {
    si __pq_su(v) && __pq_su(a) && __pq_su(b) { retour logique(a <= v && v <= b); }
    si __pq_etat(bits(v)) == 3 || __pq_etat(bits(a)) == 3 || __pq_etat(bits(b)) == 3 { retour variable; }
    retour inconnu;
}
fonction __ecart_x(a: flottant_petuar, b: flottant_petuar): flottant_petuar { retour abs(a - b); }
fonction __borne_x(v: flottant_petuar, a: flottant_petuar, b: flottant_petuar): flottant_petuar {
    si v < a { retour a; }
    si v > b { retour b; }
    retour v;
}
// arrondi(x, n) : au plus proche, à n décimales (n négatif : aux dizaines, centaines…), le milieu loin de zéro
fonction __arrondi2_x(v: flottant_petuar, n): flottant_petuar {
    si !__pq_su(v) || __pq_ef(bits(v)) == 16383 { retour v; }
    soit q: flottant_petuar = 1.0Q;
    soit k = n;
    si n .< 0 { k = 0 - n; }
    pour i dans 0..k { q = q * 10.0Q; }
    soit m: flottant_petuar = abs(v);
    soit r: flottant_petuar = 0.0Q;
    si n .< 0 { r = __partie_entiere_x(m / q + 0.5Q) * q; } sinon { r = __partie_entiere_x(m * q + 0.5Q) / q; }
    si v < 0.0Q { retour 0.0Q - r; }
    retour r;
}
fonction __signe_f(v: flottant): flottant { retour flottant_64(__signe_x(flottant_petuar(v))); }
fonction __est_positif_f(v: flottant): logique { retour __est_positif_x(flottant_petuar(v)); }
fonction __est_negatif_f(v: flottant): logique { retour __est_negatif_x(flottant_petuar(v)); }
fonction __est_nul_f(v: flottant): logique { retour __est_nul_x(flottant_petuar(v)); }
fonction __est_infini_f(v: flottant): logique { retour __est_infini_x(flottant_petuar(v)); }
fonction __est_entier_f(v: flottant): logique { retour __est_entier_x(flottant_petuar(v)); }
fonction __est_su_f(v: flottant): logique { retour __est_su_x(flottant_petuar(v)); }
fonction __partie_entiere_f(v: flottant): flottant { retour flottant_64(__partie_entiere_x(flottant_petuar(v))); }
fonction __partie_decimale_f(v: flottant): flottant { retour flottant_64(__partie_decimale_x(flottant_petuar(v))); }
fonction __entre_f(v: flottant, a: flottant, b: flottant): logique { retour __entre_x(flottant_petuar(v), flottant_petuar(a), flottant_petuar(b)); }
fonction __ecart_f(a: flottant, b: flottant): flottant { retour flottant_64(__ecart_x(flottant_petuar(a), flottant_petuar(b))); }
fonction __borne_f(v: flottant, a: flottant, b: flottant): flottant { retour flottant_64(__borne_x(flottant_petuar(v), flottant_petuar(a), flottant_petuar(b))); }
fonction __arrondi2_f(v: flottant, n): flottant { retour flottant_64(__arrondi2_x(flottant_petuar(v), n)); }
fonction __signe_s(v: flottant_32): flottant_32 { retour flottant_32(__signe_x(flottant_petuar(v))); }
fonction __est_positif_s(v: flottant_32): logique { retour __est_positif_x(flottant_petuar(v)); }
fonction __est_negatif_s(v: flottant_32): logique { retour __est_negatif_x(flottant_petuar(v)); }
fonction __est_nul_s(v: flottant_32): logique { retour __est_nul_x(flottant_petuar(v)); }
fonction __est_infini_s(v: flottant_32): logique { retour __est_infini_x(flottant_petuar(v)); }
fonction __est_entier_s(v: flottant_32): logique { retour __est_entier_x(flottant_petuar(v)); }
fonction __est_su_s(v: flottant_32): logique { retour __est_su_x(flottant_petuar(v)); }
fonction __partie_entiere_s(v: flottant_32): flottant_32 { retour flottant_32(__partie_entiere_x(flottant_petuar(v))); }
fonction __partie_decimale_s(v: flottant_32): flottant_32 { retour flottant_32(__partie_decimale_x(flottant_petuar(v))); }
fonction __entre_s(v: flottant_32, a: flottant_32, b: flottant_32): logique { retour __entre_x(flottant_petuar(v), flottant_petuar(a), flottant_petuar(b)); }
fonction __ecart_s(a: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(__ecart_x(flottant_petuar(a), flottant_petuar(b))); }
fonction __borne_s(v: flottant_32, a: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(__borne_x(flottant_petuar(v), flottant_petuar(a), flottant_petuar(b))); }
fonction __arrondi2_s(v: flottant_32, n): flottant_32 { retour flottant_32(__arrondi2_x(flottant_petuar(v), n)); }
fonction __signe_w(x: entier_128): entier_128 { si x < 0LL { retour 0LL - 1LL; } si x > 0LL { retour 1LL; } retour 0LL; }
fonction __est_positif_w(x: entier_128): logique { retour logique(x > 0LL); }
fonction __est_negatif_w(x: entier_128): logique { retour logique(x < 0LL); }
fonction __est_nul_w(x: entier_128): logique { retour logique(x == 0LL); }
fonction __est_infini_w(x: entier_128): logique { retour faux; }
fonction __est_entier_w(x: entier_128): logique { retour vrai; }
fonction __est_su_w(x: entier_128): logique { retour vrai; }
fonction __partie_entiere_w(x: entier_128): entier_128 { retour x; }
fonction __partie_decimale_w(x: entier_128): entier_128 { retour 0LL; }
fonction __entre_w(x: entier_128, a: entier_128, b: entier_128): logique { retour logique(a <= x && x <= b); }
fonction __ecart_w(a: entier_128, b: entier_128): entier_128 { si a > b { retour a - b; } retour b - a; }
fonction __borne_w(x: entier_128, a: entier_128, b: entier_128): entier_128 { si x < a { retour a; } si x > b { retour b; } retour x; }
fonction __arrondi2_w(x: entier_128, n): entier_128 { retour x; }
fonction __signe_i(x: entier_32): entier_32 { si x .< 0S { retour 0S - 1S; } si x .> 0S { retour 1S; } retour 0S; }
fonction __est_positif_i(x: entier_32): logique { retour logique(x .> 0S); }
fonction __est_negatif_i(x: entier_32): logique { retour logique(x .< 0S); }
fonction __est_nul_i(x: entier_32): logique { retour logique(x == 0S); }
fonction __est_infini_i(x: entier_32): logique { retour faux; }
fonction __est_entier_i(x: entier_32): logique { retour vrai; }
fonction __est_su_i(x: entier_32): logique { retour vrai; }
fonction __partie_entiere_i(x: entier_32): entier_32 { retour x; }
fonction __partie_decimale_i(x: entier_32): entier_32 { retour 0S; }
fonction __entre_i(x: entier_32, a: entier_32, b: entier_32): logique { retour logique(x .>= a && x .<= b); }
fonction __ecart_i(a: entier_32, b: entier_32): entier_32 { si a .> b { retour a - b; } retour b - a; }
fonction __borne_i(x: entier_32, a: entier_32, b: entier_32): entier_32 { si x .< a { retour a; } si x .> b { retour b; } retour x; }
fonction __arrondi2_i(x: entier_32, n): entier_32 { retour x; }
// ---- 0.61 : le vocabulaire étendu (écrit par vtxc/vocabulaire.py : ne pas retoucher à la main)

fonction __vn_etat(v: flottant_petuar) { retour __pq_etat(bits(v)); }
fonction __vn_su(v: flottant_petuar) { retour __pq_su(v); }
fonction __vn_doute(v: flottant_petuar): logique { retour __pq_doute(v); }
fonction __vn_infini(v: flottant_petuar) { retour __pq_ef(bits(v)) == 16383; }
fonction __vn_inconnu(): flottant_petuar { retour comme_flottant_petuar(0LL); }
fonction __vn_variable(): flottant_petuar { retour variable_petuar(); }
fonction __vn_hasard(): flottant_petuar { retour flottant_petuar(hasard_flottant()); }
fonction __vt_lire(t, i): flottant_petuar { retour comme_flottant_petuar(entier_petuar(@3[@3[(t & 16777215) + 2] + i])); }
fonction __vt_ecrire(t, i, v: flottant_petuar) { @3[@3[(t & 16777215) + 2] + i] = bits(v); }
fonction __vn_reste(a: flottant_petuar, b: flottant_petuar): flottant_petuar {
    // le reste exact (0.61b) : la division longue des mantisses, quit par quit (sept à la fois), en entiers
    soit x: entier_128 = bits(a);
    soit y: entier_128 = bits(b);
    soit sa = __pq_etat(x);
    soit sb = __pq_etat(y);
    si sa == 3 || sb == 3 { retour variable_petuar(); }
    si sa == 0 || sb == 0 { retour comme_flottant_petuar(0LL); }
    soit un: entier_128 = 1LL;
    soit mq: entier_128 = (un << 112) - un;
    soit ma: entier_128 = x & mq;
    soit mb: entier_128 = y & mq;
    soit ea = __pq_ef(x);
    soit eb = __pq_ef(y);
    si ea == 16383 || (eb != 16383 && mb == 0LL) { retour variable_petuar(); }
    si eb == 16383 || ma == 0LL { retour a; }
    si ea == 0 { ea = 1; }
    si eb == 0 { eb = 1; }
    si ea < eb { retour a; }
    soit r: entier_128 = ma % mb;
    soit d = ea - eb;
    tantque d > 0 {
        soit k = d;
        si k > 7 { k = 7; }
        r = (r << (2 * k)) % mb;
        d = d - k;
    }
    soit s: entier_128 = entier_128(sa) << 126;
    si r == 0LL { retour comme_flottant_petuar(s); }
    soit e = eb;
    soit q55: entier_128 = un << 110;
    tantque r < q55 && e > 1 { r = r << 2; e = e - 1; }
    si r < q55 { e = 0; }
    retour comme_flottant_petuar(s | (entier_128(e) << 112) | r);
}
fonction __vn_bn128(w: entier_128) {
    soit r = __bn_neuf(bas(w));
    soit h = __bn_neuf(haut(w));
    __bn_decaler(h, 64);
    __bn_ajouter(r, h);
    retour r;
}
fonction __vn_vers128(a): entier_128 {
    soit lo = 0;
    soit hi = 0;
    pour i dans 0..longueur(a) {
        si i < 4 {
            lo = lo | (a[i] << (16 * i));
        } sinon {
            hi = hi | (a[i] << (16 * (i - 4)));
        }
    }
    retour entier_128_de(hi, lo);
}
fonction __multiplier_ajouter_x(a: flottant_petuar, b: flottant_petuar, c: flottant_petuar): flottant_petuar {
    // 0.65 : le flottant de 128 bits, exact puis arrondi une seule fois
    soit x: entier_128 = bits(a);
    soit y: entier_128 = bits(b);
    soit z: entier_128 = bits(c);
    soit un: entier_128 = 1LL;
    soit q: entier_128 = (un << 112) - un;
    soit ea = __pq_ef(x);
    soit eb = __pq_ef(y);
    soit ec = __pq_ef(z);
    soit sa = __pq_etat(x);
    soit sb = __pq_etat(y);
    soit sc = __pq_etat(z);
    si sa == 0 || sa == 3 || sb == 0 || sb == 3 || sc == 0 || sc == 3 || ea == 16383 || eb == 16383 || ec == 16383
            || (x & q) == 0LL || (y & q) == 0LL || (z & q) == 0LL {
        retour a * b + c;
    }
    si ea == 0 { ea = 1; }
    si eb == 0 { eb = 1; }
    si ec == 0 { ec = 1; }
    soit r = __vn_fma_coeur(sa, __vn_bn128(x & q), ea, sb, __vn_bn128(y & q), eb, sc, __vn_bn128(z & q), ec, 112, 8247, 16383);
    soit m: entier_128 = __vn_vers128(r[2]);
    retour comme_flottant_petuar((entier_128(r[0]) << 126) | (entier_128(r[1]) << 112) | m);
}

// -- famille « nombres » : un mot pour tous les types (le compilateur choisit la variante)
// carre : Arduino sq
fonction carre(x) { retour x * x; }
fonction __carre_x(v: flottant_petuar): flottant_petuar { retour v * v; }
fonction __carre_w(x: entier_128): entier_128 { retour x * x; }
fonction __carre_i(x: entier_32): entier_32 { retour x * x; }
// remapper : Arduino map, UE FMath::GetMappedRangeValueUnclamped, Blender « Map Range »
fonction remapper(x, a1, b1, a2, b2) {
    si b1 == a1 { retour a2; }
    retour (x - a1) * (b2 - a2) ./ (b1 - a1) + a2;
}
fonction __remapper_x(v: flottant_petuar, a1: flottant_petuar, b1: flottant_petuar, a2: flottant_petuar, b2: flottant_petuar): flottant_petuar {
    si b1 == a1 { retour a2; }
    retour a2 + (v - a1) * (b2 - a2) / (b1 - a1);
}
// est_fini : Rust is_finite
fonction est_fini(x): logique { retour vrai; }
fonction __est_fini_x(v: flottant_petuar): logique {
    si !__vn_su(v) { retour __vn_doute(v); }
    retour logique(!__vn_infini(v));
}
fonction __est_fini_w(x: entier_128): logique { retour vrai; }
fonction __est_fini_i(x: entier_32): logique { retour vrai; }
// reste : Rust % sur les flottants et les entiers signés, C fmod, UE FMath::Fmod ; exact, du signe du dividende ;
// reste(x, 0.0) : variable (un entier par zéro rend x, comme la machine)
fonction reste(a, b) { retour a .% b; }
fonction __reste_x(a: flottant_petuar, b: flottant_petuar): flottant_petuar { retour __vn_reste(a, b); }
fonction __reste_w(a: entier_128, b: entier_128): entier_128 { si b == 0LL { retour a; } retour a % b; }
fonction __reste_i(a: entier_32, b: entier_32): entier_32 { retour a .% b; }

// -- famille « flottants » (Rust f64, UE FMath, Blender) : le flottant principal, et ses variantes
// racine_cubique : Rust cbrt
fonction racine_cubique(x: flottant_petuar): flottant_petuar {
    si !__vn_su(x) || x == 0.0Q || __vn_infini(x) { retour x; }
    soit a: flottant_petuar = abs(x);
    soit y: flottant_petuar = exponentielle_128(logarithme_128(a) / 3.0Q);
    pour k dans 0..3 { y = y - (y * y * y - a) / (3.0Q * y * y); }
    si x < 0.0Q { retour 0.0Q - y; }
    retour y;
}
// hypotenuse : Rust hypot (sans débordement)
fonction hypotenuse(a: flottant_petuar, b: flottant_petuar): flottant_petuar {
    si !__vn_su(a) || !__vn_su(b) { retour a + b; }
    soit m: flottant_petuar = abs(a);
    soit n: flottant_petuar = abs(b);
    si n > m { m = abs(b); n = abs(a); }
    si m == 0.0Q || __vn_infini(m) { retour m; }
    soit r: flottant_petuar = n / m;
    retour m * racine(1.0Q + r * r);
}
// inverse : Rust recip
fonction inverse(x: flottant_petuar): flottant_petuar { retour 1.0Q / x; }
// vers_degres, vers_radians : Rust to_degrees, to_radians ; UE RadiansToDegrees
fonction vers_degres(x: flottant_petuar): flottant_petuar { retour x / (pi_128() / 180.0Q); }
fonction vers_radians(x: flottant_petuar): flottant_petuar { retour x * pi_128() / 180.0Q; }
// copier_signe : Rust copysign (un signe inconnu ou contradictoire le reste)
fonction copier_signe(x: flottant_petuar, s: flottant_petuar): flottant_petuar {
    si !__vn_su(s) {
        si __vn_etat(s) == 3 { retour __vn_variable(); }
        retour __vn_inconnu();
    }
    si !__vn_su(x) { retour x; }
    si __vn_etat(s) == 1 { retour 0.0Q - abs(x); }
    retour abs(x);
}
// multiplier_ajouter : Rust mul_add, C fma, UE FMath::FMA ; 0.65 : exact, un seul arrondi (au plus proche, pair au
// milieu, comme la machine), sur chaque flottant ; sur les entiers, a · b + c
fonction multiplier_ajouter(a, b, c) { retour a * b + c; }
fonction __multiplier_ajouter_w(a: entier_128, b: entier_128, c: entier_128): entier_128 { retour a * b + c; }
fonction __multiplier_ajouter_i(a: entier_32, b: entier_32, c: entier_32): entier_32 { retour a * b + c; }
// le produit exact de deux grands entiers (limbes de 16 bits, le plus bas d'abord)
fonction __bn_produit(a, b) {
    soit r = __bn_neuf(0);
    pour i dans 0..longueur(b) {
        si b[i] != 0 {
            soit t = __bn_copie(a);
            __bn_mul(t, b[i]);
            __bn_decaler(t, 16 * i);
            __bn_ajouter(r, t);
        }
    }
    retour r;
}
// la valeur d'un grand entier qui tient dans 64 bits
fonction __bn_valeur(a) {
    soit v = 0;
    soit i = longueur(a);
    tantque i > 0 {
        i = i - 1;
        v = (v << 16) | a[i];
    }
    retour v;
}
// le multiplier-ajouter exact, sur les mantisses (0.65) : a·b + c calculé sans arrondi, puis arrondi une seule fois au
// plus proche, pair au milieu (comme la machine) ; sa, sb, sc les états (1 négatif, 2 positif), ma, mb, mc les mantisses
// (des grands entiers), xa, xb, xc les exposants (max(E, 1)) ; p les bits de mantisse, biais, emax l'exposant de l'infini.
// Rend [l'état, l'exposant écrit, la mantisse (un grand entier)]
fonction __vn_fma_coeur(sa, ma, xa, sb, mb, xb, sc, mc, xc, p, biais, emax) {
    // le produit : mp × 4^(xp − 2·biais) ; c : mc × 4^(xc' − 2·biais), avec xc' = xc + biais
    soit mp = __bn_produit(ma, mb);
    soit xp = xa + xb;
    soit xq = xc + biais;
    soit sp = 2;
    si sa != sb {
        sp = 1;
    }
    soit lp = __bn_bits(mp);
    soit lc = __bn_bits(mc);
    // un terme bien plus petit que l'autre ne compte que par son signe : il devient une miette, sous le dernier bit de
    // l'autre (la même place pour l'arrondi, et une somme qui reste courte)
    si xp + (lp + 1) / 2 + 2 <= xq {
        mp = __bn_neuf(1);
        xp = xq - 3;
        lp = 1;
    } sinon si lp >= p + 2 && xq + (lc + 1) / 2 + 2 <= xp {
        mc = __bn_neuf(1);
        xq = xp - 3;
        lc = 1;
    }
    // aligner
    soit x0 = xp;
    si xq < x0 {
        x0 = xq;
    }
    si xp > x0 {
        __bn_decaler(mp, 2 * (xp - x0));
    }
    si xq > x0 {
        __bn_decaler(mc, 2 * (xq - x0));
    }
    soit s = sp;
    soit m = mp;
    si sp == sc {
        __bn_ajouter(m, mc);
    } sinon {
        soit kc = __bn_cmp(mp, mc);
        si kc == 0 {
            // une somme nulle exacte : +0
            retour [2, 0, __bn_neuf(0)];
        }
        si kc == 1 {
            __bn_sub(m, mc);
        } sinon {
            m = mc;
            __bn_sub(m, mp);
            s = sc;
        }
    }
    // arrondir m × 4^(x0 − 2·biais) à p bits : la mantisse m / 4^k, l'exposant écrit x0 + k − biais, au moins 1 (en
    // dessous, un sous-normal) ; k peut être négatif (un décalage à gauche, exact)
    soit l = __bn_bits(m);
    soit k = 0;
    si l > p {
        k = (l - p + 1) / 2;
    } sinon {
        k = 0 - (p - l) / 2;
    }
    soit kmin = 1 + biais - x0;
    si kmin .> k {
        k = kmin;
    }
    si k .> 0 {
        soit demi = __bn_bit(m, 2 * k - 1);
        soit sous = 1 - __bn_bas_nul(m, 2 * k - 1);
        __bn_droite(m, 2 * k);
        si demi == 1 && (sous == 1 || __bn_bit(m, 0) == 1) {
            __bn_ajouter(m, __bn_neuf(1));
        }
    } sinon si k .< 0 {
        __bn_decaler(m, 2 * (0 - k));
    }
    soit ef = x0 + k - biais;
    si __bn_bits(m) > p {
        __bn_droite(m, 2);
        ef = ef + 1;
    }
    si ef .>= emax {
        retour [s, emax, __bn_neuf(0)];
    }
    si __bn_bits(m) < p - 1 {
        ef = 0;
    }
    retour [s, ef, m];
}

fonction __multiplier_ajouter_f(a: flottant, b: flottant, c: flottant): flottant {
    // 0.65 : le flottant de 64 bits, exact puis arrondi une seule fois
    soit x = bits(a);
    soit y = bits(b);
    soit z = bits(c);
    soit q = 4503599627370495;
    soit ea = (x >> 52) & 1023;
    soit eb = (y >> 52) & 1023;
    soit ec = (z >> 52) & 1023;
    soit sa = x >> 62;
    soit sb = y >> 62;
    soit sc = z >> 62;
    si sa == 0 || sa == 3 || sb == 0 || sb == 3 || sc == 0 || sc == 3 || ea == 1023 || eb == 1023 || ec == 1023
            || (x & q) == 0 || (y & q) == 0 || (z & q) == 0 {
        retour a * b + c;
    }
    si ea == 0 { ea = 1; }
    si eb == 0 { eb = 1; }
    si ec == 0 { ec = 1; }
    soit r = __vn_fma_coeur(sa, __bn_neuf(x & q), ea, sb, __bn_neuf(y & q), eb, sc, __bn_neuf(z & q), ec, 52, 537, 1023);
    retour comme_flottant((r[0] << 62) | (r[1] << 52) | __bn_valeur(r[2]));
}
fonction __multiplier_ajouter_s(a: flottant_32, b: flottant_32, c: flottant_32): flottant_32 {
    // 0.65 : le flottant de 32 bits, exact puis arrondi une seule fois
    soit x = bits(a);
    soit y = bits(b);
    soit z = bits(c);
    soit q = 4194303;
    soit ea = (x >> 22) & 255;
    soit eb = (y >> 22) & 255;
    soit ec = (z >> 22) & 255;
    soit sa = (x >> 30) & 3;
    soit sb = (y >> 30) & 3;
    soit sc = (z >> 30) & 3;
    si sa == 0 || sa == 3 || sb == 0 || sb == 3 || sc == 0 || sc == 3 || ea == 255 || eb == 255 || ec == 255
            || (x & q) == 0 || (y & q) == 0 || (z & q) == 0 {
        retour a * b + c;
    }
    si ea == 0 { ea = 1; }
    si eb == 0 { eb = 1; }
    si ec == 0 { ec = 1; }
    soit r = __vn_fma_coeur(sa, __bn_neuf(x & q), ea, sb, __bn_neuf(y & q), eb, sc, __bn_neuf(z & q), ec, 22, 138, 255);
    retour comme_flottant_32((r[0] << 30) | (r[1] << 22) | __bn_valeur(r[2]));
}
fonction __vn_puissance_exacte(b: flottant_petuar, k): flottant_petuar {
    // b^k par carrés successifs (k signé) : exact tant que le résultat tient dans la mantisse
    soit p: flottant_petuar = 1.0Q;
    soit e = k;
    si k .< 0 { e = 0 - k; }
    soit c: flottant_petuar = b;
    tantque e != 0 {
        si (e & 1) == 1 { p = p * c; }
        c = c * c;
        e = e >> 1;
    }
    si k .< 0 { retour 1.0Q / p; }
    retour p;
}
fonction __vn_log_base(x: flottant_petuar, b: flottant_petuar): flottant_petuar {
    si !__vn_su(x) { retour x; }
    soit r: flottant_petuar = logarithme_128(x) / logarithme_128(b);
    si !__vn_su(r) || __vn_infini(r) { retour r; }
    // une puissance exacte de la base donne l'entier exact
    soit k: flottant_petuar = __arrondi2_x(r, 0);
    si abs(r - k) < 0.000001Q && abs(k) < 4000.0Q {
        soit ki = entier(k);
        si __vn_puissance_exacte(b, ki) == x { retour k; }
    }
    retour r;
}
// logarithme2, logarithme10, logarithme_base : Rust log2, log10, log(base)
fonction logarithme2(x: flottant_petuar): flottant_petuar { retour __vn_log_base(x, 2.0Q); }
fonction logarithme10(x: flottant_petuar): flottant_petuar { retour __vn_log_base(x, 10.0Q); }
fonction logarithme_base(x: flottant_petuar, b: flottant_petuar): flottant_petuar { retour __vn_log_base(x, b); }
// sinus_hyp, cosinus_hyp, tangente_hyp : Rust sinh, cosh, tanh (en série près de zéro : pas de perte de chiffres)
fonction sinus_hyp(x: flottant_petuar): flottant_petuar {
    si !__vn_su(x) || x == 0.0Q { retour x; }
    si abs(x) < 0.5Q {
        soit s: flottant_petuar = x;
        soit t: flottant_petuar = x;
        soit x2: flottant_petuar = x * x;
        pour k dans 1..30 {
            soit kk: flottant_petuar = flottant_petuar(2 * k);
            t = t * x2 / (kk * (kk + 1.0Q));
            s = s + t;
        }
        retour s;
    }
    soit e: flottant_petuar = exponentielle_128(x);
    retour (e - 1.0Q / e) / 2.0Q;
}
fonction cosinus_hyp(x: flottant_petuar): flottant_petuar {
    si !__vn_su(x) { retour x; }
    soit e: flottant_petuar = exponentielle_128(abs(x));
    retour (e + 1.0Q / e) / 2.0Q;
}
fonction tangente_hyp(x: flottant_petuar): flottant_petuar {
    si !__vn_su(x) || x == 0.0Q { retour x; }
    si x > 40.0Q { retour 1.0Q; }
    si x < 0.0Q - 40.0Q { retour 0.0Q - 1.0Q; }
    retour sinus_hyp(x) / cosinus_hyp(x);
}
// argsinus_hyp, argcosinus_hyp, argtangente_hyp : Rust asinh, acosh, atanh (hors du domaine : variable)
fonction argsinus_hyp(x: flottant_petuar): flottant_petuar {
    si !__vn_su(x) || x == 0.0Q || __vn_infini(x) { retour x; }
    soit a: flottant_petuar = abs(x);
    soit r: flottant_petuar = 0.0Q;
    si a < 0.5Q {
        soit t: flottant_petuar = a;
        soit x2: flottant_petuar = a * a;
        r = a;
        pour n dans 0..70 {
            soit u: flottant_petuar = flottant_petuar(2 * n + 1);
            t = t * x2 * u * u / ((u + 1.0Q) * (u + 2.0Q));
            si (n & 1) == 0 { r = r - t; } sinon { r = r + t; }
        }
    } sinon {
        r = logarithme_128(a + racine(a * a + 1.0Q));
    }
    si x < 0.0Q { retour 0.0Q - r; }
    retour r;
}
fonction argcosinus_hyp(x: flottant_petuar): flottant_petuar {
    si !__vn_su(x) { retour x; }
    si x < 1.0Q { retour __vn_variable(); }
    si __vn_infini(x) { retour x; }
    retour logarithme_128(x + racine(x * x - 1.0Q));
}
fonction argtangente_hyp(x: flottant_petuar): flottant_petuar {
    si !__vn_su(x) || x == 0.0Q { retour x; }
    soit a: flottant_petuar = abs(x);
    si a > 1.0Q { retour __vn_variable(); }
    si a == 1.0Q { retour x / 0.0Q; }
    soit r: flottant_petuar = 0.0Q;
    si a < 0.5Q {
        soit t: flottant_petuar = a;
        soit x2: flottant_petuar = a * a;
        r = a;
        pour n dans 1..90 {
            t = t * x2;
            r = r + t / flottant_petuar(2 * n + 1);
        }
    } sinon {
        r = logarithme_128((1.0Q + a) / (1.0Q - a)) / 2.0Q;
    }
    si x < 0.0Q { retour 0.0Q - r; }
    retour r;
}

// -- famille « interpolation » (UE FMath, Blender, Godot, Arduino)
// interpoler : UE Lerp, Blender mix, Rust f64::lerp (nightly)
fonction interpoler(a: flottant_petuar, b: flottant_petuar, t: flottant_petuar): flottant_petuar { retour a + (b - a) * t; }
// interpolation_inverse : UE GetRangePct, Godot inverse_lerp
fonction interpolation_inverse(a: flottant_petuar, b: flottant_petuar, v: flottant_petuar): flottant_petuar {
    si b == a { retour 0.0Q; }
    retour (v - a) / (b - a);
}
// remapper_borne : UE GetMappedRangeValueClamped, Blender « Map Range » (clamp)
fonction remapper_borne(v: flottant_petuar, a1: flottant_petuar, b1: flottant_petuar, a2: flottant_petuar, b2: flottant_petuar): flottant_petuar {
    si b1 == a1 { retour a2; }
    soit t: flottant_petuar = __borne_x((v - a1) / (b1 - a1), 0.0Q, 1.0Q);
    retour a2 + (b2 - a2) * t;
}
// pas_lisse, pas_plus_lisse : GLSL smoothstep, UE SmoothStep, Blender « Smooth Step », Perlin smootherstep
fonction pas_lisse(e0: flottant_petuar, e1: flottant_petuar, x: flottant_petuar): flottant_petuar {
    si e1 == e0 { si x < e0 { retour 0.0Q; } retour 1.0Q; }
    soit t: flottant_petuar = __borne_x((x - e0) / (e1 - e0), 0.0Q, 1.0Q);
    retour t * t * (3.0Q - 2.0Q * t);
}
fonction pas_plus_lisse(e0: flottant_petuar, e1: flottant_petuar, x: flottant_petuar): flottant_petuar {
    si e1 == e0 { si x < e0 { retour 0.0Q; } retour 1.0Q; }
    soit t: flottant_petuar = __borne_x((x - e0) / (e1 - e0), 0.0Q, 1.0Q);
    retour t * t * t * (t * (t * 6.0Q - 15.0Q) + 10.0Q);
}
// rapprocher : UE FInterpConstantTo, Godot move_toward (au plus « pas » à chaque appel)
fonction rapprocher(c: flottant_petuar, cible: flottant_petuar, pas: flottant_petuar): flottant_petuar {
    soit d: flottant_petuar = cible - c;
    si abs(d) <= pas { retour cible; }
    si d > 0.0Q { retour c + pas; }
    retour c - pas;
}
// amortir : UE FInterpTo (une part du chemin, selon le temps écoulé et la vitesse)
fonction amortir(c: flottant_petuar, cible: flottant_petuar, dt: flottant_petuar, vitesse: flottant_petuar): flottant_petuar {
    si vitesse <= 0.0Q { retour cible; }
    retour c + (cible - c) * __borne_x(dt * vitesse, 0.0Q, 1.0Q);
}
// presque_egal : UE IsNearlyEqual, Rust (a - b).abs() <= tol ; le doute reste
fonction presque_egal(a: flottant_petuar, b: flottant_petuar, tol: flottant_petuar): logique {
    si !__vn_su(a) || !__vn_su(b) || !__vn_su(tol) {
        si __vn_etat(a) == 3 || __vn_etat(b) == 3 || __vn_etat(tol) == 3 { retour variable; }
        retour inconnu;
    }
    retour logique(abs(a - b) <= tol);
}
// enrouler : UE FMath::Wrap, Blender « Wrap », Rust rem_euclid sur un intervalle [a, b)
fonction enrouler(x: flottant_petuar, a: flottant_petuar, b: flottant_petuar): flottant_petuar {
    soit l: flottant_petuar = b - a;
    si l <= 0.0Q { retour a; }
    retour x - l * plancher_128((x - a) / l);
}
// aller_retour : Blender pingpong
fonction aller_retour(x: flottant_petuar, l: flottant_petuar): flottant_petuar {
    si l <= 0.0Q { retour 0.0Q; }
    soit t: flottant_petuar = enrouler(x, 0.0Q, 2.0Q * l);
    si t > l { retour 2.0Q * l - t; }
    retour t;
}
// aimanter : UE GridSnap, Blender « Snap », Godot snapped (au multiple le plus proche)
fonction aimanter(x: flottant_petuar, pas: flottant_petuar): flottant_petuar {
    si pas == 0.0Q { retour x; }
    retour pas * plancher_128(x / pas + 0.5Q);
}
// entree_douce, sortie_douce, entree_sortie_douce : UE InterpEaseIn/Out (cubiques), easings.net
fonction entree_douce(t: flottant_petuar): flottant_petuar { retour t * t * t; }
fonction sortie_douce(t: flottant_petuar): flottant_petuar { soit u: flottant_petuar = 1.0Q - t; retour 1.0Q - u * u * u; }
fonction entree_sortie_douce(t: flottant_petuar): flottant_petuar {
    si t < 0.5Q { retour 4.0Q * t * t * t; }
    soit u: flottant_petuar = 2.0Q - 2.0Q * t;
    retour 1.0Q - u * u * u / 2.0Q;
}
// lire_flottant : Rust str::parse::<f64>, Arduino toFloat ; rien d'écrit : inconnu ; pas un nombre : variable
// (la virgule française est comprise ; plus de 34 chiffres : le dernier peut être arrondi deux fois)
fonction lire_flottant(t): flottant_petuar {
    soit n = longueur(t);
    soit i = 0;
    tantque i < n && (car(t, i) == 32 || car(t, i) == 9) { i = i + 1; }
    soit f = n;
    tantque f > i && (car(t, f - 1) == 32 || car(t, f - 1) == 9 || car(t, f - 1) == 10 || car(t, f - 1) == 13) { f = f - 1; }
    si i == f { retour __vn_inconnu(); }
    soit neg = 0;
    si car(t, i) == 45 { neg = 1; i = i + 1; } sinon si car(t, i) == 43 { i = i + 1; }
    soit m: flottant_petuar = 0.0Q;
    soit chiffres = 0;
    soit e10 = 0;
    tantque i < f && car(t, i) >= 48 && car(t, i) <= 57 {
        m = m * 10.0Q + flottant_petuar(car(t, i) - 48);
        chiffres = chiffres + 1;
        i = i + 1;
    }
    si i < f && (car(t, i) == 46 || car(t, i) == 44) {
        i = i + 1;
        tantque i < f && car(t, i) >= 48 && car(t, i) <= 57 {
            m = m * 10.0Q + flottant_petuar(car(t, i) - 48);
            chiffres = chiffres + 1;
            e10 = e10 - 1;
            i = i + 1;
        }
    }
    si chiffres == 0 { retour __vn_variable(); }
    si i < f && (car(t, i) == 101 || car(t, i) == 69) {
        i = i + 1;
        soit eneg = 0;
        si i < f && car(t, i) == 45 { eneg = 1; i = i + 1; } sinon si i < f && car(t, i) == 43 { i = i + 1; }
        soit ev = 0;
        soit ed = 0;
        tantque i < f && car(t, i) >= 48 && car(t, i) <= 57 {
            si ev < 100000 { ev = ev * 10 + car(t, i) - 48; }
            ed = ed + 1;
            i = i + 1;
        }
        si ed == 0 { retour __vn_variable(); }
        si eneg == 1 { e10 = e10 - ev; } sinon { e10 = e10 + ev; }
    }
    si i != f { retour __vn_variable(); }
    si e10 .< 0 { m = m / __vn_puissance_exacte(10.0Q, 0 - e10); } sinon { m = m * __vn_puissance_exacte(10.0Q, e10); }
    si neg == 1 { retour 0.0Q - m; }
    retour m;
}

// -- famille « entiers et bits » (Rust u64, Arduino) : l'entier de 64 bits
// compter_uns, compter_zeros, zeros_en_tete, zeros_en_queue : Rust count_ones, count_zeros, leading_zeros, trailing_zeros
fonction compter_uns(x) { retour nb_bits(x); }
// 0.833 : la largeur de l'entier (128 sur Lugus, 64 sur Dunon ou avec « dunon; ») : nb_bits(0 - 1)
fonction compter_zeros(x) { retour nb_bits(0 - 1) - nb_bits(x); }
fonction zeros_en_tete(x) {
    si x == 0 { retour nb_bits(0 - 1); }
    soit n = 0;
    soit v = x;
    soit haut = 1 << (nb_bits(0 - 1) - 1);
    tantque (v & haut) == 0 { n = n + 1; v = v << 1; }
    retour n;
}
fonction zeros_en_queue(x) {
    si x == 0 { retour nb_bits(0 - 1); }
    soit n = 0;
    soit v = x;
    tantque (v & 1) == 0 { n = n + 1; v = v >> 1; }
    retour n;
}
// tourner_gauche, tourner_droite, inverser_bits, echanger_octets : Rust rotate_left, rotate_right, reverse_bits, swap_bytes
fonction tourner_gauche(x, n) { soit l = nb_bits(0 - 1); soit k = n % l; si k == 0 { retour x; } retour (x << k) | (x >> (l - k)); }
fonction tourner_droite(x, n) { soit l = nb_bits(0 - 1); soit k = n % l; si k == 0 { retour x; } retour (x >> k) | (x << (l - k)); }
fonction inverser_bits(x) {
    soit r = 0;
    soit v = x;
    pour i dans 0..nb_bits(0 - 1) { r = (r << 1) | (v & 1); v = v >> 1; }
    retour r;
}
fonction echanger_octets(x) {
    soit r = 0;
    soit v = x;
    pour i dans 0..nb_bits(0 - 1) / 8 { r = (r << 8) | (v & 255); v = v >> 8; }
    retour r;
}
// est_puissance_de_deux, puissance_de_deux_suivante : Rust is_power_of_two, next_power_of_two (0 si elle dépasse 64 bits)
fonction est_puissance_de_deux(x): logique { retour logique(x != 0 && (x & (x - 1)) == 0); }
fonction puissance_de_deux_suivante(x) {
    si x <= 1 { retour 1; }
    soit p = 1;
    tantque p < x && p != 0 { p = p << 1; }
    retour p;
}
// log2_entier, log10_entier, racine_entiere : Rust ilog2, ilog10, isqrt (log de 0 : (0 - 1), comme « absent »)
fonction log2_entier(x) { si x == 0 { retour (0 - 1); } retour nb_bits(0 - 1) - 1 - zeros_en_tete(x); }
fonction log10_entier(x) {
    si x == 0 { retour (0 - 1); }
    soit n = 0;
    soit v = x;
    tantque v >= 10 { v = v / 10; n = n + 1; }
    retour n;
}
fonction racine_entiere(x) {
    // 0.839 : la plus haute puissance de 4 du mot (2^126 sur Lugus, 2^62 sur Dunon : juste au-delà de 2^64 aussi)
    soit r = 0;
    soit v = x;
    soit b = 1 << (nb_bits(0 - 1) - 2);
    tantque b > v { b = b >> 2; }
    tantque b != 0 {
        si v >= r + b { v = v - (r + b); r = (r >> 1) + b; } sinon { r = r >> 1; }
        b = b >> 2;
    }
    retour r;
}
// reste_euclidien, quotient_euclidien : Rust rem_euclid, div_euclid (signés) ; num-integer mod_floor
fonction reste_euclidien(a, b) {
    soit r = a .% b;
    si r .< 0 { si b .< 0 { r = r - b; } sinon { r = r + b; } }
    retour r;
}
fonction quotient_euclidien(a, b) {
    soit q = a ./ b;
    si (a .% b) .< 0 { si b .> 0 { q = q - 1; } sinon { q = q + 1; } }
    retour q;
}
// division_plafond, multiple_suivant, milieu : Rust div_ceil, next_multiple_of, midpoint
fonction division_plafond(a, b) { soit q = a / b; si a % b != 0 { q = q + 1; } retour q; }
fonction multiple_suivant(x, m) {
    si m == 0 { retour x; }
    soit r = x % m;
    si r == 0 { retour x; }
    retour x + (m - r);
}
fonction milieu(a, b) { retour (a & b) + ((a ^ b) >> 1); }
// est_pair, est_impair : num-integer is_even, is_odd
fonction est_pair(x): logique { retour logique((x & 1) == 0); }
fonction est_impair(x): logique { retour logique((x & 1) == 1); }
// addition_saturee, soustraction_saturee, multiplication_saturee, deborde_addition, deborde_multiplication : Rust
// saturating_add, saturating_sub, saturating_mul (bornés à 0 et au plus grand entier) ; overflowing_add, overflowing_mul (vrai si
// le calcul déborde)
fonction addition_saturee(a, b) { soit s = a + b; si s < a { retour 0 - 1; } retour s; }
fonction soustraction_saturee(a, b) { si b > a { retour 0; } retour a - b; }
fonction multiplication_saturee(a, b) {
    si a != 0 && b > (0 - 1) / a { retour 0 - 1; }
    retour a * b;
}
fonction deborde_addition(a, b): logique { retour logique(a + b < a); }
fonction deborde_multiplication(a, b): logique { retour logique(a != 0 && b > (0 - 1) / a); }
// lire_bit, poser_bit, effacer_bit, ecrire_bit, basculer_bit, masque_bit : Arduino bitRead, bitSet, bitClear, bitWrite, bit()
fonction lire_bit(x, n) { retour (x >> n) & 1; }
fonction poser_bit(x, n) { retour x | (1 << n); }
fonction effacer_bit(x, n) { retour x & ~(1 << n); }
fonction basculer_bit(x, n) { retour x ^ (1 << n); }
fonction ecrire_bit(x, n, b) { si b != 0 { retour x | (1 << n); } retour x & ~(1 << n); }
fonction masque_bit(n) { retour 1 << n; }
// octet_bas, octet_haut, octet, mot_de : Arduino lowByte, highByte, word(h, l) ; Rust to_le_bytes
fonction octet_bas(x) { retour x & 255; }
fonction octet_haut(x) { retour (x >> 8) & 255; }
fonction octet(x, k) { retour (x >> (8 * k)) & 255; }
fonction mot_de(h, l) { retour ((h & 255) << 8) | (l & 255); }

// -- famille « textes » (Rust str et char, Arduino String) ; les questions rendent 1 ou 0, comme commence_par
// est_vide : Rust is_empty, Arduino length() == 0 (un texte ou un tableau)
fonction est_vide(t) { si longueur(t) == 0 { retour 1; } retour 0; }
// contient_texte, position_derniere : Rust contains, rfind ; Arduino indexOf, lastIndexOf
fonction contient_texte(t, m) { si position(t, m) != (0 - 1) { retour 1; } retour 0; }
fonction position_derniere(t, m) {
    soit n = longueur(t);
    soit k = longueur(m);
    si k > n { retour (0 - 1); }
    soit i = n - k + 1;
    tantque i > 0 {
        i = i - 1;
        soit j = 0;
        tantque j < k && car(t, i + j) == car(m, j) { j = j + 1; }
        si j == k { retour i; }
    }
    retour (0 - 1);
}
fonction __est_blanc(c) { retour c == 32 || c == 9 || c == 10 || c == 13; }
// rogner_debut, rogner_fin : Rust trim_start, trim_end (nettoyer : trim)
fonction rogner_debut(t): texte {
    soit a = 0;
    soit n = longueur(t);
    tantque a < n && __est_blanc(car(t, a)) { a = a + 1; }
    retour sous_texte(t, a, n);
}
fonction rogner_fin(t): texte {
    soit b = longueur(t);
    tantque b > 0 && __est_blanc(car(t, b - 1)) { b = b - 1; }
    retour sous_texte(t, 0, b);
}
// sans_prefixe, sans_suffixe : Rust strip_prefix, strip_suffix (le texte tel quel s'il n'y est pas)
fonction sans_prefixe(t, p): texte {
    si commence_par(t, p) == 1 { retour sous_texte(t, longueur(p), longueur(t)); }
    retour sous_texte(t, 0, longueur(t));
}
fonction sans_suffixe(t, s): texte {
    si finit_par(t, s) == 1 { retour sous_texte(t, 0, longueur(t) - longueur(s)); }
    retour sous_texte(t, 0, longueur(t));
}
// remplacer_premier : Rust replacen(a, b, 1)
fonction remplacer_premier(t, a, b): texte {
    soit p = position(t, a);
    si p == (0 - 1) || longueur(a) == 0 { retour sous_texte(t, 0, longueur(t)); }
    retour __texte_plus(__texte_plus(sous_texte(t, 0, p), b), sous_texte(t, p + longueur(a), longueur(t)));
}
// lignes, mots, couper_en_deux : Rust lines, split_whitespace, split_once (des tableaux de textes)
fonction lignes(t) {
    soit r = tableau(0);
    soit n = longueur(t);
    soit d = 0;
    pour i dans 0..n {
        si car(t, i) == 10 {
            soit f = i;
            si f > d && car(t, f - 1) == 13 { f = f - 1; }
            __ajouter(r, sous_texte(t, d, f));
            d = i + 1;
        }
    }
    si d < n {
        soit g = n;
        si car(t, n - 1) == 13 { g = n - 1; }
        __ajouter(r, sous_texte(t, d, g));
    }
    retour r;
}
fonction mots(t) {
    soit r = tableau(0);
    soit n = longueur(t);
    soit d = 0;
    soit dedans = 0;
    pour i dans 0..n {
        si __est_blanc(car(t, i)) {
            si dedans == 1 { __ajouter(r, sous_texte(t, d, i)); dedans = 0; }
        } sinon si dedans == 0 {
            d = i;
            dedans = 1;
        }
    }
    si dedans == 1 { __ajouter(r, sous_texte(t, d, n)); }
    retour r;
}
fonction couper_en_deux(t, sep) {
    soit r = tableau(0);
    soit p = position(t, sep);
    si p == (0 - 1) { __ajouter(r, sous_texte(t, 0, longueur(t))); retour r; }
    __ajouter(r, sous_texte(t, 0, p));
    __ajouter(r, sous_texte(t, p + longueur(sep), longueur(t)));
    retour r;
}
// caracteres, texte_de_caracteres : Rust chars().collect(), String::from_iter
fonction caracteres(t) {
    soit r = tableau(0);
    pour i dans 0..longueur(t) { __ajouter(r, car(t, i)); }
    retour r;
}
fonction texte_de_caracteres(tc): texte {
    soit n = longueur(tc);
    soit r = texte_neuf(n);
    pour i dans 0..n { changer_car(r, i, tc[i]); }
    retour r;
}
fonction __minuscule_car(c) {
    si c >= 65 && c <= 90 { retour c + 32; }
    si c >= 192 && c <= 222 && c != 215 { retour c + 32; }
    retour c;
}
// egal_sans_casse, comparer_textes : Rust eq_ignore_ascii_case, Ord::cmp ; Arduino equalsIgnoreCase, compareTo
fonction egal_sans_casse(a, b) {
    soit n = longueur(a);
    si n != longueur(b) { retour 0; }
    pour i dans 0..n { si __minuscule_car(car(a, i)) != __minuscule_car(car(b, i)) { retour 0; } }
    retour 1;
}
fonction comparer_textes(a, b) {
    soit na = longueur(a);
    soit nb = longueur(b);
    soit n = na;
    si nb < n { n = nb; }
    pour i dans 0..n {
        soit x = car(a, i);
        soit y = car(b, i);
        si x < y { retour (0 - 1); }
        si x > y { retour 1; }
    }
    si na < nb { retour (0 - 1); }
    si na > nb { retour 1; }
    retour 0;
}
// est_espace, est_majuscule, est_minuscule, est_alphanumerique, est_ponctuation, est_hexadecimal, est_ascii, est_controle :
// Rust char::is_whitespace…, Arduino isSpace, isUpperCase, isLowerCase, isAlphaNumeric, isPunct, isHexadecimalDigit,
// isAscii, isControl
fonction est_espace(c) { si c == 32 || c == 9 || c == 10 || c == 13 || c == 11 || c == 12 || c == 160 { retour 1; } retour 0; }
fonction est_majuscule(c) { si (c >= 65 && c <= 90) || (c >= 192 && c <= 222 && c != 215) || c == 338 { retour 1; } retour 0; }
fonction est_minuscule(c) { si (c >= 97 && c <= 122) || (c >= 223 && c <= 255 && c != 247) || c == 339 { retour 1; } retour 0; }
fonction est_alphanumerique(c) { si est_lettre(c) == 1 || est_chiffre(c) == 1 { retour 1; } retour 0; }
fonction est_ponctuation(c) {
    si (c >= 33 && c <= 47) || (c >= 58 && c <= 64) || (c >= 91 && c <= 96) || (c >= 123 && c <= 126) || c == 171 || c == 187 { retour 1; }
    retour 0;
}
fonction est_hexadecimal(c) { si (c >= 48 && c <= 57) || (c >= 65 && c <= 70) || (c >= 97 && c <= 102) { retour 1; } retour 0; }
fonction est_ascii(c) { si c < 128 { retour 1; } retour 0; }
fonction est_controle(c) { si c < 32 || c == 127 { retour 1; } retour 0; }
// valeur_chiffre, chiffre_de : Rust char::to_digit, char::from_digit (absent : (0 - 1))
fonction valeur_chiffre(c, base) {
    soit v = 99;
    si c >= 48 && c <= 57 { v = c - 48; } sinon si c >= 97 && c <= 122 { v = c - 87; } sinon si c >= 65 && c <= 90 { v = c - 55; }
    si v >= base { retour (0 - 1); }
    retour v;
}
fonction chiffre_de(v, base) {
    si v >= base || v >= 36 { retour (0 - 1); }
    si v < 10 { retour 48 + v; }
    retour 87 + v;
}
// texte_base, lire_base : Rust format!("{:x}") et from_str_radix, Arduino String(n, HEX) (sans signe, base 2 à 36)
fonction texte_base(n, base): texte {
    si base < 2 || base > 36 { retour texte_neuf(0); }
    si n == 0 { retour car_texte(48); }
    soit tc = tableau(0);
    soit v = n;
    tantque v != 0 { __ajouter(tc, chiffre_de(v % base, base)); v = v / base; }
    inverser(tc);
    retour texte_de_caracteres(tc);
}
fonction lire_base(t, base) {
    soit r = 0;
    pour i dans 0..longueur(t) {
        soit v = valeur_chiffre(car(t, i), base);
        si v == (0 - 1) { retour r; }
        r = r * base + v;
    }
    retour r;
}
// completer_gauche, completer_droite : Rust format!("{:0>8}"), pad_start
fonction completer_gauche(t, n, c): texte {
    soit m = longueur(t);
    si m >= n { retour sous_texte(t, 0, m); }
    retour __texte_plus(repeter(car_texte(c), n - m), t);
}
fonction completer_droite(t, n, c): texte {
    soit m = longueur(t);
    si m >= n { retour sous_texte(t, 0, m); }
    retour __texte_plus(t, repeter(car_texte(c), n - m));
}

// -- famille « tableaux » (Rust slice et Vec, itertools) : des tableaux d'entiers
// premier, dernier : Rust first, last (0 pour un tableau vide)
fonction premier(t) { si longueur(t) == 0 { retour 0; } retour t[0]; }
fonction dernier(t) { soit n = longueur(t); si n == 0 { retour 0; } retour t[n - 1]; }
// echanger, remplir : Rust swap, fill
fonction echanger(t, i, j) { soit x = t[i]; t[i] = t[j]; t[j] = x; }
fonction remplir(t, v) { pour i dans 0..longueur(t) { t[i] = v; } }
// tourner_tableau, tourner_tableau_droite : Rust rotate_left, rotate_right
fonction tourner_tableau(t, k) {
    soit n = longueur(t);
    si n == 0 { retour; }
    soit d = k % n;
    si d == 0 { retour; }
    soit c = copie(t);
    pour i dans 0..n { t[i] = c[(i + d) % n]; }
}
fonction tourner_tableau_droite(t, k) {
    soit n = longueur(t);
    si n == 0 { retour; }
    tourner_tableau(t, n - k % n);
}
// est_trie, trier_decroissant : Rust is_sorted, sort_by(|a, b| b.cmp(a)) (signés)
fonction est_trie(t) { pour i dans 1..longueur(t) { si t[i] .< t[i - 1] { retour 0; } } retour 1; }
fonction trier_decroissant(t) { trier(t); inverser(t); }
// recherche_dichotomique : Rust binary_search (dans un tableau trié, signé ; absent : (0 - 1))
fonction recherche_dichotomique(t, v) {
    soit a = 0;
    soit b = longueur(t);
    tantque a < b {
        soit m = (a + b) / 2;
        si t[m] == v { retour m; }
        si t[m] .< v { a = m + 1; } sinon { b = m; }
    }
    retour (0 - 1);
}
// produit, moyenne, mediane : Rust iter().product(), statistiques (un tableau vide : la moyenne est inconnue)
fonction produit(t) { soit p = 1; pour x dans t { p = p * x; } retour p; }
fonction moyenne(t): flottant_petuar {
    soit n = longueur(t);
    si n == 0 { retour __vn_inconnu(); }
    soit s = 0;
    pour x dans t { s = s + x; }
    retour flottant_petuar_signe(s) / flottant_petuar(n);
}
fonction mediane(t): flottant_petuar {
    soit n = longueur(t);
    si n == 0 { retour __vn_inconnu(); }
    soit c = copie(t);
    trier(c);
    si n % 2 == 1 { retour flottant_petuar_signe(c[n / 2]); }
    retour (flottant_petuar_signe(c[n / 2 - 1]) + flottant_petuar_signe(c[n / 2])) / 2.0Q;
}
// cumul, differences : itertools scan (les sommes au fil), windows(2) (les écarts successifs)
fonction cumul(t) { soit r = tableau(0); soit s = 0; pour x dans t { s = s + x; ajouter(r, s); } retour r; }
fonction differences(t) { soit r = tableau(0); pour i dans 1..longueur(t) { ajouter(r, t[i] - t[i - 1]); } retour r; }
// fenetres, paquets : Rust windows(k), chunks(k) (des tableaux de tableaux)
fonction fenetres(t, k) {
    soit r = tableau(0);
    soit n = longueur(t);
    si k == 0 || k > n { retour r; }
    pour i dans 0..n - k + 1 { ajouter(r, tranche(t, i, i + k)); }
    retour r;
}
fonction paquets(t, k) {
    soit r = tableau(0);
    soit n = longueur(t);
    si k == 0 { retour r; }
    soit i = 0;
    tantque i < n {
        soit f = i + k;
        si f > n { f = n; }
        ajouter(r, tranche(t, i, f));
        i = f;
    }
    retour r;
}
// aplatir, concatener, prolonger : Rust concat (flatten), [a, b].concat(), extend
fonction aplatir(tt) { soit r = tableau(0); pour u dans tt { pour x dans u { ajouter(r, x); } } retour r; }
fonction concatener(a, b) { soit r = copie(a); pour x dans b { ajouter(r, x); } retour r; }
fonction prolonger(a, b) { soit c = copie(b); pour x dans c { ajouter(a, x); } }
// dedoublonner : Rust dedup (les répétitions qui se suivent ; sans_doublons : toutes)
fonction dedoublonner(t) {
    soit n = longueur(t);
    si n < 2 { retour; }
    soit w = 1;
    pour i dans 1..n { si t[i] != t[w - 1] { t[w] = t[i]; w = w + 1; } }
    tantque longueur(t) > w { retirer(t); }
}
// separer : Rust split_at (deux tableaux)
fonction separer(t, i) {
    soit r = tableau(0);
    soit n = longueur(t);
    soit k = i;
    si k > n { k = n; }
    ajouter(r, tranche(t, 0, k));
    ajouter(r, tranche(t, k, n));
    retour r;
}
// intervalle, intervalle_pas : Rust (a..b).collect(), step_by (signés)
fonction intervalle(a, b) { soit r = tableau(0); soit i = a; tantque i .< b { ajouter(r, i); i = i + 1; } retour r; }
fonction intervalle_pas(a, b, p) {
    soit r = tableau(0);
    si p == 0 { retour r; }
    soit i = a;
    si p .> 0 { tantque i .< b { ajouter(r, i); i = i + p; } } sinon { tantque i .> b { ajouter(r, i); i = i + p; } }
    retour r;
}
// zipper, entrelacer, produit_cartesien : Rust zip, itertools interleave, iproduct!
fonction zipper(a, b) {
    soit r = tableau(0);
    soit n = longueur(a);
    si longueur(b) < n { n = longueur(b); }
    pour i dans 0..n { soit p = tableau(0); ajouter(p, a[i]); ajouter(p, b[i]); ajouter(r, p); }
    retour r;
}
fonction entrelacer(a, b) {
    soit r = tableau(0);
    soit na = longueur(a);
    soit nb = longueur(b);
    soit n = na;
    si nb > n { n = nb; }
    pour i dans 0..n {
        si i < na { ajouter(r, a[i]); }
        si i < nb { ajouter(r, b[i]); }
    }
    retour r;
}
fonction produit_cartesien(a, b) {
    soit r = tableau(0);
    pour x dans a { pour y dans b { soit p = tableau(0); ajouter(p, x); ajouter(p, y); ajouter(r, p); } }
    retour r;
}
// position_max, position_min, chercher_dernier : itertools position_max, position_min ; Rust rposition
fonction position_max(t) {
    soit n = longueur(t);
    si n == 0 { retour (0 - 1); }
    soit k = 0;
    pour i dans 1..n { si t[i] .> t[k] { k = i; } }
    retour k;
}
fonction position_min(t) {
    soit n = longueur(t);
    si n == 0 { retour (0 - 1); }
    soit k = 0;
    pour i dans 1..n { si t[i] .< t[k] { k = i; } }
    retour k;
}
fonction chercher_dernier(t, v) {
    soit i = longueur(t);
    tantque i > 0 { i = i - 1; si t[i] == v { retour i; } }
    retour (0 - 1);
}
// tronquer_tableau, redimensionner, repeter_tableau : Rust truncate, resize, repeat
fonction tronquer_tableau(t, n) { tantque longueur(t) > n { retirer(t); } }
fonction redimensionner(t, n, v) {
    tantque longueur(t) > n { retirer(t); }
    tantque longueur(t) < n { ajouter(t, v); }
}
fonction repeter_tableau(t, k) { soit r = tableau(0); pour j dans 0..k { pour x dans t { ajouter(r, x); } } retour r; }
// combinaisons, permutations : itertools combinations(k), permutations (dans l'ordre ; prudence : n! tableaux)
fonction combinaisons(t, k) {
    soit r = tableau(0);
    soit n = longueur(t);
    si k > n { retour r; }
    soit idx = tableau(0);
    pour i dans 0..k { ajouter(idx, i); }
    soit fini = 0;
    tantque fini == 0 {
        soit c = tableau(0);
        pour j dans 0..k { ajouter(c, t[idx[j]]); }
        ajouter(r, c);
        soit p = k;
        soit trouve = 0;
        tantque p > 0 && trouve == 0 {
            p = p - 1;
            si idx[p] != p + n - k { trouve = 1; }
        }
        si trouve == 0 {
            fini = 1;
        } sinon {
            idx[p] = idx[p] + 1;
            pour q dans p + 1..k { idx[q] = idx[q - 1] + 1; }
        }
    }
    retour r;
}
fonction permutations(t) {
    soit r = tableau(0);
    soit n = longueur(t);
    soit idx = intervalle(0, n);
    soit encore = 1;
    tantque encore == 1 {
        soit c = tableau(0);
        pour j dans 0..n { ajouter(c, t[idx[j]]); }
        ajouter(r, c);
        si n < 2 {
            encore = 0;
        } sinon {
            soit i = n - 1;
            tantque i > 0 && idx[i - 1] >= idx[i] { i = i - 1; }
            si i == 0 {
                encore = 0;
            } sinon {
                soit j2 = n - 1;
                tantque idx[j2] <= idx[i - 1] { j2 = j2 - 1; }
                soit tmp = idx[i - 1];
                idx[i - 1] = idx[j2];
                idx[j2] = tmp;
                soit a2 = i;
                soit b2 = n - 1;
                tantque a2 < b2 {
                    soit t2 = idx[a2];
                    idx[a2] = idx[b2];
                    idx[b2] = t2;
                    a2 = a2 + 1;
                    b2 = b2 - 1;
                }
            }
        }
    }
    retour r;
}

// -- famille « hasard » (rand, Arduino random) : la même suite à chaque lancement, comme hasard()
// pile_ou_face, hasard_logique : rand gen_bool(0.5), une valeur de Belnap tirée
fonction pile_ou_face(): logique { si hasard(2) == 0 { retour faux; } retour vrai; }
fonction hasard_logique(): logique { retour comme_logique(hasard(4)); }
// hasard_chance : rand gen_bool(p) (1 avec la probabilité p)
fonction hasard_chance(p: flottant_petuar) { si __vn_hasard() < p { retour 1; } retour 0; }
// hasard_entre_flottant, hasard_normal : rand gen_range(a..b), rand_distr Normal (Box et Muller)
fonction hasard_entre_flottant(a: flottant_petuar, b: flottant_petuar): flottant_petuar { retour a + (b - a) * __vn_hasard(); }
fonction hasard_normal(m: flottant_petuar, e: flottant_petuar): flottant_petuar {
    soit u1: flottant_petuar = 1.0Q - __vn_hasard();
    soit u2: flottant_petuar = __vn_hasard();
    retour m + e * racine(0.0Q - 2.0Q * logarithme_128(u1)) * cosinus_128(2.0Q * pi_128() * u2);
}
// piocher_plusieurs, tirage_pondere : rand choose_multiple (sans remise), WeightedIndex
fonction piocher_plusieurs(t, k) { soit c = copie(t); brasser(c); tantque longueur(c) > k { retirer(c); } retour c; }
fonction tirage_pondere(poids) {
    soit total = 0;
    pour w dans poids { total = total + w; }
    si total == 0 { retour (0 - 1); }
    soit r = hasard(total);
    soit acc = 0;
    soit n = longueur(poids);
    pour i dans 0..n {
        acc = acc + poids[i];
        si r < acc { retour i; }
    }
    retour n - 1;
}

// -- famille « temps » (Arduino millis, delay) : horloge() est millis
// attendre : Arduino delay, std::thread::sleep (la machine compte ses millisecondes)
fonction attendre(ms) { soit t0 = horloge(); tantque horloge() - t0 < ms { } }

// -- famille « vecteurs, quaternions, matrices » (UE FVector, FQuat, FMatrix ; Blender mathutils ; glam)
// vecteur : FVector(x, y, z), mathutils.Vector ; un tableau de flottants (v[0], v[1], v[2] ; les autres mots prennent aussi
// 2 ou 4 cases ; un quaternion : w, x, y, z, comme Blender ; une matrice : 16 cases, ligne par ligne)
fonction vecteur(x: flottant_petuar, y: flottant_petuar, z: flottant_petuar): flottant[] {
    soit v = tableau(3);
    __vt_ecrire(v, 0, x);
    __vt_ecrire(v, 1, y);
    __vt_ecrire(v, 2, z);
    retour v;
}
// vecteur_somme, vecteur_difference, vecteur_echelle : +, -, * k
fonction vecteur_somme(a, b): flottant[] {
    soit n = longueur(a);
    soit r = tableau(n);
    pour i dans 0..n { __vt_ecrire(r, i, __vt_lire(a, i) + __vt_lire(b, i)); }
    retour r;
}
fonction vecteur_difference(a, b): flottant[] {
    soit n = longueur(a);
    soit r = tableau(n);
    pour i dans 0..n { __vt_ecrire(r, i, __vt_lire(a, i) - __vt_lire(b, i)); }
    retour r;
}
fonction vecteur_echelle(a, k: flottant_petuar): flottant[] {
    soit n = longueur(a);
    soit r = tableau(n);
    pour i dans 0..n { __vt_ecrire(r, i, __vt_lire(a, i) * k); }
    retour r;
}
// produit_scalaire, produit_vectoriel : FVector::DotProduct, CrossProduct ; mathutils dot, cross
fonction produit_scalaire(a, b): flottant_petuar {
    soit s: flottant_petuar = 0.0Q;
    pour i dans 0..longueur(a) { s = s + __vt_lire(a, i) * __vt_lire(b, i); }
    retour s;
}
fonction produit_vectoriel(a, b): flottant[] {
    soit r = tableau(3);
    __vt_ecrire(r, 0, __vt_lire(a, 1) * __vt_lire(b, 2) - __vt_lire(a, 2) * __vt_lire(b, 1));
    __vt_ecrire(r, 1, __vt_lire(a, 2) * __vt_lire(b, 0) - __vt_lire(a, 0) * __vt_lire(b, 2));
    __vt_ecrire(r, 2, __vt_lire(a, 0) * __vt_lire(b, 1) - __vt_lire(a, 1) * __vt_lire(b, 0));
    retour r;
}
// norme, norme_carree, normaliser, distance : Size, SizeSquared, GetSafeNormal, FVector::Dist ; length, normalized
fonction norme_carree(a): flottant_petuar { retour produit_scalaire(a, a); }
fonction norme(a): flottant_petuar { retour racine(produit_scalaire(a, a)); }
fonction normaliser(a): flottant[] {
    soit l: flottant_petuar = norme(a);
    si l == 0.0Q { retour vecteur_echelle(a, 1.0Q); }
    retour vecteur_echelle(a, 1.0Q / l);
}
fonction distance(a, b): flottant_petuar { retour norme(vecteur_difference(a, b)); }
// vecteur_interpoler : FMath::Lerp sur des vecteurs, mathutils lerp
fonction vecteur_interpoler(a, b, t: flottant_petuar): flottant[] {
    soit n = longueur(a);
    soit r = tableau(n);
    pour i dans 0..n { __vt_ecrire(r, i, __vt_lire(a, i) + (__vt_lire(b, i) - __vt_lire(a, i)) * t); }
    retour r;
}
// reflechir, projeter, angle_entre : FMath::GetReflectionVector, ProjectOnTo ; mathutils reflect, project, angle
fonction reflechir(v, nn): flottant[] {
    soit k: flottant_petuar = 2.0Q * produit_scalaire(v, nn);
    soit n = longueur(v);
    soit r = tableau(n);
    pour i dans 0..n { __vt_ecrire(r, i, __vt_lire(v, i) - k * __vt_lire(nn, i)); }
    retour r;
}
fonction projeter(v, sur): flottant[] {
    soit d2: flottant_petuar = produit_scalaire(sur, sur);
    si d2 == 0.0Q { retour vecteur_echelle(sur, 0.0Q); }
    retour vecteur_echelle(sur, produit_scalaire(v, sur) / d2);
}
fonction angle_entre(a, b): flottant_petuar {
    soit d: flottant_petuar = norme(a) * norme(b);
    si d == 0.0Q { retour __vn_inconnu(); }
    retour arccosinus_128(__borne_x(produit_scalaire(a, b) / d, 0.0Q - 1.0Q, 1.0Q));
}
// tourner_vecteur : FVector::RotateAngleAxis (Rodrigues ; l'angle en radians)
fonction tourner_vecteur(v, axe, angle: flottant_petuar): flottant[] {
    soit k = normaliser(axe);
    soit c: flottant_petuar = cosinus_128(angle);
    soit s: flottant_petuar = sinus_128(angle);
    soit kv = produit_vectoriel(k, v);
    soit kd: flottant_petuar = produit_scalaire(k, v);
    soit r = tableau(3);
    pour i dans 0..3 { __vt_ecrire(r, i, __vt_lire(v, i) * c + __vt_lire(kv, i) * s + __vt_lire(k, i) * kd * (1.0Q - c)); }
    retour r;
}
// quaternion, quaternion_axe_angle : mathutils.Quaternion((w, x, y, z)), FQuat(Axis, Angle)
fonction quaternion(w: flottant_petuar, x: flottant_petuar, y: flottant_petuar, z: flottant_petuar): flottant[] {
    soit q = tableau(4);
    __vt_ecrire(q, 0, w);
    __vt_ecrire(q, 1, x);
    __vt_ecrire(q, 2, y);
    __vt_ecrire(q, 3, z);
    retour q;
}
fonction quaternion_axe_angle(axe, angle: flottant_petuar): flottant[] {
    soit k = normaliser(axe);
    soit s: flottant_petuar = sinus_128(angle / 2.0Q);
    soit q = tableau(4);
    __vt_ecrire(q, 0, cosinus_128(angle / 2.0Q));
    pour i dans 0..3 { __vt_ecrire(q, i + 1, __vt_lire(k, i) * s); }
    retour q;
}
// quaternion_produit, quaternion_conjugue, quaternion_normer : q1 @ q2, conjugated, normalized
fonction quaternion_produit(a, b): flottant[] {
    soit aw: flottant_petuar = __vt_lire(a, 0);
    soit ax: flottant_petuar = __vt_lire(a, 1);
    soit ay: flottant_petuar = __vt_lire(a, 2);
    soit az: flottant_petuar = __vt_lire(a, 3);
    soit bw: flottant_petuar = __vt_lire(b, 0);
    soit bx: flottant_petuar = __vt_lire(b, 1);
    soit by: flottant_petuar = __vt_lire(b, 2);
    soit bz: flottant_petuar = __vt_lire(b, 3);
    soit q = tableau(4);
    __vt_ecrire(q, 0, aw * bw - ax * bx - ay * by - az * bz);
    __vt_ecrire(q, 1, aw * bx + ax * bw + ay * bz - az * by);
    __vt_ecrire(q, 2, aw * by - ax * bz + ay * bw + az * bx);
    __vt_ecrire(q, 3, aw * bz + ax * by - ay * bx + az * bw);
    retour q;
}
fonction quaternion_conjugue(a): flottant[] {
    soit q = tableau(4);
    __vt_ecrire(q, 0, __vt_lire(a, 0));
    pour i dans 1..4 { __vt_ecrire(q, i, 0.0Q - __vt_lire(a, i)); }
    retour q;
}
fonction quaternion_normer(a): flottant[] { retour normaliser(a); }
// quaternion_tourner : FQuat::RotateVector, q @ v
fonction quaternion_tourner(q, v): flottant[] {
    soit p = tableau(4);
    __vt_ecrire(p, 0, 0.0Q);
    pour i dans 0..3 { __vt_ecrire(p, i + 1, __vt_lire(v, i)); }
    soit m = quaternion_produit(quaternion_produit(q, p), quaternion_conjugue(q));
    soit r = tableau(3);
    pour j dans 0..3 { __vt_ecrire(r, j, __vt_lire(m, j + 1)); }
    retour r;
}
// quaternion_interpoler : FQuat::Slerp, mathutils slerp (par le plus court chemin)
fonction quaternion_interpoler(a, b, t: flottant_petuar): flottant[] {
    soit d: flottant_petuar = produit_scalaire(a, b);
    soit sg: flottant_petuar = 1.0Q;
    si d < 0.0Q { sg = 0.0Q - 1.0Q; d = 0.0Q - d; }
    soit s0: flottant_petuar = 1.0Q - t;
    soit s1: flottant_petuar = t;
    si d < 0.9995Q {
        soit th0: flottant_petuar = arccosinus_128(d);
        soit sn: flottant_petuar = sinus_128(th0);
        s0 = sinus_128((1.0Q - t) * th0) / sn;
        s1 = sinus_128(t * th0) / sn;
    }
    soit q = tableau(4);
    pour i dans 0..4 { __vt_ecrire(q, i, __vt_lire(a, i) * s0 + __vt_lire(b, i) * sg * s1); }
    si d < 0.9995Q { retour q; }
    retour normaliser(q);
}
// matrice_identite, matrice_produit, matrice_point, matrice_transposee : FMatrix, mathutils.Matrix (4 × 4)
fonction matrice_identite(): flottant[] {
    soit m = tableau(16);
    pour i dans 0..16 { __vt_ecrire(m, i, 0.0Q); }
    pour j dans 0..4 { __vt_ecrire(m, 5 * j, 1.0Q); }
    retour m;
}
fonction matrice_produit(a, b): flottant[] {
    soit m = tableau(16);
    pour i dans 0..4 {
        pour j dans 0..4 {
            soit s: flottant_petuar = 0.0Q;
            pour k dans 0..4 { s = s + __vt_lire(a, 4 * i + k) * __vt_lire(b, 4 * k + j); }
            __vt_ecrire(m, 4 * i + j, s);
        }
    }
    retour m;
}
fonction matrice_point(m, v): flottant[] {
    // un point (x, y, z, 1) transformé, puis divisé par w
    soit r = tableau(3);
    soit w: flottant_petuar = __vt_lire(m, 12) * __vt_lire(v, 0) + __vt_lire(m, 13) * __vt_lire(v, 1) + __vt_lire(m, 14) * __vt_lire(v, 2) + __vt_lire(m, 15);
    pour i dans 0..3 {
        soit s: flottant_petuar = __vt_lire(m, 4 * i) * __vt_lire(v, 0) + __vt_lire(m, 4 * i + 1) * __vt_lire(v, 1) + __vt_lire(m, 4 * i + 2) * __vt_lire(v, 2) + __vt_lire(m, 4 * i + 3);
        si w != 1.0Q && w != 0.0Q { s = s / w; }
        __vt_ecrire(r, i, s);
    }
    retour r;
}
fonction matrice_transposee(a): flottant[] {
    soit m = tableau(16);
    pour i dans 0..4 { pour j dans 0..4 { __vt_ecrire(m, 4 * i + j, __vt_lire(a, 4 * j + i)); } }
    retour m;
}
// matrice_translation, matrice_echelle, matrice_rotation : Matrix.Translation, Matrix.Scale, Matrix.Rotation(angle, 4, axe)
fonction matrice_translation(x: flottant_petuar, y: flottant_petuar, z: flottant_petuar): flottant[] {
    soit m = matrice_identite();
    __vt_ecrire(m, 3, x);
    __vt_ecrire(m, 7, y);
    __vt_ecrire(m, 11, z);
    retour m;
}
fonction matrice_echelle(x: flottant_petuar, y: flottant_petuar, z: flottant_petuar): flottant[] {
    soit m = matrice_identite();
    __vt_ecrire(m, 0, x);
    __vt_ecrire(m, 5, y);
    __vt_ecrire(m, 10, z);
    retour m;
}
fonction matrice_rotation(axe, angle: flottant_petuar): flottant[] {
    soit k = normaliser(axe);
    soit x: flottant_petuar = __vt_lire(k, 0);
    soit y: flottant_petuar = __vt_lire(k, 1);
    soit z: flottant_petuar = __vt_lire(k, 2);
    soit c: flottant_petuar = cosinus_128(angle);
    soit s: flottant_petuar = sinus_128(angle);
    soit u: flottant_petuar = 1.0Q - c;
    soit m = matrice_identite();
    __vt_ecrire(m, 0, c + x * x * u);
    __vt_ecrire(m, 1, x * y * u - z * s);
    __vt_ecrire(m, 2, x * z * u + y * s);
    __vt_ecrire(m, 4, y * x * u + z * s);
    __vt_ecrire(m, 5, c + y * y * u);
    __vt_ecrire(m, 6, y * z * u - x * s);
    __vt_ecrire(m, 8, z * x * u - y * s);
    __vt_ecrire(m, 9, z * y * u + x * s);
    __vt_ecrire(m, 10, c + z * z * u);
    retour m;
}

// -- famille « couleurs » (Blender, UE FLinearColor, FastLED CHSV)
// couleur_tsv : Blender « HSV to RGB », FastLED CHSV : teinte (degrés), saturation, valeur (de 0 à 1) vers (r, v, b) de 0 à 1
fonction couleur_tsv(h: flottant_petuar, s: flottant_petuar, v: flottant_petuar): flottant[] {
    soit r = tableau(3);
    soit hh: flottant_petuar = enrouler(h, 0.0Q, 360.0Q) / 60.0Q;
    soit i = entier(plancher_128(hh));
    soit f: flottant_petuar = hh - flottant_petuar(i);
    soit p: flottant_petuar = v * (1.0Q - s);
    soit q: flottant_petuar = v * (1.0Q - s * f);
    soit t: flottant_petuar = v * (1.0Q - s * (1.0Q - f));
    soit a: flottant_petuar = v;
    soit b: flottant_petuar = t;
    soit c: flottant_petuar = p;
    si i == 1 { a = q; b = v; c = p; }
    si i == 2 { a = p; b = v; c = t; }
    si i == 3 { a = p; b = q; c = v; }
    si i == 4 { a = t; b = p; c = v; }
    si i >= 5 { a = v; b = p; c = q; }
    __vt_ecrire(r, 0, a);
    __vt_ecrire(r, 1, b);
    __vt_ecrire(r, 2, c);
    retour r;
}
// tsv_vers_rgb : la même, en couleur de la machine (comme rgb(r, g, b), chaque voie de 0 à 255)
fonction tsv_vers_rgb(h: flottant_petuar, s: flottant_petuar, v: flottant_petuar) {
    soit c = couleur_tsv(h, s, v);
    retour rgb(entier(__vt_lire(c, 0) * 255.0Q + 0.5Q), entier(__vt_lire(c, 1) * 255.0Q + 0.5Q), entier(__vt_lire(c, 2) * 255.0Q + 0.5Q));
}
// srgb_vers_lineaire, lineaire_vers_srgb : FLinearColor::FromSRGBColor, Blender (la courbe sRGB de l'IEC 61966-2-1)
fonction srgb_vers_lineaire(c: flottant_petuar): flottant_petuar {
    si c <= 0.04045Q { retour c / 12.92Q; }
    retour puissance_128((c + 0.055Q) / 1.055Q, 2.4Q);
}
fonction lineaire_vers_srgb(c: flottant_petuar): flottant_petuar {
    si c <= 0.0031308Q { retour c * 12.92Q; }
    retour 1.055Q * puissance_128(c, 1.0Q / 2.4Q) - 0.055Q;
}
// luminance : Rec. 709 (Blender, UE GetLuminance)
fonction luminance(r: flottant_petuar, g: flottant_petuar, b: flottant_petuar): flottant_petuar { retour 0.2126Q * r + 0.7152Q * g + 0.0722Q * b; }

// -- famille « cube » : les places du cube chromatique (#RRGGBB)
// adresse_point, coord_x, coord_y, coord_z : la place d'un point et ses trois coordonnées (RR, GG, BB)
fonction adresse_point(x, y, z) { retour ((x & 255) << 16) | ((y & 255) << 8) | (z & 255); }
fonction coord_x(a) { retour (a >> 16) & 255; }
fonction coord_y(a) { retour (a >> 8) & 255; }
fonction coord_z(a) { retour a & 255; }
// voisin : le point d'à côté sur un axe (0 : x, 1 : y, 2 : z), dans un sens (1 ou (0 - 1)), le cube refermé
fonction voisin(a, axe, sens) {
    soit d = 1;
    si sens .< 0 || sens == (0 - 1) { d = 255; }
    si axe == 0 { retour adresse_point(coord_x(a) + d, coord_y(a), coord_z(a)); }
    si axe == 1 { retour adresse_point(coord_x(a), coord_y(a) + d, coord_z(a)); }
    retour adresse_point(coord_x(a), coord_y(a), coord_z(a) + d);
}
// morton, demorton_x, demorton_y, demorton_z : les bits des trois coordonnées entrelacés (deux points proches, deux
// places proches)
fonction morton(x, y, z) {
    soit r = 0;
    pour i dans 0..8 {
        r = r | (((x >> i) & 1) << (3 * i + 2)) | (((y >> i) & 1) << (3 * i + 1)) | (((z >> i) & 1) << (3 * i));
    }
    retour r;
}
fonction __demorton(m, k) {
    soit r = 0;
    pour i dans 0..8 { r = r | (((m >> (3 * i + k)) & 1) << i); }
    retour r;
}
fonction demorton_x(m) { retour __demorton(m, 2); }
fonction demorton_y(m) { retour __demorton(m, 1); }
fonction demorton_z(m) { retour __demorton(m, 0); }
// distance_cube : la distance de Manhattan entre deux places (les pas d'un point à son voisin)
fonction distance_cube(a, b) {
    retour ecart(coord_x(a), coord_x(b)) + ecart(coord_y(a), coord_y(b)) + ecart(coord_z(a), coord_z(b));
}

// -- famille « codes » : l'ADN d'un entier (A C G T : 0 1 2 3, la première au poids fort) ; 0.833 : 64 bases sur Lugus,
// 32 sur Dunon ou en « dunon; » (nb_bits(0 - 1) / 2)
// complement_adn, inverser_bases, anti_sens : A↔T, C↔G (3 − q) ; les bases lues à l'envers ; le brin d'en face
fonction complement_adn(x) { retour ~x; }
fonction inverser_bases(x) {
    soit r = 0;
    soit v = x;
    pour i dans 0..nb_bits(0 - 1) / 2 { r = (r << 2) | (v & 3); v = v >> 2; }
    retour r;
}
fonction anti_sens(x) { retour inverser_bases(~x); }
// compter_base, teneur_gc, ecart_bases : combien de fois une base, les G et les C, les bases qui diffèrent
fonction compter_base(x, b) { retour nb_bits(qegal(x, (b & 3) * ((0 - 1) / 3))); }
fonction teneur_gc(x) { retour compter_base(x, 1) + compter_base(x, 2); }
fonction ecart_bases(a, b) { retour nb_bits(0 - 1) / 2 - nb_bits(qegal(a, b)); }

// -- famille « tableaux, avec une fonction » (Rust Iterator ; Lugus, et Dunon depuis la 0.65)
// transformer, filtrer, plier, tous, au_moins_un, aucun, trouver_si, rang_si, compter_si, pour_chacun, garder_si, trier_par :
// Rust map, filter, fold, all, any, !any, find, position, filter().count(), for_each, retain, sort_by_key (la fonction
// rend 1 ou 0 pour une question ; ces mots rendent 1 ou 0, ou (0 - 1) pour « absent »)
fonction transformer(t, __fv) { soit r = tableau(0); pour x dans t { ajouter(r, __fv(x)); } retour r; }
fonction filtrer(t, __fv) { soit r = tableau(0); pour x dans t { si __fv(x) != 0 { ajouter(r, x); } } retour r; }
fonction plier(t, __fv, depart) { soit acc = depart; pour x dans t { acc = __fv(acc, x); } retour acc; }
fonction tous(t, __fv) { pour x dans t { si __fv(x) == 0 { retour 0; } } retour 1; }
fonction au_moins_un(t, __fv) { pour x dans t { si __fv(x) != 0 { retour 1; } } retour 0; }
fonction aucun(t, __fv) { pour x dans t { si __fv(x) != 0 { retour 0; } } retour 1; }
fonction trouver_si(t, __fv) { pour x dans t { si __fv(x) != 0 { retour x; } } retour 0; }
fonction rang_si(t, __fv) {
    soit n = longueur(t);
    pour i dans 0..n { si __fv(t[i]) != 0 { retour i; } }
    retour (0 - 1);
}
fonction compter_si(t, __fv) { soit k = 0; pour x dans t { si __fv(x) != 0 { k = k + 1; } } retour k; }
fonction pour_chacun(t, __fv) { pour x dans t { __fv(x); } }
fonction garder_si(t, __fv) {
    soit w = 0;
    soit n = longueur(t);
    pour i dans 0..n { si __fv(t[i]) != 0 { t[w] = t[i]; w = w + 1; } }
    tantque longueur(t) > w { retirer(t); }
}
fonction trier_par(t, __fv) {
    soit n = longueur(t);
    pour i dans 1..n {
        soit x = t[i];
        soit kx = __fv(x);
        soit j = i;
        tantque j > 0 && __fv(t[j - 1]) .> kx { t[j] = t[j - 1]; j = j - 1; }
        t[j] = x;
    }
}
// les variantes pour le flottant de 64 et de 32 bits
fonction __carre_f(v: flottant): flottant { retour flottant_64(__carre_x(flottant_petuar(v))); }
fonction __carre_s(v: flottant_32): flottant_32 { retour flottant_32(__carre_x(flottant_petuar(v))); }
fonction __remapper_f(v: flottant, a1: flottant, b1: flottant, a2: flottant, b2: flottant): flottant { retour flottant_64(__remapper_x(flottant_petuar(v), flottant_petuar(a1), flottant_petuar(b1), flottant_petuar(a2), flottant_petuar(b2))); }
fonction __remapper_s(v: flottant_32, a1: flottant_32, b1: flottant_32, a2: flottant_32, b2: flottant_32): flottant_32 { retour flottant_32(__remapper_x(flottant_petuar(v), flottant_petuar(a1), flottant_petuar(b1), flottant_petuar(a2), flottant_petuar(b2))); }
fonction __est_fini_f(v: flottant): logique { retour __est_fini_x(flottant_petuar(v)); }
fonction __est_fini_s(v: flottant_32): logique { retour __est_fini_x(flottant_petuar(v)); }
fonction __reste_f(a: flottant, b: flottant): flottant { retour flottant_64(__reste_x(flottant_petuar(a), flottant_petuar(b))); }
fonction __reste_s(a: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(__reste_x(flottant_petuar(a), flottant_petuar(b))); }
fonction __racine_cubique_f(x: flottant): flottant { retour flottant_64(racine_cubique(flottant_petuar(x))); }
fonction __racine_cubique_s(x: flottant_32): flottant_32 { retour flottant_32(racine_cubique(flottant_petuar(x))); }
fonction __hypotenuse_f(a: flottant, b: flottant): flottant { retour flottant_64(hypotenuse(flottant_petuar(a), flottant_petuar(b))); }
fonction __hypotenuse_s(a: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(hypotenuse(flottant_petuar(a), flottant_petuar(b))); }
fonction __inverse_f(x: flottant): flottant { retour flottant_64(inverse(flottant_petuar(x))); }
fonction __inverse_s(x: flottant_32): flottant_32 { retour flottant_32(inverse(flottant_petuar(x))); }
fonction __vers_degres_f(x: flottant): flottant { retour flottant_64(vers_degres(flottant_petuar(x))); }
fonction __vers_degres_s(x: flottant_32): flottant_32 { retour flottant_32(vers_degres(flottant_petuar(x))); }
fonction __vers_radians_f(x: flottant): flottant { retour flottant_64(vers_radians(flottant_petuar(x))); }
fonction __vers_radians_s(x: flottant_32): flottant_32 { retour flottant_32(vers_radians(flottant_petuar(x))); }
fonction __copier_signe_f(x: flottant, s: flottant): flottant { retour flottant_64(copier_signe(flottant_petuar(x), flottant_petuar(s))); }
fonction __copier_signe_s(x: flottant_32, s: flottant_32): flottant_32 { retour flottant_32(copier_signe(flottant_petuar(x), flottant_petuar(s))); }
fonction __logarithme2_f(x: flottant): flottant { retour flottant_64(logarithme2(flottant_petuar(x))); }
fonction __logarithme2_s(x: flottant_32): flottant_32 { retour flottant_32(logarithme2(flottant_petuar(x))); }
fonction __logarithme10_f(x: flottant): flottant { retour flottant_64(logarithme10(flottant_petuar(x))); }
fonction __logarithme10_s(x: flottant_32): flottant_32 { retour flottant_32(logarithme10(flottant_petuar(x))); }
fonction __logarithme_base_f(x: flottant, b: flottant): flottant { retour flottant_64(logarithme_base(flottant_petuar(x), flottant_petuar(b))); }
fonction __logarithme_base_s(x: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(logarithme_base(flottant_petuar(x), flottant_petuar(b))); }
fonction __sinus_hyp_f(x: flottant): flottant { retour flottant_64(sinus_hyp(flottant_petuar(x))); }
fonction __sinus_hyp_s(x: flottant_32): flottant_32 { retour flottant_32(sinus_hyp(flottant_petuar(x))); }
fonction __cosinus_hyp_f(x: flottant): flottant { retour flottant_64(cosinus_hyp(flottant_petuar(x))); }
fonction __cosinus_hyp_s(x: flottant_32): flottant_32 { retour flottant_32(cosinus_hyp(flottant_petuar(x))); }
fonction __tangente_hyp_f(x: flottant): flottant { retour flottant_64(tangente_hyp(flottant_petuar(x))); }
fonction __tangente_hyp_s(x: flottant_32): flottant_32 { retour flottant_32(tangente_hyp(flottant_petuar(x))); }
fonction __argsinus_hyp_f(x: flottant): flottant { retour flottant_64(argsinus_hyp(flottant_petuar(x))); }
fonction __argsinus_hyp_s(x: flottant_32): flottant_32 { retour flottant_32(argsinus_hyp(flottant_petuar(x))); }
fonction __argcosinus_hyp_f(x: flottant): flottant { retour flottant_64(argcosinus_hyp(flottant_petuar(x))); }
fonction __argcosinus_hyp_s(x: flottant_32): flottant_32 { retour flottant_32(argcosinus_hyp(flottant_petuar(x))); }
fonction __argtangente_hyp_f(x: flottant): flottant { retour flottant_64(argtangente_hyp(flottant_petuar(x))); }
fonction __argtangente_hyp_s(x: flottant_32): flottant_32 { retour flottant_32(argtangente_hyp(flottant_petuar(x))); }
fonction __interpoler_f(a: flottant, b: flottant, t: flottant): flottant { retour flottant_64(interpoler(flottant_petuar(a), flottant_petuar(b), flottant_petuar(t))); }
fonction __interpoler_s(a: flottant_32, b: flottant_32, t: flottant_32): flottant_32 { retour flottant_32(interpoler(flottant_petuar(a), flottant_petuar(b), flottant_petuar(t))); }
fonction __interpolation_inverse_f(a: flottant, b: flottant, v: flottant): flottant { retour flottant_64(interpolation_inverse(flottant_petuar(a), flottant_petuar(b), flottant_petuar(v))); }
fonction __interpolation_inverse_s(a: flottant_32, b: flottant_32, v: flottant_32): flottant_32 { retour flottant_32(interpolation_inverse(flottant_petuar(a), flottant_petuar(b), flottant_petuar(v))); }
fonction __remapper_borne_f(v: flottant, a1: flottant, b1: flottant, a2: flottant, b2: flottant): flottant { retour flottant_64(remapper_borne(flottant_petuar(v), flottant_petuar(a1), flottant_petuar(b1), flottant_petuar(a2), flottant_petuar(b2))); }
fonction __remapper_borne_s(v: flottant_32, a1: flottant_32, b1: flottant_32, a2: flottant_32, b2: flottant_32): flottant_32 { retour flottant_32(remapper_borne(flottant_petuar(v), flottant_petuar(a1), flottant_petuar(b1), flottant_petuar(a2), flottant_petuar(b2))); }
fonction __pas_lisse_f(e0: flottant, e1: flottant, x: flottant): flottant { retour flottant_64(pas_lisse(flottant_petuar(e0), flottant_petuar(e1), flottant_petuar(x))); }
fonction __pas_lisse_s(e0: flottant_32, e1: flottant_32, x: flottant_32): flottant_32 { retour flottant_32(pas_lisse(flottant_petuar(e0), flottant_petuar(e1), flottant_petuar(x))); }
fonction __pas_plus_lisse_f(e0: flottant, e1: flottant, x: flottant): flottant { retour flottant_64(pas_plus_lisse(flottant_petuar(e0), flottant_petuar(e1), flottant_petuar(x))); }
fonction __pas_plus_lisse_s(e0: flottant_32, e1: flottant_32, x: flottant_32): flottant_32 { retour flottant_32(pas_plus_lisse(flottant_petuar(e0), flottant_petuar(e1), flottant_petuar(x))); }
fonction __rapprocher_f(c: flottant, cible: flottant, pas: flottant): flottant { retour flottant_64(rapprocher(flottant_petuar(c), flottant_petuar(cible), flottant_petuar(pas))); }
fonction __rapprocher_s(c: flottant_32, cible: flottant_32, pas: flottant_32): flottant_32 { retour flottant_32(rapprocher(flottant_petuar(c), flottant_petuar(cible), flottant_petuar(pas))); }
fonction __amortir_f(c: flottant, cible: flottant, dt: flottant, vitesse: flottant): flottant { retour flottant_64(amortir(flottant_petuar(c), flottant_petuar(cible), flottant_petuar(dt), flottant_petuar(vitesse))); }
fonction __amortir_s(c: flottant_32, cible: flottant_32, dt: flottant_32, vitesse: flottant_32): flottant_32 { retour flottant_32(amortir(flottant_petuar(c), flottant_petuar(cible), flottant_petuar(dt), flottant_petuar(vitesse))); }
fonction __presque_egal_f(a: flottant, b: flottant, tol: flottant): logique { retour presque_egal(flottant_petuar(a), flottant_petuar(b), flottant_petuar(tol)); }
fonction __presque_egal_s(a: flottant_32, b: flottant_32, tol: flottant_32): logique { retour presque_egal(flottant_petuar(a), flottant_petuar(b), flottant_petuar(tol)); }
fonction __enrouler_f(x: flottant, a: flottant, b: flottant): flottant { retour flottant_64(enrouler(flottant_petuar(x), flottant_petuar(a), flottant_petuar(b))); }
fonction __enrouler_s(x: flottant_32, a: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(enrouler(flottant_petuar(x), flottant_petuar(a), flottant_petuar(b))); }
fonction __aller_retour_f(x: flottant, l: flottant): flottant { retour flottant_64(aller_retour(flottant_petuar(x), flottant_petuar(l))); }
fonction __aller_retour_s(x: flottant_32, l: flottant_32): flottant_32 { retour flottant_32(aller_retour(flottant_petuar(x), flottant_petuar(l))); }
fonction __aimanter_f(x: flottant, pas: flottant): flottant { retour flottant_64(aimanter(flottant_petuar(x), flottant_petuar(pas))); }
fonction __aimanter_s(x: flottant_32, pas: flottant_32): flottant_32 { retour flottant_32(aimanter(flottant_petuar(x), flottant_petuar(pas))); }
fonction __entree_douce_f(t: flottant): flottant { retour flottant_64(entree_douce(flottant_petuar(t))); }
fonction __entree_douce_s(t: flottant_32): flottant_32 { retour flottant_32(entree_douce(flottant_petuar(t))); }
fonction __sortie_douce_f(t: flottant): flottant { retour flottant_64(sortie_douce(flottant_petuar(t))); }
fonction __sortie_douce_s(t: flottant_32): flottant_32 { retour flottant_32(sortie_douce(flottant_petuar(t))); }
fonction __entree_sortie_douce_f(t: flottant): flottant { retour flottant_64(entree_sortie_douce(flottant_petuar(t))); }
fonction __entree_sortie_douce_s(t: flottant_32): flottant_32 { retour flottant_32(entree_sortie_douce(flottant_petuar(t))); }
fonction __hasard_chance_f(p: flottant) { retour hasard_chance(flottant_petuar(p)); }
fonction __hasard_chance_s(p: flottant_32) { retour hasard_chance(flottant_petuar(p)); }
fonction __hasard_entre_flottant_f(a: flottant, b: flottant): flottant { retour flottant_64(hasard_entre_flottant(flottant_petuar(a), flottant_petuar(b))); }
fonction __hasard_entre_flottant_s(a: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(hasard_entre_flottant(flottant_petuar(a), flottant_petuar(b))); }
fonction __hasard_normal_f(m: flottant, e: flottant): flottant { retour flottant_64(hasard_normal(flottant_petuar(m), flottant_petuar(e))); }
fonction __hasard_normal_s(m: flottant_32, e: flottant_32): flottant_32 { retour flottant_32(hasard_normal(flottant_petuar(m), flottant_petuar(e))); }
fonction __vecteur_f(x: flottant, y: flottant, z: flottant): flottant[] { retour vecteur(flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __vecteur_s(x: flottant_32, y: flottant_32, z: flottant_32): flottant[] { retour vecteur(flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __vecteur_echelle_f(a, k: flottant): flottant[] { retour vecteur_echelle(a, flottant_petuar(k)); }
fonction __vecteur_echelle_s(a, k: flottant_32): flottant[] { retour vecteur_echelle(a, flottant_petuar(k)); }
fonction __vecteur_interpoler_f(a, b, t: flottant): flottant[] { retour vecteur_interpoler(a, b, flottant_petuar(t)); }
fonction __vecteur_interpoler_s(a, b, t: flottant_32): flottant[] { retour vecteur_interpoler(a, b, flottant_petuar(t)); }
fonction __tourner_vecteur_f(v, axe, angle: flottant): flottant[] { retour tourner_vecteur(v, axe, flottant_petuar(angle)); }
fonction __tourner_vecteur_s(v, axe, angle: flottant_32): flottant[] { retour tourner_vecteur(v, axe, flottant_petuar(angle)); }
fonction __quaternion_f(w: flottant, x: flottant, y: flottant, z: flottant): flottant[] { retour quaternion(flottant_petuar(w), flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __quaternion_s(w: flottant_32, x: flottant_32, y: flottant_32, z: flottant_32): flottant[] { retour quaternion(flottant_petuar(w), flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __quaternion_axe_angle_f(axe, angle: flottant): flottant[] { retour quaternion_axe_angle(axe, flottant_petuar(angle)); }
fonction __quaternion_axe_angle_s(axe, angle: flottant_32): flottant[] { retour quaternion_axe_angle(axe, flottant_petuar(angle)); }
fonction __quaternion_interpoler_f(a, b, t: flottant): flottant[] { retour quaternion_interpoler(a, b, flottant_petuar(t)); }
fonction __quaternion_interpoler_s(a, b, t: flottant_32): flottant[] { retour quaternion_interpoler(a, b, flottant_petuar(t)); }
fonction __matrice_translation_f(x: flottant, y: flottant, z: flottant): flottant[] { retour matrice_translation(flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __matrice_translation_s(x: flottant_32, y: flottant_32, z: flottant_32): flottant[] { retour matrice_translation(flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __matrice_echelle_f(x: flottant, y: flottant, z: flottant): flottant[] { retour matrice_echelle(flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __matrice_echelle_s(x: flottant_32, y: flottant_32, z: flottant_32): flottant[] { retour matrice_echelle(flottant_petuar(x), flottant_petuar(y), flottant_petuar(z)); }
fonction __matrice_rotation_f(axe, angle: flottant): flottant[] { retour matrice_rotation(axe, flottant_petuar(angle)); }
fonction __matrice_rotation_s(axe, angle: flottant_32): flottant[] { retour matrice_rotation(axe, flottant_petuar(angle)); }
fonction __couleur_tsv_f(h: flottant, s: flottant, v: flottant): flottant[] { retour couleur_tsv(flottant_petuar(h), flottant_petuar(s), flottant_petuar(v)); }
fonction __couleur_tsv_s(h: flottant_32, s: flottant_32, v: flottant_32): flottant[] { retour couleur_tsv(flottant_petuar(h), flottant_petuar(s), flottant_petuar(v)); }
fonction __tsv_vers_rgb_f(h: flottant, s: flottant, v: flottant) { retour tsv_vers_rgb(flottant_petuar(h), flottant_petuar(s), flottant_petuar(v)); }
fonction __tsv_vers_rgb_s(h: flottant_32, s: flottant_32, v: flottant_32) { retour tsv_vers_rgb(flottant_petuar(h), flottant_petuar(s), flottant_petuar(v)); }
fonction __srgb_vers_lineaire_f(c: flottant): flottant { retour flottant_64(srgb_vers_lineaire(flottant_petuar(c))); }
fonction __srgb_vers_lineaire_s(c: flottant_32): flottant_32 { retour flottant_32(srgb_vers_lineaire(flottant_petuar(c))); }
fonction __lineaire_vers_srgb_f(c: flottant): flottant { retour flottant_64(lineaire_vers_srgb(flottant_petuar(c))); }
fonction __lineaire_vers_srgb_s(c: flottant_32): flottant_32 { retour flottant_32(lineaire_vers_srgb(flottant_petuar(c))); }
fonction __luminance_f(r: flottant, g: flottant, b: flottant): flottant { retour flottant_64(luminance(flottant_petuar(r), flottant_petuar(g), flottant_petuar(b))); }
fonction __luminance_s(r: flottant_32, g: flottant_32, b: flottant_32): flottant_32 { retour flottant_32(luminance(flottant_petuar(r), flottant_petuar(g), flottant_petuar(b))); }
// ---- fin du vocabulaire étendu
// la dernière fonction du prélude : vtxc128 lit chaque fonction jusqu'à la suivante ; celle-ci n'est jamais appelée
fonction __fin_du_prelude() {
}
"""

INTEGRES = {"flottant_petuar": 1, "flottant_128": 1, "flottant_petuar_signe": 1, "__mot128": 1, "comme_flottant_petuar": 1, "vers_ieee128": 1, "de_ieee128": 1,
            "entier_128": 1, "entier_petuar": 1, "entier_128_signe": 1, "entier_petuar_signe": 1, "entier_128_de": 2,
            "entier_petuar_de": 2, "bas": 1, "haut": 1,
            "lire_car": 1, "ecrire_car": 2, "ouvrir_lecture": 1, "ouvrir_ecriture": 1, "fermer": 1, "fin_de": 1, "bruit": 0,
            "pile": 0, "__service": 2, "__rompre": 0, "sortie": 1, "entrée": 0, "min4": 2, "max4": 2, "addm4": 2, "cmp3": 1, "gdot": 2,
            "gemv": 5, "qegal": 2, "nb_bits": 1, "__large": 1, "mul_haut": 2, "mul_haut_signe": 2,
            "brin": 1, "marquer_adn": 2, "marquer_arn": 2, "liberer_brin": 2,
            "flottant": 1, "flottant_64": 1, "flottant_32": 1, "flottant_signe": 1, "entier": 1, "entier_32": 1, "entier_64": 1,
            "arrondi": 1, "racine": 1, "comme_flottant": 1, "comme_flottant_32": 1, "bits": 1,
            "vers_ieee64": 1, "de_ieee64": 1,
            "point": 3, "point32": 3, "matiere": 8, "comme_point": 1, "melanger": 3, "antipoint": 1,
            **{n: 2 for n in CODONS_AVEC}}
RETOURS = {"flottant_petuar": "x", "flottant_128": "x", "flottant_petuar_signe": "x", "comme_flottant_petuar": "x", "vers_ieee128": "w", "de_ieee128": "x",
           "entier_128": "w", "entier_petuar": "w", "entier_128_signe": "w", "entier_petuar_signe": "w",
           "entier_128_de": "w", "entier_petuar_de": "w",
           "flottant": "f", "flottant_64": "f", "flottant_signe": "f", "comme_flottant": "f", "de_ieee64": "f",
           "flottant_32": "s", "comme_flottant_32": "s", "entier_32": "i", "entier_64": "e",
           "point": "p", "point32": "p", "matiere": "p", "comme_point": "p", "melanger": "p", "antipoint": "p",
           **{n: "p" for n in CODONS_AVEC}}
SURCHARGES = ("abs", "min", "max")
# 0.6z : le vocabulaire des nombres (le nom, le nombre d'arguments, le nom de base de ses variantes)
# 0.61 : un mot du prélude qui a des variantes __mot_x… en est un (vtxc/vocabulaire.py) ; ceux-ci ont leur propre règle
NON_GENERIQUES = {"afficher", "ecrire", "somme", "texte", "trier"}
GEN_ORDRE = ("x", "f", "s", "w", "l", "i")
SORTIE_DEUX_MOTS = False   # vrai pour comparer au SPU-64 : sortie(entier_128) en deux mots, le bas d'abord
# l'entier_128 à toute la largeur ; « / », « % » et « >> » sont signés, comme au SPU-64 (__qdiv, __qsar)
W_OPS = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIVS", "%": "MODS", "./": "DIVS", ".%": "MODS", "<<": "SHL", ">>": "SAR",
         ".>>": "SAR", "&": "AND", "|": "OR", "^": "XOR"}
# vers le flottant de 128 bits : depuis l'entier (sans signe), l'entier_32, le flottant de 64 et de 32 bits, l'entier_128
# (signé, comme au SPU-64)
X_DEPUIS = {"x": None, "e": "ITOF.L R1,R1,#1", "l": "ITOF.L R1,R1,#1", "i": "ITOF.L R1,R1,#2", "f": "FCONV.L R1,R1,#1", "s": "FCONV.L R1,R1,#2",
            "w": "ITOFS.L R1,R1,#0"}
PQ_DEPUIS = {"e": "__pq_de_e", "i": "__pq_de_e", "l": "__pq_de_e", "f": "__pq_de_f", "s": "__pq_de_s", "w": "__pq_de_w"}
BINAIRES = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD", "&": "AND", "|": "OR", "^": "XOR",
            "<<": "SHL", ">>": "SHR"}
SIGNEES = {"./": "DIVS", ".%": "MODS", ".>>": "SAR"}
SIGNEES_COMP = (".<", ".<=", ".>", ".>=")
COMPARAISONS = {"==": ("R1,R2", "JZ"), "!=": ("R1,R2", "JNZ"), "<": ("R1,R2", "JC"), ">=": ("R1,R2", "JNC"),
                ">": ("R2,R1", "JC"), "<=": ("R2,R1", "JNC")}
COMP_FAUX = {"==": ("R1,R2", "JNZ"), "!=": ("R1,R2", "JZ"), "<": ("R1,R2", "JNC"), ">=": ("R1,R2", "JC"),
             ">": ("R2,R1", "JNC"), "<=": ("R2,R1", "JC")}
CHAMPS = {"r": 48, "v": 32, "b": 16, "a": 0}      # les canaux d'un point profond #RRRRGGGGBBBBAAAA
ARITH = ("+", "-", "*", "/", "%")
BITS_OPS = ("&", "|", "^")


POS_LIGNE = {"soit": 3, "affecter": 3, "ecrire": 4, "si": 4, "tantque": 3, "pour": 5, "segments": 5, "arreter": 1, "continuer": 1,
             "retour": 2, "expr": 2}


ORDINAUX = ["cintux", "allos", "tritios", "petuarios", "pinpetos", "suexos", "sextametos", "oxtumetos", "nametos",
            "decametos"]   # ordinaux gaulois des comptes de fournées des potiers de La Graufesenque


CANAUX = 6           # cylindres du SPU : canaux qui jouent ensemble (moteur V6)
MAX_SEGMENTS = 18    # 6 cylindres x 3 temps
SEGMENTS_DEFAUT = 12  # se partage aussi bien sur 2, 3, 4 ou 6 cœurs


def nom_segment(k, n=CANAUX):
    """Segment k sur n : jusqu'à 6, le nom du cylindre ; au-delà, cylindre·temps (ex. tritios·allos : 3e cylindre, 2e temps)."""
    if n <= CANAUX:
        return ORDINAUX[k]
    return f"{ORDINAUX[k % CANAUX]}·{ORDINAUX[k // CANAUX]}"


def sans_lignes(e):
    """Expression sans ses numéros de ligne (pour comparer deux adresses)."""
    if isinstance(e, tuple):
        if e and e[0] == "var":
            return ("var", e[1])
        return tuple(sans_lignes(x) for x in e)
    return e


def verifier_cumul(corps, cumul, l):
    """Chaque tableau cumulé ne doit servir qu'à des additions de la forme T[e] = T[e] + v (v sans T), pour que la
    somme des copies des segments redonne exactement le même résultat."""
    zones = {c[1]: c[0] for c in cumul}

    def lit_t(e):
        return isinstance(e, tuple) and e and e[0] == "lire" and len(e) > 3 and e[3] in zones

    def interdit(e, ligne):
        if isinstance(e, list):
            for x in e:
                interdit(x, ligne)
            return
        if not isinstance(e, tuple) or not e:
            return
        if lit_t(e):
            raise VtxError(f"ligne {ligne} : le tableau cumulé « {zones[e[3]]} » ne peut être lu que dans « {zones[e[3]]}[x] = "
                           f"{zones[e[3]]}[x] + valeur »")
        for x in e[1:]:
            interdit(x, ligne)

    def marche(lst):
        for st in lst:
            g = st[0]
            if g == "ecrire" and len(st) > 5 and st[5] in zones:
                nom, val = zones[st[5]], st[3]
                ok = False
                if val[0] == "bin" and val[1] in ("+", "-"):
                    paires = ((val[2], val[3]), (val[3], val[2])) if val[1] == "+" else ((val[2], val[3]),)
                    for t_, v_ in paires:
                        if lit_t(t_) and t_[3] == st[5] and sans_lignes(t_[2]) == sans_lignes(st[2]):
                            interdit(v_, st[4])
                            ok = True
                            break
                if not ok:
                    raise VtxError(f"ligne {st[4]} : un tableau cumulé ne s'écrit que sous la forme « {nom}[x] = {nom}[x] + valeur » (ou « - valeur »)")
                interdit(st[2], st[4])
            elif g in ("si",):
                interdit(st[1], st[4])
                marche(st[2])
                if st[3]:
                    marche(st[3])
            elif g == "tantque":
                interdit(st[1], st[3])
                marche(st[2])
            elif g in ("pour", "segments"):
                interdit(st[2], st[5])
                interdit(st[3], st[5])
                marche(st[4])
            else:
                ligne = ligne_instr(st) or l
                interdit(st[1:], ligne)

    marche(corps)


def remplacer_cumul(e, copies):
    """Redirige les accès aux tableaux cumulés vers la copie du segment : copies = {zone: (base, base_copie, n_mots)}."""
    if isinstance(e, list):
        return [remplacer_cumul(x, copies) for x in e]
    if not isinstance(e, tuple) or not e:
        return e
    if e[0] == "lire" and len(e) > 3 and e[3] in copies:
        base, cb, n = copies[e[3]]
        adr = ("bin", "+", ("nombre", (cb - base) & MASK), remplacer_cumul(e[2], copies))
        return ("lire", 3, adr, (3, cb, cb + n))
    if e[0] == "ecrire" and len(e) > 5 and e[5] in copies:
        base, cb, n = copies[e[5]]
        adr = ("bin", "+", ("nombre", (cb - base) & MASK), remplacer_cumul(e[2], copies))
        return ("ecrire", 3, adr, remplacer_cumul(e[3], copies), e[4], (3, cb, cb + n))
    return tuple(remplacer_cumul(x, copies) for x in e)


def deplier_segments(st):
    """Boucle en segments -> (instructions qui fixent les bornes, une boucle « pour » par segment)."""
    _g, var, a, b, corps, l, n, sid = st[:8]
    sa, sb = f"__sa{sid}", f"__sb{sid}"
    pre = [("soit", sa, a, l, "e"), ("soit", sb, b, l, "e")]
    va, vb = ("var", sa, l), ("var", sb, l)
    etendue = ("bin", "-", vb, va)

    def borne(k):
        if k == 0:
            return va
        if k == n:
            return vb
        return ("bin", "+", va, ("bin", "/", ("bin", "*", etendue, ("nombre", k)), ("nombre", n)))

    return pre, [("pour", var, borne(k), borne(k + 1), corps, l, 1) for k in range(n)]


def ligne_instr(s):
    """Numéro de ligne source d'une instruction (0 si elle est engendrée par le compilateur)."""
    k = POS_LIGNE.get(s[0])
    if k is None or len(s) <= k or not isinstance(s[k], int):
        return 0
    return s[k]


def ligne_de(e):
    """Numéro de ligne le plus proche dans une expression (pour les messages d'erreur)."""
    if isinstance(e, tuple):
        if e and e[0] in ("var", "appel") and isinstance(e[-1], int):
            return e[-1]
        for x in e:
            l = ligne_de(x)
            if l:
                return l
    return 0


# Variables en registres : les 4 variables les plus utilisées d'une fonction (le poids d'un usage est multiplié par 8 à
# chaque niveau de boucle) vivent dans R9 à R12 au lieu de leur case du cadre. La fonction garde ces registres dans des
# cases cachées de son cadre à l'entrée et les remet à la sortie. Pas pour les longs, ni pour les variables cachées des
# tableaux rangés, ni dans les fonctions qui ont des accords, des segments ou une hypothèse, ni au pas à pas (le
# débogueur lit les variables dans le cadre : REGISTRES est alors faux).
REGISTRES = True
REGS_VARIABLES = (9, 10, 11, 12)


def poids_boucle(d):
    return 1 << (3 * min(d, 3))


def compter_usages(x, d, sc):
    """Usages pondérés des variables : lecture, écriture, variable de boucle (4 usages par tour)."""
    if isinstance(x, list):
        for y in x:
            compter_usages(y, d, sc)
        return
    if not isinstance(x, tuple) or not x:
        return
    g = x[0]
    if g == "var":
        sc[x[1]] = sc.get(x[1], 0) + poids_boucle(d)
        return
    if g in ("soit", "affecter"):
        sc[x[1]] = sc.get(x[1], 0) + poids_boucle(d)
        compter_usages(x[2], d, sc)
        return
    if g == "tantque":
        compter_usages(x[1], d + 1, sc)
        compter_usages(x[2], d + 1, sc)
        return
    if g == "bloc":
        # les instructions du bloc, pas ce qu'il dit de lui-même (une vague, un « pour chaque » : pour la forge)
        compter_usages(x[1], d, sc)
        return
    if g == "pour":
        sc[x[1]] = sc.get(x[1], 0) + poids_boucle(d) + 3 * poids_boucle(d + 1)
        compter_usages(x[2], d, sc)
        compter_usages(x[3], d + 1, sc)
        compter_usages(x[4], d + 1, sc)
        return
    for y in x[1:]:
        if isinstance(y, (list, tuple)):
            compter_usages(y, d, sc)


# ------------------------------------------------------------------------------------------------ les vibrations
# L'attribution des registres en graphe de liaisons (idée de l'utilisateur : les liaisons et les vibrations). Chaque
# variable est un atome ; elle vibre de la première à la dernière instruction de premier niveau du corps où elle
# apparaît (une boucle de premier niveau est un seul bloc : ce qui passe d'un tour à l'autre est couvert d'office ; les
# deux compilateurs comptent ces instructions de la même façon, quelle que soit la forme de leurs arbres). Deux atomes
# qui vibrent en même temps sont liés : il leur faut deux registres différents (le mode optique : deux voisins en
# opposition). Les atomes passent par fréquence décroissante (les usages pondérés par les boucles) ; chacun prend le
# premier registre qu'aucun de ses voisins n'a pris, ou reste dans le cadre. Deux variables qui ne vivent jamais
# ensemble partagent un registre : quatre registres portent plus de quatre variables. Mesuré (4 novembre) : −4,8 % des
# instructions sur la fiche et les exemples ; −17 et −25 % quand des boucles de préparation précèdent la boucle chaude.
VIBRATIONS = True


def noms_dans(x, noms, vus):
    """les variables qui apparaissent dans x : les seules places où le générateur touche une variable par son nom
    (var, la cible d'un soit ou d'une affectation, la variable d'un pour), comme vtxc128"""
    if isinstance(x, list):
        for y in x:
            noms_dans(y, noms, vus)
        return
    if not isinstance(x, tuple) or not x:
        return
    if x[0] in ("var", "soit", "affecter", "pour") and len(x) > 1 and isinstance(x[1], str) and x[1] in noms:
        vus.add(x[1])
    for y in x[1:]:
        if isinstance(y, (list, tuple)):
            noms_dans(y, noms, vus)


def periodes(corps, params, noms):
    """{nom: (début, fin)} : les instructions de premier niveau du corps où chaque variable vibre (les paramètres dès
    0) ; une boucle de premier niveau est un seul bloc, ce qui couvre d'office ce qui passe d'un tour à l'autre"""
    per = {n: (0, 0) for n in params if n in noms}
    for k, st in enumerate(corps, start=1):
        vus = set()
        noms_dans(st, noms, vus)
        for n in vus:
            a, b = per.get(n, (k, k))
            per[n] = (min(a, k), max(b, k))
    return per


def colorier(cand, per, regs_dispo):
    """{nom: registre} : les atomes dans l'ordre de cand (fréquence décroissante) ; chacun prend le premier registre
    qu'aucun atome qui vibre en même temps n'a pris, ou reste dans le cadre"""
    regs = {}
    for n in cand:
        a, b = per.get(n, (0, 0))
        pris = {regs[m] for m in regs if per.get(m, (0, 0))[0] <= b and a <= per.get(m, (0, 0))[1]}
        libre = [r for r in regs_dispo if r not in pris]
        if libre:
            regs[n] = libre[0]
    return regs


def sans_registres(x):
    """Une fonction dont les variables doivent rester dans le cadre : accords, segments, hypothèses."""
    if isinstance(x, list):
        return any(sans_registres(y) for y in x)
    if not isinstance(x, tuple) or not x:
        return False
    if x[0] in ("accord", "segments") or (x[0] == "appel" and isinstance(x[1], str) and x[1].startswith("__hyp_")):
        return True
    return any(sans_registres(y) for y in x[1:] if isinstance(y, (list, tuple)))


def appelle_pile(x):
    """Une fonction qui lit la pile (le ramasse-miettes) : ses appelants gardent peut-être des adresses dans R9 à R12,
    elle range donc les quatre registres dans son cadre, où la lecture de la pile les trouve."""
    if isinstance(x, list):
        return any(appelle_pile(y) for y in x)
    if not isinstance(x, tuple) or not x:
        return False
    if x[0] == "appel" and x[1] == "pile":
        return True
    return any(appelle_pile(y) for y in x[1:] if isinstance(y, (list, tuple)))


# ------------------------------------------------------------------------------------------------ expansion en ligne
# Une petite fonction dont le corps est une seule instruction (retour E, une écriture @[a] = v ou x.champ = v, ou un
# appel) est recopiée à la place de son appel, ses paramètres remplacés par les arguments : ni PUSH des arguments, ni
# CALL, ni cadre, ni RET. elem(l, i) passe de 18 instructions à 4. Pour que le programme fasse exactement la même chose :
#   - le corps ne contient que des nombres, des textes écrits, ses paramètres, @[a], des opérations, des champs, des
#     quits et des appels ; aucun type de deux mots ;
#   - chaque argument a exactement le type du paramètre (aucune conversion n'est déplacée) ;
#   - un argument qui n'est pas une variable, un nombre ou un texte écrit est recopié à la place de son paramètre, qui
#     ne doit servir qu'une fois ; son calcul change donc de place. Il le peut s'il ne fait rien d'autre que calculer :
#     un « calcul » (variables, nombres, opérations sans division, quits, appels de fonctions pures sans lecture de la
#     mémoire) va partout ; un argument « pur » (qui lit aussi la mémoire : @[a], champs, appels de fonctions pures) va
#     seulement dans un corps qui n'écrit pas (sans appel d'une fonction qui ne soit pas pure). Une fonction pure est
#     une fonction recopiable « retour E » sans appel ni division dans E ;
#   - au plus trois expansions l'une dans l'autre, jamais une fonction dans elle-même.
# Une instruction recopiée n'émet pas de .ligne (elle appartient à la ligne de l'appel). Les analyses (registres,
# partition) voient toujours l'appel, la fonction reste générée : seuls les appels changent.
ENLIGNE = True
ENLIGNE_PROFONDEUR = 3
EL_NOEUDS = ("nombre", "etiq", "var", "lire", "bin", "non", "non_log", "champ_ref", "champ", "quit")
EL_DIVISIONS = ("/", "%", "./", ".%")


def el_parcourir(x, f):
    """f(nœud) pour chaque nœud (tuple dont le premier élément est un nom) de x ; False dès qu'un f rend False."""
    if isinstance(x, list):
        return all(el_parcourir(y, f) for y in x)
    if isinstance(x, tuple) and x and isinstance(x[0], str):
        if not f(x):
            return False
        return all(el_parcourir(y, f) for y in x[1:] if isinstance(y, (tuple, list)))
    return True


EL_CALCUL = ("nombre", "etiq", "var", "bin", "non", "non_log", "quit")


def el_classe(e, pures):
    """2 : un calcul (ne lit pas la mémoire) ; 1 : pur (lit la mémoire, n'écrit rien) ; 0 : autre chose.
    pures : nom -> True si la fonction pure lit la mémoire."""
    classe = [2]

    def noeud(n):
        if n[0] == "bin" and n[1] in EL_DIVISIONS:
            return False
        if n[0] == "appel":
            if n[1] not in pures:
                return False
            if pures[n[1]]:
                classe[0] = 1
            return True
        if n[0] in EL_CALCUL:
            return True
        if n[0] in EL_NOEUDS:
            classe[0] = 1
            return True
        return False

    return classe[0] if el_parcourir(e, noeud) else 0


def el_atome(e):
    return e[0] in ("var", "nombre", "etiq")


def el_candidat(f):
    """(genre, expression ou instruction, sans appel, usages des paramètres) si f peut être recopiée, sinon None."""
    if len(f.corps) != 1 or f.rtype in LARGES2 or any(t in LARGES2 for t in f.ptypes) or getattr(f, "rangee", False):
        return None
    # 0.6r : une fonction qui promet (« touche … ») garde sa molécule, pour que sa promesse se vérifie à part
    if getattr(f, "touche", None) is not None:
        return None
    # 0.6w : une fonction passée en valeur garde sa molécule (son adresse est prise)
    if getattr(f, "reference", False):
        return None
    s = f.corps[0]
    if s[0] == "retour" and s[1] is not None:
        corps = s[1]
    elif s[0] in ("ecrire", "ecrire_champ", "expr"):
        corps = s
    else:
        return None
    params = set(f.params)
    usages = {p: 0 for p in f.params}
    vu = {"appel": False}

    def noeud(n):
        if n is corps and n[0] in ("ecrire", "ecrire_champ", "expr"):
            return True
        if n[0] == "var":
            if n[1] not in params:
                return False
            usages[n[1]] += 1
            return True
        if n[0] == "appel":
            vu["appel"] = True
            return True
        return n[0] in EL_NOEUDS

    if not el_parcourir(corps, noeud):
        return None
    return ["retour" if s[0] == "retour" else "instr", corps, not vu["appel"], usages]


def el_remplacer(x, m):
    """x, ses variables paramètres remplacées par les arguments (m : nom -> nœud)."""
    if isinstance(x, list):
        return [el_remplacer(y, m) for y in x]
    if isinstance(x, tuple) and x and isinstance(x[0], str):
        if x[0] == "var" and x[1] in m:
            return m[x[1]]
        return tuple(el_remplacer(y, m) if isinstance(y, (tuple, list)) else y for y in x)
    return x


# ------------------------------------------------------------------------------------------------ épissage
# Après la génération d'une fonction, ses instructions sont relues comme une suite d'opérations simples (la
# représentation intermédiaire) et « épissées », comme un ARN : on retire les introns, ces instructions qui ne servent
# qu'à déplacer une valeur. Sept règles, essayées dans cet ordre à chaque instruction, jusqu'à ce que rien ne change :
#   pile       PUSH R1 ; S ; MOV R2,R1 ; POP R1  ->  S (R1 y devient Rf) ; MOV R2,Rf   (la pile devient un registre libre)
#   garde      PUSH Ra ; S ; POP Ra              ->  S        (S n'écrit pas Ra, ne touche ni la pile ni le cadre)
#   const128   LDI Rx,a ; LDIH Rx,b ; MOV Ry,Rx  ->  LDI Ry,a ; LDIH Ry,b                (Rx mort après le MOV)
#   constante  LDIS Rk,#c ; ADD Rd,Ra,Rk          ->  ADDI Rd,Ra,#c                    (de même SUB -> SUBI)
#   relecture  STF Ra,#o ; LDF Rb,#o              ->  STF Ra,#o, puis MOV Rb,Ra si Rb n'est pas Ra
#   copie      OP Rx,… ; MOV Ry,Rx                ->  OP Ry,…
#   échange    MOV Ra,Rb ; … lit Ra …             ->  … lit Rb …                       (le MOV s'en va)
# Chaque règle demande qu'un registre soit « mort » : sa valeur ne sera plus lue, sur aucun chemin. On le sait par
# l'analyse de vie des registres R1 à R8 sur le graphe de la fonction (sauts compris), refaite après chaque changement :
# un appel détruit R1 à R8, un retour lit R1 et R4, une instruction inconnue (barrière) les lit tous ; LDIH lit et écrit
# son registre (il en garde les 64 bits bas). vtxc fait exactement la même chose sur ses mots ; les deux compilateurs
# produisent toujours les mêmes mots. Mesuré (3 novembre) : garde et const128 ôtent 22,6 % des instructions de
# mandel_reaction, 7 % de freinage, 3,3 % du lecteur d'ADN.
EPISSAGE = True
GARDE = True
CONST128 = True
RI_RRR = {"ADD", "SUB", "MUL", "SHL", "SHR", "SAR", "DIV", "MOD", "DIVS", "MODS", "MIN", "MAX", "ADDM4", "AND", "OR", "XOR",
          "GDOT", "FADD", "FSUB", "FMUL", "FDIV", "FEQ", "FLT", "FLE", "FCMP", "SADD", "SSUB", "SMUL", "SDIV", "SEQ", "SLT",
          "SLE", "MULHU", "MULHS", "QEGAL", "LDX", "LDQ", "ET4", "OU4", "EXQ", "ETGX"}
RI_RR = {"SHL4", "SHR4", "MOV", "CMP3", "FSQRT", "ITOF", "ITOFS", "FTOI", "FROUND", "FNEG", "FETAT", "FVIEEE", "FDIEEE",
         "SSQRT", "SNEG", "STOF", "FTOS", "ZEXT32", "SEXT32", "COMPTE", "ADDI", "SUBI", "ETG", "LD", "NON4", "ANTI", "BRIN"}
# Lugus : une opération écrite à sa largeur par le générateur (.L toute la largeur, .64, .32) se lit comme l'opération
# de base (ADD.L comme ADD, ZEXT.64 comme ZEXT32 : même code d'opération) ; les règles qui nomment une opération
# (constante : LDIS puis ADD ou SUB ; copie : MOV) ne visent que la forme sans largeur. VEXT, MATL, MATE, MELANGE,
# ANTIPOINT et VINS restent des barrières ; LDIH n'en est plus une (il lit et écrit son registre), sauf pour échange.
RI_RR |= {"ZEXT", "SEXT", "FCONV"}
RI_DEST = RI_RRR | RI_RR | {"LDI", "LDIS", "LDIU", "LDF"}   # le premier registre est seulement écrit


def ri_base(op):
    return op.split(".")[0]
RI_SAUTS = {"JMP", "JZ", "JNZ", "JC", "JNC", "CALL", "RET", "HALT"}
RI_TOUS = 0x1FE                                     # R1 à R8
# La règle échange, comme l'auto-épissage des introns de groupe I et II : deux transestérifications. Le MOV (l'intron)
# se détache : « Ra vaut Rb » ; puis chaque lecture de Ra qui suit se soude directement à Rb, jusqu'à l'instruction où
# l'ancienne valeur de Ra cesse de servir ; le MOV part. Une transestérification échange des liaisons sans en créer ni en
# perdre : rien ne change hors du site (les registres vivants à son entrée et à sa sortie restent les mêmes, ou moins
# nombreux), on ne refait donc la vie des registres que sur le site. Au plus ECHANGE_PORTEE instructions, sans étiquette
# visée, sans saut, ni appel, ni PUSH (la règle pile s'en charge mieux), ni instruction inconnue.
ECHANGE_PORTEE = 8


def ri_reg(a):
    a = a.strip().upper()
    if len(a) >= 2 and a[0] == "R" and a[1:].isdigit():
        return int(a[1:])
    return None


def ri_acces(op, args):
    """(registres écrits, registres lus) d'une instruction simple ; None si elle fait autre chose (barrière)."""
    op = ri_base(op)
    r = [ri_reg(a) for a in args]
    if op in RI_RRR:
        return {r[0]}, {r[1], r[2]}
    if op in RI_RR:
        return {r[0]}, {r[1]}
    if op in ("LDI", "LDIS", "LDIU", "LDF", "IN", "POP"):
        return {r[0]}, set()
    if op == "LDIH" and CONST128:
        return {r[0]}, {r[0]}
    if op in ("STF", "OUT", "PUSH", "CMPI"):
        return set(), {r[0]}
    if op in ("CMP", "ST"):
        return set(), {r[0], r[1]}
    if op in ("STX", "STQ"):
        return set(), {r[0], r[1], r[2]}
    return None


def ri_lus_places(op):
    """Les places (dans les arguments) des registres lus par une instruction simple."""
    op = ri_base(op)
    if op in RI_RRR:
        return (1, 2)
    if op in RI_RR:
        return (1,)
    if op in ("STF", "OUT", "PUSH", "CMPI"):
        return (0,)
    if op in ("CMP", "ST"):
        return (0, 1)
    if op in ("STX", "STQ"):
        return (0, 1, 2)
    return ()


def ri_masque(regs):
    m = 0
    for r in regs:
        if 1 <= r <= 8:
            m |= 1 << r
    return m


def ri_vie(ins, etiq):
    """Pour chaque instruction : le masque des registres R1 à R8 vivants après elle."""
    n = len(ins)
    lus, ecr, succ = [0] * n, [0] * n, []
    for k, (op, args) in enumerate(ins):
        if op in ("JMP", "JZ", "JNZ", "JC", "JNC"):
            t = etiq.get(args[0].upper())
            s = ([] if op == "JMP" else [k + 1]) + ([t] if t is not None else [])
            if t is None:
                lus[k] = RI_TOUS
        elif op == "CALL":
            s, ecr[k] = [k + 1], RI_TOUS
        elif op == "RET":
            s, lus[k] = [], (1 << 1) | (1 << 4)
        elif op == "HALT":
            s = []
        else:
            s = [k + 1]
            ac = ri_acces(op, args)
            if ac is None:
                lus[k] = RI_TOUS
            else:
                ecr[k], lus[k] = ri_masque(ac[0]), ri_masque(ac[1])
        succ.append([x for x in s if x < n])
    apres, avant = [0] * n, [0] * n
    change = True
    while change:
        change = False
        for k in range(n - 1, -1, -1):
            a = 0
            for x in succ[k]:
                a |= avant[x]
            v = lus[k] | (a & ~ecr[k])
            if a != apres[k] or v != avant[k]:
                apres[k], avant[k], change = a, v, True
    return apres


def epissage(lignes):
    """Épisse le code d'une fonction (lignes d'assembleur) ; rend les nouvelles lignes."""
    el = []                         # [genre, op, args, vivants après] ; genre : "e" étiquette, "d" directive, "i" instruction
    for l in lignes:
        t = l.strip()
        if t.endswith(":") and not t.startswith("."):
            el.append(["e", t, None, 0])
        elif t.startswith(".") or not t:
            el.append(["d", l, None, 0])
        else:
            p = t.split(None, 1)
            el.append(["i", p[0].upper(), [a.strip() for a in p[1].split(",")] if len(p) > 1 else [], 0])
    # seules les étiquettes visées par un saut séparent deux instructions (une étiquette que rien ne vise est transparente)
    cibles = {e[2][0].upper() for e in el if e[0] == "i" and e[1] in ("JMP", "JZ", "JNZ", "JC", "JNC")}
    for e in el:
        if e[0] == "e" and e[1][:-1].upper() not in cibles:
            e[0] = "d"

    def analyser():
        ins, etiq, place = [], {}, []
        for i, (g, op, args, _) in enumerate(el):
            if g == "e":
                etiq[op[:-1].upper()] = len(ins)
            elif g == "i":
                place.append(i)
                ins.append((op, args))
        for i, v in zip(place, ri_vie(ins, etiq)):
            el[i][3] = v

    def suivant(j):
        """L'instruction après j, s'il n'y a ni étiquette ni fin avant : son indice, sinon -1."""
        j += 1
        while j < len(el) and el[j][0] == "d":
            j += 1
        return j if j < len(el) and el[j][0] == "i" else -1

    def mort_apres(j, r):
        return not (el[j][3] >> r) & 1

    def regle_pile(i):
        if el[i][1] != "PUSH" or ri_reg(el[i][2][0]) != 1:
            return False
        s, j = [], suivant(i)
        while j >= 0 and not (el[j][1] == "MOV" and [ri_reg(x) for x in el[j][2]] == [2, 1]):
            op = el[j][1]
            if op in RI_SAUTS or op in ("PUSH", "POP") or ri_acces(op, el[j][2]) is None:
                return False
            s.append(j)
            j = suivant(j)
        if j < 0 or not s:
            return False
        jp = suivant(j)
        if jp < 0 or el[jp][1] != "POP" or ri_reg(el[jp][2][0]) != 1:
            return False
        vus = set()
        for k in s:
            ecr, lus = ri_acces(el[k][1], el[k][2])
            vus |= ecr | lus
        if 13 in vus or 14 in vus:                # la pile ou le cadre lus directement (pile()) : on n'y touche pas
            return False
        for k in s:                               # R1 doit être écrit dans S avant d'y être lu
            ecr, lus = ri_acces(el[k][1], el[k][2])
            if 1 in lus:
                return False
            if 1 in ecr:
                break
        else:
            return False
        for f in (3, 5, 6, 7, 8):
            if f not in vus and mort_apres(jp, f):
                break
        else:
            return False
        for k in s:
            el[k][2] = [f"R{f}" if ri_reg(x) == 1 else x for x in el[k][2]]
        el[j][2] = ["R2", f"R{f}"]
        # la vie des registres dans le passage réécrit : refaite en remontant depuis la fin (le reste reste prudent)
        vivants = el[jp][3]
        for k in [j] + s[::-1]:
            el[k][3] = vivants
            ecr, lus = ri_acces(el[k][1], el[k][2])
            vivants = (vivants & ~ri_masque(ecr)) | ri_masque(lus)
        el[i][0] = el[jp][0] = "x"            # retirées
        return True

    def regle_garde(i):
        # PUSH Ra ; S ; POP Ra -> S : S (des instructions simples) n'écrit pas Ra, ne touche ni la pile ni le cadre ;
        # Ra garde sa valeur sans passer par la pile
        if el[i][1] != "PUSH":
            return False
        a = ri_reg(el[i][2][0])
        if a is None or not 1 <= a <= 8:
            return False
        s, j = [], suivant(i)
        while j >= 0 and not (el[j][1] == "POP" and ri_reg(el[j][2][0]) == a):
            op = el[j][1]
            if op in RI_SAUTS or op in ("PUSH", "POP") or len(s) >= ECHANGE_PORTEE:
                return False
            ac = ri_acces(op, el[j][2])
            if ac is None or a in ac[0] or ac[0] & {13, 14} or ac[1] & {13, 14}:
                return False
            s.append(j)
            j = suivant(j)
        if j < 0 or not s:
            return False
        el[i][0] = el[j][0] = "x"
        return True

    def regle_const128(i):
        # LDI Rx,a ; LDIH Rx,b ; MOV Ry,Rx -> LDI Ry,a ; LDIH Ry,b (Rx mort après le MOV)
        if not CONST128 or el[i][1] != "LDI":
            return False
        j = suivant(i)
        if j < 0 or el[j][1] != "LDIH" or ri_reg(el[j][2][0]) != ri_reg(el[i][2][0]):
            return False
        k = suivant(j)
        if k < 0 or el[k][1] != "MOV":
            return False
        x = ri_reg(el[i][2][0])
        y, x2 = ri_reg(el[k][2][0]), ri_reg(el[k][2][1])
        if x2 != x or y == x or x is None or not 1 <= x <= 8 or y in (0, 13, 14, 15) or not mort_apres(k, x):
            return False
        el[i][2] = [f"R{y}"] + el[i][2][1:]
        el[j][2] = [f"R{y}"] + el[j][2][1:]
        el[i][3] = el[j][3] = el[k][3]
        el[k][0] = "x"
        return True

    def regle_constante(i):
        j = suivant(i)
        if el[i][1] != "LDIS" or j < 0 or el[j][1] not in ("ADD", "SUB"):
            return False
        k, c = ri_reg(el[i][2][0]), el[i][2][1]
        d, a, b = (ri_reg(x) for x in el[j][2])
        if k == 0:
            return False
        if b == k and a != k:
            src = a
        elif el[j][1] == "ADD" and a == k and b != k:
            src = b
        else:
            return False
        if k != d and not mort_apres(j, k):
            return False
        el[j] = ["i", "ADDI" if el[j][1] == "ADD" else "SUBI", [f"R{d}", f"R{src}", c], el[j][3]]
        el[i][0] = "x"
        return True

    def regle_relecture(i):
        j = suivant(i)
        if el[i][1] != "STF" or j < 0 or el[j][1] != "LDF" or el[i][2][1] != el[j][2][1]:
            return False
        a, b = ri_reg(el[i][2][0]), ri_reg(el[j][2][0])
        if a == b:
            el[j][0] = "x"
        else:
            el[j] = ["i", "MOV", [f"R{b}", f"R{a}"], el[j][3]]
        return True

    def regle_copie(i):
        j = suivant(i)
        if ri_base(el[i][1]) not in RI_DEST or j < 0 or el[j][1] != "MOV":
            return False
        x = ri_reg(el[i][2][0])
        y, x2 = ri_reg(el[j][2][0]), ri_reg(el[j][2][1])
        if x2 != x or y == x or not 1 <= x <= 8 or y in (0, 13, 14, 15) or not mort_apres(j, x):
            return False
        el[i][2] = [f"R{y}"] + el[i][2][1:]
        el[i][3] = el[j][3]
        el[j][0] = "x"
        return True

    def regle_echange(i):
        if el[i][1] != "MOV":
            return False
        a, b = ri_reg(el[i][2][0]), ri_reg(el[i][2][1])
        if a is None or b is None or not 1 <= a <= 8 or b == a or b in (0, 13, 14, 15):
            return False
        sites, j = [], suivant(i)
        while True:
            if j < 0 or len(sites) >= ECHANGE_PORTEE:
                return False
            op = el[j][1]
            if op in RI_SAUTS or op == "PUSH" or op == "LDIH":
                return False                       # LDIH lit et écrit le même registre : sa lecture ne se renomme pas
            ac = ri_acces(op, el[j][2])
            if ac is None:
                return False
            sites.append(j)
            if a in ac[0] or mort_apres(j, a):
                break                              # l'ancienne valeur de Ra ne sert plus après j
            if b in ac[0]:
                return False                       # Rb change alors que Ra sert encore
            j = suivant(j)
        for k in sites:
            places = ri_lus_places(el[k][1])
            el[k][2] = [f"R{b}" if q in places and ri_reg(x) == a else x for q, x in enumerate(el[k][2])]
        # la vie des registres sur le site, refaite en remontant depuis sa fin
        vivants = el[sites[-1]][3]
        for k in sites[::-1]:
            el[k][3] = vivants
            ecr, lus = ri_acces(el[k][1], el[k][2])
            vivants = (vivants & ~ri_masque(ecr)) | ri_masque(lus)
        el[i][0] = "x"
        return True

    # chaque tour refait l'analyse de vie, puis essaie les règles d'un bout à l'autre ; une règle appliquée laisse
    # l'analyse juste (ou prudente) pour la suite du tour
    change = True
    while change:
        change = False
        analyser()
        i = 0
        while i < len(el):
            if el[i][0] == "i" and (regle_pile(i) or (GARDE and regle_garde(i)) or regle_const128(i) or regle_constante(i)
                                    or regle_relecture(i) or regle_copie(i) or regle_echange(i)):
                change = True
                el = [e for e in el if e[0] != "x"]
                continue
            i += 1
    return [op if g in ("e", "d") else "    " + op + (" " + ",".join(args) if args else "") for g, op, args, _ in el]


# ------------------------------------------------------------------------------------------------ quits rangés
# Un tableau de quits ou de logiques range 32 éléments par mot. Le compilateur traduit t[i] en
#   (@e[base + (i >> 5)] >> ((i & 31) * 2)) & 3
# et t[i] = v en lecture du mot, remplacement du quit, écriture. Avec les optimisations, ces formes deviennent les
# instructions quaternaires LDQ et STQ, quand l'indice est simple : un nombre, une variable, ou a + b, a - b, a × b de
# ceux-là (le même indice, écrit pareil, à chaque place) ; vtxc fait exactement le même test. Calculer l'indice une
# seule fois au lieu de deux ne change rien : il n'appelle pas de fonction.
def meme_borne(a, b):
    """Deux bornes de boucle égales pour la fusion : le même nombre, ou la même variable (la ligne n'y compte pas)."""
    return a[0] == b[0] and a[0] in ("nombre", "var") and a[1] == b[1]


def indice_simple(x):
    feuille = lambda y: y[0] in ("nombre", "var")
    return feuille(x) or (x[0] == "bin" and x[1] in ("+", "-", "*") and feuille(x[2]) and feuille(x[3]))


def motif_place(et, adr, dec):
    """(étage, base, indice) si adr est base + (i >> 5) (ou i >> 5) et dec (i & 31) * 2, avec le même indice simple."""
    if not (dec[0] == "bin" and dec[1] == "*" and dec[3] == ("nombre", 2) and dec[2][0] == "bin" and dec[2][1] == "&"
            and dec[2][3] == ("nombre", QPM - 1)):
        return None
    idx = dec[2][2]
    if not indice_simple(idx):
        return None
    if adr[0] == "bin" and adr[1] == ">>" and adr[2] == idx and adr[3] == ("nombre", QSH):
        return et, 0, idx
    if (adr[0] == "bin" and adr[1] == "+" and adr[2][0] == "nombre" and adr[3][0] == "bin" and adr[3][1] == ">>"
            and adr[3][2] == idx and adr[3][3] == ("nombre", QSH)):
        return et, adr[2][1], idx
    return None


def motif_quit(e):
    """(étage, base, indice) si e est la lecture d'un quit rangé, sinon None."""
    if not (e[0] == "bin" and e[1] == "&" and e[3] == ("nombre", 3) and e[2][0] == "bin" and e[2][1] == ">>"):
        return None
    lu, dec = e[2][2], e[2][3]
    if not (lu[0] == "lire" and len(lu) >= 3 and isinstance(lu[1], int)):
        return None
    return motif_place(lu[1], lu[2], dec)


def motif_ecriture_quit(s):
    """(étage, base, indice, valeur) si s est l'écriture d'un quit rangé, sinon None."""
    et, adr, nv = s[1], s[2], s[3]
    if nv[0] == "appel" and nv[1] == "__large":
        nv = nv[2][0]
    if not (isinstance(et, int) and nv[0] == "bin" and nv[1] == "|" and nv[2][0] == "bin" and nv[2][1] == "&"
            and nv[3][0] == "bin" and nv[3][1] == "<<"):
        return None
    lu, garde, mis = nv[2][2], nv[2][3], nv[3]
    if not (lu[0] == "lire" and lu[1] == et and garde[0] == "non" and garde[1][0] == "bin" and garde[1][1] == "<<"
            and garde[1][2] == ("nombre", 3) and mis[2][0] == "bin" and mis[2][1] == "&" and mis[2][3] == ("nombre", 3)):
        return None
    q = motif_place(et, adr, garde[1][3])
    if q is None or motif_place(et, lu[2], garde[1][3]) != q or motif_place(et, adr, mis[3]) != q:
        return None
    return q + (mis[2][2],)

class Generateur:
    """Génère l'assembleur du SPU-64. Registres : R0 vaut 0 ; R1 à R8 pour le calcul ; R9 à R12 pour les variables les
    plus utilisées ; R13 le cadre ; R14 la pile. Une valeur de deux mots (entier_petuar, flottant_petuar) est dans R1:R4
    (le mot bas d'abord), le deuxième opérande dans R2:R5. Les adresses sont longues : étage (bits 63-62), fréquence
    (47-24), #RRGGBB (23-0) ; @e[a] place a à l'étage e (ETG), @[a] prend l'adresse telle quelle."""

    def __init__(self, fonctions, optim=True, blobs=None, reserve=None):
        self.structs, self.types_champs, self.textes = {}, {}, {}
        self.regs = {}
        self.optim = optim
        self.blobs = blobs or []
        self.fonctions = {}
        self.reserve = reserve or {}
        self.a_generer = []
        for f in fonctions:
            if f.nom in self.fonctions or f.nom in INTEGRES:
                raise VtxError(f"ligne {f.ligne} : fonction « {f.nom} » déjà définie")
            self.fonctions[f.nom] = f
        if "principal" not in self.fonctions:
            raise VtxError("la fonction « principal » est absente")
        if self.fonctions["principal"].params:
            raise VtxError("la fonction « principal » ne prend aucun paramètre")
        self.sortie, self.n = [], 0
        self.vtypes, self.vhaut = {}, {}
        # l'expansion en ligne : les fonctions qui peuvent être recopiées, et celles en cours de recopie
        self.enligne, self.pile_enligne = {}, []
        self.retour_final = False
        self.pures = {}
        if ENLIGNE and optim:
            for g in list(self.fonctions.values()) + list(self.reserve.values()):
                c = el_candidat(g)
                if c is not None:
                    self.enligne[g.nom] = (g, c)
            # les fonctions pures (retour E, sans appel ni division) ; vrai si E lit la mémoire
            for nom, (g, c) in self.enligne.items():
                if c[0] == "retour" and c[2]:
                    k = el_classe(c[1], {})
                    if k:
                        self.pures[nom] = k == 1
            # un corps « sans écriture » : ses seuls appels sont des appels de fonctions pures
            for nom, (g, c) in self.enligne.items():
                if not c[2]:
                    c[2] = el_parcourir(c[1], lambda n: n[0] != "appel" or n[1] in self.pures)

    def recopier(self, e, instruction):
        """L'appel e recopié en ligne, s'il peut l'être (voir ENLIGNE) ; False sinon. Une fonction dont le corps est une
        instruction est recopiée à la place d'un appel écrit comme instruction (instruction vrai), une fonction
        « retour E » à la place d'un appel dans une expression (instruction faux)."""
        nom, args = e[1], e[2]
        x = self.enligne.get(nom)
        if x is None or nom in self.pile_enligne or len(self.pile_enligne) >= ENLIGNE_PROFONDEUR:
            return False
        f, (genre, corps, sans_appel, usages) = x
        if len(args) != len(f.params) or (genre == "instr") != instruction:
            return False
        for a, p, t in zip(args, f.params, f.ptypes):
            if self.typ(a) != t:
                return False
            if el_atome(a):
                continue
            k = el_classe(a, self.pures) if usages[p] <= 1 else 0
            if k == 0 or (k == 1 and not sans_appel):
                return False
        c = el_remplacer(corps, dict(zip(f.params, args)))
        self.pile_enligne.append(nom)
        if genre == "retour":
            self.expr(c, f.rtype)
        else:
            self.instr(c, False)
        self.pile_enligne.pop()
        return True

    def emettre(self, texte):
        self.sortie.append("    " + texte)

    def etiquette(self, nom):
        self.sortie.append(nom + ":")

    def nouvelle(self, base):
        self.n += 1
        return f"{base}{self.n}"

    def generer(self):
        if not ENTIER_LARGE:
            self.sortie.append("; dunon : l'entier a 64 bits")   # lu par lugus_asm (0.833)
        self.sortie.append("; programme généré par vtx128 0.5 pour Lugus (le SPU-128)")
        self.charger("R14", STACK_TOP)
        # le brin : le code, les textes écrits et les données du programme sont de l'ADN (fixés) : une écriture dessus
        # arrête la machine au lieu de corrompre le programme
        self.emettre("LDI R2,FIN_CODE")
        self.emettre("MARQUE R0,R2,#1")
        self.emettre("CALL F_principal")
        self.emettre("HALT")
        for f in list(self.fonctions.values()):
            self.fonction(f)
        while self.a_generer:
            self.fonction(self.a_generer.pop(0))
        if getattr(self, "trampoline", 0):
            # l'appel par valeur : la cible dans R1 ; PUSH R1 puis RET y saute, l'adresse de retour de l'appelant restant
            # en place (la cible voit la pile d'un appel ordinaire)
            for k in sorted(getattr(self, "tramp_promis", ())):
                # LDIS R15 porte la promesse (R15 ne sert à rien d'autre ici) : PUSH R1 puis RET, comme __appeler
                self.etiquette(f"F___appeler_{NIVEAUX_TOUCHE[k]}")
                self.emettre(f"LDIS R15,#{k}")
                self.emettre("PUSH R1")
                self.emettre("RET")
            self.etiquette("F___appeler")
            self.emettre("PUSH R1")
            self.emettre("RET")
            if not getattr(self, "appel_libre", False):
                # 0.6y : rien n'appelle __appeler lui-même (des appels promis seulement, ou des fonctions passées sans
                # appel) : la table l'appelle, pour qu'il soit une molécule à lui et ne se fonde pas dans sa voisine
                self.emettre("CALL F___appeler")
            # puis, jamais jouée, une table d'appels : chaque fonction passée en valeur y est la cible d'un CALL (le découpage
            # de l'ADN en fait une molécule, la carte et Gobannos la voient, et le juge sait où mène le trampoline)
            for f in list(self.fonctions.values()):
                if getattr(f, "reference", False):
                    self.emettre(f"CALL F_{f.nom}")
        for i, (et, adr, vals) in enumerate(self.blobs):
            self.etiquette(f"DONNEES{i}")
            for k in range(0, len(vals), 8):
                self.emettre(".mot " + ",".join(str(v) for v in vals[k:k + 8]))
        for texte, n in sorted(self.textes.items(), key=lambda x: x[1]):
            self.etiquette(f"TEXTE{n}")                 # longueur, puis un caractère par mot (numéro Unicode)
            vals = [len(texte)] + [ord(c) for c in texte]
            for k in range(0, len(vals), 8):
                self.emettre(".mot " + ",".join(str(v) for v in vals[k:k + 8]))
        self.etiquette("FIN_CODE")
        return "\n".join(self.sortie) + "\n"

    def fonctions_du_programme(self):
        return {n for n, f in self.fonctions.items() if getattr(f, "origine", "") != "prélude"}

    def signature(self, nom, ligne):
        """Fonction appelée : définie, ou prise dans le prélude à la demande."""
        if nom in self.fonctions:
            return self.fonctions[nom]
        if nom in self.reserve:
            f = self.reserve.pop(nom)
            self.fonctions[nom] = f
            self.a_generer.append(f)
            return f
        raise VtxError(f"ligne {ligne} : fonction « {nom} » inconnue")

    # ---------------------------------------------------------------- types
    def joindre(self, a, b, ligne, op):
        """Le type commun de deux opérandes : l'entier_32 s'élargit en entier, un entier en flottant, le flottant_32
        en flottant ; les types de 128 bits accueillent ceux qui tiennent en eux sans perte."""
        if a == b:
            return a
        s = {a, b}
        if "x" in s:
            if s <= {"x", "e", "i", "l", "f", "s"}:
                return "x"
            raise VtxError(f"ligne {ligne} : « {op} » mélange un {NOM_TYPE[a]} et un {NOM_TYPE[b]} : convertissez avec "
                           f"flottant_petuar()")
        if "w" in s:
            if s <= {"w", "e", "i", "l"}:
                return "w"
            raise VtxError(f"ligne {ligne} : « {op} » mélange un {NOM_TYPE[a]} et un {NOM_TYPE[b]} : convertissez avec "
                           f"entier_petuar()")
        if s <= {"e", "i"}:
            return "e"
        if "l" in s and s <= {"e", "i", "l"}:
            return "l"                       # 0.859n : avec un entier_64, le calcul coupe à 64 bits
        if "f" in s and s <= {"f", "e", "i", "l", "s"}:
            return "f"
        if "s" in s and s <= {"s", "e", "i", "l"}:
            return "s"
        raise VtxError(f"ligne {ligne} : « {op} » mélange un {NOM_TYPE[a]} et un {NOM_TYPE[b]}")

    def typ(self, e):
        g = e[0]
        if g == "non_log" and self.typ(e[1]) == "q":
            raise VtxError(f"ligne {ligne_de(e)} : « ! » ne s'applique pas à un logique : utilisez non4() ou anti()")
        if g == "appelv":
            tv = self.typ(e[1])
            return sig_parts(sig_norm(tv))[1] if est_sig(tv) else "e"
        if g in ("nombre", "etiq", "lire", "non_log", "blit", "fref"):
            return "e"
        if g == "fnombre":
            return "f"
        if g == "snombre":
            return "s"
        if g == "inombre":
            return "i"
        if g == "wnombre":
            return "w"
        if g == "xnombre":
            return "x"
        if g == "pnombre":
            return "p"
        if g in ("champ", "champ_ref") and isinstance(e[2], str) and self.typ(e[1]) == "p":
            if e[2] not in CHAMPS_POINT:
                raise VtxError(f"ligne {ligne_de(e)} : un point a les champs r, v, b, etat, reflet, lumiere, transparence, "
                               f"profondeur et rugosite (pas « {e[2]} »)")
            return "q" if e[2] == "etat" else "e"
        if g == "qnombre":
            return "q"
        if g == "var":
            if e[1] not in self.vtypes:
                raise VtxError(f"ligne {e[2]} : variable « {e[1]} » inconnue")
            return self.vtypes[e[1]]
        if g in ("nouveau_de", "construire"):
            return "r:" + e[1]
        if g == "champ_ref" or (g == "champ" and est_ref(self.typ(e[1]))):
            return self.champ_de(e)[2]
        if g in ("champ", "quit"):
            if self.typ(e[1]) not in ENTIERS:
                raise VtxError(f"ligne {ligne_de(e)} : les champs et les quits s'appliquent à un entier")
            return "e"
        if g == "non":
            t = self.typ(e[1])
            if t == "p":
                raise VtxError(f"ligne {ligne_de(e)} : « ~ » ne s'applique pas à un point : utilisez antipoint()")
            if t in FLOTTANTS:
                raise VtxError(f"ligne {ligne_de(e)} : « ~ » ne s'applique pas à un flottant")
            if t == "q":
                raise VtxError(f"ligne {ligne_de(e)} : « ~ » ne s'applique pas à un logique : utilisez non4() ou anti()")
            return t
        if g == "bin":
            op, ta, tb, l = e[1], self.typ(e[2]), self.typ(e[3]), ligne_de(e)
            if est_ref(ta) or est_ref(tb):
                nul_a, nul_b = e[2] == ("nombre", 0), e[3] == ("nombre", 0)
                if op in ("==", "!=") and (ta == tb or (est_ref(ta) and nul_b) or (est_ref(tb) and nul_a)):
                    return "e"
                raise VtxError(f"ligne {l} : « {op} » ne s'applique pas à une {NOM_TYPE[ta if est_ref(ta) else tb]} : "
                               f"comparez seulement (== ou !=) à une référence de même structure ou à nul")
            if "p" in (ta, tb):
                if op in ("==", "!=") and ta == tb:
                    return "e"
                raise VtxError(f"ligne {l} : « {op} » ne s'applique pas à un point (seulement == et != entre deux points ; "
                               f"voir melanger(), antipoint(), bits())")
            if "q" in (ta, tb):
                if op in ("==", "!=") and (ta == tb or e[2][0] == "blit" or e[3][0] == "blit"):
                    return "e"
                if op in ("==", "!=", "&&", "||"):
                    raise VtxError(f"ligne {l} : « {op} » entre un logique et un {NOM_TYPE[ta if ta != 'q' else tb]} : "
                                   f"utilisez logique() ou entier()" if ta != tb else
                                   f"ligne {l} : « {op} » sur des logiques : utilisez et4(), ou4(), fusion()")
                raise VtxError(f"ligne {l} : « {op} » ne s'applique pas à un logique : utilisez et4(), ou4(), non4(), anti(), "
                               f"fusion(), consensus()")
            if op in ("&&", "||") or op in COMPARAISONS or op in SIGNEES_COMP:
                self.joindre(ta, tb, l, op)
                return "e"
            if op in ARITH:
                t = self.joindre(ta, tb, l, op)
                if t in FLOTTANTS and op == "%":
                    raise VtxError(f"ligne {l} : le reste « % » n'est pas défini pour les flottants")
                return t
            if op in BITS_OPS:
                t = self.joindre(ta, tb, l, op)
                if t in FLOTTANTS:
                    raise VtxError(f"ligne {l} : « {op} » ne s'applique pas à un flottant (voir bits())")
                return t
            if op in ("<<", ">>"):
                if ta in FLOTTANTS or tb not in ENTIERS:
                    raise VtxError(f"ligne {l} : décalage d'un entier par un entier seulement")
                return ta
            if op in ("./", ".%", ".>>"):
                t = ta if op == ".>>" else self.joindre(ta, tb, l, op)
                if t not in ENTIERS or tb not in ENTIERS:
                    raise VtxError(f"ligne {l} : « {op} » (signé) s'applique aux entiers seulement")
                return t
            if ta not in ENTIERS or tb not in ENTIERS:
                raise VtxError(f"ligne {l} : « {op} » s'applique aux entiers seulement")
            return "e"
        if g == "appel":
            nom = e[1]
            if nom in OPS_LOGIQUES:
                ts = ["q" if a[0] == "blit" else self.typ(a) for a in e[2]]
                if len(ts) != OPS_LOGIQUES[nom]:
                    raise VtxError(f"ligne {e[3]} : « {nom} » attend {OPS_LOGIQUES[nom]} argument(s)")
                if any(t not in ("q", "e") for t in ts) or len(set(ts)) != 1:
                    raise VtxError(f"ligne {e[3]} : « {nom} » prend des logiques, ou des entiers qui rangent 32 logiques "
                                   f"(un par quit), sans mélange")
                return ts[0]
            if nom in ("logique", "comme_logique"):
                return "q"
            if nom == "__code_logique":
                return "e"
            if nom in ("racine", "bits") and len(e[2]) == 1:
                t0 = self.typ(e[2][0])
                if t0 == "x":
                    return "x" if nom == "racine" else "w"      # bits(x) : les deux mots, comme un entier_petuar
                if t0 == "p" and nom == "bits":
                    return "w"
                if nom == "racine":
                    return "s" if t0 == "s" else "f"
                return "e"
            ng = self.generique(e)
            if ng is not None:
                f0 = self.fonctions.get(ng) or self.reserve.get(ng)
                return f0.rtype or "e"
            if nom in MATHS_128 and any(self.typ(a) == "x" for a in e[2]):
                return "x"
            if nom == "entier_64":
                return "l" if ENTIER_LARGE and not COMPAT_64 else "e"
            if nom == "__resoudre" and len(e[2]) == 1:
                return self.typ(e[2][0])         # 0.859n : la cible d'un appel par valeur, telle quelle
            if nom in RETOURS:
                return RETOURS[nom]
            if nom in INTEGRES:
                return "e"
            if nom in SURCHARGES:
                ts = [self.typ(a) for a in e[2]]
                if any(t in ("f", "s", "i", "l", "w", "x") for t in ts):
                    t = ts[0]
                    for x in ts[1:]:
                        t = self.joindre(t, x, e[3], nom)
                    return t
            if nom in self.fonctions:
                return self.fonctions[nom].rtype
            if nom in self.reserve:
                return self.reserve[nom].rtype
            raise VtxError(f"ligne {e[3]} : fonction « {nom} » inconnue")
        raise VtxError(f"expression inconnue : {g}")

    def champ_de(self, e):
        """(structure, position, type) du champ e = ("champ_ref" ou "champ", référence, nom, …)."""
        t = self.typ(e[1])
        if not est_ref(t):
            raise VtxError(f"ligne {ligne_de(e)} : « .{e[2]} » : il faut une référence à une structure, pas un {NOM_TYPE[t]}")
        st = t[2:]
        if e[2] not in self.structs.get(st, []):
            raise VtxError(f"ligne {ligne_de(e)} : champ inconnu « {e[2]} » dans la structure {st}")
        return st, self.structs[st].index(e[2]), self.types_champs.get(st, {}).get(e[2], "e")

    def conv(self, t, voulu, ligne, e=None):
        """Conversion implicite du résultat (R1, ou R1:R4) de t vers voulu."""
        if t == voulu:
            return
        # 0.6w bis : une valeur de fonction est un entier ; un entier se déclare fonction (une promesse), et une fonction
        # passe là où va un entier ; deux types de fonction différents ne se mélangent pas
        if est_sig(voulu) and t == "e" and sig_promesse(voulu) < 3:
            # 0.6y : un entier ne dit pas ce que touche la fonction qu'il désigne : il ne va pas là où l'on a promis
            raise VtxError(f"ligne {ligne} : un entier ne va pas là où l'on attend {nom_sig(voulu)} : seule une "
                           f"fonction qui le promet y va")
        if est_sig(voulu) and (t == "e" or (est_sig(t) and sig_base(sig_norm(t)) == sig_base(sig_norm(voulu))
                                            and sig_promesse(t) <= sig_promesse(voulu))):
            return
        if est_sig(t) and voulu == "e":
            return
        if est_sig(voulu) and est_sig(t) and sig_base(sig_norm(t)) == sig_base(sig_norm(voulu)):
            raise VtxError(f"ligne {ligne} : une valeur de type {nom_sig(t)} ne va pas là où l'on attend "
                           f"{nom_sig(voulu)} : elle promet moins")
        if est_sig(voulu) or est_sig(t):
            raise VtxError(f"ligne {ligne} : une valeur de type {nom_sig(t) if est_sig(t) else NOM_TYPE[t]} ne va pas "
                           f"là où l'on attend {nom_sig(voulu) if est_sig(voulu) else NOM_TYPE[voulu]}")
        if voulu == "e" and t in ("i", "l"):
            return                                   # l'entier_32 (l'entier_64) est déjà rangé sans signe
        if voulu == "l" and t == "i":
            return
        if voulu == "l" and t == "e":
            self.emettre("ZEXT.64 R1,R1")            # 0.859n : un entier rangé dans un entier_64 : coupé à 64 bits
            return
        if voulu == "f" and t in ENTIERS:
            self.emettre("ITOF R1,R1")
        elif voulu == "f" and t == "s":
            self.emettre("STOF R1,R1")
        elif voulu == "s" and t in ENTIERS:
            self.emettre("ITOF R1,R1")
            self.emettre("FTOS R1,R1")
        elif voulu == "l" and t in ("f", "s"):
            raise VtxError(f"ligne {ligne} : conversion implicite impossible de {NOM_TYPE[t]} vers entier_64 : "
                           f"utilisez entier_64()")
        elif voulu == "w" and t in ENTIERS:
            return                                   # l'entier de 64 bits est déjà étendu par des zéros
        elif voulu == "i" and t == "e" and e is not None and e[0] == "nombre" and e[1] <= MASK32:
            return                                   # un nombre écrit qui tient dans 32 bits
        else:
            raise VtxError(f"ligne {ligne} : conversion implicite impossible de {NOM_TYPE[t]} vers {NOM_TYPE[voulu]} : "
                           f"utilisez entier(), entier_32(), flottant(), flottant_32(), entier_petuar(), "
                           f"flottant_petuar() ou logique()")

    def charger_l(self, reg, v):
        """Une constante de 128 bits : celle de 64 bits si elle y tient, LDIS sur 128 bits si elle est un petit négatif,
        sinon LDI (les 64 bits bas) puis LDIH (les 64 bits hauts)."""
        v &= (1 << 128) - 1
        if v <= MASK64:
            self.charger(reg, v)
        elif v >= (1 << 128) - (1 << 31):
            self.emettre(f"LDIS.L {reg},#{v - (1 << 128)}")
        else:
            self.emettre(f"LDI {reg},{v & MASK64}")
            self.emettre(f"LDIH {reg},{v >> 64}")

    def valeur_sue(self):
        """0.848 : l'état d'une valeur sue (R1, un entier) : -1 inconnu, -2 faux, -3 variable, sinon vrai ; rendu dans R1"""
        li, lf, lv, fin = self.nouvelle("Lsuei"), self.nouvelle("Lsuef"), self.nouvelle("Lsuev"), self.nouvelle("Lsue")
        for v, lab in ((MASK, li), (MASK - 1, lf), (MASK - 2, lv)):
            self.charger("R2", v)
            self.emettre("CMP R1,R2")
            self.emettre(f"JZ {lab}")
        self.emettre("LDIS R1,#2")
        self.emettre(f"JMP {fin}")
        self.etiquette(li)
        self.emettre("LDIS R1,#0")
        self.emettre(f"JMP {fin}")
        self.etiquette(lf)
        self.emettre("LDIS R1,#1")
        self.emettre(f"JMP {fin}")
        self.etiquette(lv)
        self.emettre("LDIS R1,#3")
        self.etiquette(fin)

    def charger(self, reg, v):
        """Une constante de l'entier dans un registre : LDIS (32 bits signés), LDIU (32 bits sans signe) ou LDI (et LDIH
        pour les 64 bits hauts d'une constante de 128 bits : 0.833, l'entier par défaut a 128 bits)."""
        v &= MASK
        if v < 1 << 31:
            self.emettre(f"LDIS {reg},#{v}")
        elif v >= (MASK + 1) - (1 << 31):
            self.emettre(f"LDIS {reg},#{v - (MASK + 1)}")
        elif v <= MASK32:
            self.emettre(f"LDIU {reg},#{v}")
        elif v <= MASK64:
            self.emettre(f"LDI {reg},{v}")
        else:
            self.emettre(f"LDI {reg},{v & MASK64}")
            self.emettre(f"LDIH {reg},{v >> 64}")

    # ---------------------------------------------------------------- fonctions et variables
    def locales(self, instr, acc):
        for s in instr:
            if s[0] == "soit":
                # la variable d'une boucle « pour x dans t » se redéclare comme celle d'une boucle ordinaire
                acc.append((s[1], s[3], "pour" if len(s) > 5 and s[5] == "chaque" else "soit", s))
            elif s[0] == "pour":
                acc.append((s[1], s[5], "pour", s))
                vus = self.__dict__.setdefault("_corps_vus", set())
                copie = len(s) > 7 and s[7] == "copie"   # segments suivants : mêmes variables que le premier
                if id(s[4]) not in vus and not copie:    # les segments d'une boucle partagent le même corps
                    vus.add(id(s[4]))
                    self.locales(s[4], acc)
            elif s[0] == "bloc":
                self.locales(s[1], acc)
            elif s[0] == "segments":
                acc.append((f"__sa{s[7]}", s[5], "soit", ("soit", f"__sa{s[7]}", ("nombre", 0), s[5], "e")))
                acc.append((f"__sb{s[7]}", s[5], "soit", ("soit", f"__sb{s[7]}", ("nombre", 0), s[5], "e")))
                acc.append((s[1], s[5], "pour", s))
                self.locales(s[4], acc)
            elif s[0] == "accord":
                for mesure in s[2]:
                    for st, _n, _nom in mesure:
                        self.locales([st], acc)
            elif s[0] == "si":
                self.locales(s[2], acc)
                if s[3]:
                    self.locales(s[3], acc)
            elif s[0] == "tantque":
                self.locales(s[2], acc)

    def fonction(self, f):
        if getattr(f, "molecule", None) is not None:
            f.molecule.vtypes = self.vtypes = {}
        debut = len(self.sortie)
        self._corps_vus = set()
        self.f, self.vars = f, {}
        self.vtypes = f.molecule.vtypes if getattr(f, "molecule", None) is not None else {}
        self.vhaut = {}
        self.boucles = []
        o = 2
        for p, t in reversed(list(zip(f.params, f.ptypes))):
            if p in self.vars:
                raise VtxError(f"ligne {f.ligne} : paramètre « {p} » en double")
            if t in LARGES2:
                self.vhaut[p], self.vars[p] = o, o + 1         # le mot k est à vars - k
                o += 2
            else:
                self.vars[p] = o
                o += 1
            self.vtypes[p] = t
        loc = []
        self.locales(f.corps, loc)
        kinds, nl = {}, 0
        for nom, l, kind, st in loc:
            chaque = st[0] == "soit"
            if nom in self.vars:
                if kinds.get(nom) == "pour" and kind == "pour":
                    t2 = (st[4] or self.typ(st[2])) if chaque else "e"
                    if t2 != self.vtypes.get(nom, "e"):
                        raise VtxError(f"ligne {l} : la variable de boucle « {nom} » change de type : donnez-lui un autre nom")
                    continue
                raise VtxError(f"ligne {l} : variable « {nom} » déjà déclarée")
            kinds[nom] = kind
            if kind == "pour":
                # la variable d'un « pour x dans t » a le type de ses valeurs (flottant pour un tableau de flottants)
                t = (st[4] or self.typ(st[2])) if chaque else "e"
            else:
                t = st[4] if len(st) > 4 and st[4] else self.typ(st[2])
            self.vtypes[nom] = t
            nl += 1
            self.vars[nom] = -nl
            if t in LARGES2:
                nl += 1
                self.vhaut[nom] = -nl
        # les variables en registres (voir REGISTRES) : par usages pondérés, à égalité la plus haute dans le cadre
        self.regs = {}
        if REGISTRES and self.optim and not sans_registres(f.corps):
            sc = {}
            compter_usages(f.corps, 0, sc)
            cand = [n for n in self.vars if sc.get(n, 0) >= 16 and self.vtypes.get(n, "e") not in LARGES2 and not n.startswith("__q")]
            cand.sort(key=lambda n: (-sc[n], -self.vars[n]))
            if VIBRATIONS:
                self.regs = colorier(cand, periodes(f.corps, f.params, set(cand)), REGS_VARIABLES)
            else:
                for k, n in enumerate(cand[:len(REGS_VARIABLES)]):
                    self.regs[n] = REGS_VARIABLES[k]
        gardes = sorted(set(self.regs.values()))
        if REGISTRES and self.optim and appelle_pile(f.corps):
            gardes = list(REGS_VARIABLES)
        if o > 1 << 20 or nl + len(gardes) > 1 << 20:
            raise VtxError(f"ligne {f.ligne} : trop de paramètres ou de variables")
        self.etiquette(f"F_{f.nom}")
        self.emettre(f".fonction {f.nom} {getattr(f, 'origine', '') or '-'}")
        for nom, off in self.vars.items():
            t = self.vtypes.get(nom, "e")
            self.emettre(f".var {nom} {off} {t} {self.vhaut.get(nom, 0)}")
        self.emettre("PUSH R13")
        self.emettre("MOV R13,R14")
        if nl + len(gardes):
            self.emettre(f"SUBI R14,R14,#{nl + len(gardes)}")
        # les registres gardés dans des cases cachées, puis les paramètres en registres chargés
        for k, r in enumerate(gardes):
            self.emettre(f"STF R{r},#{-(nl + 1 + k)}")
        for n, r in sorted(self.regs.items(), key=lambda x: x[1]):
            if self.vars[n] > 0:
                self.emettre(f"LDF R{r},#{self.vars[n]}")
        self.fin = f"F_{f.nom}_fin"
        # un « retour » en dernière instruction du corps arrive à la fin sans saut, et la fin n'a pas à rendre 0
        final = self.optim and bool(f.corps) and f.corps[-1][0] == "retour"
        for k, s in enumerate(f.corps):
            self.retour_final = final and k == len(f.corps) - 1
            self.instr(s)
        self.retour_final = False
        if not final:
            self.emettre("LDIS R1,#0")
            if f.rtype in LARGES2:
                self.emettre("LDIS R4,#0")
        self.etiquette(self.fin)
        for k, r in enumerate(gardes):
            self.emettre(f"LDF R{r},#{-(nl + 1 + k)}")
        self.emettre("MOV R14,R13")
        self.emettre("POP R13")
        self.emettre("RET")
        # l'épissage (voir EPISSAGE) : pas au pas à pas, ni dans __init (ses copies gardent des registres au-delà d'une
        # étiquette), ni avec des accords, des segments ou une hypothèse
        if EPISSAGE and REGISTRES and self.optim and f.nom != "__init" and not sans_registres(f.corps):
            self.sortie[debut:] = epissage(self.sortie[debut:])

    def variable(self, nom, ligne):
        if nom not in self.vars:
            raise VtxError(f"ligne {ligne} : variable « {nom} » inconnue")
        return self.vars[nom]

    def ranger(self, nom, t, ligne):
        off = self.variable(nom, ligne)
        if nom in self.regs:
            self.emettre(f"MOV R{self.regs[nom]},R1")
            return
        self.emettre(f"STF R1,#{off}")
        if t in LARGES2:
            self.emettre(f"STF R4,#{off - 1}")

    # ---------------------------------------------------------------- mémoire
    def adresse(self, et, adr):
        """Calcule l'adresse longue de @et[adr] : rend (registre, décalage) pour LD/ST registre,#décalage. et : un
        étage (0 à 3), None (@[adr] : l'adresse telle quelle) ou une expression (@(x)[adr])."""
        if isinstance(et, int) and adr[0] == "nombre":
            v = (adr[1] & ~(3 << 62) & MASK64) | (et << 62)
            if et == 0 and v < 1 << 31:
                return "R0", v                       # l'étage 0 et une petite adresse : directement dans l'instruction
            self.charger("R1", v)
            return "R1", 0
        dec = 0
        if (isinstance(et, int) and adr[0] == "bin" and adr[1] == "+" and adr[2][0] == "nombre"
                and adr[2][1] < 1 << 31):
            dec, adr = adr[2][1], adr[3]             # base + indice : la base va dans l'instruction
        if et is None or isinstance(et, int):
            self.expr(adr, "e")
            if et is not None:
                self.emettre(f"ETG R1,R1,#{et}")
            return "R1", dec
        self.expr(adr, "e")
        self.emettre("PUSH R1")
        self.expr(et, "e")
        self.emettre("MOV R2,R1")
        self.emettre("POP R1")
        self.emettre("ETGX R1,R1,R2")
        return "R1", 0

    def lire_mem(self, et, adr):
        b = case_bornee(et, adr)
        if b:
            # 0.70 : t[i] vérifié en une instruction : LDT (la poignée, l'indice ; la ligne dans l'immédiat)
            ra, rb = self.deux_ops(b[0], b[1])
            self.emettre(f"LDT.64 R1,{ra},{rb},#{b[2]}")
            return
        r, dec = self.adresse(et, adr)
        self.emettre(f"LD R1,{r},#{dec}")

    def ecrire_mem(self, et, adr, val, ligne):
        """@et[adr] = val : l'adresse d'abord, puis la valeur (dans cet ordre, comme écrit)."""
        t = self.typ(val)
        if t in LARGES2:
            raise VtxError(f"ligne {ligne} : un {NOM_TYPE[t]} occupe deux mots : écrivez bas(x) et haut(x) séparément")
        if isinstance(et, int) and adr[0] == "nombre":
            self.expr(val)
            v = (adr[1] & ~(3 << 62) & MASK64) | (et << 62)
            if et == 0 and v < 1 << 31:
                self.emettre(f"ST R0,R1,#{v}")
                return
            self.charger("R2", v)
            self.emettre("ST R2,R1,#0")
            return
        b = case_bornee(et, adr)
        if b:
            # 0.70 : t[i] = v vérifié en une instruction : STT (la poignée, la valeur, l'indice ; la ligne)
            self.deux(b[0], b[1])
            self.emettre("PUSH R1")
            self.emettre("PUSH R2")
            self.expr(val)
            self.emettre("MOV R3,R1")
            self.emettre("POP R2")
            self.emettre("POP R1")
            self.emettre(f"STT.64 R1,R3,R2,#{b[2]}")
            return
        r, dec = self.adresse(et, adr)
        self.emettre("PUSH R1")
        self.expr(val)
        self.emettre("MOV R2,R1")
        self.emettre("POP R1")
        self.emettre(f"ST R1,R2,#{dec}")

    # ---------------------------------------------------------------- conditions
    def refuser_logique(self, e):
        if self.typ(e) == "q":
            raise VtxError(f"ligne {ligne_de(e)} : un logique a quatre valeurs et ne sert pas de condition : utilisez "
                           f"« selon », ou comparez (x == vrai)")

    def expr_bool(self, e):
        """Valeur de vérité dans R1 (non nulle = vrai) : un flottant est vrai s'il est un nombre non nul (zéro, inconnu
        et variable sont faux), un entier_petuar s'il n'est pas nul."""
        self.refuser_logique(e)
        if self.typ(e) == "p":
            raise VtxError(f"ligne {ligne_de(e)} : un point ne sert pas de condition : comparez-le, ou regardez son état (p.etat)")
        if self.typ(e) == "x":
            raise VtxError(f"ligne {ligne_de(e)} : un flottant_petuar a un état à quatre valeurs et ne sert pas de condition : "
                           f"comparez-le, ou utilisez « selon etat(x) »")
        t = self.expr(e)
        if t == "f":
            self.charger("R2", (1 << 62) - 1)
            self.emettre("AND R1,R1,R2")
        elif t == "s":
            self.charger("R2", (1 << 30) - 1)
            self.emettre("AND R1,R1,R2")
        elif t == "w":
            # vrai s'il n'est pas nul : les 64 bits hauts repliés sur les bas (la condition se teste sur 64 bits)
            self.emettre("LDIS R2,#64")
            self.emettre("SHR.L R2,R1,R2")
            self.emettre("OR R1,R1,R2")

    def comparer_entiers(self, op, a, b, faux, lab):
        """Compare deux entiers (entier ou entier_32) et saute à lab si la comparaison est vraie (ou fausse, avec faux).
        Les comparaisons signées (.< .<= .> .>=) basculent le bit de signe (63, ou 31 pour l'entier_32)."""
        signe = op in SIGNEES_COMP
        o = op[1:] if signe else op
        t = self.joindre(self.typ(a), self.typ(b), ligne_de(a) or ligne_de(b), op)
        if self.optim and not signe and o in ("==", "!=", "<", ">=") and b[0] in ("nombre", "inombre") and b[1] < 1 << 31:
            # comparaison à une petite constante : CMPI (a - constante), sans charger la constante
            ra = self.reg_var(a)
            if ra is None:
                self.expr(a, "e")
                ra = "R1"
            self.emettre(f"CMPI {ra},#{b[1]}")
            self.emettre(f"{(COMP_FAUX if faux else COMPARAISONS)[o][1]} {lab}")
            return
        ra, rb = self.deux_ops(a, b)
        if signe:
            self.charger("R8", 1 << 31 if t == "i" else 1 << 63 if t == "l" else SIGNE)
            self.emettre(f"XOR R6,{ra},R8")
            self.emettre(f"XOR R7,{rb},R8")
            ra, rb = "R6", "R7"
        regs, jmp = (COMP_FAUX if faux else COMPARAISONS)[o]
        self.emettre(f"CMP {self.regs_comp(regs, ra, rb)}")
        self.emettre(f"{jmp} {lab}")

    def saut_faux(self, e, lab):
        """Saute à lab si la condition est fausse, sans fabriquer de booléen."""
        self.refuser_logique(e)
        comp = e[0] == "bin" and (e[1] in COMP_FAUX or e[1] in SIGNEES_COMP)
        if not self.optim:
            self.expr_bool(e)
            self.emettre("CMP R1,R0")
            self.emettre(f"JZ {lab}")
        elif comp and e[1] in COMP_FAUX and ("q" in (self.typ(e[2]), self.typ(e[3]))
                                            or est_ref(self.typ(e[2])) or est_ref(self.typ(e[3]))):
            regs, jmp = COMP_FAUX[e[1]]
            ta, tb = self.typ(e[2]), self.typ(e[3])
            self.paire(e[2], e[3], "q" if "q" in (ta, tb) else (ta if est_ref(ta) else tb))
            self.emettre(f"CMP {regs}")
            self.emettre(f"{jmp} {lab}")
        elif comp and self.joindre(self.typ(e[2]), self.typ(e[3]), ligne_de(e), e[1]) in ENTIERS:
            self.comparer_entiers(e[1], e[2], e[3], True, lab)
        elif e[0] == "bin" and e[1] == "&&":
            self.saut_faux(e[2], lab)
            self.saut_faux(e[3], lab)
        elif e[0] == "bin" and e[1] == "||":
            lb, lt = self.nouvelle("Lou"), self.nouvelle("Lvrai")
            self.saut_faux(e[2], lb)
            self.emettre(f"JMP {lt}")
            self.etiquette(lb)
            self.saut_faux(e[3], lab)
            self.etiquette(lt)
        elif e[0] == "non_log":
            lc = self.nouvelle("Lnon")
            self.saut_faux(e[1], lc)
            self.emettre(f"JMP {lab}")
            self.etiquette(lc)
        else:
            self.expr_bool(e)
            self.emettre("CMP R1,R0")
            self.emettre(f"JZ {lab}")

    # ---------------------------------------------------------------- instructions
    def marque(self, s):
        """Directive de débogage : début de l'instruction source s (ignorée par l'assembleur)."""
        l = ligne_instr(s)
        if l:
            self.emettre(f".ligne {l}")

    def instr(self, s, marquer=True):
        if marquer:
            self.marque(s)
        g = s[0]
        if g in ("soit", "affecter") and self.optim and s[1] in self.regs and self.vtypes.get(s[1]) == "e":
            x = s[2]
            if (x[0] == "bin" and x[1] in BINAIRES and self.typ(x) == "e" and self.typ(x[2]) == "e"
                    and self.typ(x[3]) == "e"):
                # x = a op b, x en registre : le calcul va directement dans le registre de x
                self.variable(s[1], s[3])
                rt = f"R{self.regs[s[1]]}"
                if (x[1] in ("+", "-") and x[2][0] == "var" and x[2][1] == s[1] and x[3][0] == "nombre"
                        and x[3][1] < 1 << 31):
                    self.emettre(f"{'ADDI' if x[1] == '+' else 'SUBI'} {rt},{rt},#{x[3][1]}")
                    return
                ra, rb = self.deux_ops(x[2], x[3])
                self.emettre(f"{BINAIRES[x[1]]} {rt},{ra},{rb}")
                return
        if g == "soit" and s[1].startswith("__selon") and self.vtypes[s[1]] == "q" and self.typ(s[2]) == "e":
            # 0.848 : la valeur sue : « selon » sur un entier (la réponse d'un service) : -1 inconnu, -2 faux,
            # -3 variable, toute autre valeur vrai (le nombre lui-même est la réponse)
            self.expr(s[2])
            self.valeur_sue()
            self.ranger(s[1], "q", s[3])
        elif g == "soit":
            t = self.vtypes[s[1]]
            if est_ref(t) and len(s) > 4 and s[4] == t and s[2][0] in ("var", "appel") and self.typ(s[2]) == "e":
                # soit x: Structure = entier : la déclaration explicite vaut conversion (la racine d'une mémoire
                # rechargée, par exemple)
                self.expr(s[2])
            else:
                self.expr(s[2], t)
            self.ranger(s[1], t, s[3])
        elif g == "affecter":
            self.variable(s[1], s[3])
            t = self.vtypes[s[1]]
            self.expr(s[2], t)
            self.ranger(s[1], t, s[3])
        elif g == "ecrire_champ":
            _st, pos, t = self.champ_de(("champ_ref", s[1], s[2], s[4]))
            if t in LARGES2:
                raise VtxError(f"ligne {s[4]} : un champ ne peut pas contenir un {NOM_TYPE[t]}")
            self.expr(s[1])
            self.emettre("PUSH R1")
            self.expr(s[3], t)
            self.emettre("MOV R2,R1")
            self.emettre("POP R1")
            self.emettre(f"ST R1,R2,#{pos}")
        elif g == "ecrire":
            et = s[1]
            q = motif_ecriture_quit(s) if self.optim else None
            if q:
                # STQ : le quit i d'un tableau rangé reçoit la valeur, en une instruction
                et, base, idx, v = q
                self.deux(v, idx)
                b = base | (et << 62)
                if b:
                    self.charger("R3", b)
                self.emettre(f"STQ.L R1,{'R3' if b else 'R0'},R2")
            else:
                self.ecrire_mem(et, s[2], s[3], s[4])
        elif g == "si":
            sinon, fin = self.nouvelle("Lsinon"), self.nouvelle("Lfin")
            self.saut_faux(s[1], sinon)
            for x in s[2]:
                self.instr(x)
            if s[3] is not None:
                self.emettre(f"JMP {fin}")
            self.etiquette(sinon)
            if s[3] is not None:
                for x in s[3]:
                    self.instr(x)
                self.etiquette(fin)
        elif g == "tantque":
            haut, fin = self.nouvelle("Lhaut"), self.nouvelle("Lfin")
            self.etiquette(haut)
            self.saut_faux(s[1], fin)
            self.boucles.append((haut, fin))
            for x in s[2]:
                self.instr(x)
            self.boucles.pop()
            self.emettre(f"JMP {haut}")
            self.etiquette(fin)
        elif g == "pour":
            off = self.variable(s[1], s[5])
            reg = self.regs.get(s[1])
            haut, suite, fin = self.nouvelle("Lhaut"), self.nouvelle("Lsuite"), self.nouvelle("Lfin")
            self.expr(s[2], "e")
            self.emettre(f"MOV R{reg},R1" if reg else f"STF R1,#{off}")
            self.etiquette(haut)
            self.marque(s)
            self.saut_faux(("bin", "<", ("var", s[1], s[5]), s[3]), fin)
            self.boucles.append((suite, fin))
            for x in s[4]:
                self.instr(x)
            self.boucles.pop()
            self.etiquette(suite)
            pas = s[6] if len(s) > 6 else 1
            if reg:
                self.emettre(f"ADDI R{reg},R{reg},#{pas}")         # la variable de boucle en registre : un seul pas
            else:
                self.emettre(f"LDF R1,#{off}")
                self.emettre(f"ADDI R1,R1,#{pas}")
                self.emettre(f"STF R1,#{off}")
            self.emettre(f"JMP {haut}")
            self.etiquette(fin)
        elif g == "asm":
            self.sortie.extend(s[1])
        elif g == "bloc":
            for x in s[1]:
                self.instr(x)
        elif g == "segments":
            pre, _ = deplier_segments(s)
            for x in pre:
                self.instr(x)
            self.instr(("pour", s[1], ("var", f"__sa{s[7]}", s[5]), ("var", f"__sb{s[7]}", s[5]), s[4], s[5], 1))
        elif g == "accord":
            for k, mesure in enumerate(s[2], 1):
                for st, note, nom in mesure:
                    self.emettre(f".tache {s[1]} {k} {nom} {note}")
                    self.instr(st)
            self.emettre(f".accord_fin {s[1]}")
        elif g in ("arreter", "continuer"):
            if not self.boucles:
                raise VtxError(f"ligne {s[1]} : « {'arrêter' if g == 'arreter' else 'continuer'} » hors d'une boucle")
            self.emettre(f"JMP {self.boucles[-1][1 if g == 'arreter' else 0]}")
        elif g == "retour":
            if s[1] is None:
                self.emettre("LDIS R1,#0")
                if self.f.rtype in LARGES2:
                    self.emettre("LDIS R4,#0")
            else:
                self.expr(s[1], self.f.rtype)
            if not self.retour_final:
                self.emettre(f"JMP {self.fin}")
        else:
            if s[0] == "expr" and s[1][0] == "appel" and self.recopier(s[1], True):
                return
            self.expr(s[1])

    # ---------------------------------------------------------------- expressions
    def deux(self, a, b):
        """Évalue a dans R1 et b dans R2 (entiers) ; évite la pile quand b est une feuille."""
        self.paire(a, b, "e")

    def reg_var(self, e):
        """Le registre d'une variable entière qui vit en registre (« R9 »…), sinon None."""
        if self.optim and e[0] == "var" and e[1] in self.regs and self.vtypes.get(e[1]) in ENTIERS:
            return f"R{self.regs[e[1]]}"
        return None

    def deux_ops(self, a, b):
        """Les deux opérandes entiers d'une opération : un opérande en registre est lu sur place (aucune copie) ;
        rend les registres à utiliser (gauche, droite)."""
        ra, rb = self.reg_var(a), self.reg_var(b)
        if ra and rb:
            return ra, rb
        if ra:
            if self.optim and b[0] == "blit":
                self.charger("R2", b[2])
            elif self.optim and b[0] in ("nombre", "qnombre", "inombre"):
                self.charger("R2", b[1])
            elif self.optim and b[0] == "var" and self.vtypes.get(b[1]) in ENTIERS:
                self.emettre(f"LDF R2,#{self.variable(b[1], b[2])}")
            else:
                self.expr(b, "e")
                self.emettre("MOV R2,R1")
            return ra, "R2"
        if rb:
            self.expr(a, "e")
            return "R1", rb
        self.deux(a, b)
        return "R1", "R2"

    @staticmethod
    def regs_comp(regs, ra, rb):
        return ",".join(ra if r == "R1" else rb for r in regs.split(","))

    def paire(self, a, b, t):
        """Évalue a et b convertis au type t : R1 et R2, ou R1:R4 et R2:R5 (deux mots, le mot bas d'abord)."""
        self.expr(a, t)
        if t in LARGES2:
            self.emettre("PUSH R1")
            self.emettre("PUSH R4")
            self.expr(b, t)
            self.emettre("MOV R2,R1")
            self.emettre("MOV R5,R4")
            self.emettre("POP R4")
            self.emettre("POP R1")
            return
        if self.optim and b[0] == "blit" and t in ("e", "q"):
            self.charger("R2", b[2] if t == "e" else b[1])
        elif self.optim and b[0] in ("nombre", "qnombre") and t in ("e", "q"):
            self.charger("R2", b[1])
        elif self.optim and b[0] == "inombre" and t in ENTIERS:
            self.charger("R2", b[1])
        elif self.optim and b[0] == "fnombre" and t == "f":
            self.charger("R2", b[1])
        elif self.optim and b[0] == "snombre" and t == "s":
            self.charger("R2", b[1])
        elif self.optim and b[0] == "var" and self.vtypes.get(b[1]) == t:
            off = self.variable(b[1], b[2])
            self.emettre(f"MOV R2,R{self.regs[b[1]]}" if b[1] in self.regs else f"LDF R2,#{off}")
        else:
            self.emettre("PUSH R1")
            self.expr(b, t)
            self.emettre("MOV R2,R1")
            self.emettre("POP R1")

    def booleen(self, saut):
        """Écrit 1 dans R1 si le saut conditionnel `saut` (déjà émis vers l'étiquette rendue) est pris, sinon 0."""
        vrai, fin = self.nouvelle("Lvrai"), self.nouvelle("Lfin")
        saut(vrai)
        self.emettre("LDIS R1,#0")
        self.emettre(f"JMP {fin}")
        self.etiquette(vrai)
        self.emettre("LDIS R1,#1")
        self.etiquette(fin)

    def expr(self, e, voulu=None):
        """Émet e ; rend son type. Avec voulu, convertit le résultat."""
        if e[0] == "fref" and est_sig(voulu):
            # une fonction nommée là où l'on attend un type de fonction : sa signature doit être celle-là
            f = self.signature(e[1], e[2])
            kf = getattr(f, "touche", None)
            sf = faire_sig(f.ptypes, f.rtype or "e", kf)
            if sig_base(sig_norm(sf)) != sig_base(sig_norm(voulu)):
                raise VtxError(f"ligne {e[2]} : « {e[1]} » ne convient pas à {nom_sig(voulu)} : elle est "
                               f"{nom_sig(sig_base(sf))}")
            if (3 if kf is None else kf) > sig_promesse(voulu):
                dit = "elle ne promet rien" if kf is None else f"elle promet seulement « touche {NIVEAUX_TOUCHE[kf]} »"
                raise VtxError(f"ligne {e[2]} : « {e[1]} » ne convient pas à {nom_sig(voulu)} : {dit}")
            self.expr_e(e)
            return voulu
        if e[0] == "blit":
            e = ("qnombre", e[1]) if voulu == "q" else ("nombre", e[2])
        if est_ref(voulu) and e == ("nombre", 0):
            self.emettre("LDIS R1,#0")            # nul
            return voulu
        t = self.typ(e)
        if est_ref(t):
            if e[0] == "nouveau_de":
                self.expr_e(e[2])
            elif e[0] == "construire":
                self.expr_e(e[3])                       # adresse du bloc neuf, gardée sur la pile
                self.emettre("PUSH R1")
                for champ, val in e[2]:
                    pos = self.structs[e[1]].index(champ)
                    tc = self.types_champs.get(e[1], {}).get(champ, "e")
                    if tc in LARGES2:
                        raise VtxError(f"ligne {e[4]} : un champ ne peut pas contenir un {NOM_TYPE[tc]}")
                    self.expr(val, tc)
                    self.emettre("MOV R2,R1")
                    self.emettre("POP R1")
                    self.emettre("PUSH R1")
                    self.emettre(f"ST R1,R2,#{pos}")
                self.emettre("POP R1")
            elif e[0] in ("champ_ref", "champ"):
                _st, pos, _t = self.champ_de(e)
                self.expr(e[1])
                self.emettre(f"LD R1,R1,#{pos}")
            else:
                self.expr_e(e)
            if voulu is not None and voulu != t:
                self.conv(t, voulu, ligne_de(e), e)
            return t
        if voulu == "x" and t in ("e", "i", "l", "f", "s"):
            self.conversion("flottant_petuar", [e], ligne_de(e))      # élargi en flottant_petuar par le prélude
            return "x"
        if t in ENTIERS:
            self.expr_e(e)
        elif t in ("f", "s"):
            self.expr_f(e, t)
        elif t == "q":
            if e[0] == "qnombre":
                self.charger("R1", e[1])
            else:
                self.expr_e(e)
        elif t == "w":
            self.expr_w(e)
        elif t == "x":
            self.expr_x(e)
        elif t == "p":
            if e[0] == "pnombre":
                self.charger_l("R1", e[1])
            else:
                self.expr_e(e)
        elif est_sig(t):
            self.expr_e(e)
        if voulu is not None and voulu != t:
            self.conv(t, voulu, ligne_de(e), e)
            return voulu
        return t

    def booleen_comparaison(self, op, a, b):
        regs_saut = lambda vrai: self.comparer_entiers(op, a, b, False, vrai)
        self.booleen(regs_saut)

    def expr_e(self, e):
        """Entier (64 bits) ou entier_32 (64 bits dont les 32 hauts sont nuls : les opérations qui débordent sont
        suivies de ZEXT32)."""
        g = e[0]
        if g in ("nombre", "inombre"):
            self.charger("R1", e[1])
        elif g == "var":
            off = self.variable(e[1], e[2])
            self.emettre(f"MOV R1,R{self.regs[e[1]]}" if e[1] in self.regs else f"LDF R1,#{off}")
        elif g == "etiq":
            self.emettre(f"LDI R1,{e[1]}")
        elif g == "fref":
            self.emettre(f"LDI R1,F_{e[1]}")
        elif g == "appelv":
            self.appel_valeur(e)
        elif g == "non":
            t = self.expr(e[1])
            self.emettre("CMP3 R1,R1")
            if t == "i":
                self.emettre("ZEXT32 R1,R1")
            elif t == "l":
                self.emettre("ZEXT.64 R1,R1")
        elif g == "non_log":
            vrai, fin = self.nouvelle("Lvrai"), self.nouvelle("Lfin")
            self.expr_bool(e[1])
            self.emettre("CMP R1,R0")
            self.emettre(f"JZ {vrai}")
            self.emettre("LDIS R1,#0")
            self.emettre(f"JMP {fin}")
            self.etiquette(vrai)
            self.emettre("LDIS R1,#1")
            self.etiquette(fin)
        elif g == "bin":
            op = e[1]
            if op == "&&":
                faux, fin = self.nouvelle("Lfaux"), self.nouvelle("Lfin")
                self.saut_faux(e[2], faux)
                self.saut_faux(e[3], faux)
                self.emettre("LDIS R1,#1")
                self.emettre(f"JMP {fin}")
                self.etiquette(faux)
                self.emettre("LDIS R1,#0")
                self.etiquette(fin)
                return
            if op == "||":
                lb, lt, faux, fin = (self.nouvelle("Lou"), self.nouvelle("Lvrai"),
                                     self.nouvelle("Lfaux"), self.nouvelle("Lfin"))
                self.saut_faux(e[2], lb)
                self.emettre(f"JMP {lt}")
                self.etiquette(lb)
                self.saut_faux(e[3], faux)
                self.etiquette(lt)
                self.emettre("LDIS R1,#1")
                self.emettre(f"JMP {fin}")
                self.etiquette(faux)
                self.emettre("LDIS R1,#0")
                self.etiquette(fin)
                return
            if op in COMPARAISONS or op in SIGNEES_COMP:
                ta_, tb_ = self.typ(e[2]), self.typ(e[3])
                if "q" in (ta_, tb_) or est_ref(ta_) or est_ref(tb_):
                    self.paire(e[2], e[3], "q" if "q" in (ta_, tb_) else (ta_ if est_ref(ta_) else tb_))
                    regs, saut = COMPARAISONS[op]
                    self.booleen(lambda vrai: (self.emettre(f"CMP {regs}"), self.emettre(f"{saut} {vrai}")))
                    return
                o = op[1:] if op in SIGNEES_COMP else op
                t = self.joindre(ta_, tb_, ligne_de(e), op)
                if t == "x":
                    # 1 ou 0 ; faux si l'un est inconnu ou variable (sauf « != »)
                    self.paire(e[2], e[3], "x")
                    instr = {"==": "FEQ.L R1,R1,R2", "!=": "FEQ.L R1,R1,R2", "<": "FLT.L R1,R1,R2",
                             "<=": "FLE.L R1,R1,R2", ">": "FLT.L R1,R2,R1", ">=": "FLE.L R1,R2,R1"}[o]
                    self.emettre(instr)
                    if o == "!=":
                        self.emettre("LDIS R2,#1")
                        self.emettre("XOR R1,R1,R2")
                    return
                if t in ("f", "s"):
                    self.paire(e[2], e[3], t)
                    p = "F" if t == "f" else "S"
                    instr = {"==": f"{p}EQ R1,R1,R2", "!=": f"{p}EQ R1,R1,R2", "<": f"{p}LT R1,R1,R2",
                             "<=": f"{p}LE R1,R1,R2", ">": f"{p}LT R1,R2,R1", ">=": f"{p}LE R1,R2,R1"}[o]
                    self.emettre(instr)
                    if o == "!=":
                        self.emettre("LDIS R2,#1")
                        self.emettre("XOR R1,R1,R2")
                    return
                if t == "p":
                    self.paire(e[2], e[3], "p")
                    regs, saut = COMPARAISONS[o]
                    self.booleen(lambda vrai: (self.emettre(f"CMP.L {regs}"), self.emettre(f"{saut} {vrai}")))
                    return
                if t == "w":
                    # à toute la largeur ; signé (le bit 127 basculé), comme au SPU-64, sauf l'égalité
                    self.paire(e[2], e[3], "w")
                    if o not in ("==", "!="):
                        self.charger_l("R3", 1 << 127)
                        self.emettre("XOR.L R1,R1,R3")
                        self.emettre("XOR.L R2,R2,R3")
                    regs, saut = COMPARAISONS[o]
                    self.booleen(lambda vrai: (self.emettre(f"CMP.L {regs}"), self.emettre(f"{saut} {vrai}")))
                    return
                self.booleen_comparaison(op, e[2], e[3])
                return
            if op in ("<<q", ">>q"):
                t = self.typ(e)
                self.deux(e[2], e[3])
                self.emettre("ADD R2,R2,R2")
                self.emettre(f"{'SHL' if op == '<<q' else 'SHR'} R1,R1,R2")
                if t == "i" and op == "<<q":
                    self.emettre("ZEXT32 R1,R1")
                elif t == "l" and op == "<<q":
                    self.emettre("ZEXT.64 R1,R1")
                return
            t = self.typ(e)
            if t == "l" and op in ("./", ".%", ".>>"):
                # 0.859n : entier_64 signé : étendu par le signe de 64 bits, calculé, ramené à 64
                self.deux(e[2], e[3])
                self.emettre("SEXT.64 R1,R1")
                if op != ".>>":
                    self.emettre("SEXT.64 R2,R2")
                self.emettre(f"{SIGNEES[op]} R1,R1,R2")
                self.emettre("ZEXT.64 R1,R1")
                return
            if t == "i" and op in ("./", ".%", ".>>"):
                # entier_32 signé : étendu par le signe, calculé sur 64 bits, ramené à 32
                self.deux(e[2], e[3])
                self.emettre("SEXT32 R1,R1")
                if op != ".>>":
                    self.emettre("SEXT32 R2,R2")
                self.emettre(f"{SIGNEES[op]} R1,R1,R2")
                self.emettre("ZEXT32 R1,R1")
                return
            ra, rb = self.deux_ops(e[2], e[3])
            self.emettre(f"{BINAIRES[op] if op in BINAIRES else SIGNEES[op]} R1,{ra},{rb}")
            if t == "i" and op in ("+", "-", "*", "<<", "/"):
                self.emettre("ZEXT32 R1,R1")             # x / 0 vaut 2^32 - 1, comme les autres débordements
            elif t == "l" and op in ("+", "-", "*", "<<", "/"):
                self.emettre("ZEXT.64 R1,R1")            # 0.859n : l'entier_64 coupe à 64 bits
        elif g in ("champ", "champ_ref") and isinstance(e[2], str) and self.typ(e[1]) == "p":
            # une voie de couleur (32 bits) ou un codon de matière d'un point
            genre, k = CHAMPS_POINT[e[2]]
            self.expr(e[1], "p")
            self.emettre(f"LDIS R2,#{k}")
            self.emettre(f"{'VEXT' if genre == 'v' else 'MATL'} R1,R1,R2")
        elif g == "champ_ref" or (g == "champ" and est_ref(self.typ(e[1]))):
            _st, pos, _t = self.champ_de(e)
            self.expr(e[1])
            self.emettre(f"LD R1,R1,#{pos}")
        elif g == "champ":
            # un canal d'un point profond #RRRRGGGGBBBBAAAA : 16 bits
            self.expr(e[1])
            if CHAMPS[e[2]]:
                self.charger("R2", CHAMPS[e[2]])
                self.emettre("SHR R1,R1,R2")
            self.charger("R2", 65535)
            self.emettre("AND R1,R1,R2")
        elif g == "quit":
            self.expr(e[1])
            self.emettre("PUSH R1")
            self.expr(e[2], "e")
            self.emettre("MOV R2,R1")
            self.emettre("POP R1")
            self.emettre("EXQ R1,R1,R2")
        elif g == "lire":
            self.lire_mem(e[1], e[2])
        elif g == "appel":
            self.appel(e)

    def expr_f(self, e, t):
        """Flottant quaternaire de 64 bits (t = "f", instructions F) ou de 32 bits (t = "s", instructions S)."""
        g = e[0]
        p = "F" if t == "f" else "S"
        if g in ("fnombre", "snombre"):
            self.charger("R1", e[1])
        elif g == "var":
            off = self.variable(e[1], e[2])
            self.emettre(f"MOV R1,R{self.regs[e[1]]}" if e[1] in self.regs else f"LDF R1,#{off}")
        elif g == "bin":
            op = e[1]
            if op == "-" and e[2] in (("nombre", 0), ("fnombre", 0)):
                self.expr(e[3], t)
                self.emettre(f"{p}NEG R1,R1")
                return
            self.paire(e[2], e[3], t)
            self.emettre(f"{p}{ {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV'}[op] } R1,R1,R2")
        elif g == "appel":
            self.appel(e)
        elif g in ("champ_ref", "champ"):              # champ flottant d'une structure
            self.expr_e(e)
        else:
            raise VtxError(f"ligne {ligne_de(e)} : expression flottante inattendue")

    def expr_w(self, e):
        """Entier de 128 bits : un mot de Lugus, calculé à toute la largeur (.L)."""
        g = e[0]
        if g == "wnombre":
            self.charger_l("R1", e[1])
        elif g == "non":
            self.expr(e[1], "w")
            self.emettre("CMP3.L R1,R1")
        elif g == "bin":
            op, l = e[1], ligne_de(e)
            if op not in W_OPS:
                raise VtxError(f"ligne {l} : « {op} » ne s'applique pas à un entier_petuar")
            self.paire(e[2], e[3], "w")
            self.emettre(f"{W_OPS[op]}.L R1,R1,R2")
        else:
            self.expr_e(e)

    # Les tableaux de quits et de logiques rangent 64 éléments par mot (le mot de Lugus entier) : leurs mots se calculent
    # à toute la largeur (.L). __large(e) : e calculé à 128 bits, par une génération à part, simple et la même dans
    # vtxc128 (la pile pour le second opérande ; les adresses, elles, à la largeur ordinaire). Une constante d'un mot
    # entier de quits (0x5555…, 0xAAAA…, 0xFFFF…) y vaut le motif répété sur les 128 bits.
    LARGES_BIN = {"&": "AND", "|": "OR", "^": "XOR", ">>": "SHR", "<<": "SHL", "+": "ADD", "-": "SUB", "*": "MUL"}
    LARGES_APPELS = {"et4": "ET4", "ou4": "OU4", "fusion": "OR", "consensus": "AND", "qegal": "QEGAL", "min4": "MIN",
                     "max4": "MAX", "addm4": "ADDM4", "non4": "NON4", "anti": "ANTI", "nb_bits": "COMPTE", "cmp3": "CMP3"}

    def expr_large(self, e):
        g = e[0]
        q = motif_quit(e) if self.optim and g == "bin" and e[1] == "&" else None
        if q:
            # LDQ : le quit i d'un tableau rangé, en une instruction
            et, base, idx = q
            self.expr(idx, "e")
            b = base | (et << 62)
            if b:
                self.charger("R2", b)
            self.emettre(f"LDQ.L R1,{'R2' if b else 'R0'},R1")
            return
        if g in ("nombre", "qnombre", "blit"):
            v = (e[2] if g == "blit" else e[1]) & MASK
            if g == "blit" or (g == "qnombre" and v in (BITS_F, BITS_V, MASK64)):
                v &= MASK64
            if v in (BITS_F, BITS_V, MASK64):
                self.charger_l("R1", v | (v << 64))
            else:
                self.charger("R1", v)
        elif g == "lire":
            self.lire_mem(e[1], e[2])
        elif g == "var":
            self.expr(e, "e")
        elif g == "non":
            self.expr_large(e[1])
            self.emettre("CMP3.L R1,R1")
        elif g == "bin" and e[1] in self.LARGES_BIN:
            self.expr_large(e[2])
            self.emettre("PUSH R1")
            if e[1] in (">>", "<<"):
                self.expr(e[3], "e")             # le décalage : un nombre ordinaire (l'indice du quit, fois 2)
            else:
                self.expr_large(e[3])
            self.emettre("MOV R2,R1")
            self.emettre("POP R1")
            self.emettre(f"{self.LARGES_BIN[e[1]]}.L R1,R1,R2")
        elif g == "appel" and e[1] in ("comme_logique", "entier", "__large") and len(e[2]) == 1:
            self.expr_large(e[2][0])
        elif g == "appel" and e[1] in self.LARGES_APPELS:
            args = e[2]
            self.expr_large(args[0])
            if len(args) == 2:
                self.emettre("PUSH R1")
                self.expr_large(args[1])
                self.emettre("MOV R2,R1")
                self.emettre("POP R1")
                self.emettre(f"{self.LARGES_APPELS[e[1]]}.L R1,R1,R2")
            else:
                self.emettre(f"{self.LARGES_APPELS[e[1]]}.L R1,R1")
        else:
            raise VtxError(f"ligne {ligne_de(e)} : calcul d'un mot de quits non prévu ({g})")

    def bits_x(self, a):
        """Les deux mots d'un flottant_petuar (élargi d'abord s'il le faut), vus comme un entier_petuar."""
        l = ligne_de(a)
        if self.typ(a) != "x":
            a = ("appel", "flottant_petuar", [a], l)
        return ("appel", "bits", [a], l)

    def expr_x(self, e):
        """Flottant de 128 bits (le flottant_petuar) : une instruction de Lugus (FADD … à la largeur 128)."""
        g = e[0]
        if g == "xnombre":
            self.charger_l("R1", e[1])
        elif g == "bin":
            op, l = e[1], ligne_de(e)
            if op == "-" and e[2] in (("nombre", 0), ("fnombre", 0)):
                self.expr(e[3], "x")
                self.emettre("FNEG.L R1,R1")
                return
            if op not in ("+", "-", "*", "/"):
                raise VtxError(f"ligne {l} : « {op} » ne s'applique pas à un flottant_petuar")
            self.paire(e[2], e[3], "x")
            self.emettre(f"F{ {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV'}[op] }.L R1,R1,R2")
        else:
            self.expr_e(e)

    def logique(self, nom, args, ligne):
        """Opérations de la logique à quatre valeurs : de simples ET / OU sur les deux bits de chaque quit, donc la même
        instruction traite un logique ou 32 logiques rangés dans un entier."""
        t = self.typ(("appel", nom, args, ligne))
        if nom in ("logique", "comme_logique"):
            if len(args) != 1:
                raise VtxError(f"ligne {ligne} : « {nom} » attend 1 argument")
            ta = "q" if args[0][0] == "blit" else self.typ(args[0])
            if ta == "q":
                self.expr(args[0], "q")
                return
            if ta not in ENTIERS:
                raise VtxError(f"ligne {ligne} : « {nom} » prend un entier")
            self.expr(args[0])
            if nom == "comme_logique":           # le code 0 à 3 lu comme un logique
                self.emettre("LDIS R2,#3")
                self.emettre("AND R1,R1,R2")
            else:                                # 0 -> faux, autre -> vrai
                lz, lf = self.nouvelle("Llog"), self.nouvelle("Llogf")
                self.emettre("CMP R1,R0")
                self.emettre(f"JZ {lz}")
                self.emettre("LDIS R1,#2")
                self.emettre(f"JMP {lf}")
                self.emettre(f"{lz}:")
                self.emettre("LDIS R1,#1")
                self.emettre(f"{lf}:")
            return
        if OPS_LOGIQUES[nom] == 2:
            self.paire(args[0], args[1], t)
        else:
            self.expr(args[0], t)
        if nom in ("et4", "ou4"):                # et4 : v = v1 & v2, f = f1 | f2 ; ou4 : l'inverse (32 quits d'un coup)
            self.emettre(f"{nom.upper()} R1,R1,R2")
        elif nom == "fusion":                    # rassembler les preuves : v = v1 | v2, f = f1 | f2
            self.emettre("OR R1,R1,R2")
        elif nom == "consensus":                 # garder les preuves communes
            self.emettre("AND R1,R1,R2")
        elif nom == "anti" and t != "q":         # anti : non puis complément (v = ~f, f = ~v), sur les 32 quits
            self.emettre("ANTI R1,R1")
        else:                                    # non : échange v et f ; anti d'un seul logique : non puis xor 3
            self.emettre("NON4 R1,R1")
            if nom == "anti":
                self.emettre("LDIS R2,#3")
                self.emettre("XOR R1,R1,R2")

    def generique(self, e):
        """0.6z, puis 0.61 : un mot du prélude qui a des variantes (__mot_x, _f, _s, _w, _i, écrites dans le prélude)
        prend celle qui convient aux arguments : le flottant le plus large parmi eux, sinon l'entier le plus large ;
        sans suffixe, ou si la variante n'existe pas, le mot lui-même. Seulement si le mot vient du prélude (une fonction
        du programme qui porte ce nom l'emporte). arrondi(x, n) a pour mot __arrondi2."""
        nom, args = e[1], e[2]
        if not isinstance(nom, str):
            return None
        base = "__arrondi2" if nom == "arrondi" and len(args) == 2 else nom
        if base in NON_GENERIQUES:
            return None
        pf = self.fonctions.get(base) or self.reserve.get(base)
        # 0.859n : ou une fonction du programme écrite pour plusieurs types (ses variantes : origine « surcharge »)
        siennes = pf is not None and getattr(pf, "surcharge", False)
        if pf is None or (getattr(pf, "origine", "") != "prélude" and not siennes) or len(pf.params) != len(args):
            return None
        noms = {s: "__" + base.lstrip("_") + "_" + s for s in GEN_ORDRE}

        def du_prelude(n):
            f = self.fonctions.get(n) or self.reserve.get(n)
            return f is not None and getattr(f, "origine", "") == ("surcharge" if siennes else "prélude")
        if not any(du_prelude(n) for n in noms.values()):
            return None
        ts = ["q" if a[0] == "blit" else self.typ(a) for a in args]
        suf = next((t for t in GEN_ORDRE if t in ts and (t != "i" or all(x == "i" for x in ts))), None)
        if suf is None or not du_prelude(noms[suf]):
            return base
        return noms[suf]

    def appel(self, e):
        ng = self.generique(e)
        if ng is not None and ng != e[1]:
            e = ("appel", ng) + e[2:]
        elif ng is not None and e[1] == "arrondi":
            e = ("appel", ng) + e[2:]
        nom, args, ligne = e[1], e[2], e[3]
        if nom == "__code_logique":
            ta = "q" if args[0][0] == "blit" else self.typ(args[0])
            if ta != "q":
                raise VtxError(f"ligne {ligne} : un tableau de logique reçoit des logiques (vrai, faux, inconnu, variable), "
                               f"pas un {NOM_TYPE[ta]} : utilisez logique() ou comme_logique()")
            self.expr(args[0], "q")
            return
        if nom in OPS_LOGIQUES or nom in ("logique", "comme_logique"):
            self.logique(nom, args, ligne)
            return
        if nom in INTEGRES:
            if len(args) != INTEGRES[nom]:
                raise VtxError(f"ligne {ligne} : « {nom} » attend {INTEGRES[nom]} argument(s)")
            if nom == "sortie":
                t = self.expr(args[0])
                if t in ("w", "x") and SORTIE_DEUX_MOTS:
                    # pour comparer au SPU-64 : le mot bas, puis le mot haut
                    self.emettre("MOV R2,R1")
                    self.emettre("ZEXT.64 R1,R1")
                    self.emettre("OUT R1")
                    self.emettre("LDIS R3,#64")
                    self.emettre("SHR.L R1,R2,R3")
                self.emettre("OUT R1")
            elif nom == "entrée":
                self.emettre("IN R1")
            elif nom == "cmp3":
                self.expr(args[0], "e")
                self.emettre("CMP3 R1,R1")
            elif nom == "__rompre":
                self.emettre("HALT")
            elif nom == "lire_car":
                self.expr(args[0], "e")
                self.emettre("ENTC R1,R1")
            elif nom == "ecrire_car":
                self.deux(args[1], args[0])
                self.emettre("SORC R0,R1,R2")
                self.emettre("LDIS R1,#0")
            elif nom in ("ouvrir_lecture", "ouvrir_ecriture", "fermer", "fin_de"):
                self.expr(args[0], "e")
                self.emettre("MOV R2,R1")
                code = {"ouvrir_lecture": 1, "ouvrir_ecriture": 2, "fermer": 3, "fin_de": 4}[nom]
                self.emettre(f"LDIS R1,#{code}")
                self.emettre("SYS R1,R1,R2")
            elif nom == "bruit":
                self.emettre("LDIS R1,#5")
                self.emettre("SYS R1,R1,R0")
            elif nom == "pile":
                # le sommet de la pile (R14) : pour le ramasse-miettes, les variables vivantes sont au-dessus
                self.emettre("MOV R1,R14")
            elif nom == "__service":
                # un service de la machine hôte : SYS code, argument
                self.deux(args[0], args[1])
                self.emettre("SYS R1,R1,R2")
            elif nom == "__large":
                self.expr_large(args[0])
            elif nom == "nb_bits":
                self.expr(args[0], "e")
                self.emettre("COMPTE R1,R1")
            elif nom == "qegal":
                self.deux(args[0], args[1])
                self.emettre("QEGAL R1,R1,R2")
            elif nom == "gemv":
                # n, w, puis les adresses q, k, o, placées à l'étage 2 (le GPU), comme au SPU-32
                for k, a in enumerate(args):
                    self.expr(a, "e")
                    if k >= 2:
                        self.emettre("ETG R1,R1,#2")
                    self.emettre("PUSH R1")
                self.emettre("GEMV")
                self.emettre("ADDI R14,R14,#5")
                self.emettre("LDIS R1,#0")
            elif nom in ("min4", "max4", "addm4", "gdot", "mul_haut", "mul_haut_signe"):
                self.deux(args[0], args[1])
                op = {"min4": "MIN", "max4": "MAX", "addm4": "ADDM4", "gdot": "GDOT", "mul_haut": "MULHU",
                      "mul_haut_signe": "MULHS"}[nom]
                self.emettre(f"{op} R1,R1,R2")
            elif nom == "brin":
                # le brin d'un mot : 0 libre, 1 ADN (fixé), 2 ARN (travail)
                self.expr(args[0], "e")
                self.emettre("BRIN R1,R1")
            elif nom in ("marquer_adn", "marquer_arn", "liberer_brin"):
                # le brin de n mots à partir de l'adresse a : ADN (fixé), ARN, ou libre
                self.deux(args[0], args[1])
                self.emettre(f"MARQUE R1,R2,#{ {'marquer_adn': 1, 'marquer_arn': 2, 'liberer_brin': 0}[nom] }")
                self.emettre("LDIS R1,#0")
            else:
                self.conversion(nom, args, ligne)
            return
        if nom in MATHS_128 and any(self.typ(a) == "x" for a in args) and nom not in self.fonctions_du_programme():
            nom = nom + "_128"
            e = ("appel", nom, args, ligne)
        if nom in SURCHARGES and self.typ(e) == "w":
            self.appel(("appel", "__q" + nom, args, ligne))
            return
        if nom in SURCHARGES and self.typ(e) == "x":
            self.appel(("appel", "__pq_" + nom, [self.bits_x(a) for a in args], ligne))
            return
        if nom in SURCHARGES and self.typ(e) in ("f", "s", "i", "l"):
            self.surcharge(nom, args, self.typ(e), ligne)
            return
        if nom in ("afficher", "ecrire", "texte") and len(args) == 1:
            # afficher(x), ecrire(x), texte(x) : la version du prélude qui convient au type de x (flottant, logique,
            # 128 bits… ; les textes ont été reconnus avant, par typer_textes)
            pf = self.fonctions.get(nom) or self.reserve.get(nom)
            if pf is not None and getattr(pf, "origine", "") == "prélude":
                a0 = args[0]
                ta = "q" if a0[0] == "blit" else self.typ(a0)
                if ta in ("i", "f", "s", "q", "w", "x", "p"):
                    nom = "__" + nom + "_" + ta
        if self.recopier(("appel", nom, args, ligne), False):
            return
        f = self.signature(nom, ligne)
        if len(args) != len(f.params):
            raise VtxError(f"ligne {ligne} : « {nom} » attend {len(f.params)} argument(s)")
        mots = 0
        for a, t in zip(args, f.ptypes):
            self.expr(a, t)
            self.emettre("PUSH R1")
            mots += 1
            if t in LARGES2:
                self.emettre("PUSH R4")
                mots += 1
        self.emettre(f"CALL F_{nom}")
        if mots:
            self.emettre(f"ADDI R14,R14,#{mots}")

    def appel_valeur(self, e):
        """f(a, b) où f est une valeur (une fonction passée) : les arguments empilés comme pour un appel ordinaire (un
        mot chacun), la cible dans R1, puis CALL F___appeler."""
        args, ligne = e[2], e[3]
        tv = self.typ(e[1])
        if est_sig(tv):
            # 0.6w bis : le type de la fonction est connu : le nombre d'arguments vérifié, chacun converti à son type
            ps, _r = sig_parts(sig_norm(tv))
            if len(args) != len(ps):
                raise VtxError(f"ligne {ligne} : « {e[1][1]} » ({nom_sig(tv)}) attend {len(ps)} argument(s), pas "
                               f"{len(args)}")
            for a, pt in zip(args, ps):
                self.expr(a, pt)
                self.emettre("PUSH R1")
            self.expr(e[1], tv)
            k = sig_promesse(tv)
            if k < 3:
                # 0.6y : un trampoline par promesse ; il dit dans ses mots ce que promet sa cible, le juge le croit (le
                # compilateur n'y laisse entrer qu'une fonction qui le promet, et chacune est jugée à part)
                if not hasattr(self, "tramp_promis"):
                    self.tramp_promis = set()
                self.tramp_promis.add(k)
                self.emettre(f"CALL F___appeler_{NIVEAUX_TOUCHE[k]}")
            else:
                self.appel_libre = True
                self.emettre("CALL F___appeler")
            if args:
                self.emettre(f"ADDI R14,R14,#{len(args)}")
            return
        for a in args:
            t = self.expr(a)
            if t in LARGES2:
                raise VtxError(f"ligne {ligne} : un appel par valeur ne passe que des valeurs d'un mot")
            self.emettre("PUSH R1")
        self.expr(e[1], "e")
        self.appel_libre = True
        self.emettre("CALL F___appeler")
        if args:
            self.emettre(f"ADDI R14,R14,#{len(args)}")

    def fonction_point(self, nom, args, ligne):
        """Les points de matière : point(r, v, b) en octets (comme #RRGGBB), point32(r, v, b) en voies de 32 bits,
        matiere(r, v, b, reflet, lumiere, transparence, profondeur, rugosite), comme_point(bits), melanger(a, b, poids),
        antipoint(p), avec_reflet(p, x) … avec_etat(p, l)."""
        if nom in ("point", "point32", "matiere"):
            self.charger_l("R1", MATIERE_DEFAUT if nom == "point" else 2 << 30)
            for voie, a in zip((3, 2, 1), args[:3]):
                self.emettre("PUSH R1")
                self.expr(a, "e")
                if nom == "point":
                    self.emettre("LDIS R2,#255")
                    self.emettre("AND R1,R1,R2")
                    self.emettre("LDIU R2,#16843009")
                    self.emettre("MUL R1,R1,R2")
                self.emettre("MOV R2,R1")
                self.emettre("POP R1")
                self.emettre(f"VINS R1,R2,#{voie}")
            for k, a in enumerate(args[3:], 1):
                self.emettre("PUSH R1")
                self.expr(a, "e")
                self.emettre("MOV R2,R1")
                self.emettre("POP R1")
                self.emettre(f"MATE R1,R1,R2,#{k}")
        elif nom == "comme_point":
            if self.typ(args[0]) not in ("w", "e", "i", "l", "p"):
                raise VtxError(f"ligne {ligne} : comme_point() prend les bits d'un point (un entier_128)")
            self.expr(args[0])
        elif nom == "melanger":
            p = args[2]
            if p[0] != "nombre" or p[1] > 256:
                raise VtxError(f"ligne {ligne} : melanger(a, b, poids) : le poids est un nombre écrit, de 0 (tout a) à 256 "
                               f"(tout b)")
            self.paire(args[0], args[1], "p")
            self.emettre(f"MELANGE R1,R1,R2,#{p[1]}")
        elif nom == "antipoint":
            self.expr(args[0], "p")
            self.emettre("ANTIPOINT R1,R1")
        else:
            self.expr(args[0], "p")
            self.emettre("PUSH R1")
            self.expr(args[1], "q" if nom == "avec_etat" else "e")
            self.emettre("MOV R2,R1")
            self.emettre("POP R1")
            self.emettre(f"MATE R1,R1,R2,#{CODONS_AVEC[nom]}")

    def conversion(self, nom, args, ligne):
        if nom in RETOURS and RETOURS[nom] == "p":
            self.fonction_point(nom, args, ligne)
            return
        x = args[0]
        t = self.typ(x)

        def interdit():
            raise VtxError(f"ligne {ligne} : « {nom} » ne s'applique pas à un {NOM_TYPE[t]}")
        if nom in ("flottant_petuar", "flottant_128"):
            if t not in X_DEPUIS:
                interdit()
            self.expr(x)
            if X_DEPUIS[t]:
                # 0.833 : l'entier a 128 bits (#0) ; 64 avec « dunon; » (#1)
                self.emettre("ITOF.L R1,R1,#0" if t == "e" and ENTIER_LARGE else X_DEPUIS[t])
            return
        if nom == "comme_flottant_petuar":
            if t not in ("w", "e", "i", "l", "x"):
                interdit()
            self.expr(x)
            return
        if nom == "__mot128":
            self.expr(x)                         # les 128 bits, vus comme un entier (rangés tels quels)
            return
        if nom == "flottant_petuar_signe":
            if t not in ENTIERS:
                interdit()
            self.expr(x)
            self.emettre(f"ITOFS.L R1,R1,#{(0 if ENTIER_LARGE else 1) if t == 'e' else 1 if t == 'l' else 2}")
            return
        if nom == "vers_ieee128":
            if t != "x":
                interdit()
            self.expr(x)
            self.emettre("FVIEEE.L R1,R1")
            return
        if nom == "de_ieee128":
            if t != "w":
                interdit()
            self.expr(x)
            self.emettre("FDIEEE.L R1,R1")
            return
        if t == "x":
            # un flottant de 128 bits vers les autres types : une instruction
            self.expr(x)
            if nom == "bits":
                pass
            elif nom == "racine":
                self.emettre("FSQRT.L R1,R1")
            elif nom in ("flottant", "flottant_64"):
                self.emettre("FCONV.64 R1,R1,#0")
            elif nom == "flottant_32":
                self.emettre("FCONV.32 R1,R1,#0")
            elif nom in ("entier_128", "entier_petuar"):
                self.emettre("FTOI.L R1,R1,#0")      # tronqué, saturé aux entiers signés de 128 bits
            elif nom == "entier":
                # tronqué, saturé aux entiers signés de l'entier (128 bits ; 64 avec « dunon; »)
                self.emettre(f"FTOI.L R1,R1,#{0 if ENTIER_LARGE else 1}")
            elif nom == "arrondi":
                self.emettre(f"FROUND.L R1,R1,#{0 if ENTIER_LARGE else 1}")    # au plus proche pair, saturé
            elif nom == "entier_32":
                self.emettre("FTOI.L R1,R1,#0")
                self.emettre("ZEXT.32 R1,R1")
            elif nom == "entier_64":
                self.emettre("FTOI.L R1,R1,#1")      # 0.859n : tronqué, saturé aux entiers signés de 64 bits
                self.emettre("ZEXT.64 R1,R1")
            else:
                interdit()
            return
        if nom in ("flottant", "flottant_64"):
            if t == "w":
                self.expr(x)
                self.emettre("ITOFS.L R1,R1,#0")
                self.emettre("FCONV.64 R1,R1,#0")
                return
            if t not in ("e", "i", "l", "f", "s"):
                interdit()
            self.expr(x)
            if t in ENTIERS:
                self.emettre("ITOF R1,R1")
            elif t == "s":
                self.emettre("STOF R1,R1")
        elif nom == "flottant_32":
            if t not in ("e", "i", "l", "f", "s"):
                interdit()
            self.expr(x)
            if t in ENTIERS:
                self.emettre("ITOF R1,R1")             # exact jusqu'à 2^52 : un seul arrondi ensuite
            if t != "s":
                self.emettre("FTOS R1,R1")
        elif nom == "flottant_signe":
            if t not in ENTIERS:
                interdit()
            self.expr(x)
            if t == "i":
                self.emettre("SEXT32 R1,R1")
            elif t == "l":
                self.emettre("SEXT.64 R1,R1")
            self.emettre("ITOFS R1,R1")
        elif nom in ("entier", "entier_32", "entier_64"):
            if t == "w":
                self.expr(x)
                if not ENTIER_LARGE:
                    self.emettre("ZEXT.64 R1,R1")    # les 64 bits bas (0.833 : l'entier a 128 bits, rien à couper)
            else:
                self.expr(x)
                if t == "s":
                    self.emettre("STOF R1,R1")
                if t in ("f", "s"):
                    self.emettre("FTOI R1,R1")
            # un logique donne son code : inconnu 0, faux 1, vrai 2, variable 3
            if nom == "entier_32":
                self.emettre("ZEXT32 R1,R1")
            elif nom == "entier_64" and ENTIER_LARGE and not COMPAT_64:
                self.emettre("ZEXT.64 R1,R1")            # 0.859n
        elif nom == "arrondi":
            if t not in ("f", "s"):
                interdit()
            self.expr(x)
            if t == "s":
                self.emettre("STOF R1,R1")
            self.emettre("FROUND R1,R1")
        elif nom == "racine":
            if t == "s":
                self.expr(x)
                self.emettre("SSQRT R1,R1")
            else:
                self.expr(x, "f")
                self.emettre("FSQRT R1,R1")
        elif nom in ("comme_flottant", "comme_flottant_32", "bits"):
            if t in ("w", "q") or (nom != "bits" and t not in ENTIERS):
                interdit()
            self.expr(x)             # les bits tels quels
            if nom == "comme_flottant_32":
                self.emettre("ZEXT32 R1,R1")
        elif nom in ("vers_ieee64", "de_ieee64"):
            if (nom == "vers_ieee64") != (t == "f") or (nom == "de_ieee64" and t not in ENTIERS):
                interdit()
            self.expr(x)
            self.emettre("FVIEEE R1,R1" if nom == "vers_ieee64" else "FDIEEE R1,R1")
        elif nom in ("entier_128", "entier_petuar"):
            if t in ("f", "s"):
                self.expr(x)
                self.emettre(f"FTOI.{'64' if t == 'f' else '32'} R1,R1,#0")   # vers un entier signé de 128 bits
                return
            if t not in ("e", "i", "l", "w", "p"):
                interdit()
            self.expr(x)
        elif nom in ("entier_128_signe", "entier_petuar_signe"):
            if t not in ENTIERS:
                interdit()
            self.expr(x)
            self.emettre("SEXT.32 R1,R1" if t == "i" else "SEXT.64 R1,R1")
        elif nom in ("entier_128_de", "entier_petuar_de"):
            if t not in ENTIERS or self.typ(args[1]) not in ENTIERS:
                raise VtxError(f"ligne {ligne} : {nom}(haut, bas) prend deux entiers")
            self.deux(args[0], args[1])
            self.emettre("LDIS R3,#64")
            self.emettre("SHL.L R1,R1,R3")
            self.emettre("OR.L R1,R1,R2")
        elif nom in ("bas", "haut"):
            if t not in ("w", "x"):
                interdit()
            self.expr(x)
            if nom == "haut":
                self.emettre("LDIS R2,#64")
                self.emettre("SHR.L R1,R1,R2")
            else:
                self.emettre("ZEXT.64 R1,R1")

    def surcharge(self, nom, args, t, ligne):
        """abs, min et max des flottants (64 et 32 bits) et des entier_32, en ligne."""
        if nom == "abs":
            if len(args) != 1:
                raise VtxError(f"ligne {ligne} : « abs » attend 1 argument")
            self.expr(args[0], t)
            fin = self.nouvelle("Lfin")
            if t in ("i", "l"):
                self.charger("R2", 1 << 31 if t == "i" else 1 << 63)
                self.emettre("AND R3,R1,R2")
                self.emettre("CMP R3,R0")
                self.emettre(f"JZ {fin}")
                self.emettre("SUB R1,R0,R1")
                self.emettre("ZEXT32 R1,R1" if t == "i" else "ZEXT.64 R1,R1")
            else:
                # l'état d'un nombre négatif est 1 (Belnap : faux) ; inconnu et variable restent eux-mêmes
                self.charger("R2", 62 if t == "f" else 30)
                self.emettre("SHR R3,R1,R2")
                self.emettre("LDIS R2,#3")
                self.emettre("AND R3,R3,R2")
                self.emettre("CMPI R3,#1")
                self.emettre(f"JNZ {fin}")
                self.emettre("FNEG R1,R1" if t == "f" else "SNEG R1,R1")
            self.etiquette(fin)
            return
        if len(args) != 2:
            raise VtxError(f"ligne {ligne} : « {nom} » attend 2 arguments")
        self.paire(args[0], args[1], t)
        prendre, fin = self.nouvelle("Lprendre"), self.nouvelle("Lfin")
        if t in ("f", "s"):
            p = "F" if t == "f" else "S"
            self.emettre(f"{p}LT R3,R2,R1" if nom == "min" else f"{p}LT R3,R1,R2")
            self.emettre("CMP R3,R0")
            self.emettre(f"JNZ {prendre}")
        else:
            self.charger("R8", 1 << 31 if t == "i" else 1 << 63)
            self.emettre("XOR R6,R1,R8")
            self.emettre("XOR R7,R2,R8")
            self.emettre("CMP R7,R6" if nom == "min" else "CMP R6,R7")
            self.emettre(f"JC {prendre}")
        self.emettre(f"JMP {fin}")
        self.etiquette(prendre)
        self.emettre("MOV R1,R2")
        self.etiquette(fin)


def appels(n, acc):
    if isinstance(n, tuple):
        if len(n) >= 3 and n[0] in ("appel", "fref"):
            acc.add(n[1])
        for x in n:
            appels(x, acc)
    elif isinstance(n, list):
        for x in n:
            appels(x, acc)


NOMS_SIG = {"e": "entier", "i": "entier_32", "l": "entier_64", "f": "flottant_64", "s": "flottant_32", "q": "logique", "t": "texte",
            "w": "entier_128", "x": "flottant", "p": "point", "F": "flottant[]", "L": "logique[]"}


def est_sig(t):
    return isinstance(t, str) and t.startswith("g:")


NIVEAUX_TOUCHE = ("rien", "lecture", "memoire", "monde")


def _hors(t, ch):
    """les places de ch dans t hors des parenthèses (0.849 : un type de fonction imbriqué est rangé entre parenthèses)"""
    prof, r = 0, []
    for i, c in enumerate(t):
        if c == "(":
            prof += 1
        elif c == ")":
            prof -= 1
        elif c == ch and prof == 0:
            r.append(i)
    return r


def _emballer(x):
    return "(" + x + ")" if est_sig(x) else x


def _deballer(x):
    return x[1:-1] if x.startswith("(") and x.endswith(")") else x


def faire_sig(ps, r, k=None):
    """0.849 : le type d'une fonction « g:T1,T2>R » (et « !k » sa promesse) ; un type de fonction parmi les paramètres ou
    en résultat est rangé entre parenthèses"""
    return "g:" + ",".join(_emballer(x) for x in ps) + ">" + _emballer(r) + ("" if k is None or k == 3 else f"!{k}")


def sig_promesse(t):
    """0.6y : ce que promet un type de fonction (0 rien, 1 lecture, 2 memoire ; 3 : il ne promet rien)"""
    h = _hors(t, "!")
    return int(t[h[-1] + 1:]) if h else 3


def sig_base(t):
    h = _hors(t, "!")
    return t[:h[-1]] if h else t


def sig_parts(t):
    """(les types des paramètres, le type du résultat) d'un type de fonction « g:… »"""
    b = sig_base(t)[2:]
    g = _hors(b, ">")[0]
    a, r = b[:g], b[g + 1:]
    morceaux, d = [], 0
    for i in _hors(a, ",") + [len(a)]:
        morceaux.append(a[d:i])
        d = i + 1
    return ([_deballer(x) for x in morceaux] if a else []), _deballer(r)


def sig_norm(t):
    """le type de fonction tel que la génération le voit : les textes et les tableaux sont des entiers (typer_textes) ;
    un type de fonction imbriqué, de même"""
    ps, r = sig_parts(t)
    n = lambda x: sig_norm(x) if est_sig(x) else ("e" if x in ("t", "F", "L") else x)
    return faire_sig([n(x) for x in ps], n(r), sig_promesse(t))


def nom_sig(t):
    ps, r = sig_parts(t)
    nm = lambda x: nom_sig(x) if est_sig(x) else (x[2:] if x.startswith("r:") else NOMS_SIG.get(x, x))
    k = sig_promesse(t)
    return "fonction(" + ", ".join(nm(x) for x in ps) + "): " + nm(r) + ("" if k == 3 else " touche " +
                                                                           NIVEAUX_TOUCHE[k])


def _contient_appelv(n):
    if isinstance(n, tuple):
        # 0.64 : une tâche d'un accord est un triplet (l'instruction, sa note, son nom) : l'instruction est cherchée aussi
        if len(n) > 0 and not isinstance(n[0], str):
            return any(_contient_appelv(x) for x in n)
        return (len(n) > 0 and n[0] in ("appelv", "fref")) or any(_contient_appelv(x) for x in n[1:])
    if isinstance(n, list):
        return any(_contient_appelv(x) for x in n)
    return False


def resoudre_valeurs(fs):
    """0.6w : les fonctions passées en valeur. Un nom de fonction écrit sans parenthèses, là où aucune variable ne porte
    ce nom, devient sa référence (("fref", nom, ligne) : l'adresse de sa molécule) ; un appel f(…) dont le nom est une
    variable (un paramètre, un soit, une boucle) et pas une fonction devient un appel par valeur (("appelv", ("var", f,
    ligne), args, ligne)), qui passe par le trampoline __appeler. Une fonction référencée garde sa molécule (jamais
    recopiée en ligne). Rend 1 si un appel par valeur existe (le trampoline est alors écrit)."""
    noms = {f.nom for f in fs}
    vu = [0]
    # 0.859n : avec des fonctions sans nom, la cible d'un appel par valeur passe par __resoudre (une fermeture : sa
    # fonction, ses appels comptés, sa boîte)
    fermes = any(f.nom.startswith("__ferme") and f.nom[7:].isdigit() for f in fs)

    def locales(f):
        acc = set(f.params)

        def tour(n):
            if isinstance(n, tuple) and n:
                if n[0] in ("soit", "pour", "segments") and isinstance(n[1], str):
                    acc.add(n[1])
                for x in n[1:]:
                    tour(x)
            elif isinstance(n, list):
                for x in n:
                    tour(x)
        tour(f.corps)
        return acc

    def valeurs(f):
        """0.859n : les variables qui reçoivent une fonction (une fonction sans nom, ou le nom d'une fonction) : leur
        appel est un appel par valeur, même si une fonction (du prélude, ou intégrée) porte leur nom"""
        acc = set()

        def est_fonction(v):
            return isinstance(v, tuple) and v and ((v[0] == "appel" and v[1] == "__fermer") or v[0] == "fref"
                                                   or (v[0] == "var" and (v[1] in noms or v[1] in acc)))

        def tour(n):
            if isinstance(n, tuple) and n:
                if n[0] in ("soit", "affecter") and isinstance(n[1], str) and est_fonction(n[2]):
                    acc.add(n[1])
                for x in n[1:]:
                    tour(x)
            elif isinstance(n, list):
                for x in n:
                    tour(x)
        tour(f.corps)
        return acc

    def refaire(n, loc):
        if isinstance(n, list):
            return [refaire(x, loc) for x in n]
        if not isinstance(n, tuple) or not n:
            return n
        if n[0] == "var" and len(n) == 3 and n[1] not in loc and n[1] in noms:
            return ("fref", n[1], n[2])
        if n[0] == "appel" and len(n) >= 4 and n[1] in loc and (n[1] in vals
                                                                 or (n[1] not in noms and n[1] not in INTEGRES)):
            vu[0] = 1
            cible = ("var", n[1], n[3])
            if fermes:
                cible = ("appel", "__resoudre", [cible], n[3])
            return ("appelv", cible, [refaire(a, loc) for a in n[2]], n[3])
        return tuple(refaire(x, loc) for x in n)

    refs = set()
    for f in fs:
        loc = locales(f)
        vals = valeurs(f)
        f.corps = refaire(f.corps, loc)
        acc = set()

        def cherche(n):
            if isinstance(n, tuple) and n:
                if n[0] == "fref":
                    acc.add(n[1])
                for x in n[1:]:
                    cherche(x)
            elif isinstance(n, list):
                for x in n:
                    cherche(x)
        cherche(f.corps)
        refs |= acc
    for f in fs:
        if f.nom in refs:
            f.reference = True
    return 1 if vu[0] or refs else 0


def suffixe_params(f):
    """0.859n : le suffixe des variantes (comme le prélude) que portent les types des paramètres : le flottant le plus
    large, sinon l'entier le plus large (i : tous en entier_32) ; None : la version de base (l'entier, le texte…)"""
    ts = f.ptypes
    return next((t for t in GEN_ORDRE if t in ts and (t != "i" or all(x == "i" for x in ts))), None)


def surcharger(fs):
    """0.859n : une fonction pour plusieurs types : le programme peut écrire plusieurs fonctions du même nom, chacune
    pour un type de nombre (flottant, flottant_32, entier_128, entier_32…) et le même nombre de paramètres. Celle de
    base (sans type de nombre) garde le nom ; les autres deviennent ses variantes (__nom_x, __nom_f…), choisies à
    l'appel par les types des arguments, comme celles du prélude. Dans l'ordre du programme (comme vtxc128)."""
    base, noms = {}, {f.nom for f in fs}
    for f in fs:
        g = base.get(f.nom)
        if g is None:
            base[f.nom] = f
            continue
        n = f.nom
        if len(f.params) != len(g.params):
            raise VtxError(f"ligne {f.ligne} : les versions de « {n} » ont le même nombre de paramètres")
        sf, sg = suffixe_params(f), suffixe_params(g)
        if sf is None:
            v = "__" + n.lstrip("_") + "_" + sg if sg is not None else None
            if v is None or v in noms:
                raise VtxError(f"ligne {f.ligne} : fonction « {n} » déjà définie")
            g.nom, g.origine = v, "surcharge"
            noms.add(v)
            base[n] = f
        else:
            v = "__" + n.lstrip("_") + "_" + sf
            if sf == sg or v in noms:
                raise VtxError(f"ligne {f.ligne} : fonction « {n} » déjà définie")
            f.nom, f.origine = v, "surcharge"
            noms.add(v)
        base[n].surcharge = True


def elaguer(fs):
    par = {f.nom: f for f in fs}
    if "principal" not in par:
        return fs
    vus, pile = set(), ["principal"]
    while pile:
        n = pile.pop()
        if n in vus or n not in par:
            continue
        vus.add(n)
        acc = set()
        appels(par[n].corps, acc)
        pile.extend(acc)
    return [f for f in fs if f.nom in vus]


def injecter_donnees(fs, donnees):
    """Les données vont dans un segment après le code ; l'initialisation les copie (une boucle par bloc)."""
    lignes = []
    for i, (et, adr, vals) in enumerate(donnees):
        if vals:  # copie en assembleur : une boucle par bloc, l'adresse de destination est longue (étage dedans)
            lignes += [f"    LDI R1,DONNEES{i}", f"    LDI R2,{(adr & ~(3 << 62) & MASK64) | (et << 62)}", f"    LDI R3,{len(vals)}",
                       f"LCOPIE{i}:", "    LD R5,R1,#0", "    ST R2,R5,#0", "    ADDI R1,R1,#1",
                       "    ADDI R2,R2,#1", "    SUBI R3,R3,#1", f"    JNZ LCOPIE{i}"]
    corps = [("asm", lignes)]
    corps.append(("ecrire", 3, ("nombre", FLAG), ("nombre", 1), 0))
    cond = ("bin", "==", ("lire", 3, ("nombre", FLAG)), ("nombre", 0))
    for f in fs:
        if f.nom == "principal":
            f.corps = [("expr", ("appel", "__init", [], 0), 0)] + f.corps
    return fs + [Fonction("__init", [], [("si", cond, corps, None, 0)], 0)]


IMPORT = re.compile(r'^[ \t]*importer[ \t]+(?:"([^"]+)"(?:[ \t]+empreinte[ \t]+"([0-9a-fA-F]{16})")?'
                    r'|empreinte[ \t]+"([0-9a-fA-F]{16})")(?:[ \t]+comme[ \t]+([^\W\d]\w*))?[ \t]*;[ \t]*(?://[^\n]*)?$', re.M)
CUBE_CATALOGUE = "cube128-1-392.cub"     # 0.62c : le cube du catalogue (lugus cataloguer)


def empreinte_texte(texte):
    """0.61 : l'empreinte d'un module, FNV-1a de 64 bits sur ses caractères (les retours chariot sautés : un fichier en
    \\r\\n et le même en \\n ont la même). vtxc128, vtxc64, lugus empreinte et vtx64 empreinte font le même calcul."""
    h = 0xCBF29CE484222325
    for ch in texte:
        if ch != "\r":
            h = ((h ^ ord(ch)) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def empreinte_promise(m):
    """l'empreinte écrite sur une ligne « importer » (16 chiffres), ou None"""
    return m.group(2) or m.group(3)


def lire_module(m, nom, chemin):
    """Le texte d'un module importé ; s'il est promis par son empreinte, elle est vérifiée."""
    try:
        brut = open(chemin, encoding="utf-8", newline="").read()
    except OSError:
        raise VtxError(f"importer : fichier introuvable « {nom} »")
    if empreinte_promise(m):
        h = empreinte_texte(brut)
        if h != int(empreinte_promise(m), 16):
            raise VtxError(f"importer : le module n'est plus celui promis (empreinte attendue "
                           f"{empreinte_promise(m).lower()}, trouvée {h:016x}) « {nom} »")
    return brut.replace("\r\n", "\n").replace("\r", "\n")


def catalogues_de(dossier):
    """0.62c : les cubes de catalogue où chercher un module par sa seule empreinte, dans l'ordre : celui du dossier, puis
    celui de bibliotheque/ (dans le dossier, ou à côté de lui) ; chacun une fois"""
    r = []
    for d in ("", "bibliotheque/", "../bibliotheque/"):
        x = os.path.normpath(os.path.join(dossier, d + CUBE_CATALOGUE))
        if x not in [c for _, c in r]:
            r.append((d, x))
    return r


def brasser64(z):
    """le brassage du cube du catalogue (splitmix64, comme brasser() du lecteur d'ADN et chimie/adn.py)"""
    z = (z + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return z ^ (z >> 31)


def module_du_cube(chemin, h):
    """0.62c : le cube du catalogue choisi (cube128-1-392.cub, avec son anti-cube et son ombre), le nom du module
    d'empreinte h, lu à son adresse : sa colonne vient de l'empreinte (la suivante si elle est à un autre) ; None : le
    cube est absent, ou ne le connaît pas"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "spu64"))
    from spu64 import lire_double
    b, _ = lire_double(chemin, b"VTXCU128")
    if b is None or b[:8] != b"VTXCU128":
        return None
    pages = {}
    taille = 4 + 65536 * 16 + 16384
    k = 8
    while k + taille <= len(b):
        pages[int.from_bytes(b[k:k + 4], "little") & 255] = k + 4
        k += taille

    def point(place):
        d = pages.get(place >> 16)
        return 0 if d is None else int.from_bytes(b[d + 16 * (place & 65535):d + 16 * (place & 65535) + 16], "little")

    def chaine(c, t):
        return ((((c + t // 256) & 0x7FFF) << 8) | (t & 255))
    c = brasser64(h) & 0xFF
    for _ in range(0x8000):
        w = point(c << 8)
        if w == 0:
            return None
        if (w >> 56) & 255 == 0x4D and w >> 64 == h:
            ln = (w >> 16) & 255
            return "".join(chr((point(chaine(c, 1 + i // 4)) >> (32 * (3 - i % 4))) & 0xFFFFFFFF) for i in range(ln))
        c = (c + 1) & 0x7FFF
    return None


def chercher_empreinte(h, dossier):
    """0.62c : « importer empreinte "…"; » : le compilateur choisit le cube du catalogue de chaque dossier, puis y lit le
    module à l'adresse que donne l'empreinte ; (le chemin tel qu'il se montre, le chemin complet). Introuvable, ou deux
    modules différents : refusé et dit."""
    trouves = []
    for d, cat in catalogues_de(dossier):
        nom = module_du_cube(cat, int(h, 16))
        if nom:
            ch = os.path.normpath(os.path.join(os.path.dirname(cat), nom))
            if ch not in [t[1] for t in trouves]:
                trouves.append((d + nom, ch))
    if not trouves:
        raise VtxError(f"importer : aucun cube de catalogue ne connaît l'empreinte « {h.lower()} »")
    if len(trouves) > 1:
        raise VtxError(f"importer : deux modules portent l'empreinte {h.lower()} : « {trouves[0][0]} » et "
                       f"« {trouves[1][0]} »")
    return trouves[0]


def chemin_import(m, dossier):
    """Le fichier d'une ligne « importer » : (chemin tel qu'écrit, chemin complet)."""
    if dossier is None:
        raise VtxError("« importer » exige un dossier de base")
    if m.group(1) is None:
        return chercher_empreinte(m.group(3), dossier)
    return m.group(1), os.path.normpath(os.path.join(dossier, m.group(1)))


def resoudre_imports(src, dossier, vus=None):
    """Remplace chaque ligne « importer "fichier.vtx"; » par le contenu du fichier (une seule fois par fichier)."""
    vus = set() if vus is None else vus

    def remplace(m):
        nom, chemin = chemin_import(m, dossier)
        if empreinte_promise(m):
            lire_module(m, nom, chemin)
        a = m.group(4)
        if (chemin, a) in vus:
            return ""
        vus.add((chemin, a))
        texte = resoudre_imports(lire_module(m, nom, chemin), os.path.dirname(chemin), vus)
        return f"{MODULE_DEBUT} {a}; {texte}\n{MODULE_FIN};" if a else texte

    return IMPORT.sub(remplace, src)


def resoudre_carte(src, dossier, nom="programme", vus=None, racine=None, chaine=""):
    """Comme resoudre_imports, ligne à ligne ; rend le texte assemblé et, pour chaque ligne, (fichier, ligne d'origine).
    Les fichiers importés sont nommés par leur chemin relatif au dossier du programme principal."""
    vus = set() if vus is None else vus
    haut = racine is None
    racine = racine or dossier
    lignes, carte = [], []
    attente = ATTENTE_MODULE
    if haut:
        attente.clear()
    for i, l in enumerate(src.split("\n"), 1):
        m = IMPORT.match(l)
        if not m:
            if attente:
                l = "".join(attente) + l
                attente.clear()
            lignes.append(l)
            carte.append((nom, i))
            continue
        nom_f, chemin = chemin_import(m, dossier)
        if empreinte_promise(m):
            lire_module(m, nom_f, chemin)
        a = m.group(4)
        # 0.859n : un fichier est lu une fois par chaîne de noms de modules (g1 et g2 : deux copies ; dans chacune, ses
        # propres modules)
        ch_mod = chaine + "\x01" + a if a else chaine
        if (chemin, ch_mod) in vus:
            lignes.append("")
            carte.append((nom, i))
            continue
        vus.add((chemin, ch_mod))
        texte = lire_module(m, nom_f, chemin)
        avant = "".join(attente)
        attente.clear()
        sl, sc = resoudre_carte(texte, os.path.dirname(chemin), os.path.relpath(chemin, racine), vus, racine, ch_mod)
        if a:
            # 0.859n : l'espace de noms (les jetons le lisent : voir modules) ; les lignes ne changent pas
            # la fin au début de la ligne qui suit (la dernière ligne du module peut finir par un commentaire), comme
            # vtxc128 : les lignes ne changent pas
            sl = [f"{MODULE_DEBUT} {a}; " + sl[0]] + sl[1:]
            attente.append(f"{MODULE_FIN}; ")
        sl = [avant + sl[0]] + sl[1:]
        lignes += sl
        carte += sc
    if haut and attente:
        lignes.append("".join(attente))
        carte.append((nom, len(carte) + 1))
        attente.clear()
    return lignes, carte


ATTENTE_MODULE = []     # 0.859n : les fins de module à écrire au début de la ligne suivante


def compiler(src, prelude=True, optim=True, dossier=None, partition=True, melange=None):
    return compiler_complet(src, prelude, optim, dossier, partition=partition, melange=melange)[0]


def compiler_complet(src, prelude=True, optim=True, dossier=None, nom="programme", partition=True, melange=None):
    """Compile ; rend l'assembleur, la carte des lignes (fichier, ligne) et les lignes du texte assemblé."""
    if "importer" in src:
        lignes, carte = resoudre_carte(src, dossier, nom)
        src = "\n".join(lignes)
    else:
        lignes = src.split("\n")
        carte = [(nom, i) for i in range(1, len(lignes) + 1)]
    try:
        asm = _compiler(src, prelude, optim, partition, melange)
    except VtxError as e:
        m = re.match(r"ligne (\d+)", str(e))
        if m and 1 <= int(m.group(1)) <= len(carte) and carte[int(m.group(1)) - 1][0] != nom:
            f, l = carte[int(m.group(1)) - 1]
            raise VtxError(str(e).replace(f"ligne {m.group(1)}", f"{f}, ligne {l}", 1)) from None
        raise
    return asm, carte, lignes


DERNIERE_PARTITION = {"accords": [], "notes": {}}


# ---------------------------------------------------------------------------------------------------------------
# Le type texte. Un texte est l'adresse d'un bloc (longueur, puis un caractère par mot) : pour la machine, un entier.
# Avant l'élagage et la partition, une passe reconnaît les expressions de texte (littéral, variable ou paramètre
# déclaré texte ou initialisé par un texte, fonction qui rend un texte, champ déclaré texte, somme où entre un texte)
# et réécrit en appels du prélude : « a + b » devient __texte_plus(texte(a), texte(b)), « a == b » texte_egal(a, b),
# afficher et ecrire d'un texte leurs versions de texte, « afficher(a, b, c) » une suite d'écritures. Ensuite le type
# texte redevient « entier » : la génération du code ne le voit plus. La partition voit les appels : les tâches qui
# fabriquent des textes écrivent dans le tas, et ne sont pas jouées ensemble par erreur.

# Lugus : dans le programme (pas dans le prélude, écrit pour le flottant de 64 bits), le flottant par défaut a 128 bits
RENOMS_128 = {"flottant": "flottant_petuar", "comme_flottant": "comme_flottant_petuar", "flottant_signe": "flottant_petuar_signe",
              "pi": "pi_128", "__somme_f": "__somme_x", "__trier_f": "__trier_x", "ecrire_flottant": "ecrire_flottant_petuar"}
MATHS_128 = {"sinus", "cosinus", "tangente", "exponentielle", "exp2", "logarithme", "puissance", "arctangente",
             "arctangente2", "arcsinus", "arccosinus", "plancher", "plafond"}


def vers_lugus(fs):
    """Les appels du programme qui nomment le flottant de 64 bits du SPU-64 (flottant(), comme_flottant(), pi()…)
    nomment celui de 128 bits ; une fonction du programme qui porte l'un de ces noms garde le sien."""
    siens = {f.nom for f in fs if getattr(f, "origine", "") != "prélude"}

    def rw(x):
        if isinstance(x, list):
            return [rw(y) for y in x]
        if not isinstance(x, tuple) or not x:
            return x
        x = tuple(rw(y) if isinstance(y, (list, tuple)) else y for y in x)
        if x[0] == "appel" and isinstance(x[1], str) and x[1] in RENOMS_128 and x[1] not in siens:
            return ("appel", RENOMS_128[x[1]]) + x[2:]
        return x
    for f in fs:
        if getattr(f, "origine", "") != "prélude":
            f.corps = rw(f.corps)


def case_bornee(et, adr):
    """0.70 : @3[@3[h + 2] + __borne(i, h, ligne)] (un t[i] vérifié) : (h, i, ligne), sinon None"""
    if not (et == 3 and isinstance(et, int) and isinstance(adr, tuple) and adr[0] == "bin" and adr[1] == "+"):
        return None
    d, x = adr[2], adr[3]
    if not (isinstance(d, tuple) and d[0] == "lire" and d[1] == 3 and isinstance(d[1], int) and d[2][0] == "bin"
            and d[2][1] == "+" and d[2][3][0] == "nombre" and d[2][3][1] == 2):
        return None
    if not (isinstance(x, tuple) and x[0] == "appel" and x[1] == "__borne" and len(x[2]) == 3 and x[2][2][0] == "nombre"):
        return None
    return d[2][2], x[2][0], x[2][2][1]


OPS_NOMBRE = {"-", "*", "/", "%", "<<", ">>", "&", "|", "^"}
# 0.69c : les fonctions du prélude qui raccourcissent un tableau qu'on leur passe (vtxc128 a la même liste)
RACCOURCISSENT = {"retirer", "enlever", "vider", "liberer", "tronquer_tableau", "compter_si", "__bn_divpetit",
                  "__bn_droite", "__bn_sub"}


LDT_STT = True   # 0.70 : la machine vérifie t[i] elle-même (LDT, STT)


def epissage_sur(i, fin, corps):
    """0.69c, l'épissage sûr : dans « pour i dans a..longueur(t) », t[i] n'a pas besoin de __borne si rien dans la boucle
    ne peut rendre i trop grand : ni i ni t réaffectés, aucune fonction qui raccourcit un tableau, aucun appel (sauf
    longueur) qui reçoit une variable nue autre que i ou un champ (ce pourrait être t), aucun appel par valeur, aucune
    écriture directe à l'étage 3 hors d'une case de tableau. Rend le corps, les __borne(i, t, …) retirés."""
    # 0.70 : sur Lugus, LDT et STT vérifient t[i] en une instruction, plus vite que la lecture sans vérification : il
    # n'y a plus rien à retirer (Dunon fera de même quand il aura les siennes)
    if LDT_STT:
        return corps
    if not (isinstance(fin, tuple) and fin[0] == "appel" and fin[1] == "longueur" and len(fin[2]) == 1
            and fin[2][0][0] == "var"):
        return corps
    t = fin[2][0][1]
    if t == i:
        return corps
    sur = [True]

    def voir(x):
        if not sur[0] or not isinstance(x, (list, tuple)):
            return
        if isinstance(x, list):
            for y in x:
                voir(y)
            return
        if not x:
            return
        g = x[0]
        if g in ("soit", "affecter") and x[1] in (i, t):
            sur[0] = False
        elif g == "appelv":
            sur[0] = False
        elif g == "appel" and x[1] in RACCOURCISSENT:
            sur[0] = False
        elif g == "appel" and x[1] not in ("longueur", "__borne") \
                and any(isinstance(a, tuple) and a and (a[0] in ("champ_ref", "champ") or (a[0] == "var" and a[1] != i))
                        for a in x[2]):
            sur[0] = False
        elif g == "ecrire" and not (x[1] == 3 and isinstance(x[2], tuple) and x[2][0] == "bin" and x[2][1] == "+"
                                    and isinstance(x[2][2], tuple) and x[2][2][0] == "lire"):
            sur[0] = False
        for y in x[1:]:
            voir(y)
    voir(corps)
    if not sur[0]:
        return corps

    def retirer(x):
        if isinstance(x, list):
            return [retirer(y) for y in x]
        if not isinstance(x, tuple) or not x:
            return x
        if (x[0] == "appel" and x[1] == "__borne" and len(x[2]) == 3 and x[2][0][:2] == ("var", i)
                and x[2][1][:2] == ("var", t)):
            return x[2][0]
        return tuple(retirer(y) if isinstance(y, (list, tuple)) else y for y in x)
    return retirer(corps)


def nombre_pour_texte(f, liste, env, ptexte):
    """0.69b : un nombre sûr (un nombre écrit, un calcul, une variable qui n'en reçoit pas d'autre) ne va pas là où l'on a
    écrit « texte » (un soit, un paramètre) : la machine prendrait le nombre pour l'adresse d'un texte. La plus petite
    ligne fautive est dite (vtxc128 dit la même)."""
    params = set(f.params)
    defs = {}
    for st in liste:
        defs.setdefault(st[1], []).append(st[2])

    def affs(x):
        if isinstance(x, list):
            for y in x:
                affs(y)
        elif isinstance(x, tuple) and x:
            if x[0] == "affecter":
                defs.setdefault(x[1], []).append(x[2])
            for y in x[1:]:
                if isinstance(y, (list, tuple)):
                    affs(y)
    affs(f.corps)
    ent = {v for v in defs if v not in params and not env.get(v) and any(st[1] == v for st in liste)}

    def sur(e):
        if not isinstance(e, tuple) or not e:
            return False
        if e[0] == "nombre":
            return True
        if e[0] == "bin" and e[1] in OPS_NOMBRE:
            return True
        if e[0] == "bin" and e[1] == "+":
            return sur(e[2]) and sur(e[3])
        return e[0] == "var" and e[1] in ent
    change = True
    while change:
        change = False
        for v in sorted(ent):
            if not all(sur(x) for x in defs[v]):
                ent.discard(v)
                change = True
    fautes = []
    for st in liste:
        if len(st) > 4 and st[4] == "t" and sur(st[2]):
            fautes.append((st[3], f"ligne {st[3]} : « {st[1]} » est un texte : il ne reçoit pas un nombre "
                                  f"(texte(n) écrit un nombre en texte)"))

    def appels(x):
        if isinstance(x, list):
            for y in x:
                appels(y)
        elif isinstance(x, tuple) and x:
            if x[0] == "appel" and x[1] in ptexte:
                for k, (a, (pn, est)) in enumerate(zip(x[2], ptexte[x[1]])):
                    if est and sur(a):
                        fautes.append((x[3], f"ligne {x[3]} : « {x[1]} » attend un texte (son paramètre « {pn} ») : "
                                             f"il ne reçoit pas un nombre (texte(n) écrit un nombre en texte)"))
            for y in x[1:]:
                if isinstance(y, (list, tuple)):
                    appels(y)
    appels(f.corps)
    if fautes:
        raise VtxError(min(fautes)[1])


def typer_textes(fs, types_champs):
    rtexte = {f.nom for f in fs if f.rtype == "t"}
    # 0.69b : les paramètres déclarés texte, avant que les types de textes deviennent des entiers
    ptexte = {f.nom: [(p, t == "t") for p, t in zip(f.params, f.ptypes)] for f in fs
              if getattr(f, "origine", "") != "prélude" and "t" in f.ptypes}
    rsig = {f.nom: f.rtype for f in fs if est_sig(f.rtype)}   # 0.6x : les fonctions qui rendent une fonction
    sigv = {}                                                # 0.6x : les variables d'un type de fonction
    du_prelude = {f.nom for f in fs if getattr(f, "origine", "") == "prélude"}
    champs = {}
    for _st, cs in types_champs.items():
        for c, t in cs.items():
            champs.setdefault(c, set()).add(t == "t")
    champs_texte = {c for c, v in champs.items() if v == {True}}

    TABLEAUX_DE_TEXTES = {"decouper", "cles", "lignes", "mots", "couper_en_deux", "lister_dossier"}
    TEXTES_RANGES = {"ajouter", "inserer", "ranger", "affirmer", "nier", "__remplir"}   # rangent leurs arguments
    tabtextes = set()
    tabflot = set()
    rtabflot = {f.nom for f in fs if f.rtype == "F"}
    tablog = set()
    rtablog = {f.nom for f in fs if f.rtype == "L"}

    def literal_logique(e):
        # [a, b, c] avec au moins un logique écrit (vrai, faux, inconnu, variable) : un tableau de logiques
        while isinstance(e, tuple) and e and e[0] == "appel" and e[1] == "__remplir" and "__remplir" in du_prelude:
            if e[2][2][0] in ("blit", "qnombre"):
                return True
            e = e[2][0]
        return False

    def tableau_logique(h):
        if not isinstance(h, tuple) or not h:
            return False
        if h[0] == "var":
            return h[1] in tablog
        if h[0] == "appel":
            if h[1] == "copie" and "copie" in du_prelude and len(h[2]) == 1:
                return tableau_logique(h[2][0])
            return h[1] in rtablog or literal_logique(h)
        return False

    def en_code(v):
        # un logique rangé dans un tableau de logiques : son code (vrai et faux écrits : 2 et 1, pas 1 et 0)
        if v[0] == "blit":
            return ("nombre", v[1])
        return ("appel", "entier", [v], ligne_de(v))

    def en_codes_litteral(x):
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir":
            return ("appel", "__remplir", [en_codes_litteral(x[2][0]), x[2][1], en_code(x[2][2])], x[3])
        return x

    def literal_flottant(e):
        # [a, b, c] avec au moins un flottant écrit en chiffres : un tableau de flottants
        while isinstance(e, tuple) and e and e[0] == "appel" and e[1] == "__remplir" and "__remplir" in du_prelude:
            if flottant_ecrit(e[2][2]):
                return True
            e = e[2][0]
        return False

    def tableau_flottant(h):
        if not isinstance(h, tuple) or not h:
            return False
        if h[0] == "var":
            return h[1] in tabflot
        if h[0] == "appel":
            if h[1] == "copie" and "copie" in du_prelude and len(h[2]) == 1:
                return tableau_flottant(h[2][0])
            return h[1] in rtabflot or literal_flottant(h)
        return False

    def poignee(e):
        # t[i] : (« lire », 3, (+, (« lire », 3, (+, t, 2)), i)) : rend t, sinon None
        if (isinstance(e, tuple) and len(e) == 3 and e[0] == "lire" and e[1] == 3 and e[2][0] == "bin" and e[2][1] == "+"
                and e[2][2][0] == "lire" and len(e[2][2]) == 3 and e[2][2][1] == 3 and e[2][2][2][0] == "bin"
                and e[2][2][2][1] == "+" and e[2][2][2][3] == ("nombre", 2)):
            return e[2][2][2][2]
        return None

    def adresse_poignee(a):
        # l'adresse de t[i] dans une écriture : (+, (« lire », 3, (+, t, 2)), i)
        if (isinstance(a, tuple) and a[0] == "bin" and a[1] == "+" and a[2][0] == "lire" and len(a[2]) == 3
                and a[2][1] == 3 and a[2][2][0] == "bin" and a[2][2][1] == "+" and a[2][2][3] == ("nombre", 2)):
            return a[2][2][2]
        return None

    def literal_texte(e):
        # ["a", "b"] : un tableau écrit dont toutes les valeurs sont des textes écrits (0.6f)
        vu = False
        while isinstance(e, tuple) and e and e[0] == "appel" and e[1] == "__remplir" and "__remplir" in du_prelude:
            if e[2][2][0] != "etiq":
                return False
            vu = True
            e = e[2][0]
        return vu

    def tableau_de_textes(h):
        return ((h[0] == "var" and h[1] in tabtextes)
                or (h[0] == "appel" and h[1] in TABLEAUX_DE_TEXTES and h[1] in du_prelude)
                or literal_texte(h))

    def est_texte(e, env):
        if not isinstance(e, tuple) or not e:
            return False
        g = e[0]
        if poignee(e) is not None:
            # t[i] d'un tableau de textes (decouper, cles)
            return tableau_de_textes(poignee(e))
        if g == "etiq":
            return True
        if g == "var":
            return env.get(e[1], False)
        if g == "appel":
            if e[1] in ("fixer", "copier_arn") and len(e[2]) == 1 and e[1] in du_prelude:
                return est_texte(e[2][0], env)
            return e[1] in rtexte
        if g in ("champ_ref", "champ") and len(e) >= 3 and isinstance(e[2], str):
            return e[2] in champs_texte
        if g == "bin" and e[1] == "+":
            return est_texte(e[2], env) or est_texte(e[3], env)
        if g == "appelv" and e[1][0] == "var":
            # 0.6x : l'appel d'une valeur de fonction dont le type dit qu'elle rend un texte
            sv = sigv.get(e[1][1])
            return sv is not None and sig_parts(sv)[1] == "t"
        return False

    def soits(x, acc):
        if isinstance(x, list):
            for y in x:
                soits(y, acc)
        elif isinstance(x, tuple) and x:
            if x[0] == "soit":
                acc.append(x)
            for y in x[1:]:
                if isinstance(y, (list, tuple)):
                    soits(y, acc)

    def vers_texte(e, env):
        return e if est_texte(e, env) else ("appel", "texte", [e], ligne_de(e))

    def rw(x, env):
        if (isinstance(x, tuple) and x and x[0] == "soit" and len(x) > 4 and x[4] == "F" and isinstance(x[2], tuple)
                and x[2][0] == "appel" and x[2][1] == "__remplir" and "__remplir" in du_prelude):
            x = x[:2] + (en_bits_litteral(x[2]),) + x[3:]
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir" and literal_flottant(x):
            # un littéral de flottants : chaque valeur rangée par ses bits (les entiers écrits deviennent des flottants)
            x = en_bits_litteral(x)
        if (isinstance(x, tuple) and x and x[0] == "soit" and len(x) > 4 and x[4] == "L" and isinstance(x[2], tuple)
                and x[2][0] == "appel" and x[2][1] == "__remplir" and "__remplir" in du_prelude):
            x = x[:2] + (en_codes_litteral(x[2]),) + x[3:]
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir" and literal_logique(x):
            # un littéral de logiques : chaque valeur rangée par son code
            x = en_codes_litteral(x)
        if isinstance(x, list):
            r = []
            for y in x:
                y = rw(y, env)
                # afficher(a, b, c) : écrire a, une espace, b, une espace, puis afficher c (avec le retour à la ligne)
                if (isinstance(y, tuple) and y[0] == "expr" and y[1][0] == "appel" and y[1][1] == "afficher"
                        and len(y[1][2]) >= 2 and "afficher" in du_prelude):
                    args, l = y[1][2], y[1][3]
                    for a in args[:-1]:
                        r.append(("expr", ("appel", "__ecrire_t" if est_texte(a, env) else "ecrire", [a], l), y[2]))
                        r.append(("expr", ("appel", "ecrire_car", [("nombre", 1), ("nombre", 32)], l), y[2]))
                    der = args[-1]
                    r.append(("expr", ("appel", "__afficher_t" if est_texte(der, env) else "afficher", [der], l), y[2]))
                    continue
                r.append(y)
            return r
        if not isinstance(x, tuple) or not x:
            return x
        x = tuple(rw(y, env) if isinstance(y, (list, tuple)) else y for y in x)
        g = x[0]
        # les tableaux de flottants : lus comme flottants, écrits par leurs bits
        h = poignee(x)
        if h is not None and tableau_flottant(h):
            return ("appel", "comme_flottant", [x], ligne_de(x))
        if g == "ecrire" and x[1] == 3 and tableau_flottant(adresse_poignee(x[2])):
            return x[:3] + (en_bits(x[3]),) + x[4:]
        if g == "appel" and x[2] and tableau_flottant(x[2][0]) and x[1] in du_prelude:
            if x[1] in ("ajouter", "inserer", "indice", "contient") and len(x[2]) >= 2:
                return ("appel", x[1], x[2][:-1] + [en_bits(x[2][-1])], x[3])
            if x[1] in ("retirer", "enlever"):
                return ("appel", "comme_flottant", [x], x[3])
            if x[1] in ("somme", "trier") and len(x[2]) == 1:
                return ("appel", "__" + x[1] + "_f", x[2], x[3])
        # les tableaux de logiques : lus comme logiques, écrits par leurs codes
        if h is not None and tableau_logique(h):
            return ("appel", "comme_logique", [x], ligne_de(x))
        if g == "ecrire" and x[1] == 3 and tableau_logique(adresse_poignee(x[2])):
            return x[:3] + (en_code(x[3]),) + x[4:]
        if g == "appel" and x[2] and tableau_logique(x[2][0]) and x[1] in du_prelude:
            if x[1] in ("ajouter", "inserer", "indice", "contient") and len(x[2]) >= 2:
                return ("appel", x[1], x[2][:-1] + [en_code(x[2][-1])], x[3])
            if x[1] in ("retirer", "enlever"):
                return ("appel", "comme_logique", [x], x[3])
        if g == "bin" and x[1] == "+" and (est_texte(x[2], env) or est_texte(x[3], env)):
            return ("appel", "__texte_plus", [vers_texte(x[2], env), vers_texte(x[3], env)], ligne_de(x))
        if g == "bin" and x[1] in ("==", "!=") and est_texte(x[2], env) and est_texte(x[3], env):
            c = ("appel", "texte_egal", [x[2], x[3]], ligne_de(x))
            return c if x[1] == "==" else ("bin", "==", c, ("nombre", 0))
        if g == "appel" and len(x[2]) == 1 and est_texte(x[2][0], env):
            if x[1] in ("afficher", "ecrire") and x[1] in du_prelude:
                return ("appel", "__" + x[1] + "_t", x[2], x[3])
            if x[1] == "texte" and "texte" in du_prelude:
                return ("appel", "__texte_t", x[2], x[3])
        # un texte rangé dans le tas y est recopié s'il est écrit dans le programme (voir __texte_tas)
        tas = lambda v, l: ("appel", "__texte_tas", [v], l) if est_texte(v, env) and "__texte_tas" in du_prelude else v
        if g == "construire":
            return x[:2] + ([(ch, tas(v, x[4])) for ch, v in x[2]],) + x[3:]
        if g == "ecrire_champ":
            return x[:3] + (tas(x[3], x[4]),) + x[4:]
        if g == "ecrire" and x[1] == 3 and adresse_poignee(x[2]) is not None:
            return x[:3] + (tas(x[3], x[4]),) + x[4:]
        if g == "appel" and x[1] in TEXTES_RANGES and x[1] in du_prelude and len(x[2]) >= 2:
            return ("appel", x[1], [x[2][0]] + [tas(a, x[3]) for a in x[2][1:]], x[3])
        return x

    for f in fs:
        tabtextes.clear()
        tabflot.clear()
        tabflot.update(p for p, t in zip(f.params, f.ptypes) if t == "F")
        tablog.clear()
        tablog.update(p for p, t in zip(f.params, f.ptypes) if t == "L")
        env = {p: t == "t" for p, t in zip(f.params, f.ptypes)}
        sigv.clear()
        sigv.update((p, t) for p, t in zip(f.params, f.ptypes) if est_sig(t))
        if getattr(f, "origine", "") != "prélude":
            liste = []
            soits(f.corps, liste)
            for st in liste:
                if len(st) > 4 and est_sig(st[4]):
                    sigv[st[1]] = st[4]
                elif isinstance(st[2], tuple) and st[2][0] == "appel" and est_sig(rsig.get(st[2][1])):
                    sigv[st[1]] = rsig[st[2][1]]
            change = True
            while change:
                change = False
                for st in liste:
                    t = st[4] == "t" if len(st) > 4 and st[4] else est_texte(st[2], env)
                    if t and not env.get(st[1]):
                        env[st[1]] = True
                        change = True
                    if st[1] not in tabtextes and tableau_de_textes(st[2]):
                        tabtextes.add(st[1])
                        change = True
                    if st[1] not in tabflot and ((len(st) > 4 and st[4] == "F") or tableau_flottant(st[2])):
                        tabflot.add(st[1])
                        change = True
                    if st[1] not in tablog and ((len(st) > 4 and st[4] == "L") or tableau_logique(st[2])):
                        tablog.add(st[1])
                        change = True
            nombre_pour_texte(f, liste, env, ptexte)
            f.corps = rw(f.corps, env)
        # pour la génération du code, un texte (et la poignée d'un tableau de flottants) est un entier
        f.ptypes = ["e" if t in ("t", "F", "L") else t for t in f.ptypes]
        if f.rtype in ("t", "F", "L"):
            f.rtype = "e"
        f.corps = sans_type_texte(f.corps)
    for cs in types_champs.values():
        for c in cs:
            if cs[c] == "t":
                cs[c] = "e"


def bits_flottant(n):
    """Les bits du flottant (quaternaire, 64 bits) le plus proche de l'entier n (exact pour |n| < 2^51)."""
    return Q64.de_entier(n)


def en_bits(v):
    """Une valeur rangée dans un tableau de flottants : ses bits ; un nombre écrit est converti dès la compilation."""
    if not COMPAT_64:
        # Lugus : un tableau de flottants range des flottants de 128 bits
        # (un mot de 128 bits passé comme un entier : __mot128 ne le tronque pas)
        l = ligne_de(v)
        if v[0] == "xnombre":
            w = ("wnombre", v[1])
        elif v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) and v[3][0] == "xnombre":
            w = ("wnombre", petuar_neg(v[3][1]))
        elif v[0] == "nombre":
            w = ("wnombre", Q128.de_entier(v[1]))
        elif v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) and v[3][0] == "nombre":
            w = ("wnombre", Q128.de_entier(-v[3][1]))
        else:
            w = ("appel", "bits", [("appel", "flottant_petuar", [v], l)], l)
        return ("appel", "__mot128", [w], l)
    if v[0] == "fnombre":
        return ("nombre", v[1])
    if v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) and v[3][0] == "fnombre":
        return ("nombre", Q64.neg(v[3][1]))
    if v[0] == "nombre" and v[1] < 1 << 51:
        return ("nombre", bits_flottant(v[1]))
    if v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) and v[3][0] == "nombre" and v[3][1] < 1 << 51:
        return ("nombre", bits_flottant(-v[3][1]))
    l = ligne_de(v)
    return ("appel", "bits", [("appel", "flottant", [v], l)], l)


def en_bits_litteral(x):
    if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir":
        return ("appel", "__remplir", [en_bits_litteral(x[2][0]), x[2][1], en_bits(x[2][2])], x[3])
    return x


def flottant_ecrit(v):
    f = "fnombre" if COMPAT_64 else "xnombre"
    return v[0] == f or (v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) and v[3][0] == f)


def sans_type_texte(x):
    if isinstance(x, list):
        return [sans_type_texte(y) for y in x]
    if isinstance(x, tuple) and x:
        if x[0] == "soit" and len(x) > 4 and x[4] in ("t", "F", "L"):
            x = x[:4] + ("e",) + x[5:]
        return tuple(sans_type_texte(y) if isinstance(y, (list, tuple)) else y for y in x)
    return x


EXEMPLES = True        # rejouer les exemples écrits (« exemple f(2) == 4 ») à chaque compilation


def programme_des_exemples(src, prelude, optim):
    """Le programme qui rejoue les exemples : les mêmes fonctions, dont le principal calcule chaque exemple (sortie 1 ou
    0, puis il affiche ce que vaut le côté gauche d'une égalité, pour le message). vtxc128 donne les mêmes mots."""
    def principal(a, fs):
        corps = []
        for e, l, _t in a.exemples:
            corps.append(("si", e, [("expr", ("appel", "sortie", [("nombre", 1)], l), l)],
                          [("expr", ("appel", "sortie", [("nombre", 0)], l), l)], l))
            gauche = e[2] if e[0] == "bin" and e[1] == "==" else e
            corps.append(("expr", ("appel", "afficher", [gauche], l), l))
        f = Fonction("principal", [], a.abaisser(corps), 1, [], "e")
        f.rangee = False
        return [x for x in fs if x.nom != "principal"] + [f]
    return _compiler(src, prelude, optim, partition=False, remplacer=principal)


def verifier_exemples(src, exemples, prelude, optim):
    """Les exemples du programme, rejoués sur Lugus émulé (le programme des exemples) ; le premier faux arrête la
    compilation."""
    asm = programme_des_exemples(src, prelude, optim)
    cpu = CPU()
    cpu.charger(assembler(asm))
    try:
        cpu.executer(50_000_000)
    except _spu128.Erreur as e:
        raise VtxError(f"ligne {exemples[0][1]} : les exemples n'ont pas pu être rejoués : {e}") from None
    obtenus = "".join(chr(c & 0x1FFFFF) for c in cpu.texte).split("\n")
    for k, (e, l, texte) in enumerate(exemples):
        bon = k < len(cpu.sortie) and cpu.sortie[k] == 1
        if not bon:
            vu = obtenus[k] if k < len(obtenus) else "?"
            detail = f" : le côté gauche vaut {vu}" if e[0] == "bin" and e[1] == "==" else ""
            raise VtxError(f"ligne {l} : l'exemple « {texte} » est faux{detail}")


def _compiler(src, prelude=True, optim=True, partition=True, melange=None, remplacer=None):
    if remplacer is None:
        PROVENANCE_PLACE[0] = PROVENANCE_DEBUT
    regler_largeur(ENTIER_LARGE_DEFAUT and not COMPAT_64)   # le langage du SPU-64 sur Lugus : l'entier de Dunon
    a = Analyseur(lexer(src))
    a.compat = COMPAT_64
    fs = a.programme()
    surcharger(fs)
    if remplacer is not None:
        fs = remplacer(a, fs)
    elif a.exemples and EXEMPLES:
        global PROVENANCE
        garde = (PROVENANCE, PROVENANCE_PLACE[0], dict(REACTIONS))
        PROVENANCE = False
        try:
            verifier_exemples(src, a.exemples, prelude, optim)
        finally:
            PROVENANCE, PROVENANCE_PLACE[0] = garde[0], garde[1]
            REACTIONS.clear()
            REACTIONS.update(garde[2])
    if a.donnees:
        fs = injecter_donnees(fs, a.donnees)
    if prelude:
        noms = {f.nom for f in fs}
        # le prélude continue la numérotation des textes du programme (un texte écrit dans le prélude a sa propre
        # étiquette, et pas celle d'un texte du programme)
        ap = Analyseur(lexer(PRELUDE, True, prelude=True))
        ap.en_prelude = True
        ap.textes = a.textes
        # 0.859n : une fonction du prélude qui porte le nom d'une fonction du programme reste, sous « __prelude_NOM », pour
        # les appels du prélude (comme vtxc128 depuis la 0.858a, ombres_du_prelude) ; sauf « nouveau »
        pre = []
        for f in ap.programme():
            if f.nom in noms:
                if f.nom == "nouveau" or "__prelude_" + f.nom in noms:
                    continue
                f.nom = "__prelude_" + f.nom
            pre.append(f)
        ombres = {f.nom[10:] for f in pre if f.nom.startswith("__prelude_")}
        if ombres:
            def _ombre(x):
                if isinstance(x, list):
                    return [_ombre(y) for y in x]
                if not isinstance(x, tuple) or not x:
                    return x
                x = tuple(_ombre(y) if isinstance(y, (list, tuple)) else y for y in x)
                if x[0] == "appel" and isinstance(x[1], str) and x[1] in ombres:
                    return ("appel", "__prelude_" + x[1]) + x[2:]
                return x
            for f in pre:
                f.corps = _ombre(f.corps)
        for f in pre:
            f.origine = "prélude"
        fs = fs + pre
    trampoline = resoudre_valeurs(fs)
    typer_textes(fs, a.types_champs)
    if not COMPAT_64:
        vers_lugus(fs)
    # 0.62 : une fonction du programme qui porte le nom d'une fonction intégrée est refusée avant l'élagage, comme
    # vtxc le fait (même si elle n'est jamais appelée)
    for f in fs:
        if getattr(f, "origine", "") != "prélude" and f.nom in INTEGRES:
            raise VtxError(f"ligne {f.ligne} : fonction « {f.nom} » déjà définie")
    gardees = elaguer(fs) if optim else fs
    reserve = {f.nom: f for f in fs if f not in gardees}
    DERNIERE_PARTITION["accords"], DERNIERE_PARTITION["notes"] = [], {}
    if optim and partition:
        DERNIERE_PARTITION["accords"], DERNIERE_PARTITION["notes"] = partitionner(gardees, melange)
    if trampoline and optim:
        # 0.61 : seulement si une fonction gardée appelle par valeur ou en nomme une (le prélude en a, que le programme
        # n'emploie pas)
        trampoline = int(any(_contient_appelv(f.corps) for f in gardees))
    g = Generateur(gardees, optim, a.donnees, reserve)
    g.structs, g.types_champs, g.textes = a.structs, a.types_champs, a.textes
    g.trampoline = trampoline
    return g.generer()


# ---------------------------------------------------------------------------------------------------------------
# Partition automatique des tâches. Une suite d'au moins deux appels de fonctions écrits comme instructions forme un
# accord ; le compilateur calcule ce que chaque appel lit et écrit (zones mémoire, entrées et sorties), range dans une
# même mesure les tâches sans conflit et donne à chaque fonction une note (sa fréquence signature). L'ordre d'exécution
# devient celui de la partition : mesure après mesure. Rien n'est à écrire dans le programme.

TOUT = (None, 0, 1 << 24)          # zone inconnue : tous les étages
# étage 3 : copies des tableaux cumulés par les segments ; 0.859l : dans le cube 1 de l'étage 3 (avant : 0xE00000,
# qui recouvrait les listes libres et le ramasse-miettes du prélude ; docs/vtx-carte-des-roles.md)
COPIES_DEBUT, COPIES_FIN = 0x1000000, 0x1100000
ZONE_COPIES = (3, COPIES_DEBUT, COPIES_FIN)
ES = ("es", 0, 1)                   # entrées et sorties : leur ordre compte
NOTES_NOMS = ["la", "la#", "si", "do", "do#", "ré", "ré#", "mi", "fa", "fa#", "sol", "sol#"]


def nom_note(k):
    """Touche k du piano (0 = la0, 48 = la4) : nom, fréquence sonore, canal optique (grille de 50 GHz depuis 191,30 THz)."""
    octave = (k + 9) // 12
    return f"{NOTES_NOMS[k % 12]}{octave}", 27.5 * 2 ** (k / 12), 191.30 + 0.05 * k


def zone_lire(n):
    et, adr = n[1], n[2]
    if len(n) > 3 and n[3]:
        return n[3]
    if isinstance(et, int):
        if adr[0] == "nombre":
            return (et, adr[1], adr[1] + 1)
        return (et, 0, 1 << 24)
    return TOUT


def zones_conflit(a, b):
    ea, la, ha = a
    eb, lb, hb = b
    if ea == "es" or eb == "es":
        return ea == eb
    if ea is not None and eb is not None and ea != eb:
        return False
    return la < hb and lb < ha


def ensembles_conflit(za, zb):
    return any(zones_conflit(x, y) for x in za for y in zb)


class Effets:
    """Lectures et écritures (zones) de chaque fonction, appels compris (point fixe)."""

    INTEGRES_EFFETS = {"__rompre": ({ES, TOUT}, {ES, TOUT}), "sortie": ({ES}, {ES}), "entrée": ({ES}, {ES}), "bruit": ({ES}, {ES}), "pile": ({ES}, {ES}), "__service": ({ES, TOUT}, {ES, TOUT}),
                       "__borne": ({(3, 0, 1 << 24)}, set()), "gemv": ({(2, 0, 1 << 24)}, {(2, 0, 1 << 24)}),
                       **{n: ({ES, TOUT}, {ES}) for n in ("lire_car", "ecrire_car", "ouvrir_lecture", "ouvrir_ecriture",
                                                          "fermer", "fin_de")}}

    def __init__(self, fonctions):
        self.f = {f.nom: f for f in fonctions}
        self.eff = {n: (set(), set()) for n in self.f}
        change = True
        while change:
            change = False
            for n, f in self.f.items():
                r, w = set(), set()
                self.parcourir(f.corps, r, w)
                if r - self.eff[n][0] or w - self.eff[n][1]:
                    self.eff[n][0].update(r)
                    self.eff[n][1].update(w)
                    change = True

    def appel(self, nom, r, w):
        if nom in self.INTEGRES_EFFETS:
            a, b = self.INTEGRES_EFFETS[nom]
            r |= a
            w |= b
        elif nom in self.f:
            r |= self.eff[nom][0]
            w |= self.eff[nom][1]
        elif nom not in INTEGRES:
            r.add(TOUT)
            w.add(TOUT)

    def parcourir(self, n, r, w):
        if isinstance(n, list):
            for x in n:
                self.parcourir(x, r, w)
            return
        if not isinstance(n, tuple) or not n:
            return
        g = n[0]
        if g == "lire":
            r.add(zone_lire(n))
        elif g == "ecrire":
            et, adr = n[1], n[2]
            if len(n) > 5 and n[5]:
                w.add(n[5])
            elif isinstance(et, int):
                w.add((et, adr[1], adr[1] + 1) if adr[0] == "nombre" else (et, 0, 1 << 24))
            else:
                w.add(TOUT)
        elif g == "asm":
            r.add(TOUT)
            w.add(TOUT)
        elif g == "champ_ref":
            r.add(TOUT)
        elif g == "ecrire_champ":
            w.add(TOUT)
        elif g in ("nouveau_de", "construire"):
            r.add(TOUT)
            w.add(TOUT)
        elif g == "segments" and len(n) > 8 and n[8]:
            r.add(ZONE_COPIES)               # les copies des tableaux cumulés
            w.add(ZONE_COPIES)
        elif g == "appel":
            self.appel(n[1], r, w)
        elif g == "appelv":
            # un appel par valeur : on ne sait pas qui est appelé : tout, et le monde
            r |= {ES, TOUT}
            w |= {ES, TOUT}
        for x in n[1:]:
            if isinstance(x, (tuple, list)):
                self.parcourir(x, r, w)

    def tache(self, st):
        r, w = set(), set()
        self.parcourir(st, r, w)
        return r, w


def indice_de(adr, var):
    """Si l'adresse d'une case de tableau est base + var + c (ou var + c), rend c ; sinon None."""
    def decalage(e):
        if e[0] == "var" and e[1] == var:
            return 0
        if e[0] == "bin" and e[1] in ("+", "-") and e[2][0] == "var" and e[2][1] == var and e[3][0] == "nombre":
            return e[3][1] if e[1] == "+" else -e[3][1]
        return None
    c = decalage(adr)
    if c is not None:
        return c
    if adr[0] == "bin" and adr[1] == "+" and adr[2][0] == "nombre":
        return decalage(adr[3])
    return None


def segments_independants(eff, st):
    """Deux segments d'une même boucle sont-ils indépendants ? Les écritures tableau[i + c] d'un segment ne touchent que
    ses propres indices ; les tableaux cumulés ont une copie par segment ; tout le reste est pris en entier."""
    var, corps = st[1], st[4]
    privees = {c[1]: c[0] for c in (st[8] if len(st) > 8 else ())}
    r, w, wi = set(), set(), set()

    def marche(n):
        if isinstance(n, list):
            for x in n:
                marche(x)
            return
        if not isinstance(n, tuple) or not n:
            return
        if n[0] in ("lire", "ecrire") and len(n) > 3 and n[-1] in privees and isinstance(n[-1], tuple):
            for x in n[2:-1]:
                marche(x)
            return
        if n[0] == "ecrire" and len(n) > 5 and n[5] and isinstance(n[1], int):
            c = indice_de(n[2], var)
            if c is not None:
                wi.add((n[5], c))
                marche(n[2])
                marche(n[3])
                return
        if n[0] in ("lire", "ecrire", "asm", "appel", "appelv", "champ_ref", "ecrire_champ", "nouveau_de", "construire"):
            eff.parcourir(n, r, w)
            return
        for x in n[1:]:
            if isinstance(x, (tuple, list)):
                marche(x)

    marche(corps)
    for z, nom in privees.items():
        if ensembles_conflit({z}, r | w | {zz for zz, _c in wi}):
            raise VtxError(f"ligne {st[5]} : le tableau cumulé « {nom} » est aussi atteint autrement que par son nom dans la "
                           f"boucle (fonction appelée ou adresse calculée) : la somme des segments ne serait pas sûre")
    zones_i = {z for z, _c in wi}
    if ensembles_conflit(w, w) or ensembles_conflit(w, r) or ensembles_conflit(w, zones_i):
        return False
    if ensembles_conflit(zones_i, r):
        return False
    par_zone = {}
    for z, c in wi:
        par_zone.setdefault(z, set()).add(c)
    for z, cs in par_zone.items():
        if len(cs) > 1:
            return False
        for z2 in par_zone:
            if z2 != z and zones_conflit(z, z2):
                return False
    return True


def est_tache(st, fonctions):
    return (st[0] == "expr" and st[1][0] == "appel" and st[1][1] in fonctions and not st[1][1].startswith("__"))


# 0.77 : les lignes des boucles « en bandes » (la forge y fait écrire les cœurs directement dans le cube commun)
LIGNES_BANDES = set()


def partitionner(fonctions, melange=None):
    """Remplace chaque suite d'au moins deux appels de tâches par un accord ordonné mesure par mesure.
    Rend la liste des accords (pour le rapport). melange : graine pour mélanger l'ordre dans chaque mesure (tests)."""
    eff = Effets(fonctions)
    noms = {f.nom for f in fonctions}
    copie_libre = [COPIES_DEBUT]
    notes, accords = {}, []
    hasard = random.Random(melange) if melange is not None else None

    def note_de(nom):
        if nom not in notes:
            notes[nom] = 48 + len(notes)
        return notes[nom]

    def bloc(lst, fn):
        out, i = [], 0
        while i < len(lst):
            st = lst[i]
            if est_tache(st, noms):
                j = i
                while j < len(lst) and est_tache(lst[j], noms):
                    j += 1
                if j - i >= 2:
                    taches = lst[i:j]
                    ef = [eff.tache(t) for t in taches]
                    niveau = []
                    for k in range(len(taches)):
                        nv = 1
                        for m in range(k):
                            rk, wk = ef[k]
                            rm, wm = ef[m]
                            if ensembles_conflit(wk, wm) or ensembles_conflit(wk, rm) or ensembles_conflit(rk, wm):
                                nv = max(nv, niveau[m] + 1)
                        niveau.append(nv)
                    mesures = []
                    for nv in range(1, max(niveau) + 1):
                        m = [(t, note_de(t[1][1]), t[1][1]) for t, n_ in zip(taches, niveau) if n_ == nv]
                        if hasard:
                            hasard.shuffle(m)
                        mesures.append(m)
                    rid = len(accords)
                    accords.append({"id": rid, "fonction": fn, "ligne": ligne_instr(taches[0]), "mesures": mesures})
                    out.append(("accord", rid, mesures))
                    i = j
                    continue
            if st[0] == "segments":
                corps = bloc(st[4], fn)
                st = st[:4] + (corps,) + tuple(st[5:])
                pre, morceaux = deplier_segments(st)
                out.extend(pre)
                n = len(morceaux)
                libres = segments_independants(eff, st)
                noms_s = [f"{fn}·{nom_segment(k, n)}" for k in range(n)]
                cumul = st[8] if len(st) > 8 else ()
                reduction = []
                if cumul:
                    sid, l = st[7], st[5]
                    bases = []
                    for k in range(n):
                        copies = {}
                        for nom_t, zone, et_t, base_t, n_mots in cumul:
                            copies[zone] = (base_t, copie_libre[0], n_mots)
                            copie_libre[0] += n_mots
                        bases.append(copies)
                    if copie_libre[0] > COPIES_FIN:
                        raise VtxError(f"ligne {l} : plus de place pour les copies des tableaux cumulés")
                    neufs = []
                    for k, (m_, copies) in enumerate(zip(morceaux, bases)):
                        jk = f"__cz{sid}"
                        mise_a_zero = [("pour", jk, ("nombre", 0), ("nombre", nm), [
                            ("ecrire", 3, ("bin", "+", ("nombre", cb), ("var", jk, l)), ("nombre", 0), l, (3, cb, cb + nm))],
                            l, 1, "copie" if k else "") for (_b, cb, nm) in copies.values()]
                        boucle = m_[:4] + (remplacer_cumul(m_[4], copies),) + (m_[5], 1, "copie" if k else "")
                        neufs.append(("bloc", mise_a_zero + [boucle]))
                    morceaux = neufs
                    for zone, (nom_t, z_, et_t, base_t, n_mots) in zip([c[1] for c in cumul], cumul):
                        jr = f"__cr{sid}"
                        somme = ("lire", et_t, ("bin", "+", ("nombre", base_t), ("var", jr, l)), z_)
                        for copies in bases:
                            _b, cb, nm = copies[zone]
                            somme = ("bin", "+", somme, ("lire", 3, ("bin", "+", ("nombre", cb), ("var", jr, l)), (3, cb, cb + nm)))
                        reduction.append(("pour", jr, ("nombre", 0), ("nombre", n_mots), [
                            ("ecrire", et_t, ("bin", "+", ("nombre", base_t), ("var", jr, l)), somme, l, z_)], l, 1,
                            "copie" if len(reduction) else ""))
                if libres:
                    mesure = [(m_, note_de(nm), nm) for m_, nm in zip(morceaux, noms_s)]
                    if hasard:
                        hasard.shuffle(mesure)
                    mesures = [mesure]
                else:
                    mesures = [[(m_, note_de(nm), nm)] for m_, nm in zip(morceaux, noms_s)]
                rid = len(accords)
                accords.append({"id": rid, "fonction": fn, "ligne": st[5], "mesures": mesures, "segments": n,
                                "cumul": [c[0] for c in cumul]})
                out.append(("accord", rid, mesures))
                out.extend(reduction)
                i += 1
                continue
            if st[0] == "si":
                st = (st[0], st[1], bloc(st[2], fn), None if st[3] is None else bloc(st[3], fn)) + tuple(st[4:])
            elif st[0] == "tantque":
                st = (st[0], st[1], bloc(st[2], fn)) + tuple(st[3:])
            elif st[0] == "pour":
                st = st[:4] + (bloc(st[4], fn),) + tuple(st[5:])
            out.append(st)
            i += 1
        return out

    for f in fonctions:
        if getattr(f, "origine", "") != "prélude":
            f.corps = bloc(f.corps, f.nom)
    return accords, notes


def partition_texte(accords, notes, carte=None):
    """La partition lisible : une ligne par mesure, une note par tâche. carte : (fichier, ligne) de chaque ligne assemblée."""
    lignes = []
    for a in accords:
        n_t = sum(len(m) for m in a["mesures"])
        ou = f"ligne {a['ligne']}"
        if carte and 1 <= a["ligne"] <= len(carte):
            ou = f"{carte[a['ligne'] - 1][0]}, ligne {carte[a['ligne'] - 1][1]}"
        lignes.append(f"accord {a['id']} dans {a['fonction']} ({ou}) : {n_t} tâches en {len(a['mesures'])} mesure(s)")
        for k, m in enumerate(a["mesures"], 1):
            cases = []
            for _t, note, nom in m:
                nm, hz, thz = nom_note(note)
                cases.append(f"{nm} {nom}")
            lignes.append(f"  mesure {k} : " + " | ".join(cases))
    if notes:
        lignes.append("notes : " + ", ".join(f"{nom} = {nom_note(k)[0]} ({nom_note(k)[1]:.1f} Hz, canal {nom_note(k)[2]:.2f} THz)"
                                         for nom, k in notes.items()))
    return "\n".join(lignes)


CŒURS_LAISSES = 1   # cœurs laissés au système, au navigateur et à l'affichage


def executer(src, entrees=(), max_pas=5_000_000, mem=None, optim=True, dossier=None, partition=True, melange=None):
    asm = compiler(src, optim=optim, dossier=dossier, partition=partition, melange=melange)
    mots = assembler(asm)
    cpu = CPU(dossier=dossier)
    if mem is not None:
        cpu.mem = mem
    cpu.charger(mots)
    cpu.entree.extend(entrees)
    try:
        cpu.executer(max_pas)
    except _spu128.Erreur as e:
        raise VtxError(str(e)) from None
    return cpu, asm, mots


TESTS = [
    ("expansion en ligne : petites fonctions recopiées (structures, flottants, textes, récursion, appels imbriqués)",
     'structure Liste { n, cap, mem }\nstructure P { x, y }\nfonction elem(l: Liste, i) { retour @[l.mem + i]; }\nfonction poser(l: Liste, i, x) { @[l.mem + i] = x; }\nfonction somme2(p: P) { retour p.x + p.y; }\nfonction px(p: P, v) { p.x = v; }\nfonction double(x) { retour x + x; }\nfonction quad(x) { retour double(double(x)); }\nfonction moitie(x, y) { retour x / (y | 1); }\nfonction bump(l: Liste) { retour suivant(l); }\nfonction suivant(l: Liste) { l.n = l.n + 1; retour l.n; }\nfonction rec(x) { retour rec2(x); }\nfonction rec2(x) { si x == 0 { retour 0; } retour rec(x - 1) + 1; }\nfonction fl(x: flottant): flottant { retour x * 0.5; }\nfonction lg(t) { retour longueur(t) * 10 + car(t, 0); }\nfonction cmp(a, b) { retour (a < b) && b != 0; }\nfonction f(x) { retour f(x); }\nfonction principal() {\n    soit l = Liste { n: 4, cap: 4, mem: nouveau(4) };\n    pour i dans 0..4 { poser(l, i, i * i + 1); }\n    soit s = 0;\n    pour i dans 0..4 { s = s + elem(l, i) * double(i) + elem(l, 3 - i); }\n    sortie(s);\n    soit p = P { x: 3, y: 4 };\n    px(p, somme2(p));\n    sortie(p.x);\n    sortie(quad(elem(l, 2)));\n    sortie(moitie(100, 7));\n    sortie(moitie(elem(l, 3), double(2)));\n    sortie(bump(l) + bump(l));\n    sortie(rec(5));\n    sortie(entier(fl(9.0) * 4.0));\n    sortie(lg("vtx"));\n    si s == 0 { sortie(f(1)); }\n    sortie(cmp(1, 2) + cmp(2, 1) * 10 + cmp(1, 0) * 100);\n    sortie(double(double(double(double(1)))));\n    poser(l, elem(l, 0) % 4, elem(l, 1));\n    sortie(elem(l, 1) + elem(l, 2));\n}\n',
     (), [102, 7, 20, 14, 2, 11, 5, 18, 148, 1, 16, 7]),
    ("frontière binaire : binaire, quaternaire et leurs formes sur 32 quits",
     "fonction principal() { sortie(binaire(faux)); sortie(binaire(vrai)); sortie(binaire(inconnu)); "
     "sortie(binaire(variable)); sortie(entier(quaternaire(0))); sortie(entier(quaternaire(1))); "
     "sortie(entier(quaternaire(2))); sortie(entier(quaternaire(3))); sortie(binaire32(0q0123)); "
     "sortie(quaternaire32(binaire32(0q3210_0123_2301_1032))); }",
     (), [0, 1, 2, 3, 1, 2, 0, 3, 12297829382473034375, 3827020110]),
    ("somme de 1 à 10",
     "fonction principal() { soit t = 0; soit i = 10; tantque i != 0 { t = t + i; i = i - 1; } sortie(t); }",
     (), [55]),
    ("cube approfondi (#RRGGBBAA -> #RRRRGGGGBBBBAAAA), champs de 16 bits et quits",
     "fonction principal() { soit p = #3A7F1C80; sortie(p.r); sortie(p.v); sortie(p.b); sortie(p.a); "
     "sortie(p.q(3)); sortie(0q0123); sortie(#3A7F1C); }",
     (), [0x3A3A, 0x7F7F, 0x1C1C, 0x8080, 2, 27, 0x3A3A7F7F1C1C0000]),
    ("complément et produit scalaire",
     "fonction principal() { sortie(~27); sortie(gdot(#01020304, #0A0B0C0D)); sortie(min4(27, 39)); "
     "sortie(max4(27, 39)); sortie(addm4(27, 27)); }",
     (), [2 ** 64 - 28, 120 * 257 * 257, 23, 43, 34]),
    ("mémoire étagée",
     "fonction principal() { @2[7] = 99; @0[100] = 5; soit y = @2[7]; sortie(y); sortie(@0[100] + @2[7]); }",
     (), [99, 104]),
    ("comparaisons non signées",
     "fonction principal() { sortie(3 < 5); sortie(5 < 3); sortie(5 > 3); sortie(3 <= 3); sortie(4 >= 5); "
     "sortie(0 < 0xFFFFFFFF); sortie(7 == 7); sortie(7 != 7); }",
     (), [1, 0, 1, 1, 0, 1, 1, 0]),
    ("opérations bit à bit et division",
     "fonction principal() { sortie(0xF0 & 0x3C); sortie(0xF0 | 0x0F); sortie(0xFF ^ 0x0F); sortie(1 << 10); "
     "sortie(1024 >> 3); sortie(3 <<q 2); sortie(48 >>q 1); sortie(100 / 7); sortie(100 % 7); }",
     (), [48, 255, 240, 1024, 128, 48, 12, 14, 2]),
    ("récursion : fibonacci et factorielle",
     "fonction fib(n) { si n < 2 { retour n; } retour fib(n - 1) + fib(n - 2); } "
     "fonction fact(n) { si n == 0 { retour 1; } retour n * fact(n - 1); } "
     "fonction principal() { sortie(fib(10)); sortie(fact(6)); }",
     (), [55, 720]),
    ("si, sinon et tantque imbriqués",
     "fonction principal() { soit i = 1; soit c = 0; tantque i <= 20 { si i % 3 == 0 { c = c + 1; } "
     "sinon si i == 7 { c = c + 100; } i = i + 1; } sortie(c); }",
     (), [106]),
    ("entrée et sortie",
     "fonction principal() { sortie(entrée() + entrée()); }",
     (5, 7), [12]),
    ("interpolation à 4 coins écrite en vtx",
     "fonction voie(a, b, c, d, u, v, s) { soit wa = (256 - u) * (256 - v); soit wb = u * (256 - v); "
     "soit wc = (256 - u) * v; soit wd = u * v; "
     "retour ((wa * ((a >> s) & 255) + wb * ((b >> s) & 255) + wc * ((c >> s) & 255) + wd * ((d >> s) & 255)) >> 16) & 255; } "
     "fonction interp(a, b, c, d, u, v) { retour (voie(a, b, c, d, u, v, 24) << 24) | (voie(a, b, c, d, u, v, 16) << 16) "
     "| (voie(a, b, c, d, u, v, 8) << 8) | voie(a, b, c, d, u, v, 0); } "
     "fonction principal() { sortie(interp(0x00102030, 0xFF8040C0, 0x10203040, 0x80FF00FF, 64, 192)); "
     "sortie(interp(0x00102030, 0xFF8040C0, 0x10203040, 0x80FF00FF, 0, 0)); "
     "sortie(interp(0x00102030, 0xFF8040C0, 0x10203040, 0x80FF00FF, 256, 256)); }",
     (), None),
    ("constantes, données et boucles pour",
     "constante N = 5; donnees @2[0] = { 10, 20, 30, 40, 50 }; "
     "fonction principal() { soit s = 0; pour i dans 0..N { s = s + @2[i]; } pour i dans 0..2 { s = s + 1; } sortie(s); }",
     (), [152]),
    ("étage variable",
     "fonction lire_e(e, a) { retour @(e)[a]; } "
     "fonction principal() { @(3)[7] = 99; @(2)[7] = 5; sortie(lire_e(3, 7)); sortie(lire_e(2, 7)); sortie(@3[7] + @2[7]); }",
     (), [99, 5, 104]),
    ("logique à court-circuit",
     "fonction f() { sortie(7); retour 1; } "
     "fonction principal() { sortie(0 && f()); sortie(1 || f()); sortie(1 && f()); sortie(!0); sortie(!5); "
     "sortie((3 < 5) && (5 < 9)); sortie((3 > 5) || (2 == 2)); }",
     (), [0, 1, 7, 1, 1, 0, 1, 1]),
    ("prélude : abs, inf, sup, min, max",
     "fonction principal() { sortie(abs(0 - 5)); sortie(inf(0 - 1, 1)); sortie(inf(1, 0 - 1)); "
     "sortie(min(3, 9)); sortie(max(3, 9)); sortie(sup(1, 0 - 1)); }",
     (), [5, 1, 0, 3, 9, 1]),
    ("prélude : gdotn et copier",
     "fonction principal() { @2[0] = #01020304; @2[1] = #05060708; @1[0] = #01010101; @1[1] = #02020202; "
     "sortie(gdotn(2, 0, 1, 0, 2)); copier(3, 10, 2, 0, 2); sortie(@3[10]); sortie(@3[11]); }",
     (), [62 * 66049, 0x0101020203030404, 0x0505060607070808]),
    ("prélude : mélange et poids",
     "fonction principal() { @2[0] = 1; @2[1] = 3; @1[0] = #0A000000; @1[1] = #14000000; "
     "sortie(melange(1, 0, 2, 0, 48, 2)); sortie(poids(0, 13)); sortie(poids(8192, 13)); sortie(poids(1000000, 13)); }",
     (), [70 * 257, 65536, 32768, 0]),
    ("gemv : produit matrice × vecteur en une instruction",
     "fonction principal() { @2[0] = #01020304; @2[1] = #01010101; @2[10] = #01010101; @2[11] = #02020202; "
     "@2[12] = #00000001; @2[13] = #00000001; gemv(2, 2, 0, 10, 100); sortie(@2[100]); sortie(@2[101]); }",
     (), [18 * 66049, 5 * 66049]),
    ("arrêter et continuer",
     "fonction principal() { soit s = 0; pour i dans 0..10 { si i == 3 { continuer; } si i == 7 { arrêter; } s = s + i; } "
     "sortie(s); soit k = 0; tantque vrai { k = k + 1; si k > 4 { arrêter; } } sortie(k); }",
     (), [18, 5]),
    ("alias et, ou, non, étages nommés",
     "fonction principal() { sortie(1 et 0); sortie(1 ou 0); sortie(non 5); sortie(non 0); @PARTAGE[3] = 9; "
     "sortie(@2[3]); sortie(vrai + faux + DISQUE); }",
     (), [0, 1, 0, 1, 9, 4]),
    ("alias entree et données",
     "données @2[0] = { 7 }; fonction principal() { sortie(entree() + @2[0]); }",
     (5,), [12]),
    ("données en segment",
     "donnees @2[10] = { 5, 6, 7 }; fonction principal() { sortie(@2[10] + @2[11] + @2[12]); }", (), [18]),
    ("opérateurs signés",
     "fonction principal() { sortie(-7 ./ 2); sortie(-7 .% 2); sortie(-8 .>> 1); sortie(-1 .< 0); sortie(3 .> -2); "
     "sortie(-5 .<= -5); sortie(2 .>= 3); sortie(7 ./ -2); sortie(-9 .% -4); sortie(signe(-3)); }",
     (), [2 ** 64 - 3, 2 ** 64 - 1, 2 ** 64 - 4, 1, 1, 1, 0, 2 ** 64 - 3, 2 ** 64 - 1, 2 ** 64 - 1]),
    ("tableaux et structures",
     "structure Point { x; y; } tableau pts[4] de Point @PARTAGE[100]; tableau v[8] @2[200]; "
     "fonction principal() { pour i dans 0..4 { pts[i].x = i * 10; pts[i].y = i + 1; v[i] = pts[i].x + pts[i].y; } "
     "sortie(v[3]); sortie(pts[2].y); sortie(@2[105]); }",
     (), [34, 3, 3]),
    ("pas de boucle", "fonction principal() { pour i dans 0..10 par 3 { sortie(i); } }", (), [0, 3, 6, 9]),
    ("grande table en segment",
     "donnees @1[0] = { %s }; fonction principal() { sortie(@1[2999] + @1[1234]); }" % "0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 328, 329, 330, 331, 332, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423, 424, 425, 426, 427, 428, 429, 430, 431, 432, 433, 434, 435, 436, 437, 438, 439, 440, 441, 442, 443, 444, 445, 446, 447, 448, 449, 450, 451, 452, 453, 454, 455, 456, 457, 458, 459, 460, 461, 462, 463, 464, 465, 466, 467, 468, 469, 470, 471, 472, 473, 474, 475, 476, 477, 478, 479, 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776, 777, 778, 779, 780, 781, 782, 783, 784, 785, 786, 787, 788, 789, 790, 791, 792, 793, 794, 795, 796, 797, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807, 808, 809, 810, 811, 812, 813, 814, 815, 816, 817, 818, 819, 820, 821, 822, 823, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996, 997, 998, 999, 1000, 1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009, 1010, 1011, 1012, 1013, 1014, 1015, 1016, 1017, 1018, 1019, 1020, 1021, 1022, 1023, 1024, 1025, 1026, 1027, 1028, 1029, 1030, 1031, 1032, 1033, 1034, 1035, 1036, 1037, 1038, 1039, 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1049, 1050, 1051, 1052, 1053, 1054, 1055, 1056, 1057, 1058, 1059, 1060, 1061, 1062, 1063, 1064, 1065, 1066, 1067, 1068, 1069, 1070, 1071, 1072, 1073, 1074, 1075, 1076, 1077, 1078, 1079, 1080, 1081, 1082, 1083, 1084, 1085, 1086, 1087, 1088, 1089, 1090, 1091, 1092, 1093, 1094, 1095, 1096, 1097, 1098, 1099, 1100, 1101, 1102, 1103, 1104, 1105, 1106, 1107, 1108, 1109, 1110, 1111, 1112, 1113, 1114, 1115, 1116, 1117, 1118, 1119, 1120, 1121, 1122, 1123, 1124, 1125, 1126, 1127, 1128, 1129, 1130, 1131, 1132, 1133, 1134, 1135, 1136, 1137, 1138, 1139, 1140, 1141, 1142, 1143, 1144, 1145, 1146, 1147, 1148, 1149, 1150, 1151, 1152, 1153, 1154, 1155, 1156, 1157, 1158, 1159, 1160, 1161, 1162, 1163, 1164, 1165, 1166, 1167, 1168, 1169, 1170, 1171, 1172, 1173, 1174, 1175, 1176, 1177, 1178, 1179, 1180, 1181, 1182, 1183, 1184, 1185, 1186, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195, 1196, 1197, 1198, 1199, 1200, 1201, 1202, 1203, 1204, 1205, 1206, 1207, 1208, 1209, 1210, 1211, 1212, 1213, 1214, 1215, 1216, 1217, 1218, 1219, 1220, 1221, 1222, 1223, 1224, 1225, 1226, 1227, 1228, 1229, 1230, 1231, 1232, 1233, 1234, 1235, 1236, 1237, 1238, 1239, 1240, 1241, 1242, 1243, 1244, 1245, 1246, 1247, 1248, 1249, 1250, 1251, 1252, 1253, 1254, 1255, 1256, 1257, 1258, 1259, 1260, 1261, 1262, 1263, 1264, 1265, 1266, 1267, 1268, 1269, 1270, 1271, 1272, 1273, 1274, 1275, 1276, 1277, 1278, 1279, 1280, 1281, 1282, 1283, 1284, 1285, 1286, 1287, 1288, 1289, 1290, 1291, 1292, 1293, 1294, 1295, 1296, 1297, 1298, 1299, 1300, 1301, 1302, 1303, 1304, 1305, 1306, 1307, 1308, 1309, 1310, 1311, 1312, 1313, 1314, 1315, 1316, 1317, 1318, 1319, 1320, 1321, 1322, 1323, 1324, 1325, 1326, 1327, 1328, 1329, 1330, 1331, 1332, 1333, 1334, 1335, 1336, 1337, 1338, 1339, 1340, 1341, 1342, 1343, 1344, 1345, 1346, 1347, 1348, 1349, 1350, 1351, 1352, 1353, 1354, 1355, 1356, 1357, 1358, 1359, 1360, 1361, 1362, 1363, 1364, 1365, 1366, 1367, 1368, 1369, 1370, 1371, 1372, 1373, 1374, 1375, 1376, 1377, 1378, 1379, 1380, 1381, 1382, 1383, 1384, 1385, 1386, 1387, 1388, 1389, 1390, 1391, 1392, 1393, 1394, 1395, 1396, 1397, 1398, 1399, 1400, 1401, 1402, 1403, 1404, 1405, 1406, 1407, 1408, 1409, 1410, 1411, 1412, 1413, 1414, 1415, 1416, 1417, 1418, 1419, 1420, 1421, 1422, 1423, 1424, 1425, 1426, 1427, 1428, 1429, 1430, 1431, 1432, 1433, 1434, 1435, 1436, 1437, 1438, 1439, 1440, 1441, 1442, 1443, 1444, 1445, 1446, 1447, 1448, 1449, 1450, 1451, 1452, 1453, 1454, 1455, 1456, 1457, 1458, 1459, 1460, 1461, 1462, 1463, 1464, 1465, 1466, 1467, 1468, 1469, 1470, 1471, 1472, 1473, 1474, 1475, 1476, 1477, 1478, 1479, 1480, 1481, 1482, 1483, 1484, 1485, 1486, 1487, 1488, 1489, 1490, 1491, 1492, 1493, 1494, 1495, 1496, 1497, 1498, 1499, 1500, 1501, 1502, 1503, 1504, 1505, 1506, 1507, 1508, 1509, 1510, 1511, 1512, 1513, 1514, 1515, 1516, 1517, 1518, 1519, 1520, 1521, 1522, 1523, 1524, 1525, 1526, 1527, 1528, 1529, 1530, 1531, 1532, 1533, 1534, 1535, 1536, 1537, 1538, 1539, 1540, 1541, 1542, 1543, 1544, 1545, 1546, 1547, 1548, 1549, 1550, 1551, 1552, 1553, 1554, 1555, 1556, 1557, 1558, 1559, 1560, 1561, 1562, 1563, 1564, 1565, 1566, 1567, 1568, 1569, 1570, 1571, 1572, 1573, 1574, 1575, 1576, 1577, 1578, 1579, 1580, 1581, 1582, 1583, 1584, 1585, 1586, 1587, 1588, 1589, 1590, 1591, 1592, 1593, 1594, 1595, 1596, 1597, 1598, 1599, 1600, 1601, 1602, 1603, 1604, 1605, 1606, 1607, 1608, 1609, 1610, 1611, 1612, 1613, 1614, 1615, 1616, 1617, 1618, 1619, 1620, 1621, 1622, 1623, 1624, 1625, 1626, 1627, 1628, 1629, 1630, 1631, 1632, 1633, 1634, 1635, 1636, 1637, 1638, 1639, 1640, 1641, 1642, 1643, 1644, 1645, 1646, 1647, 1648, 1649, 1650, 1651, 1652, 1653, 1654, 1655, 1656, 1657, 1658, 1659, 1660, 1661, 1662, 1663, 1664, 1665, 1666, 1667, 1668, 1669, 1670, 1671, 1672, 1673, 1674, 1675, 1676, 1677, 1678, 1679, 1680, 1681, 1682, 1683, 1684, 1685, 1686, 1687, 1688, 1689, 1690, 1691, 1692, 1693, 1694, 1695, 1696, 1697, 1698, 1699, 1700, 1701, 1702, 1703, 1704, 1705, 1706, 1707, 1708, 1709, 1710, 1711, 1712, 1713, 1714, 1715, 1716, 1717, 1718, 1719, 1720, 1721, 1722, 1723, 1724, 1725, 1726, 1727, 1728, 1729, 1730, 1731, 1732, 1733, 1734, 1735, 1736, 1737, 1738, 1739, 1740, 1741, 1742, 1743, 1744, 1745, 1746, 1747, 1748, 1749, 1750, 1751, 1752, 1753, 1754, 1755, 1756, 1757, 1758, 1759, 1760, 1761, 1762, 1763, 1764, 1765, 1766, 1767, 1768, 1769, 1770, 1771, 1772, 1773, 1774, 1775, 1776, 1777, 1778, 1779, 1780, 1781, 1782, 1783, 1784, 1785, 1786, 1787, 1788, 1789, 1790, 1791, 1792, 1793, 1794, 1795, 1796, 1797, 1798, 1799, 1800, 1801, 1802, 1803, 1804, 1805, 1806, 1807, 1808, 1809, 1810, 1811, 1812, 1813, 1814, 1815, 1816, 1817, 1818, 1819, 1820, 1821, 1822, 1823, 1824, 1825, 1826, 1827, 1828, 1829, 1830, 1831, 1832, 1833, 1834, 1835, 1836, 1837, 1838, 1839, 1840, 1841, 1842, 1843, 1844, 1845, 1846, 1847, 1848, 1849, 1850, 1851, 1852, 1853, 1854, 1855, 1856, 1857, 1858, 1859, 1860, 1861, 1862, 1863, 1864, 1865, 1866, 1867, 1868, 1869, 1870, 1871, 1872, 1873, 1874, 1875, 1876, 1877, 1878, 1879, 1880, 1881, 1882, 1883, 1884, 1885, 1886, 1887, 1888, 1889, 1890, 1891, 1892, 1893, 1894, 1895, 1896, 1897, 1898, 1899, 1900, 1901, 1902, 1903, 1904, 1905, 1906, 1907, 1908, 1909, 1910, 1911, 1912, 1913, 1914, 1915, 1916, 1917, 1918, 1919, 1920, 1921, 1922, 1923, 1924, 1925, 1926, 1927, 1928, 1929, 1930, 1931, 1932, 1933, 1934, 1935, 1936, 1937, 1938, 1939, 1940, 1941, 1942, 1943, 1944, 1945, 1946, 1947, 1948, 1949, 1950, 1951, 1952, 1953, 1954, 1955, 1956, 1957, 1958, 1959, 1960, 1961, 1962, 1963, 1964, 1965, 1966, 1967, 1968, 1969, 1970, 1971, 1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979, 1980, 1981, 1982, 1983, 1984, 1985, 1986, 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034, 2035, 2036, 2037, 2038, 2039, 2040, 2041, 2042, 2043, 2044, 2045, 2046, 2047, 2048, 2049, 2050, 2051, 2052, 2053, 2054, 2055, 2056, 2057, 2058, 2059, 2060, 2061, 2062, 2063, 2064, 2065, 2066, 2067, 2068, 2069, 2070, 2071, 2072, 2073, 2074, 2075, 2076, 2077, 2078, 2079, 2080, 2081, 2082, 2083, 2084, 2085, 2086, 2087, 2088, 2089, 2090, 2091, 2092, 2093, 2094, 2095, 2096, 2097, 2098, 2099, 2100, 2101, 2102, 2103, 2104, 2105, 2106, 2107, 2108, 2109, 2110, 2111, 2112, 2113, 2114, 2115, 2116, 2117, 2118, 2119, 2120, 2121, 2122, 2123, 2124, 2125, 2126, 2127, 2128, 2129, 2130, 2131, 2132, 2133, 2134, 2135, 2136, 2137, 2138, 2139, 2140, 2141, 2142, 2143, 2144, 2145, 2146, 2147, 2148, 2149, 2150, 2151, 2152, 2153, 2154, 2155, 2156, 2157, 2158, 2159, 2160, 2161, 2162, 2163, 2164, 2165, 2166, 2167, 2168, 2169, 2170, 2171, 2172, 2173, 2174, 2175, 2176, 2177, 2178, 2179, 2180, 2181, 2182, 2183, 2184, 2185, 2186, 2187, 2188, 2189, 2190, 2191, 2192, 2193, 2194, 2195, 2196, 2197, 2198, 2199, 2200, 2201, 2202, 2203, 2204, 2205, 2206, 2207, 2208, 2209, 2210, 2211, 2212, 2213, 2214, 2215, 2216, 2217, 2218, 2219, 2220, 2221, 2222, 2223, 2224, 2225, 2226, 2227, 2228, 2229, 2230, 2231, 2232, 2233, 2234, 2235, 2236, 2237, 2238, 2239, 2240, 2241, 2242, 2243, 2244, 2245, 2246, 2247, 2248, 2249, 2250, 2251, 2252, 2253, 2254, 2255, 2256, 2257, 2258, 2259, 2260, 2261, 2262, 2263, 2264, 2265, 2266, 2267, 2268, 2269, 2270, 2271, 2272, 2273, 2274, 2275, 2276, 2277, 2278, 2279, 2280, 2281, 2282, 2283, 2284, 2285, 2286, 2287, 2288, 2289, 2290, 2291, 2292, 2293, 2294, 2295, 2296, 2297, 2298, 2299, 2300, 2301, 2302, 2303, 2304, 2305, 2306, 2307, 2308, 2309, 2310, 2311, 2312, 2313, 2314, 2315, 2316, 2317, 2318, 2319, 2320, 2321, 2322, 2323, 2324, 2325, 2326, 2327, 2328, 2329, 2330, 2331, 2332, 2333, 2334, 2335, 2336, 2337, 2338, 2339, 2340, 2341, 2342, 2343, 2344, 2345, 2346, 2347, 2348, 2349, 2350, 2351, 2352, 2353, 2354, 2355, 2356, 2357, 2358, 2359, 2360, 2361, 2362, 2363, 2364, 2365, 2366, 2367, 2368, 2369, 2370, 2371, 2372, 2373, 2374, 2375, 2376, 2377, 2378, 2379, 2380, 2381, 2382, 2383, 2384, 2385, 2386, 2387, 2388, 2389, 2390, 2391, 2392, 2393, 2394, 2395, 2396, 2397, 2398, 2399, 2400, 2401, 2402, 2403, 2404, 2405, 2406, 2407, 2408, 2409, 2410, 2411, 2412, 2413, 2414, 2415, 2416, 2417, 2418, 2419, 2420, 2421, 2422, 2423, 2424, 2425, 2426, 2427, 2428, 2429, 2430, 2431, 2432, 2433, 2434, 2435, 2436, 2437, 2438, 2439, 2440, 2441, 2442, 2443, 2444, 2445, 2446, 2447, 2448, 2449, 2450, 2451, 2452, 2453, 2454, 2455, 2456, 2457, 2458, 2459, 2460, 2461, 2462, 2463, 2464, 2465, 2466, 2467, 2468, 2469, 2470, 2471, 2472, 2473, 2474, 2475, 2476, 2477, 2478, 2479, 2480, 2481, 2482, 2483, 2484, 2485, 2486, 2487, 2488, 2489, 2490, 2491, 2492, 2493, 2494, 2495, 2496, 2497, 2498, 2499, 2500, 2501, 2502, 2503, 2504, 2505, 2506, 2507, 2508, 2509, 2510, 2511, 2512, 2513, 2514, 2515, 2516, 2517, 2518, 2519, 2520, 2521, 2522, 2523, 2524, 2525, 2526, 2527, 2528, 2529, 2530, 2531, 2532, 2533, 2534, 2535, 2536, 2537, 2538, 2539, 2540, 2541, 2542, 2543, 2544, 2545, 2546, 2547, 2548, 2549, 2550, 2551, 2552, 2553, 2554, 2555, 2556, 2557, 2558, 2559, 2560, 2561, 2562, 2563, 2564, 2565, 2566, 2567, 2568, 2569, 2570, 2571, 2572, 2573, 2574, 2575, 2576, 2577, 2578, 2579, 2580, 2581, 2582, 2583, 2584, 2585, 2586, 2587, 2588, 2589, 2590, 2591, 2592, 2593, 2594, 2595, 2596, 2597, 2598, 2599, 2600, 2601, 2602, 2603, 2604, 2605, 2606, 2607, 2608, 2609, 2610, 2611, 2612, 2613, 2614, 2615, 2616, 2617, 2618, 2619, 2620, 2621, 2622, 2623, 2624, 2625, 2626, 2627, 2628, 2629, 2630, 2631, 2632, 2633, 2634, 2635, 2636, 2637, 2638, 2639, 2640, 2641, 2642, 2643, 2644, 2645, 2646, 2647, 2648, 2649, 2650, 2651, 2652, 2653, 2654, 2655, 2656, 2657, 2658, 2659, 2660, 2661, 2662, 2663, 2664, 2665, 2666, 2667, 2668, 2669, 2670, 2671, 2672, 2673, 2674, 2675, 2676, 2677, 2678, 2679, 2680, 2681, 2682, 2683, 2684, 2685, 2686, 2687, 2688, 2689, 2690, 2691, 2692, 2693, 2694, 2695, 2696, 2697, 2698, 2699, 2700, 2701, 2702, 2703, 2704, 2705, 2706, 2707, 2708, 2709, 2710, 2711, 2712, 2713, 2714, 2715, 2716, 2717, 2718, 2719, 2720, 2721, 2722, 2723, 2724, 2725, 2726, 2727, 2728, 2729, 2730, 2731, 2732, 2733, 2734, 2735, 2736, 2737, 2738, 2739, 2740, 2741, 2742, 2743, 2744, 2745, 2746, 2747, 2748, 2749, 2750, 2751, 2752, 2753, 2754, 2755, 2756, 2757, 2758, 2759, 2760, 2761, 2762, 2763, 2764, 2765, 2766, 2767, 2768, 2769, 2770, 2771, 2772, 2773, 2774, 2775, 2776, 2777, 2778, 2779, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2787, 2788, 2789, 2790, 2791, 2792, 2793, 2794, 2795, 2796, 2797, 2798, 2799, 2800, 2801, 2802, 2803, 2804, 2805, 2806, 2807, 2808, 2809, 2810, 2811, 2812, 2813, 2814, 2815, 2816, 2817, 2818, 2819, 2820, 2821, 2822, 2823, 2824, 2825, 2826, 2827, 2828, 2829, 2830, 2831, 2832, 2833, 2834, 2835, 2836, 2837, 2838, 2839, 2840, 2841, 2842, 2843, 2844, 2845, 2846, 2847, 2848, 2849, 2850, 2851, 2852, 2853, 2854, 2855, 2856, 2857, 2858, 2859, 2860, 2861, 2862, 2863, 2864, 2865, 2866, 2867, 2868, 2869, 2870, 2871, 2872, 2873, 2874, 2875, 2876, 2877, 2878, 2879, 2880, 2881, 2882, 2883, 2884, 2885, 2886, 2887, 2888, 2889, 2890, 2891, 2892, 2893, 2894, 2895, 2896, 2897, 2898, 2899, 2900, 2901, 2902, 2903, 2904, 2905, 2906, 2907, 2908, 2909, 2910, 2911, 2912, 2913, 2914, 2915, 2916, 2917, 2918, 2919, 2920, 2921, 2922, 2923, 2924, 2925, 2926, 2927, 2928, 2929, 2930, 2931, 2932, 2933, 2934, 2935, 2936, 2937, 2938, 2939, 2940, 2941, 2942, 2943, 2944, 2945, 2946, 2947, 2948, 2949, 2950, 2951, 2952, 2953, 2954, 2955, 2956, 2957, 2958, 2959, 2960, 2961, 2962, 2963, 2964, 2965, 2966, 2967, 2968, 2969, 2970, 2971, 2972, 2973, 2974, 2975, 2976, 2977, 2978, 2979, 2980, 2981, 2982, 2983, 2984, 2985, 2986, 2987, 2988, 2989, 2990, 2991, 2992, 2993, 2994, 2995, 2996, 2997, 2998, 2999", (), [4233]),
    ("hypothèse : annuler et valider",
     "fonction principal() { @2[0] = 7; @2[1] = 8; hypothèse { @2[0] = 100; @2[1] = 200; annuler; } sortie(@2[0]); sortie(@2[1]); "
     "hypothèse { @2[0] = 100; @2[1] = 200; } sortie(@2[0]); sortie(@2[1]); }",
     (), [7, 8, 100, 200]),
    ("hypothèse : condition, valider anticipé, appel de fonction",
     "fonction essayer(x) { hypothèse { @2[5] = x; si x > 10 { annuler; } @2[6] = x * 2; valider; } } "
     "fonction principal() { @2[5] = 1; @2[6] = 2; essayer(3); sortie(@2[5]); sortie(@2[6]); essayer(50); sortie(@2[5]); sortie(@2[6]); }",
     (), [3, 6, 3, 6]),
    ("hypothèse : imbriquées",
     "fonction principal() { @2[0] = 1; hypothèse { @2[0] = 2; hypothèse { @2[0] = 3; } sortie(@2[0]); annuler; } sortie(@2[0]); "
     "hypothèse { @2[0] = 5; hypothèse { @2[0] = 6; annuler; } sortie(@2[0]); } sortie(@2[0]); }",
     (), [3, 1, 5, 5]),
    ("hypothèse : tableaux, étage variable, boucle dans le bloc",
     "tableau t[4] @2[20]; fonction principal() { t[1] = 9; hypothèse { t[1] = 4; t[2] = 5; pour i dans 0..3 { @(1 + (i % 3))[7] = i + 40; } annuler; } "
     "sortie(t[1]); sortie(t[2]); sortie(@1[7] + @2[7] + @3[7]); }",
     (), [9, 0, 0]),
    ("littéral ADN",
     'fonction principal() { sortie(adn"ACGT"); sortie(adn"TTTTTTTTTTTTTTTT"); sortie(adn"U"); sortie(adn"gattaca"); }',
     (), [27, 4294967295, 3, 9156]),
    ("boucle en segments",
     "tableau t[10] @2[0]; fonction principal() { soit k = 3; pour i dans 0..10 en segments { soit x = i * k; t[i] = x + 1; } "
     "pour j dans 0..10 { sortie(t[j]); } pour i dans 5..5 en 16 segments { t[0] = 99; } sortie(t[0]); }",
     (), [1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 1]),
    ("texte, caractères, tas et références",
     "structure P { v; suite: P; } fonction principal() { soit t = \"vtx\"; sortie(longueur(t)); sortie(car(t, 1)); "
     "sortie('\\n'); sortie(texte_egal(t, \"vtx\")); soit a: P = nouveau_de(P); a.v = 7; soit b: P = nouveau_de(P); "
     "b.v = 9; b.suite = a; sortie(b.suite.v + b.v); sortie(a.suite == nul); }",
     (), [3, 116, 10, 1, 16, 1]),
    ("construction de structures",
     "structure N { valeur, gauche: N, droite: N } fonction somme(n: N) { si n == nul { retour 0; } "
     "retour n.valeur + somme(n.gauche) + somme(n.droite); } fonction principal() { "
     "soit a = N { valeur: 1, gauche: N { valeur: 2 }, droite: N { valeur: 3, droite: N { valeur: 4 } } }; "
     "sortie(somme(a)); sortie(a.gauche.gauche == nul); soit b = N {}; sortie(b.valeur); }",
     (), [10, 1, 0]),
    ("logique à quatre valeurs",
     "fonction principal() { soit a: logique = vrai; soit b: logique = faux; soit c = fusion(a, b); "
     "selon c { variable { sortie(1); } autre { sortie(0); } } sortie(entier(anti(inconnu))); sortie(entier(et4(a, c))); "
     "sortie(entier(fusion(2, 1))); sortie(vrai + faux); }",
     (), [1, 3, 3, 3, 1]),
    ("segments cumulant un tableau",
     "tableau h[4] @2[0]; fonction principal() { h[1] = 100; pour i dans 0..20 en 3 segments cumulant h { "
     "soit c = i % 4; h[c] = h[c] + i; } pour j dans 0..4 { sortie(h[j]); } }",
     (), [40, 145, 50, 55]),
    ("division par zéro, moins unaire, priorité",
     "fonction principal() { sortie(5 / 0); sortie(5 % 0); sortie(-1); sortie(6 & 3 == 2); }",
     (), [2 ** 64 - 1, 5, 2 ** 64 - 1, 1]),
    ("SPU-64 : suffixes S (32 bits), LL et Q (128 bits), point profond, deux points profonds",
     "fonction principal() { soit a = 4000000000S; soit b: entier_32 = a + a; sortie(b); soit x = 1.5S; "
     "sortie(bits(x)); sortie(bits(x + 1.0S)); sortie(#0123456789ABCDEF); sortie(bas(#0123456789ABCDEF_FEDCBA9876543210)); "
     "sortie(haut(#0123456789ABCDEF_FEDCBA9876543210)); soit w = 5LL; sortie(w * w); sortie(bits(1.0)); }",
     (), [2 * 4000000000 - 2 ** 32, Q32.depuis(Fraction(3, 2)), Q32.depuis(Fraction(5, 2)), 0x0123456789ABCDEF,
          0xFEDCBA9876543210, 0x0123456789ABCDEF, 25, Q64.depuis(Fraction(1))]),   # Lugus : un entier_petuar, un mot
    ("SPU-64 : adresse longue @[a], cubes par fréquence, étage dynamique",
     "fonction principal() { soit a = cube_adresse(2, 5, 100); @[a] = 7; @[a + 1] = 8; sortie(@[a] + @[a + 1]); "
     "sortie(@2[100]); @2[100] = 9; soit b = cube_adresse(2, 6, 100); @[b] = 11; sortie(@[a] * 100 + @[b]); "
     "soit e = 3; @(e)[a] = 4; sortie(@3[a]); sortie(a >> 62); sortie((a >> 24) & 16777215); }",
     (), [15, 0, 711, 4, 2, 5]),
    ("SPU-64 : le brin (ADN fixé, ARN de travail) : fixer, copier_arn, est_fixe, est_arn",
     "fonction principal() { soit t = \"abc\"; sortie(est_fixe(t)); soit u = copier_arn(t); changer_car(u, 0, 65); "
     "sortie(car(u, 0)); sortie(est_arn(u)); fixer(u); sortie(est_fixe(u)); soit v: texte = copier_arn(u); "
     "changer_car(v, 2, 67); sortie(car(v, 2)); sortie(car(u, 2)); soit k = [1, 2, 3]; fixer_tableau(k); "
     "sortie(est_fixe(k)); soit k2 = copier_arn_tableau(k); k2[0] = 9; sortie(k2[0] + k[0]); }",
     (), [1, 65, 1, 1, 67, 99, 1, 10]),
    ("SPU-64 : mul_haut, mul_haut_signe, IEEE 754 binary64, entier_petuar_signe",
     "fonction principal() { sortie(mul_haut(18446744073709551615, 3)); sortie(mul_haut_signe(0 - 2, 3)); "
     "sortie(vers_ieee64(1.5)); sortie(bits(de_ieee64(4609434218613702656))); soit w = entier_petuar_signe(0 - 5); "
     "sortie(w); }",
     (), [2, 2 ** 64 - 1, 0x3FF8000000000000, Q64.depuis(Fraction(3, 2)), 2 ** 128 - 5]),
    ("SPU-64 : couleurs profondes (16 bits par canal)",
     "fonction principal() { soit c = rgb(255, 128, 0); sortie(c); sortie(c.r); sortie(c.v); sortie(c.b); sortie(c.a); "
     "sortie(rgb16(1, 2, 3)); sortie(#FF8000.r); }",
     (), [0xFFFF808000000000 | 0xFFFF, 65535, 0x8080, 0, 65535, 0x0001000200030000 | 0xFFFF, 65535]),
    ("SPU-64 : 32 quits par mot (tableaux rangés), adn de 32 bases dans un entier",
     "tableau q[100] de quits @2[0]; fonction principal() { pour i dans 0..100 { q[i] = i % 4; } soit s = 0; "
     "pour i dans 0..100 { s = s + q[i]; } sortie(s); sortie(@2[1] == @2[0]); sortie(adn\"TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT\"); "
     "sortie(adn\"CAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\"); }",
     (), [150, 1, 2 ** 64 - 1, 2 ** 64]),
]

# Lugus, le langage natif (COMPAT_64 faux) : le point de matière, le flottant de 128 bits par défaut
TESTS_128 = [
    ("Lugus : le point de matière (couleur écrite, voies, codons, matiere(), melanger, antipoint, avec_…, afficher)",
     "fonction principal() { soit p = #FF8000; sortie(p); sortie(p.r); sortie(p.v); sortie(p.b); sortie(p.transparence); "
     "sortie(entier(p.etat)); soit q = matiere(100, 200, 300, 10, 20, 30, 40, 50); sortie(q); sortie(q.reflet + q.rugosite); "
     "sortie(melanger(p, q, 128)); sortie(antipoint(p)); soit r = avec_reflet(p, 63); sortie(r); sortie(r == p); "
     "sortie(r != p); sortie(point(255, 128, 0) == p); sortie(#01234567_89ABCDEF_FEDCBA98_76543210); "
     "sortie(entier(avec_etat(p, faux).etat)); sortie(bits(point32(1, 2, 3))); }",
     (), [0xFFFFFFFF_80808080_00000000_8003F000, 0xFFFFFFFF, 0x80808080, 0, 63, 2, 0x00000064_000000C8_0000012C_8A51EA32,
          60, 0x80000031_404040A4_00000096_852AE519, 0x00000000_7F7F7F7F_FFFFFFFF_8003F000,
          0xFFFFFFFF_80808080_00000000_BF03F000, 0, 1, 1, 0x01234567_89ABCDEF_FEDCBA98_76543210, 1,
          0x00000001_00000002_00000003_80000000]),
    ("Lugus : le flottant par défaut a 128 bits (littéraux, 1.5D, conversions, tableaux, fonctions mathématiques)",
     "fonction principal() { soit x = 0.1; sortie(bits(x)); sortie(bits(0.1D)); sortie(bits(x + 0.2)); "
     "sortie(bits(flottant(3) / 7.0)); sortie(bits(flottant_64(x))); soit t = [3.5, 1.25, -2.0, 10.0]; trier(t); "
     "pour v: flottant dans t { sortie(bits(v)); } sortie(bits(somme(t))); sortie(bits(racine(2.0))); "
     "sortie(entier(2.75)); sortie(arrondi(2.5)); sortie(bits(sinus(0.0))); sortie(bits(exponentielle(0.0))); "
     "sortie(bits(pi())); sortie(bits(flottant_signe(0 - 4))); sortie(bits(comme_flottant(bits(1.0)))); }",
     (), [Q128.depuis(Fraction(1, 10)), Q64.depuis(Fraction(1, 10)),
          Q128.add(Q128.depuis(Fraction(1, 10)), Q128.depuis(Fraction(2, 10))),
          Q128.div(Q128.depuis(3), Q128.depuis(7)), Q128.vers(Q64, Q128.depuis(Fraction(1, 10))),
          Q128.depuis(-2), Q128.depuis(Fraction(5, 4)), Q128.depuis(Fraction(7, 2)), Q128.depuis(10),
          Q128.depuis(Fraction(51, 4)), Q128.racine(Q128.depuis(2)), 2, 2, Q128.depuis(0), Q128.depuis(1),
          Q128.depuis(Fraction(3141592653589793238462643383279502884197, 10 ** 39)), Q128.depuis(-4), Q128.depuis(1)]),
]

TESTS_128.append(
    ("Lugus : l'entier_64 coupe à 64 bits (calculs, signés, conversions, abs/min/max, paramètre, champ ; 0.859n)",
     'structure S { n: entier_64, m } fonction triple(x: entier_64): entier_64 {     retour x * 3; } fonction principal() {     soit a: entier_64 = 18446744073709551615;     sortie(a + 1);     soit b: entier_64 = a * a;     sortie(b);     sortie(a .< 0);     sortie(a < 5);     soit c: entier_64 = 0 - 7;     sortie(c);     sortie(c ./ 2);     sortie(c .>> 1);     sortie(c .% 3);     sortie(~c);     soit e: entier = c;     sortie(e + 1);     sortie(entier_64(340282366920938463463374607431768211455));     sortie(entier_64(0.0 - 5.0));     sortie(entier_128_signe(c));     soit w: entier_128 = c;     sortie(entier(w));     sortie(abs(c));     sortie(min(c, 5));     sortie(max(c, 5));     sortie(triple(a));     soit d = c + 2;     sortie(d);     sortie(entier(flottant_signe(c)));     soit s = S { n: 0 - 1, m: 0 - 1 };     sortie(s.n);     s.n = s.n + 2;     sortie(s.n);     sortie(c << 60);     sortie(a / 0); } ',
     (), [0, 1, 1, 0, 18446744073709551609, 18446744073709551613, 18446744073709551612, 18446744073709551615, 6, 18446744073709551610, 18446744073709551615, 18446744073709551611, 340282366920938463463374607431768211449, 18446744073709551609, 7, 18446744073709551609, 5, 18446744073709551613, 18446744073709551611, 340282366920938463463374607431768211449, 18446744073709551615, 1, 10376293541461622784, 18446744073709551615]))

TESTS_128.append(
    ("Lugus : les fonctions à état (« : entier? », retour inconnu / variable, selon … vrai(v) ; 0.859n)",
     'fonction chercher(t, v): entier? {     pour i dans 0..longueur(t) {         si t[i] == v {             retour i;         }     }     retour inconnu; } fonction diviser(a, b): entier? {     si b == 0 {         retour variable;     }     retour a / b; } fonction rien(): texte? { } fonction principal() {     soit t = [4, 8, 15, 16];     selon chercher(t, 15) {         vrai(i) { sortie(i); }         inconnu { sortie(0 - 1); }     }     selon chercher(t, 99) {         vrai(i) { sortie(i); }         inconnu { sortie(100); }     }     selon diviser(10, 0) {         vrai(q) { sortie(q); }         variable { sortie(200); }         autre { sortie(300); }     }     selon diviser(10, 2) {         vrai(q) { sortie(q); }         variable { sortie(200); }     }     selon rien() {         vrai(_) { sortie(1); }         inconnu { sortie(400); }     } } ',
     (), [2, 100, 200, 5, 400]))
TESTS_128.append(
    ("Lugus : les fonctions sans nom (fermetures : boîte d'ARN partagée, « vit N », confirmer ; 0.859n)",
     'fonction compteur(depart, pas) { retour fonction() { depart = depart + pas; retour depart; }; } fonction appliquer(g, x) { retour g(x); } fonction principal() { soit a = compteur(0, 1); soit b = compteur(100, 10); a(); a(); b(); sortie(a()); sortie(b()); soit total = 0; soit ajoute = fonction(x) { total = total + x; }; pour i dans 1..5 { ajoute(i); } sortie(total); sortie(appliquer(fonction(v) { retour v * 2 + total; }, 1)); soit r: flottant = 1.5; soit h = fonction() vit 2 { r = r * 2.0; retour 1; }; sortie(h()); sortie(h()); sortie(h()); sortie(entier(r)); soit k = 3; soit m = fonction(y) vit 1 { retour y + k; }; confirmer(m); sortie(m(1)); sortie(m(2)); soit n: entier_64 = entier_64(5); soit moins = fonction(): entier_64 { n = n - entier_64(1); retour n; }; moins(); sortie(moins()); sortie(n); } ',
     (), [3, 120, 10, 12, 1, 1, 1, 12, 4, 5, 3, 3]))
TESTS_128.append(
    ("Lugus : les trois phases d'une fermeture (vive, fanée, morte), raviver, dure, phase ; une mort n'efface que ses places (0.859n)",
     "fonction principal() { soit essais = 0; soit g = fonction() vit 1 { essais = essais + 1; retour essais; }; "
     "sortie(entier(phase(g))); sortie(g()); sortie(entier(phase(g))); sortie(g()); sortie(entier(phase(g))); sortie(g()); "
     "soit total = 10; soit h = fonction() vit 1 { total = total + 1; retour total; }; h(); h(); h(); sortie(total); "
     "soit k = fonction() vit 1 { retour 5; }; k(); raviver(k); sortie(entier(phase(k))); k(); k(); sortie(k()); "
     "soit lent = fonction() dure 100000 { retour 9; }; sortie(lent()); sortie(entier(phase(lent))); "
     "sortie(entier(phase(principal))); }",
     (), [2, 1, 0, 2, 1, 0, 12, 2, 0, 9, 2, 2]))
TESTS_128.append(
    ("Lugus : la date (maintenant, date_annee… date_jour_semaine, date_texte ; 0.859n)",
     "fonction principal() { soit s = 1765000000; sortie(date_annee(s)); sortie(date_mois(s)); sortie(date_jour(s)); "
     "sortie(date_heure(s)); sortie(date_minute(s)); sortie(date_seconde(s)); sortie(date_jour_semaine(s)); "
     "sortie(date_jour(951782400)); sortie(date_mois(951782400)); sortie(longueur(date_texte(s))); "
     "sortie(car(date_texte(s), 4)); sortie(maintenant() > 1764000000); }",
     (), [2025, 12, 6, 5, 46, 40, 6, 29, 2, 19, 45, 1]))
TESTS_128.append(
    ("Lugus : une variable qui reçoit une fonction l'emporte sur la fonction du prélude ou intégrée de même nom (0.859n)",
     'fonction carre(x) { retour x * x; } fonction principal() { soit longueur = 5; soit t = [1, 2, 3]; sortie(longueur(t) + longueur); soit bas = fonction() { retour 7; }; sortie(bas()); soit car = carre; sortie(car(4)); soit haut = bas; sortie(haut()); } ',
     (), [8, 7, 16, 7]))
TESTS_128.append(
    ("Lugus : la voie B, une erreur qui remonte (echouer, essayer … sinon, la branche variable d'un selon, 0.859t)",
     'fonction f(n) { si n > 5 { echouer("grand"); } retour n * 2; } fonction h(n): entier? { si n == 0 { retour inconnu; } retour f(n) + 1; } fonction somme(t) { soit s = 0; pour i dans 0..longueur(t) { s = s + f(t[i]); } retour s; } fonction interne(n) { essayer { retour f(n); } sinon (e) { sortie(longueur(e)); } retour 99; } fonction principal() { sortie(somme([1, 2])); essayer { sortie(somme([1, 9])); sortie(1000); } sinon (e) { sortie(longueur(e)); sortie(e == "grand"); } sortie(interne(2)); sortie(interne(7)); selon h(9) { vrai(v) { sortie(v); } variable { sortie(77); } } selon h(2) { vrai(v) { sortie(v); } variable { sortie(77); } } soit k = 0; essayer { tantque f(k) < 100 { k = k + 1; } } sinon (e) { sortie(k); } soit c = fonction(x) { retour f(x) + 100; }; essayer { sortie(c(1)); sortie(c(10)); } sinon (e) { sortie(55); } essayer { essayer { echouer("a"); } sinon (e) { echouer("bb"); } } sinon (e) { sortie(longueur(e)); } pour i dans 0..4 { essayer { si i == 2 { echouer("x"); } sortie(i); } sinon (e) { sortie(200 + i); } } sortie(f(1) + f(2)); sortie(f(8)); sortie(12345); } ', (), [6, 5, 1, 4, 5, 99, 77, 5, 6, 102, 55, 2, 0, 1, 202, 3, 6]))
TESTS_128.append(
    ("Lugus : une fonction sans nom dans une fonction sans nom (la chaîne des boîtes), la variable de boucle prise par valeur (0.859u)",
     'fonction fabrique(depart) { soit total = depart; retour fonction(pas) { soit compte = 0; retour fonction() { compte = compte + 1; total = total + pas; retour total * 100 + compte; }; }; } fonction principal() { soit f = fabrique(10); soit a = f(1); soit b = f(5); sortie(a()); sortie(a()); sortie(b()); sortie(a()); soit base = 1000; soit g = fonction(x) { soit sa = x * 10; soit h = fonction(y) { soit sb = y + sa; soit k = fonction(z) { sa = sa + 1; retour z + sb + sa; }; retour k(1) + k(1) + base; }; retour h(5); }; sortie(g(2)); soit fs = [0]; retirer(fs); pour i dans 0..4 { ajouter(fs, fonction() { retour i * 10; }); } pour q dans fs { sortie(q()); } pour s: texte dans ["xy", "z"] { soit m = fonction(n) { retour longueur(s) + n; }; sortie(m(10)); } } ', (), [1101, 1202, 1701, 1803, 1095, 0, 10, 20, 30, 12, 11]))
TESTS_128.append(
    ("Lugus : la variable de boucle de deux niveaux au-dessus, le type d'une fonction sans nom, l'entier_32 (0.859v)",
     'fonction principal() { soit fs = [0]; retirer(fs); pour i dans 0..3 { ajouter(fs, fonction() { retour fonction() { retour i * 7; }; }); } pour k dans fs { soit kk = k(); sortie(kk()); } soit v: flottant = 1.5; soit h = fonction(): flottant { retour v * v; }; sortie(entier(h() * 100.0)); soit a: entier_32 = entier_32(0 - 17); sortie(a ./ entier_32(5)); sortie(abs(a)); } ', (), [0, 7, 14, 225, 4294967293, 17]))
TESTS_128.append(
    ("Lugus : quitter(code) arrête le programme et rend son code (0.859w)",
     'fonction principal() { sortie(5); quitter(7); sortie(6); } ', (), [5]))

ERREURS_128 = [
    ("Lugus : un point ne s'additionne pas", "fonction principal() { soit p = #FF8000 + #000001; }"),
    ("Lugus : champ inconnu d'un point", "fonction principal() { soit p = #FF8000; sortie(p.a); }"),
    ("Lugus : poids de melanger écrit", "fonction principal() { soit k = 3; soit p = melanger(#FF8000, #000000, k); }"),
    ("Lugus : un flottant de 128 bits ne se range pas en 64 sans le dire", "fonction principal() { soit d: flottant_64 = 1.5; }"),
    ("Lugus : arrêter ne sort pas d'un essayer (0.859t)",
     "fonction principal() { pour i dans 0..3 { essayer { si i == 1 { arrêter; } } sinon (e) { sortie(1); } } }"),
    ("Lugus : une fonction sans nom ne change pas la variable de boucle (0.859u)",
     "fonction principal() { pour i dans 0..3 { soit f = fonction() { i = 5; retour i; }; sortie(f()); } }"),
]

ERREURS = [
    ("SPU-64 : écrire dans le code (ADN) arrête la machine", "fonction principal() { @0[3] = 1; }"),
    ("SPU-64 : écrire dans un texte fixé", "fonction principal() { soit t = copier_arn(\"ab\"); fixer(t); changer_car(t, 0, 66); }"),
    ("SPU-64 : entier rangé dans un entier_32 sans conversion", "fonction principal() { soit a = 5; soit b: entier_32 = a; }"),
    ("SPU-64 : flottant rangé dans un flottant_32 sans conversion",
     "fonction principal() { soit a = 1.5; soit b: flottant_32 = a; }"),
    ("SPU-64 : nombre trop grand pour 32 bits", "fonction principal() { sortie(4294967296S); }"),
    ("SPU-64 : un flottant écrit pour un flottant_32 porte le suffixe S (pas de double arrondi caché)",
     "fonction principal() { soit b: flottant_32 = 0.1; }"),
    ("champ inconnu dans une construction", "structure P { v } fonction principal() { soit a = P { w: 1 }; }"),
    ("champ donné deux fois", "structure P { v } fonction principal() { soit a = P { v: 1, v: 2 }; }"),
    ("champ inconnu d'une référence", "structure P { v; } fonction principal() { soit a: P = nouveau_de(P); sortie(a.w); }"),
    ("arithmétique sur une référence", "structure P { v; } fonction principal() { soit a: P = nouveau_de(P); sortie(a + 1); }"),
    ("entier rangé dans une référence", "structure P { v; } fonction principal() { soit a: P = 5; }"),
    ("références de structures différentes", "structure P { v; } structure Q { w; } fonction principal() { "
     "soit a: P = nouveau_de(P); soit b: Q = nouveau_de(Q); sortie(a == b); }"),
    ("logique comme condition", "fonction principal() { soit p: logique = vrai; si p { sortie(1); } }"),
    ("tableau cumulé écrit autrement que par addition",
     "tableau h[4] @2[0]; fonction principal() { pour i dans 0..8 en segments cumulant h { h[i % 4] = i; } }"),
    ("variable inconnue", "fonction principal() { sortie(x); }"),
    ("variable au nom d'une constante", "constante K = 3; fonction principal() { soit K = 5; sortie(K); }"),
    ("variable au nom d'une valeur logique", "fonction principal() { soit faux = 0; sortie(faux); }"),
    ("paramètre au nom d'une valeur logique", "fonction f(vrai) { retour vrai; } fonction principal() { sortie(f(4)); }"),
    ("boucle sur un nom de constante", "constante N = 4; fonction principal() { pour N dans 0..3 { sortie(N); } }"),
    ("fonction inconnue", "fonction principal() { f(1); }"),
    ("mauvais nombre d'arguments", "fonction f(a) { retour a; } fonction principal() { f(1, 2); }"),
    ("principal absente", "fonction f() { retour 1; }"),
    ("variable déjà déclarée", "fonction principal() { soit a = 1; soit a = 2; }"),
    ("syntaxe : point-virgule manquant", "fonction principal() { soit a = 1 }"),
    ("nombre trop grand", "fonction principal() { sortie(18446744073709551616); }"),
    ("constante non constante", "constante A = 1 + x; fonction principal() { }"),
    ("étage invalide", "fonction principal() { @5[0] = 1; }"),
    ("arrêter hors d'une boucle", "fonction principal() { arrêter; }"),
    ("annuler hors d'une hypothèse", "fonction principal() { annuler; }"),
    ("retour dans une hypothèse", "fonction principal() { hypothèse { retour 1; } }"),
    ("écriture étage 0 dans une hypothèse", "fonction principal() { hypothèse { @0[5] = 1; } }"),
    ("arrêter sort d'une hypothèse", "fonction principal() { pour i dans 0..3 { hypothèse { arrêter; } } }"),
    ("annuler dans une boucle de l'hypothèse", "fonction principal() { hypothèse { pour i dans 0..3 { annuler; } } }"),
    ("littéral ADN trop long", 'fonction principal() { sortie(adn"' + "ACGT" * 16 + 'A"); }'),
    ("segment qui modifie une variable extérieure", "fonction principal() { soit s = 0; pour i dans 0..8 en segments { s = s + i; } }"),
    ("retour dans un segment", "fonction principal() { pour i dans 0..8 en segments { retour; } }"),
    ("arrêter dans un segment", "fonction principal() { pour i dans 0..8 en segments { arrêter; } }"),
    ("hypothèse dans un segment", "fonction principal() { pour i dans 0..8 en segments { hypothèse { @2[i] = 1; } } }"),
    ("trop de segments", "fonction principal() { pour i dans 0..8 en 65 segments { } }"),
    ("indice hors du tableau", "tableau v[4] @2[0]; fonction principal() { v[9] = 1; }"),
    ("champ inconnu", "structure P { x; } tableau t[2] de P @2[0]; fonction principal() { t[0].z = 1; }"),
    ("structure inconnue", "tableau t[2] de Q @2[0]; fonction principal() { }"),
]


def interp_reference(a, b, c, d, u, v):
    out = 0
    for s in (24, 16, 8, 0):
        va, vb, vc, vd = [(x >> s) & 255 for x in (a, b, c, d)]
        w = ((256 - u) * (256 - v) * va + u * (256 - v) * vb + (256 - u) * v * vc + u * v * vd) >> 16
        out |= (w & 255) << s
    return out


def tests():
    """La suite : les programmes du SPU-64 dans le langage du SPU-64 (COMPAT_64), puis ceux du langage de Lugus."""
    global COMPAT_64
    ok = 0
    ancien = COMPAT_64
    cas = [(t, True) for t in TESTS] + [(t, False) for t in TESTS_128]
    for (nom, src, entrees, attendu), compat in cas:
        COMPAT_64 = compat
        try:
            cpu, _, mots = executer(src, entrees)
            if attendu is None:
                coins = (0x00102030, 0xFF8040C0, 0x10203040, 0x80FF00FF)
                attendu = [interp_reference(*coins, 64, 192), interp_reference(*coins, 0, 0),
                           interp_reference(*coins, 256, 256)]
            statut = cpu.sortie == attendu
            print(f"{'OK ' if statut else 'ÉCHEC'}  {nom}  ({len(mots)} mots, {cpu.pas} pas)")
            if not statut:
                print(f"      obtenu  : {cpu.sortie}\n      attendu : {attendu}")
            ok += statut
        except VtxError as e:
            print(f"ÉCHEC  {nom} : {e}")
    for (nom, src), compat in [(t, True) for t in ERREURS] + [(t, False) for t in ERREURS_128]:
        COMPAT_64 = compat
        try:
            executer(src)
            print(f"ÉCHEC  erreur non détectée : {nom}")
        except VtxError as e:
            print(f"OK   erreur détectée : {nom} -> {e}")
            ok += 1
    COMPAT_64 = True
    import tempfile
    extra = []
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "outil.vtx"), "w", encoding="utf-8").write("fonction double(x) { retour x + x; }\n")
        try:
            cpu, _, _ = executer('importer "outil.vtx";\nfonction principal() { sortie(double(21)); }', dossier=d)
            extra.append(("importer un fichier", cpu.sortie == [42]))
        except VtxError as e:
            extra.append((f"importer un fichier ({e})", False))
    _, _, mots = executer("donnees @1[0] = { %s }; fonction principal() { sortie(1); }" % ", ".join(str(i) for i in range(3000)))
    extra.append((f"3 000 données tiennent en {len(mots)} mots (moins de 3 200)", len(mots) < 3200))
    COMPAT_64 = ancien
    for nom, bon in extra:
        print(f"{'OK ' if bon else 'ÉCHEC'}  {nom}")
        ok += bon
    total = len(cas) + len(ERREURS) + len(ERREURS_128) + len(extra)
    print(f"\n{ok}/{total} tests réussis")
    return ok == total


def quits128(w):
    q = [(w >> (126 - 2 * i)) & 3 for i in range(64)]
    return " ".join("".join(str(d) for d in q[k:k + 16]) for k in range(0, 64, 16))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "test":
        sys.exit(0 if tests() else 1)
    if len(sys.argv) < 3:
        print(__doc__)
        return
    try:
        src = open(sys.argv[2], encoding="utf-8").read()
        dossier = os.path.dirname(os.path.abspath(sys.argv[2]))
        if cmd == "compile":
            print(compiler(src, dossier=dossier), end="")
        elif cmd == "mots":
            mots = assembler(compiler(src, dossier=dossier))
            sortie = sys.argv[3] if len(sys.argv) > 3 else os.path.splitext(sys.argv[2])[0] + ".mots"
            with open(sortie, "w") as f:
                f.write(",".join(map(str, mots)) + ";\n")
            print(f"{len(mots)} mots -> {sortie}")
        elif cmd == "asm":
            mots = assembler(compiler(src, dossier=dossier))
            # un mot de code : deux demi-instructions (la haute d'abord) ; une constante de LDI occupe la moitié qui suit
            litteral = False
            for i, w in enumerate(mots):
                noms = []
                for h in (w >> 64, w & ((1 << 64) - 1)):
                    if litteral:
                        noms.append("(constante)")
                        litteral = False
                        continue
                    n = _spu128.NOMS.get(h >> 48, "?")
                    larg = {1: ".64", 2: ".32"}.get((h >> 32) & 15, "")
                    noms.append(n + larg)
                    litteral = n in ("LDI", "LDIH")
                print(f"{i:06X}  #{w:032X}  {quits128(w)}  {' | '.join(noms)}")
        elif cmd == "molecule":
            REACTIONS.clear()
            compiler(src, dossier=dossier)
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "chimie"))
            import fischer
            for m in REACTIONS.values():
                print(m.rapport())
                sig = fischer.signature(m)
                _, masse = m.formule()
                cols = fischer.colonnes_de(masse, True, sig)
                rang = cols[0] * fischer.COLONNE + sig % fischer.COLONNE
                print(f"  signature #{sig:016X} ; sa place selon Fischer : colonne {cols[0]} (miroir {cols[1]}), "
                      f"étage {fischer.ETAGE}, cube {fischer.FREQUENCE}, case #{fischer.adresse(rang) & 0xFFFFFF:06X}")
            if not REACTIONS:
                print("aucune réaction dans ce programme")
        elif cmd == "pourquoi":
            # vtx128.py pourquoi PROG.vtx [liaison | réaction.liaison] [ENTRÉES…]
            global PROVENANCE
            PROVENANCE = True
            PROVENANCE_PLACE[0] = PROVENANCE_DEBUT
            REACTIONS.clear()
            quoi = sys.argv[3] if len(sys.argv) > 3 and not re.match(r"^-?\d", sys.argv[3]) else None
            entrees = [int(x, 0) for x in sys.argv[4 if quoi else 3:]]
            cpu, _, _ = executer(src, entrees, dossier=dossier, max_pas=2_000_000_000)
            if cpu.sortie:
                print("sorties : " + ", ".join(str(v) for v in cpu.sortie))
            if cpu.texte:
                print("texte : " + "".join(chr(c & 0x1FFFFF) for c in cpu.texte).rstrip("\n").replace("\n", " / "))
            lire = lambda a: cpu.lire((3 << 62) | a)  # noqa: E731
            for m in REACTIONS.values():
                if not getattr(m, "traces", None):
                    continue
                cibles = list(m.traces) if quoi is None else [q.split(".")[-1] for q in [quoi]
                                                               if "." not in q or q.split(".")[0] == m.nom]
                if quoi is None:
                    # sans question : ce que rend la réaction, ou ce que ses atomes de bout de chaîne ont lu
                    bouts = [e for a in m.atomes if not a.sorties for e in a.entrees]
                    cibles = [m.resultat] if m.resultat in m.traces else list(dict.fromkeys(bouts))
                cibles = [c for c in cibles if c in m.traces or c in m.params]
                if cibles:
                    print(f"\nréaction {m.nom} :")
                    for c in cibles:
                        print("\n".join(pourquoi(m, c, lire, "  ")))
        elif cmd == "partition":
            _a, carte, _l = compiler_complet(src, dossier=dossier, nom=os.path.basename(sys.argv[2]))
            print(partition_texte(DERNIERE_PARTITION["accords"], DERNIERE_PARTITION["notes"], carte)
                  or "aucun accord : pas de suite d'appels de tâches")
        elif cmd == "run":
            cpu, _, mots = executer(src, [int(x, 0) for x in sys.argv[3:]], dossier=dossier, max_pas=2_000_000_000)
            print(f"{len(mots)} mots, {cpu.pas} instructions exécutées")
            for v in cpu.sortie:
                print(f"sortie : {v}  (#{v:032X})")
            if cpu.texte:
                print("".join(chr(c & 0x1FFFFF) for c in cpu.texte), end="")
        else:
            print(__doc__)
    except VtxError as e:
        print(f"erreur : {e}", file=sys.stderr)
        m = re.match(r"ligne (\d+)", str(e))
        if m:
            lignes = open(sys.argv[2], encoding="utf-8").read().splitlines()
            if 1 <= int(m.group(1)) <= len(lignes):
                print(f"    {lignes[int(m.group(1)) - 1].strip()}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
