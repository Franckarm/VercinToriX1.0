#!/usr/bin/env python3
"""vtx128 : le compilateur de Vercintorix pour Lugus, le SPU-128 (point de matière, deux instructions par mot, la
largeur dans chaque instruction). Spécification : docs/specification-spu128.md ; conception : docs/archives/vtx-spu128-conception.md.

Premier temps (celui-ci) : le langage du SPU-64, tel quel, sur Lugus. L'entier a 64 bits, chaque opération entière est
jouée à la largeur 64 (w = 1) ; l'adresse courte de Lugus (64 bits hauts nuls) est celle du SPU-64, si bien que le tas,
les textes, le ramasse-miettes et le brin gardent leurs adresses ; le flottant de 64 bits est celui de Lugus à cette
largeur. Le générateur écrit l'assembleur du SPU-64, que `lugus_asm` traduit instruction par instruction (ADD -> ADD.64,
FADD -> FADD.64 …). 0.948 : 128 bits ou 64, jamais 32. Deuxième temps : les types natifs de 128 bits (le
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
import copy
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
from qflot import Q64, Q128  # noqa: E402
from fractions import Fraction  # noqa: E402

sys.setrecursionlimit(20000)              # 0.956 : un tableau écrit de 256 nombres est une expression très imbriquée (vtxc128 n'a pas cette limite)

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
    def __init__(self, message=""):
        # 0.940 : un nom que la portée a distingué (« x·2 », portees) se dit comme il est écrit
        super().__init__(re.sub(r"·\d+", "", message) if isinstance(message, str) else message)


DIRECTIVES = (".LIGNE", ".FONCTION", ".VAR", ".TACHE", ".ACCORD_FIN")


def entier(s):
    return _spu64.entier(s)


# ---- de l'assembleur du SPU-64 à celui de Lugus : les opérations entières à la largeur 64, les flottants du SPU-64 à
# leur largeur, les conversions à la largeur de l'entier (0.948 : plus rien à 32 bits).
A_LA_LARGEUR_64 = {"ADD", "SUB", "MUL", "SHL4", "SHR4", "ADDI", "SUBI", "SHL", "SHR", "DIV", "MOD", "CMP", "CMPI", "MIN",
                   "MAX", "CMP3", "ADDM4", "AND", "OR", "XOR", "SAR", "LDIS", "LDIU", "DIVS", "MODS", "MULHS", "ETG",
                   "ETGX", "ADC", "SBC", "MULHU", "QEGAL", "COMPTE", "ENTC", "SYS", "LDQ", "STQ", "ET4", "OU4", "NON4",
                   "ANTI", "EXQ", "GDOT", "GEMV", "FADD", "FSUB", "FMUL", "FDIV", "FEQ", "FLT", "FLE", "FSQRT", "FNEG",
                   "FETAT", "FCMP", "FVIEEE", "FDIEEE"}
CONVERSIONS = {"ITOF": "ITOF.64 {},#1", "ITOFS": "ITOFS.64 {},#1", "FTOI": "FTOI.64 {},#1", "FROUND": "FROUND.64 {},#1"}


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
            # écrite par le générateur pour Lugus : .L toute la largeur (128 bits), .64 telle quelle
            sortie.append(f"{tete}    {mn[:-2] if mn.endswith('.L') else mn} {args}")
        elif large and mn in ENTIERS_LARGES:
            sortie.append(f"{tete}    {mn} {args}")
        elif large and mn in CONVERSIONS_LARGES:
            sortie.append(f"{tete}    " + CONVERSIONS_LARGES[mn].format(args))
        elif mn in A_LA_LARGEUR_64:
            sortie.append(f"{tete}    {mn}.64 {args}")
        elif mn in CONVERSIONS:
            sortie.append(f"{tete}    " + CONVERSIONS[mn].format(args))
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
    r"""(?P<ws>\s+)|(?P<comment>//[^\n]*)|(?P<bloc>/\*)|(?P<fstr>f"(?:\\.|[^"\\])*")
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
    |(?P<apres>[dD]['’][aA][pP][rR][èeÈEéÉêÊ][sS])(?!\w)|(?P<npas>[nN]['’][eE][sS][tT][ \t]+[pP][aA][sS])(?!\w)
    |(?P<car>'(?:\\u\{[0-9A-Fa-f]*\}|\\.|[^'\\\n])')|(?P<str>"(?:\\.|[^"\\])*")|(?P<strf>«(?:\\.|[^»\\])*»|“(?:\\.|[^”\\])*”)
    |(?P<id>[^\W\d]\w*)
    |(?P<op><<q|>>q|<<=|>>=|\.\.=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|->|<<|>>|<=|>=|==|!=|&&|\|\||\.>>|\.<=|\.>=|\.<|\.>|\./|\.%|\.\.|[-+*/%&|^~<>=@\[\](){};,.!:?×÷°·])""",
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


ECHAPPEMENTS = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "0": "\0"}


def echappements(t, ligne):
    """Texte entre guillemets ou apostrophes : \\n, \\t, \\r (0.956), \\\\, \\', \\", \\0."""
    out, i = [], 0
    while i < len(t):
        if t[i] == "\\":
            if t[i + 1:i + 2] == "u":
                # 0.943 : \u{e9} : un caractère par son numéro (en base 16)
                m = re.match(r"\{([0-9A-Fa-f]{1,6})\}", t[i + 2:])
                if not m or int(m.group(1), 16) > 0x10FFFF:
                    raise VtxError(f"ligne {ligne} : \\u{{…}} : un numéro de caractère en base 16 (\\u{{e9}})")
                out.append(chr(int(m.group(1), 16)))
                i += 2 + m.end()
                continue
            if i + 1 >= len(t) or t[i + 1] not in ECHAPPEMENTS:
                raise VtxError(f"ligne {ligne} : signe inconnu après « \\ » dans un texte (connus : \\n, \\t, \\r, \\0, \\\\, \\', \\\", \\u{{e9}}) « {t[i + 1:i + 2]} »")
            out.append(ECHAPPEMENTS[t[i + 1]])
            i += 2
        else:
            out.append(t[i])
            i += 1
    return "".join(out)


DEBUT_DUNON = re.compile(r"\ufeff?(?:[ \t\r\n\ufeff]|//[^\n]*(?:\n|$))*dunon[ \t]*(?:;|\r|\n|$|//)")


def lexer(src, compat=None, prelude=False):
    """Les jetons. compat : les couleurs écrites au sens du SPU-64 (le prélude, et COMPAT_64)."""
    compat = COMPAT_64 if compat is None else compat
    # 0.939 : le programme commence par « dunon; » : 1.5 est un flottant de 64 bits (comme vtxc128 depuis la 0.859b)
    f64 = not compat and DEBUT_DUNON.match(src) is not None
    src = ADN_LIT.sub(_adn_valeur, src)
    jetons = Jetons()
    ligne = jetons_de(src, jetons, 1, compat, f64)
    jetons.append(("eof", None, ligne))
    jetons.bruts.append("")
    if not prelude and src is not PRELUDE:
        jetons = retraits(jetons)
        jetons = modules(jetons)
        jetons = fonctions_adn(jetons)
        jetons = phrases(jetons)
        jetons = ecriture(jetons)
        jetons = regions(jetons)
        jetons = portees(jetons)
    return cubes_nommes(jetons)


FORME = re.compile(r":([<>^]?)(0?)(\d*)(?:\.(\d+))?$")


def saut_forme(t, i):
    """0.958 : dans l'accolade d'un texte f, la place qui suit le signe, le texte ou le caractère écrit en i ; -1 : un texte n'y finit pas"""
    if t[i] == "'" and t[i + 2:i + 3] == "'" and t[i + 1] != "\\":
        return i + 3
    if t[i] != '"':
        return i + (2 if t[i] == "\\" else 1)
    if t[i - 1] == "f" and not (t[i - 2].isalnum() or t[i - 2] == "_"):
        return fin_forme(t, i + 1) + 1 or -1
    i += 1
    while i < len(t) and t[i] not in '"\n':
        i += 2 if t[i] == "\\" else 1
    return i + 1 if t[i:i + 1] == '"' else -1


def fin_forme(t, i):
    """0.958 : le guillemet qui ferme le texte f commencé en i, ceux de ses accolades sautés ; -1 : on ne le trouve pas ainsi"""
    prof = 0
    while i < len(t):
        c = t[i]
        if prof == 0 and c == '"':
            return i
        if prof == 0 and (c == "\\" or c in "{}" and t[i + 1:i + 2] == c):
            i += 2
        elif prof == 0:
            prof = c == "{"
            i += 1
        else:
            prof += (c in "{([") - (c in "})]")
            i = saut_forme(t, i)
            if i < 0:
                return -1
    return -1


def texte_forme(t, jetons, ligne, compat, f64):
    """0.943 : f"il y a {n} choses, à {x:.2} près" : ("il y a " + texte(n) + " choses, à " + decimales(x, 2) + " près") ; {n:5} : sur
    cinq places, à droite (< à gauche, ^ au milieu, 05 : des zéros devant) ; {{ et }} : les accolades elles-mêmes"""
    def mettre(*js):
        for k, v in js:
            jetons.append((k, v, ligne))
            jetons.bruts.append(str(v))
    mettre(("op", "("))
    i, mot, vide = 0, "", True
    while i <= len(t):
        c = t[i:i + 1]
        if c == "\\":
            mot += t[i:i + 2]
            i += 2
            continue
        if c in ("{", "}") and c and t[i + 1:i + 2] == c:
            mot += c
            i += 2
            continue
        if c == "}":
            raise VtxError(f"ligne {ligne} : « }} » seul dans un texte f\"…\" (écrivez }}}} )")
        if c not in ("", "{"):
            mot += c
            i += 1
            continue
        if mot or not c and vide:
            mettre(*([] if vide else [("op", "+")]), ("str", echappements(mot, ligne)))
            mot, vide = "", False
        if not c:
            break
        f, prof = i + 1, 1
        while f < len(t):
            prof += (t[f] in "{([") - (t[f] in "})]")
            if prof == 0:
                break
            f = max(saut_forme(t, f), f + 1)
        f = min(f, len(t))
        dedans = t[i + 1:f]
        if f == len(t) or not dedans.strip():
            raise VtxError(f"ligne {ligne} : « {{ » sans valeur ou sans « }} » dans un texte f\"…\" (écrivez {{{{ pour l'accolade)")
        m = FORME.search(dedans)
        cote, zero, large, apres = m.groups() if m else ("", "", "", None)
        if m:
            dedans = dedans[:m.start()]
        if not vide:
            mettre(("op", "+"))
        vide = False
        if large:
            mettre(("id", "completer_gauche" if zero else "aligner_gauche" if cote == "<" else "centrer" if cote == "^" else "aligner_droite"),
                   ("op", "("))
        mettre(("id", "texte" if apres is None else "decimales"), ("op", "("))
        jetons_de(dedans, jetons, ligne, compat, f64, False)
        mettre(*([("op", ","), ("num", int(apres))] if apres is not None else []), ("op", ")"))
        if large:
            mettre(("op", ","), ("num", int(large)), *([("op", ","), ("num", 48)] if zero else []), ("op", ")"))
        i = f + 1
    mettre(("op", ")"))


def ligne_impaire(src, ligne):
    """0.945 : un texte ne se ferme pas : si une seule ligne du programme a un nombre impair de « " », c'est elle ; sinon, ligne"""
    seule, n, k, i = 0, 1, 0, 0
    while i <= len(src):
        x = src[i:i + 1]
        if x in ("\n", ""):
            if k % 2:
                if seule:
                    return ligne
                seule = n
            n, k = n + 1, 0
        elif x == "\\":
            i += 1
        elif x == '"':
            k += 1
        elif x == "'" and src[i + 1:i + 3] == "\"'":
            i += 2
        elif x == "/" and k % 2 == 0 and src[i + 1:i + 2] == "/":
            i = (src + "\n").index("\n", i)
            continue
        i += 1
    return seule or ligne


def jetons_de(src, jetons, ligne, compat, f64, colonnes=True):
    """les jetons d'un texte, à la suite ; rend la ligne où il finit"""
    pos, rang = 0, 0
    while pos < len(src):
        if len(jetons.bruts) < len(jetons):
            jetons.bruts.append(texte)
        m = JETON.match(src, pos)
        if not m:
            if src[pos] in '"«“' or src.startswith('f"', pos):
                ligne = ligne_impaire(src, ligne) if colonnes and src[pos] in 'f"' else ligne
                ferme = {"«": "»", "“": "”"}.get(src[pos], '"')
                raise VtxError(f"ligne {ligne} : un texte s'ouvre ici et ne se ferme pas (« {ferme} » manquant)")
            raise VtxError(f"ligne {ligne} : caractère inattendu {src[pos]!r}")
        genre, texte = m.lastgroup, m.group()
        pos = m.end()
        if genre in ("ws", "comment"):
            ligne += texte.count("\n")
            continue
        if genre == "bloc":
            # 0.943 : /* … */, l'un dans l'autre s'il le faut
            debut, prof = ligne, 1
            while prof:
                m = re.compile(r"/\*|\*/|\n").search(src, pos)
                if not m:
                    raise VtxError(f"ligne {debut} : commentaire « /* » sans « */ »")
                pos = m.end()
                ligne += m.group() == "\n"
                prof += {"/*": 1, "*/": -1}.get(m.group(), 0)
            continue
        if ligne != rang and colonnes:
            rang = ligne
            marge = src[src.rfind("\n", 0, m.start()) + 1:m.start()].replace("\ufeff", "").replace("\r", "")
            if not marge.strip(" \t"):
                jetons.debuts[len(jetons)] = len(marge.expandtabs(4)) + 1
        if genre == "fstr":
            fin = fin_forme(src, m.start() + 2)      # 0.958 : f"{trouver(ages, "Ana")} ans"
            if fin >= 0:
                pos, texte = fin + 1, src[m.start():fin + 1]
            texte_forme(texte[2:-1], jetons, ligne, compat, f64)
            ligne += texte.count("\n")
            continue
        if genre in ("apres", "npas"):
            jetons.append(("id", "d'après" if genre == "apres" else "n'est pas", ligne))       # 0.944
        elif genre == "id":
            if texte in ALIAS:
                k2, v2 = ALIAS[texte]
                jetons.append((k2, v2, ligne))
            else:
                jetons.append(("kw" if texte in MOTS_CLES else "id", texte, ligne))
        elif genre == "op":
            if texte == ";" and (not jetons or jetons[-1][0] == "op" and jetons[-1][1] in (";", "{", ":", "?")):
                continue                          # 0.945 : un « ; » de trop ne dit rien
            jetons.append(("op", {"×": "*", "÷": "/"}.get(texte, texte), ligne))
        elif genre == "car":
            jetons.append(("num", ord(echappements(texte[1:-1], ligne)), ligne))
        elif genre in ("str", "strf"):
            if genre == "strf":                   # 0.945 : « Bonjour » (les blancs du bord ne comptent pas), “Bonjour”
                texte = texte[0] + re.sub(r"^[ \xa0\u202f]|[ \xa0\u202f]$", "", texte[1:-1]) + texte[-1]
            jetons.append(("str", echappements(texte[1:-1], ligne), ligne))
            # 0.945 : un texte de plusieurs lignes, et un mot collé à sa fin : c'est à son début que le « " » manque
            if "\n" in texte and re.match(r"\w", src[pos:pos + 1]):
                ligne = ligne_impaire(src, ligne) if colonnes and texte[0] == '"' else ligne
                raise VtxError(f"ligne {ligne} : un texte s'ouvre ici et ne se ferme pas (« {texte[-1]} » manquant)")
            ligne += m.group().count("\n")        # 0.943 : un texte sur plusieurs lignes (comme vtxc128)
        elif genre == "flt" and not compat and not f64:
            # Lugus : un nombre à virgule est un flottant de 128 bits (le flottant par défaut) ; 1.5D en garde 64
            jetons.append(("pqf", bits_petuar_decimal(texte.replace("_", ""), ligne), ligne))
        elif genre in ("flt", "dbl"):
            jetons.append(("flt", bits_quaternaire(Q64, texte.rstrip("D").replace("_", ""), ligne), ligne))
        elif genre in ("sflt", "num32"):
            raise VtxError(f"ligne {ligne} : " + plus_de_32(texte))                                       # 1.5S, 5S
        elif genre == "pqf":
            jetons.append(("pqfq", bits_petuar_decimal(texte[:-1].replace("_", ""), ligne), ligne))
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
    return ligne


AFFECTE = {"+=": "+", "-=": "-", "*=": "*", "/=": "/", "%=": "%", "&=": "&", "|=": "|", "^=": "^", "<<=": "<<", ">>=": ">>"}
FERME = {"(": ")", "[": "]", "{": "}"}


# ---- 0.944 : la grammaire de vtx (docs/vtx-langage.md, section 35)
SANS_ACCENT = {a: b for bloc, b in (("àáâãäå", "a"), ("ç", "c"), ("èéêë", "e"), ("ìíîï", "i"), ("ñ", "n"), ("òóôõö", "o"), ("ùúûü", "u"),
                                    ("ýÿ", "y")) for a in bloc}
# les mots qui ne sont des mots du langage qu'à leur place
MOTS_DE_PLACE = ("structure enumeration reaction tableau type supposons parmi retenir alors noter ecarter exige garantit exemple comme par en "
                 "segments bandes autre essayer echouer refuser region cumulant taranis_dire taranis_sans_prisme est devient rend pourquoi touche rien lecture memoire monde relatif entier_relatif cube dunon hex tracer taranis importer vrai faux inconnu variable nul "
                 "afficher ecrire").split()
SEULS_SUR_LEUR_LIGNE = "dunon hex tracer taranis taranis_dire taranis_sans_prisme".split()     # 0.949 : seules sur leur ligne, sans « ; »
TYPES_DE_PLACE = "relatif entier_relatif dico dico_nombres".split()
CHAMPS_DU_POINT = "r v b etat reflet lumiere transparence profondeur rugosite".split()
# ceux qui rendent 1 ou 0 : une question sur eux a deux réponses
QUESTIONS = ("contient existe commence_par finit_par contient_texte est_vide egal_sans_casse texte_egal est_espace est_majuscule est_minuscule "
             "est_alphanumerique est_ponctuation est_hexadecimal est_ascii est_controle est_lettre est_chiffre est_pair est_impair "
             "est_puissance_de_deux est_fini est_trie presque_egal lire_bit pile_ou_face hasard_chance").split()
COMPARE = ("==", "!=", "<", "<=", ">", ">=", ".<", ".<=", ".>", ".>=", "&&", "||")
STRUCTURE = ("fonction reaction structure enumeration constante soit pour dans tantque si sinon selon retour tableau type supposons parmi retenir est "
             "devient rend exemple").split()
MOTS_DE_PLACE_SEULS = MOTS_DE_PLACE[:MOTS_DE_PLACE.index("afficher")]
OUVRE_LIGNE = ("(", "[", "@", "!", "~", "}", ")", "]")
APRES_ATTEND = ("est", "devient", "d'après", "n'est pas")


def plier(m, accents=False):
    """le mot sans ses majuscules (et sans ses accents)"""
    m = "".join(chr(ord(c) + 32) if "A" <= c <= "Z" or "À" <= c <= "Þ" and c != "×" else c for c in m)
    return "".join(SANS_ACCENT.get(c, c) for c in m) if accents else m


class Mot:
    """un jeton que l'on peut changer sur place"""
    __slots__ = ("k", "v", "l", "brut")

    def __init__(self, k, v, l, brut=None):
        self.k, self.v, self.l, self.brut = k, v, l, str(v) if brut is None else brut


def langue():
    """les mots du langage : (tous, les fonctions)"""
    global LANGUE
    if LANGUE is None:
        fs = {x for x in re.findall(r"^fonction (\w+)\(", PRELUDE, re.M) if x[0] != "_"} | {x for x in INTEGRES if x[0] != "_" and ":" not in x} \
            | set(OPS_LOGIQUES) | {"afficher", "ecrire", "logique", "comme_logique"}
        LANGUE = (sorted(fs | set(MOTS_CLES) | set(ALIAS) | set(TYPES) | set(MOTS_DE_PLACE) | {"CPU", "GPU", "PARTAGE", "DISQUE", "nul"}), fs)
    return LANGUE


LANGUE = None


def phrases(jetons):
    """0.944 : dire (« x est E d'après S »), changer (« x devient E »), transformer (« E -> f -> g »), demander (« E ? { … } ») ; la fin
    de la ligne finit la phrase ; un mot se reconnaît sans ses majuscules ni ses accents. Une réécriture des jetons, avant celle de
    la 0.943 ; un programme d'avant n'y passe pas (les deux compilateurs font la même)."""
    t = [Mot(k, v, l, b) for (k, v, l), b in zip(jetons, jetons.bruts)]
    p = Phrases(t + [Mot("eof", None, t[-1].l) for _ in range(4)])       # (une marge : on regarde jusqu'à quatre jetons plus loin)
    change = p.casse()
    if not p.utile():
        if not change:
            return jetons
        r = p.t[:-4]
    else:
        r = p.tout()
    n = Jetons()
    n.extend((x.k, x.v, x.l) for x in r)
    n.bruts = [x.brut for x in r]
    return n


class Phrases:
    def __init__(self, t):
        self.t, self.r = t, []
        self.noms = []            # les variables visibles : [nom, ligne]
        self.n = 0
        self.fonctions = set()    # celles du programme
        self.deux = set()         # celles qui répondent par oui ou par non (tous leurs « retour » comparent)
        self.faits, self.foyers = {}, {}     # les faits de la fonction : nom -> l'accolade de son bloc ; accolade -> [noms]
        self.types = {plier(t[i + 1].v) for i in range(len(t) - 4)
                      if self.idt(i, "structure", "enumeration", "type") and self.idt(i + 1)}      # ceux du programme
        self.champs_ecrits, self.champs_plies, self.les_siennes = set(), {}, set()
        self.tous = set()         # les noms qu'il déclare hors de ses fonctions
        self.omis = []            # les « ; » que l'on n'a pas mis (la valeur d'un bloc)

    # ---- lire
    def op(self, i, *v):
        return self.t[i].k == "op" and self.t[i].v in v

    def kw(self, i, *v):
        return self.t[i].k == "kw" and self.t[i].v in v

    def idt(self, i, *v):
        return self.t[i].k == "id" and (not v or self.t[i].v in v)

    def eof(self, i):
        return self.t[i].k == "eof"

    def erreur(self, i, m):
        raise VtxError(f"ligne {self.t[i].l} : {m}")

    def groupe(self, i):
        d, p = i, 0
        while True:
            if self.op(i, "(", "[", "{"):
                p += 1
            elif self.op(i, ")", "]", "}"):
                p -= 1
                if p == 0:
                    return i
            elif self.eof(i):
                self.erreur(d, f"« {FERME[self.t[d].v]} » manquant")
            i += 1

    def neuve(self, i):
        """t[i] commence-t-il une ligne ?"""
        return i > 0 and self.t[i].l != self.t[i - 1].l

    def finit(self, i):
        """une phrase peut-elle finir sur t[i] ?"""
        x = self.t[i]
        if x.k == "op":
            return x.v in (")", "]", "}", "?")
        if x.k == "kw":
            return x.v in ("retour", "arrêter", "continuer", "annuler", "valider")
        return not (x.k == "id" and x.v in APRES_ATTEND)

    def commence(self, i):
        """au début d'une ligne : une phrase neuve (et non la suite de celle d'avant) ?"""
        x = self.t[i]
        if x.k == "op":
            return x.v in OUVRE_LIGNE
        if x.k == "kw":
            return x.v not in ("sinon", "dans")
        return not (x.k == "id" and x.v in ("d'après", "n'est pas"))

    def coupe(self, i, j=0):
        """la phrase finit-elle entre t[i - 1] et t[i] ? (j : son début)"""
        return i > j and self.neuve(i) and self.finit(i - 1) and self.commence(i)

    def valeur_avant(self, i):
        x = self.t[i]
        return x.k == "op" and x.v in (")", "]") or self.une_valeur(i) and not (x.k == "id" and x.v in APRES_ATTEND)

    def une_valeur(self, i):
        """un nom, un nombre, un texte"""
        return self.t[i].k not in ("op", "kw", "eof")

    def est_ici(self, i):
        """« est » entre deux valeurs"""
        return self.idt(i, "est") and i > 0 and (self.valeur_avant(i - 1) or self.idt(i - 1) and i > 1 and self.op(i - 2, "{", "}", ";")) and not self.idt(i - 1, "tableau", "structure", "comme", "enumeration", "type", "retenir", "supposons",
                                                                                                       "pourquoi") \
            and not self.op(i + 1, ")", "]", ",", ".", "=", ":")

    def type_dit(self, i):
        """« x : T est E » commence-t-il en i ? la place de « est », ou 0"""
        if not (self.idt(i) and self.op(i + 1, ":")):
            return 0
        i += 2
        if not (self.idt(i) and (plier(self.t[i].v) in self.types or plier(self.t[i].v) in TYPES or plier(self.t[i].v) in TYPES_DE_PLACE)):
            return 0
        while self.idt(i) and not self.idt(i, "est") or self.op(i, "[", "]"):
            i += 1
        return i if self.est_ici(i) else 0

    def debut(self, i):
        """une phrase peut-elle commencer en i ? (« x: T est E » n'en commence pas une en T)"""
        return i == 0 or self.op(i - 1, "{", "}", ";") or self.neuve(i) or self.op(i - 1, ":") and not (i > 1 and self.type_dit(i - 2))

    # ---- les mots, sans leurs majuscules ni leurs accents
    def declares(self, a, b, d):
        """les noms que t[a:b] déclare (à leur place : après fonction, soit, pour… ; un paramètre, un champ, « x est »)"""
        t = self.t
        i, reaction = a, a

        def liste(i, seuls=True):
            """les noms d'une liste entre crochets : après « ( », « { », une virgule ou un début de ligne"""
            f = self.groupe(i)
            j = i + 1
            while j < f:
                if self.idt(j) and (self.op(j - 1, "(", "{", ",") or self.neuve(j)):
                    d.add(t[j].v)
                    if self.op(j + 1, ":") and self.idt(j + 2) and self.op(j + 3, ",", "}") and not seuls:
                        d.add(t[j + 2].v)
                j = self.groupe(j) + 1 if self.op(j, "(", "[", "{") else j + 1

        while i < b:
            if self.kw(i, "fonction", "constante", "soit", "pour") or self.idt(i, "structure", "enumeration", "reaction", "tableau", "type", "supposons",
                                                                              "retenir", "comme", "__module", "cube"):
                j = i + 1
                if self.idt(j) and not self.est_ici(j):
                    d.add(t[j].v)
                    if self.kw(i, "pour") and self.op(j + 1, ",") and self.idt(j + 2):
                        d.add(t[j + 2].v)
                    j += 1
                if self.kw(i, "fonction") and j == i + 1 and self.op(j, "(") and self.corps_sans_nom(i) is None:
                    pass                          # « fonction(entier): entier », un type
                elif self.op(j, "(") and (self.kw(i, "fonction", "soit") or self.idt(i, "reaction")):
                    liste(j)
                    if self.idt(i, "reaction"):
                        reaction = b
                elif self.op(j, "{") and self.kw(i, "soit"):
                    liste(j, False)
            elif (self.idt(i, "vrai") or self.kw(i, "sinon")) and self.op(i + 1, "(") and self.idt(i + 2) and self.op(i + 3, ")"):
                d.add(t[i + 2].v)
            elif self.op(i, "->"):
                j = i + 1
                while self.idt(j) and not self.op(j + 1, "(") and (i < reaction or not self.connu_plie(t[j].v)):
                    d.add(t[j].v)
                    if not self.op(j + 1, ","):
                        break
                    j += 2
            elif self.idt(i) and self.idt(i + 1, "est") and self.debut(i) and self.est_ici(i + 1):
                if t[i].v not in d and not any(plier(y) == plier(t[i].v) for y in d):
                    d.add(t[i].v)
            elif self.idt(i) and self.op(i + 1, ":") and (self.kw(i + 2, "pour", "tantque") or self.neuve(i) and self.type_dit(i)):
                d.add(t[i].v)
            i += 1

    def connu_plie(self, v):
        return plier(v, True) in self.fonctions_pliees

    def regions(self):
        """les fonctions et les réactions : [(début, fin)…] ; None si les crochets du programme ne vont pas ensemble"""
        pile, r, i = [], [], 0
        while not self.eof(i):
            if self.op(i, "(", "[", "{"):
                pile.append(FERME[self.t[i].v])
            elif self.op(i, ")", "]", "}") and (not pile or pile.pop() != self.t[i].v):
                return None
            i += 1
        if pile:
            return None
        i = 0
        while not self.eof(i):
            if self.en_tete(i):
                j = self.groupe(i + 2) + 1
                while not self.op(j, "{", ";") and not self.idt(j, "rend") and not self.eof(j):
                    j = self.groupe(j) + 1 if self.op(j, "(", "[") else j + 1
                f = self.groupe(j) + 1 if self.op(j, "{") else self.fin_de(j) if self.idt(j, "rend") else j
                r.append((i, f))
                i = f
            else:
                i = self.groupe(i) + 1 if self.op(i, "(", "[", "{") else i + 1
        return r

    def casse(self):
        """un mot que le programme ne déclare pas (dans cette fonction, ni hors de toute fonction) et que le langage ne connaît pas
        s'écrit comme le seul qui n'en diffère que par ses majuscules, sinon par ses accents ; rend vrai si un mot a changé"""
        mots, fs = langue()
        connus, change = set(mots), self.mots_de_structure()
        for tour in range(3):
            t, encore = self.t, False
            self.fonctions_pliees = {plier(x, True) for x in fs} | {plier(t[i + 1].v, True) for i in range(len(t) - 4) if self.kw(i, "fonction")
                                                                   and self.idt(i + 1)}
            regions = self.regions()
            if regions is None:
                return change
            self.siennes = {plier(t[a + 1].v) for a, _ in regions}
            self.lire_champs()
            self.les_siennes = {t[a + 1].v for a, _ in regions}          # les fonctions du programme
            tous, i = set(), 0
            for a, b in regions:
                self.declares(i, a, tous)
                if plier(t[a + 1].v, True) == "principal":
                    t[a + 1].v = "principal"
                tous.add(t[a + 1].v)
                i = b
            self.declares(i, len(t) - 4, tous)
            self.tous = tous
            i = 0
            for a, b in regions + [(len(t) - 4, len(t) - 4)]:
                encore = self.relire(i, a, tous, set(), mots, connus) or encore
                d = set()
                self.declares(a, b, d)
                encore = self.relire(a, b, tous, d, mots, connus) or encore
                i = b
            if not encore:
                break
            change = True
            self.t = [x for x in t if x.k != "rien"]
        return change

    def lire_champs(self):
        """les champs des structures, les valeurs des énumérations : le mot sans ses majuscules -> son nom (None : plusieurs)"""
        self.champs_ecrits, self.champs_plies = set(), {}
        for i in range(len(self.t) - 4):
            if self.idt(i, "structure", "enumeration") and self.idt(i + 1) and self.op(i + 2, "{"):
                j, f = i + 3, self.groupe(i + 2)
                while j < f:
                    if self.idt(j) and (self.op(j - 1, "{", ",", ";") or self.neuve(j)):
                        v, p = self.t[j].v, plier(self.t[j].v)
                        self.champs_ecrits.add(v)
                        self.champs_plies[p] = v if self.champs_plies.get(p, v) == v else None
                    j = self.groupe(j) + 1 if self.op(j, "(", "[", "{") else j + 1

    def mots_de_structure(self):
        """d'abord les mots qui font le plan du programme (Fonction, Soit, Est…) : sans eux, on ne sait pas où commence une fonction"""
        d, change = set(), False
        if self.regions() is None:
            return False
        self.fonctions_pliees = set()
        self.declares(0, len(self.t) - 4, d)
        for i, x in enumerate(self.t):
            if x.k != "id" or x.v in d or x.v in MOTS_DE_PLACE or i > 0 and self.op(i - 1, "."):
                continue
            for accents in (False, True):
                p = plier(x.v, accents)
                m = next((y for y in STRUCTURE if plier(y, accents) == p), None)
                if m is not None:
                    x.k, x.v = "kw" if m in MOTS_CLES else "id", m
                    change = True
                    break
        return change

    def relire(self, a, b, tous, siens, mots, connus):
        """les mots de t[a:b] : tous, les noms du programme ; siens, ceux de cette fonction"""
        lus, change, pile = {}, False, []
        for i in range(a, b):
            x = self.t[i]
            if self.op(i, "(", "[", "{"):
                pile.append(x.v)
            elif self.op(i, ")", "]", "}") and pile:
                pile.pop()
            if x.k == "id" and x.v not in self.champs_ecrits and self.champs_plies.get(plier(x.v)) \
                    and (i > 0 and self.op(i - 1, ".") or pile[-1:] == ["{"] and self.op(i + 1, ":") and self.op(i - 1, "{", ",")):
                x.v, change = self.champs_plies[plier(x.v)], True          # Village { Nom: "Alésia" }, v.Nom : un champ
                continue
            if x.k == "id" and x.v in connus and x.v not in siens and x.v not in tous and not (i > 0 and self.op(i - 1, ".")):
                # un mot du langage, mais le programme a le sien, à une majuscule près : le sien
                p = plier(x.v)
                m = sorted(y for y in siens if y != x.v and plier(y) == p) or p in self.siennes and sorted(
                    y for y in tous if y in self.les_siennes and plier(y) == p)
                if m:
                    x.v, change = m[0], True
                    continue
            if x.k != "id" or x.v in siens or x.v in tous or x.v in connus or x.v[0] == "_" \
                    or x.v in self.champs_ecrits and not any(plier(y) == plier(x.v) for y in siens):
                continue
            if self.op(i + 1, ".") and self.idt(i + 2):
                # B1.f, b1.f : le module, sans ses majuscules
                m = sorted({y[:y.index("__")] for y in tous if "__" in y[1:] and y[0] != "_" and plier(y[:y.index("__")]) == plier(x.v)})
                if len(m) == 1:
                    x.v = m[0] + "__" + self.t[i + 2].v
                    self.t[i + 1].k = self.t[i + 2].k = "rien"
                    change = True
                    if x.v in tous:
                        continue
            cle = x.v, i > 0 and self.op(i - 1, ".")
            if cle not in lus:
                lus[cle] = self.lu(x, i, tous | siens, mots)
            neuf = lus[cle]
            if neuf is not None:
                change = True
                x.k, x.v = ALIAS[neuf] if neuf in ALIAS else ("kw" if neuf in MOTS_CLES else "id", neuf)
        return change

    def lu(self, x, i, d, mots):
        for accents in (False, True):
            if accents and len(x.v) < 3:
                break
            p = plier(x.v, accents)
            champ = [self.champs_plies[p]] if not accents and self.champs_plies.get(p) else []
            for source in (sorted(d), champ, CHAMPS_DU_POINT if i > 0 and self.op(i - 1, ".") else mots):
                c = [y for y in source if y != x.v and plier(y, accents) == p]
                if source is mots and len(c) > 1:
                    c = c[:1]                     # arreter et arrêter : le même mot
                if len(c) > 1:
                    self.erreur(i, f"« {x.brut} » : « {c[0]} » ou « {c[1]} » ?")
                if c:
                    return c[0]
        return None

    # ---- y a-t-il quelque chose à réécrire ?
    def noter_fonctions(self):
        for i in range(len(self.t) - 4):
            if (self.kw(i, "fonction") or self.idt(i, "reaction")) and self.idt(i + 1):
                self.fonctions.add(self.t[i + 1].v)

    def utile(self):
        """un mot ou un signe des phrases, une instruction sans « ; », une phrase hors de toute fonction (large : une fausse alerte ne
        coûte que du temps)"""
        t, pile, i, structs = self.t, [], 0, set()
        self.noter_fonctions()
        for i in range(len(t) - 4):
            if self.idt(i, "structure") and self.idt(i + 1):
                structs.add(t[i + 1].v)
        i, corps, decl = 0, False, False         # decl : dans une constante, un tableau, un type, avant son « ; »
        while not self.eof(i):
            x = t[i]
            if not pile and self.idt(i, "reaction") and self.idt(i + 1) and self.op(i + 2, "("):
                while not self.op(i, "{") and not self.eof(i):
                    i += 1
                if self.eof(i):
                    return False
                i = self.groupe(i) + 1
                continue
            if not pile and (self.debut_haut(i) == 0 or self.directive(i)):
                return True
            corps = corps or not pile and self.kw(i, "fonction")
            avant = decl
            if x.k == "op":
                if x.v == "?" and self.op(i + 1, "{") and pile or x.v == "->" and pile:
                    return True
                if x.v in FERME:
                    # (une structure écrite, des données, une énumération : pas un bloc)
                    pile.append("P" if x.v == "{" and (not pile and not corps or i > 0 and (self.idt(i - 1) and t[i - 1].v in structs or self.kw(i - 1, "selon")))
                                else x.v)
                    corps = corps and x.v != "{"
                elif x.v in (")", "]", "}"):
                    if x.v == "}" and pile and pile[-1] == "{" and not self.op(i - 1, ";", "{", "}"):
                        return True
                    if not pile:
                        return False
                    pile.pop()
                elif x.v == ":" and pile and pile[-1] == "{" and (self.kw(i - 1, "sinon") or self.idt(i - 1, "autre") and not self.kw(i - 2, "soit")):
                    return True
            elif x.k == "id":
                if x.v in ("d'après", "n'est pas"):
                    return True
                if self.est_ici(i) or x.v == "devient" and i > 0 and self.valeur_avant(i - 1) and not self.op(i + 1, "="):
                    return True
                if (self.rend_ici(i) or x.v == "pourquoi" and self.idt(i + 1)) and i > 0 \
                        and (self.op(i - 1, "{", "}", ";", ":", ")") or self.neuve(i) or self.idt(i - 1)):
                    return True
            if pile[-1:] == ["{"] and x.k == "id" and self.une_valeur(i + 1) and not self.neuve(i + 1) and x.v not in MOTS_DE_PLACE_SEULS \
                    and (self.op(i - 1, "{", "}", ";") or self.neuve(i)):
                return True                       # deux mots de suite au début d'une phrase
            decl = decl and not self.op(i, ";") or not pile and (self.kw(i, "constante") or self.idt(i, "tableau", "type", "region", "cube") and self.idt(i + 1))
            if (pile or avant) and self.coupe(i) and not self.op(i, ")", "]", "}") and not (self.op(i - 1, "}") and pile[-1:] == ["{"]):
                return True
            i += 1
        return False

    def directive(self, i):
        """0.949 : « hex », « dunon »… seul sur sa ligne : la fin de la ligne finit la phrase"""
        return self.idt(i, *SEULS_SUR_LEUR_LIGNE) and (i == 0 or self.neuve(i)) and not self.eof(i + 1) and self.neuve(i + 1)

    def rend_ici(self, i):
        """« rend E » (et non un nom du programme)"""
        return self.idt(i, "rend") and not self.op(i + 1, "=", ".") and "rend" not in self.fonctions and "rend" not in self.tous

    def debut_haut(self, i):
        """hors de toute fonction, t[i] commence : une déclaration (1), rien de connu (2), une phrase (0)"""
        x = self.t[i]
        if x.k == "kw":
            if x.v in ("fonction", "constante", "donnees"):
                return 1
            return 0 if x.v in ("soit", "si", "pour", "tantque", "selon", "hypothèse") else 2
        if self.une_valeur(i) and x.k != "id" or self.op(i, "(", "[", "@"):
            return 0 if i == 0 or self.neuve(i) or self.op(i - 1, ";", "}") else 2
        if x.k != "id" or not (i == 0 or self.neuve(i) or self.op(i - 1, ";", "}")):
            return 2
        if self.est_ici(i + 1) or self.idt(i + 1, "devient") or self.op(i + 1, ":") and self.kw(i + 2, "pour", "tantque"):
            return 0
        if self.t[i + 1].k == "op" and self.t[i + 1].v not in ("(", ":", ";", ")", "]", "}", "{", "@") and x.v not in MOTS_DE_PLACE:
            return 0
        if x.v in ("pourquoi", "supposons") and self.idt(i + 1) or x.v == "essayer" and self.op(i + 1, "{") or self.type_dit(i):
            return 0
        if self.op(i + 1, "(") and x.v not in ("exemple", "reaction") or self.op(i + 1, "{") and x.v not in langue()[0]:
            return 0
        if self.une_valeur(i + 1) and not self.neuve(i + 1) and x.v not in MOTS_DE_PLACE_SEULS and (x.v not in langue()[0] or x.v in langue()[1]) \
                and (not self.op(i + 2, ";") or self.t[i + 1].k != "id" or x.v in langue()[1]):
            return 0                              # afficher "a", ou un mot que personne ne connaît (fonctio f() { … })
        if (self.neuve(i + 1) or self.eof(i + 1)) and x.v not in MOTS_DE_PLACE_SEULS:
            return 0                              # un mot seul sur sa ligne
        return 2

    # ---- écrire
    def mettre(self, texte, l):
        for m in texte.split():
            if m in MOTS_CLES:
                self.r.append(Mot("kw", m, l))
            elif m.isdigit():
                self.r.append(Mot("num", int(m), l))
            else:
                self.r.append(Mot("id" if m[0].isalpha() or m[0] == "_" else "op", m, l))

    def texte(self, v, l):
        self.r.append(Mot("str", v, l, '"' + v + '"'))

    def copier(self, a, b):
        self.r += self.t[a:b]

    def nom(self, lettre):
        self.n += 1
        return f"__{lettre}p{self.n}"

    # ---- les variables visibles
    def voir(self, nom, l):
        self.noms.append((nom, l))

    def ligne_de(self, nom):
        for n, l in reversed(self.noms):
            if n == nom:
                return l
        return None

    # ---- la fin d'une phrase
    def corps_sans_nom(self, i):
        """la place du corps (« { » ou « rend ») de la fonction sans nom qui commence en i ; None si c'est un type"""
        j = self.groupe(i + 1) + 1
        if self.op(j, ":"):
            j += 1
            while self.t[j].k in ("id", "num") and not self.idt(j, "rend") or self.kw(j, "fonction") or self.op(j, "[", "(", "?", "/", "*", "·", ":", "-", ">"):
                j = self.groupe(j) + 1 if self.op(j, "[", "(") else j + 1
        elif self.idt(j, "touche"):
            j += 2
        return j if self.op(j, "{") or self.idt(j, "rend") else None

    def apres(self, i, b):
        """la place qui suit ce qui commence en i, dans une valeur : un groupe, une fonction sans nom, un « si », un jeton"""
        if self.op(i, "(", "[", "{"):
            return self.groupe(i) + 1
        if self.kw(i, "fonction") and self.op(i + 1, "("):
            c = self.corps_sans_nom(i)
            if c is None:
                return self.groupe(i + 1) + 1
            return self.groupe(c) + 1 if self.op(c, "{") else b if b is not None else c + 1
        if self.kw(i, "si", "selon"):
            return self.saute(i, False, True)
        return i + 1

    def chercher(self, a, b, op=(), mots=()):
        """la première place, hors des crochets, d'un de ces signes ou de ces mots ; b sinon"""
        while a < b:
            if op and self.op(a, *op) or mots and self.idt(a, *mots):
                return a
            a = self.apres(a, b)
        return b

    def fin_de(self, i, court=False):
        """la place qui suit la phrase simple qui commence en i : son « ; », la ligne d'après, ou le crochet qui ferme (après « : », une
        virgule et le « sinon » d'un « si » aussi)"""
        d = i
        while not self.eof(i):
            if self.op(i, ";", ")", "]", "}") or self.coupe(i, d):
                return i
            if court and (self.op(i, ",") and self.etiquette_apres(i) or self.kw(i, "sinon") and (self.op(i + 1, ":", "{") or self.kw(i + 1, "si"))):
                return i
            i = self.apres(i, None)
        return i

    def etiquette_apres(self, i):
        """après cette virgule : « sinon », ou la réponse suivante (« faux : », « 3 : », « autre { »)"""
        i += 1
        if self.kw(i, "sinon"):
            return True
        d = i
        while (i == d or not self.neuve(i)) and (self.t[i].k in ("id", "num", "str") or self.op(i, "..", "..=", ".", "|", "-", "(")):
            i = self.groupe(i) + 1 if self.op(i, "(") else i + 1
        return i > d and (self.op(i, ":") or self.op(i, "{") and (self.t[i - 1].k in ("num", "str") or self.idt(i - 1, "autre", *LOGIQUES)
                                                                 or self.op(i - 1, ")")))

    def jusqu_corps(self, i, quoi="« : » ou « { »"):
        """d'une condition à son corps : « { » ou « : »"""
        d = i
        while not self.op(i, "{", ":"):
            if self.eof(i) or self.op(i, ";", ")", "]", "}"):
                self.erreur(d, f"{quoi} attendu")
            i = self.apres(i, None)
        return i

    def saute_corps(self, i, valeur=False):
        if self.op(i, "{"):
            return self.groupe(i) + 1
        if not self.op(i, ":"):
            self.erreur(i, "« : » ou « { » attendu")
        i = self.saute(i + 1, True, valeur)
        return i + 1 if self.op(i, ",") else i

    def fin_etiquettes(self, i):
        """la place du corps de la branche qui commence en i"""
        if self.op(i, "{"):
            i = self.groupe(i) + 1
            while self.op(i, ",") and self.op(i + 1, "{"):
                i = self.groupe(i + 1) + 1
        while not self.op(i, "{", ":", ";", ")", "]", "}") and not self.kw(i, "si") and not self.eof(i):
            i = self.apres(i, None)
        return self.jusqu_corps(i + 1 if self.kw(i, "si") else i)       # (1..3 si x > 2 : …)

    def saute(self, i, court=False, valeur=False):
        """la place qui suit la phrase (simple ou composée) qui commence en i ; valeur : son « ; » n'est pas à elle"""
        if self.idt(i) and self.op(i + 1, ":") and self.kw(i + 2, "pour", "tantque"):
            i += 2
        if self.kw(i, "si"):
            i = self.saute_corps(self.jusqu_corps(i + 1), valeur)
            if self.kw(i, "sinon"):
                return self.saute(i + 1, court, valeur) if self.kw(i + 1, "si") else self.saute_corps(i + 1, valeur)
            return i
        if self.kw(i, "tantque", "pour"):
            return self.saute_corps(self.jusqu_corps(i + 1))
        if self.kw(i, "selon"):
            i = self.groupe(i + 1) + 1 if self.op(i + 1, "{") else self.jusqu_corps(i + 1)
            return self.saute_corps(i)
        if self.kw(i, "hypothèse") and self.op(i + 1, "{") or self.idt(i, "essayer") and self.op(i + 1, "{"):
            i = self.groupe(i + 1) + 1
            if self.kw(i, "sinon"):
                i = self.saute_corps(self.groupe(i + 1) + 1 if self.op(i + 1, "(") else i + 1)
            return i
        if self.idt(i, "supposons") and self.idt(i + 1) and self.idt(i + 2, "parmi"):
            i = self.saute_corps(self.jusqu_corps(i + 3))
            retenu = self.idt(i, "retenir")
            i += 2 * retenu
            if self.idt(i, "alors") and self.op(i + 1, "{", ":"):
                i = self.saute_corps(i + 1)
                if self.kw(i, "sinon"):
                    i = self.saute_corps(i + 1)
            elif retenu and self.op(i, ";"):
                i += 1
            return i
        if self.op(i, "{"):
            return self.groupe(i) + 1
        i = self.fin_de(i, court)
        return i + 1 if self.op(i, ";") and not valeur else i

    # ---- le programme
    def au_programme(self, i):
        """t[i] vient-il du programme (et non d'un fichier importé) ?"""
        return not lieu_mot(self.t[i].l) >> 16

    def fin_fonction(self, i):
        """après la fonction (ou la réaction) qui commence en i"""
        i = self.groupe(i + 2) + 1
        while not self.op(i, "{") and not self.idt(i, "rend"):
            if self.eof(i) or self.op(i, ";", "}"):
                self.erreur(i, "« : » ou « { » attendu")
            i = self.groupe(i) + 1 if self.op(i, "(", "[") else i + 1
        if self.op(i, "{"):
            return self.groupe(i) + 1
        i = self.fin_de(i + 1)
        return i + 1 if self.op(i, ";") else i

    def en_tete(self, i):
        return (self.kw(i, "fonction") or self.idt(i, "reaction")) and self.idt(i + 1) and self.op(i + 2, "(")

    def phrases_de_haut(self):
        """les phrases hors de toute fonction font « principal », dans leur ordre ; celles d'un fichier importé sont laissées, comme son
        principal"""
        t, r, haut, i = self.t, [], [], 0
        a_lui = any(self.en_tete(i) and t[i + 1].v == "principal" and self.au_programme(i) for i in range(len(t) - 4))
        while not self.eof(i):
            if self.en_tete(i):
                f = self.fin_fonction(i)
            elif self.debut_haut(i) == 0:
                if a_lui and self.au_programme(i) and self.idt(i) and self.une_valeur(i + 1) and not self.connu(i):
                    self.mot_perdu(i, self.fin_de(i))
                if a_lui and self.au_programme(i):
                    self.erreur(i, "cette phrase est hors de toute fonction, et le programme a son « principal » : mettez-la dedans")
                f = self.saute(i)
                if self.au_programme(i):
                    haut += t[i:f]
                    if not self.op(f - 1, ";", "}"):
                        haut.append(Mot("op", ";", t[f - 1].l, "+"))
                i = f
                continue
            else:
                f = self.groupe(i) + 1 if self.op(i, "{", "(", "[") else i + 1
            r += t[i:f]
            i = f
        if haut:
            self.r = r
            self.mettre("fonction principal ( ) {", haut[0].l)
            r = self.r + haut + [Mot("op", "}", haut[-1].l)]
            self.r = []
            self.t = r + t[i:]

    def oui_non(self):
        """les fonctions du programme qui répondent par oui ou par non"""
        for _ in range(2):
            for i in range(len(self.t) - 4):
                if not (self.kw(i, "fonction") and self.en_tete(i)):
                    continue
                f, j, n, tous = self.fin_fonction(i), self.groupe(i + 2) + 1, 0, True
                while j < f and tous:
                    if self.kw(j, "fonction") and self.op(j + 1, "("):
                        j = self.apres(j, f)
                        continue
                    if self.kw(j, "retour") or self.rend_ici(j):
                        n += 1
                        tous = self.deux_reponses(j + 1, self.fin_de(j + 1))
                    j += 1
                if n and tous:
                    self.deux.add(self.t[i + 1].v)

    def deux_reponses(self, a, b):
        """cette valeur se répond-elle par vrai ou faux ? (une comparaison, « non », un mot qui rend 1 ou 0)"""
        if a >= b:
            return False
        if self.op(a, "!") or self.chercher(a, b, COMPARE, ("n'est pas",)) < b:
            return True
        i = self.chercher(a + 1, b, (), ("est",))
        if i < b and self.est_ici(i):
            return True
        if self.op(a, "(") and self.groupe(a) == b - 1:
            return self.deux_reponses(a + 1, b - 1)
        i = a
        while self.chercher(i, b, ("->",)) < b:
            i = self.chercher(i, b, ("->",)) + 1
        if self.idt(i) and (i > a and i + 1 == b or self.op(i + 1, "(") and self.groupe(i + 1) == b - 1):
            v = self.t[i].v
            return v in self.deux or v in QUESTIONS and v not in self.fonctions
        return False

    def equilibre(self):
        """les crochets vont-ils ensemble ? sinon, dire lequel manque ou est de trop"""
        pile, i = [], 0
        while not self.eof(i):
            if self.op(i, "(", "[", "{"):
                pile.append(i)
            elif self.op(i, ")", "]", "}"):
                if not pile:
                    self.erreur(i, f"« {self.t[i].v} » en trop")
                d = pile.pop()
                if FERME[self.t[d].v] != self.t[i].v:
                    self.erreur(d, f"« {FERME[self.t[d].v]} » manquant")
            i += 1
        if pile:
            self.erreur(pile[-1], f"« {FERME[self.t[pile[-1]].v]} » manquant")

    def tout(self):
        self.equilibre()
        self.phrases_de_haut()
        self.oui_non()
        i = 0
        while not self.eof(i):
            if self.kw(i, "fonction") and self.en_tete(i):
                self.noms = []
                i = self.fonction(i)
            elif self.en_tete(i):
                f = self.fin_fonction(i)
                self.copier(i, f)
                i = f
            elif self.idt(i, "structure", "enumeration") and self.idt(i + 1) and self.op(i + 2, "{"):
                i = self.champs(i)
            elif self.idt(i, "exemple") and not self.op(i + 1, "(", "=", "."):
                self.noms = []
                f = self.fin_de(i + 1)
                self.copier(i, i + 1)
                self.expr(i + 1, f)
                i = f
            elif self.kw(i, "constante") or self.idt(i, "tableau", "type", "region", "cube") and self.idt(i + 1):
                f = self.fin_de(i)
                self.copier(i, f)
                i = self.fin(f, False)
            elif self.directive(i):
                self.copier(i, i + 1)
                self.mettre(";", self.t[i].l)
                i += 1
            else:
                f = self.groupe(i) + 1 if self.op(i, "{", "(", "[") else i + 1
                self.copier(i, f)
                i = f
        self.r.append(self.t[i])
        return [x for x in self.r if x.k != "rien"]

    def champs(self, i):
        """structure P { … } : un champ par ligne, sans virgule si l'on veut"""
        f = self.groupe(i + 2)
        self.copier(i, i + 3)
        j = i + 3
        while j < f:
            if self.idt(j) and self.neuve(j) and not self.op(j - 1, "{", ",", ";", ":"):
                self.mettre(",", self.t[j - 1].l)
            g = self.groupe(j) + 1 if self.op(j, "(", "[", "{") else j + 1
            self.copier(j, g)
            j = g
        self.copier(f, f + 1)
        return f + 1

    def fonction(self, i):
        """fonction f(…) { … }, ou « fonction f(x) rend x * 2 »"""
        f, g = self.fin_fonction(i), self.groupe(i + 2)
        n = len(self.noms)
        for j in range(i + 3, g):
            if self.idt(j) and self.op(j - 1, "(", ",") and self.groupe_de(i + 2, j):
                self.voir(self.t[j].v, 0)
        j = g + 1
        while not self.op(j, "{") and not self.idt(j, "rend"):
            j = self.groupe(j) + 1 if self.op(j, "(", "[") else j + 1
        self.copier(i, j)
        if self.idt(j, "rend"):
            self.mettre("{ retour", self.t[j].l)
            f = self.fin_de(j + 1)
            self.valeur(j + 1, f)
            self.mettre("; }", self.t[f - 1].l)
            f = f + 1 if self.op(f, ";") else f
        else:
            garde = self.faits, self.foyers
            if n == 0:
                self.lire_faits(j, f)
            self.bloc(j, False)
            self.faits, self.foyers = garde
        del self.noms[n:]
        return f

    def groupe_de(self, d, j):
        """t[j] est-il juste dans le crochet ouvert en d ?"""
        i = d + 1
        while i < j:
            i = self.groupe(i) + 1 if self.op(i, "(", "[", "{") else i + 1
        return i == j

    def lire_faits(self, a, b):
        """les noms qui reçoivent des témoignages (« x est E d'après S »), et le plus petit bloc qui contient tout ce qu'on en dit"""
        self.faits, self.foyers = {}, {}
        for i in range(a, b):
            if self.idt(i) and self.idt(i + 1, "est") and self.est_ici(i + 1) and (self.debut(i) or self.op(i - 1, ",")):
                f = self.fin_de(i, self.op(i - 1, ":"))
                if self.chercher(i + 2, f, (), ("d'après",)) < f:
                    self.faits.setdefault(self.t[i].v, None)
        if not self.faits:
            return
        pile, vus = [], {}
        for i in range(a, b):
            if self.op(i, "{"):
                pile.append(i)
            elif self.op(i, "}"):
                pile.pop()
            elif self.idt(i) and self.t[i].v in self.faits and not self.op(i - 1, "."):
                if self.kw(i - 1, "soit"):
                    self.erreur(i, f"« {self.t[i].v} » reçoit des témoignages : « {self.t[i].v} est … d'après … » suffit, sans « soit »")
                v = vus.get(self.t[i].v)
                if v is None:
                    vus[self.t[i].v] = list(pile)
                else:
                    k = 0
                    while k < len(v) and k < len(pile) and v[k] == pile[k]:
                        k += 1
                    del v[k:]
        for nom in self.faits:
            c = vus[nom][-1] if self.ligne_de(nom) is None else a
            self.faits[nom] = c
            self.foyers.setdefault(c, []).append(nom)

    # ---- les phrases : chacune rend la place qui suit la sienne
    def fin(self, f, valeur, court=False):
        """la fin d'une phrase simple : son « ; », mis s'il manque (sauf après la valeur d'un bloc)"""
        if self.op(f, ";") and not (valeur and court):
            self.copier(f, f + 1)
            return f + 1
        x = Mot("op", ";", self.t[f - 1].l)
        if valeur and (self.op(f, "}") or court):
            x.k = "rien"
            self.omis.append(x)
        self.r.append(x)
        return f

    def bloc(self, i, valeur):
        self.copier(i, i + 1)
        n = len(self.noms)
        for nom in self.foyers.get(i, ()):
            l = self.t[i].l
            if self.ligne_de(nom) is None:
                self.mettre(f"soit {nom} : logique = inconnu ;", l)
                self.voir(nom, l)
            self.mettre(f"soit {nom}·dits : texte [ ] = [ ] ;", l)
        d, i = i, i + 1
        while not self.op(i, "}"):
            if self.eof(i):
                self.erreur(d, "« } » manquant")
            if self.op(i, ")", "]"):
                self.erreur(i, f"« {self.t[i].v} » en trop")
            k = len(self.omis)
            i = self.phrase(i, valeur)
            if not self.op(i, "}"):
                for x in self.omis[k:]:
                    x.k = "op"
                del self.omis[k:]
        self.copier(i, i + 1)
        del self.noms[n:]
        return i + 1

    def corps(self, i, valeur):
        """« { … } », ou « : » et une seule phrase"""
        if self.op(i, "{"):
            return self.bloc(i, valeur)
        if not self.op(i, ":"):
            self.erreur(i, "« : » ou « { » attendu")
        n = len(self.noms)
        self.mettre("{", self.t[i].l)
        if self.op(i + 1, "}", ",") or self.eof(i + 1):
            self.erreur(i, "une phrase est attendue après « : »")
        i = self.phrase(i + 1, valeur, True)
        self.mettre("}", self.t[i - 1].l)
        del self.noms[n:]
        return i + 1 if self.op(i, ",") else i

    def condition(self, i):
        """d'ici au corps ; rend la place du corps"""
        b = self.jusqu_corps(i, "« : » ou « { »")
        self.expr(i, b)
        return b

    def si(self, i, valeur):
        self.copier(i, i + 1)
        i = self.corps(self.condition(i + 1), valeur)
        if self.kw(i, "sinon"):
            self.copier(i, i + 1)
            return self.si(i + 1, valeur) if self.kw(i + 1, "si") else self.corps(i + 1, valeur)
        return i

    def branches(self, i, valeur):
        """les branches d'un « selon » ; t[i] est « { »"""
        if not self.op(i, "{"):
            self.erreur(i, "« : » ou « { » attendu")
        self.copier(i, i + 1)
        i += 1
        while not self.op(i, "}"):
            if self.eof(i):
                self.erreur(i, "« } » manquant")
            c, n = self.fin_etiquettes(i), len(self.noms)
            q = i
            while q < c and not self.kw(q, "si"):
                q += 1
            self.copier(i, q)
            if q < c:
                self.copier(q, q + 1)
                self.expr(q + 1, c)
            if self.idt(i, "vrai") and self.op(i + 1, "(") and self.idt(i + 2):
                self.voir(self.t[i + 2].v, self.t[i + 2].l)
            i = self.corps(c, valeur)
            del self.noms[n:]
        self.copier(i, i + 1)
        return i + 1

    def selon(self, i, valeur):
        self.copier(i, i + 1)
        if self.op(i + 1, "{"):
            g = self.groupe(i + 1) + 1
            self.copier(i + 1, g)
            return self.branches(g, valeur)
        return self.branches(self.condition(i + 1), valeur)

    def question(self, a, q, valeur):
        """« E ? { vrai : … faux : … inconnu : … variable : … } » ; t[q] est « ? »"""
        t, l = self.t, self.t[a].l
        i, brs, dits, autre = q + 2, [], {}, False
        simple, liee, ouverte = True, False, None
        while not self.op(i, "}"):
            if self.eof(i):
                self.erreur(q + 1, "« } » manquant")
            c = self.fin_etiquettes(i)
            brs.append((i, c))
            if self.idt(i, "autre") and c == i + 1:
                autre = True
            elif self.idt(i, "vrai") and self.op(i + 1, "("):
                liee = True
                dits["vrai"] = len(brs) - 1
            else:
                for j in range(i, c):
                    if self.kw(j, "si"):
                        simple = False
                        break
                    if self.idt(j) and t[j].v in LOGIQUES and simple:
                        dits.setdefault(t[j].v, len(brs) - 1)
                    elif not self.op(j, ","):
                        simple = False
                    if t[j].k in ("num", "str") or self.op(j, "(", "{"):
                        ouverte = j
                    if self.idt(j) and not self.op(j - 1, ".") and t[j].v != "_" and not self.connu(j):
                        self.erreur(j, f"« {t[j].v} » : ce mot n'est ni du langage, ni du programme")
            i = self.saute_corps(c)
            if self.op(i, ";"):
                i += 1
        if not brs:
            self.erreur(q, "une question a ses réponses en retrait dessous, ou entre « { » et « } »")
        if a == q:
            self.erreur(q, "une question porte sur une valeur, écrite avant « ? »")
        if simple and self.deux_reponses(a, q):
            trop = [x for x in ("inconnu", "variable") if x in dits]
            if trop:
                self.erreur(brs[dits[trop[0]]][0], f"cette question se répond par vrai ou faux : pas de « {trop[0]} »")
            manque = [x for x in ("vrai", "faux") if x not in dits]
            if manque and not autre:
                self.erreur(q, f"la question ne dit rien de : {', '.join(manque)}")
            k = next((k for k, (d, _c) in enumerate(brs) if self.idt(d, "autre")), None)
            self.mettre("si", l)
            self.expr(a, q)
            self.corps(brs[dits.get("vrai", k)][1], valeur)
            self.mettre("sinon", l)
            self.corps(brs[dits.get("faux", k)][1], valeur)
            return i + 1
        self.mettre("selon", l)
        if simple or liee:
            manque = [x for x in ("vrai", "faux", "inconnu", "variable") if x not in dits]
            if manque and not autre:
                self.erreur(q, f"la question ne dit rien de : {', '.join(manque)}")
            if liee:
                self.expr(a, q)
            else:
                self.mettre("__demande (", l)
                self.expr(a, q)
                self.mettre(")", l)
        else:
            if ouverte is not None and not autre:
                self.erreur(q, "la question ne dit rien des autres valeurs : ajoutez « autre : … »")
            if self.op(a, "{") and self.groupe(a) == q - 1:
                self.copier(a, q)
            else:
                self.expr(a, q)
        return self.branches(q + 1, valeur)

    def dire(self, i, f):
        """« x est E », « x est E d'après S »"""
        nom, l = self.t[i].v, self.t[i].l
        s = self.chercher(i + 2, f, (), ("d'après",))
        if s == i + 2:
            self.erreur(i, f"« {nom} est … » : une valeur est attendue")
        if nom in self.faits:
            v, ou = self.nom("t"), f"ligne {lieu_mot(l) & 0xFFFF} : "
            self.mettre(f"soit {v} : logique =", l)
            if self.deux_reponses(i + 2, s):
                self.mettre("logique (", l)
                self.expr(i + 2, s)
                self.mettre(")", l)
            else:
                self.expr(i + 2, s)
            self.mettre(f"; {nom} = fusion ( {nom} , {v} ) ; ajouter ( {nom}·dits ,", l)
            if s < f:
                if s + 1 == f:
                    self.erreur(s, "« d'après » : le témoin est attendu (un texte, un nom)")
                self.mettre("texte (", l)
                self.expr(s + 1, f)
                self.mettre(") +", l)
                ou = ", " + ou
            self.texte(ou, l)
            self.mettre(f"+ texte ( {v} ) )", l)
            return self.fin(f, False)
        deja = self.ligne_de(nom)
        if deja is not None:
            self.erreur(i, f"« {nom} » est déjà dit{f' (ligne {lieu_mot(deja) & 0xFFFF})' if deja else ''} ; pour le changer : « {nom} devient … »")
        for autre, la in self.noms:
            if plier(autre) == plier(nom):
                self.erreur(i, f"« {nom} » et « {autre} »{f' (ligne {lieu_mot(la) & 0xFFFF})' if la else ''} sont le même mot, à une majuscule près")
        self.mettre("soit", l)
        self.copier(i, i + 1)
        self.mettre(": logique =" if f == i + 3 and self.idt(i + 2) and self.t[i + 2].v in LOGIQUES else "=", l)
        self.valeur(i + 2, f)
        self.voir(nom, l)
        return self.fin(f, False)

    def pourquoi(self, i, f):
        nom, l = self.t[i + 1].v, self.t[i].l
        if nom not in self.faits:
            self.erreur(i, f"« {nom} » n'a pas de témoin (« {nom} est … d'après … ») ; « vtx pourquoi » remonte n'importe quelle valeur")
        d = self.nom("d")
        self.mettre("afficher (", l)
        self.texte(f"{nom} est", l)
        self.mettre(f", {nom} ) ; pour {d} dans {nom}·dits {{ afficher (", l)
        self.texte("   ", l)
        self.mettre(f", {d} ) ; }} si longueur ( {nom}·dits ) == 0 {{ afficher (", l)
        self.texte("    aucun témoin", l)
        self.mettre(") ; }", l)
        return f + 1 if self.op(f, ";") else f

    def connu(self, i):
        """ce nom est-il du langage, ou du programme (vu ailleurs) ?"""
        v = self.t[i].v
        return v in langue()[0] or v in self.tous or v in self.fonctions or self.ligne_de(v) is not None or v in self.champs_ecrits \
            or plier(v) in self.types

    def mot_perdu(self, i, f):
        """« tantqe x < 3 { », « x devien 4 », « afichr nom » : un mot que personne ne connaît, au début d'une phrase"""
        if not self.idt(i) or i + 1 >= f or self.neuve(i + 1) or self.t[i].v in MOTS_DE_PLACE:
            return
        k = i
        if self.une_valeur(i + 1):
            if self.idt(i + 1) and (self.ligne_de(self.t[i].v) is not None or i + 2 < f and self.une_valeur(i + 2) and not self.neuve(i + 2)):
                k = i + 1
        elif self.op(i + 1, "("):
            g = self.groupe(i + 1) + 1
            if not (g < f and self.op(g, "{") and not self.neuve(g)):
                return
        elif not self.op(i + 1, "{") or self.connu(i):
            return
        if self.connu(k):
            self.erreur(i + 1, f"après « {self.t[i].v} » : une phrase attend « est », « devient », une flèche ou un signe")
        self.erreur(k, f"« {self.t[k].v} » : ce mot n'est ni du langage, ni du programme")

    def phrase(self, i, valeur, court=False):
        t, l = self.t, self.t[i].l
        if self.idt(i) and self.op(i + 1, ":") and self.kw(i + 2, "pour", "tantque"):
            self.copier(i, i + 2)
            i += 2
        if self.kw(i, "si"):
            return self.si(i, valeur)
        if self.kw(i, "tantque"):
            self.copier(i, i + 1)
            return self.corps(self.condition(i + 1), False)
        if self.kw(i, "pour"):
            d, n = i + 1, len(self.noms)
            while not self.kw(d, "dans"):
                if self.eof(d) or self.op(d, "{", "}", ";"):
                    self.erreur(i, "pour x dans … { … }")
                if self.idt(d) and self.idt(d - 1):
                    self.erreur(d, f"« {t[d].v} » : « dans » est attendu ici")
                if self.idt(d) and (d == i + 1 or self.op(d - 1, ",")):
                    self.voir(t[d].v, t[d].l)
                d += 1
            self.copier(i, d + 1)
            i = self.corps(self.condition(d + 1), False)
            del self.noms[n:]
            return i
        if self.kw(i, "selon"):
            return self.selon(i, valeur)
        if self.kw(i, "hypothèse") and self.op(i + 1, "{") or self.idt(i, "essayer") and self.op(i + 1, "{"):
            self.copier(i, i + 1)
            i = self.bloc(i + 1, False)
            if self.kw(i, "sinon"):
                j = self.groupe(i + 1) + 1 if self.op(i + 1, "(") else i + 1
                self.copier(i, j)
                n = len(self.noms)
                if j > i + 1:
                    self.voir(t[i + 2].v, l)
                i = self.corps(j, False)
                del self.noms[n:]
            return i
        if self.idt(i, "supposons") and self.idt(i + 1) and self.idt(i + 2, "parmi"):
            self.copier(i, i + 3)
            self.voir(t[i + 1].v, l)
            i = self.corps(self.condition(i + 3), False)
            retenu = self.idt(i, "retenir") and self.idt(i + 1)
            if retenu:
                self.copier(i, i + 2)
                self.voir(t[i + 1].v, l)
                i += 2
            if self.idt(i, "alors") and self.op(i + 1, "{", ":"):
                self.copier(i, i + 1)
                i = self.corps(i + 1, False)
                if self.kw(i, "sinon"):
                    self.copier(i, i + 1)
                    i = self.corps(i + 1, False)
            elif retenu:
                i = self.fin(i, False)
            return i
        if self.kw(i, "fonction") and self.en_tete(i):
            self.voir(t[i + 1].v, l)
            return self.fonction(i)
        if self.op(i, "{"):
            return self.bloc(i, valeur)
        if self.op(i, ";"):
            self.copier(i, i + 1)
            return i + 1
        f = self.fin_de(i, court)
        if f == i:
            self.erreur(i, "une phrase est attendue")
        if self.idt(i, "pourquoi") and self.idt(i + 1) and f == i + 2:
            return self.pourquoi(i, f)
        if self.kw(i, "retour") or self.rend_ici(i) and self.ligne_de("rend") is None:
            self.r.append(Mot("kw", "retour", l))
            if f > i + 1:
                self.valeur(i + 1, f)
            return self.fin(f, valeur and self.kw(i, "retour"), court)
        if self.idt(i) and i + 1 < f and self.est_ici(i + 1):
            q = self.chercher(i + 2, f, ("?",))
            if q == f or not self.op(q + 1, "{") or self.ligne_de(t[i].v) is None:
                return self.dire(i, f)
        e = self.type_dit(i)
        if e:
            if self.ligne_de(t[i].v) is not None:
                self.erreur(i, f"« {t[i].v} » est déjà dit ; pour le changer : « {t[i].v} devient … »")
            self.mettre("soit", l)
            self.copier(i, e)
            self.mettre("=", l)
            self.valeur(e + 1, f)
            self.voir(t[i].v, l)
            return self.fin(f, False)
        if self.idt(i, "tableau") and self.idt(i + 1):
            self.voir(t[i + 1].v, l)
            self.expr(i, f)
            return self.fin(f, False)
        # x devient E ; soit x = E ; x = E ; x += E
        p = self.chercher(i, f, ("=",) + tuple(AFFECTE), ("devient",))
        if p < f and p > i:
            if self.kw(i, "soit", "constante"):
                self.copier(i, p + 1)
                self.valeur(p + 1, f)
                if self.idt(i + 1) and not self.op(i + 2, "{"):
                    self.voir(t[i + 1].v, l)
                else:
                    for j in range(i + 2, p - 1):
                        if self.idt(j) and self.op(j + 1, ",", ")", "}"):
                            self.voir(t[j].v, l)
                return self.fin(f, valeur, court)
            self.mot_perdu(i, p)
            dev = self.idt(p, "devient")
            if p + 1 == f:
                self.erreur(p, f"une valeur est attendue après « {t[p].v} »")
            if dev and p == i + 1 and self.idt(i) and self.ligne_de(t[i].v) is None:
                if t[i].v in self.tous and t[i].v not in self.fonctions:
                    self.erreur(i, f"« {t[i].v} » est dit hors de cette fonction, qui ne le voit pas : donnez-le-lui, et qu'elle rende la nouvelle valeur")
                self.erreur(i, f"« {t[i].v} » n'est pas encore dit : « {t[i].v} est … »")
            self.expr(i, p)
            if dev:
                self.mettre("=", t[p].l)
            else:
                self.copier(p, p + 1)
            self.valeur(p + 1, f)
            if p == i + 1 and self.idt(i) and t[i].v in self.faits:
                nom = t[i].v
                self.mettre(f"; {nom}·dits = [", l)
                self.texte(f"ligne {lieu_mot(l) & 0xFFFF} : ", l)
                self.mettre(f"+ texte ( {nom} ) ]", l)
            return self.fin(f, valeur, court)
        q = self.chercher(i, f, ("?",))
        if q < f and self.op(q + 1, "{"):
            g = self.question(i, q, valeur)
            if g != f:
                self.erreur(g, "une phrase se finit avec sa ligne (ou « ; »)")
            return g + 1 if self.op(g, ";") else g
        if self.idt(i) and i + 1 < f and self.une_valeur(i + 1) and not self.neuve(i + 1) and t[i].v not in MOTS_DE_PLACE_SEULS \
                and self.ligne_de(t[i].v) is None and (t[i].v in self.fonctions or t[i].v in langue()[1]):
            # afficher "bonjour", nom
            self.copier(i, i + 1)
            self.mettre("(", l)
            self.places(i + 1, f)
            self.mettre(")", t[f - 1].l)
            return self.fin(f, False)
        if self.chercher(i, f, ("->",)) < f:
            self.fleches(i, f, True)
            return self.fin(f, valeur, court)
        if f == i + 1 and self.idt(i) and not valeur and not (self.op(f, ";") and t[f].brut != "+") and t[i].v not in MOTS_DE_PLACE_SEULS and self.ligne_de(t[i].v) is None:
            # salut : l'ordre seul, sans rien lui donner
            if t[i].v not in self.fonctions and t[i].v not in langue()[1]:
                self.erreur(i, f"« {t[i].v} » : seul sur sa ligne, ce mot ne fait rien")
            self.copier(i, f)
            self.mettre("( )", l)
            return self.fin(f, False)
        self.mot_perdu(i, f)
        self.expr(i, f)
        return self.fin(f, valeur, court)

    # ---- les valeurs
    def valeur(self, a, b):
        """ce que l'on range ou que l'on rend : une question aussi"""
        q = self.chercher(a, b, ("?",))
        if a == b:
            self.erreur(a, "une valeur est attendue")
        if q < b and self.op(q + 1, "{"):
            k = len(self.omis)
            g = self.question(a, q, True)
            del self.omis[k:]
            if g != b:
                self.erreur(g, "une question entre parenthèses, si sa réponse sert à un calcul")
            return
        self.expr(a, b)

    def une_place(self, d, a):
        """une valeur, avec son nom ou non (« nom : valeur »)"""
        if self.idt(d) and self.op(d + 1, ":") and d + 2 < a:
            self.copier(d, d + 2)
            d += 2
        self.valeur(d, a)

    def places(self, a, b):
        """des valeurs séparées par des virgules (ou « ; »), ou une par ligne"""
        d = a
        while a <= b:
            if a == b or self.op(a, ",", ";"):
                if d < a:
                    self.une_place(d, a)
                if a < b:
                    self.copier(a, a + 1)
                d = a = a + 1
            elif self.coupe(a, d):
                # une valeur par ligne, sans virgule si l'on veut
                self.une_place(d, a)
                self.mettre(",", self.t[a - 1].l)
                d = a
                a = self.apres(a, b)
            else:
                a = self.apres(a, b)

    def fleches(self, a, b, phrase=False):
        """« E -> f -> g(2) » : g(f(E), 2) ; en fin de phrase, « -> x » : soit x = …"""
        l, garde = self.t[a].l, self.r
        p = self.chercher(a, b, ("->",))
        if p == a:
            self.erreur(a, "une valeur est attendue avant « -> »")
        self.r = []
        if phrase:
            self.places(a, p)
        else:
            self.expr(a, p)
        compare = self.chercher(a, p, COMPARE) < p
        while True:
            v, i, self.r = self.r, p + 1, []
            if compare:
                self.erreur(p, "« -> » prend tout ce qui est à sa gauche : mettez la comparaison entre parenthèses")
            p = self.chercher(i, b, ("->",))
            if not self.idt(i) or i >= p:
                self.erreur(min(i, b - 1), "après « -> » : une fonction, ou le nom d'une variable neuve")
            j = i + 1
            while self.op(j, ".") and self.idt(j + 1):
                j += 2
            nom = self.t[i].v
            if phrase and p == b and j == b and j == i + 1 and nom not in self.fonctions and (nom not in langue()[1] or self.ligne_de(nom) is not None) \
                    and self.ligne_de(nom) != 0:
                deja = self.ligne_de(nom)
                if deja is not None:
                    self.erreur(i, f"« {nom} » est déjà dit (ligne {lieu_mot(deja) & 0xFFFF}) ; pour le changer : « {nom} devient … »")
                if sum(x.k == "id" and x.v == nom for x in self.t) < 2:
                    self.erreur(i, f"« {nom} » n'est ni une fonction, ni un nom relu plus loin")
                self.r = garde
                self.mettre(f"soit {nom} =", l)
                self.r += v
                self.voir(nom, l)
                return
            self.copier(i, j)
            self.mettre("(", self.t[i].l)
            self.r += v
            if self.op(j, "("):
                g = self.groupe(j)
                if g > j + 1:
                    self.mettre(",", self.t[j].l)
                    self.places(j + 1, g)
                j = g + 1
            self.mettre(")", self.t[i].l)
            if j < p:
                if not self.t[j].k == "op" and not self.kw(j, "sinon") and not self.idt(j, "est", "n'est pas") or self.op(j, "("):
                    self.erreur(j, f"après « {nom} » : une flèche, un calcul, ou la fin de la phrase")
                self.suite(j, p)
                compare = self.chercher(j, p, COMPARE) < p
            if p == b:
                self.r = garde + self.r
                return

    def expr(self, a, b):
        """t[a:b], une valeur : ses flèches, ses « est », ses blocs"""
        if self.chercher(a, b, ("->",)) < b:
            self.fleches(a, b)
        else:
            self.suite(a, b)

    def suite(self, a, b):
        t = self.t
        d = a
        while a < b:
            if self.kw(a, "fonction") and self.op(a + 1, "("):
                c = self.corps_sans_nom(a)
                if c is None:
                    g = self.groupe(a + 1) + 1
                    self.copier(a, g)
                    a = g
                    continue
                self.copier(a, c)
                n = len(self.noms)
                for j in range(a + 2, c):
                    if self.idt(j) and self.op(j - 1, "(", ",") and self.groupe_de(a + 1, j):
                        self.voir(t[j].v, 0)
                if self.op(c, "{"):
                    a = self.bloc(c, False)
                else:
                    self.mettre("{ retour", t[c].l)
                    self.valeur(c + 1, b)
                    self.mettre("; }", t[b - 1].l)
                    a = b
                del self.noms[n:]
            elif self.kw(a, "si", "selon") or self.op(a, "{") and a == d:
                k = len(self.omis)
                a = self.si(a, True) if self.kw(a, "si") else self.selon(a, True) if self.kw(a, "selon") else self.bloc(a, True)
                del self.omis[k:]
            elif self.op(a, "(", "[", "{"):
                g = self.groupe(a)
                self.copier(a, a + 1)
                self.places(a + 1, g)
                self.copier(g, g + 1)
                a = g + 1
            elif self.idt(a, "est") and a > d and self.est_ici(a):
                self.mettre("==", t[a].l)
                a += 1
            elif self.idt(a, "n'est pas"):
                self.mettre("!=", t[a].l)
                a += 1
            else:
                self.copier(a, a + 1)
                a += 1


# ---- 0.944 : les tournures du français courant, et les blocs en retrait : la toute première relecture
MOTS_RETRAIT = {m: i + 1 for i, m in enumerate("si sinon pour tantque repeter supposons retenir fonction structure enumeration essayer selon alors "
                                               "reaction tant que de a fois est devient rend retour".split())}
R_SI, R_SINON, R_POUR, R_TANTQUE, R_REPETER, R_SUPPOSONS, R_RETENIR, R_FONCTION, R_STRUCTURE, R_ENUM, R_ESSAYER, R_SELON, R_ALORS, R_REACTION, \
    R_TANT, R_QUE, R_DE, R_A, R_FOIS, R_EST, R_DEVIENT, R_REND, R_RETOUR = range(1, 24)


def retraits(jetons):
    """0.944 : « pour i de 1 à 5 », « répéter 3 fois », « tant que », « si … alors », « fonction salut { » ; une ligne qui finit par « : » (ou
    « ? » ; ou « si … », « pour … », « fonction … » suivis de lignes en retrait) ouvre un bloc : toutes les lignes en retrait. Remis dans la
    forme du langage (« { … } ») avant tout le reste ; un programme d'avant n'y change pas (les deux compilateurs font la même)."""
    p = Retraits([Mot(k, v, l, b) for (k, v, l), b in zip(jetons, jetons.bruts)], jetons.debuts)
    p.tournures()
    p.blocs()
    if not p.change:
        return jetons
    n = Jetons()
    n.extend((x.k, x.v, x.l) for x in p.t[:-4])
    n.bruts = [x.brut for x in p.t[:-4]]
    return n


class Retraits:
    op, kw, idt, eof, erreur = Phrases.op, Phrases.kw, Phrases.idt, Phrases.eof, Phrases.erreur
    finit, commence, valeur_avant, une_valeur = Phrases.finit, Phrases.commence, Phrases.valeur_avant, Phrases.une_valeur

    def __init__(self, t, debuts):
        self.poser(t, [debuts.get(i, 0) for i in range(len(t))])
        self.change = False

    def poser(self, t, c):
        """c : la colonne du premier mot de chaque ligne (de 1 en 1 ; 0 : pas le premier) ; m : les mots qui comptent ici"""
        marge = 4 if len(t) < 5 or t[-2].k != "eof" else 0
        self.t = t + [Mot("eof", None, t[-1].l) for _ in range(marge)]       # (une marge : on regarde plus loin)
        self.c = c + [0] * marge
        self.m = [MOTS_RETRAIT.get(plier(x.v, True), 0) if x.k in ("id", "kw") else 0 for x in self.t]

    def suit(self, i):
        """une valeur commence-t-elle en i ?"""
        return self.une_valeur(i) or self.op(i, "(", "-", "@")

    def nombre(self, i):
        return self.t[i].k not in ("str", "eof") and self.t[i].brut[:1] in tuple("0123456789")

    def debute(self, i):
        return i == 0 or self.op(i - 1, "{", "}", ";", ":") or self.c[i] > 0 and self.finit(i - 1)

    def cherche(self, i, m, affecte=False):
        """le mot m (ou le signe « = »), hors de tout crochet, avant la fin de la phrase, « : », « { » ou « alors » ; 0 : il n'y est pas"""
        d, p = i, 0
        while not self.eof(i):
            if p == 0 and (self.op(i, "=") if affecte else self.m[i] == m and (m != R_A or self.valeur_avant(i - 1) and self.suit(i + 1))):
                return i
            if p == 0 and (self.op(i, "{", ":", ";", ")", "]", "}") or self.m[i] == R_ALORS
                           or i > d and self.c[i] > 0 and self.finit(i - 1) and self.commence(i)):
                return 0
            p += self.op(i, "(", "[", "{") - self.op(i, ")", "]", "}")
            i += 1
        return 0

    def tournures(self):
        t, m, fait, libre = self.t, self.m, {}, 0          # libre : on sort d'une réaction (elle garde ses mots)
        for i in range(len(t) - 4):
            x = m[i]
            if not x and not self.op(i, "=") or i < libre:
                continue
            if x == R_REACTION and self.idt(i + 1) and self.op(i + 2, "("):
                j = i
                while not self.op(j, "{") and not self.eof(j):
                    j += 1
                p = 0
                while not self.eof(j):
                    p += self.op(j, "(", "[", "{") - self.op(j, ")", "]", "}")
                    if p == 0:
                        break
                    j += 1
                libre = j
            elif x == R_FONCTION and self.idt(i + 1) and self.c[i + 1] == 0 and self.debute(i) and (
                    self.op(i + 2, "{", ":") or self.idt(i + 2) and plier(t[i + 2].v) == "rend" or self.c[i + 2] > 0):
                fait[i + 1] = [t[i + 1], ("op", "("), ("op", ")")]
            elif x == R_TANT and m[i + 1] == R_QUE and self.c[i + 1] == 0 and self.debute(i):
                fait[i], fait[i + 1] = [("kw", "tantque")], []
                self.condition(i + 2, fait)
            elif x == R_POUR and self.idt(i + 1) and m[i + 2] == R_DE and self.suit(i + 3):
                j = self.cherche(i + 3, R_A)
                if not j:
                    self.erreur(i, "« pour i de A à B » : il manque « à » et sa valeur")
                fait[i + 2], fait[j] = [("kw", "dans")], [("op", "..=")]
                if j == i + 4 and t[i + 3].k == "num" and t[j + 1].k == "num" and t[i + 3].v > t[j + 1].v and not self.op(j + 2, "+", "-", "*", "/", "%"):
                    # de 10 à 0 : à rebours
                    fait[i + 3], fait[j + 1] = [t[j + 1]], [t[i + 3]]
                    if self.idt(j + 2, "par"):
                        fait[j + 2] = [t[j + 2]] + ([] if self.op(j + 3, "-") else [("op", "-")])
                    else:
                        fait[j + 1] += [("id", "par"), ("op", "-"), ("num", 1)]
            elif x == R_REPETER and self.debute(i) and self.suit(i + 1) and not self.op(i + 1, "("):
                j = self.cherche(i + 1, R_FOIS)
                if j and (self.op(j + 1, ":", "{") or self.c[j + 1] > 0 or self.eof(j + 1)):
                    fait[i] = [("kw", "pour"), ("id", "_"), ("kw", "dans"), ("num", 0), ("op", ".."), ("op", "(")]
                    fait[j] = [("op", ")")]
            elif x == R_SI or x == R_TANTQUE:
                self.condition(i + 1, fait)
            elif (x == R_EST or x == R_DEVIENT or not x) and self.nombre(i + 1) and self.op(i + 2, ",") and self.nombre(i + 3) \
                    and i > 0 and self.valeur_avant(i - 1) and (self.c[i + 4] > 0 or self.eof(i + 4) or self.op(i + 4, ";")):
                self.erreur(i, "un nombre s'écrit avec un point : 19.90, pas 19,90")
        if fait:
            r, c = [], []
            for i, x in enumerate(t):
                for q, y in enumerate(fait.get(i, [x])):
                    r.append(y if isinstance(y, Mot) else Mot(y[0], y[1], x.l))
                    c.append(self.c[i] if q == 0 else 0)
            self.poser(r, c)
            self.change = True

    def condition(self, i, fait):
        """pas de « = » ; « … alors phrase » : « … : phrase », et le « sinon » qui suit"""
        t, m = self.t, self.m
        j = self.cherche(i, 0, True)
        if j:
            self.erreur(j, "« = » range une valeur ; pour comparer : « x est 5 », ou « x == 5 »")
        j = self.cherche(i, R_ALORS)
        if j:
            fait[j] = [] if self.op(j + 1, "{") else [("op", ":")]
            s = j + 1
            while not self.eof(s) and m[s] != R_SINON and not self.c[s] > 0:
                s += 1
            if m[s] == R_SINON and self.c[j + 1] == 0 and self.c[s + 1] == 0 and m[s + 1] != R_SI and not self.op(s + 1, ":", "{", "("):
                fait[s] = [t[s], ("op", ":")]

    def blocs(self):
        t, m, c, r = self.t, self.m, self.c, []
        # ce qui est ouvert : [« ( », « [ », « { », « ? » (les réponses d'une question) ou « R » (un bloc en retrait), l'état de la ligne qui l'ouvre,
        # la colonne de ses lignes, ses lignes sont-elles des réponses ?]
        pile = []
        # la phrase : sa colonne, son premier mot, un mot qui ouvre un bloc y est, elle a déjà eu sa suite sur la ligne, c'est une déclaration
        col, tete, ouvre, finie, entete = 0, 0, False, False, False
        i = neuf = 0                                       # neuf : le premier mot d'un bloc
        while True:
            x = t[i]
            if self.eof(i) or c[i] > 0 and (not pile or pile[-1][0] not in "([") and (
                    i == neuf or self.op(i - 1, "{", ";") or self.op(i - 1, ",") and pile and (pile[-1][0] in "?{" or pile[-1][3])
                    or self.finit(i - 1) and (self.commence(i) or m[i] == R_SINON)):
                while pile and pile[-1][0] == "R" and (self.eof(i) or c[i] <= pile[-1][1][0]):
                    r.append(Mot("op", "}", r[-1].l))
                    pile.pop()
                if self.eof(i):
                    break
                if pile and pile[-1][0] == "R" and c[i] < pile[-1][2]:
                    self.erreur(i, "ce retrait ne tombe sous aucun bloc : alignez la ligne sur celles de son bloc")
                if finie and c[i] > col:
                    self.erreur(i, "en retrait sous une phrase déjà finie : pour un bloc, « : » finit la ligne, et toute la suite est en retrait")
                col, tete, ouvre, finie, entete = c[i], m[i], False, False, False
            if self.op(i, "(", "[", "{"):
                pile.append(["(" if x.v == "{" and m[i - 1] == R_SELON else "?" if x.v == "{" and (self.op(i - 1, "?") or tete == R_SELON) else x.v, (col, tete, ouvre, finie, entete), 0, False])
                tete, ouvre, finie, entete = 0, False, False, False
                r.append(x)
                i += 1
                continue
            if self.op(i, ")", "]", "}"):
                while pile and pile[-1][0] == "R":
                    r.append(Mot("op", "}", r[-1].l))
                    pile.pop()
                if pile:
                    genre, (col, tete, ouvre, finie, entete), _, _ = pile.pop()
                    if x.v == "}" and genre != "(":
                        tete = 0
            ouvre = ouvre or 0 < m[i] <= R_SELON
            entete = (entete or m[i] in (R_FONCTION, R_STRUCTURE, R_ENUM)) and m[i] not in (R_REND, R_RETOUR)
            y = i + 1
            fin = c[y] > 0 or self.eof(y)
            plus = c[y] > col and not self.op(y, "{")
            bloc = question = False
            if (not pile or pile[-1][0] not in "([") and i < len(t) - 4:
                if self.op(i, ":") and (ouvre or fin and c[y] > col or pile and (pile[-1][0] == "?" or pile[-1][3])):
                    if fin and c[y] <= col:
                        self.erreur(i, "après « : », la suite est sur la même ligne, ou en retrait sur les lignes d'après")
                    bloc, question = fin, tete == R_SELON
                    finie = finie or not fin and not entete
                elif not fin or not plus:
                    pass
                elif self.op(i, "?"):
                    bloc = question = not entete and self.commence(y)
                elif m[i] == R_ALORS or m[i] == R_SINON and (c[i] > 0 or self.op(i - 1, "}")):
                    bloc = True
                elif 0 < tete <= R_SELON and not finie and self.finit(i) and self.commence(y) \
                        and not (self.idt(y) and plier(t[y].v, True) in ("exige", "garantit", "touche", "vit", "dure", "en", "par", "parmi")):
                    bloc, question = True, tete == R_SELON
            if not (bloc and self.op(i, ":")):
                r.append(x)
            if bloc:
                r.append(Mot("op", "{", x.l))
                pile.append(["R", (col, tete, ouvre, finie, entete), c[y], question])
                tete, ouvre, finie, entete = 0, False, False, False
                self.change, neuf = True, y
            i += 1
        self.t = r + t[i:i + 5]


def ecriture(jetons):
    """0.943 : l'écriture de tous les jours, comme en Rust. Une réécriture des jetons, avant tout le reste ; les deux compilateurs
    font la même, et rien d'autre ne change : x += 1 ; pour i dans 1..=5, 0..n par -1 ; une étiquette (dehors: pour … arrêter
    dehors;) ; soit y = si c { 1 } sinon { 2 }; (selon et un bloc aussi) ; soit (q, r) = f(); fonction f(): (entier, texte) ;
    soit Point { x, y } = p; ; constante x = 3; dans une fonction ; fonction f(a, b = 2), f(1, b: 3) ; type Age = entier;"""
    if not ecriture_utile(jetons):
        return jetons
    t = [Ecrit(x) for x in jetons]
    for x, b in zip(t, jetons.bruts):
        x.brut = b
    t = Ecriture(t).tout()
    n = Jetons()
    n.extend(tuple(x) for x in t)
    n.bruts = [getattr(x, "brut", str(x[1])) for x in t]
    return n


class Ecrit(tuple):
    """un jeton et son texte écrit (pour les messages)"""


def recopie(x, l):
    y = Ecrit((x[0], x[1], l))
    y.brut = getattr(x, "brut", str(x[1]))
    return y


def ecriture_utile(t):
    """y a-t-il quelque chose à réécrire ? (large : une fausse alerte ne coûte que du temps)"""
    prof, noms = 0, set()
    for i in range(len(t) - 1):
        k, v = t[i][:2]
        k2, v2 = t[i + 1][:2]
        if k == "op":
            if v == "[":
                j, p = i + 1, 0
                while t[j][0] != "eof" and p >= 0 and t[j][:2] != ("op", ";"):
                    p += (t[j][0] == "op" and t[j][1] in FERME) - (t[j][0] == "op" and t[j][1] in (")", "]", "}"))
                    j += 1
                if p >= 0:
                    return True                    # [v; n]
            if v in FERME:
                prof += 1
            elif v in (")", "]", "}"):
                prof -= 1
            elif v == "..=" or v in AFFECTE:
                return True
            elif v == "=" and k2 == "op" and v2 == "{" and prof > 0:
                return True
            if k2 == "kw" and v2 in ("si", "selon") and prof > 0 and v not in ("{", "}", ";"):
                return True
            elif v == ":" and ((k2 == "op" and v2 == "(") or (k2 == "kw" and v2 in ("pour", "tantque"))):
                return True
            if v in ("(", ",") and k2 == "id" and t[i + 2][:2] == ("op", ":") and prof > 1:
                return True
            if v in ("{", ",") and k2 == "op" and v2 == ".." and prof > 1:
                return True
        elif k == "kw":
            if v == "constante" and prof > 0:
                return True
            if v == "soit" and ((k2 == "op" and v2 == "(") or (k2 == "id" and t[i + 2][:2] == ("op", "{"))):
                return True
            if v == "retour" and ((k2 == "op" and v2 == "{") or (k2 == "kw" and v2 in ("si", "selon")) or (k2 == "op" and v2 == "(")):
                return True
            if v == "dans" and k2 == "kw" and v2 in ("si", "selon"):
                return True
            if v in ("arrêter", "continuer") and k2 == "id":
                return True
            if v == "fonction" and k2 == "id" and prof == 0:
                j = i + 2
                while t[j][0] != "eof" and t[j][:2] not in (("op", "{"), ("op", "=")):
                    j += 1
                if t[j][:2] == ("op", "="):
                    return True
        elif k == "id":
            if v == "par" and k2 == "op" and v2 == "-":
                return True
            if v in ("structure", "enumeration") and k2 == "id" and prof == 0:
                noms.add(v2)
            elif v in noms and k2 == "op" and v2 == "{" and prof > 0 and (t[i - 1][:2] == ("kw", "dans") or t[i + 2][:2] == ("op", "..")
                                                                         or t[i + 3][:2] != ("op", ":") and t[i + 2][0] == "id"):
                return True
            if v == "type" and k2 == "id" and prof == 0 and t[i + 2][:2] == ("op", "="):
                return True
    return False


class Ecriture:
    def __init__(self, t):
        self.t = t
        self.uplets = []          # les types de chaque uplet : (clé, nom, [jetons du type de chaque place])
        self.sig = {}             # fonction -> [paramètres, {rang: jetons par défaut}, combien de fois écrite]
        self.n = 0                # les noms fabriqués : __v1, __e2…
        self.champs = {}          # structure -> ses champs
        self.valeurs = {}         # énumération -> ses valeurs
        self.boucles = []
        self.fixes = []           # les constantes d'une fonction : (nom, ligne)
        self.f_uplet = None

    # ---- lire
    def op(self, i, *v):
        return self.t[i][0] == "op" and self.t[i][1] in v

    def kw(self, i, *v):
        return self.t[i][0] == "kw" and self.t[i][1] in v

    def idt(self, i, *v):
        return self.t[i][0] == "id" and (not v or self.t[i][1] in v)

    def erreur(self, i, m):
        raise VtxError(f"ligne {self.t[i][2]} : {m}")

    def groupe(self, i):
        """la place du crochet qui ferme celui qui s'ouvre en i"""
        d, p = i, 0
        while True:
            if self.op(i, "(", "[", "{"):
                p += 1
            elif self.op(i, ")", "]", "}"):
                p -= 1
                if p == 0:
                    return i
            elif self.t[i][0] == "eof":
                self.erreur(d, f"« {FERME[self.t[d][1]]} » manquant")
            i += 1

    def jusqua(self, i, *v):
        """la place du premier de ces signes, à cette profondeur (ou d'un crochet qui ferme)"""
        while not (self.op(i, *v) or self.op(i, ")", "]", "}") or self.t[i][0] == "eof"):
            i = self.groupe(i) + 1 if self.op(i, "(", "[", "{") else i + 1
        return i

    def places(self, a, b):
        """les morceaux entre virgules de t[a:b] : [(début, fin)…]"""
        r, d, i = [], a, a
        while i < b:
            if self.op(i, "(", "[", "{"):
                i = self.groupe(i)
            elif self.op(i, ","):
                r.append((d, i))
                d = i + 1
            i += 1
        if d < b:
            r.append((d, b))
        return r

    # ---- écrire
    def faits(self, texte, l):
        """des jetons écrits en clair, un blanc entre deux"""
        return [("kw", m, l) if m in MOTS_CLES else ("num", int(m), l) if m.isdigit()
                else ("id", m, l) if (m[0].isalpha() or m[0] == "_") else ("op", m, l) for m in texte.split()]

    def mettre(self, a, b, neufs):
        self.t[a:b] = neufs

    def nom(self, lettre):
        self.n += 1
        return f"__{lettre}{self.n}"

    # ---- le programme
    def tout(self):
        self.alias()
        # les en-têtes d'abord : un appel peut précéder sa fonction
        i = 0
        while self.t[i][0] != "eof":
            if self.kw(i, "fonction") and self.idt(i + 1) and self.op(i + 2, "("):
                i = self.entete(i)
            elif self.idt(i, "structure") and self.idt(i + 1) and self.op(i + 2, "{"):
                self.types_uplets(i + 2, self.groupe(i + 2))
                f = self.groupe(i + 2)
                self.champs[self.t[i + 1][1]] = [self.t[x][1] for x, _y in self.places(i + 3, f)]
                i = f
            elif self.idt(i, "enumeration") and self.idt(i + 1) and self.op(i + 2, "{"):
                f = self.groupe(i + 2)
                self.valeurs[self.t[i + 1][1]] = [self.t[x][1] for x, _y in self.places(i + 3, f)]
                i = f
            elif self.op(i, "{", "(", "["):
                i = self.groupe(i)
            i += 1
        tout, r, i = self.t, [], 0
        while tout[i][0] != "eof":
            # une fonction à la fois, dans sa liste à elle
            self.t = tout
            if self.kw(i, "fonction") and self.idt(i + 1) or self.idt(i, "reaction") and self.idt(i + 1):
                j = i
                while tout[j][0] != "eof" and not self.op(j, "{"):
                    j = self.groupe(j) + 1 if self.op(j, "(") else j + 1
                f = self.groupe(j) if self.op(j, "{") else j
                self.t = tout[i:f + 1] + [("eof", None, tout[min(f, len(tout) - 1)][2])]
                if self.kw(0, "fonction"):
                    self.fonction(j - i)
                elif self.op(j - i, "{"):
                    self.expr(j - i + 1, "}")
                r += self.t[:-1]
                i = f + 1
            elif self.idt(i) and self.op(i + 1, "(") and self.t[i][1] in self.sig:
                # exemple f(1) == 3; : l'appel complété, comme dans une fonction
                f = self.groupe(i + 1)
                self.t = tout[i:f + 1] + [("eof", None, tout[f][2])]
                self.appel(0, False)
                r += self.t[:-1]
                i = f + 1
            else:
                r.append(tout[i])
                i += 1
        fin = tout[i]
        for _cle, nom, types in self.uplets:
            r += self.faits(f"structure {nom} {{", fin[2])
            for k, ty in enumerate(types):
                if k:
                    r.append(("op", ",", fin[2]))
                r.append(("id", f"c{k}", fin[2]))
                if ty:
                    r += [("op", ":", fin[2])] + [recopie(x, fin[2]) for x in ty]
            r.append(("op", "}", fin[2]))
        return r + [fin]

    def alias(self):
        """type Age = entier; : le nom vaut le type, partout (pas après un point, ni devant « : », un champ)"""
        noms, i = {}, 0
        while self.t[i][0] != "eof":
            if self.op(i, "{", "(", "["):
                i = self.groupe(i)
            elif self.idt(i, "type") and self.idt(i + 1) and self.op(i + 2, "="):
                f = i + 3
                while not self.op(f, ";"):
                    if self.t[f][0] == "eof":
                        self.erreur(i, "« ; » manquant après « type »")
                    f += 1
                if self.t[i + 1][1] in noms:
                    self.erreur(i, f"type déjà défini : « {self.t[i + 1][1]} »")
                if f == i + 3:
                    self.erreur(i, "un type est attendu après « = »")
                noms[self.t[i + 1][1]] = self.t[i + 3:f]
                self.mettre(i, f + 1, [])
                continue
            i += 1
        if not noms:
            return
        for _ in range(8):               # un type peut en nommer un autre
            r, change = [], False
            for q, x in enumerate(self.t):
                if x[0] == "id" and x[1] in noms and not (q > 0 and self.op(q - 1, ".")) and not self.op(q + 1, ":"):
                    r += [recopie(y, x[2]) for y in noms[x[1]]]
                    change = True
                else:
                    r.append(x)
            self.t = r
            if not change:
                return
        self.erreur(0, "un type ne peut pas se nommer lui-même")

    def uplet(self, types):
        cle = " , ".join(" ".join(str(x[1]) for x in ty) for ty in types)
        for c, nom, _ in self.uplets:
            if c == cle and any(types):
                return nom
        self.uplets.append((cle, f"__uplet{len(self.uplets) + 1}", types))
        return self.uplets[-1][1]

    def types_uplets(self, a, b):
        """« : (T1, T2) » entre a et b : une structure à elle, une par liste de types ; rend b, déplacé"""
        i = a
        while i < b:
            if self.op(i, ":") and self.op(i + 1, "("):
                f = self.groupe(i + 1)
                b -= f
                b += self.types_uplets(i + 2, f)        # un uplet dans un uplet
                f = self.groupe(i + 1)
                pl = self.places(i + 2, f)
                if len(pl) < 2:
                    self.erreur(i, "plusieurs résultats : au moins deux types entre parenthèses")
                nom = self.uplet([self.t[x:y] for x, y in pl])
                self.mettre(i + 1, f + 1, [("id", nom, self.t[i][2])])
                b -= f - (i + 1)
            i += 1
        return b

    def entete(self, i):
        """fonction f(a, b: T = 2): (T1, T2) { : les valeurs par défaut notées et retirées, les uplets nommés"""
        nom, f = self.t[i + 1][1], self.groupe(i + 2)
        params, defauts, retirer = [], {}, []
        for x, y in self.places(i + 3, f):
            e = self.jusqua(x, "=")
            if self.idt(x):
                params.append(self.t[x][1])
            if e < y:
                defauts[len(params) - 1] = self.t[e + 1:y]
                retirer.append((e, y))
            elif defauts:
                self.erreur(x, f"« {self.t[x][1]} » vient après un paramètre qui a une valeur par défaut : donnez-lui-en une aussi")
        for e, y in reversed(retirer):
            self.mettre(e, y, [])
        if nom in self.sig:
            self.sig[nom][2] += 1
            if defauts or self.sig[nom][1]:
                self.erreur(i, f"« {nom} » est écrite plusieurs fois : pas de valeur par défaut")
        else:
            self.sig[nom] = [params, defauts, 1]
        f = self.groupe(i + 2)
        self.types_uplets(i + 3, f)
        f = self.groupe(i + 2)
        c = self.jusqua(f + 1, "{")
        c = self.types_uplets(f + 1, c)
        return self.groupe(c) if self.op(c, "{") else c - 1

    def fonction(self, j):
        """le corps commence en j"""
        self.boucles, self.fixes, self.f_uplet = [], [], None
        if not self.op(j, "{"):
            return
        f = self.groupe(2)
        if self.op(f + 1, ":") and self.idt(f + 2) and self.t[f + 2][1].startswith("__uplet"):
            self.f_uplet = self.t[f + 2][1]
        elif not self.op(f + 1, ":"):
            # sans type écrit : « retour (a, b); » en fait un uplet d'entiers
            k = j + 1
            while self.t[k][0] != "eof":
                if self.kw(k, "fonction") and self.op(k + 1, "("):
                    k = self.jusqua(self.groupe(k + 1) + 1, "{")
                    k = self.groupe(k) if self.op(k, "{") else k
                elif self.kw(k, "retour") and self.op(k + 1, "(") and self.op(self.groupe(k + 1) + 1, ";"):
                    n = len(self.places(k + 2, self.groupe(k + 1)))
                    if n > 1:
                        self.f_uplet = self.uplet([[] for _ in range(n)])
                        self.mettre(f + 1, f + 1, self.faits(f": {self.f_uplet}", self.t[f][2]))
                        j += 2
                        break
                k += 1
        self.bloc(j)

    # ---- les instructions : chacune rend la place qui suit la sienne
    def bloc(self, i):
        """t[i] est « { » ; rend la place de « } »"""
        n = len(self.fixes)
        i += 1
        while not self.op(i, "}"):
            if self.t[i][0] == "eof":
                return i - 1
            i = self.instruction(i)
        del self.fixes[n:]
        return i

    def instruction(self, i):
        l = self.t[i][2]
        etiquette = None
        if self.idt(i) and self.op(i + 1, ":") and self.kw(i + 2, "pour", "tantque"):
            etiquette = self.t[i][1]
            if any(b[0] == etiquette for b in self.boucles):
                self.erreur(i, f"l'étiquette « {etiquette} » est déjà celle d'une boucle autour")
            self.mettre(i, i + 2, [])
        while self.kw(i, "si", "pour", "selon", "tantque"):
            d = self.valeur_de_tete(i)
            if d is None:
                break
            i = self.instruction(self.cacher(i, d))
        if self.kw(i, "si"):
            return self.si(i)
        if self.kw(i, "tantque"):
            return self.boucle(i, self.expr(i + 1, "{"), etiquette, i)
        if self.kw(i, "pour"):
            return self.pour(i, etiquette)
        if self.kw(i, "selon"):
            return self.selon(i)
        if self.kw(i, "hypothèse") and self.op(i + 1, "{"):
            return self.bloc(i + 1) + 1
        if self.idt(i, "essayer") and self.op(i + 1, "{"):
            i = self.bloc(i + 1) + 1
            if self.kw(i, "sinon"):
                i += 1
                if self.op(i, "("):
                    i = self.groupe(i) + 1
                if self.op(i, "{"):
                    i = self.bloc(i) + 1
            return i
        if self.idt(i, "supposons") and self.idt(i + 1) and self.idt(i + 2, "parmi"):
            i = self.expr(i + 3, "{")
            if self.op(i, "{"):
                i = self.bloc(i) + 1
            if self.idt(i, "retenir"):
                i += 2
                if self.op(i, ";"):
                    return i + 1
            if self.idt(i, "alors") and self.op(i + 1, "{"):
                i = self.bloc(i + 1) + 1
                if self.kw(i, "sinon") and self.op(i + 1, "{"):
                    i = self.bloc(i + 1) + 1
            return i
        if self.kw(i, "arrêter", "continuer") and self.idt(i + 1):
            return self.sortir(i)
        if self.kw(i, "constante"):
            if not (self.idt(i + 1) and self.op(i + 2, "=", ":")):
                self.erreur(i, "constante NOM = valeur;")
            self.mettre(i, i + 1, [("kw", "soit", l)])
            nom = self.t[i + 1][1]
            j = self.instruction(i)
            self.fixes.append((nom, l))
            return j
        d = self.une_valeur_dedans(i)
        if d is not None:
            # f(1, si c { 2 } sinon { 3 }); x *= selon y { … }; : la valeur d'abord, dans une variable cachée
            return self.instruction(self.instruction(self.cacher(i, d)))
        if self.kw(i, "soit"):
            if self.op(i + 1, "(") or self.idt(i + 1) and self.op(i + 2, "{"):
                self.destructurer(i)
            e = self.jusqua(i + 1, "=", ";")
            if self.op(e, "="):
                e = self.types_uplets(i + 1, e)
                if self.valeur_ici(e + 1):
                    v = self.nom("v")
                    nom, ty = self.t[i + 1], self.t[i + 2:e]
                    self.mettre(i, e + 1, [])
                    pf = [self.faits(f"soit {v}", l) + ty + [("op", "=", l)], self.faits(f"{v} =", l)]
                    f = self.valeur(i, pf, [0])
                    self.fin_valeur(f)
                    self.mettre(f, f + 1, [("kw", "soit", l), nom] + ty + self.faits(f"= {v} ;", l))
                    return f + len(ty) + 5
                return self.fin(self.expr(e + 1, ";"))
        if self.kw(i, "retour"):
            if self.valeur_ici(i + 1):
                self.mettre(i, i + 1, [])
                pf = [("kw", "retour", l)]
                f = self.valeur(i, [pf, pf], [0])
                self.fin_valeur(f)
                self.mettre(f, f + 1, [])
                return f
            if self.op(i + 1, "("):
                g = self.groupe(i + 1)
                pl = self.places(i + 2, g)
                if self.op(g + 1, ";") and len(pl) > 1:
                    if self.f_uplet is None:
                        self.erreur(i, "plusieurs résultats : écrivez leurs types dans l'en-tête, « : (entier, texte) »")
                    self.construire(i + 1, g, pl, self.f_uplet)
            return self.fin(self.expr(i + 1, ";"))
        if self.op(i, "(") and self.op(self.groupe(i) + 1, "="):
            self.echanger(i)
            return self.instruction(i)
        e = self.jusqua(i, "=", ";", *AFFECTE)
        if self.op(e, *AFFECTE):
            # x += v : x = x + (v)
            q, case = i, -1
            while q < e:
                if self.op(q, "["):
                    case = q
                if self.op(q, "(") and q > i and (self.idt(q - 1) or self.op(q - 1, ")", "]")):
                    if case < 0:
                        self.erreur(i, f"« {self.t[e][1]} » relirait un appel : rangez-le d'abord dans une variable")
                    # t[f()] += v : le numéro de la case d'abord, dans une variable cachée
                    v, l, g = self.nom("v"), self.t[case][2], self.groupe(case)
                    dedans = self.t[case + 1:g]
                    self.mettre(case + 1, g, [("id", v, l)])
                    self.mettre(i, i, self.faits(f"soit {v} =", l) + dedans + [("op", ";", l)])
                    return self.instruction(self.instruction(i))
                if case >= 0 and q == self.groupe(case):
                    case = -1
                q += 1
            f = self.jusqua(e + 1, ";")
            le = self.t[e][2]
            neufs = [("op", "=", le)] + self.t[i:e] + [("op", AFFECTE[self.t[e][1]], le), ("op", "(", le)] + self.t[e + 1:f] \
                + [("op", ")", le)]
            self.mettre(e, f, neufs)
        if self.op(e, "="):
            if e == i + 1 and self.idt(i):
                for nom, lf in reversed(self.fixes):
                    if nom == self.t[i][1]:
                        self.erreur(i, f"« {nom} » est une constante (ligne {lf}) : elle ne change plus")
            if self.valeur_ici(e + 1):
                pf = self.t[i:e + 1]
                self.mettre(i, e + 1, [])
                f = self.valeur(i, [pf, pf], [0])
                self.fin_valeur(f)
                self.mettre(f, f + 1, [])
                return f
            self.expr(i, "=")
            e = self.jusqua(i, "=", ";")
            return self.fin(self.expr(e + 1, ";"))
        return self.fin(self.expr(i, ";", debut=True))

    def cacher(self, i, d):
        """le « si » ou le « selon » en valeur qui commence en d passe avant l'instruction i, dans une variable cachée ; rend i"""
        v, l = self.nom("v"), self.t[d][2]
        f, _ = self.fin_instruction(d)
        dedans = self.t[d:f]
        self.mettre(d, f, [("id", v, l)])
        self.mettre(i, i, self.faits(f"soit {v} =", l) + dedans + [("op", ";", l)])
        return i

    def valeur_de_tete(self, i):
        """0.957 : « si f(si c { 1 } sinon { 2 }) == x { », « pour x dans si c { a } sinon { b } { » : la place d'une valeur dans la tête de
        l'instruction qui commence en i ; None : aucune. Après « && », « || » ou « sinon », elle ne se calcule pas toujours : refusée"""
        d, prof, doute = i, 0, False
        if self.kw(i, "selon") and self.op(i + 1, "{"):
            return None
        i += 1
        while self.t[i][0] != "eof" and not (prof == 0 and self.op(i, "{", ";", "}")):
            if self.kw(i, "fonction") and self.op(i + 1, "("):
                i = self.sauter_sans_nom(i)
                continue
            if self.op(i, "(", "[", "{"):
                prof += 1
            elif self.op(i, ")", "]", "}"):
                prof -= 1
            elif self.op(i, "&&", "||") or self.kw(i, "sinon"):
                doute = True
            elif self.kw(i, "si", "selon"):
                if self.kw(d, "tantque"):
                    self.erreur(i, f"la condition d'un « tantque » se relit à chaque tour : rangez d'abord ce « {self.t[i][1]} » dans une variable")
                if doute:
                    self.erreur(i, f"ce « {self.t[i][1]} » ne se calculerait que selon ce qui le précède : rangez-le d'abord dans une variable")
                return i
            i += 1
        return None

    def une_valeur_dedans(self, i):
        """un « si » ou un « selon » dans l'expression de l'instruction qui commence en i, ailleurs qu'à la place de sa valeur"""
        e = i if self.kw(i, "retour") else self.jusqua(i, "=", ";")
        if self.kw(i, "retour") or self.op(e, "="):
            if self.valeur_ici(e + 1):
                # soit t = si c { "1" } sinon { "0" } + t; : la valeur continue, elle passe par une variable cachée
                f = self.fin_instruction(e + 1)[0]
                suit = self.kw(e + 1, "si", "selon") and self.t[f][0] == "op" and not self.op(f, ";", "}")
                return e + 1 if suit else None
        prof = 0
        while self.t[i][0] != "eof" and not (prof == 0 and self.op(i, ";", "}")):
            if self.op(i, "(", "[", "{"):
                prof += 1
            elif self.op(i, ")", "]", "}"):
                prof -= 1
            elif self.kw(i, "fonction") and self.op(i + 1, "("):
                i = self.sauter_sans_nom(i)
                continue
            elif self.kw(i, "si", "selon"):
                return i
            i += 1
        return None

    def fin(self, i):
        """après le « ; » (s'il manque, c'est l'analyse qui le dira) ; jamais sur place"""
        return i + 1 if self.op(i, ";") else i

    # ---- si, selon, un bloc : une valeur
    def valeur_ici(self, i):
        return self.kw(i, "si", "selon") or self.op(i, "{")

    def fin_valeur(self, f):
        if not self.op(f, ";"):
            self.erreur(f, "« ; » attendu après la valeur (« si … { … } sinon { … }; »)")

    def valeur(self, i, pf, etat):
        """t[i] commence si, selon ou un bloc ; pf : ce qui reçoit la première valeur, puis les autres ; rend la place après"""
        if self.op(i, "{"):
            self.mettre(i, i, self.faits("si 1", self.t[i][2]))
            return self.valeur_bloc(i + 2, pf, etat) + 1
        if self.kw(i, "si"):
            d = i
            i = self.valeur_bloc(self.expr(i + 1, "{"), pf, etat) + 1
            if not self.kw(i, "sinon"):
                self.erreur(d, "un « si » qui rend une valeur a son « sinon »")
            if self.kw(i + 1, "si"):
                return self.valeur(i + 1, pf, etat)
            return self.valeur_bloc(i + 1, pf, etat) + 1
        i = self.selon_tete(i)
        while not self.op(i, "}"):
            i = self.valeur_bloc(self.selon_etiquettes(i), pf, etat) + 1
        return i + 1

    def valeur_bloc(self, i, pf, etat):
        """un bloc dont la dernière expression, sans « ; », est la valeur ; rend la place de « } »"""
        if not self.op(i, "{"):
            self.erreur(i, "« { » attendu")
        n, sort, d = len(self.fixes), False, i
        i += 1
        while True:
            if self.t[i][0] == "eof":
                self.erreur(d, "« } » manquant")
            if self.op(i, "}"):
                if not sort:
                    self.erreur(d, "cette branche ne rend pas de valeur (sa dernière expression s'écrit sans « ; »)")
                break
            f, reste = self.fin_instruction(i)
            if reste and self.valeur_ici(i):
                i = self.valeur(i, pf, etat)
                break
            if reste:
                l = self.t[i][2]
                p = [recopie(x, l) for x in pf[0 if etat[0] == 0 else 1]]
                etat[0] = 1
                self.mettre(f, f, [("op", ";", l)])
                self.mettre(i, i, p)
                i = self.instruction(i)
                break
            sort = self.kw(i, "retour", "arrêter", "continuer") or self.idt(i, "echouer", "échouer", "quitter")
            i = self.instruction(i)
        if not self.op(i, "}"):
            self.erreur(i, "« } » attendu après la valeur d'un bloc")
        del self.fixes[n:]
        return i

    def fin_instruction(self, i):
        """la place après l'instruction qui commence en i, et vrai si c'est la valeur du bloc (rien ne la suit)"""
        if self.kw(i, "si"):
            f = self.jusqua(i + 1, "{")
            f = self.groupe(f) + 1 if self.op(f, "{") else f
            while self.kw(f, "sinon"):
                f = self.jusqua(f + 1, "{")
                f = self.groupe(f) + 1 if self.op(f, "{") else f
            return f, self.op(f, "}")
        if self.kw(i, "selon") or self.op(i, "{"):
            f = i
            if self.kw(i, "selon"):
                f = self.groupe(i + 1) + 1 if self.op(i + 1, "{") else self.jusqua(i + 1, "{")
            f = self.groupe(f) + 1 if self.op(f, "{") else f
            return f, self.op(f, "}")
        if self.kw(i, "tantque", "pour", "hypothèse") or self.idt(i, "essayer") and self.op(i + 1, "{") \
                or self.idt(i) and self.op(i + 1, ":") and self.kw(i + 2, "pour", "tantque"):
            f = self.jusqua(i + 1, "{")
            f = self.groupe(f) + 1 if self.op(f, "{") else f
            if self.kw(f, "sinon"):
                f = self.jusqua(f + 1, "{")
                f = self.groupe(f) + 1 if self.op(f, "{") else f
            return f, False
        f = self.jusqua(i, ";")
        return (f + 1, False) if self.op(f, ";") else (f, True)

    def si(self, i):
        i = self.expr(i + 1, "{")
        if not self.op(i, "{"):
            return i + 1
        i = self.bloc(i) + 1
        if self.kw(i, "sinon"):
            if self.kw(i + 1, "si"):
                return self.si(i + 1)
            if self.op(i + 1, "{"):
                return self.bloc(i + 1) + 1
        return i

    def selon_tete(self, i):
        """rend la première place dans les accolades du selon qui commence en i"""
        i = self.groupe(i + 1) + 1 if self.op(i + 1, "{") else self.expr(i + 1, "{")
        if not self.op(i, "{"):
            self.erreur(i, "« { » attendu")
        return i + 1

    def selon_etiquettes(self, i):
        """rend la place du « { » de la branche qui commence en i (ses étiquettes : {vrai, _}, (a, b), 1..5, x si c)"""
        if self.op(i, "{"):
            i = self.groupe(i) + 1
            while self.op(i, ",") and self.op(i + 1, "{"):
                i = self.groupe(i + 1) + 1
            return i
        while not self.op(i, "{"):
            if self.t[i][0] == "eof" or self.op(i, "}", ";"):
                self.erreur(i, "« { » attendu")
            if self.kw(i, "si"):
                return self.expr(i + 1, "{")
            i = self.groupe(i) + 1 if self.op(i, "(", "[") else i + 1
        return i

    def selon(self, i):
        i = self.selon_tete(i)
        while not self.op(i, "}"):
            i = self.bloc(self.selon_etiquettes(i)) + 1
        return i + 1

    # ---- les boucles
    def boucle(self, debut, i, etiquette, l0):
        """t[i] est le « { » du corps ; debut : la place de « pour » ou « tantque »"""
        l = self.t[debut][2]
        if not self.op(i, "{"):
            return i + 1
        b = [etiquette, None, []]              # son étiquette, sa variable de sortie, celles des boucles autour qu'elle quitte
        self.boucles.append(b)
        i = self.bloc(i) + 1
        self.boucles.pop()
        for cible in b[2]:
            if self.boucles and self.boucles[-1] is cible:
                n = self.faits(f"si {cible[1]} == 1 {{ arrêter ; }} si {cible[1]} == 2 {{ {cible[1]} = 0 ; continuer ; }}", l)
            else:
                n = self.faits(f"si {cible[1]} != 0 {{ arrêter ; }}", l)
            self.mettre(i, i, n)
            i += len(n)
        if b[1] is not None:
            self.mettre(debut, debut, self.faits(f"soit {b[1]} = 0 ;", l))
            i += 5
        return i

    def sortir(self, i):
        """arrêter dehors; continuer dehors; : la boucle de cette étiquette, d'où que l'on soit dedans"""
        mot, nom, l = self.t[i][1], self.t[i + 1][1], self.t[i][2]
        k = len(self.boucles) - 1
        while k >= 0 and self.boucles[k][0] != nom:
            k -= 1
        if k < 0:
            self.erreur(i, f"aucune boucle autour ne porte l'étiquette « {nom} »")
        if k == len(self.boucles) - 1:
            self.mettre(i + 1, i + 2, [])
            return self.fin(i + 1)
        cible = self.boucles[k]
        if cible[1] is None:
            cible[1] = self.nom("e")
        for b in self.boucles[k + 1:]:
            if not any(x is cible for x in b[2]):
                b[2].append(cible)
        # (0.957 : « continuer dehors; » quitte aussi les boucles du dedans : il n'en passait que le tour, sans un mot)
        self.mettre(i, i + 2, self.faits(f"{cible[1]} = {1 if mot == 'arrêter' else 2} ; arrêter", l))
        return self.fin(i + 5)

    def pour(self, i, etiquette):
        l, debut = self.t[i][2], i
        d = i + 1
        while not (self.kw(d, "dans") or self.op(d, "{", ";") or self.t[d][0] == "eof"):
            d += 1
        if not self.kw(d, "dans"):
            return self.boucle(debut, self.jusqua(d, "{"), etiquette, l)
        if self.idt(d + 1) and self.t[d + 1][1] in self.valeurs and self.op(d + 2, "{"):
            # pour o dans Outil { : toutes ses valeurs
            nom = self.t[d + 1][1]
            self.mettre(d + 1, d + 2, self.faits("[ " + " , ".join(f"{nom} . {x}" for x in self.valeurs[nom]) + " ]", self.t[d + 1][2]))
        # les bornes : a..b, a..=b, ou un tableau ; puis « par k », « en … segments »
        q = d + 1
        pts = None
        while not (self.op(q, "{") or self.idt(q, "par") or self.t[q][0] == "eof" or self.idt(q, "en") and pts is not None):
            if self.op(q, "..", "..="):
                pts = q
            q = self.groupe(q) + 1 if self.op(q, "(", "[") else self.sauter_sans_nom(q)
        if pts is not None and self.op(pts, "..=") and q == pts + 2 and self.t[pts + 1][0] == "num" and self.t[pts + 1][1] < 1 << 62:
            # 0.946 : 1..=5 est 1..6 : la borne écrite n'est pas recalculée à chaque tour
            self.mettre(pts, q, self.faits(f".. {self.t[pts + 1][1] + 1}", l))
        elif pts is not None and self.op(pts, "..="):
            self.mettre(q, q, self.faits(") + 1", l))
            self.mettre(pts, pts + 1, self.faits(".. (", l))
            q += 4
        if self.idt(q, "par") and self.op(q + 1, "-"):
            if self.t[q + 2][0] != "num" or self.t[q + 2][1] == 0 or not self.op(q + 3, "{"):
                self.erreur(q, "à rebours : « par -1 » (un nombre écrit), sans segments")
            if pts is not None and pts == d + 2 and q == pts + 2 and self.t[d + 1][0] == "num" and self.t[pts + 1][0] == "num" \
                    and self.t[d + 1][1] >= self.t[pts + 1][1]:
                a, b = self.t[d + 1][1], self.t[pts + 1][1]
                self.erreur(q, f"cette boucle ne fait aucun tour : à rebours, on écrit les mêmes bornes ({b}..{a} par -1 : de {a - 1} à {b})")
            pas = self.t[q + 2][1]
            a, b, r = self.nom("a"), self.nom("b"), self.nom("r")
            noms = self.t[i + 1:d]
            if pts is not None:
                avant = self.faits(f"soit {a} =", l) + self.t[d + 1:pts] + self.faits(f"; soit {b} =", l) + self.t[pts + 1:q] \
                    + self.faits(";", l)
                corps = self.faits("soit", l) + noms + self.faits(f"= {b} - 1 - {r} * {pas} ;", l)
                bornes = f"__rang ( {a} , {b} , {pas} )"
            else:
                avant = self.faits(f"soit {a} =", l) + self.t[d + 1:q] + self.faits(f"; soit {b} = longueur ( {a} ) ;", l)
                bornes = f"__rang ( 0 , {b} , {pas} )"
                if len(noms) >= 3 and noms[1][:2] == ("op", ","):
                    rang, noms = noms[0], noms[2:]
                else:
                    rang = ("id", self.nom("i"), l)
                corps = [("kw", "soit", l), rang] + self.faits(f"= {b} - 1 - {r} * {pas} ; soit", l) + noms \
                    + self.faits(f"= {a} [", l) + [rang] + self.faits("] ;", l)
            tete = self.faits(f"pour {r} dans 0 .. {bornes} {{", l)
            self.mettre(i, q + 4, avant + tete + corps)
            debut = i + len(avant)
            f = self.boucle(debut, debut + len(tete) - 1, etiquette, l)
            return f
        q = self.expr(d + 1, "{")
        return self.boucle(debut, q, etiquette, l)

    def sauter_sans_nom(self, i):
        """après le jeton i ; une fonction sans nom se saute d'un coup (son corps a des accolades)"""
        if self.kw(i, "fonction") and self.op(i + 1, "("):
            f = self.jusqua(self.groupe(i + 1) + 1, "{")
            return self.groupe(f) + 1 if self.op(f, "{") else f
        return i + 1

    # ---- plusieurs valeurs à la fois
    def construire(self, a, g, pl, nom):
        """(x, y) de a à g : la structure de l'uplet"""
        l = self.t[a][2]
        n = next(len(ty) for _c, m, ty in self.uplets if m == nom)
        if n != len(pl):
            self.erreur(a, f"{len(pl)} valeurs rendues, {n} annoncées")
        neufs = self.faits(f"{nom} {{", l)
        for k, (x, y) in enumerate(pl):
            neufs += self.faits(("" if k == 0 else ", ") + f"c{k} :", l) + self.t[x:y]
        self.mettre(a, g + 1, neufs + [("op", "}", l)])

    def cibles(self, i, soit):
        """les noms de « (a, b, _) » ou « Point { x, y: b } » : [(jetons du nom ou None, champ)…]"""
        g = self.groupe(i)
        r = []
        for k, (x, y) in enumerate(self.places(i + 1, g)):
            champ = f"c{k}"
            if self.op(i, "{"):
                if not self.idt(x):
                    self.erreur(x, "un nom de champ est attendu")
                champ = self.t[x][1]
                if y - x == 3 and self.op(x + 1, ":"):
                    x += 2
            cible = self.t[x:y]
            if soit and not (len(cible) == 1 and cible[0][0] == "id"):
                self.erreur(x, "un nom de variable est attendu")
            r.append((None if len(cible) == 1 and cible[0][1] == "_" else cible, champ))
        return r, g

    def destructurer(self, i):
        """soit (a, b) = f(); soit Point { x, y } = p; : une variable cachée, puis un « soit » par nom"""
        l = self.t[i][2]
        o = i + 1 if self.op(i + 1, "(") else i + 2
        cibles, g = self.cibles(o, True)
        if not self.op(g + 1, "="):
            self.erreur(g, "« = » attendu après les noms")
        f = self.jusqua(g + 2, ";")
        if self.op(o, "(") and self.op(g + 2, "(") and self.groupe(g + 2) == f - 1 and len(self.places(g + 3, f - 1)) > 1:
            # soit (a, b) = (1, 2); : place par place
            pl = self.places(g + 3, f - 1)
            if len(pl) != len(cibles):
                self.erreur(i, f"{len(cibles)} noms pour {len(pl)} valeurs")
            avant, apres = [], []
            for (c, _), (x, y) in zip(cibles, pl):
                v = self.nom("u")
                avant += self.faits(f"soit {v} =", l) + self.t[x:y] + self.faits(";", l)
                if c is not None:
                    apres += self.faits("soit", l) + c + self.faits(f"= {v} ;", l)
            self.mettre(i, f + 1, avant + apres)
            return
        v = self.nom("u")
        neufs = []
        for c, champ in cibles:
            if c is not None:
                neufs += self.faits("soit", l) + c + self.faits(f"= {v} . {champ} ;", l)
        ty = [] if self.op(o, "(") else [("op", ":", l), self.t[i + 1]]
        self.mettre(f + 1, f + 1, neufs)
        self.mettre(i + 1, g + 1, [("id", v, l)] + ty)

    def echanger(self, i):
        """(a, b) = (b, a); (q, r) = f(); : tout est lu avant d'écrire"""
        l = self.t[i][2]
        cibles, g = self.cibles(i, False)
        f = self.jusqua(g + 2, ";")
        avant, apres = [], []
        if self.op(g + 2, "(") and self.groupe(g + 2) == f - 1 and len(self.places(g + 3, f - 1)) > 1:
            pl = self.places(g + 3, f - 1)
            if len(pl) != len(cibles):
                self.erreur(i, f"{len(cibles)} places pour {len(pl)} valeurs")
            for (c, _), (x, y) in zip(cibles, pl):
                v = self.nom("u")
                avant += self.faits(f"soit {v} =", l) + self.t[x:y] + self.faits(";", l)
                if c is not None:
                    apres += c + self.faits(f"= {v} ;", l)
        else:
            v = self.nom("u")
            avant = self.faits(f"soit {v} =", l) + self.t[g + 2:f] + self.faits(";", l)
            for c, champ in cibles:
                if c is not None:
                    apres += c + self.faits(f"= {v} . {champ} ;", l)
        self.mettre(i, f + 1, avant + apres)

    # ---- les expressions
    def expr(self, i, fin, debut=False):
        """d'ici au signe « fin » de cette profondeur : les appels complétés, le corps des fonctions sans nom réécrit"""
        d = i
        while not (self.op(i, fin) or self.op(i, ")", "]", "}") or self.t[i][0] == "eof"):
            if self.kw(i, "fonction") and self.op(i + 1, "("):
                i = self.sans_nom(i)
            elif self.idt(i) and self.op(i + 1, "(") and self.t[i][1] in self.sig and not (i > 0 and self.op(i - 1, ".")):
                i = self.appel(i, debut and i == d)
            elif self.idt(i) and self.op(i + 1, "{") and self.t[i][1] in self.champs:
                self.construction(i)
                i += 1
            elif self.op(i, "[") and self.op(self.jusqua(i + 1, ";"), ";"):
                # [v; n] : n fois la valeur v
                p, l = self.jusqua(i + 1, ";"), self.t[i][2]
                g = self.groupe(i)
                self.mettre(g, g + 1, [("op", ")", l)])
                self.mettre(p, p + 1, self.faits("] ,", l))
                self.mettre(i, i, self.faits("__etendre (", l))
                i += 1
            elif self.op(i, "(", "[", "{"):
                i = self.expr(i + 1, FERME[self.t[i][1]]) + 1
            else:
                i += 1
        return i

    def construction(self, i):
        """P { x, y } : x: x, y: y ; P { x: 5, ..p } : les autres champs sont ceux de p"""
        g, l = self.groupe(i + 1), self.t[i][2]
        dits, r = [], []
        for x, y in self.places(i + 2, g):
            if self.op(x, ".."):
                base = self.t[x + 1:y]
                if y != g and not (y == g - 1 and self.op(y, ",")):
                    self.erreur(x, "« ..autre » vient en dernier")
                if not base or any(b[:2] != ("op", ".") if k % 2 else b[0] != "id" for k, b in enumerate(base)) or len(base) % 2 == 0:
                    self.erreur(x, "« ..autre » nomme une variable ou un champ (rangez-le d'abord dans une variable)")
                for c in self.champs[self.t[i][1]]:
                    if c not in dits:
                        r += ([("op", ",", l)] if r else []) + self.faits(f"{c} :", l) + base + self.faits(f". {c}", l)
                continue
            dits.append(self.t[x][1])
            r += ([("op", ",", l)] if r else []) + (self.t[x:y] if y - x > 1 or not self.idt(x) else
                                                    [self.t[x], ("op", ":", self.t[x][2]), self.t[x]])
        self.mettre(i + 2, g, r)

    def sans_nom(self, i):
        g = self.groupe(i + 1)
        j = self.jusqua(g + 1, "{")
        if not self.op(j, "{"):
            return g + 1
        j = self.types_uplets(i + 2, j)
        g = self.groupe(i + 1)
        garde = (self.boucles, self.f_uplet)
        self.boucles, self.f_uplet = [], None
        if self.op(g + 1, ":") and self.idt(g + 2) and self.t[g + 2][1].startswith("__uplet"):
            self.f_uplet = self.t[g + 2][1]
        f = self.bloc(j) + 1
        self.boucles, self.f_uplet = garde
        return f

    def appel(self, i, serie):
        """f(1, b: 3) : les arguments à leur place, les valeurs par défaut à la leur"""
        g = self.groupe(i + 1)
        params, defauts, fois = self.sig[self.t[i][1]]
        pl = self.places(i + 2, g)
        nommes = any(self.idt(x) and x + 1 < y and self.op(x + 1, ":") for x, y in pl)
        if nommes or len(pl) < len(params) and defauts and not (serie and self.op(g + 1, ":")):
            l, nom = self.t[i][2], self.t[i][1]
            if nommes and fois > 1:
                self.erreur(i, f"« {nom} » est écrite plusieurs fois : pas d'argument nommé")
            places, vus = {}, False
            for k, (x, y) in enumerate(pl):
                if self.idt(x) and x + 1 < y and self.op(x + 1, ":"):
                    vus = True
                    p = self.t[x][1]
                    if p not in params:
                        self.erreur(x, f"« {nom} » n'a pas de paramètre « {p} »")
                    if params.index(p) in places:
                        self.erreur(x, f"« {p} » est donné deux fois")
                    places[params.index(p)] = self.t[x + 2:y]
                else:
                    if vus:
                        self.erreur(x, "un argument sans nom ne vient pas après un argument nommé")
                    places[k] = self.t[x:y]
            neufs = []
            for k in range(max(len(params), len(pl))):
                if k not in places:
                    if k not in defauts:
                        self.erreur(i, f"« {nom} » : il manque « {params[k]} »")
                    places[k] = [recopie(x, l) for x in defauts[k]]
                neufs += ([("op", ",", l)] if k else []) + places[k]
            self.mettre(i + 2, g, neufs)
        return self.expr(i + 2, ")") + 1


def portees(jetons):
    """0.940 : la portée d'une variable : le bloc où « soit » (ou « pour ») la déclare. Un nom peut servir de nouveau une fois
    ce bloc fermé : la nouvelle variable est une autre, avec son type à elle. Les jetons de la seconde deviennent « x·2 » (un
    nom qu'on ne peut pas écrire), et le compilateur n'en sait rien de plus ; les deux compilateurs font la même réécriture.
    - Deux « soit x » dont le premier vit encore : refusés comme avant (« variable déjà déclarée »).
    - Une variable lue hors de son bloc (permis depuis toujours : « si c { soit y = 1; } afficher(y); ») : son nom n'est pas
      touché dans cette fonction, et l'ancienne règle vaut (un seul « soit » par nom).
    - Deux boucles « pour i dans a..b » qui se suivent se partagent i, comme avant (les mêmes mots)."""
    t = list(jetons)
    change = {}
    i, prof = 0, 0
    while i < len(t):
        k, v, _ = t[i]
        if k == "op" and v in ("{", "(", "["):
            prof += 1
        elif k == "op" and v in ("}", ")", "]"):
            prof -= 1
        elif prof == 0 and (k, v) == ("kw", "fonction") and i + 2 < len(t) and t[i + 1][0] == "id" and t[i + 2][:2] == ("op", "("):
            i = portee_fonction(t, i, change)
            continue
        i += 1
    if not change:
        return jetons
    n = Jetons()
    n.extend((k, change.get(q, v), l) for q, (k, v, l) in enumerate(t))
    n.bruts = getattr(jetons, "bruts", [str(x[1]) for x in t])
    return n


def portee_fonction(t, i, change):
    """les noms de la fonction qui commence en i ; rend la place après son corps"""
    decl = []                # nom, sorte (p paramètre, s soit, r une boucle a..b, e une boucle sur un tableau), jeton, usages, contexte
    exclus = set()
    pile = []                # les crochets ouverts : (lequel, {nom: déclaration}, contexte)
    attente = []             # les déclarations qui attendent leur bloc : (profondeur, déclaration, « { » ou « ; »)
    contextes = 0            # une fonction sans nom est un contexte à elle

    def declarer(nom, sorte, q, ctx):
        decl.append([nom, sorte, q, [], ctx])
        return len(decl) - 1

    def visible(nom):
        for _, noms, _ in reversed(pile):
            if nom in noms:
                return noms[nom]
        return None

    def ici(nom, ctx):
        """la déclaration vivante de ce nom dans ce contexte"""
        for _, noms, c in reversed(pile):
            if c != ctx:
                return None
            if nom in noms:
                return noms[nom]
        return None

    ctx = 0
    # une fonction : ses paramètres vivent dès leur parenthèse, jusqu'à la fin de son corps
    q = i
    n = len(t)
    while q < n:
        k, v, _ = t[q]
        avant = t[q - 1][:2] if q > 0 else None
        apres = t[q + 1][:2] if q + 1 < n else None
        if k == "eof":
            return q
        if (k, v) == ("kw", "fonction"):
            j = q + 1
            nommee = t[j][0] == "id"
            if nommee:
                if q != i:
                    exclus.add(t[j][1])
                j += 1
            # « fonction(entier): entier », un type : pas de corps ; une fonction sans nom, ou nommée : des noms, puis un corps
            if t[j][:2] == ("op", "(") and (nommee or avant != ("op", ":") and not type_de_fonction(t, q)):
                contextes += 1
                c2 = contextes if q != i else 0
                noms, p2, m = {}, 0, j
                while m < n:
                    if t[m][:2] == ("op", "("):
                        p2 += 1
                    elif t[m][:2] == ("op", ")"):
                        p2 -= 1
                        if p2 == 0:
                            break
                    elif p2 == 1 and t[m][0] == "id" and t[m - 1][:2] in (("op", "("), ("op", ",")):
                        noms[t[m][1]] = declarer(t[m][1], "p", m, c2)
                    m += 1
                pile.append(("fonction", noms, c2))
                attente.append((len(pile), None, "{"))
                ctx = c2
                q = m + 1
                continue
        elif k == "op" and v in ("{", "(", "["):
            noms = {}
            if v == "{":
                reste = []
                for a in attente:
                    if a[0] == len(pile) and a[2] == "{":
                        if a[1] is not None:
                            noms[decl[a[1]][0]] = a[1]
                    else:
                        reste.append(a)
                attente = reste
            pile.append((v, noms, ctx))
        elif k == "op" and v in ("}", ")", "]"):
            if pile:
                pile.pop()
            if v == "}" and pile and pile[-1][0] == "fonction":
                pile.pop()
                ctx = pile[-1][2] if pile else 0
                if not pile:
                    q += 1
                    break
        elif k == "op" and v == ";":
            reste = []
            for a in attente:
                if a[0] == len(pile) and a[2] == ";":
                    pile[-1][1][decl[a[1]][0]] = a[1]
                else:
                    reste.append(a)
            attente = reste
        elif (k, v) == ("kw", "soit") and apres is not None and apres[0] == "id":
            nom = apres[1]
            if ici(nom, ctx) is not None:
                exclus.add(nom)
            attente.append((len(pile), declarer(nom, "s", q + 1, ctx), ";"))
            q += 2
            continue
        elif (k, v) == ("kw", "pour") and apres is not None and apres[0] == "id":
            m, les = q + 1, [q + 1]
            if t[m + 1][:2] == ("op", ",") and t[m + 2][0] == "id":
                les.append(m + 2)
            # a..b, ou un tableau
            sorte, p2, m = "e", 0, les[-1] + 1
            while m < n and not (p2 == 0 and t[m][:2] == ("op", "{")) and t[m][0] != "eof":
                if t[m][0] == "op" and t[m][1] in ("(", "[", "{"):
                    p2 += 1
                elif t[m][0] == "op" and t[m][1] in (")", "]", "}"):
                    p2 -= 1
                elif p2 == 0 and t[m][:2] == ("op", ".."):
                    sorte = "r"
                m += 1
            for z, m in enumerate(les):
                nom = t[m][1]
                if ici(nom, ctx) is not None:
                    exclus.add(nom)
                attente.append((len(pile), declarer(nom, "r" if len(les) == 2 and z == 0 else sorte, m, ctx), "{"))
            q = les[-1] + 1
            continue
        elif k == "id":
            if v == "vrai" and apres == ("op", "(") and q + 4 < n and t[q + 2][0] == "id" and t[q + 3][:2] == ("op", ")") \
                    and t[q + 4][:2] == ("op", "{") and t[q + 2][1] != "_" and ici(t[q + 2][1], ctx) is None:
                # selon f() { vrai(v) { … } } : v vit dans sa branche
                attente.append((len(pile), declarer(t[q + 2][1], "s", q + 2, ctx), "{"))
                q += 4
                continue
            if v in ("supposons", "retenir") and apres is not None and apres[0] == "id":
                exclus.add(apres[1])
                q += 2
                continue
            if avant == ("op", "(") and q >= 2 and t[q - 2][:2] == ("kw", "sinon"):
                exclus.add(v)                    # sinon (e) { … }
            champ = (avant == ("op", ".") or (pile and pile[-1][0] == "{" and apres == ("op", ":") and avant in (("op", "{"), ("op", ","))))
            if not champ:
                d = visible(v)
                if d is not None:
                    decl[d][3].append(q)
                elif any(x[0] == v for x in decl):
                    exclus.add(v)
        q += 1
    # les noms qui reviennent : chaque déclaration après la première est une autre variable
    vus = {}
    for nom, sorte, jeton, usages, c in decl:
        if sorte == "p" or nom in exclus:
            continue
        cle = (nom, c)
        if cle not in vus:
            vus[cle] = [1, nom if sorte == "r" else None]
            continue
        etat = vus[cle]
        if sorte == "r" and etat[1] is not None:
            neuf = etat[1]
        else:
            etat[0] += 1
            neuf = f"{nom}·{etat[0]}"
            if sorte == "r":
                etat[1] = neuf
        if neuf != nom:
            for z in [jeton] + usages:
                change[z] = neuf
    return q


def type_de_fonction(t, q):
    """« fonction ( » en q est-il un type (fonction(entier): entier) ? un type n'est pas suivi d'un corps « { » : après la
    parenthèse viennent « , ) = ; » ou « : TYPE » puis l'un d'eux"""
    m, p = q + 1, 0
    while m < len(t):
        if t[m][:2] == ("op", "("):
            p += 1
        elif t[m][:2] == ("op", ")"):
            p -= 1
            if p == 0:
                break
        elif t[m][0] == "eof":
            return True
        m += 1
    m += 1
    while m < len(t) and t[m][0] != "eof":
        if t[m][:2] == ("op", "{"):
            return False
        if t[m][:2] in (("op", ","), ("op", ")"), ("op", "="), ("op", ";")):
            return True
        if t[m][:2] == ("kw", "fonction"):
            return type_de_fonction(t, m)
        m += 1
    return True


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
    # 0.956 : le nom qu'un fichier donne à un module ne vaut que dans ce fichier. niveaux : les noms que chaque module se donne, dans l'ordre où
    # ils s'ouvrent (0 : le programme) ; un fichier importé sans nom est au niveau de celui qui l'importe
    niveaux, pile = [set()], [0]
    for i in range(len(t) - 1):
        if t[i][:2] == ("id", MODULE_DEBUT):
            niveaux[pile[-1]].add(t[i + 1][1])
            pile.append(len(niveaux))
            niveaux.append(set())
        elif t[i][:2] == ("id", MODULE_FIN) and len(pile) > 1:
            pile.pop()
    # 1. « geo.NOM » : un seul jeton
    i, vus, pile = 0, 1, [0]
    while i + 2 < len(t):
        if t[i][:2] == ("id", MODULE_DEBUT):
            pile.append(vus)
            vus += 1
            i += 3
            continue
        if t[i][:2] == ("id", MODULE_FIN) and len(pile) > 1:
            pile.pop()
        if (t[i][0] == "id" and t[i][1] in niveaux[pile[-1]] and t[i + 1][:2] == ("op", ".") and t[i + 2][0] == "id"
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
        noms, prof, valeurs = set(), 0, set()
        for q, (k, v, _) in enumerate(corps):
            # 0.958 : les valeurs de ses énumérations gardent leur nom, même quand une fonction du module le porte aussi
            if prof == 0 and v == "enumeration" and k == "id" and q + 2 < len(corps) and corps[q + 2][:2] == ("op", "{"):
                p, z = 1, q + 3
                while z < len(corps) and p:
                    if corps[z][0] == "op":
                        p += (corps[z][1] in ("{", "(", "[")) - (corps[z][1] in ("}", ")", "]"))
                    elif p == 1 and corps[z][0] == "id" and corps[z - 1][:2] in (("op", "{"), ("op", ",")):
                        valeurs.add(corps[z][1])
                    z += 1
            if k == "op" and v in ("{", "(", "["):
                prof += 1
            elif k == "op" and v in ("}", ")", "]"):
                prof -= 1
            elif (prof == 0 and q + 1 < len(corps) and corps[q + 1][0] == "id"
                  and ((k == "kw" and v in ("fonction", "constante"))
                       or (k == "id" and v in ("structure", "tableau", "reaction", "enumeration", "cube", "region", "type")))):
                noms.add(corps[q + 1][1])
        pile, nouveau, choix = [], [], -1
        for q, (k, v, l) in enumerate(corps):
            if k == "kw" and v == "selon":
                choix = len(pile)
            if k == "op" and v in ("{", "(", "["):
                dans_structure = v == "{" and q >= 2 and corps[q - 2][:2] == ("id", "structure") and not pile
                enumere = v == "{" and q >= 2 and corps[q - 2][:2] == ("id", "enumeration") and not pile
                pile.append((v, dans_structure, 1 if enumere else 2 if v == "{" and choix == len(pile) else 0))
                choix = -1 if v == "{" and choix == len(pile) - 1 else choix
            elif k == "op" and v in ("}", ")", "]") and pile:
                pile.pop()
            if k == "id" and v in noms:
                avant = corps[q - 1][:2] if q > 0 else None
                apres = corps[q + 1][:2] if q + 1 < len(corps) else None
                champ = (avant == ("op", ".")
                         or (pile and pile[-1][1] and avant != ("op", ":"))
                         or (pile and pile[-1][0] == "{" and apres == ("op", ":") and avant in (("op", "{"), ("op", ",")))
                         or (pile and pile[-1][2] == 1 and avant in (("op", "{"), ("op", ",")))
                         or (pile and pile[-1][2] == 2 and v in valeurs and avant != ("op", ":")
                             and apres in (("op", "{"), ("op", ","), ("op", ":"), ("op", "("), ("kw", "si"))))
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
CONSTANTES_TAB = 14680256     # 0.938 : @3[…] : les poignées des constantes tableaux (256 au plus)
RESERVES = [(3, 14400000, 14680512, "au prélude (ses mots de contrôle)"),
            (3, 1 << 30, 1 << 31, "au prélude (son tas : les cubes 64 à 127)"),
            (3, 15728640, 16777202, "au prélude (le journal des hypothèses)"),
            (3, 0x1000000, 0x1100000, "au compilateur (les copies des tableaux cumulés)")]


def reserve_de(etage, a, b):
    for e, x, y, qui in RESERVES:
        if e == etage and a < y and x < b:
            return (x, y, qui)
    return None


def lisible(nom):
    """0.936 : un nom d'un module « comme » tel qu'on l'écrit (ca__notes -> ca.notes), pour les messages"""
    return re.sub(r"(?<=[^_])__", ".", str(nom))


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
                raise VtxError(f"ligne {l} : cette région est déjà déclarée « {lisible(nom)} »")
            for d in decl:
                if d[1] == etage and a < d[3] and d[2] < b:
                    raise VtxError(f"ligne {l} : cette région recouvre la région « {lisible(d[0])} » « {lisible(nom)} »")
            r = reserve_de(etage, a, b)
            if r is not None:
                raise VtxError(f"ligne {l} : cette région recouvre ce qui appartient {r[2]} (@{etage}[{r[0]}..{r[1]}]) « {lisible(nom)} »")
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
                raise VtxError(f"ligne {l} : ce cube est déjà déclaré « {lisible(nom)} »")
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
                    raise VtxError(f"ligne {d[5]} : ce cube recouvre les fréquences d'un autre « {lisible(d[0])} »")
                pris[(d[2], f)] = d[0]
    for d in decl:
        if d[3] is None:
            haut = 255 if d[4] else 199
            bas = 200 if d[4] else 1
            f = haut - d[1] + 1
            while f >= bas and any((d[2], g) in pris for g in range(f, f + d[1])):
                f -= 1
            if f < bas:
                raise VtxError(f"ligne {d[5]} : plus de fréquence libre pour le cube « {lisible(d[0])} »")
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
        self.debuts = {}       # 0.944 : la place d'un jeton qui commence sa ligne -> sa colonne (de 1 en 1)


# priorité (du plus faible au plus fort) : comme en Rust, le bit à bit lie plus fort que les comparaisons
NIVEAUX = [["||"], ["&&"], ["==", "!=", "<", "<=", ">", ">=", ".<", ".<=", ".>", ".>="], ["|"], ["^"], ["&"],
           ["<<", ">>", "<<q", ">>q", ".>>"], ["+", "-"], ["*", "/", "%", "./", ".%"]]


# SPU-64 : l'entier et le flottant ont 64 bits (un mot, un point profond) ; entier_petuar et flottant_petuar (128 bits)
# occupent deux mots. 0.948 : 128 bits ou 64, jamais 32 (la décision du créateur). Tout est quaternaire : le flottant est
# un flottant quaternaire (état Belnap, exposant en base 4, mantisse en quits).
TYPES = {"entier": "e", "entier_64": "e", "long": "e", "flottant": "f", "flottant_64": "f",
         "logique": "q", "texte": "t",
         "entier_128": "w", "petuar": "w", "entier_petuar": "w", "flottant_petuar": "x", "flottant_128": "x",
         "point": "p", "point_de_matiere": "p"}
# types de deux mots (paire R1:R4, deuxième opérande R2:R5, le mot bas d'abord)
LARGES2 = ()          # Lugus : l'entier_128 et le flottant_petuar tiennent en un mot
QUATRE = ()
REGS_T = {"w": ("R1", "R4"), "x": ("R1", "R4")}
REGS_B = {"w": ("R2", "R5"), "x": ("R2", "R5")}
A_NAITRE = "°"              # 0.947 : un flottant dont la largeur n'est pas encore connue (largeur_souple, le temps d'un essai)
FLOTTANTS = ("f", A_NAITRE, "x")
ENTIERS = ("e", "l")        # 0.859n : l, l'entier_64 de Lugus (rangé sans signe dans 64 bits)
PLUS_DE_32 = {"entier_32": "entier, ou entier_64", "flottant_32": "flottant, ou flottant_64", "comme_flottant_32": "comme_flottant"}


def plus_de_32(mot):
    """0.948 : entier_32, flottant_32, 5S, 1.5S : ce qu'il faut écrire à la place"""
    m = PLUS_DE_32.get(mot) or mot[:-1] + (f", ou {mot[:-1]}D" if "." in mot or "e" in mot and mot[:2] != "0x" else "")
    return f"« {mot} » : vtx compte en 128 bits, ou en 64 ; les nombres de 32 bits n'existent plus ; écrivez {m}"


class _NomsTypes(dict):
    def __missing__(self, t):
        return f"référence à {t[2:]}" if isinstance(t, str) and t.startswith("r:") else str(t)


NOM_TYPE = _NomsTypes({"e": "entier", "l": "entier_64", "f": "flottant", "q": "logique",
                       "w": "entier_petuar", "x": "flottant_petuar", "p": "point"})
TAS_DEBUT, TAS_FIN, TAS_POINTEUR = 0x800000, 0xDFFFF0, 0xDFFFF8   # étage 3 : le tas (nouveau, nouveau_de)


def est_ref(t):
    return isinstance(t, str) and t.startswith("r:")


def type_dit(t):
    """0.940 : un type comme on l'écrit dans le programme"""
    if est_ref(t):
        return t[2:]
    return {"e": "entier", "l": "entier_64", "q": "logique", "w": "entier_128", "x": "flottant",
            "p": "point", "f": "flottant_64" if ENTIER_LARGE and not COMPAT_64 else "flottant"}.get(t, "?")


def pas_convertie(t, voulu):
    """0.940 : le message d'une valeur qui ne va pas là où elle est écrite : les deux types, et comment convertir"""
    m = f"une valeur de type {type_dit(t)} ne va pas là où l'on attend un {type_dit(voulu)}"
    return m if est_ref(t) or est_ref(voulu) or voulu == "p" else m + f" : {type_dit(voulu)}(…) la convertit"


# Logique à quatre valeurs (Belnap) : un quit = deux bits de preuve, v (bit 1 : preuve du vrai) et f (bit 0 : preuve du faux).
LOGIQUES = {"inconnu": 0, "faux": 1, "vrai": 2, "variable": 3}
NOM_LOGIQUE = {v: k for k, v in LOGIQUES.items()}
OPS_LOGIQUES = {"et4": 2, "ou4": 2, "non4": 1, "anti": 1, "fusion": 2, "consensus": 2}
BITS_V, BITS_F = 0xAAAAAAAAAAAAAAAA, 0x5555555555555555
RANGES = ("quits", "logique")      # tableaux rangés 32 par mot
CASES_FLOTTANTES = {"flottant": None, "flottant_64": "f"}       # 0.947 : tableau v[n] de flottant_64 @2[0];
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


TAB_CHANGENT = ("ajouter", "inserer", "retirer", "enlever", "vider", "trier", "trier_decroissant", "inverser")
ENUM_MOTS = (("id", "nom"), ("id", "de"), ("id", "du_nom"))     # 0.938 : Outil.nom(o), Outil.de(n), Outil.du_nom(t)


class EnumNombre(tuple):
    """0.937 : une valeur écrite d'énumération (Outil.gomme, Outil.inconnu) : le nœud ("nombre", v), qui sait de quelle
    énumération il vient (seule la vérification du type le lit ; pour le reste, un nombre comme un autre)"""


def enum_nombre(v, en):
    n = EnumNombre(("nombre", v))
    n.enum = en
    return n


def poignee_lue(e):
    """t[i] : (« lire », 3, (+, (« lire », 3, (+, t, 2)), i)) : rend t ; None sinon"""
    if (isinstance(e, tuple) and len(e) == 3 and e[0] == "lire" and e[1] == 3 and e[2][0] == "bin" and e[2][1] == "+"
            and e[2][2][0] == "lire" and len(e[2][2]) == 3 and e[2][2][1] == 3 and e[2][2][2][0] == "bin"
            and e[2][2][2][1] == "+" and e[2][2][2][3] == ("nombre", 2)):
        return e[2][2][2][2]
    return None


def enum_case(en):
    """0.942 : l'énumération d'une case d'un tableau : « Outil[] » -> « Outil » ; None si en n'est pas un tableau"""
    return en[:-2] if en is not None and en.endswith("[]") else None


def enum_tableau(e, de):
    """0.942 : l'énumération d'une expression faite d'un tableau (« Outil[] » : un tableau d'Outil) : un tableau écrit, une copie, une
    case, ce que rend retirer ; de : l'énumération d'une expression. None sinon"""
    p = poignee_lue(e)
    if p is not None:
        return enum_case(de(p))
    if e[0] != "appel":
        return None
    if e[1] == "__remplir":
        en = None
        while e[0] == "appel" and e[1] == "__remplir":
            v = e[2][2]
            x = de(v)
            if not (v[0] == "appel" and v[1] == "tableau"):         # (une case [] ne dit rien)
                if x is None or (en is not None and x != en):
                    return None
                en = x
            e = e[2][0]
        return en + "[]" if en is not None else None
    if e[1] == "copie" and e[2]:
        en = de(e[2][0])
        return en if enum_case(en) else None
    if e[1] in ("retirer", "enlever") and e[2]:
        return enum_case(de(e[2][0]))
    return None


class Fonction:
    def __init__(self, nom, params, corps, ligne, ptypes=None, rtype="e"):
        self.nom, self.params, self.corps, self.ligne = nom, params, corps, ligne
        self.ptypes = ptypes or ["e"] * len(params)
        self.rtype = rtype
        # 0.940 : ses variables écrites « entier[] » (combien de tableaux les uns dans les autres), et son résultat ; celles d'une
        # énumération : pour se montrer
        self.tabe, self.tabe_r, self.enum_v = {}, 0, {}
        self.libre = None                      # 0.943 : ce que le programme n'écrit pas : (chaque paramètre, le résultat) (deviner)
        self.prof = 0                          # 0.940 : une fonction sans nom : combien de fonctions autour d'elle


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
# réaction, ses entrées et ce qu'il a donné, dans le cube 1 de l'étage 3 (@3[#1100000..#1FFFFFF] : le cube 0 garde le tas
# et le journal des hypothèses, qui commence à #F00000 ; 0.940 : après les copies des tableaux cumulés, @3[#1000000..#10FFFFF],
# qui les effaçaient en silence : un souvenir de 1, 1, 1 passait pour vrai). Quand la réaction est rappelée avec
# les mêmes entrées pour lui, il ne réagit pas : il redonne son souvenir ; et ce qui en dépend voit les mêmes entrées.
SOUVENIRS = os.environ.get("VTX_SOUVENIRS", "1") != "0"     # VTX_SOUVENIRS=0 : sans (pour mesurer)
SOUVENIRS_DEBUT, SOUVENIRS_FIN = 0x1100000, 0x2000000
ENV_COURANT = 16777211       # 0.859n : @3[…] : la fermeture appelée (lue à l'entrée de sa fonction)
TYPES_BOITE = ("e", "l", "f", "x", "w", "p", "q", "t")   # 0.859n : __boite_lire_T, __boite_ecrire_T du prélude
TYPE_LITTERAL = {"fnombre": "f", "wnombre": "w", "xnombre": "x", "qnombre": "q",
                 "pnombre": "p", "etiq": "t"}   # 0.859n : le type d'une variable capturée déclarée sans type, d'après sa valeur écrite
ETAT_SU = 16777212           # 0.950 : @3[…] : l'état de l'expression que l'on demande (E sinon v, selon E { vrai(v) … }, E ? { … })
ETAT_RESULTAT = 16777210     # 0.859n : @3[…] : l'état du dernier résultat d'une fonction à état (« : entier? »)
ERREUR_MESSAGE = 16777209    # 0.859t : @3[…] : la voie B : le message de l'erreur qui remonte (0 : pas d'erreur)
RESULTATS_DEBUT = 0x3000000  # @3[…] : les résultats d'une réaction après le premier (-> q, r), lus par l'atome qui l'appelle
SOUVENIR_BITS = 4
SOUVENIR_PLACES = 1 << SOUVENIR_BITS     # la colonne des souvenirs d'un atome : seize places
TYPES_SOUVENIR = {"e", "l", "f", "x", "w", "p"}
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
    v64 = v & ((1 << 64) - 1) if t in ("e", "l", None) else v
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

    CONVERSIONS = {"flottant", "flottant_64", "flottant_petuar", "flottant_128", "entier", "entier_128",
                   "entier_petuar", "arrondi", "plancher", "plafond", "abs", "valeur_absolue"}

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
            return (d[0] == "nombre" and d[1] != 0 or d[0] == "fnombre" and d[1] not in (0, 1 << 63) or d[0] == "xnombre" and d[1] not in (0, 1 << 127))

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
                               ("ecrire", 3, ("bin", "&", v_(s_), ("nombre", 281474976710655)), v_(cc), l)])
                    if garde is not None and a.sorties:
                        ok[s_] = self._drapeau(st, s_, garde, l)
                    continue
                if a.genre == "chaque" and (a.quoi[0] is None or a.quoi[3] is None):
                    red, var, a_, b_, corps_ = a.quoi
                    s_ = a.sorties[0] if a.sorties else f"__chaque{l}"
                    v_ = lambda n: ("var", n, l)  # noqa: E731
                    # le genre du tableau neuf : écrit sur sa liaison (-> t: flottant[]), sinon des entiers
                    ctor = "tableau_flottants" if getattr(a, "types_declares", {}).get(s_) == "F" else "tableau"
                    td = getattr(a, "types_declares", {}).get(s_)      # 0.947 : -> t: flottant_64[]
                    td = td if est_anid(td) and td[2:] in FLOTTANTS else None
                    if red is None and b_ is not None:
                        # pour chaque i dans a..b : un tableau de b - a cases
                        sa, sn = f"{s_}__a", f"{s_}__n"
                        st.extend([("soit", sa, a_, l, None), ("soit", sn, ("nombre", 0), l, None),
                                   ("si", ("bin", ">", b_, v_(sa)), [("affecter", sn, ("bin", "-", b_, v_(sa)), l)], None, l),
                                   ("soit", s_, ("appel", ctor, [v_(sn)], l), l, td),
                                   ("pour", var, v_(sa), b_,
                                    [("ecrire", 3, Analyseur.element(v_(s_), ("bin", "-", v_(var), v_(sa)))[2], corps_, l)], l, 1)])
                    else:
                        tt, kk = f"{s_}__t", f"{s_}__k"
                        lire_x = ("soit", var, Analyseur.element(v_(tt), v_(kk)), l, None, "chaque")
                        if red is None:
                            # pour chaque x dans t : une case par case de t
                            corps_boucle = [lire_x, ("ecrire", 3, Analyseur.element(v_(s_), v_(kk))[2], corps_, l)]
                            debut = [("soit", tt, a_, l, None),
                                     ("soit", s_, ("appel", ctor, [("appel", "longueur", [v_(tt)], l)], l), l, td)]
                        else:
                            # somme (min, max) pour chaque x dans t : une liaison
                            init = depart_reduction(red, l)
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
                    init = depart_reduction(red, l)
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
                        elif t_ not in ("e", "l"):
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
                absent = {"q": ("qnombre", 1), "f": ("fnombre", 0), "x": ("xnombre", 0)}.get(t_)
                if absent is None:
                    raise VtxError(f"ligne {l} : la réaction rend « {r_} », qui peut porter faux (sa branche peut ne pas réagir) ; "
                                   f"un {NOM_TYPE[t_]} ne sait pas le dire : écrivez un sinon, ou rendez une logique (faux) ou un "
                                   f"flottant (inconnu)")
                st.append(("si", ("bin", "==", ("var", ok[r_], l), ("nombre", 0)), [("ecrire", 3, case, absent, l)], None, l))
            if r_ in err:
                variable = {"q": ("qnombre", 3), "f": ("fnombre", 3 << 62), "x": ("xnombre", 3 << 126)}.get(t_)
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
                variable = {"q": ("qnombre", 3), "f": ("fnombre", 3 << 62), "x": ("xnombre", 3 << 126)}.get(rtype)
                if variable is None:
                    st.append(rompre_si(err[resultat], l))
                else:
                    st.append(("si", ("bin", "!=", ("var", err[resultat], l), ("nombre", 0)), [("retour", variable, l)], None, l))
            if resultat in ok:
                # le résultat peut porter faux (sa branche n'a pas réagi) : la réaction le dit avec son type, une logique
                # rend faux, un flottant rend inconnu (la valeur n'est jamais arrivée, 2.8) ; un entier ne sait pas le dire
                absent = {"q": ("qnombre", 1), "f": ("fnombre", 0), "x": ("xnombre", 0)}.get(rtype)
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
            lecture = {"l": "entier_64", "f": "comme_flottant", "x": "comme_flottant_petuar", "p": "comme_point"}
            return ("appel", lecture[t], [case(place, k)], l) if t in lecture else case(place, k)

        def egal(t, x, y):
            if t in ("f", "x", "p"):      # les bits : -0 n'est pas +0, et NaN redonne son souvenir
                return ("bin", "==", ("appel", "bits", [x], l), ("appel", "bits", [y], l))
            return ("bin", "==", x, y)

        def empreinte(t, x):
            """64 bits de l'entrée, pour l'empreinte"""
            if t == "f":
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
        self.vals_f = set()               # 0.940 : les variables de la fonction en cours qui tiennent une fonction
        self.tabe_champs = {}             # 0.940 : (structure, champ) -> combien de « [] » après « entier » (pour se montrer)
        self.structs, self.tableaux = {}, {}
        self.enums = {}                   # 0.935 : énumération -> [(nom, valeur)] dans l'ordre écrit
        self.decl, self.decl_fin, self.decl_cours = {}, {}, set()      # 0.941 : les déclarations lues d'avance
        self.consts_enum = {}
        self.consts_ecrites = set()                                    # les constantes du programme (pas celles du langage)
        self.type_enum, self.type_tabe = None, 0
        self.lignes_champs = {}           # 0.936 : (structure, champ) -> sa ligne (un champ relatif ambigu est dit)
        self.tab_auto = set()                         # 0.913, 0.947 : les « tableau t[N]; » de principal (poser_tableaux)
        self.ctx, self.nhyp = [], 0
        self.exemples = []                # (expression, ligne, texte) : rejoués à chaque compilation
        # 0.859t : la voie B (echouer, essayer … sinon) : active si le programme les nomme ; f_nom : la fonction écrite
        self.mode_b, self.f_nom, self.nappels, self.ness, self.vars_essai = False, None, 0, 0, set()
        self.tracer = False         # 0.876 (0.939 ici) : « tracer; » : la voie B pour tout le programme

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
        mode, branches_e, depart = None, [], self.i
        ten = self.enum_de(e)                 # 0.937 : un selon sur une énumération connue : des cas par valeur
        if ten is not None:
            mode = "entier"
        if not hasattr(self, "declarees"):
            self.declarees = {}
        while not self.est_op("}"):
            k2, v2, l2 = self.suivant()
            if k2 == "id" and v2 == "autre":
                if autre is not None:
                    raise VtxError(f"ligne {l2} : « autre » apparaît deux fois")
                autre = self.bloc()
                continue
            if mode is None:
                mode = self.genre_selon(depart)
            if mode == "entier":
                self.i -= 1
                labs = self.etiquettes_entieres()
                garde = None
                if self.regard()[:2] == ("kw", "si"):
                    self.suivant()                 # 0.943 : 7 si x > 3 { … } : une condition de plus
                    garde = self.expr()
                branches_e.append((labs, self.bloc(), l2, garde))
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
        if mode == "entier":
            return self.selon_entier(e, branches_e, autre, l, ten)
        self.nselon = getattr(self, "nselon", 0) + 1
        tmp = f"__selon{self.nselon}"
        avant = []
        if liens:
            # 0.859n : selon f(x) { vrai(v) { … } inconnu { … } } : la valeur, puis l'état rangé par la fonction à état
            tmpv = tmp + "_v"
            avant = [("soit", tmpv, self.demandee(e, l), l, None)]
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

    def demandee(self, e, l):
        """0.950 : la valeur que l'on demande (E sinon v, selon E { vrai(v) … }, E ? { … }) ; Demande la réécrit, une fois tout lu"""
        self.demandees = True
        if self.enum_de(e) is not None:
            e = ("appel", "__su_e", [e], l)
        return ("appel", "__su", [e], l)

    def genre_selon(self, i):
        """0.936 : le genre d'un selon, lu sur toutes ses étiquettes (de i, juste après « { », à son « } ») : des cas
        par valeur dès qu'une étiquette n'est ni vrai, faux, inconnu, variable, ni autre (un nombre, une constante, une
        valeur d'énumération) ; sinon un logique ou la valeur sue (0.935 : la première étiquette seule en décidait)"""
        accolades = parentheses = 0
        while True:
            k, v, _ = self.t[min(i, len(self.t) - 1)]
            if k == "eof":
                return "logique"
            if k == "op" and v == "{":
                accolades += 1
            elif k == "op" and v == "}":
                if accolades == 0:
                    return "logique"
                accolades -= 1
            elif k == "op" and v == "(":
                parentheses += 1
            elif k == "op" and v == ")":
                parentheses -= 1
            elif accolades == 0 and parentheses == 0 and not (k == "op" and v == ",") \
                    and not (k == "id" and (v in LOGIQUES or v == "autre")):
                return "entier"
            i += 1

    def etiquettes_entieres(self):
        """0.935 : les étiquettes d'une branche d'un selon par valeur : 3, -1, N (une constante), Outil.gomme, ou gomme
        (un nom nu : une valeur de l'énumération du selon, trouvée après)"""
        labs = []
        while True:
            k, v, l = self.regard()
            if k == "id" and v == "_" and self.regard(1)[:2] in (("op", ","), ("op", "{"), ("kw", "si")):
                self.suivant()
                labs.append(("tout", l))        # 0.943 : _ si … { … } : n'importe quelle valeur
            elif k == "str":
                e = self.expr()
                if e[0] != "etiq":
                    raise VtxError(f"ligne {l} : une branche de « selon » est un texte écrit")
                labs.append(("texte", e, l))    # 0.943 : selon s { "oui" { … } }
            elif k == "id" and v == "inconnu":
                self.suivant()
                labs.append(("inc", l))         # 0.936 : la valeur jamais posée d'une énumération (0)
            elif k == "id" and v in LOGIQUES:
                raise VtxError(f"ligne {l} : un « selon » ne mêle pas des valeurs logiques et des nombres")
            elif k == "id" and v == "autre":
                raise VtxError(f"ligne {l} : « autre » est une branche à lui seul")
            elif k == "id" and v in self.enums and self.regard(1)[:2] == ("op", "."):
                self.suivant()
                labs.append(("enum", v, self.valeur_enum(v, l), l))
            elif k == "id" and v not in self.consts and self.regard(1)[:2] in (("op", ","), ("op", "{"), ("kw", "si")):
                self.suivant()
                labs.append(("nu", v, l))
            else:
                x = self.expr()
                if variables_de(x, []):
                    raise VtxError(f"ligne {l} : une branche de « selon » est une valeur écrite (un nombre, une "
                                   f"constante, une valeur d'énumération)")
                if self.est_op("..", "..="):
                    # 0.943 : 1..5, 1..=5 : un intervalle
                    un = self.suivant()[1] == "..="
                    y = self.expr()
                    if variables_de(y, []):
                        raise VtxError(f"ligne {l} : une branche de « selon » est une valeur écrite (un nombre, une "
                                       f"constante, une valeur d'énumération)")
                    a, b = self.ce(x, l), self.ce(y, l)
                    if a >= SIGNE:
                        a -= MASK + 1
                    if b >= SIGNE:
                        b -= MASK + 1
                    if a > b or a == b and not un:
                        raise VtxError(f"ligne {l} : cet intervalle est vide")
                    labs.append(("plage", a, b, "<=" if un else "<", l))
                else:
                    labs.append(("val", self.ce(x, l), l))
            if not self.est_op(","):
                break
            self.suivant()
        return labs

    def selon_entier(self, e, branches, autre, l, ten=None):
        """0.935 : selon x { 1, 2 { … } N { … } autre { … } } : la valeur calculée une fois, la première branche qui la
        nomme est jouée (une suite de si). Sur une énumération, sans « autre », chaque valeur doit avoir sa branche."""
        explicites, nus = [], []
        gardes = [b[3] for b in branches]
        branches = [b[:3] for b in branches]
        autres = [x for labs, _c, _l in branches for x in labs if x[0] in ("texte", "plage")]
        if autres and (ten is not None or any(x[0] in ("enum", "nu", "inc") for labs, _c, _l in branches for x in labs)
                       or any(x[0] == "texte" for x in autres) and any(x[0] in ("val", "plage") for labs, _c, _l in branches for x in labs)):
            raise VtxError(f"ligne {autres[0][-1]} : ce « selon » mêle des textes, des nombres ou une énumération")
        for labs, _c, _l in branches:
            for x in labs:
                if x[0] == "enum" and x[1] not in explicites:
                    explicites.append(x[1])
                if x[0] == "nu":
                    nus.append(x)
        en = None
        if enum_case(ten):
            raise VtxError(f"ligne {l} : un « selon » ne porte pas sur un tableau ({ten})")
        if ten is not None:
            # 0.937 : le selon porte sur une énumération connue : ses branches en sont des valeurs
            for labs, _c, _l in branches:
                for x in labs:
                    if x[0] == "enum" and x[1] != ten:
                        raise VtxError(f"ligne {x[3]} : ce « selon » porte sur un {ten} : {x[1]}.… n'en est pas une valeur")
                    if x[0] == "val":
                        raise VtxError(f"ligne {x[2]} : ce « selon » porte sur un {ten} : ses branches sont les valeurs de "
                                       f"l'énumération {ten} (ou inconnu)")
            explicites, nus = [ten], []
        if len(explicites) > 1:
            raise VtxError(f"ligne {l} : ce « selon » mêle deux énumérations ({explicites[0]} et {explicites[1]})")
        if explicites:
            en = explicites[0]
        elif nus:
            cands = [n for n in self.enums if all(any(x == u[1] for x, _ in self.enums[n]) for u in nus)]
            if not cands:
                for u in nus:
                    if not any(x == u[1] for n in self.enums for x, _ in self.enums[n]):
                        raise VtxError(f"ligne {u[2]} : « {u[1]} » n'est ni une constante ni une valeur d'énumération")
                raise VtxError(f"ligne {l} : ce « selon » mêle les valeurs de plusieurs énumérations")
            if len(cands) > 1:
                raise VtxError(f"ligne {nus[0][2]} : « {nus[0][1]} » est une valeur de {cands[0]} et de {cands[1]} : "
                               f"écris {cands[0]}.{nus[0][1]}")
            en = cands[0]
        vus, faites = set(), []
        for (labs, corps, lb), garde in zip(branches, gardes):
            vals = []
            for x in labs:
                if x[0] in ("texte", "plage", "tout"):
                    if x[0] == "texte" and garde is None:
                        if x[1] in vus:
                            raise VtxError(f"ligne {x[-1]} : cette valeur a déjà sa branche")
                        vus.add(x[1])
                    vals.append(x)
                    continue
                if x[0] == "nu":
                    d = dict(self.enums[en])
                    if x[1] not in d:
                        raise VtxError(f"ligne {x[2]} : « {x[1]} » n'est pas une valeur de {en}")
                    v = d[x[1]]
                elif x[0] == "inc":
                    if en is None:
                        raise VtxError(f"ligne {x[1]} : « inconnu » dans un « selon » par valeur se dit sur une "
                                       f"énumération (la valeur jamais posée)")
                    v = 0
                else:
                    v = x[2] if x[0] == "enum" else x[1]
                if v in vus:
                    raise VtxError(f"ligne {x[-1]} : cette valeur a déjà sa branche")
                if garde is None:
                    vus.add(v)
                vals.append(v)
            faites.append((vals, corps, lb, garde))
        if en is not None and autre is None:
            manque = ([] if 0 in vus else ["inconnu"]) + [x for x, y in self.enums[en] if y not in vus]
            if manque:
                raise VtxError(f"ligne {l} : ce « selon » sur {en} oublie {', '.join(manque)} : ajoute leurs branches, "
                               f"ou « autre »")
        self.nselon = getattr(self, "nselon", 0) + 1
        tmp = f"__selon{self.nselon}"
        chaine = autre
        for vals, corps, lb, garde in reversed(faites):
            cond = None
            for v in vals:
                x = ("var", tmp, lb)
                if isinstance(v, int):
                    t = ("bin", "==", x, ("nombre", v))
                elif v[0] == "texte":
                    t = ("bin", "==", x, v[1])
                elif v[0] == "tout":
                    t = ("nombre", 1)
                else:
                    signe = "." if v[1] < 0 else ""
                    t = ("bin", signe + v[3], x, ("nombre", v[2] & MASK))
                    if v[1] != 0:
                        t = ("bin", "&&", ("bin", signe + ">=", x, ("nombre", v[1] & MASK)), t)
                cond = t if cond is None else ("bin", "||", cond, t)
            if garde is not None:
                cond = ("bin", "&&", cond, garde)
            chaine = [("si", cond, corps, chaine, lb)]
        return [("soit", tmp, e, l, None)] + (chaine or [])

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
        params, ptypes, tabe = [], [], {}
        enums_autour = getattr(self, "enum_vars", {})
        enums_siennes = dict(enums_autour)       # 0.940 : ses variables d'une énumération sont à elle (celles d'autour s'y voient)
        libres = []
        while not self.est_op(")"):
            params.append(self.nom_variable())
            libres.append(not self.est_op(":"))
            ptypes.append(self.type_opt() or "e")
            if self.type_tabe:
                tabe[params[-1]] = self.type_tabe
            if self.type_enum is not None:
                enums_siennes[params[-1]] = self.type_enum
            else:
                enums_siennes.pop(params[-1], None)
            if self.est_op(","):
                self.suivant()
        self.attendre(")")
        libre_r = not self.est_op(":")
        rtype = self.type_opt(False) or "e"
        tabe_r, tabe_autour = self.type_tabe, getattr(self, "tabe_vars", {})
        self.tabe_vars, self.enum_vars = tabe, enums_siennes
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
            self.tabe_vars, self.enum_vars = tabe_autour, enums_autour
            self.pour_dessous = dessous_autour
            self.declarees, self.f_etat, self.dans_lambda = autour, etat_autour, dans_autour
            self.captures, self.masques, self.types_pour, self.prof_lambda = caps_autour, masques_autour, tpour_autour, prof - 1
            self.f_nom, self.vars_essai = nom_autour, vars_autour
            self.ctx.pop()
            self.pile_lambda.pop()
        # 0.940 : elle appelle une fonction que tient une variable d'autour : f(x), où f est un paramètre, un soit
        dehors = {x for x in autour if autour[x] != "pour"} | {x for niv in self.pile_lambda[-1:] for x in niv[0] if niv[0][x] != "pour"}
        corps = self.appels_de_valeurs(corps, {x for x in dehors if x not in siennes})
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
            corps = self.reboiter(corps, {x: (9 + j, t) for j, (x, t) in enumerate(pvars)}, "__f", prof - 1)
            for j, (x, t) in enumerate(pvars):
                if x in dessous:
                    prologue.append(("soit", x, ("appel", f"__boite_lire_{t}", [("bin", "+", ("var", "__f", l),
                                                                                 ("nombre", 9 + j))], l, f"{prof - 1}·{x}", "a"), l, None))
        if gvars:
            env_autour = "__b" if prof == 2 else f"__b{prof - 1}"
            gplace = {c[0]: (k, c[1]) for k, c in enumerate(grand[1])}
            base = ("appel", "__boite_lire_e", [("bin", "+", ("var", env, l), ("nombre", place[env_autour][0]))], l)
            corps = self.reboiter(corps, {x: gplace[x] for x, _ in gvars}, base, prof - 2)
        corps = self.reboiter(corps, {x: pl for x, pl in place.items() if x in noms and x not in siennes}, env, prof - 1)
        # sa propre boîte, si des fonctions sans nom écrites en elle prennent ses variables (comme une fonction)
        if siennes_caps:
            sauve = (self.captures, self.masques)
            self.captures, self.masques = siennes_caps, siennes_masques
            if self.masques:
                corps = self.effacables(corps)
            corps = self.boiter(corps, list(params) + [env] + list(dessous), l, garder=[env] + list(dessous), d=prof)
            self.captures, self.masques = sauve
        corps = prologue + corps
        f = Fonction(nom, params, self.abaisser(corps), l, ptypes, rtype)
        f.touche, f.tabe, f.tabe_r, f.enum_v, f.prof = None, tabe, tabe_r, enums_siennes, prof
        f.libre = None if self.en_prelude else (libres, libre_r)
        self.lambdas.append(f)
        boite = ("var", "__boite", l) if self.captures else ("nombre", 0)
        self.masques.append(masque)
        # 0.859v : une fonction sans nom qui rend autre chose qu'un entier donne son type à la variable qui la reçoit
        # (soit f = fonction(): flottant { … } : f() est un flottant)
        # 0.940 : ses paramètres aussi : f(3) convertit 3 pour un paramètre flottant (avant, il y passait comme un entier)
        sig = faire_sig(ptypes, rtype, None) if any(t != "e" for t in ptypes + [rtype]) else None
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
            if isinstance(n, EnumNombre):
                return n
            return tuple(poser(x) if isinstance(x, (list, tuple)) else x for x in n)
        return poser(corps)

    def appels_de_valeurs(self, n, dedans):
        """0.940 : f(a) où f est l'une de ces variables, et pas une fonction : l'appel de la fonction qu'elle tient (la règle de
        resoudre_valeurs ; ici, avant que la variable n'aille dans sa boîte)"""
        if isinstance(n, list):
            return [self.appels_de_valeurs(x, dedans) for x in n]
        if not isinstance(n, tuple) or not n or isinstance(n, EnumNombre):
            return n
        n = tuple(self.appels_de_valeurs(x, dedans) if isinstance(x, (list, tuple)) else x for x in n)
        if n[0] == "appel" and len(n) == 4 and n[1] in dedans and (n[1] in self.vals_f or not self.est_une_fonction(n[1])):
            return ("appelv", ("appel", "__resoudre", [("var", n[1], n[3])], n[3]), n[2], n[3])
        return n

    def est_une_fonction(self, nom):
        """une fonction porte-t-elle ce nom : du programme (n'importe où dans son texte), intégrée, du prélude"""
        global NOMS_PRELUDE
        if not hasattr(self, "noms_f"):
            self.noms_f = {self.t[q + 1][1] for q in range(len(self.t) - 2) if self.t[q][:2] == ("kw", "fonction")
                           and self.t[q + 1][0] == "id" and self.t[q + 2][:2] == ("op", "(")}
        if NOMS_PRELUDE is None:
            NOMS_PRELUDE = set(re.findall(r"^fonction (\w+)\(", PRELUDE, re.M))
        return nom in self.noms_f or nom in INTEGRES or nom in NOMS_PRELUDE

    def recoit_une_fonction(self, nom, e):
        """soit f = moitie; soit g = fonction() { … }; h = f; : ces variables tiennent une fonction"""
        if e is not None and (e[0] == "appel" and isinstance(e[1], str) and e[1].startswith("__fermer")
                              or e[0] == "var" and (e[1] in self.vals_f or self.est_une_fonction(e[1])
                                                    and e[1] not in getattr(self, "declarees", {}))):
            self.vals_f.add(nom)

    def reboiter(self, n, place, b, d):
        """0.859n : les variables capturées lues et écrites dans la boîte b (une place, son type). 0.940 : chaque accès garde le
        nom de sa variable (« d·x », d : la profondeur de la fonction qui l'a écrite) et comment elle est écrite (« a » : une
        affectation, « s » et son type : un soit) : typer_textes sait ce qu'elle tient, comme pour une variable ordinaire"""
        if isinstance(n, list):
            return [self.reboiter(x, place, b, d) for x in n]
        if not isinstance(n, tuple) or not n:
            return n
        if n[0] == "var" and len(n) == 3 and n[1] in place:
            k, t = place[n[1]]
            return ("appel", f"__boite_lire_{t}", [("bin", "+", ("var", b, n[2]) if isinstance(b, str) else b,
                                                     ("nombre", k))], n[2], f"{d}·{n[1]}", "a")
        if n[0] in ("affecter", "soit") and isinstance(n[1], str) and n[1] in place:
            k, t = place[n[1]]
            v = self.reboiter(n[2], place, b, d)
            ecrit = "a" if n[0] == "affecter" else "s" + (n[4] or "" if len(n) > 4 else "")
            return ("expr", ("appel", f"__boite_ecrire_{t}", [("bin", "+", ("var", b, n[3]) if isinstance(b, str) else b,
                                                               ("nombre", k)), v], n[3], f"{d}·{n[1]}", ecrit), n[3])
        if isinstance(n, EnumNombre):
            return n
        return tuple(self.reboiter(x, place, b, d) if isinstance(x, (list, tuple)) else x for x in n)

    def boiter(self, corps, params, l, garder=None, d=0):
        """0.859n : dans la fonction autour : la boîte d'ARN créée d'abord, les paramètres capturés rangés dedans, chaque
        variable capturée lue et écrite dans la boîte"""
        place = {c[0]: (k, c[1]) for k, c in enumerate(self.captures)}
        corps = self.appels_de_valeurs(corps, set(place))
        tete = [("soit", "__boite", ("appel", "__boite_neuve", [("nombre", len(self.captures))], l), l, None)]
        for x in params:
            if x in place:
                k, t = place[x]
                tete.append(("expr", ("appel", f"__boite_ecrire_{t}", [("bin", "+", ("var", "__boite", l), ("nombre", k)),
                                                               ("var", x, l)], l, f"{d}·{x}", "a"), l))
        return tete + self.reboiter(corps, {x: pl for x, pl in place.items() if x not in (garder or [])}, "__boite", d)

    def identifiant(self):
        k, v, l = self.suivant()
        if k != "id":
            raise VtxError(f"ligne {l} : un nom est attendu ; ce mot est déjà pris par le langage : « {v} »"
                           if isinstance(v, str) and v[:1].isalpha() else f"ligne {l} : un nom est attendu, pas « {v} »")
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
        self.type_enum = None
        self.type_tabe = 0
        if not self.est_op(":"):
            return None
        self.suivant()
        t = self.un_type(touche_ok)
        if self.type_enum is not None and t != TYPES["entier"]:
            self.type_enum = None
        return t

    def suite_tab(self, t):
        """0.938 : les « [] » qui suivent encore un type : flottant[][], texte[], Nom[][] : « A:X », un tableau de X"""
        while self.est_op("["):
            self.suivant()
            self.attendre("]")
            t = "A:" + t
        return t

    def un_type(self, touche_ok=True):
        """Un type écrit ; 0.6w bis : « fonction(T1, T2): R », le type d'une fonction passée en valeur (« g:T1,T2>R »)."""
        self.type_enum = None
        self.type_tabe = 0                     # 0.940 : entier[], entier[][] : combien de tableaux (dans les mots, un entier)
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
            self.type_enum = None
            self.type_tabe = 0
            return faire_sig(ps, r, k)
        if k == "id" and v in self.structs:
            if self.est_op("["):
                # 0.933 : Nom[] : un tableau dynamique de références à la structure Nom (redevient un entier :
                # typer_textes ; ses cases se lisent comme des Nom, et seul un Nom y entre)
                self.suivant()
                self.attendre("]")
                return self.suite_tab("R:" + v)
            return "r:" + v                    # référence à une structure : adresse d'un bloc (le tas)
        if k == "id" and v in ("dico", "dico_nombres") and self.est_op("["):
            # 0.943 : dico[texte], dico_nombres[P] : un dictionnaire, et ce qu'il range (dans les mots, un entier : typer_textes)
            self.suivant()
            t = self.un_type()
            t += "[]" * self.type_tabe
            self.type_enum, self.type_tabe = None, 0
            self.attendre("]")
            return ("D:" if v == "dico" else "N:") + t
        if k == "id" and v in ("relatif", "entier_relatif"):
            # 0.936 : le relatif (0.874 dans vtxc128 seul), et le tableau de relatifs : typer_relatifs les rend entiers
            if self.est_op("["):
                self.suivant()
                self.attendre("]")
                t = self.suite_tab("Z")
                self.type_tabe = t.count("A:") + 1
                return t
            return "z"
        if k == "id" and hasattr(self, "enums"):
            self.declaration_de(v)
        if k == "id" and v in getattr(self, "enums", {}):
            if self.est_op("["):
                # 0.942 : Outil[] : dans les mots, un tableau d'entiers ; ses cases sont des Outil (type_enum : « Outil[] »)
                n = self.suite_tab("e").count("A:")
                self.type_tabe, self.type_enum = n, v + "[]" * n
                return TYPES["entier"]
            self.type_enum = v                 # 0.937 : le type est vérifié (enum_recoit) ; dans les mots, un entier
            return TYPES["entier"]             # 0.935 : une énumération est un entier
        if k == "id" and v in PLUS_DE_32:
            raise VtxError(f"ligne {l} : " + plus_de_32(v))
        if k != "id" or v not in TYPES:
            raise VtxError(f"ligne {l} : type attendu (entier, flottant, entier_64, flottant_64, entier_petuar, "
                           f"flottant_petuar, logique, texte ou nom de structure)")
        if v == "flottant" and self.est_op("["):
            # flottant[] : un tableau dynamique de flottants
            self.suivant()
            self.attendre("]")
            return self.suite_tab("F")
        if v in ("flottant_64", "flottant_petuar", "flottant_128") and self.est_op("["):
            # 0.947 : flottant_64[] : un tableau de flottants de cette largeur (« A:f ») ; celui du flottant ordinaire s'écrit aussi flottant_petuar[] (flottant_64[] avec « dunon; »)
            k = TYPES[v]
            if k == "x" and flt() != "x":
                raise VtxError(f"ligne {l} : {v}[] : pas avec « dunon; » (un mot y compte 64 bits : flottant[])")
            self.suivant()
            self.attendre("]")
            return self.suite_tab(tab_flottant(k))
        if v == "logique" and self.est_op("["):
            # logique[] : un tableau dynamique de logiques (chaque case : le code 0 inconnu, 1 faux, 2 vrai, 3 variable)
            self.suivant()
            self.attendre("]")
            return self.suite_tab("L")
        if v == "texte" and self.est_op("["):
            return self.suite_tab("t")         # 0.938 : texte[] : « A:t »
        if v == "entier" and self.est_op("["):
            # 0.938 : entier[], entier[][] : la poignée est un entier, ses cases aussi
            self.type_tabe = self.suite_tab("e").count("A:")
            return "e"
        if v == "flottant" and not getattr(self, "compat", True) and ENTIER_LARGE:
            return "x"                         # Lugus : le flottant par défaut a 128 bits ; 0.939 : 64 avec « dunon; »
        if v in ("entier_64", "long") and ENTIER_LARGE and (not getattr(self, "compat", True)
                                                          or (getattr(self, "en_prelude", False) and not COMPAT_64)):
            # (le prélude aussi : ses boîtes d'entier_64, __boite_lire_l, comme vtxc128)
            return "l"                         # 0.859n : Lugus : l'entier_64 coupe à 64 bits (avec « dunon; » : l'entier)
        return TYPES[v]

    def cval(self, e, l):
        """Valeur d'une constante : entier, ou (type, bits) pour un flottant ou un 128 bits."""
        neg = e[0] == "bin" and e[1] == "-" and e[2] == ("nombre", 0)
        x = e[3] if neg else e
        if x[0] == "fnombre":
            return ("f", x[1] ^ (3 << 62) if neg else x[1])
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
        if g == "fnombre":
            return e[1]
        if g == "bin" and e[1] == "-" and e[2] == ("nombre", 0) and e[3][0] == "fnombre":
            return e[3][1] ^ (3 << 62)
        if g == "non":
            return (~self.ce(e[1], l)) & MASK
        if g == "bin":
            a, b, op = self.ce(e[2], l), self.ce(e[3], l), e[1]
            if op in ("/", "%") and b and not self.en_prelude and not en_hexa(l):
                # 0.949 : un entier compte son signe, dans une constante aussi : -7 / 2 vaut -3
                sa, sb = a - 2 * (a & SIGNE), b - 2 * (b & SIGNE)
                q = abs(sa) // abs(sb) * (-1 if (sa < 0) != (sb < 0) else 1)
                return (q if op == "/" else sa - q * sb) & MASK
            f = {"+": lambda: (a + b) & MASK, "-": lambda: (a - b) & MASK, "*": lambda: (a * b) & MASK,
                 "/": lambda: a // b if b else MASK, "%": lambda: a % b if b else a,
                 "<<": lambda: (a << (b & (MASK.bit_length() - 1))) & MASK, ">>": lambda: a >> (b & (MASK.bit_length() - 1)),
                 "&": lambda: a & b, "|": lambda: a | b, "^": lambda: a ^ b,
                 "<<q": lambda: (a << (2 * b)) & MASK, ">>q": lambda: a >> (2 * b)}
            if op in f:
                return f[op]()
        raise VtxError(f"ligne {l} : expression constante attendue")

    def tas_de(self, st):
        """0.939 : un module qui écrit son « nouveau » a son propre tas : ses structures s'y logent (geo__Point : dans
        geo__nouveau s'il existe, sinon dans le nouveau du programme ou du prélude)."""
        if not hasattr(self, "tas_modules"):
            self.tas_modules = {self.t[q + 1][1] for q in range(len(self.t) - 1) if self.t[q][:2] == ("kw", "fonction")
                                and self.t[q + 1][0] == "id" and self.t[q + 1][1].endswith("__nouveau")}
        k = max((i + 2 for i in range(1, len(st) - 2) if st[i:i + 2] == "__"), default=0)
        return st[:k] + "nouveau" if k and st[:k] + "nouveau" in self.tas_modules else "nouveau"

    def retirer_principaux(self):
        """0.939 : un programme est aussi un module : quand le programme a son « principal », celui d'un fichier importé est
        laissé de côté (ses jetons retirés) ; un programme sans le sien prend celui du fichier, comme avant."""
        t = self.t
        ici, prof = [], 0
        for q in range(len(t) - 2):
            if t[q][:2] == ("op", "{"):
                prof += 1
            elif t[q][:2] == ("op", "}"):
                prof -= 1
            elif prof == 0 and t[q][:2] in (("kw", "fonction"), ("id", "reaction")) and t[q + 1][:2] == ("id", "principal") \
                    and t[q + 2][:2] == ("op", "("):
                ici.append((q, lieu_mot(t[q][2]) >> 16))
        if not any(m == 0 for _, m in ici) or not any(m for _, m in ici):
            return
        for q, m in reversed(ici):
            if m:
                k, fin = 0, q
                while t[fin][0] != "eof":
                    if t[fin][:2] == ("op", "{"):
                        k += 1
                    elif t[fin][:2] == ("op", "}"):
                        k -= 1
                        if k == 0:
                            fin += 1
                            break
                    fin += 1
                del t[q:fin]
                if len(getattr(t, "bruts", [])) >= fin:
                    del t.bruts[q:fin]

    def programme(self):
        fonctions = []
        self.tabconsts, self.tabemploi = [], set()
        if not self.en_prelude:
            self.retirer_principaux()
            self.mode_b = any(j[0] == "id" and j[1] in ("echouer", "échouer", "essayer") for j in self.t)
            self.tracer = False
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
                elif prof == 0 and self.t[q][:2] == ("id", "tracer") and self.t[q + 1][:2] == ("op", ";"):
                    # 0.876 dans vtxc128, 0.939 ici : « tracer; » : la voie B pour tout le programme, et les erreurs de
                    # la machine (un indice hors du tableau, une référence nulle) y passent
                    self.mode_b = self.tracer = True
            self.lire_enums_d_avance()
            self.lire_les_declarations()
        while self.regard()[0] != "eof":
            k, v, l = self.regard()
            if self.i in self.decl_fin:
                self.i = self.decl_fin[self.i]           # 0.941 : une déclaration déjà lue
                continue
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
            if k == "id" and v in ("tracer", "taranis", "taranis_sans_prisme", "taranis_dire") \
                    and self.regard(1)[:2] == ("op", ";"):
                # 0.939 : « taranis; » (0.882) ne parle qu'au code machine : les mots sont ceux du même programme sans elle
                if fonctions:
                    raise VtxError(f"ligne {l} : « {v}; » se met au début du programme, avant les fonctions")
                self.suivant()
                self.fin()
                continue
            if k == "id" and v == "hex" and self.regard(1)[:2] == ("op", ";"):
                # 0.949 : « hex; » : les entiers de ce fichier sont des mots du cube (couleurs, adresses, empreintes) : sans signe
                ici = lieu_mot(l) >> 16
                if any(lieu_mot(f.ligne) >> 16 == ici for f in fonctions if not self.en_prelude):
                    raise VtxError(f"ligne {l} : « hex; » se met au début du fichier, avant ses fonctions")
                HEXAS.add(ici)
                self.suivant()
                self.fin()
                continue
            if k == "id" and v == "dunon" and self.regard(1)[:2] == ("op", ";"):
                # 0.833 : « dunon; » : tout le programme (prélude compris) compte en 64 bits, comme Taranis et le C++
                if lieu_mot(l) >> 16:
                    # 0.939 : le « dunon; » d'un fichier importé : la largeur est celle du programme
                    if ENTIER_LARGE:
                        raise VtxError(f"ligne {l} : ce module compte en 64 bits (« dunon; »), pas le programme : « dunon; » en "
                                       f"tête du programme, ou un module écrit pour les deux largeurs")
                elif fonctions:
                    raise VtxError(f"ligne {l} : « dunon; » se met au début du programme, avant les fonctions")
                self.suivant()
                self.fin()
                regler_largeur(False)
                continue
            if k == "id" and v == "enumeration" and self.regard(1)[0] == "id" and self.regard(2)[:2] == ("op", "{"):
                self.suivant()
                self.une_enumeration(l)
                continue
            if k == "id" and v == "structure":
                self.suivant()
                self.une_structure()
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
            self.enum_vars = {}
            self.tabe_vars, self.vals_f = {}, set()
            libres = []
            while not self.est_op(")"):
                params.append(self.nom_variable())
                libres.append(not self.est_op(":"))
                ptypes.append(self.type_opt() or "e")
                if self.type_tabe:
                    self.tabe_vars[params[-1]] = self.type_tabe
                if self.type_enum is not None:
                    self.enum_vars[params[-1]] = self.type_enum
                if self.est_op(","):
                    self.suivant()
            self.attendre(")")
            libre_r = not self.est_op(":")
            rtype = self.type_opt(False) or "e"
            self.enum_ret, tabe_r = self.type_enum, self.type_tabe
            # 0.859n : « : T? » : une fonction à état ; son résultat a un état (vrai : là ; inconnu : absent ; variable :
            # une contradiction, une erreur ; faux : refusé), rangé à part (ETAT_RESULTAT), lu par « selon … vrai(v) »
            self.f_etat, self.f_rtype = False, rtype
            if self.est_op("?"):
                self.noms_etat = getattr(self, "noms_etat", set()) | {nom}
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
            fonctions[-1].libre = None if self.en_prelude or nom.endswith("__adn") else (libres, libre_r)
            fonctions[-1].tabe, fonctions[-1].tabe_r, fonctions[-1].enum_v = self.tabe_vars, tabe_r, dict(self.enum_vars)
            # 0.859n : les fonctions sans nom écrites dans celle-ci, à sa suite (comme vtxc128)
            fonctions.extend(self.lambdas)
            self.lambdas = []
            # un tableau rangé (32 quits par mot) est traduit ici en lectures de mots ; vtxc le traduit à la génération :
            # une telle fonction n'est pas recopiée en ligne (voir ENLIGNE), pour que les deux compilateurs en décident
            # de même
            fonctions[-1].rangee = not el_parcourir(corps, lambda n: n[0] not in ("rangee_lire", "rangee_ecrire"))
        if not self.en_prelude:
            fonctions.extend(self.fins_enum())
            fonctions.extend(self.fins_const())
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
        if not self.en_prelude:
            Demande(fonctions, getattr(self, "noms_etat", set())).tout()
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
            self.si_alors = True                  # le « sinon » qui suit est celui du « si »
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

    def une_enumeration(self, l):
        """0.935 : « enumeration Outil { pinceau, gomme, pipette = 7 } » : des valeurs entières nommées (1, 2, puis la
        suivante ; « = » en donne une), écrites Outil.pinceau ; Outil sert aussi de type (un entier). Un « selon » sur
        une énumération nomme ses valeurs sans le préfixe, et le compilateur refuse un cas oublié (sans « autre »).
        0.936 : 0 est l'inconnu (une valeur jamais posée, comme nul et le logique inconnu) : les valeurs commencent à 1,
        aucune ne vaut 0, Outil.inconnu vaut 0."""
        nom = self.identifiant()
        if nom in self.enums or nom in self.structs or nom in self.consts:
            raise VtxError(f"ligne {l} : « {nom} » est déjà déclaré")
        self.attendre("{")
        vals, suiv = [], 1
        while not self.est_op("}"):
            k2, v2, l2 = self.suivant()
            if k2 != "id" or v2 in LOGIQUES or v2 == "autre" or v2 == "_":
                raise VtxError(f"ligne {l2} : un nom de valeur attendu dans l'énumération {nom}")
            if v2 in [x for x, _ in vals]:
                raise VtxError(f"ligne {l2} : « {v2} » est déjà une valeur de {nom}")
            val = suiv
            if self.est_op("="):
                self.suivant()
                val = self.ce(self.expr(), l2)
            if val == 0:
                raise VtxError(f"ligne {l2} : 0 est l'inconnu d'une énumération : aucune valeur de {nom} ne vaut 0")
            if val in [y for _, y in vals]:
                raise VtxError(f"ligne {l2} : deux valeurs de {nom} sont égales")
            vals.append((v2, val))
            suiv = (val + 1) & MASK
            if self.est_op(","):
                self.suivant()
        self.attendre("}")
        if self.est_op(";"):
            self.suivant()
        if not vals:
            raise VtxError(f"ligne {l} : l'énumération {nom} n'a aucune valeur")
        self.enums[nom] = vals

    def une_structure(self):
        l = self.regard()[2]
        nom = self.identifiant()
        self.attendre("{")
        champs = self.structs.setdefault(nom, [])     # connue dès maintenant : un champ peut désigner la structure elle-même
        types = self.types_champs.setdefault(nom, {})
        while not self.est_op("}"):
            lc = self.regard()[2]
            c = self.identifiant()
            if c in champs:
                raise VtxError(f"ligne {lc} : le champ « {c} » est écrit deux fois dans la structure {lisible(nom)}")
            champs.append(c)
            self.lignes_champs[(nom, c)] = lc
            if not self.est_op(":") and not self.en_prelude:
                self.champs_libres = getattr(self, "champs_libres", set()) | {(nom, c)}       # 0.943 : son type se devine
            types[c] = self.type_opt() or "e"
            self.enum_champ_pose(nom, c, self.type_enum, lc)
            if self.type_tabe:
                self.tabe_champs[(nom, c)] = self.type_tabe
            if self.est_op(";", ","):
                self.suivant()
        self.attendre("}")
        if self.est_op(";"):
            self.suivant()
        declarer_tableau_de(nom)

    def lire_les_declarations(self):
        """0.941 : l'ordre des déclarations ne compte pas. Les constantes, les structures, les énumérations et les tableaux
        du programme sont lus d'abord, où qu'ils soient écrits ; puis les fonctions. Une déclaration peut en nommer une
        autre, écrite plus loin : elle est lue à ce moment-là (declaration_de) ; une constante qui se définit par
        elle-même est refusée."""
        t, prof, places = self.t, 0, []
        for q in range(len(t) - 2):
            if t[q][0] == "op" and t[q][1] in ("{", "(", "["):
                prof += 1
            elif t[q][0] == "op" and t[q][1] in ("}", ")", "]"):
                prof -= 1
            elif prof == 0 and t[q][:2] == ("id", "dunon") and t[q + 1][:2] == ("op", ";") and not lieu_mot(t[q][2]) >> 16:
                regler_largeur(False)                    # la largeur du programme, avant ses constantes
            elif prof == 0 and t[q + 1][0] == "id" and (t[q][:2] == ("kw", "constante")
                                                        or (t[q][0] == "id" and t[q][1] in ("structure", "tableau", "enumeration"))):
                places.append(q)
                if t[q][1] == "structure":
                    nom = t[q + 1][1]
                    if nom in self.structs:
                        raise VtxError(f"ligne {t[q][2]} : la structure {lisible(nom)} est écrite deux fois")
                    self.structs[nom] = []
                elif t[q][1] != "tableau":
                    self.decl.setdefault(t[q + 1][1], q)
        for q in places:
            self.lire_declaration(q)
        self.decl = {}

    def lire_declaration(self, q):
        if q in self.decl_fin:
            return
        garde = self.i, self.type_enum, self.type_tabe
        k, v, l = self.t[q]
        nom = self.t[q + 1][1]
        if q in self.decl_cours:
            raise VtxError(f"ligne {l} : « {lisible(nom)} » se définit par elle-même")
        self.decl_cours.add(q)
        self.i = q + 1
        if v == "constante":
            self.une_constante(l)
        elif v == "structure":
            self.une_structure()
        elif v == "enumeration":
            self.une_enumeration(l)
        else:
            self.un_tableau(l)
        self.decl_cours.discard(q)
        self.decl_fin[q] = self.i
        self.i, self.type_enum, self.type_tabe = garde

    def declaration_de(self, nom):
        """une constante ou une énumération écrite plus loin, nommée par la déclaration que l'on lit : lue maintenant"""
        if nom in self.decl and nom not in self.consts and nom not in self.enums:
            self.lire_declaration(self.decl[nom])

    def lire_enums_d_avance(self):
        """0.937 : sur les jetons, avant de lire les fonctions : les énumérations, et pour chaque fonction, l'énumération
        de son résultat et de chacun de ses paramètres (une fonction peut être appelée avant d'être écrite)"""
        self.enum_noms, self.enum_fret, self.enum_fpar = set(), {}, {}
        t = self.t
        prof = 0
        for q in range(len(t) - 2):
            if t[q][:2] == ("op", "{"):
                prof += 1
            elif t[q][:2] == ("op", "}"):
                prof -= 1
            elif prof == 0 and t[q][:2] == ("id", "enumeration") and t[q + 1][0] == "id" and t[q + 2][:2] == ("op", "{"):
                self.enum_noms.add(t[q + 1][1])
        if not self.enum_noms:
            return
        prof = 0
        for q in range(len(t) - 2):
            if t[q][:2] == ("op", "{"):
                prof += 1
            elif t[q][:2] == ("op", "}"):
                prof -= 1
            elif prof == 0 and t[q][:2] == ("kw", "fonction") and t[q + 1][0] == "id" and t[q + 2][:2] == ("op", "("):
                nom, i, d, ps, cur, att, vu = t[q + 1][1], q + 3, 1, [], None, False, False
                while i < len(t) and t[i][0] != "eof":
                    k, v = t[i][0], t[i][1]
                    if k == "op" and v == "(":
                        d += 1
                    elif k == "op" and v == ")":
                        d -= 1
                        if d == 0:
                            break
                    elif d == 1 and k == "op" and v == ",":
                        ps.append(cur)
                        cur, att = None, False
                    elif d == 1 and k == "op" and v == ":":
                        att = True
                    elif d == 1 and att:
                        if k == "id" and v in self.enum_noms:
                            cur = v + self.crochets_apres(i + 1)
                        att = False
                    if d >= 1:
                        vu = True
                    i += 1
                if vu:
                    ps.append(cur)
                if any(ps):
                    self.enum_fpar[nom] = ps
                if i + 2 < len(t) and t[i + 1][:2] == ("op", ":") and t[i + 2][0] == "id" and t[i + 2][1] in self.enum_noms:
                    self.enum_fret[nom] = t[i + 2][1] + self.crochets_apres(i + 3)

    def crochets_apres(self, i):
        """les « [] » qui suivent, au jeton i"""
        r = ""
        while self.t[i][:2] == ("op", "[") and self.t[i + 1][:2] == ("op", "]"):
            r, i = r + "[]", i + 2
        return r

    def enum_de(self, e):
        """0.937 : l'énumération d'une expression : une valeur écrite (Outil.x), une variable ou un paramètre d'une
        énumération, l'appel d'une fonction qui en rend une, un champ d'une énumération ; None : un entier"""
        if isinstance(e, EnumNombre):
            return e.enum
        if not isinstance(e, tuple) or not e:
            return None
        if e[0] == "var":
            return getattr(self, "enum_vars", {}).get(e[1])
        if e[0] == "appel" and isinstance(e[1], str):
            if e[1].startswith("__de_") or e[1].startswith("__du_nom_"):
                return e[1][5:] if e[1].startswith("__de_") else e[1][9:]
            if e[1] in getattr(self, "enum_fret", {}):
                return self.enum_fret[e[1]]
        if e[0] == "champ_ref":
            return getattr(self, "enum_champs", {}).get(e[2])
        return enum_tableau(e, self.enum_de)

    def enum_champ_pose(self, st, c, en, lc):
        """0.937 : un champ d'une énumération : son nom ne dit qu'un type (comme le relatif : un champ « outil » Outil
        dans une structure et entier dans une autre est refusé, le type se perdrait sans le dire)"""
        if not hasattr(self, "enum_champs"):
            self.enum_champs, self.genre_champs = {}, {}
        if c in self.genre_champs:
            en0, st0 = self.genre_champs[c]
            if en0 != en and (en0 or en):
                dire = lambda x: f"de type {x}" if x else "d'un autre type"
                raise VtxError(f"ligne {lc} : le champ « {c} » est {dire(en)} dans {st} et {dire(en0)} dans {st0} : "
                               f"donne-leur deux noms")
            return
        self.genre_champs[c] = (en, st)
        if en:
            self.enum_champs[c] = en

    def enum_recoit(self, en, e, l, quoi):
        """0.937 : une place d'une énumération ne reçoit qu'une valeur de cette énumération (ou son inconnu)"""
        if en is None or e is None:
            return
        f = self.enum_de(e)
        if f == en:
            return
        if enum_case(en):
            # 0.942 : un tableau d'énumération : nul, un tableau vide ou neuf (tableau(n) : des inconnus)
            if (type(e) is tuple and e == ("nombre", 0)) or (e[0] == "appel" and e[1] == "tableau"):
                return
            if e[0] == "appel" and e[1] == "__remplir":
                while e[0] == "appel" and e[1] == "__remplir":
                    self.enum_recoit(enum_case(en), e[2][2], l, quoi if quoi.startswith("dans ") else f"dans {quoi}, une case")
                    e = e[2][0]
                return
            raise VtxError(f"ligne {l} : {quoi} attend un {en} (un tableau de {enum_case(en)}), pas " + (f"un {f}" if f else "un entier"))
        dit = (f"un {f}" if enum_case(f) else f"une valeur de {f}") if f else "un entier"
        raise VtxError(f"ligne {l} : {quoi} attend un {en} ({en}.… ou {en}.inconnu), pas {dit}")

    def enum_mot(self, en, l):
        """0.938 : Outil.nom(o) : le nom d'une valeur en texte ; Outil.de(n) : l'entier n en Outil (inconnu si aucune valeur
        ne vaut n) ; Outil.du_nom(t) : le texte en Outil. L'appel d'une fonction écrite à la fin du programme (fins_enum)"""
        self.suivant()
        mot = self.suivant()[1]
        self.attendre("(")
        a = self.expr()
        self.attendre(")")
        f = self.enum_de(a)
        if f is not None and (f != en or mot != "nom"):
            raise VtxError(f"ligne {l} : {en}.{mot}(…) attend " + {"nom": f"un {en}", "de": "un entier", "du_nom": "un texte"}[mot]
                           + f", pas une valeur de {f}")
        if not hasattr(self, "enum_mots"):
            self.enum_mots = []
        if (mot, en) not in self.enum_mots:
            self.enum_mots.append((mot, en))
        return ("appel", f"__{mot}_{en}", [a], l)

    def fins_enum(self):
        """0.938 : les fonctions des Outil.nom, Outil.de et Outil.du_nom employés, dans l'ordre de leur premier emploi"""
        return [fonction_enum(mot, en, self.enums[en], self.textes) for mot, en in getattr(self, "enum_mots", [])]

    def valeur_enum(self, nom, l):
        """0.935 : Outil.gomme (le nom de l'énumération vient d'être lu) : sa valeur"""
        self.attendre(".")
        k2, v2, l2 = self.suivant()
        if k2 == "id" and v2 == "inconnu":
            return 0                           # 0.936 : la valeur jamais posée
        for x, y in self.enums[nom]:
            if k2 == "id" and x == v2:
                return y
        raise VtxError(f"ligne {l2} : « {v2} » n'est pas une valeur de {nom}")

    def tab_fixe(self, e):
        """0.938 : une valeur écrite (nombre, texte, logique, calcul de constantes, structure, tableau, autre constante)"""
        g = e[0]
        if g in ("nombre", "fnombre", "wnombre", "xnombre", "pnombre", "etiq", "blit", "qnombre"):
            return True
        if g == "bin":
            return self.tab_fixe(e[2]) and self.tab_fixe(e[3])
        if g == "non":
            return self.tab_fixe(e[1])
        if g == "construire":
            return all(self.tab_fixe(v) for _c, v in e[2])
        return g == "appel" and (e[1] in ("tableau", "__remplir") or e[1].startswith("__tc_")) and all(map(self.tab_fixe, e[2]))

    def tab_cases(self, e):
        vals = []
        while e[0] == "appel" and e[1] == "__remplir":
            vals.append(e[2][2])
            e = e[2][0]
        return vals[::-1]

    def tab_genre(self, e):
        """le type d'une constante tableau sans type écrit : textes, flottants, logiques, structures, relatifs (un nombre
        négatif écrit), tableaux ; sinon des entiers"""
        vals = self.tab_cases(e)
        neg = False
        for v in vals:
            x = v[3] if v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) else v
            if v[0] == "etiq":
                return "A:t"
            if x[0] in ("fnombre", "xnombre"):
                return tab_flottant(largeur_commune(vals))      # 0.947 : [1.5D, 2] : flottant_64[]
            if v[0] in ("blit", "qnombre"):
                return "L"
            if v[0] == "construire":
                return "R:" + v[1]
            if v[0] == "appel" and v[1] == "__remplir":
                t = self.tab_genre(v)
                if t != "e":
                    return "A:" + t
            if v[0] == "appel" and v[1].startswith("__tc_"):
                t = self.tabconsts[self.consts[v[1][5:]][1]][1]
                if t != "e":
                    return "A:" + t
            neg |= x is not v
        return "Z" if neg else "e"

    def tab_prof(self, e):
        p = 1
        for v in self.tab_cases(e):
            if v[0] == "appel" and v[1] == "__remplir":
                p = max(p, 1 + self.tab_prof(v))
        return p

    def tab_racine(self, e):
        """la constante tableau dont e est une case, un champ… (elle ne change pas) ; None sinon"""
        while isinstance(e, tuple) and e:
            if e[0] == "appel" and isinstance(e[1], str) and e[1].startswith("__tc_"):
                return e[1][5:]
            if e[0] == "champ_ref":
                e = e[1]
            elif (e[0] == "lire" and len(e) == 3 and e[1] == 3 and e[2][0] == "bin" and e[2][1] == "+" and e[2][2][0] == "lire"
                    and e[2][2][1] == 3 and e[2][2][2][0] == "bin" and e[2][2][2][3] == ("nombre", 2)):
                e = e[2][2][2][2]
            else:
                return None
        return None

    def tab_refuse(self, nom, l):
        if nom is not None:
            raise VtxError(f"ligne {l} : « {lisible(nom)} » est une constante : elle ne change pas (copie({lisible(nom)}) en "
                           f"donne une qui change)")

    def fins_const(self):
        """0.938 : les fonctions des constantes tableaux employées : __tcn_NOM fabrique le tableau (une fois, au début de
        principal), __tc_NOM rend sa poignée ; __constantes les range et les fixe (ADN)"""
        fs, corps = [], []
        L = lambda k: ("lire", 3, ("nombre", CONSTANTES_TAB + k))
        for k, (nom, t, lit, l) in enumerate(self.tabconsts):
            if nom not in self.tabemploi:
                continue
            for n, c in (("__tcn_" + nom, lit), ("__tc_" + nom, L(k))):
                f = Fonction(n, [], self.abaisser([("retour", c, l)]), l, [], t)
                f.tabe_r = self.tab_prof(lit) if t in ("e", "Z") else 0      # 0.940 : pour se montrer
                f.touche, f.rangee = None, False
                fs.append(f)
            base = t
            while est_anid(base):
                base = base[2:]
            nb = len(self.structs[base[2:]]) if est_tabref(base) else 0
            if not corps:
                cond = ("bin", "==", L(k), ("nombre", 0))
                corps.append(("expr", ("appel", "proteger_zone", [("nombre", (3 << 62) | CONSTANTES_TAB), ("nombre", 256)], 0), 0))
            corps.append(("ecrire", 3, ("nombre", CONSTANTES_TAB + k), ("appel", "__tcn_" + nom, [], l), l))
            corps.append(("expr", ("appel", "__fixer_tableau", [L(k), ("nombre", self.tab_prof(lit)), ("nombre", nb)], l), l))
        if corps:
            f = Fonction("__constantes", [], [("si", cond, corps, None, 0)], 0, [], "e")
            f.touche, f.rangee = None, False
            fs.append(f)
        return fs

    def une_constante(self, l):
        nom = self.identifiant()
        t = self.type_opt()
        en_t = self.type_enum
        self.attendre("=")
        e = self.expr()
        self.fin()
        if e[0] == "appel" and e[1] in ("tableau", "__remplir"):
            # 0.938 : constante NOMS = ["a", "b"]; : un tableau fabriqué une fois, qui ne change pas
            if not self.tab_fixe(e):
                raise VtxError(f"ligne {l} : « {lisible(nom)} » : une constante tableau ne contient que des valeurs écrites")
            if t is not None and t != "e" and not est_tab(t) and t != "Z":
                raise VtxError(f"ligne {l} : « {lisible(nom)} » : le type d'une constante tableau est un tableau")
            if len(self.tabconsts) >= 256:
                raise VtxError(f"ligne {l} : plus de 256 constantes tableaux")
            if nom in self.consts_ecrites:
                raise VtxError(f"ligne {l} : la constante « {lisible(nom)} » est écrite deux fois")
            self.consts_ecrites.add(nom)
            en = self.enum_de(e) if en_t is None else en_t
            if en is not None:
                self.enum_recoit(en, e, l, f"« {lisible(nom)} »")
                self.enum_fret["__tc_" + nom] = en        # 0.942 : une constante tableau d'une énumération
            self.consts[nom] = ("tab", len(self.tabconsts))
            self.tabconsts.append((nom, t if t is not None else self.tab_genre(e), e, l))
            return
        if t is not None:
            raise VtxError(f"ligne {l} : « {lisible(nom)} » : seul le type d'une constante tableau s'écrit")
        val = self.cval(e, l)
        if nom in self.consts_ecrites and self.consts[nom] != val:      # (CPU, DISQUE… du langage se remplacent)
            raise VtxError(f"ligne {l} : la constante « {lisible(nom)} » est écrite deux fois, avec deux valeurs")
        self.consts_ecrites.add(nom)
        self.consts[nom] = val
        if isinstance(e, EnumNombre):
            self.consts_enum[nom] = e.enum     # 0.941 : constante DEPART = Outil.gomme : elle reste un Outil

    def un_tableau(self, l):
        nom = self.identifiant()
        self.attendre("[")
        taille = self.ce(self.expr(), l)
        self.attendre("]")
        struct = None
        k2, v2, l2 = self.regard()
        if k2 == "id" and v2 == "de":
            self.suivant()
            if self.regard()[0] == "id" and self.regard()[1] in RANGES + tuple(CASES_FLOTTANTES):
                struct = self.suivant()[1]       # 16 quits ou 16 logiques par mot ; 0.947 : des flottants, un par mot
            else:
                struct = self.identifiant()
            if struct not in self.structs and struct not in RANGES and struct not in CASES_FLOTTANTES:
                raise VtxError(f"ligne {l2} : " + (plus_de_32(struct) if struct in PLUS_DE_32 else f"structure « {struct} » inconnue"))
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

    CHAMPS_DE_POINT = {"r", "v", "b", "a", "etat", "reflet", "lumiere", "transparence", "profondeur", "rugosite"}

    def b_nul_garde(self, o, champ):
        """0.876 : le champ d'une structure lu par une variable (pas les voies d'un point)"""
        return isinstance(o, tuple) and bool(o) and o[0] == "var" and champ not in self.CHAMPS_DE_POINT

    def b_garder_nul(self, avant, o, champ, l):
        """0.876 : sous « tracer; », la variable est regardée avant (nulle : une erreur de la voie B)"""
        if not self.b_nul_garde(o, champ):
            return
        m = self.b_texte(f"« {o[1]} » est nul : son champ « {champ} » ne se lit pas")
        vide = self.b_texte("")
        avant.append(("si", ("bin", "==", ("var", o[1], l), ("nombre", 0)),
                      [("expr", ("appel", "__vb_echouer", [m, vide], l), l)] + self.b_action(l, True), None, l))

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
                if e[1] in self.b_fonctions or e[1] in getattr(self, "declarees", {}) or e[1] == "__borne_b":
                    self.nsortis += 1
                    tmp = f"__sorti{self.nsortis}"
                    avant.append(("soit", tmp, e, e[3], None))
                    avant.append(self.b_verifier(e[3]))
                    return ("var", tmp, e[3])
                return e
            if e[0] == "bin" and e[1] in ("&&", "||"):
                return ("bin", e[1], sortir(e[2]), e[3]) + e[4:]
            if e[0] == "champ_ref" and self.tracer:
                o = sortir(e[1])
                self.b_garder_nul(avant, o, e[2], e[3])
                return ("champ_ref", o) + e[2:]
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
        elif g == "ecrire" and self.tracer:
            # 0.876 : t[i] = v : l'indice regardé avant d'écrire (et les appels de la valeur)
            st = (g, sortir(st[1]), sortir(st[2]), sortir(st[3])) + st[4:]
        elif g == "ecrire_champ" and self.tracer:
            o = sortir(st[1])
            self.b_garder_nul(avant, o, st[2], st[4])
            st = (g, o, st[2], sortir(st[3])) + st[4:]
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
                en_t = self.type_enum
                if self.type_tabe and hasattr(self, "tabe_vars"):
                    self.tabe_vars[nom] = self.type_tabe
                self.attendre("=")
                e = self.expr()
                self.fin()
                # 0.937 : le type d'une énumération : annoncé (vérifié), ou pris du calcul (soit y = o;)
                ev = getattr(self, "enum_vars", None)
                if ev is not None:
                    if en_t is not None:
                        self.enum_recoit(en_t, e, l, f"« {nom} »")
                        ev[nom] = en_t
                    elif t is None and self.enum_de(e) is not None:
                        ev[nom] = self.enum_de(e)
                    else:
                        ev.pop(nom, None)
                ls_ = getattr(self, "lambda_sig", None)
                if t is None and ls_ is not None and ls_[0] is e and ls_[1] is not None:
                    t = ls_[1]
                self.recoit_une_fonction(nom, e)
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
                getattr(self, "enum_vars", {}).pop(nom, None)
                rang = None
                if self.est_op(","):
                    # 0.938 : pour i, x dans t { … } : i le rang, x la case
                    self.suivant()
                    rang, nom = nom, self.nom_variable()
                    if hasattr(self, "declarees"):
                        self.declarees[nom] = "pour"
                    if hasattr(self, "types_pour"):
                        self.types_pour[rang] = "e"
                    getattr(self, "enum_vars", {}).pop(nom, None)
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
                    if enum_case(self.enum_de(a)) and annot is None:
                        self.enum_vars[nom] = enum_case(self.enum_de(a))      # 0.942 : pour o dans outils : o est un Outil
                    self.ctx.append(("boucle",))
                    corps = self.bloc()
                    self.ctx.pop()
                    if annot not in (None, "t", "f", "x"):
                        raise VtxError(f"ligne {l} : la variable d'une boucle « pour … dans » est un entier, un flottant ou un texte")
                    el = self.element(("var", tt, l), ("var", kk, l))
                    if annot == "f" and (ENTIER_LARGE or COMPAT_64):
                        # (« dunon; » : la lecture d'un tableau de flottants est déjà enveloppée par typer_textes)
                        el = ("appel", "comme_flottant", [el], l)
                    elif annot == "x":
                        el = ("appel", "comme_flottant_petuar", [el], l)
                    x = ("soit", nom, el, l, annot, "chaque")
                    return [("soit", tt, a, l, None),
                            ("pour", kk, ("nombre", 0), ("appel", "longueur", [("var", tt, l)], l),
                             ([("soit", rang, ("var", kk, l), l, None, "chaque")] if rang else []) + [x] + corps, l, 1)]
                if rang is not None:
                    raise VtxError(f"ligne {l} : « pour {rang}, {nom} dans … » parcourt un tableau (le rang, la case)")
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
                        if struct in CASES_FLOTTANTES:
                            raise VtxError(f"ligne {l4} : un tableau de flottants ne peut pas être cumulé (l'ordre des additions compte)")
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
                if getattr(self, "f_nom", None) is not None and not any(c[0] == "lambda" for c in self.ctx):
                    self.enum_recoit(getattr(self, "enum_ret", None), e, l, f"le résultat de {self.f_nom}")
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
                    # (0.940 : un tableau, un texte, une structure : du type écrit dans l'en-tête, comme sans état)
                    t = self.f_rtype
                    t = t if t == "t" or t == "Z" or est_tab(t) or est_ref(t) or est_dico(t) else None
                    return [("soit", tmp, e, l, t), ("ecrire", 3, place, ("nombre", 2), l),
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
            if self.f_nom == "principal" and not self.en_prelude:
                self.tab_auto.add(nom)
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
            if self.tableaux[v][3] in CASES_FLOTTANTES:
                e = ("appel", "__en_bits:" + (CASES_FLOTTANTES[self.tableaux[v][3]] or flt()), [e], l)       # (typer_textes)
            return ("ecrire", et, adr, e, l, zone)
        if k == "id" and self.regard(1)[:2] == ("op", "="):
            self.suivant()
            self.suivant()
            e = self.expr()
            self.fin()
            if isinstance(self.consts.get(v), tuple) and self.consts[v][0] == "tab":
                self.tab_refuse(v, l)
            self.enum_recoit(getattr(self, "enum_vars", {}).get(v), e, l, f"« {v} »")
            return ("affecter", v, e, l)
        e = self.expr()
        if self.est_op("="):
            self.suivant()
            val = self.expr()
            self.fin()
            self.tab_refuse(self.tab_racine(e), l)
            if e[0] == "champ_ref" or (e[0] == "champ" and len(e) == 3):
                self.enum_recoit(getattr(self, "enum_champs", {}).get(e[2]), val, l, f"le champ « {e[2]} »")
                return ("ecrire_champ", e[1], e[2], val, l)
            if e[0] == "lire" and len(e) == 3:
                if poignee_lue(e) is not None:
                    self.enum_recoit(enum_case(self.enum_de(poignee_lue(e))), val, l, "une case")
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
        return taille * (len(self.structs[struct]) if struct and struct not in CASES_FLOTTANTES else 1)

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
            if isinstance(x, EnumNombre):
                return x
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
        if isinstance(x, EnumNombre):
            return x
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
        if struct is None or struct in CASES_FLOTTANTES:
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
        if niveau == 0 and not self.en_prelude:
            du_si, self.si_alors = getattr(self, "si_alors", False), False
            e = self.expr(1)
            while self.est_op(*NIVEAUX[0]):
                j = self.suivant()
                e = self.binaire(j[1], e, self.expr(1), j[2])
            if du_si:
                return e
            if self.regard()[:2] == ("kw", "sinon") and self.regard(1)[:2] not in (("op", "{"), ("kw", "si")):
                # 0.943 : ce que rend une fonction à état (« : T? ») ou trouver, ou bien l'autre valeur si elle ne rend rien ;
                # 0.950 : toute expression dont une opération peut manquer
                l = self.suivant()[2]
                self.nappels += 1
                e = ("appel", "__ou_sinon", [self.demandee(e, l), self.valeur_de_secours()], l)
            return e
        if niveau == len(NIVEAUX):
            return self.unaire()
        gauche = self.expr(niveau + 1)
        while self.est_op(*NIVEAUX[niveau]):
            j = self.suivant()
            gauche = self.binaire(j[1], gauche, self.expr(niveau + 1), j[2])
        return gauche

    def valeur_de_secours(self):
        """ce qui suit « sinon ». 0.957 : « t[i] sinon 0 == y » se lisait t[i] sinon (0 == y), sans un mot : des parenthèses sont demandées"""
        v = self.expr(3)
        if self.est_op(*NIVEAUX[0], *NIVEAUX[1], *NIVEAUX[2]):
            o = self.regard()
            o = (o[0], {"||": "ou", "&&": "et"}.get(o[1], o[1]), o[2])
            raise VtxError(f"ligne {o[2]} : « … sinon … {o[1]} … » se lit de deux façons : écrivez « (… sinon …) {o[1]} … », ou « … sinon (… {o[1]} …) »")
        if self.regard()[:2] == ("kw", "sinon") and self.regard(1)[:2] not in (("op", "{"), ("kw", "si")):
            l = self.suivant()[2]
            self.nappels += 1
            v = ("appel", "__ou_sinon", [self.demandee(v, l), self.valeur_de_secours()], l)
        return v

    def binaire(self, op, a, b, l):
        """Opérateurs signés (complément à deux) : ./ .% .>> .< .<= .> .>= restent dans l'arbre ; le générateur les
        traduit selon le type (DIVS, MODS, SAR ; comparaisons par bascule du bit de signe)."""
        return ("bin", signe_a(Division, op, None, l) if op in EL_DIVISIONS else op, a, b)

    def unaire(self):
        l0 = self.regard()[2]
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
        while self.est_op(".", "[") or self.est_op("(") and e[0] in ("champ_ref", "lire", "appel", "appelv") and not self.en_prelude:
            if self.est_op("("):
                # 0.940 : b.geste(2.0), t[i](x), choisir()(x) : l'appel d'une fonction que tient un champ, une case, un résultat
                lp = self.regard()[2]
                self.suivant()
                e = ("appelv", e, self.arguments(), lp)
                self.nappels += 1
                continue
            if self.est_op("["):
                # t[i] d'un tableau dynamique (tableau(n), [a, b, c]) : la case i de son bloc de données
                lb = self.regard()[2]
                self.suivant()
                i = ("nombre", 0) if self.est_op("..", "..=") else self.expr()
                if self.est_op("..", "..="):
                    # 0.943 : t[1..3], t[2..], t[..=4] : un morceau du tableau ou du texte (typer_textes dit lequel)
                    un = self.suivant()[1] == "..="
                    j = ("nombre", 0x7FFFFFFF) if self.est_op("]") else self.expr()
                    self.attendre("]")
                    self.nappels += 1
                    e = ("appel", "__tranche", [e, i, ("bin", "+", j, ("nombre", 1)) if un else j], lb)
                    continue
                self.attendre("]")
                # 0.69b : l'indice passe par __borne (hors du tableau : la machine s'arrête et dit la ligne), quand la
                # poignée se relit sans rien changer (une variable, ou la case d'un tableau : t[i][j]) ; pas dans le
                # prélude (son code est sûr, et le vérifier ralentirait tout)
                # 0.69c : « constante __SANS_BORNES = 1; » (l'épissage rapide, après l'épreuve) les retire toutes
                if not self.en_prelude and (LDT_STT or "__SANS_BORNES" not in self.consts) and (e[0] == "var" or (
                        e[0] == "appel" and isinstance(e[1], str) and e[1].startswith("__tc_")) or (
                        e[0] == "champ_ref" and isinstance(e[1], tuple) and e[1][0] == "var") or (e[0] == "lire" and len(e) == 3 and e[1] == 3
                                                              and e[2][0] == "bin" and e[2][1] == "+"
                                                              and e[2][2][0] == "lire")):
                    if self.tracer and self.b_actif():
                        # 0.876 : sous « tracer; », hors du tableau : une erreur de la voie B (le message dit le nom,
                        # l'indice et la longueur ; elle remonte et se rattrape)
                        i = ("appel", "__borne_b", [i, e, self.b_texte((e[1] if e[0] == "var" else "t") + "["),
                                                    self.b_texte("] est hors du tableau (sa longueur : "), self.b_texte(")")], lb)
                        self.nappels += 1
                    else:
                        i = ("appel", "__borne", [i, e, ("nombre", lieu_mot(lb))], lb)
                e = self.element(e, i)
                continue
            self.suivant()
            k, v, l = self.suivant()
            if k != "id":
                raise VtxError(f"ligne {l} : champ attendu après « . »")
            if v == "q" and self.est_op("("):          # (0.956 : sans parenthèse, le champ « q » d'une structure)
                self.attendre("(")
                i = self.expr()
                self.attendre(")")
                e = ("quit", e, i)
            elif v in ("r", "v", "b", "a"):
                e = ("champ", e, v)
            else:
                if self.tracer and self.b_nul_garde(e, v) and self.b_actif():
                    self.nappels += 1          # 0.876 : la référence sera regardée (b_sortir_appels)
                e = ("champ_ref", e, v, l0)    # champ d'une structure désignée par une référence
        return e

    @staticmethod
    def element(h, i):
        """La case i d'un tableau dynamique : la poignée h (étage 3) contient la longueur, la capacité et l'adresse
        des données ; les données sont dans l'étage 3."""
        d = ("lire", 3, ("bin", "+", h, ("nombre", 2)))
        return ("lire", 3, ("bin", "+", d, i))

    def arguments(self):
        """les arguments d'un appel, jusqu'à sa parenthèse ; 0.940 : une virgule entre deux (avant, « f(a b) » en passait deux, et
        « b.geste(2.0) » devenait « b.geste, 2.0 », sans rien dire)"""
        args = []
        while not self.est_op(")"):
            args.append(self.expr())
            if self.est_op(","):
                self.suivant()
            elif not self.est_op(")"):
                raise VtxError(f"ligne {self.regard()[2]} : « , » ou « ) » attendu après un argument")
        self.attendre(")")
        return args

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
        if k == "wlg":
            self.suivant()
            return ("wnombre", v)
        if k == "pqf":
            self.suivant()
            return ("xnombre", v)
        if k == "pqfq":                           # 0.947 : 1.5Q : sa largeur est écrite, il ne la change pas (nombre_libre)
            self.suivant()
            return ("xnombre", v, "Q")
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
            self.declaration_de(v)
            if v in self.enums and self.est_op(".") and self.t[self.i + 1][:2] in ENUM_MOTS \
                    and self.t[self.i + 2][:2] == ("op", "("):
                return self.enum_mot(v, l)
            if v in self.enums and self.est_op("."):
                return enum_nombre(self.valeur_enum(v, l), v)
            if v in self.tableaux and self.est_op("[") and self.tableaux[v][3] in RANGES:
                return self.lire_rangee(v, l)
            if v in self.tableaux and self.est_op("["):
                et, adr, zone = self.case_tableau(v, l)
                e = ("lire", et, adr, zone)
                if self.tableaux[v][3] in CASES_FLOTTANTES:
                    # 0.947 : tableau v[1000] de flottant_64 @2[0];
                    k = CASES_FLOTTANTES[self.tableaux[v][3]] or flt()
                    e = ("appel", "comme_flottant" if k == flt() else "comme_flottant_64", [e], l)
                return e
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
                    self.enum_recoit(getattr(self, "enum_champs", {}).get(champ), valeurs[-1][1], l3, f"le champ « {champ} »")
                    if self.est_op(","):
                        self.suivant()
                self.attendre("}")
                return ("construire", v, valeurs, ("appel", self.tas_de(v), [("nombre", len(self.structs[v]))], l), l)
            if v == "nouveau_de" and self.est_op("("):
                self.suivant()
                k2, nom, l2 = self.suivant()
                if k2 != "id" or nom not in self.structs:
                    raise VtxError(f"ligne {l2} : nom de structure attendu dans nouveau_de()")
                self.attendre(")")
                return ("nouveau_de", nom, ("appel", self.tas_de(nom), [("nombre", len(self.structs[nom]))], l), l)
            if self.est_op("("):
                self.suivant()
                args = self.arguments()
                self.nappels += 1
                if v in TAB_CHANGENT and args and v not in getattr(self, "b_fonctions", ()):
                    self.tab_refuse(self.tab_racine(args[0]), l)
                if v in ("ajouter", "inserer", "contient", "indice") and len(args) >= 2 and v not in getattr(self, "b_fonctions", ()):
                    self.enum_recoit(enum_case(self.enum_de(args[0])), args[-1], l, f"{v}(…)")
                ep = getattr(self, "enum_fpar", {}).get(v)
                if ep:
                    for i_, a_ in enumerate(args[:len(ep)]):
                        self.enum_recoit(ep[i_], a_, l, f"l'argument {i_ + 1} de {v}")
                return ("appel", v, args, l)
            if v in self.consts:
                c = self.consts[v]
                if isinstance(c, tuple) and c[0] == "tab":
                    self.tabemploi.add(v)
                    return ("appel", "__tc_" + v, [], l)
                if isinstance(c, tuple):
                    return {"f": "fnombre", "w": "wnombre", "x": "xnombre", "p": "pnombre"}[c[0]], c[1]
                if v in self.consts_enum:
                    return enum_nombre(c, self.consts_enum[v])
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


# 0.865 : le prélude est un fichier à lui, vtxc/prelude.vtx (lu aussi par forge/construire.vtx, sans Python)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vtxc", "prelude.vtx"), encoding="utf-8", newline="") as _f:
    PRELUDE = _f.read().replace("\r\n", "\n")
PRELUDE = PRELUDE[PRELUDE.index("// -----") :]
PRELUDE = PRELUDE[PRELUDE.index("\n") :]

INTEGRES = {"flottant_petuar": 1, "flottant_128": 1, "flottant_petuar_signe": 1, "__mot128": 1, "comme_flottant_petuar": 1, "vers_ieee128": 1, "de_ieee128": 1,
            "entier_128": 1, "entier_petuar": 1, "entier_128_signe": 1, "entier_petuar_signe": 1, "entier_128_de": 2,
            "entier_petuar_de": 2, "bas": 1, "haut": 1,
            "lire_car": 1, "ecrire_car": 2, "ouvrir_lecture": 1, "ouvrir_ecriture": 1, "fermer": 1, "fin_de": 1, "bruit": 0,
            "pile": 0, "__service": 2, "__rompre": 0, "sortie": 1, "entrée": 0, "min4": 2, "max4": 2, "addm4": 2, "cmp3": 1, "gdot": 2,
            "gemv": 5, "qegal": 2, "nb_bits": 1, "__large": 1, "mul_haut": 2, "mul_haut_signe": 2,
            "brin": 1, "marquer_adn": 2, "marquer_arn": 2, "liberer_brin": 2,
            "flottant": 1, "flottant_64": 1, "flottant_signe": 1, "entier": 1, "entier_64": 1,
            "arrondi": 1, "racine": 1, "comme_flottant": 1, "comme_flottant_64": 1, "bits": 1,
            "vers_ieee64": 1, "de_ieee64": 1,
            "point": 3, "point32": 3, "matiere": 8, "comme_point": 1, "melanger": 3, "antipoint": 1,
            **{n: 2 for n in CODONS_AVEC}}
RETOURS = {"flottant_petuar": "x", "flottant_128": "x", "flottant_petuar_signe": "x", "comme_flottant_petuar": "x", "vers_ieee128": "w", "de_ieee128": "x",
           "entier_128": "w", "entier_petuar": "w", "entier_128_signe": "w", "entier_petuar_signe": "w",
           "entier_128_de": "w", "entier_petuar_de": "w",
           "flottant": "f", "flottant_64": "f", "flottant_signe": "f", "comme_flottant": "f", "comme_flottant_64": "f", "de_ieee64": "f",
           "entier_64": "e",
           "point": "p", "point32": "p", "matiere": "p", "comme_point": "p", "melanger": "p", "antipoint": "p",
           **{n: "p" for n in CODONS_AVEC}}
SURCHARGES = ("abs", "min", "max")


def declarer_tableau_de(nom):
    """0.933 : les deux passages d'un tableau de structures Nom[] (des intégrés qui n'écrivent aucune instruction) :
    __lire_ref:Nom lit une case comme une référence à Nom ; __ranger_ref:Nom n'y laisse entrer qu'un Nom (ou nul)."""
    INTEGRES["__lire_ref:" + nom] = 1
    RETOURS["__lire_ref:" + nom] = "r:" + nom
    INTEGRES["__ranger_ref:" + nom] = 1
# 0.6z : le vocabulaire des nombres (le nom, le nombre d'arguments, le nom de base de ses variantes)
# 0.61 : un mot du prélude qui a des variantes __mot_x… en est un (vtxc/vocabulaire.py) ; ceux-ci ont leur propre règle
NON_GENERIQUES = {"afficher", "ecrire", "somme", "texte", "trier"}
GEN_ORDRE = ("x", "f", "w", "l")
SORTIE_DEUX_MOTS = False   # vrai pour comparer au SPU-64 : sortie(entier_128) en deux mots, le bas d'abord
# l'entier_128 à toute la largeur ; « / », « % » et « >> » sont signés, comme au SPU-64 (__qdiv, __qsar)
W_OPS = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIVS", "%": "MODS", "./": "DIVS", ".%": "MODS", "<<": "SHL", ">>": "SAR",
         ".>>": "SAR", "&": "AND", "|": "OR", "^": "XOR"}
# vers le flottant de 128 bits : depuis l'entier (0.948 : avec son signe, comme il s'affiche), l'entier_64 (sans signe), le
# flottant de 64 bits, l'entier_128 (signé, comme au SPU-64)
X_DEPUIS = {"x": None, "e": "ITOFS.L R1,R1,#1", "l": "ITOF.L R1,R1,#1", "f": "FCONV.L R1,R1,#1", "w": "ITOFS.L R1,R1,#0"}
PQ_DEPUIS = {"e": "__pq_de_e", "l": "__pq_de_e", "f": "__pq_de_f", "w": "__pq_de_w"}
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
          "GDOT", "FADD", "FSUB", "FMUL", "FDIV", "FEQ", "FLT", "FLE", "FCMP", "MULHU",
           "MULHS", "QEGAL", "LDX", "LDQ", "ET4", "OU4", "EXQ", "ETGX"}
RI_RR = {"SHL4", "SHR4", "MOV", "CMP3", "FSQRT", "ITOF", "ITOFS", "FTOI", "FROUND", "FNEG", "FETAT", "FVIEEE", "FDIEEE",
         "COMPTE", "ADDI", "SUBI", "ETG", "LD", "NON4", "ANTI", "BRIN"}
# Lugus : une opération écrite à sa largeur par le générateur (.L toute la largeur, .64) se lit comme l'opération
# de base (ADD.L comme ADD : même code d'opération) ; les règles qui nomment une opération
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
        self.regarder_diviseurs = False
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
            raise VtxError(RIEN_A_LANCER[0] or "ligne 1 : le programme est vide : il n'y a rien à lancer")
        if self.fonctions["principal"].params:
            raise VtxError("la fonction « principal » ne prend aucun paramètre")
        self.sortie, self.n = [], 0
        self.etiq_f, self.etiq_prises = {}, set()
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
        if getattr(f, "origine", "") != "prélude":
            # 0.950 : (ses types sont ceux de cet appel)
            avant, self.regarder_diviseurs = self.regarder_diviseurs, self.regarde_diviseurs(f)
            c = self.rendre_doux(c)
            self.regarder_diviseurs = avant
        self.pile_enligne.append(nom)
        if genre == "retour":
            self.expr(c, f.rtype)
        else:
            self.instr(c, False)
        self.pile_enligne.pop()
        return True

    def etq(self, nom):
        """0.939 : l'étiquette de la fonction nom. L'assembleur ne distingue pas les majuscules : « aa » et « AA » (et
        « x_fin », jadis l'étiquette de la fin de « x ») visaient la même place, et le témoin sautait à côté. Un nom déjà
        pris par une autre fonction porte un numéro après « · », qu'aucun nom de vtx ne peut contenir."""
        if nom not in self.etiq_f:
            base, k = nom.upper(), 1
            while base in self.etiq_prises:
                k += 1
                base = f"{nom.upper()}·{k}"
            self.etiq_prises.add(base)
            self.etiq_f[nom] = f"F_{nom}" if k == 1 else f"F_{nom}·{k}"
        return self.etiq_f[nom]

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
                    self.emettre(f"CALL {self.etq(f.nom)}")
        if self.blobs or self.textes:
            self.emettre(".depuis 64")         # 0.941 : les 64 premiers mots ne se lisent pas (une référence nulle y tombe)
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
        raise VtxError(f"ligne {ligne} : " + (plus_de_32(nom) if nom in PLUS_DE_32 else f"fonction « {nom} » inconnue"))

    # ---------------------------------------------------------------- types
    def joindre(self, a, b, ligne, op):
        """Le type commun de deux opérandes : un entier s'élargit en flottant ; les types de 128 bits accueillent ceux qui tiennent en eux sans perte."""
        if a == b:
            return a
        s = {a, b}
        if "x" in s:
            if s <= {"x", "e", "l", "f"}:
                return "x"
            raise VtxError(f"ligne {ligne} : « {op} » mélange un {NOM_TYPE[a]} et un {NOM_TYPE[b]} : convertissez avec "
                           f"flottant_petuar()")
        if "w" in s:
            if s <= {"w", "e", "l"}:
                return "w"
            raise VtxError(f"ligne {ligne} : « {op} » mélange un {NOM_TYPE[a]} et un {NOM_TYPE[b]} : convertissez avec "
                           f"entier_petuar()")
        if s == {"e", "l"}:
            return "l"                       # 0.859n : avec un entier_64, le calcul coupe à 64 bits
        if "f" in s and s <= {"f", "e", "l"}:
            return "f"
        raise VtxError(f"ligne {ligne} : « {op} » mélange un {NOM_TYPE[a]} et un {NOM_TYPE[b]}")

    def sans_doux(self, e):
        """0.949 : « n < 5 » compte le signe entre deux entiers ; avec un entier_64 (sans signe sur Lugus), un flottant, un entier_128,
        l'opérateur est le sien"""
        if e[0] == "bin":
            return ("bin", str(e[1]) if self.typ(e[2]) == "e" and self.typ(e[3]) == "e" else SIGNE_REL[e[1]]) + e[2:]
        return ("appel", str(e[1]) if all(self.typ(a) == "e" for a in e[2]) else SIGNES_MOTS[e[1]]) + e[2:]

    def regarde_diviseurs(self, f):
        """0.950 : les divisions de f s'arrêtent-elles sur un diviseur nul ? (pas avec « hex; », ni dans une réaction, qui a ses erreurs)"""
        return not en_hexa(f.ligne) and getattr(f, "molecule", None) is None and ("__diviseur" in self.reserve or "__diviseur" in self.fonctions)

    def rendre_doux(self, x, vus=None):
        """les types des variables sont connus : tout le corps ; un corps partagé (les segments d'une boucle, reconnus à leur
        identité : locales) le reste, et ce qui ne change pas est rendu tel quel"""
        vus = {} if vus is None else vus
        if isinstance(x, list):
            if id(x) not in vus:
                r = [self.rendre_doux(y, vus) for y in x]
                vus[id(x)] = (x, x if all(u is v for u, v in zip(r, x)) else r)
            return vus[id(x)][1]
        if not isinstance(x, tuple) or not x or isinstance(x, EnumNombre):
            return x
        r = tuple(self.rendre_doux(y, vus) if isinstance(y, (list, tuple)) else y for y in x)
        x = x if all(u is v for u, v in zip(r, x)) else r
        l = getattr(x[1], "l", 0) if len(x) > 1 else 0
        if x[0] in ("bin", "appel") and isinstance(x[1], SigneDoux):
            try:
                x = self.sans_doux(x)
            except VtxError:                     # dit à sa place, plus loin
                return x[:1] + ({**SIGNE_REL, **SIGNES_MOTS}[x[1]],) + x[2:]
        if x[0] == "bin" and x[1] in EL_DIVISIONS and self.regarder_diviseurs and not (x[3][0] == "nombre" and x[3][1]) \
                and not (x[3][0] == "appel" and x[3][1] == "__div_s"):
            # 0.950 : un diviseur nul arrête le programme et dit la ligne (avant : -1, ou le nombre lui-même, sans un mot)
            try:
                entiers = self.typ(x[2]) in ("e", "l") and self.typ(x[3]) in ("e", "l")
            except VtxError:
                return x
            if entiers:
                return x[:3] + (("appel", "__diviseur", [x[3], ("nombre", lieu_mot(l))], l),)
        return x

    def typ(self, e):
        g = e[0]
        if g in ("bin", "appel") and isinstance(e[1], SigneDoux):
            e = self.sans_doux(e)
        if g == "appel" and e[1] == "__diviseur":
            return self.typ(e[2][0])              # 0.950 : (un entier_64 le reste)
        if g == "non_log" and self.typ(e[1]) == "q":
            raise VtxError(f"ligne {ligne_de(e)} : « ! » ne s'applique pas à un logique : utilisez non4() ou anti()")
        if g == "appelv":
            tv = self.typ(e[1])
            return sig_parts(sig_norm(tv))[1] if est_sig(tv) else "e"
        if g in ("nombre", "etiq", "lire", "non_log", "blit", "fref"):
            return "e"
        if g == "fnombre":
            return "f"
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
                return "f" if nom == "racine" else "e"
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
                if any(t in ("f", "l", "w", "x") for t in ts):
                    t = ts[0]
                    for x in ts[1:]:
                        t = self.joindre(t, x, e[3], nom)
                    return t
            if nom in self.fonctions:
                return self.fonctions[nom].rtype
            if nom in self.reserve:
                return self.reserve[nom].rtype
            raise VtxError(f"ligne {e[3]} : " + (plus_de_32(nom) if nom in PLUS_DE_32 else f"fonction « {nom} » inconnue"))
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
        if voulu == "e" and t == "l":
            return                                   # l'entier_64 est déjà rangé sans signe
        if voulu == "l" and t == "e":
            self.emettre("ZEXT.64 R1,R1")            # 0.859n : un entier rangé dans un entier_64 : coupé à 64 bits
            return
        if voulu == "f" and t in ENTIERS:
            self.emettre("ITOFS R1,R1")              # 0.948 : un entier devient flottant tel qu'il s'affiche, avec son signe
        elif voulu == "w" and t in ENTIERS:
            return                                   # l'entier de 64 bits est déjà étendu par des zéros
        else:
            raise VtxError(f"ligne {ligne} : " + pas_convertie(t, voulu))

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
        if getattr(f, "origine", "") != "prélude":
            self.regarder_diviseurs = self.regarde_diviseurs(f)
            f.corps = self.rendre_doux(f.corps)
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
        self.etiquette(self.etq(f.nom))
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
        self.fin = f"{self.etq(f.nom)}·fin"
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
            raise VtxError(f"ligne {ligne_de(e)} : un logique a quatre valeurs et ne sert pas de condition : "
                           f"« si x est vrai … », ou « x ? {{ … }} »")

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
        elif t == "w":
            # vrai s'il n'est pas nul : les 64 bits hauts repliés sur les bas (la condition se teste sur 64 bits)
            self.emettre("LDIS R2,#64")
            self.emettre("SHR.L R2,R1,R2")
            self.emettre("OR R1,R1,R2")

    def comparer_entiers(self, op, a, b, faux, lab):
        """Compare deux entiers et saute à lab si la comparaison est vraie (ou fausse, avec faux).
        Les comparaisons signées (.< .<= .> .>=) basculent le bit de signe."""
        signe = op in SIGNEES_COMP
        o = op[1:] if signe else op
        t = self.joindre(self.typ(a), self.typ(b), ligne_de(a) or ligne_de(b), op)
        if self.optim and not signe and o in ("==", "!=", "<", ">=") and b[0] == "nombre" and b[1] < 1 << 31:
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
            self.charger("R8", 1 << 63 if t == "l" else SIGNE)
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
            self.saut_faux(("bin", ".<" if len(s) > 6 and isinstance(s[6], PasSigne) else "<", ("var", s[1], s[5]), s[3]), fin)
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
            elif self.optim and b[0] in ("nombre", "qnombre"):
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
        elif self.optim and b[0] == "fnombre" and t == "f":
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
        if est_sig(voulu) and e[0] == "appel" and isinstance(e[1], str) and e[1].startswith("__fermer"):
            # 0.940 : une fonction sans nom, de même
            fr = e
            while fr[0] == "appel":
                fr = fr[2][0]
            f = self.fonctions.get(fr[1]) or self.reserve.get(fr[1])
            sf = faire_sig(f.ptypes, f.rtype or "e")
            if sig_base(sig_norm(sf)) != sig_base(sig_norm(voulu)):
                raise VtxError(f"ligne {ligne_de(e)} : cette fonction sans nom ne convient pas à {nom_sig(voulu)} : elle est "
                               f"{nom_sig(sf)}")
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
        if voulu == "x" and t in ("e", "l", "f"):
            self.conversion("flottant_petuar", [e], ligne_de(e))      # élargi en flottant_petuar par le prélude
            return "x"
        if t in ENTIERS:
            self.expr_e(e)
        elif t == "f":
            self.expr_f(e)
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
        """Entier, ou entier_64 (les opérations qui débordent sont suivies de ZEXT.64)."""
        g = e[0]
        if g == "nombre":
            self.charger("R1", e[1])
        elif g == "var":
            off = self.variable(e[1], e[2])
            self.emettre(f"MOV R1,R{self.regs[e[1]]}" if e[1] in self.regs else f"LDF R1,#{off}")
        elif g == "etiq":
            self.emettre(f"LDI R1,{e[1]}")
        elif g == "fref":
            self.emettre(f"LDI R1,{self.etq(e[1])}")
        elif g == "appelv":
            self.appel_valeur(e)
        elif g == "non":
            t = self.expr(e[1])
            self.emettre("CMP3 R1,R1")
            if t == "l":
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
                if t == "f":
                    self.paire(e[2], e[3], t)
                    instr = {"==": "FEQ R1,R1,R2", "!=": "FEQ R1,R1,R2", "<": "FLT R1,R1,R2",
                             "<=": "FLE R1,R1,R2", ">": "FLT R1,R2,R1", ">=": "FLE R1,R2,R1"}[o]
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
                if t == "l" and op == "<<q":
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
            ra, rb = self.deux_ops(e[2], e[3])
            self.emettre(f"{BINAIRES[op] if op in BINAIRES else SIGNEES[op]} R1,{ra},{rb}")
            if t == "l" and op in ("+", "-", "*", "<<", "/"):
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

    def expr_f(self, e):
        """Flottant quaternaire de 64 bits."""
        g = e[0]
        if g == "fnombre":
            self.charger("R1", e[1])
        elif g == "var":
            off = self.variable(e[1], e[2])
            self.emettre(f"MOV R1,R{self.regs[e[1]]}" if e[1] in self.regs else f"LDF R1,#{off}")
        elif g == "bin":
            op = e[1]
            if op == "-" and e[2] in (("nombre", 0), ("fnombre", 0)):
                self.expr(e[3], "f")
                self.emettre("FNEG R1,R1")
                return
            self.paire(e[2], e[3], "f")
            self.emettre(f"{ {'+': 'FADD', '-': 'FSUB', '*': 'FMUL', '/': 'FDIV'}[op] } R1,R1,R2")
        elif g == "appel":
            self.appel(e)
        elif g in ("champ_ref", "champ", "appelv"):    # champ flottant d'une structure ; l'appel d'une fonction en valeur (0.940)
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
        suf = next((t for t in GEN_ORDRE if t in ts), None)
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
        if nom == "__diviseur":
            ok = self.nouvelle("Lok")
            self.expr(args[0])
            self.emettre("CMPI R1,#0")
            self.emettre(f"JNZ {ok}")
            self.expr(args[1])
            self.emettre("LDIS R2,#54")
            self.emettre("SYS R1,R2,R1")
            self.etiquette(ok)
            return
        if nom == "__ou_sinon" and paresseux(args[1]):
            # 0.950 : l'autre valeur ne se calcule que si la première manque
            autre, fin = self.nouvelle("Lautre"), self.nouvelle("Lfin")
            self.expr(args[0], "e")
            self.emettre("PUSH R1")
            self.saut_faux(ETAT_VRAI, autre)
            self.emettre("POP R1")
            self.emettre(f"JMP {fin}")
            self.etiquette(autre)
            self.emettre("ADDI R14,R14,#1")
            self.expr(args[1], "e")
            self.etiquette(fin)
            return
        if nom == "__boite_ecrire_e" and len(e) > 5:
            # 0.940 : le type d'une variable prise par une fonction sans nom se décide avant que le calcul qui la pose ne soit connu
            t = self.typ(args[1])
            if t not in ("e", "l") and not est_sig(t) and not est_ref(t):
                x = e[4].split("·")[1]
                raise VtxError(f"ligne {ligne} : une fonction sans nom prend « {x} » : écrivez son type (soit {x}: {type_dit(t)} = …)")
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
        if nom in SURCHARGES and self.typ(e) in ("f", "l"):
            self.surcharge(nom, args, self.typ(e), ligne)
            return
        if nom in ("afficher", "ecrire", "texte") and len(args) == 1:
            # afficher(x), ecrire(x), texte(x) : la version du prélude qui convient au type de x (flottant, logique,
            # 128 bits… ; les textes ont été reconnus avant, par typer_textes)
            pf = self.fonctions.get(nom) or self.reserve.get(nom)
            if pf is not None and getattr(pf, "origine", "") == "prélude":
                a0 = args[0]
                ta = "q" if a0[0] == "blit" else self.typ(a0)
                if ta in ("f", "q", "w", "x", "p"):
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
        self.emettre(f"CALL {self.etq(nom)}")
        if mots:
            self.emettre(f"ADDI R14,R14,#{mots}")

    def appel_valeur(self, e):
        """f(a, b) où f est une valeur (une fonction passée) : les arguments empilés comme pour un appel ordinaire (un
        mot chacun), la cible dans R1, puis CALL F___appeler."""
        args, ligne = e[2], e[3]
        tv = self.typ(e[1])
        cible = cible_de(e)
        if not est_sig(tv) and cible[0] != "var" and not (cible[0] == "appel" and cible[1].startswith("__boite_lire_")):
            raise VtxError(f"ligne {ligne} : le type de {nom_cible(cible)} n'est pas connu : rangez-la dans une variable qui le dit "
                           f"(soit f: fonction(…): … = …)")
        if est_sig(tv):
            # 0.6w bis : le type de la fonction est connu : le nombre d'arguments vérifié, chacun converti à son type
            ps, _r = sig_parts(sig_norm(tv))
            if len(args) != len(ps):
                nom_c = nom_cible(cible[2][0] if cible[0] == "appel" and str(cible[1]).startswith("__lire_sig:") else cible)
                if cible[0] == "appel" and str(cible[1]).startswith("__lire_sig:"):
                    nom_c = cible[2][0][4].split("·")[1]
                raise VtxError(f"ligne {ligne} : « {nom_c} » ({nom_sig(tv)}) attend {len(ps)} argument(s), pas "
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
            if self.typ(args[0]) not in ("w", "e", "l", "p"):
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
                # 0.833 : l'entier a 128 bits (#0) ; 64 avec « dunon; » (#1) ; 0.948 : signé, comme il s'affiche
                self.emettre(f"ITOFS.L R1,R1,#{0 if ENTIER_LARGE else 1}" if t == "e" else X_DEPUIS[t])
            return
        if nom == "comme_flottant_petuar":
            if t not in ("w", "e", "l", "x"):
                interdit()
            self.expr(x)
            return
        if nom == "__mot128":
            self.expr(x)                         # les 128 bits, vus comme un entier (rangés tels quels)
            return
        if nom.startswith("__lire_sig:"):
            # 0.940 : la place d'une fonction dans une boîte : du type de cette fonction
            self.expr(x)
            return
        if nom.startswith("__ranger_sig:"):
            self.expr(x, nom[13:])
            return
        if nom.startswith("__lire_ref:"):
            if t not in ENTIERS:
                interdit()
            self.expr(x)                         # 0.933 : la case d'un tableau de structures, lue comme un Nom
            return
        if nom.startswith("__ranger_ref:"):
            # 0.933 : seul un Nom (ou nul) entre dans un tableau de Nom
            if t != "r:" + nom[13:] and x != ("nombre", 0):
                raise VtxError(f"ligne {ligne} : un tableau de {nom[13:]} ne reçoit que des {nom[13:]}, pas "
                               f"{'un ' if not est_ref(t) else 'une '}{NOM_TYPE[t]}")
            self.expr(x, "r:" + nom[13:])
            return
        if nom == "flottant_petuar_signe":
            if t not in ENTIERS:
                interdit()
            self.expr(x)
            self.emettre(f"ITOFS.L R1,R1,#{0 if ENTIER_LARGE and t == 'e' else 1}")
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
            elif nom in ("entier_128", "entier_petuar"):
                self.emettre("FTOI.L R1,R1,#0")      # tronqué, saturé aux entiers signés de 128 bits
            elif nom == "entier":
                # tronqué, saturé aux entiers signés de l'entier (128 bits ; 64 avec « dunon; »)
                self.emettre(f"FTOI.L R1,R1,#{0 if ENTIER_LARGE else 1}")
            elif nom == "arrondi":
                self.emettre(f"FROUND.L R1,R1,#{0 if ENTIER_LARGE else 1}")    # au plus proche pair, saturé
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
            if t not in ("e", "l", "f"):
                interdit()
            self.expr(x)
            if t in ENTIERS:
                self.emettre("ITOFS R1,R1")
        elif nom == "flottant_signe":
            if t not in ENTIERS:
                interdit()
            self.expr(x)
            if t == "l":
                self.emettre("SEXT.64 R1,R1")
            self.emettre("ITOFS R1,R1")
        elif nom in ("entier", "entier_64"):
            if t == "w":
                self.expr(x)
                if not ENTIER_LARGE:
                    self.emettre("ZEXT.64 R1,R1")    # les 64 bits bas (0.833 : l'entier a 128 bits, rien à couper)
            else:
                self.expr(x)
                if t == "f":
                    self.emettre("FTOI R1,R1")
            # un logique donne son code : inconnu 0, faux 1, vrai 2, variable 3
            if nom == "entier_64" and ENTIER_LARGE and not COMPAT_64:
                self.emettre("ZEXT.64 R1,R1")            # 0.859n
        elif nom == "arrondi":
            if t != "f":
                interdit()
            self.expr(x)
            self.emettre("FROUND R1,R1")
        elif nom == "racine":
            self.expr(x, "f")
            self.emettre("FSQRT R1,R1")
        elif nom in ("comme_flottant", "bits"):
            if t in ("w", "q") or (nom != "bits" and t not in ENTIERS):
                interdit()
            self.expr(x)             # les bits tels quels
        elif nom in ("vers_ieee64", "de_ieee64"):
            if (nom == "vers_ieee64") != (t == "f") or (nom == "de_ieee64" and t not in ENTIERS):
                interdit()
            self.expr(x)
            self.emettre("FVIEEE R1,R1" if nom == "vers_ieee64" else "FDIEEE R1,R1")
        elif nom in ("entier_128", "entier_petuar"):
            if t == "f":
                self.expr(x)
                self.emettre("FTOI.64 R1,R1,#0")   # vers un entier signé de 128 bits
                return
            if t not in ("e", "l", "w", "p"):
                interdit()
            self.expr(x)
        elif nom in ("entier_128_signe", "entier_petuar_signe"):
            if t not in ENTIERS:
                interdit()
            self.expr(x)
            self.emettre("SEXT.64 R1,R1")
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
        """abs, min et max des flottants de 64 bits et des entier_64, en ligne."""
        if nom == "abs":
            if len(args) != 1:
                raise VtxError(f"ligne {ligne} : « abs » attend 1 argument")
            self.expr(args[0], t)
            fin = self.nouvelle("Lfin")
            if t == "l":
                self.charger("R2", 1 << 63)
                self.emettre("AND R3,R1,R2")
                self.emettre("CMP R3,R0")
                self.emettre(f"JZ {fin}")
                self.emettre("SUB R1,R0,R1")
                self.emettre("ZEXT.64 R1,R1")
            else:
                # l'état d'un nombre négatif est 1 (Belnap : faux) ; inconnu et variable restent eux-mêmes
                self.charger("R2", 62)
                self.emettre("SHR R3,R1,R2")
                self.emettre("LDIS R2,#3")
                self.emettre("AND R3,R3,R2")
                self.emettre("CMPI R3,#1")
                self.emettre(f"JNZ {fin}")
                self.emettre("FNEG R1,R1")
            self.etiquette(fin)
            return
        if len(args) != 2:
            raise VtxError(f"ligne {ligne} : « {nom} » attend 2 arguments")
        self.paire(args[0], args[1], t)
        prendre, fin = self.nouvelle("Lprendre"), self.nouvelle("Lfin")
        if t == "f":
            self.emettre("FLT R3,R2,R1" if nom == "min" else "FLT R3,R1,R2")
            self.emettre("CMP R3,R0")
            self.emettre(f"JNZ {prendre}")
        else:
            self.charger("R8", 1 << 63)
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


NOMS_SIG = {"e": "entier", "l": "entier_64", "f": "flottant_64", "q": "logique", "t": "texte",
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
    n = lambda x: sig_norm(x) if est_sig(x) else ("e" if x in ("t", "F", "L") or est_tabref(x) or est_anid(x) else x)
    return faire_sig([n(x) for x in ps], n(r), sig_promesse(t))


def nom_sig(t):
    ps, r = sig_parts(t)
    nm = lambda x: nom_sig(x) if est_sig(x) else (x[2:] if x.startswith("r:") else dire_type(x) if est_tabref(x) or est_anid(x)
                                                  else NOMS_SIG.get(x, x))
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
        if n[0] == "appelv":
            # 0.940 : celui d'un champ, d'une case, d'un résultat, ou d'une variable d'autour (appels_de_valeurs)
            vu[0] = 1
            cible = refaire(n[1], loc)
            if fermes and not (cible[0] == "appel" and cible[1] == "__resoudre"):
                cible = ("appel", "__resoudre", [cible], n[3])
            return ("appelv", cible, [refaire(a, loc) for a in n[2]], n[3])
        if isinstance(n, EnumNombre):
            return n
        return tuple(refaire(x, loc) for x in n)

    # 0.944 : ce qui passait sans rien dire : la case d'une fonction (« reste[0] », quand la variable s'appelle « rete »), et la
    # valeur d'une fonction qui ne rend rien
    def rend(n):
        if isinstance(n, tuple) and n:
            return n[0] == "retour" and len(n) > 1 and n[1] is not None or any(rend(x) for x in n[1:])
        return isinstance(n, list) and any(rend(x) for x in n)
    muettes = {f.nom for f in fs if not f.nom.startswith("__") and f.rtype == "e" and (f.libre is None or f.libre[1]) and not rend(f.corps)}

    def verifier(n, loc, libre):
        if isinstance(n, list):
            for x in n:
                verifier(x, loc, False)
        elif isinstance(n, tuple) and n and not isinstance(n, EnumNombre):
            t = n[2] if n[0] == "soit" and isinstance(n[1], str) and n[1].startswith("__it") else None      # pour x dans f
            if n[0] == "appel" and len(n) >= 4:
                t = n[2][1] if n[1] in ("__borne", "__borne_b") else n[2][0] if n[1] == "longueur" and n[2] else None
            if isinstance(t, tuple) and t[0] == "var" and t[1] not in loc and t[1] in noms:
                raise VtxError(f"ligne {t[2]} : une fonction n'a ni cases ni longueur : « {t[1]} »")
            if n[0] == "appel" and len(n) >= 4:
                if n[1] in muettes and n[1] not in loc and not libre:
                    raise VtxError(f"ligne {n[3]} : une valeur est attendue ici, et cette fonction ne rend rien : « {n[1]} »")
            for x in n[1:]:
                verifier(x, loc, n[0] in ("expr", "retour"))

    refs = set()
    for f in fs:
        loc = locales(f)
        if getattr(f, "origine", "") != "prélude":
            verifier(f.corps, loc, False)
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
    large, sinon l'entier le plus large ; None : la version de base (l'entier, le texte…)"""
    return next((t for t in GEN_ORDRE if t in f.ptypes), None)


def fonction_enum(mot, en, vals, textes):
    """la fonction d'un Outil.nom, Outil.de ou Outil.du_nom ; vals : les valeurs de l'énumération, dans l'ordre"""
    texte = lambda t: ("etiq", f"TEXTE{textes.setdefault(t, len(textes))}")
    corps = []
    for x, y in vals + ([("inconnu", 0)] if mot == "nom" else []):
        corps.append(("si", ("bin", "==", ("var", "v", 0), texte(x) if mot == "du_nom" else ("nombre", y)),
                      [("retour", texte(x) if mot == "nom" else ("nombre", y), 0)], None, 0))
    corps.append(("retour", texte("?") if mot == "nom" else ("nombre", 0), 0))
    f = Fonction(f"__{mot}_{en}", ["v"], corps, 0, ["t" if mot == "du_nom" else "e"], "t" if mot == "nom" else "e")
    f.touche, f.rangee = None, False
    return f


def ce_qui_se_montre(a):
    """0.940 : ce qu'il faut pour montrer une structure : ses champs et leurs types écrits, avant qu'ils ne deviennent des entiers"""
    return {"structs": a.structs, "types": {st: dict(cs) for st, cs in a.types_champs.items()}, "textes": a.textes, "enums": a.enums,
            "tabe_champs": a.tabe_champs, "enum_champs": getattr(a, "enum_champs", {}), "enum_fret": getattr(a, "enum_fret", {}),
            "champs_libres": set(getattr(a, "champs_libres", ())), "poses": getattr(a, "tab_auto", set())}


def fonction_montre(nom, d, a_montrer):
    """0.940 : une structure se montre comme elle s'écrit : Point { x: 1, y: 2.5, nom: "A" }. « __texte_st_NOM »(s, p) : le texte
    de la structure s (p : combien de structures elle montre encore les unes dans les autres ; plus aucune : « Point { … } ») ;
    « __texte_ts_NOM »(t, n, p) : celui d'un tableau (n : de n niveaux) de ces structures. Leurs morceaux sont rangés dans un
    tableau, puis collés en un seul texte (__coller, qui rend les autres au tas). Écrites comme typer_textes les laisse ; ce
    qu'elles emploient à leur tour s'ajoute à a_montrer. d : ce que l'analyseur sait (structures, types écrits, énumérations)."""
    texte = lambda t: ("etiq", f"TEXTE{d['textes'].setdefault(t, len(d['textes']))}")
    appel = lambda n, *a: ("appel", n, list(a), 0)
    var, nb = lambda n: ("var", n, 0), lambda v: ("nombre", v)
    case = lambda t, i: ("bin", "+", ("lire", 3, ("bin", "+", var(t), nb(2))), i)
    ranger = lambda k, v: ("ecrire", 3, case("l", k), v, 0)
    st = nom[11:]
    moins = ("bin", "-", var("p"), nb(1))

    def voir(n):
        if n not in a_montrer:
            a_montrer.append(n)
        return n

    if nom.startswith(("__texte_ts_", "__texte_te_")):
        ici = ("lire", 3, case("t", var("i")))
        rang = ("bin", "+", ("bin", "*", var("i"), nb(2)), nb(1))
        une = (appel(voir("__nom_" + st), ici) if nom.startswith("__texte_te_") else      # 0.942 : une case d'un tableau d'énumération
               appel(voir("__texte_st_" + st), ("appel", "__lire_ref:" + st, [ici], 0), var("p")))
        corps = [("si", ("bin", "==", var("t"), nb(0)), [("retour", texte("nul"), 0)], None, 0),
                 ("soit", "n", appel("longueur", var("t")), 0, None),
                 ("si", ("bin", "==", var("n"), nb(0)), [("retour", texte("[]"), 0)], None, 0),
                 ("soit", "l", appel("tableau", ("bin", "+", ("bin", "*", var("n"), nb(2)), nb(1))), 0, None),
                 ("pour", "i", nb(0), var("n"),
                  [ranger(("bin", "*", var("i"), nb(2)), texte(", ")),
                   ("si", ("bin", ">", var("q"), nb(1)), [ranger(rang, appel(nom, ici, ("bin", "-", var("q"), nb(1)), var("p")))],
                    [ranger(rang, une)], 0)], 0, 1),
                 ranger(nb(0), texte("[")), ranger(("bin", "*", var("n"), nb(2)), texte("]")),
                 ("retour", appel("__coller", var("l")), 0)]
        f = Fonction(nom, ["t", "q", "p"], corps, 0, ["e", "e", "e"], "e")
    else:
        dit = st.rsplit("__", 1)[-1]
        champs = d["structs"][st]
        corps = [("si", ("bin", "==", var("s"), nb(0)), [("retour", texte("nul"), 0)], None, 0),
                 ("si", ("bin", "==", var("p"), nb(0)), [("retour", texte(dit + " { … }"), 0)], None, 0),
                 ("soit", "l", appel("tableau", nb(2 * len(champs) + 1)), 0, None)]
        for k, c in enumerate(champs):
            v, t, en = ("champ_ref", var("s"), c, 0), d["types"][st][c], d["enum_champs"].get(c)
            n = 1
            while est_anid(t):
                t, n = t[2:], n + 1
            if enum_case(en):
                m = appel(voir("__texte_te_" + en.replace("[]", "")), v, nb(en.count("[]")), moins)
            elif en is not None:
                m = appel(voir("__nom_" + en), v)
            elif t == "t":
                m = appel("__texte_cite", v) if n == 1 else appel("__texte_tab_t", v, nb(n - 1))
            elif est_ref(t):
                m = appel(voir("__texte_st_" + t[2:]), v, moins)
            elif est_tabref(t):
                m = appel(voir("__texte_ts_" + t[2:]), v, nb(n), moins)
            elif t in ("F", "L"):
                # (vers_lugus ne passe pas sur elles : le flottant de Lugus a 128 bits, celui de « dunon; » 64)
                m = appel("__texte_tab_" + ("q" if t == "L" else "x" if ENTIER_LARGE and not COMPAT_64 else "f"), v, nb(n))
            elif n > 1 and t == "f":
                m = appel("__texte_tab_f", v, nb(n - 1))           # 0.947 : flottant_64[]
            elif t == "Z" or d["tabe_champs"].get((st, c)):
                m = appel("__texte_tab_e", v, nb(d["tabe_champs"].get((st, c)) or n))
            elif est_sig(t):
                m = texte("fonction")
            else:
                m = appel("texte", v)
            corps += [ranger(nb(2 * k), texte((f"{dit} {{ " if k == 0 else ", ") + c + ": ")), ranger(nb(2 * k + 1), m)]
        corps += [ranger(nb(2 * len(champs)), texte(" }" if champs else dit + " { }")), ("retour", appel("__coller", var("l")), 0)]
        f = Fonction(nom, ["s", "p"], corps, 0, ["r:" + st, "e"], "e")
    f.touche, f.rangee, f.origine = None, False, "prélude"
    return f


def surcharger(fs):
    """0.859n : une fonction pour plusieurs types : le programme peut écrire plusieurs fonctions du même nom, chacune
    pour un type de nombre (flottant, flottant_64, entier_128…) et le même nombre de paramètres. Celle de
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
        # 0.956 : un module que le programme (ou un module autour) a déjà importé sous ce nom est le même : on le partage
        au_dessus = chaine.split("\x01")
        if (chemin, ch_mod) in vus or (a and any((chemin, "\x01".join(au_dessus[:q]) + "\x01" + a) in vus for q in range(1, len(au_dessus)))):
            # (0.939 : la fin d'un module d'avant s'écrit sur cette ligne vide, comme vtxc128)
            # 0.956 : partagé : ce fichier-ci lui donne aussi ce nom (un module vide)
            lignes.append("".join(attente) + (f"{MODULE_DEBUT} {a}; {MODULE_FIN}; " if a else ""))
            attente.clear()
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
        carte.append((nom, src.count("\n") + 2))
        attente.clear()
    return lignes, carte


def texte_assemble(src, dossier):
    """0.939 : le texte assemblé : le programme avec ses modules, lisible à lui seul (l'ADN le garde : il ne dépend plus
    d'aucun fichier) ; None s'il n'importe rien. « __segment N NOM » annonce le fichier et la ligne de ce qui suit (sans
    nom : le programme) ; compilé, il redonne les mêmes mots et les mêmes messages. Le même texte que vtxc128."""
    if not IMPORT.search(src):
        return None
    nom = "\0"
    lignes, carte = resoudre_carte(src, dossier, nom)
    if all(f == nom for f, _ in carte):
        return None
    r, avant = [], None
    for l, (f, n) in zip(lignes, carte):
        if avant != (f, n - 1):
            r.append(f"__segment {n}" + ("" if f == nom else " " + f.replace(os.sep, "/")))
        avant = (f, n)
        r.append(l)
    return r


def lire_assemble(src, nom):
    """un texte assemblé -> ses lignes et leur carte (fichier, ligne), comme resoudre_carte"""
    lignes, carte, f, n = [], [], nom, 1
    for l in src.split("\n"):
        if l.startswith("__segment "):
            m = re.match(r"__segment (\d*)(?: (.*))?$", l)
            f, n = m.group(2) or nom, int(m.group(1) or 0)
            continue
        lignes.append(l)
        carte.append((f, n))
        n += 1
    return lignes, carte


ATTENTE_MODULE = []     # 0.859n : les fins de module à écrire au début de la ligne suivante


LIEUX = []              # 0.938 : pour chaque ligne du texte assemblé, son lieu dans les mots (lieu_mot)
MODULES_LIEUX = []      # les fichiers importés, dans l'ordre où le texte assemblé les rencontre (le module 1, 2…)


def poser_lieux(carte, nom):
    """0.938 : le lieu d'une ligne dans les mots (t[i] vérifié) : sa ligne dans SON fichier, et le numéro du module dans
    les bits 16 à 23 (0 : le programme), dans l'ordre où le texte assemblé rencontre les fichiers ; comme vtxc128"""
    LIEUX.clear()
    MODULES_LIEUX.clear()
    rang = {nom: 0}
    for f, l in carte:
        if f not in rang:
            rang[f] = len(rang)
            MODULES_LIEUX.append(f)
        LIEUX.append((min(rang[f], 255) << 16) | min(l, 65535))


def en_hexa(l):
    """0.949 : la ligne l est dans un fichier écrit avec « hex; » (ses entiers n'ont pas de signe)"""
    return lieu_mot(l) >> 16 in HEXAS


def depart_reduction(red, l):
    """d'où part une réduction : 0 pour la somme ; le plus grand entier pour min, le plus petit pour max (0.949 : avec le signe)"""
    if red == "somme":
        return 0
    if en_hexa(l):
        return MASK if red == "min" else 0
    return MASK >> 1 if red == "min" else SIGNE


def lieu_mot(l):
    return LIEUX[l - 1] if 1 <= l <= len(LIEUX) else l


def dire_lieu(message):
    """Le message d'une erreur de la machine (« ligne 5 du module 1 : … ») avec le nom du fichier (« ligne 5 de c.vtx »)"""
    def nomme(m):
        k = int(m.group(2))
        return f"{m.group(1)} de {MODULES_LIEUX[k - 1]}" if 1 <= k <= len(MODULES_LIEUX) else m.group(0)
    return re.sub(r"(ligne \d+) du module (\d+)", nomme, message)


def compiler(src, prelude=True, optim=True, dossier=None, partition=True, melange=None):
    return compiler_complet(src, prelude, optim, dossier, partition=partition, melange=melange)[0]


def compiler_complet(src, prelude=True, optim=True, dossier=None, nom="programme", partition=True, melange=None):
    """Compile ; rend l'assembleur, la carte des lignes (fichier, ligne) et les lignes du texte assemblé."""
    if src.startswith("__segment "):
        lignes, carte = lire_assemble(src, nom)          # 0.939 : un texte assemblé (celui d'un ADN)
        src = "\n".join(lignes)
    elif "importer" in src:
        lignes, carte = resoudre_carte(src, dossier, nom)
        src = "\n".join(lignes)
    else:
        lignes = src.split("\n")
        carte = [(nom, i) for i in range(1, len(lignes) + 1)]
    poser_lieux(carte, nom)
    try:
        asm = _compiler(src, prelude, optim, partition, melange)
    except VtxError as e:
        m = re.match(r"ligne (\d+)", str(e))
        if m and 1 <= int(m.group(1)) <= len(carte):
            f, l = carte[int(m.group(1)) - 1]
            if (f, l) != (nom, int(m.group(1))):
                # 0.938 : après un importer, une ligne du programme aussi est dite dans son fichier
                raise VtxError(str(e).replace(f"ligne {m.group(1)}", f"ligne {l}" if f == nom else f"{f}, ligne {l}",
                                              1)) from None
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
MOTS_D = ("somme", "trier", "maximum", "minimum", "produit", "cumul", "differences", "moyenne", "mediane", "trier_decroissant", "est_trie",
          "trier_par", "texte_dico", "ecrire_tab", "afficher_tab", "texte_tab")
RENOMS_128 = {"flottant": "flottant_petuar", "comme_flottant": "comme_flottant_petuar", "flottant_signe": "flottant_petuar_signe",
              "pi": "pi_128", "__somme_f": "__somme_x", "__trier_f": "__trier_x", "ecrire_flottant": "ecrire_flottant_petuar",
              **{f"__{n}_f": f"__{n}_x" for n in ("maximum", "minimum", "produit", "cumul", "differences", "moyenne", "mediane",
                                                  "trier_decroissant", "est_trie", "trier_par")},
              "__texte_dico_f": "__texte_dico_x", "__ecrire_tab_f": "__ecrire_tab_x", "__afficher_tab_f": "__afficher_tab_x", "__texte_tab_f": "__texte_tab_x",
              # 0.947 : _d : les cases ont 64 bits pour de bon (flottant_64[] ; celles d'un flottant[] en ont 128)
              "comme_flottant_64": "comme_flottant", **{f"__{n}_d": f"__{n}_f" for n in MOTS_D}}
MATHS_128 = {"sinus", "cosinus", "tangente", "exponentielle", "exp2", "logarithme", "puissance", "arctangente",
             "arctangente2", "arcsinus", "arccosinus", "plancher", "plafond"}
MATHS_D_UN_ENTIER = MATHS_128 | {"racine"}


def vers_lugus(fs):
    """Les appels du programme qui nomment le flottant de 64 bits du SPU-64 (flottant(), comme_flottant(), pi()…)
    nomment celui de 128 bits ; une fonction du programme qui porte l'un de ces noms garde le sien. Avec « dunon; », seule la lecture
    d'un flottant_64[] change de nom (0.947)."""
    renoms = RENOMS_128 if ENTIER_LARGE else {"comme_flottant_64": "comme_flottant"}
    siens = {f.nom for f in fs if getattr(f, "origine", "") != "prélude"}

    def rw(x):
        if isinstance(x, list):
            return [rw(y) for y in x]
        if not isinstance(x, tuple) or not x:
            return x
        if isinstance(x, EnumNombre):
            return x
        x = tuple(rw(y) if isinstance(y, (list, tuple)) else y for y in x)
        if x[0] == "appel" and isinstance(x[1], str) and x[1] in renoms and x[1] not in siens:
            return ("appel", renoms[x[1]]) + x[2:]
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


def zeros_puis_textes(f, liste, env, est_texte):
    """0.942 : « soit s = 0; » (ou nul) puis « s = "abc"; » : s est un texte, qui n'est pas encore posé (nul) ; avant, il se montrait et
    se comparait comme un nombre (son adresse). Seulement si tout ce qu'il reçoit est 0 ou un texte, et sans type écrit ; rend les
    noms trouvés"""
    en_boite = {st[1] for st in liste if len(st) == 8}
    ecrits = {st[1] for st in liste if len(st) > 4 and st[4]}
    recus = {}
    for st in liste:
        recus.setdefault(st[1], []).append(st[2])

    def affs(x):
        if isinstance(x, list):
            for y in x:
                affs(y)
        elif isinstance(x, tuple) and x:
            if x[0] == "affecter" and x[1] in recus:
                recus[x[1]].append(x[2])
            for y in x[1:]:
                if isinstance(y, (list, tuple)):
                    affs(y)
    affs(f.corps)
    zero = lambda e: e[:2] == ("nombre", 0) and not isinstance(e, EnumNombre)  # noqa: E731
    r = set()
    for v, es in recus.items():
        if v in en_boite or v in ecrits or v in f.params or env.get(v):
            continue
        t = [e for e in es if not zero(e)]
        if t and len(t) < len(es) and all(isinstance(e, tuple) and est_texte(e, env) for e in t):
            r.add(v)
    return r


def nombres_surs(f, liste, env):
    """0.69b : ce qui est un nombre à coup sûr : un nombre écrit, un calcul, une variable qui n'en reçoit pas d'autre ; rend la
    question (sur(e))"""
    params = set(f.params)
    defs = {}
    en_boite = {st[1] for st in liste if len(st) == 8}      # 0.940 : une fonction sans nom peut l'écrire : on ne sait pas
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
    ent = {v for v in defs if v not in params and v not in en_boite and not env.get(v) and any(st[1] == v for st in liste)}

    def sur(e):
        if not isinstance(e, tuple) or not e:
            return False
        if e[0] == "nombre":
            return True
        if e[0] == "bin" and e[1] in OPS_NOMBRE:
            return True
        if e[0] == "bin" and e[1] == "+":
            return sur(e[2]) and sur(e[3])
        # 0.943 : une comparaison, ce que rendent ces quatre mots
        if e[0] in ("bin", "non_log") or e[0] == "appel" and e[1] in ("longueur", "position", "nombre", "hasard"):
            return True
        return e[0] == "var" and e[1] in ent
    change = True
    while change:
        change = False
        for v in sorted(ent):
            if not all(sur(x) for x in defs[v]):
                ent.discard(v)
                change = True
    return sur


def poses_a_risque(f, liste, rangees, noms, poignee_de, nombre_de):
    """0.947 : les « tableau t[N]; » de principal qui ne se posent pas : le ramasse-miettes ne voit que le tas ; si une valeur rangée peut
    être un texte, un tableau, une structure (ce n'est pas un nombre à coup sûr, ni ce que range un autre de ces tableaux), ils y restent"""
    defs = {}
    for st in liste:
        defs.setdefault(st[1], []).append(st[2] if len(st) < 6 else None)

    def affs(x):
        if isinstance(x, list):
            for y in x:
                affs(y)
        elif isinstance(x, tuple) and x:
            if x[0] == "affecter":
                defs.setdefault(x[1], []).append(x[2])
            elif x[0] in ("pour", "segments"):
                defs.setdefault(x[1], [])
            for y in x[1:]:
                if isinstance(y, (list, tuple)):
                    affs(y)
    affs(f.corps)
    ent, bons = set(defs) - set(f.params), set(noms)

    def num(e):
        if not isinstance(e, tuple) or not e:
            return False
        if e[0] in ("nombre", "non_log", "blit", "qnombre") or e[0] == "bin" and e[1] != "+" or e[0] == "appel" and e[1] in ("longueur", "position", "nombre", "hasard"):
            return True
        if e[0] == "bin":
            return num(e[2]) and num(e[3])
        if e[0] == "var":
            return e[1] in ent or nombre_de(e) in LETTRES_NOMBRES
        p = poignee_de(e)
        return p is not None and p[0] == "var" and p[1] in bons or e[0] == "lire" and len(e) > 3 or nombre_de(e) in LETTRES_NOMBRES
    change = True
    while change:
        change = False
        for v in sorted(ent):
            if not all(num(x) for x in defs[v]):
                ent.discard(v)
                change = True
        for t, v, _l in rangees:
            if t in bons and not num(v):
                bons.discard(t)
                change = True
    return set(noms) - bons


def sans_version(n):
    """le nom écrit d'une fonction (f__v2 : une version de f)"""
    return re.sub(r"__v\d+$", "", n)


def nombre_pour_texte(f, liste, env, ptexte, pentier, est_texte, rangees, mal_range, sorte, mal_place, version_de):
    """0.69b : un nombre sûr ne va pas là où l'on a écrit « texte » (un soit, un paramètre) : la machine prendrait le nombre pour
    l'adresse d'un texte. 0.943 : ni un texte là où l'on a écrit « entier », ni un texte et un nombre dans une comparaison, ni un
    texte dans une multiplication. La plus petite ligne fautive est dite (vtxc128 dit la même)."""
    sur = nombres_surs(f, liste, env)
    fautes = []
    for st in liste:
        if len(st) > 4 and st[4] == "t" and sur(st[2]):
            fautes.append((st[3], f"ligne {st[3]} : « {st[1]} » est un texte : il ne reçoit pas un nombre "
                                  f"(texte(n) écrit un nombre en texte)"))

    # les variables que le programme dit entières (« soit n: entier »)
    entiers = {st[1] for st in liste if len(st) > 4 and st[4] == "e" and st[1] not in f.tabe and st[1] not in f.enum_v}

    def appels(x):
        if isinstance(x, list):
            for y in x:
                appels(y)
        elif isinstance(x, tuple) and x:
            x = version_de(x)
            if x[0] == "appel" and x[1] in ptexte:
                for k, (a, (pn, est)) in enumerate(zip(x[2], ptexte[x[1]])):
                    if est and sur(a):
                        fautes.append((x[3], f"ligne {x[3]} : « {sans_version(x[1])} » attend un texte (son paramètre « {pn} ») : "
                                             f"il ne reçoit pas un nombre (texte(n) écrit un nombre en texte)"))
            if x[0] == "appel" and x[1] in pentier:
                for a, (pn, est) in zip(x[2], pentier[x[1]]):
                    if est and est_texte(a, env):
                        fautes.append((x[3], f"ligne {x[3]} : « {sans_version(x[1])} » attend un entier (son paramètre « {pn} ») : "
                                             f"il ne reçoit pas un texte (nombre(t) lit un nombre écrit dans un texte)"))
            if x[0] == "affecter" and env.get(x[1]) and sur(x[2]) and x[2] != ("nombre", 0):
                fautes.append((x[3], f"ligne {x[3]} : « {lisible(x[1].split('·')[0])} » est un texte : il ne reçoit pas un nombre "
                                     f"(texte(n) écrit un nombre en texte)"))
            if x[0] in ("affecter", "soit") and x[1] in entiers and est_texte(x[2], env):
                fautes.append((x[3], f"ligne {x[3]} : « {lisible(x[1].split('·')[0])} » est un entier : il ne reçoit pas un texte "
                                     f"(nombre(t) lit un nombre écrit dans un texte)"))
            for l, m in mal_place(f, x, env, sur):
                l = l or ligne_de(x) or f.ligne
                fautes.append((l, f"ligne {l} : {m}"))
            m = mal_range(f, x, env, sur, liste)
            if m is not None:
                fautes.append((m[0], f"ligne {m[0]} : {m[1]}"))
            if x[0] == "bin" and x[1] in ("==", "!=", "<", "<=", ">", ">=", "*", "/", "%"):
                for a, b in ((x[2], x[3]), (x[3], x[2])):
                    if x[1] in ("*", "/", "%"):
                        if est_texte(a, env):
                            fautes.append((ligne_de(x) or f.ligne, f"ligne {ligne_de(x) or f.ligne} : « {x[1]} » ne s'applique pas à un texte"))
                    elif est_texte(a, env) and sur(b) and b != ("nombre", 0):
                        fautes.append((ligne_de(x) or f.ligne, f"ligne {ligne_de(x) or f.ligne} : un texte ne se compare pas à un nombre "
                                                               f"(nombre(t) lit un nombre écrit dans un texte)"))
            for y in x[1:]:
                if isinstance(y, (list, tuple)):
                    appels(y)
    appels(f.corps)
    # 0.943 : un tableau, un dictionnaire qui reçoit des textes et des nombres
    for v, l in sorted({(v, l) for v, _x, l in rangees}):
        siens = [x for v_, x, _l in rangees if v_ == v]
        if any(est_texte(x, env) for x in siens) and any(sur(x) and x != ("nombre", 0) for v_, x, l2 in rangees if (v_, l2) == (v, l)):
            fautes.append((l, f"ligne {l} : « {lisible(v.split('·')[0])} » range des textes et des nombres : un tableau, un dictionnaire "
                              f"range une seule sorte de valeurs (une structure en range plusieurs)"))
    if not fautes:
        # une variable, ce que range un tableau ou un dictionnaire : une seule sorte de valeurs
        recus = []                            # (nom, valeur, ligne), dans l'ordre du programme

        def lire(x):
            if isinstance(x, list):
                for y in x:
                    lire(y)
            elif isinstance(x, tuple) and x:
                if x[0] in ("soit", "affecter"):
                    recus.append((x[1], x[2], x[3]))
                for y in x[1:]:
                    if isinstance(y, (list, tuple)):
                        lire(y)
        lire(f.corps)
        for liste_, dit in ((recus, "reçoit"), (rangees, "range")):
            vus = {}
            for v, x, l in liste_:
                t = sorte(x, env, sur)
                if t is None:
                    continue
                if v not in vus:
                    vus[v] = t, l
                elif t != vus[v][0] and not (t[:2] == "e[" and est_tab(vus[v][0])) and not (est_tab(t) and vus[v][0][:2] == "e["):
                    a, b = ("nombre" if u == "e" else dire_rendu(u) for u in (vus[v][0], t))
                    fautes.append((l, f"ligne {l} : « {lisible(v.split('·')[0])} » {dit} un {a} (ligne {vus[v][1]}), puis un {b} : "
                                      f"une seule sorte de valeurs"))
    if fautes:
        raise VtxError(min(fautes, key=lambda x: x[0])[1])


HEXAS = set()          # 0.949 : les fichiers (leur numéro, 0 : le programme) écrits avec « hex; »
REL_SIGNE = {"<": ".<", "<=": ".<=", ">": ".>", ">=": ".>=", "/": "./", "%": ".%", ">>": ".>>"}
SIGNE_REL = {v: k for k, v in REL_SIGNE.items()}
SIGNES_MOTS = {"__min_relatif": "min", "__max_relatif": "max"}
REL_CALCUL = {"+", "-", "*", "/", "%", "./", ".%", ">>", ".>>", "<<"}


def sortir_des_boites(x, d):
    """0.940 : avant de typer une fonction (de profondeur d), ses accès aux boîtes (reboiter) redeviennent des variables ordinaires :
    ("var", nom, ligne, « __boite_lire_T », [sa place]), un soit, une affectation. Une variable d'une fonction autour porte le nom
    « d·x ». Toutes les règles des types s'y appliquent alors ; rentrer_dans_les_boites les remet à leur place."""
    if isinstance(x, list):
        return [sortir_des_boites(y, d) for y in x]
    if not isinstance(x, tuple) or not x or isinstance(x, EnumNombre):
        return x
    ici = lambda n: n.split("·", 1)[1] if n.split("·", 1)[0] == str(d) else n
    if x[0] == "appel" and len(x) > 5 and x[1].startswith("__boite_lire_"):
        return ("var", ici(x[4]), x[3], x[1], x[2])
    if x[0] == "expr" and isinstance(x[1], tuple) and x[1][0] == "appel" and len(x[1]) > 5 and x[1][1].startswith("__boite_ecrire_"):
        _, f, (place, v), l, n, ecrit = x[1]
        v = sortir_des_boites(v, d)
        if ecrit[0] == "s":
            return ("soit", ici(n), v, l, ecrit[1:] or None, "boîte", f, place)
        return ("affecter", ici(n), v, l, "boîte", f, place)
    return tuple(sortir_des_boites(y, d) if isinstance(y, (list, tuple)) else y for y in x)


def rentrer_dans_les_boites(x, d, refs, sigs={}):
    """refs : les variables qui désignent une structure : leur place se lit comme un Nom, et seul un Nom y entre ; sigs : celles qui
    tiennent une fonction, de même"""
    if isinstance(x, list):
        return [rentrer_dans_les_boites(y, d, refs, sigs) for y in x]
    if not isinstance(x, tuple) or not x or isinstance(x, EnumNombre):
        return x
    la = lambda n: n if n[0].isdigit() else f"{d}·{n}"
    if x[0] == "var" and len(x) == 5:
        e = ("appel", x[3], x[4], x[2], la(x[1]), "a")
        if x[1] in sigs and x[3] == "__boite_lire_e":
            nom = "__lire_sig:" + sigs[x[1]]
            INTEGRES[nom], RETOURS[nom] = 1, sigs[x[1]]
            return ("appel", nom, [e], x[2])
        return ("appel", "__lire_ref:" + refs[x[1]], [e], x[2]) if x[1] in refs and x[3] == "__boite_lire_e" else e
    boite = x[5:] if x[0] == "soit" and len(x) == 8 else x[4:] if x[0] == "affecter" and len(x) == 7 else None
    if boite:
        v, l = rentrer_dans_les_boites(x[2], d, refs, sigs), x[3]
        if x[1] in sigs and boite[1] == "__boite_ecrire_e":
            nom = "__ranger_sig:" + sigs[x[1]]
            INTEGRES[nom] = 1
            v = ("appel", nom, [v], ligne_de(v) or l)
        elif x[1] in refs and boite[1] == "__boite_ecrire_e":
            v = ("appel", "__ranger_ref:" + refs[x[1]], [v], ligne_de(v) or l)
        return ("expr", ("appel", boite[1], [boite[2], v], l, la(x[1]), "s" + (x[4] or "") if x[0] == "soit" else "a"), l)
    return tuple(rentrer_dans_les_boites(y, d, refs, sigs) if isinstance(y, (list, tuple)) else y for y in x)


def fonctions_dans_l_ordre(fs):
    """une fonction, puis ses fonctions sans nom, celle qui en écrit une autre avant elle (elles sont rangées dans l'ordre où finit
    leur texte) : ce que tient une variable est connu avant les fonctions sans nom qui la prennent"""
    ordre, i = [], 0
    while i < len(fs):
        j = i + 1
        while j < len(fs) and fs[j].prof:
            j += 1
        for f in fs[i:j]:
            f.boites = j > i + 1                # il y a des boîtes à ouvrir (sortir_des_boites)
        ordre += [fs[i]] + fs[i + 1:j][::-1]
        i = j
    return ordre


def prendre_autour(boites, d, ensembles, tables):
    """les variables des fonctions autour (boites : par profondeur), sous le nom « d·x »"""
    for k in range(d):
        for ici, la in zip(ensembles, boites[k][0]):
            ici.update(f"{k}·{x}" for x in la if not x[0].isdigit())
        for ici, la in zip(tables, boites[k][1]):
            ici.update((f"{k}·{x}", t) for x, t in la.items() if not x[0].isdigit())


def cible_de(h):
    """0.940 : ce qui tient la fonction qu'appelle h (("appelv", …), par __resoudre ou non) : une variable, un champ, une case, un
    résultat ; None : h n'est pas un tel appel"""
    if not isinstance(h, tuple) or not h or h[0] != "appelv":
        return None
    return h[1][2][0] if h[1][0] == "appel" and h[1][1] == "__resoudre" else h[1]


def nom_cible(c):
    """le nom d'une cible, pour un message"""
    return c[1] if c[0] == "var" else "." + c[2] if c[0] == "champ_ref" else c[1] + "()" if c[0] == "appel" else "cette fonction"


def sig_champ(types_champs, nom):
    """le type de fonction de tous les champs de ce nom ; None : ils n'en ont pas, ou pas le même"""
    ts = {cs[nom] for cs in types_champs.values() if nom in cs}
    t = next(iter(ts)) if len(ts) == 1 else None
    return t if est_sig(t) else None


def sig_sans_relatif(t):
    """un type de fonction, ses relatifs devenus des entiers"""
    if not est_sig(t):
        return t
    ps, r = sig_parts(t)
    n = lambda x: sig_sans_relatif(x) if est_sig(x) else "e" if x in ("z", "Z") or fin_z(x) else x
    return faire_sig([n(x) for x in ps], n(r), sig_promesse(t))


# ---- 0.950 : les erreurs en quatre valeurs. Chaque opération qui peut manquer, dans une expression que l'on demande, dit son état
# (@3[ETAT_SU]) au lieu d'arrêter le programme ou de rendre une valeur neutre : faux, il n'y en a pas (hors du tableau, division par
# zéro, « abc » n'est pas un nombre) ; inconnu, on ne sait pas (rien d'écrit, un fichier absent, nul) ; variable, une contradiction. Le
# premier doute l'emporte, et ce qui en dépend ne se joue pas (Demande.garder). vtxc128 : demander
SU_VIDES = ("premier", "dernier", "maximum", "minimum", "retirer", "piocher")          # rien à rendre d'un tableau vide
SU_RANGS = ("position", "position_derniere", "indice", "chercher_dernier", "rang_si", "recherche_dichotomique")       # -1 : absent
SU_MOTS = {"nombre": "__nombre_s", "trouver": "__trouver_s", "trouver_si": "__trouver_si_s", "car": "__car_s", "lire_ligne": "__lire_ligne_s"}
SU_ARGUMENTS = {"lire_fichier": "__fichier_s", "argument": "__arg_s", **{n: "__vide_s" for n in SU_VIDES},
                "entier": "__doute", "arrondi": "__doute"}


SU_SIMPLES = ("nombre", "fnombre", "xnombre", "etiq", "var", "blit")       # ce qui s'évalue d'avance sans rien changer
ETAT_VRAI = ("bin", "==", ("lire", 3, ("nombre", ETAT_RESULTAT)), ("nombre", 2))


def paresseux(e):
    """l'autre valeur d'un « sinon » coûte-t-elle, change-t-elle quelque chose ? (les bits d'un nombre écrit, d'une variable : non)"""
    while e[0] == "appel" and e[1] in ("bits", "entier") and len(e[2]) == 1:
        e = e[2][0]
    return e[0] not in SU_SIMPLES


class Demande:
    """réécrit les expressions demandées : ("appel", "__su", [E], l)"""
    def __init__(self, fonctions, etats):
        self.fs, self.etats = fonctions, etats
        self.siens = {f.nom: f for f in fonctions}
        self.gardes = {}

    def tout(self):
        for f in self.fs:
            self.regarde = not en_hexa(f.ligne)
            f.corps = self.chercher(f.corps)
        self.fs.extend(self.gardes.values())

    def chercher(self, x):
        if isinstance(x, list):
            return [self.chercher(y) for y in x]
        if not isinstance(x, tuple) or not x or isinstance(x, EnumNombre):
            return x
        if x[0] == "appel" and x[1] == "__su":
            avant, self.regarde = self.regarde, False     # (ce qui manque là est demandé)
            e = self.chercher(x[2][0])
            self.regarde = avant
            return self.une(e, x[3])
        if x[0] == "appel" and x[1] == "__ou_sinon" and x[2][0][2][0][:2] == ("appel", "trouver") and "trouver" not in self.siens \
                and x[2][1][0] in SU_SIMPLES:
            return x[:2] + ([self.chercher(x[2][0][2][0]), x[2][1]],) + x[3:]     # (__trouver_ou, une seule recherche)
        x = tuple(self.chercher(y) if isinstance(y, (list, tuple)) else y for y in x)
        if x[0] == "appel" and self.regarde and len(x) > 3 and isinstance(x[1], str) and x[1] not in self.siens:
            # ce qui manque sans qu'on l'ait demandé arrête le programme, et dit la ligne
            if x[1] == "nombre" and len(x[2]) == 1:
                return ("appel", "__nombre_a", [x[2][0], ("nombre", lieu_mot(x[3]))], x[3])
            if x[1] in SU_VIDES and len(x[2]) == 1 and x[2][0][:2] != ("appel", "__vide_s"):
                return x[:2] + ([("appel", "__rempli", [x[2][0], ("nombre", lieu_mot(x[3]))], x[3])],) + x[3:]
        return x

    def une(self, e, l):
        self.n = 0
        v = self.su(e)
        if self.n == 1 and e[0] == "appel" and e[1] in self.etats:
            return e                          # une fonction à état dit déjà le sien (et rien ne manque dans ses arguments)
        return ("appel", "__su_fin", [("appel", "__su_debut", [], l), ("appel", "__doute" if self.n else "__doute_seul", [v], l)], l)

    def garder(self, nom, l):
        """nom(…) ne se joue pas si un de ses arguments manque : par une fonction de même forme, qui regarde l'état d'abord"""
        g = nom + "·su"
        if g not in self.siens and g not in self.gardes:
            f = self.siens[nom]
            w = Fonction(g, list(f.params), [("si", ("bin", "!=", ("lire", 3, ("nombre", ETAT_SU)), ("nombre", 2)),
                                             [("retour", ("nombre", 0), l)], None, l),
                                            ("retour", ("appel", nom, [("var", p, l) for p in f.params], l), l)], l, list(f.ptypes), f.rtype)
            w.touche, w.libre = None, f.libre
            w.tabe, w.tabe_r, w.enum_v = {}, f.tabe_r, dict(f.enum_v)
            self.gardes[g] = w
        return g

    def plein(self, e):
        """ce que reçoit une opération : un texte, un tableau, une référence nuls disent « inconnu », et un vide les remplace"""
        v = self.su(e)
        return v if e[0] in SU_SIMPLES and e[0] != "var" or isinstance(e, EnumNombre) or e[0] in ("fref", "qnombre", "pnombre", "wnombre") \
            else ("appel", "__plein_s", [v], ligne_de(e))

    def su(self, e):
        if not isinstance(e, tuple) or not e or isinstance(e, EnumNombre):
            return e
        g = e[0]
        if g == "bin" and e[1] == "+":
            return (g, e[1], self.plein(e[2]), self.plein(e[3])) + e[4:]
        if g == "lire":
            d = e[2]
            if e[1] == 3 and d[0] == "bin" and d[1] == "+" and d[2][0] == "lire" and d[2][1] == 3 and d[2][2][0] == "bin" \
                    and d[2][2][1] == "+" and d[2][2][3] == ("nombre", 2):
                i = d[3]
                if i[0] == "appel" and i[1] in ("__borne", "__borne_b"):
                    i = i[2][0]
                self.n += 1
                return ("appel", "__case_s", [self.su(d[2][2][2]), self.su(i)], ligne_de(e))
            if len(e) > 3 and e[3]:
                # un tableau posé (tableau t[8] @2[100];) : la place est regardée elle aussi
                lo, hi = e[3][1:]
                c = d[2][1] if d[0] == "bin" and d[1] == "+" and d[2][0] == "nombre" and lo <= d[2][1] < hi else None
                if c is not None or lo == 0:
                    self.n += 1
                    i = ("appel", "__borne_s", [self.su(d if c is None else d[3]), ("nombre", hi - (c or 0))], ligne_de(e))
                    return ("lire", e[1], i if c is None else ("bin", "+", d[2], i)) + e[3:]
            return tuple(self.su(y) if isinstance(y, tuple) else y for y in e)
        if g == "bin" and e[1] in ("/", "%", "./", ".%") and not (e[3][0] == "nombre" and e[3][1]):
            self.n += 1
            return ("bin", e[1], self.su(e[2]), ("appel", "__div_s", [self.su(e[3])], ligne_de(e)))
        if g == "champ_ref":
            self.n += 1
            return (g, ("appel", "__ref_s", [self.su(e[1])], ligne_de(e))) + e[2:]
        if g == "appel" and isinstance(e[1], str):
            nom, l, n0 = e[1], e[3], self.n
            args = [self.su(a) if nom in self.siens or nom in SU_MOTS or nom in SU_ARGUMENTS else self.plein(a) for a in e[2]]
            if nom in self.siens:
                if self.n > n0:
                    nom = self.garder(nom, l)
                e = ("appel", nom, args, l)
                if e[1].split("·su")[0] in self.etats:
                    self.n += 1
                    return ("appel", "__etat_s", [e], l)
                return e
            if nom in SU_MOTS:
                self.n += 1
                return ("appel", SU_MOTS[nom], args, l)
            if nom in SU_ARGUMENTS and args:
                self.n += 1
                return ("appel", nom, [("appel", SU_ARGUMENTS[nom], args[:1], l)] + args[1:], l)
            if nom in SU_RANGS:
                self.n += 1
                return ("appel", "__rang_s", [("appel", nom, args, l)], l)
            if nom == "__su_e":
                self.n += 1
            return ("appel", nom, args, l) + e[4:]
        return tuple([self.su(z) for z in y] if isinstance(y, list) else self.su(y) if isinstance(y, tuple) else y for y in e)


class Division(str):
    """0.950 : un « / », un « % » et la ligne où il est écrit (.l) : un diviseur nul arrête le programme en la disant"""


def signe_a(classe, o, de, l=0):
    """l'opérateur o de cette classe, à la ligne de l'opérateur « de » (ou l)"""
    r = classe(o)
    r.l = getattr(de, "l", l)
    return r


class Signe(str):
    """0.947 : un opérateur que typer_relatifs a signé (« .< » pour « < »). Si l'un des deux côtés se révèle un flottant, typer_textes
    (a_sa_largeur) rend l'opérateur : abs(x) < 0.1, r / 2.0"""


class SigneDoux(Signe):
    """0.949 : l'entier compte son signe : « n < 5 », « n / 2 », min(n, 0) sans qu'un relatif soit écrit. Tant que les types se cherchent
    (typer_textes), l'opérateur reste comme il est écrit, avec cette marque : « x < y » peut encore être deux textes, deux flottants.
    signer_doux le signe ensuite (« .< »), rendre_doux le rend à un entier_64 (sans signe sur Lugus) ; un message le dit comme écrit"""
    def __format__(self, f):
        return format(SIGNE_REL.get(str.__str__(self), SIGNES_MOTS.get(str.__str__(self), str.__str__(self))), f)


class PasSigne(int):
    """0.949 : le pas d'une boucle « pour » dont la borne peut être négative : elle se compare avec son signe (aucun tour)"""


# 0.949 : ce qu'on sait d'un entier sans le calculer : combien de bits il peut avoir, s'il n'est jamais négatif ; None : on ne sait pas.
# Deux entiers jamais négatifs se comparent et se divisent comme avant (les mêmes mots) ; les autres comptent leur signe
BITS_DE = {"longueur": 32, "car": 21, "nombre_arguments": 16, "__borne": 32}
COMPARE_1 = ("==", "!=", "<", "<=", ">", ">=", ".<", ".<=", ".>", ".>=", "&&", "||")


def bits_surs(e, vs, siens, L):
    """le nombre de bits de l'entier e, s'il n'est jamais négatif ; vs : ceux des variables ; L : la largeur de l'entier (128, ou 64)"""
    if not isinstance(e, tuple) or not e:
        return None
    g, n = e[0], None
    if g == "nombre":
        n = e[1].bit_length() if isinstance(e[1], int) and e[1] >= 0 else None
    elif g == "var":
        n = vs.get(e[1]) if len(e) < 5 else None
    elif g == "non_log":
        n = 1
    elif g == "quit":
        n = 2
    elif g == "appel" and e[1] in BITS_DE and e[1] not in siens:
        n = BITS_DE[e[1]]
    elif g == "bin":
        op = str.__str__(e[1])
        if op in COMPARE_1:
            return 1
        a, b = bits_surs(e[2], vs, siens, L), bits_surs(e[3], vs, siens, L)
        if op == "&":
            n = b if a is None else a if b is None else min(a, b)
        elif op == ">>" and e[3][0] == "nombre":
            n = max((L if a is None else a) - e[3][1], 0) if 0 < e[3][1] < L else a if e[3][1] == 0 else None
        elif a is None or b is None:
            return None
        elif op == "+":
            n = max(a, b) + 1
        elif op == "*":
            n = a + b
        elif op in ("/", "./"):
            n = a
        elif op in ("%", ".%"):
            n = min(a, b)
        elif op in ("|", "^"):
            n = max(a, b)
        elif op == "<<" and e[3][0] == "nombre":
            n = a + e[3][1]
    return n if n is not None and n < L else None


def variables_sures(f, siens, L):
    """les variables de f qui ne sont jamais négatives, avec leurs bits. Une variable qui grandit d'un pas sûr (« k = k + 1 ») reste
    sûre : il faudrait plus de 2^40 tours pour la faire déborder"""
    defs, non = {}, set(f.params)

    def voir(x):
        if isinstance(x, list):
            for y in x:
                voir(y)
            return
        if not isinstance(x, tuple) or not x or isinstance(x, EnumNombre):
            return
        if x[0] == "soit" and isinstance(x[1], str):
            if len(x) == 8 or len(x) > 4 and x[4] not in (None, "e"):
                non.add(x[1])
            defs.setdefault(x[1], []).append(x[2])
        elif x[0] == "affecter" and isinstance(x[1], str):
            if len(x) == 7:
                non.add(x[1])
            defs.setdefault(x[1], []).append(x[2])
        elif x[0] == "pour" and isinstance(x[1], str):
            defs.setdefault(x[1], []).append(("pour", x[2], x[3], x[6] if len(x) > 6 else 1))
        elif x[0] in ("segments", "chaque") and isinstance(x[1], str):
            non.add(x[1])
        for y in x:
            if isinstance(y, (list, tuple)):
                voir(y)
    voir(f.corps)
    vs = {v: 0 for v in defs if v not in non}

    def une(v, d):
        if d[0] == "pour":
            a, b = bits_surs(d[1], vs, siens, L), bits_surs(d[2], vs, siens, L)
            return None if a is None or b is None and not (isinstance(d[3], int) and d[3] > 0) else max(a, L - 1 if b is None else b)
        if d[0] == "bin" and d[1] == "+" and ("var", v) in (d[2][:2], d[3][:2]):
            p = bits_surs(d[3] if d[2][:2] == ("var", v) else d[2], vs, siens, L)
            return p + 40 if p is not None and p + 40 < L - 1 else None
        return bits_surs(d, vs, siens, L)
    tour = 0
    while True:
        tour, nouv = tour + 1, {}
        for v in vs:
            ns = [une(v, d) for d in defs[v]]
            if None not in ns and (tour <= 8 or max(ns) == vs[v]):
                nouv[v] = max(ns)
        if nouv == vs:
            return vs
        vs = nouv


def signer_doux(x):
    """0.949 : les textes et les flottants ont trouvé leurs opérateurs (typer_textes) : ceux qui restent marqués comptent le signe"""
    if isinstance(x, list):
        return [signer_doux(y) for y in x]
    if not isinstance(x, tuple) or not x or isinstance(x, EnumNombre):
        return x
    x = tuple(signer_doux(y) if isinstance(y, (list, tuple)) else y for y in x)
    if len(x) > 2 and isinstance(x[1], SigneDoux):
        o = str(x[1])
        return x[:1] + (signe_a(SigneDoux, REL_SIGNE[o] if x[0] == "bin" else f"__{o}_relatif", x[1]),) + x[2:]
    return x


def typer_relatifs(fs, types_champs, lignes_champs):
    """0.874 (vtxc128), 0.936 ici : les entiers relatifs naturels. Un relatif est un entier dont <, <=, >, >=, /, % et >>
    sont signés : une variable, un paramètre ou une fonction écrits « relatif », un « soit » posé d'un calcul relatif,
    0.936 : un champ « relatif » d'une structure, la case d'un tableau de relatifs (« relatif[] »). Cette passe change ces
    opérateurs en .<, .<=, .>, .>=, ./, .%, .>> puis rend le type à l'entier : les trois générations n'en voient rien.
    Le moins seul ne rend pas relatif. Un nom de champ relatif dans une structure et pas dans une autre est refusé (le
    signe se perdrait sans le dire). Comme vtxc128 (typer_relatifs)."""
    genre_de, rel_champs, tabrel_champs, anid_champs = {}, set(), set(), {}
    dire = {"z": "relatif", "Z": "un tableau de relatifs", "e": "d'un autre type"}
    for st, cs in types_champs.items():
        for c, t in cs.items():
            k = t if t in ("z", "Z") or fin_z(t) else "e"
            if c in genre_de and genre_de[c][0] != k:
                k0, st0 = genre_de[c]
                raise VtxError(f"ligne {lignes_champs.get((st, c), 0)} : le champ « {c} » est {dire.get(k, dire['Z'])} dans {st} et "
                               f"{dire.get(k0, dire['Z'])} dans {st0} : donne-leur deux noms")
            genre_de.setdefault(c, (k, st))
            if k == "z":
                rel_champs.add(c)
            elif k == "Z":
                tabrel_champs.add(c)
            elif k != "e":
                anid_champs[c] = k
    anid_f = {f.nom: f.rtype for f in fs if fin_z(f.rtype)}
    anid_v = {}
    rel_f = {f.nom for f in fs if f.rtype == "z"}
    tabrel_f = {f.nom for f in fs if f.rtype == "Z"}
    du_prelude = {f.nom for f in fs if getattr(f, "origine", "") == "prélude"}
    # 0.940 : une variable qui reçoit une fonction nommée prend son type (« soit g = moitie; » : g est une fonction(flottant):
    # flottant) : ses arguments sont convertis, son résultat garde le sien. Avant, sans type écrit, un flottant y passait comme un
    # entier et en revenait de même, sans rien dire
    par_nom, sigs = {f.nom: f for f in fs}, {}

    def sig_de(v):
        if isinstance(v, tuple) and v and v[0] == "fref":
            f = par_nom.get(v[1])
            if f is not None and any(t != "e" for t in f.ptypes + [f.rtype or "e"]):
                return faire_sig(f.ptypes, f.rtype or "e")
        if not isinstance(v, tuple) or not v:
            return None
        t = None
        if v[0] == "var":
            return sigs.get(v[1])
        if v[0] == "appel" and v[1] in par_nom:
            t = par_nom[v[1]].rtype                 # une fonction qui rend une fonction
        elif v[0] == "champ_ref":
            t = sig_champ(types_champs, v[2])
        elif v[0] == "appelv":
            t = rendu(v)
        return t if est_sig(t) else None

    def rendu(h):
        # le type que rend l'appel d'une fonction en valeur ; None : autre chose
        t = sig_de(cible_de(h))
        return sig_parts(t)[1] if t is not None else None

    def poignee(e):
        # la case d'un tableau dynamique : (lire 3 (+ (lire 3 (+ h 2)) i)) -> h
        if (isinstance(e, tuple) and len(e) >= 3 and e[0] == "lire" and e[1] == 3 and isinstance(e[2], tuple)
                and e[2][0] == "bin" and e[2][1] == "+"):
            d = e[2][2]
            if (isinstance(d, tuple) and len(d) >= 3 and d[0] == "lire" and d[1] == 3 and isinstance(d[2], tuple)
                    and d[2][0] == "bin" and d[2][1] == "+" and d[2][3] == ("nombre", 2)):
                return d[2][2]
        return None

    def anid(h):
        # 0.938 : le type d'un tableau de tableaux de relatifs (relatif[][]) : « A:Z »…, sinon None
        if not isinstance(h, tuple) or not h:
            return None
        if h[0] == "var":
            return anid_v.get(h[1])
        if h[0] == "champ_ref":
            return anid_champs.get(h[2])
        if h[0] == "appelv":
            return rendu(h) if fin_z(rendu(h)) else None
        if h[0] == "appel" and isinstance(h[1], str):
            if h[1] in ("copie", "retirer", "enlever") and h[1] in du_prelude and h[2]:
                t = anid(h[2][0])
                return t if h[1] == "copie" or t is None else t[2:]
            return anid_f.get(h[1])
        p = poignee(h)
        t = anid(p) if p is not None else None
        return t[2:] if t and t[2:] else None

    def est_tabrel(h, tenv):
        if not isinstance(h, tuple) or not h:
            return False
        if anid(h) == "Z":
            return True
        if h[0] == "appel" and h[1] == "copie" and "copie" in du_prelude and len(h[2]) == 1:
            return est_tabrel(h[2][0], tenv)
        if h[0] == "var":
            return h[1] in tenv
        if h[0] == "champ_ref":
            return h[2] in tabrel_champs
        if h[0] == "appelv":
            return rendu(h) == "Z"
        if h[0] == "appel" and isinstance(h[1], str):
            return h[1] in tabrel_f
        return False

    def est_relatif(e, env, tenv):
        if not isinstance(e, tuple) or not e:
            return False
        g = e[0]
        if g == "var":
            return e[1] in env
        if g == "bin" and e[1] in REL_CALCUL:
            return est_relatif(e[2], env, tenv) or est_relatif(e[3], env, tenv)
        if g == "appel" and isinstance(e[1], str):
            if e[1] in ("retirer", "enlever") and e[1] in du_prelude and e[2] and est_tabrel(e[2][0], tenv):
                return True                    # 0.938 : la valeur retirée d'un tableau de relatifs
            return e[1] in ("abs", "__min_relatif", "__max_relatif") or e[1] in rel_f
        if g == "champ_ref":
            return e[2] in rel_champs
        if g == "appelv":
            return rendu(e) == "z"
        h = poignee(e)
        return h is not None and est_tabrel(h, tenv)

    def soits(x, env, tenv):
        n = 0
        if isinstance(x, list):
            for y in x:
                n += soits(y, env, tenv)
            return n
        if not isinstance(x, tuple) or not x:
            return 0
        if x[0] == "soit" and isinstance(x[1], str):
            t = x[4] if len(x) > 4 else None
            sv = t if est_sig(t) else sig_de(x[2]) if t is None else None
            if sv is not None and x[1] not in sigs:
                sigs[x[1]] = sv
                n += 1
            if x[1] not in env and (t == "z" or (t in (None, "e") and est_relatif(x[2], env, tenv))):
                env.add(x[1])
                n += 1
            if x[1] not in tenv and (t == "Z" or (t in (None, "e") and est_tabrel(x[2], tenv))):
                tenv.add(x[1])
                n += 1
            ta = t if fin_z(t) else (anid(x[2]) if t in (None, "e") else None)
            if ta and ta != "Z" and x[1] not in anid_v:
                anid_v[x[1]] = ta
                n += 1
        if x[0] == "pour" and x[1] not in env and (est_relatif(x[2], env, tenv) or est_relatif(x[3], env, tenv)):
            env.add(x[1])
            n += 1
        for y in x:
            if isinstance(y, (list, tuple)):
                n += soits(y, env, tenv)
        return n

    def signer(x, env, tenv, cpt):
        if isinstance(x, list):
            out = []
            for y in x:
                if isinstance(y, tuple) and y and y[0] == "pour" and est_sur(y[2]) and (
                        doux[0] or not est_relatif(y[2], env, tenv) and not est_relatif(y[3], env, tenv)):
                    # 0.949 : « pour i dans 0..n » : n peut être négatif (aucun tour) ; une borne sûre : comme avant
                    pas = y[6] if len(y) > 6 else 1
                    out.append(signer(y[:6] + (pas if est_sur(y[3]) else PasSigne(pas),), env, tenv, cpt))
                    continue
                if isinstance(y, tuple) and y and y[0] == "pour":
                    # une boucle dont le début peut être négatif : « soit début = a; pour k dans 0..b - début { soit i = début + k; … } »
                    # (la borne se compare avec son signe)
                    cpt[0] += 1
                    var, a0, b, corps, l, pas = y[1], y[2], y[3], y[4], y[5], y[6] if len(y) > 6 else 1
                    ha, hk = f"__rela{cpt[0]}", f"__relk{cpt[0]}"
                    a1 = signer(a0, env, tenv, cpt)
                    ecart = signer(("bin", "-", b, ("var", ha, l)), env, tenv, cpt)
                    xs = signer([("soit", var, ("bin", "+", ("var", ha, l), ("var", hk, l)), l, None, "chaque")] + list(corps),
                                env, tenv, cpt)
                    out.append(("soit", ha, a1, l, None))
                    out.append(("pour", hk, ("nombre", 0), ecart, xs, l, PasSigne(pas)))
                    continue
                out.append(signer(y, env, tenv, cpt))
            return out
        if not isinstance(x, tuple) or not x:
            return x
        if isinstance(x, EnumNombre):
            return x
        y = tuple(signer(z, env, tenv, cpt) if isinstance(z, (tuple, list)) else z for z in x)
        if y[0] == "bin" and y[1] in REL_SIGNE and (est_relatif(y[2], env, tenv) or est_relatif(y[3], env, tenv)):
            y = ("bin", signe_a(Signe, REL_SIGNE[y[1]], y[1])) + y[2:]
        elif (y[0] == "bin" and y[1] in REL_SIGNE and y[1] != ">>" and not (est_sur(y[2]) and est_sur(y[3]))
              and all(z[0] == "nombre" or z[0] not in NOMBRES_ECRITS for z in y[2:4])):
            y = ("bin", signe_a(SigneDoux, y[1], y[1])) + y[2:]              # 0.949
        elif (y[0] == "appel" and y[1] in ("min", "max") and type(y[1]) is str and len(y[2]) == 2 and y[1] in du_prelude
              and not est_relatif(y[2][0], env, tenv) and not est_relatif(y[2][1], env, tenv) and not (est_sur(y[2][0]) and est_sur(y[2][1]))
              and all(z[0] == "nombre" or z[0] not in NOMBRES_ECRITS for z in y[2])):
            y = ("appel", SigneDoux(y[1])) + y[2:]
        if (y[0] == "appel" and y[1] in ("min", "max") and len(y[2]) >= 2 and y[1] in du_prelude
                and (est_relatif(y[2][0], env, tenv) or est_relatif(y[2][1], env, tenv))):
            y = ("appel", "__min_relatif" if y[1] == "min" else "__max_relatif") + y[2:]
        if y[0] == "soit" and len(y) > 4 and (y[4] in ("z", "Z") or fin_z(y[4])):
            y = y[:4] + (None,) + y[5:]
        elif y[0] == "soit" and len(y) > 4 and (est_sig(y[4]) or (y[4] is None and sig_de(y[2]) is not None)):
            y = y[:4] + (sig_sans_relatif(y[4] or sig_de(y[2])),) + y[5:]
        return y

    def est_sur(e):
        return not doux[0] or bits_surs(e, sures[0], siens, large) is not None

    boites, sures, doux, siens, large = {}, [{}], [True], {f.nom for f in fs} - du_prelude, 64 if COMPAT_64 or not ENTIER_LARGE else 128
    for f in fonctions_dans_l_ordre(fs):
        if getattr(f, "origine", "") == "prélude":
            continue
        env = {p for p, t in zip(f.params, f.ptypes) if t == "z"}
        tenv = {p for p, t in zip(f.params, f.ptypes) if t == "Z"}
        anid_v.clear()
        anid_v.update((p, t) for p, t in zip(f.params, f.ptypes) if fin_z(t))
        sigs.clear()
        sigs.update((p, t) for p, t in zip(f.params, f.ptypes) if est_sig(t))
        prendre_autour(boites, f.prof, (env, tenv), (anid_v, sigs))
        if f.boites:
            f.corps = sortir_des_boites(f.corps, f.prof)
        while soits(f.corps, env, tenv) > 0:
            pass
        boites[f.prof] = (set(env), set(tenv)), (dict(anid_v), dict(sigs))
        doux[0] = lieu_mot(f.ligne) >> 16 not in HEXAS
        sures[0] = variables_sures(f, siens, large) if doux[0] else {}
        f.corps = signer(f.corps, env, tenv, [0])
        if f.boites:
            f.corps = rentrer_dans_les_boites(f.corps, f.prof, {})
    for f in fs:
        if f.rtype in ("z", "Z") or fin_z(f.rtype):
            f.rtype = "e"
        f.rtype = sig_sans_relatif(f.rtype)
        f.ptypes = ["e" if t in ("z", "Z") or fin_z(t) else sig_sans_relatif(t) for t in f.ptypes]
    for st, cs in types_champs.items():
        for c in cs:
            if cs[c] in ("z", "Z") or fin_z(cs[c]):
                cs[c] = "e"
            cs[c] = sig_sans_relatif(cs[c])


# 0.943 : ce que rendent les mots de la bibliothèque sur les tableaux, pour les types : « meme » : un tableau comme le premier
# argument ; « case » : une de ses cases ; « de » : un tableau de tableaux comme lui ; « aplati » : une case, qui est un tableau ;
# « fonction » : un tableau de ce que rend la fonction donnée ; « pli » : ce qu'elle rend
BIBLIO = {**{n: "meme" for n in ("copie", "tranche", "__tranche", "filtrer", "concatener", "sans_doublons", "__sans_doublons_t",
                                 "__etendre", "entrelacer", "repeter_tableau", "cumul", "differences", "__ou_sinon",
                                 "__vide_s", "__fichier_s", "__ref_s", "__etat_s", "__doute", "__doute_seul", "__su_r",
                                 "__plein_s", "__plein_t", "__rempli")}, "__su_fin": "second",
          **{n: "case" for n in ("retirer", "enlever", "premier", "dernier", "piocher", "trouver_si", "maximum", "minimum",
                                 "aplatir", "__case_s", "__trouver_si_s")}, "valeurs": "valeurs",
          **{n: "de" for n in ("fenetres", "paquets", "separer", "zipper", "combinaisons", "permutations")},
          "transformer": "fonction", "plier": "pli"}
# ceux qui prennent une fonction : elle reçoit une case (plier : ce qu'elle a déjà plié, puis une case ; trier_avec : deux cases)
BIBLIO_FONCTION = {**{n: "c" for n in ("transformer", "filtrer", "tous", "au_moins_un", "aucun", "trouver_si", "rang_si", "compter_si",
                                       "pour_chacun", "garder_si", "trier_par", "__trouver_si_s")}, "plier": "pc", "trier_avec": "cc"}
# 0.943 : ce qu'attendent les mots de la bibliothèque : t un texte, n un nombre, T un tableau, L un texte ou un tableau, D un dictionnaire,
# c une clé de ce dictionnaire, x n'importe quoi (vtxc128 a le même texte)
SIGNES = ("majuscules t;minuscules t;nettoyer t;commence_par t t;finit_par t t;repeter t n;decouper t t;remplacer t t t;position t t;nombre t;"
          "sous_texte t n n;car t n;lire_flottant t;est_vide L;contient_texte t t;position_derniere t t;rogner_debut t;rogner_fin t;"
          "sans_prefixe t t;sans_suffixe t t;remplacer_premier t t t;lignes t;mots t;couper_en_deux t t;caracteres t;egal_sans_casse t t;"
          "comparer_textes t t;lire_base t n;completer_gauche t n n;completer_droite t n n;texte_egal t t;joindre T t;longueur L;"
          "ajouter T x;retirer T;inserer T n x;enlever T n;vider T;indice T x;contient T x;somme T;maximum T;minimum T;combien T x;"
          "tranche T n n;sans_doublons T;brasser T;piocher T;trier T;copie T;premier T;dernier T;inverser T;echanger T n n;remplir T x;"
          "tourner_tableau T n;tourner_tableau_droite T n;est_trie T;trier_decroissant T;recherche_dichotomique T x;produit T;moyenne T;"
          "mediane T;cumul T;differences T;fenetres T n;paquets T n;aplatir T;concatener T T;prolonger T T;dedoublonner T;separer T n;"
          "zipper T T;entrelacer T T;position_max T;position_min T;chercher_dernier T x;tronquer_tableau T n;repeter_tableau T n;"
          "combinaisons T n;permutations T;transformer T x;filtrer T x;plier T x x;tous T x;au_moins_un T x;aucun T x;trouver_si T x;"
          "rang_si T x;compter_si T x;pour_chacun T x;garder_si T x;trier_par T x;trier_avec T x;trouver D c;existe D c;ranger D c x;"
          "nier D c;cles D;valeurs D;abs n;min n n;max n n;borne n n n;hasard n;hasard_entre n n;pgcd n n;ppcm n n;carre n;ecart n n;"
          "car_texte n;tableau n;factorielle n;est_premier n;puissance_entiere n n;racine_entiere n;partie_entiere n;est_pair n;"
          "est_impair n;est_chiffre n;est_lettre n;est_espace n;est_majuscule n;est_minuscule n;decimales n n;racine n;")
SIGNE_DE = {l.split()[0]: l.split()[1:] for l in SIGNES.split(";") if l}
SIGNE_DIT = {"t": "un texte", "n": "un nombre", "T": "un tableau", "L": "un texte ou un tableau", "D": "un dictionnaire"}
SIGNE_AIDE = {"contient": "contient_texte cherche dans un texte", "indice": "position cherche dans un texte",
              "inverser": "inverser_texte retourne un texte"}
# les autres mots du prélude rendent un nombre, sauf ceux-ci (une adresse, une valeur rangée) : deviner, prob
PAS_UN_NOMBRE = {"copier", "copier_arn", "copier_arn_tableau", "tableau", "dico", "dico_ouvert", "dico_nombres", "dico_nombres_ouvert",
                 "trouver", "texte_neuf", "cles", "nouveau", "parmi", "sauver_bloc", "charger_bloc", "marquer_tas", "tas_marque", "cube_mere",
                 "cube_adresse"}
# ceux qui comptent ou comparent les cases : leur version pour les flottants, pour les textes ; les autres refusent des textes
BIBLIO_F = ("somme", "trier", "maximum", "minimum", "produit", "cumul", "differences", "moyenne", "mediane", "trier_decroissant",
            "est_trie")
# 0.947 : ceux qui cherchent ou rangent une valeur : elle prend la largeur des cases
BIBLIO_VALEUR = ("ajouter", "inserer", "indice", "contient", "combien", "chercher_dernier", "remplir")
FLOTTANTS_LARGES = ("x", "f", A_NAITRE)      # du plus large au plus étroit
# 0.947 : les mots qui lisent des vecteurs, des matrices, des matériaux : des flottant[] (vtxc128 a le même texte)
VECTEURS = ("vecteur_somme vecteur_difference vecteur_echelle produit_scalaire produit_vectoriel norme_carree norme normaliser distance "
            "vecteur_interpoler reflechir projeter angle_entre tourner_vecteur quaternion_axe_angle quaternion_produit quaternion_conjugue "
            "quaternion_normer quaternion_tourner quaternion_interpoler matrice_produit matrice_point matrice_transposee matrice_rotation "
            "gravite_arbre gravite_forces gravite gravite_directe gravite_centre gravite_pas gravite_arbre_cote gravite_cote gravite_pas_cote "
            "gravite_centre_cote materiau_valeur materiau_changer materiau_ior materiau_transmission materiau_sous_surface "
            "materiau_anisotropie materiau_occlusion materiau_vernis materiau_emission emission_materiau lumiere_pbr normale_face arete_vive "
            "deplacer_point echelle_point tourner_point ").split()
FINS_FLOTTANTES = ("F", "f", A_NAITRE)
BIBLIO_T = ("trier", "indice", "contient", "maximum", "minimum", "trier_decroissant", "est_trie", "sans_doublons", "dedoublonner",
            "combien", "recherche_dichotomique", "chercher_dernier")
BIBLIO_PAS_T = {"somme": " (joindre les met bout à bout)", "produit": "", "cumul": "", "differences": "", "moyenne": "", "mediane": ""}


def typer_textes(fs, types_champs, montre=None):
    montre = montre or {"structs": {}, "types": {}, "textes": {}, "enums": {}, "tabe_champs": {}, "enum_champs": {}, "enum_fret": {}}
    enumv = {}                                # 0.940 : les variables d'une énumération, et laquelle
    a_montrer = []                            # 0.940 : les fonctions qui montrent les structures, à écrire (fonction_montre)
    refs = {}                                 # 0.940 : les variables qui désignent une structure, et laquelle
    rref = {f.nom: f.rtype[2:] for f in fs if est_ref(f.rtype)}
    rtabe = {f.nom: f.tabe_r for f in fs if f.tabe_r}
    types_de = {}                             # champ -> ses types écrits, dans toutes les structures qui en ont un de ce nom

    def refaire_types():
        types_de.clear()
        for st_, cs in montre["types"].items():
            for c, t in cs.items():
                types_de.setdefault(c, set()).add((t, montre["tabe_champs"].get((st_, c), 0)))
    refaire_types()
    rtexte = {f.nom for f in fs if f.rtype == "t"}
    # 0.69b : les paramètres déclarés texte, avant que les types de textes deviennent des entiers
    ptexte = {f.nom: [(p, t == "t") for p, t in zip(f.params, f.ptypes)] for f in fs
              if getattr(f, "origine", "") != "prélude" and "t" in f.ptypes}
    rsig = {f.nom: f.rtype for f in fs if est_sig(f.rtype)}   # 0.6x : les fonctions qui rendent une fonction
    sigv = {}                                                # 0.6x : les variables d'un type de fonction

    def sig_cible(c):
        """le type de la fonction que tient c (une variable, un champ, le résultat d'un appel) ; None : on ne sait pas"""
        if c is None:
            return None
        if c[0] == "var":
            return sigv.get(c[1])
        if c[0] == "appel":
            return rsig.get(c[1])
        if c[0] == "champ_ref":
            return sig_champ(types_champs, c[2])
        return rendu(c) if c[0] == "appelv" and est_sig(rendu(c)) else None

    def rendu(h):
        """0.940 : le type que rend l'appel d'une fonction en valeur ; None : autre chose"""
        t = sig_cible(cible_de(h))
        if t is None and cible_de(h) is not None:
            f = fonction_de_valeur(cible_de(h))        # 0.943 : une fonction du programme que l'on connaît
            return f.rtype if f is not None and f.rtype != "e" else None
        return sig_parts(t)[1] if t is not None else None
    du_prelude = {f.nom for f in fs if getattr(f, "origine", "") == "prélude"}
    TABLEAUX_DE_TEXTES = {"decouper", "cles", "lignes", "mots", "couper_en_deux", "lister_dossier"}
    TEXTES_RANGES = {"ajouter", "inserer", "ranger", "affirmer", "nier", "__remplir"}   # rangent leurs arguments
    tabtextes = set()
    tabflot = set()
    rtabflot = {f.nom for f in fs if f.rtype == "F"}
    tabent = {}                               # 0.940 : les tableaux d'entiers (pour les montrer), combien les uns dans les autres
    tablog = set()
    rtablog = {f.nom for f in fs if f.rtype == "L"}
    # 0.933 : les tableaux de structures (Nom[]) : chaque variable, la structure de ses cases
    tabref = {}
    rtabref = {f.nom: f.rtype[2:] for f in fs if est_tabref(f.rtype)}
    ptabref = {f.nom: [t[2:] if est_tabref(t) else None for t in f.ptypes] for f in fs if any(map(est_tabref, f.ptypes))}

    # 0.938 : les tableaux de tableaux et texte[] : le type de chaque variable, de chaque résultat, de chaque champ
    FLT = flt()
    numv = {}                                 # 0.943 : les variables qui tiennent un flottant, un logique, un entier_128… (sa lettre)
    tabn = {}
    rtab = {f.nom: f.rtype for f in fs if est_tab(f.rtype)}
    ptab = {f.nom: list(f.ptypes) for f in fs if getattr(f, "origine", "") != "prélude" and any(map(est_tab, f.ptypes))}
    rdico = {f.nom: f.rtype for f in fs if est_dico(f.rtype)}
    neufs = set()                             # 0.943 : celles d'un tableau neuf dont la fonction ne dit rien
    faits, courante = {}, ["e", {}]           # courante : le résultat et les variables de la fonction en cours

    par_nom = {f.nom: f for f in fs}
    siens_ = {f.nom for f in fs if getattr(f, "origine", "") != "prélude"}
    versions = {}                             # 0.943 : les versions d'une fonction, par ce qu'elle reçoit (deviner)
    rempli_de_nombres = set()                 # 0.943 : les variables qui naissent [1, 2…] (mal_place)
    fonv = {}                                 # 0.943 : les variables qui tiennent une fonction du programme, et laquelle

    def fonction_de_valeur(c):
        """0.943 : la fonction du programme que désigne cette valeur (une fonction sans nom, le nom d'une fonction, une variable qui
        en tient une) ; None : on ne sait pas"""
        while isinstance(c, tuple) and c and c[0] == "appel" and isinstance(c[1], str) and (c[1].startswith("__fermer") or c[1] == "__resoudre"):
            c = c[2][0]
        if not isinstance(c, tuple) or not c:
            return None
        f = par_nom.get(c[1] if c[0] == "fref" else fonv.get(c[1]) if c[0] == "var" else None)
        return f if f is not None and f.nom not in du_prelude else None

    def version_de(h):
        if not (isinstance(h, tuple) and h and h[0] == "appel" and h[1] in versions):
            return h
        f = par_nom[h[1]]
        if len(h[2]) != len(f.params):
            return h
        recus = [type_de(a, courante[1]) if l_ else "" for a, l_ in zip(h[2], f.libre[0])]
        for sg, g in versions[h[1]].items():
            if all(k == t or t is None and (k == "n" or est_ref(k) and a == ("nombre", 0))
                   or (k == "v" or est_tab(k) or k[:2] == "e[") and a[0] == "appel" and a[1] == "tableau" and a[1] in du_prelude
                   for k, t, a in zip(sg, recus, h[2])):
                return h[:1] + (g.nom,) + h[2:]
        return h

    def poignee_de(x):
        """le « t + 2 » que lit ou écrit la case t[i]"""
        if x[0] == "lire" and poignee(x) is not None:
            return x[2][2][2]
        return x[2][2][2] if x[0] == "ecrire" and x[1] == 3 and adresse_poignee(x[2]) is not None else None

    def une_case(h):
        return ("lire", 3, ("bin", "+", ("lire", 3, ("bin", "+", h, ("nombre", 2))), ("nombre", 0)))

    def liste_de(v, l=0):
        return ("appel", "__remplir", [("appel", "tableau", [("nombre", 1)], l), ("nombre", 0), v], l)

    def vue(h):
        """0.943 : un mot de la bibliothèque sur un tableau vaut, pour les types, une expression plus simple (BIBLIO) ; l'appel d'une
        fonction qui a plusieurs versions est celui de la sienne"""
        if versions:
            h = version_de(h)
        while isinstance(h, tuple) and h and h[0] == "appel" and h[1] in BIBLIO and h[1] in du_prelude and h[2]:
            q, a = BIBLIO[h[1]], h[2]
            if q == "meme" or q == "second":
                h = a[q == "second"]          # (0.950 : __su_fin(ce qui était, la valeur demandée))
                continue
            if q == "case":
                return une_case(a[0])
            if q == "de":
                return liste_de(a[0], h[3])
            if q == "valeurs":
                t = (dico_de(a[0]) or "D:?")[2:]
                return liste_de(("type", t), h[3]) if t not in ("?", "e") else liste_de(("nombre", 0), h[3])
            if len(a) < 2:
                return h
            v = ("appelv", a[1], [], h[3])
            return liste_de(v, h[3]) if q == "fonction" else v
        if isinstance(h, tuple) and h and h[0] == "appel" and h[1] in ("trouver", "__trouver_ou", "__trouver_s") and h[1] in du_prelude and h[2]:
            t = dico_de(h[2][0])
            if t is not None and t[2:] not in ("?", "e"):
                return ("type", t[2:])
            if h[1] == "__trouver_ou":
                return vue(h[2][2])
        return h

    dicos = {}                                # 0.943 : les variables qui tiennent un dictionnaire : « D:T » (N:T : des clés nombres)

    def dico_de(h):
        """0.943 : le type du dictionnaire h (« D:t » : des textes rangés par des textes ; « N:… » : par des nombres ; « D:? » : on ne
        sait pas ce qu'il range) ; None : ce n'en est pas un, à notre connaissance"""
        if not isinstance(h, tuple) or not h:
            return None
        if h[0] == "var":
            return dicos.get(h[1])
        if h[0] == "appel" and h[1] in ("dico", "dico_ouvert", "dico_nombres", "dico_nombres_ouvert") and h[1] in du_prelude:
            return "N:?" if "nombres" in h[1] else "D:?"
        if h[0] == "appel" and isinstance(h[1], str):
            return rdico.get(h[1])
        if h[0] in ("champ_ref", "champ") and len(h) >= 3 and isinstance(h[2], str):
            t = type_champ(h)[0]
            return t if est_dico(t) else None
        return None

    def cases_flottantes(h):
        """0.947 : la lettre des cases du tableau h, si ce sont des flottants ; None sinon"""
        return FLT if tableau_flottant(h) else case_flottante(anid(h))

    def ranger_flottant(k, v, l=0):
        """0.947 : v, rangé dans un tableau de flottants de lettre k ; un flottant plus large ne s'y coupe pas sans qu'on l'écrive"""
        v = adapter(k, v)
        n = nombre_de(v)
        if n in FLOTTANTS and FLOTTANTS_LARGES.index(n) < FLOTTANTS_LARGES.index(k):
            raise VtxError(f"ligne {ligne_de(v) or l} : " + pas_convertie(n, k))
        return en_bits_de(k, v)

    def lire_flottant(k, x, l):
        """0.947 : le mot x, lu comme un flottant de lettre k"""
        return ("appel", "comme_flottant" if k == FLT else "comme_flottant_64", [x], l)

    def biblio_f(mot, k):
        """0.947 : la version d'un mot de la bibliothèque pour des cases de lettre k (_f devient _x sur Lugus ; _d y garde 64 bits)"""
        return f"__{mot}_" + ("f" if k == FLT else "d")

    def adapter(k, v):
        """0.947 : un nombre écrit sans lettre prend la largeur de sa place (k : la lettre du flottant attendu)"""
        return serrer(v) if k == "f" and k != FLT and isinstance(v, tuple) and v and nombre_libre(v) else v

    def largeur_bin(a, b):
        """0.947 : x * 0.5 : 0.5 prend la largeur de x ; None : rien à changer"""
        la, lb = nombre_libre(a), nombre_libre(b)
        if la == lb:
            return None
        k = nombre_de(b if la else a)
        if k is None and (b if la else a)[0] != "nombre":
            doute_[0] = True                  # x peut encore se révéler un flottant_64 : le type de x * 0.5 attend
        return k if k in ("f", A_NAITRE) and k != FLT else None

    doute_, permis_, saute_, tard_, essai_ = [False], [False], [False], [False], [False]
    souples = set()                           # 0.947 : les variables qui naissent d'un nombre écrit sans lettre (0.0, [0.0; n])

    def tableau_ecrit(x):
        """[a, b], [a; n] : le [a, b] ; None : autre chose"""
        while x[0] == "appel" and x[1] == "__etendre" and x[1] in du_prelude:
            x = x[2][0]
        return x if x[0] == "appel" and x[1] == "__remplir" and x[1] in du_prelude else None

    def ecrit_libre(x):
        """un tableau écrit de nombres sans lettre : [0.0; n], [1.5, 2]"""
        e, vu = tableau_ecrit(x), False
        while e is not None and e[0] == "appel" and e[1] == "__remplir":
            if nombre_libre(e[2][2]):
                vu = True
            elif e[2][2][0] != "nombre":
                return False
            e = e[2][0]
        return vu

    def largeur_souple(nom, vs, simple):
        """soit s = 0.0; s = s + x; : s prend la largeur de ce que la fonction y met (s * 2.0 n'en dit rien) ; None : on ne sait pas encore"""
        ks, permis, tout = set(), permis_[0], True
        permis_[0] = False
        for v in vs:
            if nombre_libre(v) or v[0] == "nombre":
                continue
            k = net(nombre_de, v)
            if k not in FLOTTANTS:
                (numv if simple else tabn)[nom], essai_[0] = A_NAITRE if simple else "A:" + A_NAITRE, True
                k = net(nombre_de, v)
                del (numv if simple else tabn)[nom]
                essai_[0] = False
                if k == A_NAITRE:
                    continue
            ks.add(k)
            tout = tout and k in FLOTTANTS
        permis_[0] = permis
        if tout or permis:
            return next((k for k in FLOTTANTS_LARGES if k in ks), FLT)
        saute_[0] = True
        return None

    def net(calcul, *a):
        """0.947 : un type trouvé alors qu'un nombre écrit ne sait pas encore quelle largeur prendre n'est pas retenu : on y revient
        quand les autres sont connus (permis_)"""
        doute_[0] = False
        t = calcul(*a)
        if doute_[0] and not permis_[0]:
            saute_[0] = True
            return None
        return t

    def type_net(h, env):
        permis_[0] = tard_[0]
        t = net(type_de, h, env)
        permis_[0] = False
        return t

    def largeur_mot(x, ts=None):
        """0.947 : borne(x, 0.0, 1.0), max(x, 0.0), puissance(x, 2.0) : les nombres écrits prennent la largeur des autres (ts : le type
        de chaque argument)"""
        libres = [nombre_libre(a) for a in x[2]]
        if not any(libres) or all(libres):
            return None
        ts = ts or [None if l_ else nombre_de(a) for a, l_ in zip(x[2], libres)]
        ks = {t for t, l_ in zip(ts, libres) if not l_}
        k = next((k for k in FLOTTANTS_LARGES if k in ks), None)
        return k if k not in (None, FLT) and (x[1] in SURCHARGES or x[1] in SIGNES_MOTS or x[1] in MATHS_128 and x[1] not in siens_
                                                                  or x[1] in du_prelude and f"__{x[1]}_{k}" in du_prelude) else None

    def flottant_signe(op, a, b):
        """un opérateur signé par typer_relatifs, entre un a et un b (leurs types), est-il celui de flottants ? (0.948 : un relatif à
        côté d'un flottant en devient un, avec son signe)"""
        return a in FLOTTANTS or b in FLOTTANTS

    def rendre_signe(x):
        """0.947 : abs(x) < 0.1, abs(x) / 2.0, max(abs(x), y) : x est un flottant : l'opérateur redevient le sien"""
        if x[0] == "bin" and isinstance(x[1], Signe) and flottant_signe(x[1], nombre_de(x[2]), nombre_de(x[3])):
            return ("bin", SIGNE_REL.get(x[1], str(x[1]))) + x[2:]
        if x[0] == "appel" and isinstance(x[1], SigneDoux) and any(nombre_de(a) in FLOTTANTS for a in x[2]):
            return ("appel", str(x[1])) + x[2:]
        if x[0] == "appel" and x[1] in SIGNES_MOTS and all(a[0] == "nombre" or nombre_de(a) in FLOTTANTS for a in x[2]) \
                and any(a[0] != "nombre" for a in x[2]):
            return ("appel", SIGNES_MOTS[x[1]]) + x[2:]
        return x

    def a_sa_largeur(x):
        """0.947 : les nombres écrits sans lettre, là où x attend un flottant d'une autre largeur que l'ordinaire"""
        x = rendre_signe(x)
        g = x[0]
        if g == "bin" and (x[1] in ARITH or x[1] in COMPARAISONS):
            k = largeur_bin(x[2], x[3])
            return x[:2] + (adapter(k, x[2]), adapter(k, x[3])) + x[4:] if k else x
        if g == "soit" and len(x) > 4:
            return x[:2] + (adapter(x[4] or (numv.get(x[1]) if x[1] in souples else None), x[2]),) + x[3:]
        if g == "affecter":
            return x[:2] + (adapter(numv.get(x[1]), x[2]),) + x[3:]
        if g == "retour" and x[1] is not None:
            return x[:1] + (adapter(courante[0], x[1]),) + x[2:]
        if g == "construire":
            ts = montre["types"].get(x[1], {})
            return x[:2] + ([(ch, adapter(ts.get(ch), v)) for ch, v in x[2]],) + x[3:]
        if g == "ecrire_champ":
            return x[:3] + (adapter(type_champ(x)[0], x[3]),) + x[4:]
        if g == "appelv" and sig_cible(cible_de(x)) is not None:
            ps = sig_parts(sig_cible(cible_de(x)))[0]
            return x[:2] + ([adapter(t, a) for t, a in zip(ps, x[2])],) + x[3:] if len(ps) == len(x[2]) else x
        if g == "appel" and isinstance(x[1], str) and x[2]:
            if x[1].startswith("__en_bits:"):
                return x[:2] + ([adapter(x[1][-1], x[2][0])],) + x[3:]
            if x[1] in par_nom and x[1] not in du_prelude:
                ps = par_nom[x[1]].ptypes
                return x[:2] + ([adapter(t, a) for t, a in zip(ps, x[2])],) + x[3:] if len(ps) == len(x[2]) else x
            if x[1] in MATHS_D_UN_ENTIER and x[1] not in siens_ and not any(nombre_de(a) in FLOTTANTS or nombre_libre(a) for a in x[2]):
                # 0.948 : racine(2), sinus(n) : le flottant du programme (sur Lugus, 33 chiffres ; avant, 15)
                return x[:2] + ([("appel", "flottant", [a], x[3]) for a in x[2]],) + x[3:]
            k = largeur_mot(x)
            return x[:2] + ([adapter(k, a) for a in x[2]],) + x[3:] if k else x
        return x

    def anid(h):
        # le type d'une expression, trouvé par une place « A:X », un champ ou une case de tableau de tableaux
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return None
        if h[0] == "type":
            return h[1] if est_tab(h[1]) else None
        if h[0] == "var":
            return tabn.get(h[1])
        if h[0] == "appel" and isinstance(h[1], str):
            if est_anid(rtab.get(h[1])):
                return rtab[h[1]]
            k = literal_flottant(h)
            if k not in (None, FLT):
                return "A:" + k                   # 0.947 : [1.5D, 2] : flottant_64[]
            e, vus = h, set()
            while e[0] == "appel" and e[1] == "__remplir" and "__remplir" in du_prelude:
                v = e[2][2]
                t = type_tab(v)
                if t is None and tableau_entiers(v) and not neuf(v) and v[1] not in ("tableau", "__remplir"):
                    t = "e"                   # ([[1, 2], [1.5]] : les entiers écrits deviennent des flottants)
                vus.add(t)
                e = e[2][0]
            vus.discard(None)                 # 0.943 : [r, textes] : deux tableaux différents : on ne dit rien
            if len(vus) > 1 and all(fin_plate(t) in FINS_FLOTTANTES for t in vus):
                # 0.947 : [[1.5D], [2.5]] : la plus grande largeur
                return "A:" + min(vus, key=lambda t: FLOTTANTS_LARGES.index(FLT if fin_plate(t) == "F" else fin_plate(t)))
            return "A:" + vus.pop() if len(vus) == 1 and vus != {"e"} else None
        if h[0] in ("champ_ref", "champ") and len(h) >= 3 and isinstance(h[2], str):
            t = type_champ(h)[0]
            return t if est_tab(t) and not est_tabref(t) else None
        if h[0] == "appelv":
            return rendu(h) if est_anid(rendu(h)) else None
        p = poignee(h)
        t = anid(p) if p is not None else None
        return t[2:] if est_anid(t) and est_tab(t[2:]) else None

    def type_tab(h):
        t = anid(h)
        if t:
            return t
        if tableau_flottant(h):
            return "F"
        if tableau_logique(h):
            return "L"
        if tableau_ref(h):
            return "R:" + tableau_ref(h)
        if isinstance(h, tuple) and h and tableau_de_textes(h):
            return "A:t"
        return None

    def attendu(t, x, l=0, quoi=""):
        # l'expression x là où l'on attend un tableau de type t : un tableau écrit est rangé selon ce type
        if not est_tab(t) or not isinstance(x, tuple) or not x or x[0] != "appel":
            return x
        k = case_flottante(t)
        if x[1] == "__etendre" and x[1] in du_prelude and fin_plate(t) in FINS_FLOTTANTES:
            return x[:2] + ([attendu(t, x[2][0])] + x[2][1:],) + x[3:]       # 0.947 : [0.0; n]
        if x[1] == "tableau" and len(x[2]) == 1 and k and "tableau" in du_prelude:
            return ("appel", "__tableau_z", [x[2][0], en_bits_de(k, ("nombre", 0))], x[3])
        if x[1] != "__remplir" or "__remplir" not in du_prelude or id(x) in faits:
            return x
        v = x[2][2]
        if k:
            v = ranger_flottant(k, v, x[3])
        elif t == "L":
            v = en_code(v)
        elif est_tabref(t):
            v = en_ref(t[2:], v, x[3])
        else:
            v = attendu(t[2:], v)
        r = ("appel", "__remplir", [attendu(t, x[2][0]), x[2][1], v], x[3])
        faits[id(r)] = r
        return r

    def meme_tab(t, x, l, quoi):
        # une place d'un type de tableau de tableaux ne reçoit pas un tableau d'un autre type
        if fin_plate(t) in FINS_FLOTTANTES and tableau_ecrit(x) is not None:
            # 0.947 : un tableau écrit prend la largeur attendue (flottant_64[] = [1.5, 2]) : ses cases d'abord
            x = tableau_ecrit(x)
            d = type_tab(x)
            if d and (fin_plate(d) in ("L", "t") or est_tabref(fin_plate(d))):
                raise VtxError(f"ligne {l} : {quoi} attend un {dire_type(t)}, pas un {dire_type(d)}")
            while x[0] == "appel" and x[1] == "__remplir":
                if est_anid(t) and est_tab(t[2:]):
                    meme_tab(t[2:], x[2][2], l, quoi)
                elif type_tab(x[2][2]) or tableau_entiers(x[2][2]):
                    raise VtxError(f"ligne {l} : {quoi} attend un {dire_type(t)} : ses cases ne sont pas des tableaux")
                x = x[2][0]
            return
        d = type_tab(x)
        if d and d != t and (est_anid(t) or est_anid(d)):          # (0.947 : flottant[] et flottant_64[] sont deux types)
            raise VtxError(f"ligne {l} : {quoi} attend un {dire_type(t)}, pas un {dire_type(d)}")
        n = 0 if d or t == "A:Z" or fin_z(t) else tableau_entiers(x)
        if n and not (x[0] == "appel" and (x[1] == "tableau" or x[1] == "__remplir" and t[-1] in "FL")) and not neuf(x):
            raise VtxError(f"ligne {l} : {quoi} attend un {dire_type(t)}, pas un entier{'[]' * n}")

    def neuf(x):
        """0.943 : une variable qui ne tient qu'un tableau neuf (« [] », tableau(n)) : la fonction ne dit pas ce qu'elle y range"""
        return x[0] == "var" and x[1] in neufs

    def attentes(x, rtype):
        # les places qui attendent un tableau : soit, =, retour, argument, champ, case, ajouter
        g = x[0]
        if g == "soit" and len(x) > 4 and est_tab(x[4]):
            meme_tab(x[4], x[2], x[3], f"« {x[1]} »")
            return x[:2] + (attendu(x[4], x[2]),) + x[3:]
        if g == "soit" and (len(x) < 5 or not x[4]) and x[2][0] == "appel" and x[2][1] == "tableau" and len(x[2][2]) == 1:
            k = FLT if x[1] in tabflot else case_flottante(tabn.get(x[1]))
            if k:
                return x[:2] + (attendu(tab_flottant(k), x[2]),) + x[3:]       # 0.943 : un tableau neuf de flottants : des 0.0
        if g == "soit" and (len(x) < 5 or not x[4]) and x[1] in souples and x[1] in tabn:
            return x[:2] + (attendu(tabn[x[1]], x[2]),) + x[3:]                 # 0.947 : [0.0; n], à la largeur de ce qu'on y range
        if g == "affecter":
            t = type_tab(("var", x[1]))
            if t:
                meme_tab(t, x[2], x[3], f"« {x[1]} »")
                return x[:2] + (attendu(t, x[2]),) + x[3:]
        if g == "retour" and est_tab(rtype) and x[1] is not None:
            return x[:1] + (attendu(rtype, x[1]),) + x[2:]
        if g == "construire":
            ts = montre["types"].get(x[1], {})
            for ch, v in x[2]:
                if est_tab(ts.get(ch)) and fin_plate(ts[ch]) in FINS_FLOTTANTES and tableau_ecrit(v) is not None:
                    meme_tab(ts[ch], v, x[4], f"le champ « {ch} »")
            return x[:2] + ([(ch, attendu(ts.get(ch), v)) for ch, v in x[2]],) + x[3:]
        if g == "ecrire_champ" and est_tab(type_champ(x)[0]):
            t = type_champ(x)[0]
            meme_tab(t, x[3], x[4], f"le champ « {x[2]} »")
            return x[:3] + (attendu(t, x[3]),) + x[4:]
        if g == "ecrire" and x[1] == 3:
            t = anid(adresse_poignee(x[2]))
            if est_anid(t) and est_tab(t[2:]):
                meme_tab(t[2:], x[3], x[4], "cette case")
                return x[:3] + (attendu(t[2:], x[3]),) + x[4:]
        if g == "appelv" and sig_cible(cible_de(x)) is not None:
            # 0.940 : les arguments d'une fonction en valeur : un tableau écrit prend le type attendu
            ps = sig_parts(sig_cible(cible_de(x)))[0]
            if len(x[2]) == len(ps):
                for i, (t, a) in enumerate(zip(ps, x[2])):
                    if est_tab(t):
                        meme_tab(t, a, x[3], f"l'argument {i + 1} de {nom_cible(cible_de(x))}")
                return x[:2] + ([attendu(t, a) for t, a in zip(ps, x[2])],) + x[3:]
        if g == "appel" and isinstance(x[1], str):
            if x[1] in ptab and len(x[2]) == len(ptab[x[1]]):
                for i, (t, a) in enumerate(zip(ptab[x[1]], x[2])):
                    if est_tab(t):
                        meme_tab(t, a, x[3], f"l'argument {i + 1} de {x[1]}")
                return x[:2] + ([attendu(t, a) for t, a in zip(ptab[x[1]], x[2])],) + x[3:]
            if x[1] in VECTEURS and x[1] in du_prelude:
                # 0.947 : produit_scalaire([1, 2, 3], v) : ces mots lisent des flottants ordinaires (avant, un entier[] y valait « inconnu »)
                args = list(x[2])
                for i, a in enumerate(args):
                    if type_tab(a) and not est_anid(type_tab(a)) or case_flottante(type_tab(a)) or tableau_entiers(a) == 1:
                        meme_tab("F", a, x[3], f"l'argument {i + 1} de {x[1]}")
                        args[i] = attendu("F", a)
                return x[:2] + (args,) + x[3:]
            if x[1] in ("concatener", "prolonger", "entrelacer", "zipper") and x[1] in du_prelude and len(x[2]) == 2:
                # 0.947 : prolonger(t, [1, 2]) : le second range ce que range le premier (avant, ses nombres se lisaient de travers)
                t = type_tab(x[2][0])
                if case_flottante(t):
                    meme_tab(t, x[2][1], x[3], f"l'argument 2 de {x[1]}")
                    return x[:2] + ([x[2][0], attendu(t, x[2][1])],) + x[3:]
                if case_flottante(type_tab(x[2][1])) and tableau_entiers(x[2][0]) and not neuf(x[2][0]) and x[2][0][1] != "tableau":
                    raise VtxError(f"ligne {x[3]} : l'argument 1 de {x[1]} est un entier[], l'autre un {dire_type(type_tab(x[2][1]))} : "
                                   f"ils rangent la même chose")
            if x[1] in ("ajouter", "inserer") and x[1] in du_prelude and len(x[2]) >= 2:
                t = anid(x[2][0])
                if est_anid(t) and est_tab(t[2:]):
                    meme_tab(t[2:], x[2][-1], x[3], x[1])
                    return x[:2] + (x[2][:-1] + [attendu(t[2:], x[2][-1])],) + x[3:]
        return x

    def type_champ(h):
        """0.940 : le type écrit du champ h (et combien de « [] » après « entier ») : celui de sa structure si on la connaît, sinon
        celui de tous les champs de ce nom ; (None, 0) : on ne sait pas"""
        st = type_ref(h[1])
        if st is not None and h[2] in montre["types"].get(st, {}):
            return montre["types"][st][h[2]], montre["tabe_champs"].get((st, h[2]), 0)
        ts = types_de.get(h[2], ())
        return next(iter(ts)) if len(ts) == 1 else (None, 0)

    def type_ref(h):
        """0.940 : la structure que désigne cette expression (construite, une variable, un champ, une case, un résultat) ; None sinon"""
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return None
        if h[0] == "type":
            return h[1][2:] if est_ref(h[1]) else None
        if h[0] in ("construire", "nouveau_de"):
            return h[1]
        if h[0] == "var":
            return refs.get(h[1])
        if h[0] == "appel" and isinstance(h[1], str):
            if h[1].startswith("__lire_ref:"):
                return h[1][11:]
            return rref.get(h[1])
        if h[0] in ("champ_ref", "champ") and len(h) >= 3 and isinstance(h[2], str):
            t = type_champ(h)[0]
            return t[2:] if est_ref(t) else None
        if h[0] == "appelv":
            return rendu(h)[2:] if est_ref(rendu(h)) else None
        p = poignee(h)
        return tableau_ref(p) if p is not None else None

    def type_enum(h):
        """0.940 : l'énumération de cette valeur (Outil.x, une variable, un champ, un résultat) ; None : un entier (comme enum_de)"""
        if isinstance(h, EnumNombre):
            return h.enum
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return None
        if h[0] == "var":
            return enumv.get(h[1])
        if h[0] == "appel" and isinstance(h[1], str):
            for debut in ("__de_", "__du_nom_"):
                if h[1].startswith(debut) and h[1][len(debut):] in montre["enums"]:
                    return h[1][len(debut):]
            if h[1] in montre["enum_fret"]:
                return montre["enum_fret"][h[1]]
        return montre["enum_champs"].get(h[2]) if h[0] == "champ_ref" else enum_tableau(h, type_enum)

    def literal_refs(e):
        # [Nom { … }, p] : un tableau écrit dont toutes les valeurs désignent la même structure (0.940 : construites ou non)
        nom = None
        while isinstance(e, tuple) and e and e[0] == "appel" and e[1] == "__remplir" and "__remplir" in du_prelude:
            v = type_ref(e[2][2])
            if v is None or (nom is not None and v != nom):
                return None
            nom = v
            e = e[2][0]
        return nom

    def tableau_ref(h):
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return None
        if est_tabref(anid(h)):
            return anid(h)[2:]
        if h[0] == "var":
            return tabref.get(h[1])
        if h[0] == "appel":
            return rtabref.get(h[1]) or literal_refs(h)
        if h[0] in ("champ_ref", "champ") and len(h) >= 3 and isinstance(h[2], str):
            t = type_champ(h)[0]
            return t[2:] if est_tabref(t) else None
        return rendu(h)[2:] if est_tabref(rendu(h)) else None

    def en_ref(nom, v, l=0):
        return ("appel", "__ranger_ref:" + nom, [v], ligne_de(v) or l)

    def en_refs_litteral(nom, x):
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir":
            return ("appel", "__remplir", [en_refs_litteral(nom, x[2][0]), x[2][1], en_ref(nom, x[2][2])], x[3])
        return x

    def literal_logique(e):
        # [a, b, c] avec au moins un logique écrit (vrai, faux, inconnu, variable) : un tableau de logiques
        while isinstance(e, tuple) and e and e[0] == "appel" and e[1] == "__remplir" and "__remplir" in du_prelude:
            if e[2][2][0] in ("blit", "qnombre") or nombre_de(e[2][2]) == "q":
                return True
            e = e[2][0]
        return False

    def tableau_logique(h):
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return False
        if anid(h) == "L":
            return True
        if h[0] == "var":
            return h[1] in tablog
        if h[0] == "appel":
            return h[1] in rtablog or literal_logique(h)
        return rendu(h) == "L"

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
        """[a, b, c] avec au moins un flottant : un tableau de flottants ; 0.947 : la lettre de ses cases : la plus grande largeur dite
        (un nombre écrit sans lettre prend celle des autres) ; None : autre chose"""
        ks = set()
        while isinstance(e, tuple) and e and e[0] == "appel" and e[1] == "__remplir" and "__remplir" in du_prelude:
            v = e[2][2]
            k = "libre" if nombre_libre(v) else nombre_de(v)      # 0.943 : aussi un flottant calculé ([x, 2 * x])
            if k == "libre" or k in FLOTTANTS:
                ks.add(k)
            e = e[2][0]
        return next((k for k in FLOTTANTS_LARGES if k in ks), FLT if ks else None)

    def tableau_flottant(h):
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return False
        if anid(h) == "F":
            return True
        if h[0] == "var":
            return h[1] in tabflot
        if h[0] == "appel":
            return h[1] in rtabflot or literal_flottant(h) == FLT
        return rendu(h) == "F"

    def tableau_entiers(h):
        """0.940 : un tableau d'entiers, à coup sûr : écrit ([1, 2]), neuf (tableau(n)), une copie, une variable qui en tient un, une
        case d'un tableau de tableaux ; rend combien ils sont les uns dans les autres (0 : pas un tableau)"""
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return 0
        if h[0] == "type":
            return h[1].count("[]")
        if h[0] == "var":
            return tabent.get(h[1], 0)
        if h[0] == "appel" and h[1] in rtabe:
            return rtabe[h[1]]
        if h[0] in ("champ_ref", "champ") and len(h) >= 3 and isinstance(h[2], str):
            return type_champ(h)[1]
        if h[0] == "appel" and h[1] in du_prelude:
            if h[1] == "cles" and (dico_de(h[2][0]) or "D")[0] == "N":
                return 1
            if h[1] == "__remplir":
                dedans, e = set(), h
                while isinstance(e, tuple) and e[0] == "appel" and e[1] == "__remplir":
                    dedans.add(tableau_entiers(e[2][2]))
                    e = e[2][0]
                return 1 + (dedans.pop() if len(dedans) == 1 else 0)
            return 1 if h[1] == "tableau" else 0
        if h[0] == "appelv":
            f = fonction_de_valeur(cible_de(h))
            return f.tabe_r if f is not None else 0
        p = poignee(h)
        return max(tableau_entiers(p) - 1, 0) if p is not None else 0

    def tab_montre(h):
        """0.940 : comment se montre ce tableau : la lettre de ses cases (e, t, f, q) et combien de tableaux les uns dans les
        autres ; ("st", Nom) : une structure ; ("ts", Nom, n) : un tableau de structures ; ("en", Outil) : une valeur d'une
        énumération ; None : une valeur ordinaire"""
        en = type_enum(h)
        if enum_case(en):
            return "te", en.replace("[]", ""), en.count("[]")      # 0.942 : un tableau d'une énumération
        t, p = anid(h), 1
        if t is not None and est_anid(t):
            while est_anid(t):
                t, p = t[2:], p + 1
            if t == "t":
                return "t", p - 1
            if est_tabref(t):
                return "ts", t[2:], p
            return {"F": ("f", p), "L": ("q", p), "e": ("e", p), "Z": ("e", p), "f": ("d", p - 1)}.get(t)
        if tableau_flottant(h):
            return "f", 1
        if tableau_de_textes(h):
            return "t", 1
        if tableau_logique(h):
            return "q", 1
        if tableau_ref(h):
            return "ts", tableau_ref(h), 1
        if tableau_entiers(h):
            return "e", tableau_entiers(h)
        if type_ref(h) is not None:
            return "st", type_ref(h)
        return ("en", type_enum(h)) if type_enum(h) is not None else None

    def montrer_dico(quoi, h, l):
        """0.943 : un dictionnaire se montre comme on l'écrirait : {"a": 1, "b": 2}"""
        d = dico_de(h)
        if d is None or "__texte_dico_e" not in du_prelude:
            return None
        t = {"?": "e", "t": "t", "x": "x", "f": "f" if FLT == "f" else "d", "q": "q"}.get(d[2:], "e" if d[2:] == "e" else "n")
        e = ("appel", "__texte_dico_" + t, [h, ("nombre", int(d[0] == "N"))], l)
        return e if quoi == "texte" else ("appel", f"__{quoi}_colle", [e], l)

    def montrer(quoi, h, l, m):
        """afficher, ecrire ou texte d'un tableau : la fonction du prélude qui le montre ; None sinon (m : tab_montre, regardé
        avant que ses cases écrites ne deviennent des bits)"""
        if m is None or "__texte_tab_e" not in du_prelude:
            return montrer_dico(quoi, h, l)
        if m[0] in ("st", "ts", "te"):
            nom = f"__texte_{m[0]}_{m[1]}"
            if nom not in a_montrer:
                a_montrer.append(nom)
            e = ("appel", nom, [h] + ([("nombre", m[2])] if m[0] != "st" else []) + [("nombre", MONTRE_PROFONDEUR)], l)
            return e if quoi == "texte" else ("appel", f"__{quoi}_colle", [e], l)
        if m[0] == "en":
            nom = "__nom_" + m[1]
            if nom not in a_montrer:
                a_montrer.append(nom)
            e = ("appel", nom, [h], l)
            return e if quoi == "texte" else ("appel", f"__{quoi}_t", [e], l)
        args = [h, ("nombre", m[1])]
        if quoi == "ecrire":
            return ("appel", "__ecrire_tab_" + m[0], [("nombre", 1)] + args, l)
        return ("appel", f"__{quoi}_tab_{m[0]}", args, l)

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
            if e[2][2][0] != "etiq" and not est_texte(e[2][2], courante[1]):
                return False                   # 0.938 : aussi un texte calculé ([nom + "!", "b"])
            vu = True
            e = e[2][0]
        return vu

    def tableau_de_textes(h):
        h = vue(h)
        if h[0] == "appel" and h[1] == "cles" and (dico_de(h[2][0]) or "D")[0] == "N":
            return False                       # 0.943 : les clés d'un dico_nombres() sont des nombres
        return ((h[0] == "var" and h[1] in tabtextes)
                or (h[0] == "appel" and h[1] in TABLEAUX_DE_TEXTES and h[1] in du_prelude)
                or literal_texte(h) or anid(h) == "A:t")

    def est_texte(e, env):
        e = vue(e)
        if not isinstance(e, tuple) or not e:
            return False
        g = e[0]
        if g == "type":
            return e[1] == "t"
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
            if e[1] == "__tranche" and e[2]:
                return est_texte(e[2][0], env)         # 0.943 : s[1..3]
            if e[1].startswith(("__nom_", "__texte_st_", "__texte_ts_", "__texte_te_", "__texte_tab_", "__texte_dico_")):
                return True                            # (« "a " + texte(o) » : ce que montrer a déjà écrit)
            return e[1] in rtexte
        if g in ("champ_ref", "champ") and len(e) >= 3 and isinstance(e[2], str):
            return type_champ(e)[0] == "t"
        if g == "bin" and e[1] == "+":
            return est_texte(e[2], env) or est_texte(e[3], env)
        return rendu(e) == "t"                 # 0.6x : l'appel d'une valeur de fonction dont le type dit qu'elle rend un texte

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

    def ajouts(x, acc):
        # 0.940 : les ajouter(t, x) et inserer(t, i, x) d'une fonction : (t, x)
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] in ("ajouter", "inserer") and len(x[2]) >= 2:
            acc.append((x[2][0], x[2][-1]))
        if isinstance(x, (list, tuple)):
            for y in x:
                if isinstance(y, (list, tuple)):
                    ajouts(y, acc)

    def nombre_de(h):
        """0.943 : la lettre du nombre que vaut cette expression (« x », « f », « w », « q ») ; None : un entier, un
        texte, un tableau, ou on ne sait pas. FLT : le flottant ordinaire"""
        h = vue(h)
        if not isinstance(h, tuple) or not h:
            return None
        g = h[0]
        if g in NOMBRES_ECRITS:
            return NOMBRES_ECRITS[g]
        if g == "type":
            return h[1] if h[1] in LETTRES_NOMBRES else None
        if g == "var":
            return numv.get(h[1])
        if g == "bin":
            if h[1] in ARITH:
                if nombre_libre(h[2]) != nombre_libre(h[3]):
                    return largeur_bin(h[2], h[3]) or FLT
                a, b = nombre_de(h[2]), nombre_de(h[3])
                if essai_[0] and (a is None and h[2][0] != "nombre" or b is None and h[3][0] != "nombre"):
                    doute_[0] = True              # (largeur_souple : l'autre peut être plus large)
                return next((t for t in ("x", "f", A_NAITRE, "w") if t in (a, b)), None)
            if isinstance(h[1], Signe) and h[1] in ("./", ".%"):
                a, b = nombre_de(h[2]), nombre_de(h[3])
                if not flottant_signe(h[1], a, b):
                    return None
                la, lb = nombre_libre(h[2]), nombre_libre(h[3])
                if la != lb:
                    k = b if la else a
                    if k is None and h[3 if la else 2][0] != "nombre":
                        doute_[0] = True
                    return k if k in FLOTTANTS else FLT
                return next(k for k in FLOTTANTS_LARGES if k in (a, b))
            return None
        if g == "non":
            return nombre_de(h[1])
        t = None
        if g == "appel" and isinstance(h[1], str):
            n = h[1]
            if (n in SURCHARGES and n not in siens_ or n in SIGNES_MOTS) and h[2]:
                # 0.947 : abs, min, max d'un flottant : le plus large
                ts = [nombre_de(a) for a in h[2]]
                ks = {largeur_mot(h, ts)} - {None} or set(ts)
                t = next((k for k in FLOTTANTS_LARGES if k in ks), None)
            elif n in par_nom:
                t = par_nom[n].rtype
                if n in du_prelude:
                    ts = [nombre_de(a) for a in h[2]]
                    a = largeur_mot(h, ts) or next((x for x in ts if x in GEN_ORDRE or x == A_NAITRE), None)
                    if a == A_NAITRE:             # (la version de 64 bits dit si elle rend un flottant)
                        v = par_nom.get(f"__{n}_f")
                        t = v.rtype if v is not None and v.rtype != "f" else A_NAITRE if v is not None or t == "f" else t
                    elif a is not None and f"__{n}_{a}" in par_nom:
                        t = par_nom[f"__{n}_{a}"].rtype
                    elif t == "f" and n != "__su_f":  # (0.950 : __su_f : le doute d'un flottant_64, qui le reste)
                        t = FLT
                        if any(x is None and a_[0] != "nombre" for x, a_ in zip(ts, h[2])):
                            doute_[0] = True      # sinus(x) : la largeur de x
            elif n in ("racine", "bits") and len(h[2]) == 1:
                t = nombre_de(h[2][0])
                if t is None and n == "racine" and h[2][0][0] != "nombre":
                    doute_[0] = True
                t = ("w" if t == "x" else None) if n == "bits" else t if t in FLOTTANTS else FLT
            elif n in ("logique", "comme_logique") or n in OPS_LOGIQUES and any(a[0] == "blit" or nombre_de(a) == "q" for a in h[2]):
                t = "q"
            elif n in RETOURS:
                t = RETOURS[n]
                if t == "f" and n in RENOMS_128 and n != "comme_flottant_64":
                    t = FLT
        elif g in ("champ_ref", "champ") and len(h) >= 3 and isinstance(h[2], str):
            t = type_champ(h)[0]
        elif g == "appelv":
            t = rendu(h)
        elif poignee(h) is not None:
            t = cases_flottantes(poignee(h)) or ("q" if tableau_logique(poignee(h)) else None)
        return t if t in LETTRES_NOMBRES else None

    def type_de(h, env):
        """0.943 : le type de cette expression, comme on l'écrirait (« t », « F », « r:Nom », « A:t », « D:t », « x »…) ; « e[] » : un
        tableau d'entiers ; None : un entier, ou on ne sait pas"""
        if est_texte(h, env):
            return "t"
        t = type_tab(h) or dico_de(h)
        if t is not None:
            return t
        if type_ref(h) is not None:
            return "r:" + type_ref(h)
        return nombre_de(h) or ("e" + "[]" * tableau_entiers(h) if tableau_entiers(h) else None)

    def commun(vs, env):
        """le type que toutes ces valeurs ont ; None : aucune, ou pas le même (0, nul, se tait devant une référence ; « [] » devant un
        tableau)"""
        pleins = [v for v in vs if not (v[0] == "appel" and v[1] == "tableau" and "tableau" in du_prelude)]
        if pleins and len(pleins) < len(vs):
            t = commun(pleins, env)
            return t if t is not None and (est_tab(t) or t[:2] == "e[") else None
        ts = {type_de(v, env) for v in vs}
        ks = {type_de(v, env) for v in vs if not nombre_libre(v) and v[0] != "nombre"}
        if ts & set(FLOTTANTS) and ks <= set(FLOTTANTS):
            # 0.947 : des flottants (et des entiers écrits, des nombres sans lettre) : la plus grande largeur dite
            return next((k for k in FLOTTANTS_LARGES if k in ks), FLT)
        if len(ts) == 2 and None in ts and est_ref(next(iter(ts - {None}))):
            ts = {type_de(v, env) for v in vs if v != ("nombre", 0)}
        return next(iter(ts)) if len(ts) == 1 else None

    def commun_neuf(nom, vs, env):
        """0.947 : ce que range un tableau neuf (ou un dictionnaire) : une valeur qui se calcule de lui (t[1] = t[0] * 2.0 ; u[1] = u[0]) n'en
        dit rien : on suppose ce que disent les autres, et on la relit. (Avant, il restait un tableau d'entiers, sans un mot.) Une fois
        tout le reste connu, un nombre entier rangé avec des flottants en devient un, comme dans [1.5, n]"""
        t = commun(vs, env)
        d = doute_[0]
        if t is not None and not d:
            return t
        connus, inconnus = [], []
        for v in vs:
            doute_[0] = False
            (inconnus if type_de(v, env) is None and v[0] != "nombre" or doute_[0] else connus).append(v)
        doute_[0] = False
        b = commun(connus, env) if connus and inconnus else None
        if b is None or b[:1] == "e" or doute_[0]:
            doute_[0] = d
            return t
        flo = b in FLOTTANTS
        table, valeur = (dicos, dicos[nom][:2] + (A_NAITRE if flo else b)) if nom in dicos else (tabref, b[2:]) if est_ref(b) \
            else (tabn, "A:" + (A_NAITRE if flo else b))
        if b == "q" and nom not in dicos:
            tablog.add(nom)
        else:
            garde, table[nom] = table.get(nom), valeur
        us = []
        for v in inconnus:
            doute_[0] = False
            us.append((type_de(v, env), doute_[0]))
        if b == "q" and nom not in dicos:
            tablog.discard(nom)
        elif garde is None:
            del table[nom]
        else:
            table[nom] = garde
        doute_[0] = any(x for _u, x in us)
        if not flo:
            return b if all(u == b for u, _x in us) else None
        if any(u not in FLOTTANTS for u, _x in us) and not permis_[0]:
            saute_[0] = True
            return None
        if any(u is not None and u not in FLOTTANTS and u not in LETTRES_NOMBRES for u, _x in us):
            return None
        ks = {u for u, x in us if u in FLOTTANTS and u != A_NAITRE} | {type_de(v, env) for v in connus if not nombre_libre(v) and v[0] != "nombre"}
        return next((k for k in FLOTTANTS_LARGES if k in ks), FLT)

    def sous_type(t):
        """le type d'une case d'un tableau de type t"""
        return {"F": FLT, "L": "q"}.get(t) or ("r:" + t[2:] if est_tabref(t) else t[2:])

    def sorte(v, env, sur):
        """« t », « e » (un nombre, quel qu'il soit), le type d'un tableau, d'une structure, d'un dictionnaire ; None : on ne sait pas"""
        if v is None or v == ("nombre", 0) or v[0] == "appel" and v[1] == "tableau" and v[1] in du_prelude:
            return None
        t = type_de(v, env)
        return ("e" if sur(v) else None) if t is None else None if t == "q" else "e" if t in LETTRES_NOMBRES else t[:2] if est_dico(t) else t

    def certain(h, env, sur):
        """un tableau d'entiers à coup sûr : écrit, et qui commence par un nombre"""
        return h[0] == "appel" and h[1] == "__remplir" and h[1] in du_prelude and sur(h[2][2]) or h[0] == "var" and h[1] in rempli_de_nombres

    def pas_ca(t, v, env, sur):
        """v n'est pas ce que l'on attend (un type t) : ce qu'il est ; None : c'est cela, ou on ne sait pas"""
        if fin_plate(t) in FINS_FLOTTANTES and est_tab(t) and v is not None and tableau_ecrit(v) is not None \
                and (type_tab(v) is None or fin_plate(type_tab(v)) in FINS_FLOTTANTES):
            return None                               # 0.947 : [1.5, 2] : à la largeur attendue (meme_tab regarde ses cases)
        k = sorte(v, env, sur)
        if k is None or est_ref(k) or est_ref(t):
            return None
        tableau = lambda u: est_tab(u) or u[:2] == "e["
        if t == "t":
            va = k == "t"
        elif t in ("e", "l", "z") or t in LETTRES_NOMBRES:
            va = k == "e"
        elif t == "T":
            va = tableau(k)
        elif t == "L":
            va = tableau(k) or k == "t"
        elif est_dico(t):
            va = k == t[:2]
        elif not tableau(t):
            return None
        else:
            va = tableau(k) and (k == t or t[:2] == "e[" or k[:2] == "e["
                                 and not (v[0] == "appel" and v[1] == "__remplir" and v[1] in du_prelude and sur(v[2][2])))
        return None if va else "un nombre" if k == "e" else "un " + dire_rendu(k)

    def nombre_demande(x, env, sur):
        """0.950 : ce qui se demande (x, à gauche de « sinon ») est un nombre à coup sûr"""
        if x[0] == "appel" and x[1] == "__su_fin":
            x = x[2][1][2][0]
        elif x[0] == "appel" and x[1] in par_nom and x[1] not in du_prelude:
            return par_nom[x[1]].rtype == "e" and x[1] not in rtabe           # (une fonction « : entier? »)

        def nb(e):
            if e[0] == "bin" and e[1] == "+":
                return nb(e[2]) and nb(e[3])
            if e[0] == "appel" and e[1] in du_prelude:
                if e[1] == "__case_s" or e[1] in SU_VIDES:
                    h = e[2][0][2][0] if e[1] != "__case_s" and e[2][0][:2] == ("appel", "__vide_s") else e[2][0]
                    return certain(h, env, sur)
                if e[1] in ("__nombre_s", "__car_s", "__rang_s"):
                    return True
            return sur(e)
        return nb(x)

    def mal_place(f, x, env, sur):
        """0.943 : les valeurs qui ne sont pas à leur place : (la ligne, None si l'expression la dit ; ce qu'on en dit)"""
        r = []
        g = x[0]
        if g == "appel" and x[1] in par_nom and x[1] not in du_prelude:
            h = par_nom[x[1]]
            if h.libre and len(x[2]) == len(h.ptypes):
                for p, t, a, l_ in zip(h.params, h.ptypes, x[2], h.libre[0]):
                    t = "e" + "[]" * h.tabe[p] if p in h.tabe else t
                    if est_sig(t) or p in h.enum_v or t == "e" and l_:
                        continue
                    k = pas_ca(t, a, env, sur)
                    if k is None or t == "t" and sur(a) or t == "e" and k == "un texte" or (est_tab(t) or t[:2] == "e[") and k[-2:] == "[]":
                        continue                      # (dit ailleurs)
                    r.append((x[3], f"« {lisible(sans_version(x[1]))} » attend {'un nombre' if t == 'e' or t in LETTRES_NOMBRES else 'un ' + dire_rendu(t)} "
                                    f"(son paramètre « {p} ») : il ne reçoit pas {k}"))
        elif g == "appel" and x[1] == "__borne":
            k = pas_ca("e", x[2][0], env, sur)
            if k is not None:
                r.append((x[3], f"une case se désigne par un nombre : pas par {k}"))
        elif g == "appel" and x[1] == "__ou_sinon":
            # 0.950 : les deux côtés de « sinon » sont de la même sorte
            a, b = sorte(x[2][0], env, sur) or ("e" if nombre_demande(x[2][0], env, sur) else None), sorte(x[2][1], env, sur)
            tableau = lambda u: est_tab(u) or u[:2] == "e["
            if a is not None and b is not None and a != b and not est_ref(a) and not est_ref(b) and not (tableau(a) and tableau(b)):
                dit = lambda k: "un nombre" if k == "e" else "un " + dire_rendu(k)
                r.append((x[3], f"« sinon » donne {dit(b)} à la place d'{dit(a)} : une seule sorte de valeurs (« … ? {{ vrai(v) : … autre : … }} » "
                                f"répond à chaque cas)"))
        elif g == "appel" and (x[1] in du_prelude or x[1] == "racine"):
            cs = SIGNE_DE.get(x[1])
            if cs is None and x[1] in par_nom:
                cs = ["t" if t == "t" else "n" if t in LETTRES_NOMBRES and t != "q" else "x" for t in par_nom[x[1]].ptypes]
            for c, a in zip(cs or (), x[2]):
                if c == "x":
                    # contient(t, x) : ce que range le tableau
                    t = type_de(x[2][0], env)
                    if x[1] in ("contient", "indice", "combien", "chercher_dernier", "recherche_dichotomique") and t is not None \
                            and (t == "A:t" and sorte(a, env, sur) == "e" or t == "e[]" and sorte(a, env, sur) == "t" and certain(x[2][0], env, sur)):
                        r.append((x[3], f"« {x[1]} » cherche {'un nombre' if t == 'A:t' else 'un texte'} dans un {dire_rendu(t)}"))
                    continue
                if c == "T" and x[1] in ("joindre", "assembler") and type_de(a, env) == "e[]" and certain(a, env, sur):
                    r.append((x[3], "« joindre » attend des textes : il ne reçoit pas un entier[] (transformer(t, fonction(x) { retour texte(x); }) les écrit)"))
                    continue
                if c == "D":
                    k = sorte(a, env, sur)
                    k = None if k is None or est_dico(k) or est_ref(k) else "un nombre" if k == "e" else "un " + dire_rendu(k)
                elif c == "c":
                    d = dico_de(x[2][0])
                    if d is None:
                        continue
                    k = pas_ca("t" if d[0] == "D" else "e", a, env, sur)
                    if k is not None:
                        r.append((x[3], f"une clé de ce dictionnaire est {'un texte' if d[0] == 'D' else 'un nombre'} : elle n'est pas {k}"
                                  + (" (dico_nombres() a des nombres pour clés)" if d[0] == "D" and k == "un nombre" else "")))
                    continue
                else:
                    k = pas_ca("e" if c == "n" else c, a, env, sur)
                if k is not None:
                    aide = SIGNE_AIDE.get(x[1]) if k == "un texte" else None
                    r.append((x[3], f"« {x[1]} » attend {SIGNE_DIT[c]} : il ne reçoit pas {k}" + (f" ({aide})" if aide else "")))
        elif g in ("construire", "ecrire_champ"):
            for st, c, v in [(x[1], c, v) for c, v in x[2]] if g == "construire" else [(type_ref(x[1]), x[2], x[3])]:
                t = montre["types"].get(st, {}).get(c) if st is not None else None
                if t is None or (st, c) in montre.get("champs_libres", ()) or est_sig(t) or c in montre["enum_champs"].get(st, {}):
                    continue
                n = montre["tabe_champs"].get((st, c), 0)
                if t == "e" and not n:
                    continue                          # (« nom: entier » : l'adresse d'un texte y va aussi)
                k = pas_ca("e" + "[]" * n if n else t, v, env, sur)
                if k is not None:
                    r.append((x[4], f"le champ « {c} » de {lisible(st)} est {'un nombre' if t in LETTRES_NOMBRES else 'un ' + dire_rendu('e' + '[]' * n if n else t)} : "
                                    f"il ne reçoit pas {k}"))
        elif g == "bin" and x[1] in ("-", "*", "/", "%", "+", "==", "!=", "<", "<=", ">", ">="):
            a, b = sorte(x[2], env, sur), sorte(x[3], env, sur)
            tableau = lambda u: u is not None and (est_tab(u) or u[:2] == "e[" or est_dico(u))
            if x[1] in ("-", "*", "/", "%"):
                if x[1] == "-" and (a == "t" or b == "t"):
                    r.append((None, "« - » ne s'applique pas à un texte"))
                elif tableau(a) or tableau(b):
                    r.append((None, f"« {x[1]} » ne s'applique pas à un {dire_rendu(a if tableau(a) else b)}"))
            elif x[1] == "+":
                if tableau(a) and tableau(b):
                    r.append((None, f"« + » ne s'applique pas à un {dire_rendu(a)} (concatener(a, b) met deux tableaux bout à bout)"))
            elif tableau(a) and tableau(b) and x[1] in ("==", "!="):
                r.append((None, f"« {x[1]} » ne compare pas encore deux tableaux, case par case (comparez leurs longueurs, puis leurs cases)"))
            elif a == "t" and tableau(b) or b == "t" and tableau(a):
                r.append((None, f"un texte ne se compare pas à un {dire_rendu(b if a == 't' else a)}"))
        if g in ("lire", "ecrire") and x[1] == 3 and adresse_poignee(x[2]) is not None:
            k = pas_ca("L", adresse_poignee(x[2]), env, sur)
            if g == "ecrire" and sorte(adresse_poignee(x[2]), env, sur) == "t":
                r.append((x[4], "une lettre d'un texte ne se change pas ainsi : fabriquez un texte neuf (remplacer, t[..i] + \"z\" + t[i + 1..])"))
            elif x[2][3][0] != "appel" and pas_ca("e", x[2][3], env, sur) is not None:
                r.append((None, f"une case se désigne par un nombre : pas par {pas_ca('e', x[2][3], env, sur)}"))
            elif k is not None:
                r.append((x[4] if g == "ecrire" else None, f"« t[i] » lit un texte ou un tableau : pas {k}"))
        cond = [x[1]] if g in ("si", "tantque", "non_log") else [x[2], x[3]] if g == "bin" and x[1] in ("&&", "||") else []
        for c in cond:
            k = sorte(c, env, sur)
            if k is not None and k != "e" and not est_ref(k):
                r.append((None, f"une condition n'est pas un {dire_rendu(k)} (comparez-le : t != nul, longueur(t) > 0)"))
        return r

    def mal_range(f, x, env, sur, liste):
        """0.943 : ce qui n'a pas sa place dans ce tableau, ce dictionnaire : (la ligne, ce qu'on en dit) ; None : rien à dire"""
        nul = ("nombre", 0)
        tableau = lambda u: est_tab(u) or u[:2] == "e["
        if x[0] == "appel" and x[1] == "__remplir" and x[1] in du_prelude:
            # ["un", 2] : un texte écrit et un nombre dans le même tableau ([etat, pourquoi], deux variables : un uplet d'avant, laissé)
            y, vs = x, []
            while y[0] == "appel" and y[1] == "__remplir":
                vs.append(y[2][2])
                y = y[2][0]
            t = next((v for v in vs if v[0] == "etiq"), None)
            n = next((v for v in vs if sur(v) and v != nul or nombre_de(v)), None)
            return (x[3], "un texte et un nombre dans le même tableau : il range une seule sorte de valeurs (une structure en range plusieurs)") \
                if t is not None and n is not None else None
        if x[0] == "appel" and x[1] in ("ajouter", "inserer", "ranger") and x[1] in du_prelude and len(x[2]) >= 2:
            h, v, l = x[2][0], x[2][-1], x[3]
        elif x[0] == "ecrire" and x[1] == 3 and adresse_poignee(x[2]) is not None:
            h, v, l = adresse_poignee(x[2]), x[3], x[4]
        else:
            return None
        if v == nul or h[0] == "appel" and h[1] == "trouver" and x[1] == "ranger":
            return None
        t = type_de(h, env)
        if t is None or est_tabref(t) or t == "t" or est_ref(t) or t in LETTRES_NOMBRES:
            return None
        if est_dico(t):
            c = t[2:]
            if c == "?":
                return None
        elif t[:2] == "e[":
            # (« [] », tableau(n) : on ne sait pas toujours ce qu'il range ; un tableau écrit, un type écrit : si)
            if h[0] == "var" and not (h[1] in f.tabe and not (h[1] in f.params and f.libre and f.libre[0][f.params.index(h[1])])
                                      or any(st[1] == h[1] and st[2][0] == "appel" and st[2][1] == "__remplir"
                                             and (sur(st[2][2][2]) or tableau(type_de(st[2][2][2], env) or "")) for st in liste)):
                return None
            c = t[:-2]
        else:
            c = sous_type(t)
        tv = type_de(v, env) or ("e" if sur(v) else None)
        if tv is None or tv == c or tv[:2] == "e[" and tableau(c):
            return None
        if c == "e" and tv != "t" and not tableau(tv) or c in LETTRES_NOMBRES and tv != "t" and not tableau(tv) and not est_ref(tv) and not est_dico(tv):
            return None
        d = f"{'dico' if t[0] == 'D' else 'dico_nombres'}[{dire_rendu(c)}]" if est_dico(t) else dire_rendu(t)
        return l, f"un {d} ne range pas un {dire_rendu(tv)}" + (" (texte(n) écrit un nombre en texte)" if c == "t" and (tv == "e" or tv in LETTRES_NOMBRES)
                                                               else " (nombre(t) lit un nombre écrit dans un texte)" if c == "e" and tv == "t" else "")

    def affectations(x, acc):
        if isinstance(x, tuple) and x and x[0] == "affecter":
            acc.append((x[1], x[2]))
        if isinstance(x, (list, tuple)) and not isinstance(x, EnumNombre):
            for y in x:
                if isinstance(y, (list, tuple)):
                    affectations(y, acc)

    def rangements(x, acc):
        # 0.943 : ce qu'une fonction range dans ses variables : ajouter(t, x), inserer(t, i, x), t[i] = x, ranger(d, c, x)
        if isinstance(x, tuple) and x:
            if x[0] == "appel" and x[1] in ("ajouter", "inserer", "ranger") and len(x[2]) >= 2 and x[2][0][0] == "var":
                acc.append((x[2][0][1], x[2][-1], x[3]))
            elif x[0] == "appel" and x[1] in ("ajouter", "inserer") and len(x[2]) >= 2:
                # ajouter(t[i], x), ajouter(trouver(d, c), x) : t (d) range des tableaux de ce qu'est x
                h = x[2][0]
                h = h[2][0] if h[0] == "appel" and h[1] == "trouver" and h[2] else adresse_poignee(h[2]) if h[0] == "lire" and h[1] == 3 else None
                if h is not None and h[0] == "var":
                    acc.append((h[1], liste_de(x[2][-1], x[3]), x[3]))
            elif x[0] == "appel" and x[1] in par_nom and x[1] not in du_prelude and len(x[2]) == len(par_nom[x[1]].ptypes):
                acc += [(a[1], ("type", sous_type(t)), x[3]) for a, t in zip(x[2], par_nom[x[1]].ptypes) if a[0] == "var" and est_tab(t)]
            elif x[0] == "ecrire" and x[1] == 3 and (adresse_poignee(x[2]) or ("", 0))[0] == "var":
                acc.append((adresse_poignee(x[2])[1], x[3], x[4]))
        if isinstance(x, (list, tuple)) and not isinstance(x, EnumNombre):
            for y in x:
                if isinstance(y, (list, tuple)):
                    rangements(y, acc)

    def vers_texte(e, env, m=None):
        return e if est_texte(e, env) else montrer("texte", e, ligne_de(e), m) or ("appel", "texte", [e], ligne_de(e))

    def en_mot(t, v, l):
        """0.943 : une valeur de type t, là où la bibliothèque range un mot (un dictionnaire, le départ de plier)"""
        if t in FLOTTANTS:
            return ranger_flottant(t, v, l)
        if t == "q":
            return en_code(v)
        return en_ref(t[2:], v, l) if est_ref(t) else attendu(t, v)

    def en_valeur(t, x):
        """0.943 : ce mot, lu comme une valeur de type t"""
        if t in FLOTTANTS:
            return lire_flottant(t, x, x[3])
        if t == "q":
            return ("appel", "comme_logique", [x], x[3])
        return ("appel", "__lire_ref:" + t[2:], [x], x[3]) if est_ref(t) else x

    def rw(x, env):
        if versions:
            x = version_de(x)
        if isinstance(x, tuple) and x and isinstance(x[0], str):
            x = attentes(a_sa_largeur(x), courante[0])
            if x[0] == "appel" and x[1] == "__remplir" and id(x) not in faits and est_anid(anid(x)) and anid(x) != "A:t":
                if fin_plate(anid(x)) in FINS_FLOTTANTES:
                    meme_tab(anid(x), x, x[3], "cette case")
                x = attendu(anid(x), x)
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir" and literal_flottant(x) == FLT:
            # un littéral de flottants : chaque valeur rangée par ses bits (les entiers écrits deviennent des flottants)
            x = en_bits_litteral(x)
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir" and literal_logique(x):
            # un littéral de logiques : chaque valeur rangée par son code
            x = en_codes_litteral(x)
        if isinstance(x, tuple) and x and x[0] == "appel" and x[1] == "__remplir" and literal_refs(x):
            # 0.933 : un littéral de structures : chaque valeur passe par __ranger_ref
            x = en_refs_litteral(literal_refs(x), x)
        if isinstance(x, list):
            r = []
            for y in x:
                mt = []
                if isinstance(y, tuple) and y and y[0] == "expr" and y[1][0] == "appel" and y[1][1] in ("afficher", "ecrire"):
                    mt = [tab_montre(a) for a in y[1][2]]
                y = rw(y, env)
                # 0.943 : afficher() : une ligne vide
                if (isinstance(y, tuple) and y[0] == "expr" and y[1][0] == "appel" and y[1][1] == "afficher"
                        and not y[1][2] and "afficher" in du_prelude):
                    r.append(("expr", ("appel", "ecrire_car", [("nombre", 1), ("nombre", 10)], y[1][3]), y[2]))
                    continue
                # afficher(a, b, c) : écrire a, une espace, b, une espace, puis afficher c (avec le retour à la ligne)
                # (0.943 : ecrire(a, b, c) : de même, sans le retour à la ligne)
                if (isinstance(y, tuple) and y[0] == "expr" and y[1][0] == "appel" and y[1][1] in ("afficher", "ecrire")
                        and len(y[1][2]) >= 2 and y[1][1] in du_prelude):
                    mot = y[1][1]
                    args, l = y[1][2], y[1][3]
                    for a, m in zip(args[:-1], mt):
                        r.append(("expr", montrer("ecrire", a, l, m) or ("appel", "__ecrire_t" if est_texte(a, env) else "ecrire", [a], l), y[2]))
                        r.append(("expr", ("appel", "ecrire_car", [("nombre", 1), ("nombre", 32)], l), y[2]))
                    der = args[-1]
                    r.append(("expr", montrer(mot, der, l, mt[-1]) or ("appel", f"__{mot}_t" if est_texte(der, env) else mot, [der], l), y[2]))
                    continue
                r.append(y)
            return r
        if not isinstance(x, tuple) or not x:
            return x
        mt = [None, None]
        if x[0] == "bin" and x[1] == "+":
            mt = [tab_montre(x[2]), tab_montre(x[3])]
        elif x[0] == "appel" and x[1] in ("afficher", "ecrire", "texte") and len(x[2]) == 1:
            mt = [tab_montre(x[2][0]), None]
        # 0.943 : le tableau d'un mot de la bibliothèque, d'une case : regardé avant que ses cases écrites ne deviennent des bits
        a0 = x[2][0] if x[0] == "appel" and isinstance(x[1], str) and x[1] in du_prelude and x[2] else None
        b0 = x[2][1] if x[0] == "appel" and x[1] == "__ou_sinon" else None
        a_su = x[2][-1] if a0 is not None else None
        h = poignee(x)
        kh = cases_flottantes(h) if h is not None else None
        if x[0] == "appel" and isinstance(x[1], str) and x[1].startswith("__en_bits:"):
            return ranger_flottant(x[1][-1], rw(x[2][0], env), x[3])
        x = tuple(rw(y, env) if isinstance(y, (list, tuple)) else y for y in x)
        g = x[0]
        # 0.943 : s[i], une lettre d'un texte (son code, comme car) ; s[a..b], un morceau du texte
        if h is not None and est_texte(h, env):
            i = x[2][3]
            if i[0] == "appel" and i[1] in ("__borne", "__borne_b"):
                return ("appel", "__car_t", [h, i[2][0], ("nombre", lieu_mot(i[3]))], i[3])
            return ("appel", "car", [h, i], ligne_de(x))
        if g == "appel" and x[1] == "__borne_b" and est_texte(x[2][1], env):
            return x[:1] + ("__borne_bt",) + x[2:]      # (« tracer; » : la place est regardée avant)
        if g == "ecrire" and x[1] == 3 and adresse_poignee(x[2]) is not None and est_texte(adresse_poignee(x[2]), env):
            raise VtxError(f"ligne {x[4]} : une lettre d'un texte ne se change pas ainsi : fabriquez un texte neuf (remplacer, "
                           f"s[0..2] + \"…\")")
        if g == "appel" and x[1] == "__tranche" and est_texte(a0, env):
            return ("appel", "sous_texte", x[2], x[3])
        # 0.943 : les dictionnaires : une valeur y entre et en sort selon ce qu'il range
        if g == "appel" and x[1] in ("ranger", "trouver", "__trouver_s") and x[1] in du_prelude and len(x[2]) == 3 - (x[1] != "ranger"):
            t = (dico_de(a0) or "D:?")[2:]
            if x[1] != "ranger":
                return en_valeur(t, x)
            if t not in ("?", "t") and t[:1] != "e":
                k = x[2][1]
                if est_texte(k, env) and "__texte_tas" in du_prelude:
                    k = ("appel", "__texte_tas", [k], x[3])
                return x[:2] + ([x[2][0], k, en_mot(t, x[2][2], x[3])],) + x[3:]
        # les tableaux de flottants : lus comme flottants, écrits par leurs bits
        if kh:
            return lire_flottant(kh, x, ligne_de(x))
        ke = cases_flottantes(adresse_poignee(x[2])) if g == "ecrire" and x[1] == 3 and adresse_poignee(x[2]) is not None else None
        if ke:
            return x[:3] + (ranger_flottant(ke, x[3], x[4]),) + x[4:]
        ka = cases_flottantes(a0) if a0 is not None else None
        if ka:
            if x[1] in BIBLIO_VALEUR and len(x[2]) >= 2:
                return ("appel", x[1], x[2][:-1] + [ranger_flottant(ka, x[2][-1], x[3])], x[3])
            if x[1] in BIBLIO_F and len(x[2]) == 1:
                return ("appel", biblio_f(x[1], ka), x[2], x[3])
            if BIBLIO.get(x[1]) == "case" and x[1] != "aplatir":
                return lire_flottant(ka, x, x[3])
        if g == "soit" and len(x) > 5 and x[4] in FLOTTANTS and x[2][0] == "appel" and x[2][1] in ("comme_flottant", "comme_flottant_petuar") \
                and x[2][2][0][0] == "appel" and x[2][2][0][1] in ("comme_flottant", "comme_flottant_64"):
            return x[:2] + (x[2][2][0],) + x[3:]       # 0.947 : pour x: flottant_64 dans t : la case se lit déjà comme un flottant
        # 0.940 : une fonction sans nom qui prend par valeur une structure (la variable d'une boucle)
        if g == "appel" and x[1] == "__fermer_v_e" and type_ref(x[2][2]) is not None:
            return x[:2] + (x[2][:2] + [en_ref(type_ref(x[2][2]), x[2][2])],) + x[3:]
        # 0.933 : les tableaux de structures : lus comme des Nom, et seul un Nom y entre
        if h is not None and tableau_ref(h):
            return ("appel", "__lire_ref:" + tableau_ref(h), [x], ligne_de(x))
        if g == "ecrire" and x[1] == 3 and tableau_ref(adresse_poignee(x[2])):
            return x[:3] + (en_ref(tableau_ref(adresse_poignee(x[2])), x[3]),) + x[4:]
        if g == "appel" and x[1] in ptabref and len(x[2]) == len(ptabref[x[1]]):
            # 0.933 : un tableau de structures passé à une fonction qui attend un tableau d'une autre structure
            for a_, n_ in zip(x[2], ptabref[x[1]]):
                if n_ and tableau_ref(a_) and tableau_ref(a_) != n_:
                    raise VtxError(f"ligne {x[3]} : « {x[1]} » attend un tableau de {n_}, pas un tableau de "
                                   f"{tableau_ref(a_)}")
        if a0 is not None and tableau_ref(a0):
            nr = tableau_ref(a0)
            if x[1] in ("ajouter", "inserer", "indice", "contient") and len(x[2]) >= 2:
                return ("appel", x[1], x[2][:-1] + [en_ref(nr, x[2][-1])], x[3])
            if x[1] in BIBLIO_F:
                raise VtxError(f"ligne {x[3]} : « {x[1]} » ne s'applique pas à un tableau de {nr}"
                               + (" (trier_par le trie par une clé)" if x[1].startswith("trier") else ""))
            if BIBLIO.get(x[1]) == "case" and x[1] != "aplatir":
                return ("appel", "__lire_ref:" + nr, [x], x[3])
        # 0.938 : les tableaux de textes : cherchés et triés par ce qu'ils disent
        if a0 is not None and (x[1] in BIBLIO_T or x[1] in BIBLIO_PAS_T) and tableau_de_textes(a0):
            if x[1] in BIBLIO_PAS_T:
                raise VtxError(f"ligne {x[3]} : « {x[1]} » ne s'applique pas à un tableau de textes{BIBLIO_PAS_T[x[1]]}")
            if len(x[2]) == 1 or (len(x[2]) == 2 and est_texte(x[2][1], env)):
                return ("appel", f"__{x[1]}_t", x[2], x[3])
        if g == "appel" and x[1] in BIBLIO_FONCTION and x[1] in du_prelude and len(x[2]) >= 2:
            f_, n_ = fonction_de_valeur(x[2][1]), len(BIBLIO_FONCTION[x[1]])
            if f_ is not None and len(f_.params) != n_:
                raise VtxError(f"ligne {x[3]} : « {x[1]} » donne {n_} valeur{'s' * (n_ > 1)} à sa fonction, qui en attend {len(f_.params)}"
                               + (" (trier_avec compare deux cases)" if x[1] == "trier_par" else ""))
        # 0.943 : f(x) sinon 7 (une fonction à état), trouver(d, c) sinon 7
        if g == "appel" and x[1] == "__ou_sinon" and a0 is not None:      # (a0 : le prélude est là)
            t = type_de(a0, env) or type_de(b0, env)
            v = en_mot(t, x[2][1], x[3]) if t is not None else x[2][1]
            if a0[0] == "appel" and a0[1] == "trouver" and "trouver" in du_prelude:
                while x[2][0][1] != "trouver":
                    x = x[:2] + ([x[2][0][2][0]],) + x[3:]
                r = ("appel", "__trouver_ou", x[2][0][2] + [v], x[3])
            else:
                r = ("appel", "__ou_sinon", [x[2][0] if t is None or t in ("t",) or est_tab(t) else en_mot(t, x[2][0], x[3]), v], x[3])
            return r if t is None or t == "t" or est_tab(t) else en_valeur(t, r)
        # 0.950 : les erreurs en quatre valeurs (Demande) : le doute selon ce qu'est la valeur ; ce qui la laisse passer garde son type
        if g == "appel" and x[1] in ("__doute", "__doute_seul") and x[1] in du_prelude:
            t = type_de(a0, env)
            if t in FLOTTANTS:
                return ("appel", "__su_f" if t in ("f", A_NAITRE) and FLT != "x" or t == "f" else "__su_x", x[2], x[3])
            if t == "q":
                return ("appel", "__su_q", x[2], x[3])
            if t is not None and t[:1] != "e" and t not in LETTRES_NOMBRES or t is not None and t[:2] == "e[":
                return en_valeur(t, ("appel", "__su_r", [en_mot(t, x[2][0], x[3])], x[3]))
            if x[1] == "__doute_seul":
                raise VtxError(f"ligne {x[3]} : rien ne peut manquer ici : « sinon » (ou « vrai(v) ») suit une case, une division, "
                               f"nombre(…), trouver(…), un fichier, un flottant, une référence, ou une fonction « : T? »")
            return x[2][0]
        if g == "appel" and x[1] == "__plein_s" and x[1] in du_prelude:
            t = type_de(a0, env)
            if t == "t":
                return ("appel", "__plein_t", x[2], x[3])
            if t is not None and est_ref(t):
                x = ("appel", "__ref_s", x[2], x[3])
            elif t is None or not est_tab(t) and t[:2] != "e[":
                return x[2][0]
        if g == "appel" and x[1] in ("__ref_s", "__etat_s", "__su_fin") and x[1] in du_prelude:
            t = type_de(a_su, env)
            if x[1] == "__ref_s" and not (t is not None and est_ref(t)):
                return x[2][0]
            if t is not None and t not in ("t", "e") and not est_tab(t) and t[:2] != "e[":
                return en_valeur(t, ("appel", x[1], x[2][:-1] + [en_mot(t, x[2][-1], x[3])], x[3]))
            return x
        if g == "appel" and x[1] == "__div_s" and x[1] in du_prelude and nombre_de(a0) in FLOTTANTS:
            return x[2][0]                        # (la division de deux flottants dit son doute elle-même)
        if g == "appel" and x[1] == "__case_s" and x[1] in du_prelude and est_texte(a0, env):
            return ("appel", "__car_s", x[2], x[3])
        # 0.943 : trier par une clé : un flottant, un texte
        if g == "appel" and x[1] == "trier_par" and x[1] in du_prelude and len(x[2]) == 2:
            t = rendu(("appelv", x[2][1], [], x[3]))
            if t == "t" or t in FLOTTANTS:
                return ("appel", "__trier_par_t" if t == "t" else biblio_f("trier_par", t), x[2], x[3])
        # 0.943 : plier : ce qui est plié est ce que rend la fonction
        if g == "appel" and x[1] == "plier" and x[1] in du_prelude and len(x[2]) == 3:
            t = rendu(("appelv", x[2][1], [], x[3]))
            if t is not None:
                return en_valeur(t, x[:2] + (x[2][:2] + [en_mot(t, x[2][2], x[3])],) + x[3:])
        # les tableaux de logiques : lus comme logiques, écrits par leurs codes
        if h is not None and tableau_logique(h):
            return ("appel", "comme_logique", [x], ligne_de(x))
        if g == "ecrire" and x[1] == 3 and tableau_logique(adresse_poignee(x[2])):
            return x[:3] + (en_code(x[3]),) + x[4:]
        if a0 is not None and tableau_logique(a0):
            if x[1] in ("ajouter", "inserer", "indice", "contient") and len(x[2]) >= 2:
                return ("appel", x[1], x[2][:-1] + [en_code(x[2][-1])], x[3])
            if BIBLIO.get(x[1]) == "case" and x[1] != "aplatir":
                return ("appel", "comme_logique", [x], x[3])
        if g == "bin" and x[1] == "+" and (est_texte(x[2], env) or est_texte(x[3], env)):
            return ("appel", "__texte_plus", [vers_texte(x[2], env, mt[0]), vers_texte(x[3], env, mt[1])], ligne_de(x))
        if g == "bin" and x[1] in ("==", "!=") and est_texte(x[2], env) and est_texte(x[3], env):
            c = ("appel", "texte_egal", [x[2], x[3]], ligne_de(x))
            return c if x[1] == "==" else ("bin", "==", c, ("nombre", 0))
        if g == "bin" and x[1] in ("<", "<=", ">", ">=") and est_texte(x[2], env) and est_texte(x[3], env):
            # 0.943 : l'ordre des textes : celui du dictionnaire (comparer_textes : -1, 0 ou 1)
            return ("bin", "." + x[1], ("appel", "comparer_textes", [x[2], x[3]], ligne_de(x)), ("nombre", 0))
        if g == "appel" and len(x[2]) == 1 and x[1] in ("afficher", "ecrire", "texte") and x[1] in du_prelude \
                and montrer(x[1], x[2][0], x[3], mt[0]) is not None:
            return montrer(x[1], x[2][0], x[3], mt[0])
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

    ensembles, boites = (tabtextes, tabflot, tablog), {}

    def entrer(f):
        """les variables de cette fonction, et ce que chacune tient ; rend ses « soit » et ses textes"""
        liste = []
        courante[0] = f.rtype
        tabn.clear()
        tabn.update((p, t) for p, t in zip(f.params, f.ptypes) if est_anid(t))
        tabtextes.clear()
        tabflot.clear()
        tabflot.update(p for p, t in zip(f.params, f.ptypes) if t == "F")
        tablog.clear()
        tablog.update(p for p, t in zip(f.params, f.ptypes) if t == "L")
        tabref.clear()
        tabref.update((p, t[2:]) for p, t in zip(f.params, f.ptypes) if est_tabref(t))
        tabent.clear()
        tabent.update(f.tabe)
        enumv.clear()
        enumv.update(f.enum_v)
        refs.clear()
        refs.update((p, t[2:]) for p, t in zip(f.params, f.ptypes) if est_ref(t))
        env = {p: t == "t" for p, t in zip(f.params, f.ptypes)}
        courante[1] = env
        sigv.clear()
        sigv.update((p, t) for p, t in zip(f.params, f.ptypes) if est_sig(t))
        # 0.940 : les variables des fonctions autour gardent ce qu'elles tiennent (avant, un tableau de flottants ou de textes pris par
        # une fonction sans nom se lisait comme des entiers)
        numv.clear()
        numv.update((p, t) for p, t in zip(f.params, f.ptypes) if t in LETTRES_NOMBRES)
        neufs.clear()
        dicos.clear()
        dicos.update((p, t) for p, t in zip(f.params, f.ptypes) if est_dico(t))
        fonv.clear()
        tables = (tabn, tabref, tabent, refs, enumv, sigv, env, numv, dicos, fonv)
        prendre_autour(boites, f.prof, ensembles, tables)
        if f.boites:
            f.corps = sortir_des_boites(f.corps, f.prof)
        if getattr(f, "origine", "") != "prélude":
            soits(f.corps, liste)
            appels_ajouter = []
            ajouts(f.corps, appels_ajouter)
            rangees = []
            rangements(f.corps, rangees)
            affectes = []
            affectations(f.corps, affectes)
            for st in liste:
                g_ = fonction_de_valeur(st[2])
                if g_ is not None:
                    fonv[st[1]] = g_.nom
                if len(st) > 4 and est_sig(st[4]):
                    sigv[st[1]] = st[4]
                elif isinstance(st[2], tuple) and st[2][0] == "appel" and est_sig(rsig.get(st[2][1])):
                    sigv[st[1]] = rsig[st[2][1]]
            # 0.947 : soit s = 0.0; soit t = [0.0; n]; : leur largeur est celle de ce que la fonction y met
            souples.clear()
            souples.update(st[1] for st in liste if len(st) < 6 and (len(st) < 5 or not st[4]) and st[2] is not None and (
                nombre_libre(st[2]) or ecrit_libre(st[2]) and all(w != st[1] for w, _v in affectes)))
            souples.difference_update([st[1] for st in liste if not (len(st) < 6 and (len(st) < 5 or not st[4]) and st[2] is not None and (
                nombre_libre(st[2]) or ecrit_libre(st[2])))])
            if any(nombre_libre(st[2]) != nombre_libre(sv[2]) for st in liste if st[1] in souples for sv in liste if sv[1] == st[1]):
                souples.clear()
            encore, permis_[0] = True, False
            while encore:                         # (0.943 : l'un peut apprendre à l'autre)
                encore = saute_[0] = False
                change = True
                while change:
                    change = False
                    for v in zeros_puis_textes(f, liste, env, est_texte):
                        env[v] = True
                        change = True
                    for st in liste:
                        t = st[4] == "t" if len(st) > 4 and st[4] else est_texte(st[2], env)
                        if t and not env.get(st[1]):
                            env[st[1]] = True
                            change = True
                        # (0.947 : flottant_64[] = [1.5, 2] : le type écrit, pas celui que le tableau aurait seul)
                        dit = st[4] if len(st) > 4 and st[4] else None
                        if st[1] in souples:
                            if st[1] not in numv and st[1] not in tabflot and st[1] not in tabn:
                                simple = nombre_libre(st[2])
                                k = largeur_souple(st[1], [v for w, v in affectes if w == st[1]] if simple else [v for t_, v, _l in rangees if t_ == st[1]], simple)
                                if k is not None:
                                    change = True
                                    if simple:
                                        numv[st[1]] = k
                                    elif k == FLT:
                                        tabflot.add(st[1])
                                    else:
                                        tabn[st[1]] = "A:" + k
                            continue
                        ta = dit if est_anid(dit) else net(anid, st[2]) if dit is None else None
                        if est_anid(ta) and st[1] not in tabn:
                            tabn[st[1]] = ta
                            change = True
                        if st[1] not in tabtextes and tableau_de_textes(st[2]):
                            tabtextes.add(st[1])
                            change = True
                        if st[1] not in tabflot and (dit == "F" or dit is None and net(tableau_flottant, st[2])):
                            tabflot.add(st[1])
                            change = True
                        if st[1] not in tablog and ((len(st) > 4 and st[4] == "L") or tableau_logique(st[2])):
                            tablog.add(st[1])
                            change = True
                        if st[1] not in tabref:
                            nr = st[4][2:] if len(st) > 4 and est_tabref(st[4]) else tableau_ref(st[2])
                            if nr:
                                tabref[st[1]] = nr
                                change = True
                        if st[1] not in refs:
                            nr = st[4][2:] if len(st) > 4 and est_ref(st[4]) else type_ref(st[2])
                            if nr:
                                refs[st[1]] = nr
                                change = True
                        if st[1] not in numv:
                            t = st[4] if len(st) > 4 and st[4] else net(nombre_de, st[2])
                            if t in LETTRES_NOMBRES:
                                numv[st[1]] = t
                                change = True
                        d = dicos.get(st[1])
                        if d is None:
                            d = st[4] if len(st) > 4 and est_dico(st[4]) else dico_de(st[2])
                            if d is not None:
                                dicos[st[1]] = d
                                change = True
                        if d is not None and d.endswith(":?"):
                            t = net(commun_neuf, st[1], [v for t_, v, _l in rangees if t_ == st[1]], env)
                            if t is not None:
                                dicos[st[1]] = d[:2] + t
                                change = True
                        # 0.943 : un tableau neuf (« [] », tableau(n)) est ce que la fonction y range
                        if (len(st) < 5 or not st[4]) and st[2][0] == "appel" and st[2][1] == "tableau" and "tableau" in du_prelude \
                                and st[1] not in tabn and st[1] not in tabflot and st[1] not in tablog and st[1] not in tabref:
                            t = net(commun_neuf, st[1], [v for t_, v, _l in rangees if t_ == st[1]], env)
                            if t is None:
                                # soit w = []; w = ["a"]; : ou ce que la fonction y met d'un coup
                                ts = {type_de(v, env) for w, v in affectes if w == st[1]}
                                ts = {t for t in ts if t is not None and est_tab(t)}
                                t = sous_type(ts.pop()) if len(ts) == 1 else None
                            if t == FLT:
                                tabflot.add(st[1])
                            elif t in FLOTTANTS:
                                tabn[st[1]] = "A:" + t            # 0.947
                            elif t == "q":
                                tablog.add(st[1])
                            elif est_ref(t):
                                tabref[st[1]] = t[2:]
                            elif t == "t" or est_tab(t):
                                tabn[st[1]] = "A:" + t
                            else:
                                t = None                 # un nombre, un tableau d'entiers : rien à dire
                            change = change or t is not None
                            (neufs.discard if any(t_ == st[1] for t_, v, _l in rangees) else neufs.add)(st[1])
                # 0.940 : les variables qui tiennent un tableau d'entiers (pour les montrer) : une fois les autres tableaux connus
                change = True
                while change:
                    change = False
                    for st in liste:
                        v = ("var", st[1], 0)
                        if tab_montre(st[2]) and tab_montre(st[2])[0] == "e" and not tableau_ref(v) \
                                and (tab_montre(v) is None or st[1] in tabent) and tableau_entiers(st[2]) > tabent.get(st[1], 0):
                            tabent[st[1]] = tableau_entiers(st[2])
                            change = encore = True
                    # ajouter(m, [1, 2]) : m est un tableau de tableaux
                    for a in appels_ajouter:
                        if a[0][0] == "var" and a[0][1] in tabent and tab_montre(a[1]) and tab_montre(a[1])[0] == "e" \
                                and tableau_entiers(a[1]) + 1 > tabent[a[0][1]] and tabent[a[0][1]] < 8:
                            tabent[a[0][1]] = tableau_entiers(a[1]) + 1
                            change = encore = True
                    # 0.947 : t[0] = [1, 2]; : de même
                    for t_, v, _l in rangees:
                        if t_ in tabent and tab_montre(v) and tab_montre(v)[0] == "e" and tableau_entiers(v) + 1 > tabent[t_] and tabent[t_] < 8:
                            tabent[t_] = tableau_entiers(v) + 1
                            change = encore = True
                if saute_[0] and tard_[0] and not encore and not permis_[0]:
                    permis_[0] = encore = True    # 0.947 : tout le reste est connu : 0.5 garde la largeur ordinaire
            permis_[0] = False
            boites[f.prof] = [set(x) for x in ensembles], [dict(x) for x in tables]
        return liste, env

    deviner(fs, du_prelude, entrer, versions, type_net, une_case, fonction_de_valeur, cible_de, vue, type_ref, poignee_de,
            (adresse_poignee, tableau_entiers, dico_de), (types_champs, montre), (rtexte, rtab, rtabref, rtabflot, rtablog,
                                                                                              rref, rtabe, rdico, refaire_types), tard_)
    tard_[0] = True
    ptexte.update((f.nom, [(p, t == "t") for p, t in zip(f.params, f.ptypes)]) for f in fs
                  if getattr(f, "origine", "") != "prélude" and "t" in f.ptypes)
    ptab.update((f.nom, list(f.ptypes)) for f in fs if getattr(f, "origine", "") != "prélude" and any(map(est_tab, f.ptypes)))
    ptabref.update((f.nom, [t[2:] if est_tabref(t) else None for t in f.ptypes]) for f in fs if any(map(est_tabref, f.ptypes)))
    pentier = {f.nom: [(p, t == "e" and not l_ and p not in f.tabe and p not in f.enum_v) for p, t, l_ in zip(f.params, f.ptypes, f.libre[0])]
               for f in fs if f.libre and not all(f.libre[0])}
    boites.clear()
    for f in fonctions_dans_l_ordre(fs):
        liste, env = entrer(f)
        if getattr(f, "origine", "") != "prélude":
            rangees = []
            rangements(f.corps, rangees)
            sur_ = nombres_surs(f, liste, env)
            rempli_de_nombres.clear()
            rempli_de_nombres.update(st[1] for st in liste if st[2] is not None and st[2][0] == "appel" and st[2][1] == "__remplir" and sur_(st[2][2][2]))
            nombre_pour_texte(f, liste, env, ptexte, pentier, est_texte,
                              [q for q in rangees if q[0] not in tabn and q[0] not in tabflot and q[0] not in tablog and q[0] not in tabref], mal_range, sorte, mal_place, version_de)
            poses = f.nom == "principal" and montre.get("poses")
            risque = poses_a_risque(f, liste, rangees, poses, poignee, nombre_de) if poses else set()
            f.corps = rw(f.corps, env)
            if poses:
                f.corps = poser_tableaux(f.corps, poses, risque | tabtextes | set(tabref) | {v for v, t in tabn.items() if case_flottante(t) is None}
                                         | {v for v, n in tabent.items() if n > 1})
            if f.boites:
                f.corps = rentrer_dans_les_boites(f.corps, f.prof, refs, sigv)
    for f in fs:
        # pour la génération du code, un texte (et la poignée d'un tableau de flottants) est un entier
        f.ptypes = ["e" if t == "t" or est_tab(t) or est_dico(t) else t for t in f.ptypes]
        if f.rtype == "t" or est_tab(f.rtype) or est_dico(f.rtype):
            f.rtype = "e"
        f.corps = sans_type_texte(f.corps)
    for cs in types_champs.values():
        for c in cs:
            if cs[c] == "t" or est_tab(cs[c]) or est_dico(cs[c]):
                cs[c] = "e"
    # 0.940 : les fonctions qui montrent les structures demandées, et celles qu'elles demandent à leur tour
    k = 0
    while k < len(a_montrer):
        nom = a_montrer[k]
        k += 1
        if any(f.nom == nom for f in fs):
            continue
        if nom.startswith("__nom_"):
            f = fonction_enum("nom", nom[6:], montre["enums"][nom[6:]], montre["textes"])
            f.ptypes, f.rtype = ["e"], "e"
            fs.append(f)
        else:
            fs.append(fonction_montre(nom, montre, a_montrer))


def poser_tableaux(corps, noms, adresses):
    """0.913, refait à la 0.947 : dans principal (lancée une fois), un « tableau t[N]; » de premier niveau dont le nom ne sert qu'à ses
    cases est posé dans la mémoire du programme (l'étage 1, bien au-dessus de ce qu'un programme pose) au lieu du tas. Il l'est
    maintenant après le typage (avant, ses cases perdaient leur type : un flottant s'y relisait comme un entier), et l'indice est vérifié
    comme sur le tas. Un tableau de textes, de structures, de tableaux (« adresses ») reste sur le tas : le ramasse-miettes le voit."""
    poses, base = {}, 17592186044416
    ici = [st for st in corps if isinstance(st, tuple) and st[0] == "soit" and st[1] in noms and st[1] not in adresses and len(st) < 6
           and st[2][0] == "appel" and st[2][1] in ("tableau", "__tableau_z") and st[2][2][0][0] == "nombre" and 0 < st[2][2][0][1] <= 16777216]
    if not ici:
        return corps

    def case(a):
        """l'adresse de t[i] : (t, i, le lieu, la ligne) ; None : autre chose"""
        if a[0] == "bin" and a[1] == "+" and a[2][0] == "lire" and a[2][1] == 3 and a[2][2][0] == "bin" and a[2][2][2][0] == "var" \
                and a[2][2][3] == ("nombre", 2) and a[3][0] == "appel" and a[3][1] == "__borne" and a[3][2][1][:2] == a[2][2][2][:2]:
            return a[2][2][2][1], a[3][2][0], a[3][2][2], a[3][3]
        return None

    def compter(x, n):
        if isinstance(x, EnumNombre):
            return
        if isinstance(x, tuple) and x and x[0] in ("lire", "ecrire") and x[1] == 3 and case(x[2]):
            compter(case(x[2])[1], n)
            compter(x[3:], n)
            return
        if isinstance(x, tuple) and x and x[0] in ("var", "affecter", "soit", "pour", "segments"):
            n[x[1]] = n.get(x[1], 0) + 1
        if isinstance(x, (list, tuple)):
            for y in x:
                if isinstance(y, (list, tuple)):
                    compter(y, n)
    n = {}
    compter(corps, n)
    for st in ici:
        if n[st[1]] == 1:
            t = st[2][2][0][1]
            poses[st[1]] = (base, t)
            base += ((t + 65535) // 65536) * 65536

    bornes = {}                               # « pour i dans 0..N » : i est sous N (si rien d'autre ne le change)

    def change(x, v):
        return isinstance(x, (list, tuple)) and not isinstance(x, EnumNombre) and (
            isinstance(x, tuple) and x and x[0] in ("affecter", "soit", "pour", "segments") and x[1] == v or any(change(y, v) for y in x))

    def refaire(x):
        if isinstance(x, tuple) and x and x[0] == "pour" and x[3][0] == "nombre" and not change(x[4], x[1]):
            avant = bornes.get(x[1])
            a = refaire(x[2])
            bornes[x[1]] = x[3][1]
            c = refaire(x[4])
            bornes[x[1]] = avant
            return x[:2] + (a, x[3], c) + x[5:]
        if isinstance(x, list):
            r = []
            for y in x:
                if isinstance(y, tuple) and y and y[0] == "soit" and y[1] in poses:
                    if y[2][1] == "__tableau_z":
                        # des 0.0 : un mot nul est « inconnu » en quaternaire
                        b, t = poses[y[1]]
                        k = f"__zp{y[1]}"
                        r.append(("pour", k, ("nombre", 0), ("nombre", t),
                                  [("ecrire", 1, ("bin", "+", ("nombre", b), ("var", k, y[3])), y[2][2][1], y[3], (1, b, b + t))], y[3], 1))
                    continue
                r.append(refaire(y))
            return r
        if not isinstance(x, tuple) or not x or isinstance(x, EnumNombre):
            return x
        if x[0] in ("lire", "ecrire") and x[1] == 3 and case(x[2]) and case(x[2])[0] in poses:
            nom, i, l, ici_ = case(x[2])
            b, t = poses[nom]
            if i[0] == "nombre" and i[1] >= t:
                raise VtxError(f"ligne {ici_} : indice {i[1]} hors du tableau {nom} (taille {t})")
            sur = i[0] == "nombre" or i[0] == "var" and bornes.get(i[1]) is not None and bornes[i[1]] <= t
            i = i if sur else ("appel", "__borne_n", [refaire(i), ("nombre", t), l], ici_)
            a = ("bin", "+", ("nombre", b), i)
            return ("lire", 1, a, (1, b, b + t)) if x[0] == "lire" else ("ecrire", 1, a, refaire(x[3]), x[4], (1, b, b + t))
        return tuple(refaire(y) if isinstance(y, (list, tuple)) else y for y in x)
    return refaire(corps) if poses else corps


NOMS_PRELUDE = None                           # 0.940 : les noms des fonctions du prélude (est_une_fonction)
MONTRE_PROFONDEUR = 4                         # 0.940 : combien de structures se montrent les unes dans les autres


def est_anid(t):
    """0.938 : le type d'un tableau de tableaux, ou de textes : « A:X » (A:F : flottant[][] ; A:t : texte[])."""
    return isinstance(t, str) and t.startswith("A:")


def fin_plate(t):
    """la lettre des cases d'un tableau de tableaux : « A:A:F » : F"""
    while est_anid(t):
        t = t[2:]
    return t


def fin_z(t):
    """relatif[][]… : « A:Z », « A:A:Z »"""
    return est_anid(t) and t.endswith(":Z")


def est_tab(t):
    return t in ("F", "L") or est_tabref(t) or est_anid(t)


# ---- 0.947 : la largeur d'un flottant. Un flottant[] (« F ») range le flottant ordinaire (flt()) ; flottant_64[]
# (« A:f ») la sienne. Un nombre écrit sans lettre (1.5) n'a pas de largeur à lui : il prend celle de sa place.
def flt():
    """la lettre du flottant ordinaire : 128 bits ; 64 avec « dunon; »"""
    return "x" if ENTIER_LARGE and not COMPAT_64 else "f"


def tab_flottant(k):
    return "F" if k == flt() else "A:" + k


def case_flottante(t):
    """la lettre des cases d'un tableau de type t, si ce sont des flottants ; None sinon"""
    return flt() if t == "F" else t[2:] if est_anid(t) and t[2:] in FLOTTANTS else None


def largeur_commune(vs):
    """la largeur d'un tableau écrit [a, b…] de nombres écrits : la plus grande de celles qui sont dites (1.5D, 1.5Q) ; aucune :
    celle du flottant ordinaire"""
    ks = set()
    for v in vs:
        v = v[3] if v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) else v
        if v[0] in ("fnombre", "xnombre") and not nombre_libre(v):
            ks.add(NOMBRES_ECRITS[v[0]])
    return next((k for k in ("x", "f") if k in ks), flt())


def nombre_libre(v):
    """un nombre à virgule écrit sans lettre, ou un calcul de tels nombres (1.5, -0.5, 1.0 / 3) : il prend la largeur de sa place"""
    g = v[0]
    if g == "xnombre":
        return len(v) < 3
    if g == "bin" and v[1] in ("+", "-", "*", "/"):
        a, b = nombre_libre(v[2]), nombre_libre(v[3])
        return a and (b or v[3][0] == "nombre") or b and v[2][0] == "nombre"
    return False


def serrer(v):
    """ce nombre libre, écrit à 64 bits"""
    if v[0] == "xnombre":
        return ("fnombre", Q128.vers(Q64, v[1]))
    if v[0] == "bin":
        return v[:2] + (serrer(v[2]), serrer(v[3])) + v[4:]
    return v


def deviner(fs, du_prelude, entrer, versions, type_de, une_case, fonction_de_valeur, cible_de, vue, type_ref, poignee_de, outils,
            structs, tables, tard):
    """0.943 : les types que le programme n'écrit pas : le résultat d'une fonction (tous ses « retour » rendent la même chose), un
    paramètre (tous les appels lui donnent la même chose), le paramètre d'une fonction sans nom donnée à un mot de la bibliothèque
    (une case du tableau). « f.libre » dit ce qui n'est pas écrit ; une fonction qui calcule l'adresse de ce qu'elle reçoit garde un
    entier. Les autres règles des types font le reste, comme si c'était écrit."""
    rtexte, rtab, rtabref, rtabflot, rtablog, rref, rtabe, rdico, refaire_types = tables
    adresse_poignee, tableau_entiers, dico_de = outils
    miennes = [f for f in fonctions_dans_l_ordre(fs) if getattr(f, "origine", "") != "prélude"]
    par_nom = {f.nom: f for f in miennes}
    if not any(getattr(f, "libre", None) for f in miennes):
        return
    for f in miennes:
        f.ptypes_ecrits, f.tabe_ecrits, f.r_ecrit = list(f.ptypes), dict(f.tabe), (f.rtype, f.tabe_r)
    groupes = []                              # une fonction et ses fonctions sans nom : elles partagent des variables
    for f in miennes:
        if f.prof and groupes:
            groupes[-1].append(f)
        else:
            groupes.append([f])
    votes, appelants, sales = {}, {}, set(range(len(groupes)))
    appels = {}                               # (fonction, groupe) -> ce que lui donne chacun de ses appels
    nul = ("nombre", 0)

    def noeuds(x, acc):
        if isinstance(x, (list, tuple)) and not isinstance(x, EnumNombre):
            if isinstance(x, tuple) and x and isinstance(x[0], str):
                acc.append(x)
            for y in x:
                if isinstance(y, (list, tuple)):
                    noeuds(y, acc)
        return acc

    def poser_type(f, i, t):
        """le type t au paramètre i de f (i : None, son résultat)"""
        n = t.count("[]") if t[:1] == "e" else 0
        if i is None:
            f.rtype = "e" if n else t
            f.tabe_r = n
            if n:
                rtabe[f.nom] = n
            elif t == "t":
                rtexte.add(f.nom)
            elif t == "F":
                rtabflot.add(f.nom)
            elif t == "L":
                rtablog.add(f.nom)
            elif est_tabref(t):
                rtabref[f.nom] = t[2:]
            elif est_ref(t):
                rref[f.nom] = t[2:]
            elif est_dico(t):
                rdico[f.nom] = t
            if est_tab(t):
                rtab[f.nom] = t
        else:
            f.ptypes[i] = "e" if n else t
            if n:
                f.tabe[f.params[i]] = n

    def homogene(x, env):
        """un tableau écrit dont les cases ont toutes le même type ([ids, scores, 3] n'est pas un tableau de tableaux)"""
        ts = set()
        while x[0] == "appel" and x[1] == "__remplir":
            if x[2][2][0] != "nombre":
                ts.add(type_de(x[2][2], env))
            x = x[2][0]
        return len(ts) < 2

    def bons(f, v):
        """parmi (rang, type), ceux que f peut recevoir ainsi : on y rentre de nouveau, comme si ces types étaient écrits"""
        while v:
            avant = list(f.ptypes), dict(f.tabe)
            for i, t in v:
                poser_type(f, i, t)
            for h in next(g for g in groupes if f in g):
                garde = h.corps
                _l, env = entrer(h)
                if h is f:
                    tous = noeuds(f.corps, [])
                    r = [(i, t) for i, t in v if not adresse(f, f.params[i], t, tous, env)]
                h.corps = garde
                if h is f:
                    break
            f.ptypes, f.tabe = avant
            if len(r) == len(v):
                break
            v = r
        return v

    def adresse(f, p, t, tous, env):
        """la fonction calcule-t-elle avec ce paramètre comme avec une adresse, ou y met-elle autre chose ?"""
        est = lambda x: x[0] == "var" and x[1] == p
        cases = {id(h) for x in tous for h in [poignee_de(x)] if h is not None}       # t[i], s[i] : pas un calcul du programme
        for x in tous:
            if id(x) in cases:
                continue
            if x[0] == "bin" and x[1] in ("==", "!=") and t == "t" and (est(x[2]) or est(x[3])):
                autre = x[3] if est(x[2]) else x[2]
                if autre[0] == "nombre" and autre != nul:
                    return True                       # si chemin == POSE : tantôt un texte, tantôt un numéro
            if x[0] == "bin" and x[1] not in ("==", "!=", "&&", "||") and (est(x[2]) or est(x[3])):
                autre = x[3] if est(x[2]) else x[2]
                if t in LETTRES_NOMBRES or t == "t" and x[1] in ("+", "<", "<=", ">", ">=") and type_de(autre, env) == "t":
                    continue
                if x[1] == "+" and autre in (("nombre", 2), ("nombre", 1), nul) and not t == "t":
                    continue                          # t[i] : la case d'un tableau
                return True
            if x[0] in ("lire", "ecrire") and est(x[2]):
                return True
            if x[0] == "affecter" and x[1] == p and not est(x[2]) and type_de(x[2], env) != t and not (est_ref(t) and x[2] == nul):
                return True
        return False

    types_champs, montre = structs
    libres = montre.get("champs_libres", set())
    nombres = {}                              # (structure, champ) -> les lignes qui y mettent un nombre sûr
    recus = {}                                # (structure, champ), groupe -> ce qu'on y met : (type, nul ?) ; « @ » : on y calcule une adresse

    def tableau_de_cela(v, env, sur):
        """le type d'un tableau qui range v"""
        t = type_de(v, env) or ("e" if sur(v) else None)
        return None if t is None else tab_flottant(t) if t in FLOTTANTS else "L" if t == "q" else "R:" + t[2:] if est_ref(t) else "A:" + t \
            if t == "t" or est_tab(t) else t + "[]" if t[:1] == "e" else None

    def case_de_champ(h, v, k, env, sur):
        """ajouter(p.amis, v) : le champ est un tableau de ce qu'est v"""
        st = type_ref(h[1])
        t = tableau_de_cela(v, env, sur)
        for q in [(st, h[2])] if st is not None else [q for q in libres if q[1] == h[2]]:
            if q in libres:
                recus.setdefault((q, k), []).append((t, False))

    def neuf(v):
        return v[0] == "appel" and v[1] == "tableau" and v[1] in du_prelude

    def noter_champs(x, k, env, sur):
        """ce que cette fonction met dans les champs sans type"""
        if x[0] == "construire":
            for c, v in x[2]:
                if (x[1], c) in libres and not neuf(v):
                    recus.setdefault(((x[1], c), k), []).append((type_de(v, env), v == nul))
                    if sur(v) and v != nul:
                        nombres.setdefault((x[1], c), set()).add(x[4])
        elif x[0] == "appel" and x[1] in ("ajouter", "inserer") and x[1] in du_prelude and len(x[2]) >= 2 and x[2][0][0] == "champ_ref":
            case_de_champ(x[2][0], x[2][-1], k, env, sur)
        elif x[0] == "ecrire" and x[1] == 3 and poignee_de(x) is not None and poignee_de(x)[2][0] == "champ_ref":
            case_de_champ(poignee_de(x)[2], x[3], k, env, sur)
        elif x[0] == "ecrire_champ":
            st = type_ref(x[1])
            for q in [(st, x[2])] if st is not None else [q for q in libres if q[1] == x[2]]:
                if q in libres and not (st is not None and neuf(x[3])):
                    recus.setdefault((q, k), []).append((type_de(x[3], env) if st is not None else None, x[3] == nul and st is not None))
                    if sur(x[3]) and x[3] != nul and st is not None:
                        nombres.setdefault(q, set()).add(x[4])
        elif x[0] == "bin" and x[1] not in ("==", "!=", "&&", "||"):
            for a, b in ((x[2], x[3]), (x[3], x[2])):
                if a[0] in ("champ_ref", "champ") and len(a) >= 3 and isinstance(a[2], str) and any(q[1] == a[2] for q in libres):
                    st = type_ref(a[1])
                    if x[1] in ("+", "<", "<=", ">", ">=") and type_de(b, env) == "t" or x[1] == "+" and b in (("nombre", 2), ("nombre", 1), nul):
                        continue
                    for q in libres:
                        if q[1] == a[2] and st in (None, q[0]):
                            recus.setdefault((q, k), []).append(("@", False))

    ecrits = set(libres)

    def uplets_neufs(g, f):
        """une version de f rend ses uplets à elle : leurs places n'ont pas les mêmes types"""
        noms = {}
        for x in noeuds(g.corps, []):
            if x[0] == "construire" and x[1].startswith("__uplet") and (x[1], montre["structs"][x[1]][0]) in ecrits:
                noms.setdefault(x[1], x[1] + g.nom[len(f.nom):])
        if not noms:
            return
        for a, b in noms.items():
            montre["structs"][b] = list(montre["structs"][a])
            types_champs[b] = {c: "e" for c in types_champs[a]}
            montre["types"][b] = dict(types_champs[b])
            libres.update((b, c) for c in types_champs[a])
            declarer_tableau_de(b)

        def refaire(x):
            if isinstance(x, list):
                return [refaire(y) for y in x]
            if not isinstance(x, tuple) or isinstance(x, EnumNombre):
                return x
            x = tuple(refaire(y) if isinstance(y, (list, tuple)) else y for y in x)
            return x[:1] + (noms[x[1]],) + x[2:] if x and x[0] == "construire" and x[1] in noms else x
        g.corps = refaire(g.corps)
        if est_ref(g.rtype) and g.rtype[2:] in noms:
            g.rtype = "r:" + noms[g.rtype[2:]]
            poser_type(g, None, g.rtype)
        refaire_types()

    def champs():
        """0.943 : un champ dont le type n'est pas écrit prend celui de tout ce que le programme y met"""
        r = {}
        for (q, _k), v in recus.items():
            r.setdefault(q, []).extend(v)
        change = False
        for q in sorted(r):
            ts = {t for t, z in r[q] if not z and t != "@"}
            if len(ts) != 1 or None in ts or any(map(pas_encore, ts)):
                continue
            t = next(iter(ts))
            nombre = t in LETTRES_NOMBRES
            if any(t_ == "@" for t_, _z in r[q]) and not nombre or any(z for _t, z in r[q]) and not est_ref(t) or t.endswith(":?"):
                continue
            n = t.count("[]") if t[:1] == "e" else 0
            libres.discard(q)
            if n:
                montre["tabe_champs"][q] = n
            else:
                types_champs[q[0]][q[1]] = montre["types"][q[0]][q[1]] = t
            change = True
        if change:
            refaire_types()
            sales.update(range(len(groupes)))
        return change

    def signature(g, args, env, sur, ici, ou):
        """ce que reçoit chaque paramètre sans type de g : son type, « n » un nombre (ou ce dont il dépend, voir prob), « 0 » nul, « v » [], « ? » on ne sait pas, « = » elle
        s'appelle elle-même (on ne sait pas non plus, mais ce n'est pas une autre version)"""
        return tuple("" if not l_ else "0" if a == nul else "v" if neuf(a) else type_de(a, env)
                     or ("n" if sur(a) else "=" if ici else "…" if attend(a) else prob(a, ou, sur, env)) for a, l_ in zip(args, g.libre[0]))

    def prob(h, f, sur, env):
        """dans f, h est-il un nombre ? « n » oui ; « ? » on ne sait pas ; sinon ce dont il dépend : ("p", f, i) son paramètre i, ("v", f, x)
        sa variable x, ("r", g) ce que rend g, ("+", a, b) l'un et l'autre"""
        h = vue(h)
        g = h[0]
        if g in ("nombre", "non", "non_log", "blit") or sur(h) or g == "bin" and h[1] != "+":
            return "n"
        t = type_de(h, env)
        if t:
            return "n" if t in LETTRES_NOMBRES else "?"
        if g == "bin":
            a, b = prob(h[2], f, sur, env), prob(h[3], f, sur, env)
            return "?" if "?" in (a, b) else a if b == "n" else b if a == "n" else ("+", a, b)
        if g == "appelv" or g == "var" and f.prof:
            return "n"
        if g == "var":
            if h[1] in f.params:
                i = f.params.index(h[1])
                return ("p", f.nom, i) if f.libre and f.libre[0][i] else "n"
            return ("v", f.nom, h[1])
        if g == "appel" and h[1] in par_nom:
            k = par_nom[h[1]]
            return ("r", h[1]) if k.libre and k.libre[1] else "n"
        if g == "appel":
            return "n" if h[1] in du_prelude and h[1] not in PAS_UN_NOMBRE and h[1] not in BIBLIO and not h[1].startswith("__") \
                or h[1] in ("entier", "entier_signe", "bits", "entrée") \
                or h[1] == "trouver" and h[1] in du_prelude and (dico_de(h[2][0]) or "D:t")[2:] in ("e", "?") else "?"
        if g == "lire" and h[1] == 3 and adresse_poignee(h[2]) is not None:
            return "n" if tableau_entiers(adresse_poignee(h[2])) or type_de(adresse_poignee(h[2]), env) == "t" else "?"
        if g in ("champ", "champ_ref") and len(h) >= 3 and isinstance(h[2], str):
            return "n" if type_ref(h[1]) is not None else "?"
        return "?"

    def nombres_partout(par_fonction):
        """parmi ce dont un nombre peut dépendre, ce qui en est un partout : on retire, jusqu'au bout, ce qui ne l'est pas"""
        d = {("p", n, i): [sg[i] for _l, sg in v] for n, v in par_fonction.items() for i in range(len(v[0][1]))}
        for f in par_nom.values():
            d.update({("v", f.nom, x): v for x, v in getattr(f, "prob_v", {}).items()})
            d["r", f.nom] = getattr(f, "prob_r", [])
        faux, change = set(), True

        def bon(t):
            return t in ("n", "0", "=") or isinstance(t, tuple) and (bon(t[1]) and bon(t[2]) if t[0] == "+" else t not in faux and (
                t in d or t[0] == "p"))
        while change:
            change = False
            for q, v in d.items():
                if q not in faux and not all(map(bon, v)):
                    faux.add(q)
                    change = True
        return bon

    def attend(x):
        """l'appel d'une fonction du programme dont le résultat n'est ni écrit, ni (encore) deviné : cette fonction ; None sinon"""
        x = vue(x)
        f = par_nom.get(x[1]) if x[0] == "appel" else None
        return f if f is not None and f.libre and f.libre[1] and f.rtype == "e" and not f.tabe_r else None

    tableau = lambda t: est_tab(t) or t[:2] == "e["

    def range_dans(nom, tous, env, sur):
        """ce que la fonction range dans sa variable « nom » (ajouter, inserer) : les types que cela en fait"""
        c = [tableau_de_cela(y[2][-1], env, sur) for y in tous if y[0] == "appel" and y[1] in ("ajouter", "inserer")
             and y[1] in du_prelude and len(y[2]) >= 2 and y[2][0][:2] == ("var", nom)]
        return [t for t in c if t is not None]

    def rendus(f, tous, env, sur):
        """ce que rendent les « retour » de f : leurs types, y a-t-il un nul, les fonctions que l'on attend. « retour []; » va avec
        n'importe quel tableau ; ce qui dépend du résultat de f elle-même (r = f(n - 1), h(f(a), f(b))) suit les autres « retour »"""
        ts, qui, vides, siens, nul_ = {}, set(), [], [], False          # (ts : un dictionnaire, pour l'ordre du programme)
        f.rend_nombre = False
        for x in [x[1] for x in tous if x[0] == "retour" and x[1] is not None and not (x[1][0] == "appel" and x[1][1] == f.nom)]:
            g = attend(x)
            if x == nul:
                nul_ = True
            elif g is f:
                pass
            elif neuf(x):
                vides.append(x)
            elif depend(x, f):
                siens.append(x)
            elif g:
                qui.add(g.nom)
            else:
                t = type_de(x, env) if homogene(x, env) else None
                a = [attend(d[2]) for d in tous if d[0] in ("soit", "affecter") and d[1] == x[1] and d[2] is not None] \
                    if t is None and x[0] == "var" else []
                if any(a):
                    # r = f(n - 1); ajouter(r, "x"); retour r; : ce qu'on y range
                    c = range_dans(x[1], tous, env, sur)
                    ts.update(dict.fromkeys(c))
                    if not c:
                        qui.update(b.nom for b in a if b and b is not f)
                else:
                    ts[t] = None
                    f.rend_nombre = f.rend_nombre or t is None and sur(x)
        if not ts:
            for x in siens:
                if attend(x):
                    qui.add(attend(x).nom)
                else:
                    ts[type_de(x, env)] = None
        if vides and (any(t is not None and not tableau(t) for t in ts) or not ts and (tard[0] or not qui)):
            ts[type_de(vides[0], env)] = None
            qui = set()
        f.rend_types = ts
        return set(ts), nul_, sorted(qui)

    def tableaux_rendus():
        """un « retour » rend un tableau de type connu, un autre un tableau dont le contenu dépend encore d'elle : le même type"""
        change = False
        for f in par_nom.values():
            if f.libre and f.libre[1] and f.rtype == "e" and not f.tabe_r and hasattr(f, "rend_types") and not f.rend_nombre:
                ts = {t for t in f.rend_types if t is not None and not pas_encore(t)}
                if len(ts) == 1 and len(f.rend_types) > 1 and est_tab(next(iter(ts))):
                    poser_type(f, None, next(iter(ts)))
                    change = True
                    sales.update(appelants.get(f.nom, set()) | {k for k, g in enumerate(groupes) if f in g})
        return change

    def depend(x, f):
        """un appel dont le résultat dépend de ce que rend f"""
        x = vue(x)
        g = par_nom.get(x[1]) if x[0] == "appel" else None
        return g is not None and bool(g.libre) and g.libre[1] and any(l_ and attend(a) is f for a, l_ in zip(x[2], g.libre[0]))

    def ensemble():
        """des fonctions qui s'appellent l'une l'autre : le type que rendent leurs autres « retour », s'ils sont d'accord"""
        c = {}                                # fonction -> son type, None on ne sait pas encore, False non
        for f in par_nom.values():
            ts, faux, _l = getattr(f, "rendus", (set(), True, []))
            if f.libre and f.libre[1] and f.rtype == "e" and not f.tabe_r:
                c[f.nom] = False if faux or len(ts) > 1 else next(iter(ts), None)
        bouge = True
        while bouge:
            bouge = False
            for n in c:
                for g in par_nom[n].rendus[2]:
                    t = c.get(g, False)
                    if c[n] is not False and t is not None and t != c[n]:
                        c[n] = t if c[n] is None and t is not False else False
                        bouge = True
        change = False
        for n, t in c.items():
            if t and par_nom[n].rendus[2]:
                poser_type(par_nom[n], None, t)
                change = True
                sales.update(appelants.get(n, set()) | {k for k, g in enumerate(groupes) if par_nom[n] in g})
        return change

    # tard : les tableaux d'entiers en dernier : « [] » en est un tant qu'on ne sait pas ce qu'on y range
    pas_encore = lambda t: t is not None and t[:2] == "e[" and not tard[0]

    depuis = set()                            # les groupes revus depuis que « tard » a été vrai
    for _tour in range(4096):
        change = False
        for k in sorted(sales):
            for q in [q for q in votes if q[2] == k]:
                del votes[q]
            for q in [q for q in appels if q[1] == k]:
                del appels[q]
            for q in [q for q in recus if q[1] == k]:
                del recus[q]
        faits, sales = sales, set()
        if not tard[0]:
            depuis |= faits
        for k in sorted(faits):
            for f in groupes[k]:
                garde = f.corps
                liste, env = entrer(f)
                sur = nombres_surs(f, liste, env)
                tous = noeuds(f.corps, [])
                for x in tous:
                    if x[0] == "appel" and x[1] in par_nom:
                        appelants.setdefault(x[1], set()).add(k)
                libre = getattr(f, "libre", None)
                if libre and libre[1] and f.rtype == "e" and not f.tabe_r:
                    ts, nul_, qui = rendus(f, tous, env, sur)
                    # (un nul va avec un texte, une référence, un tableau, un logique ; pas avec un nombre)
                    f.rendus = ts - {None}, None in ts or nul_ and any(t in LETTRES_NOMBRES and t != "q" for t in ts), qui
                    if any(map(pas_encore, ts)):
                        f.rendus = set(), True, []
                        ts = {None}
                    if not qui and len(ts) == 1 and None not in ts:
                        t = ts.pop()
                        if t in ("q",) or not (nul_ and not (est_ref(t) or t == "t" or est_tab(t))):
                            poser_type(f, None, t)
                            change = True
                            sales |= appelants.get(f.nom, set()) | {k}
                f.prob_r = [prob(x[1], f, sur, env) for x in tous if x[0] == "retour" and x[1] is not None and x[1] != nul]
                f.prob_v = {}
                for x in tous:
                    if x[0] in ("soit", "affecter") and x[2] is not None and x[2] != nul:
                        f.prob_v.setdefault(x[1], []).append("?" if type_de(x[2], env) else prob(x[2], f, sur, env))
                    elif x[0] in ("pour", "segments"):
                        f.prob_v.setdefault(x[1], []).append("n")
                f.ranges = {i: set(range_dans(p, tous, env, sur)) for i, p in enumerate(f.params)
                            if libre and libre[0][i] and f.ptypes[i] == "e" and p not in f.tabe}
                if libres:
                    for x in tous:
                        noter_champs(x, k, env, sur)
                for x in tous:
                    if x[0] == "appel" and x[1] in par_nom:
                        g, args = par_nom[x[1]], x[2]
                        if g.libre and len(args) == len(g.params):
                            sg = signature(g, args, env, sur, f.nom.split("__v")[0] == g.nom, f)
                            for k_, g_ in versions.get(x[1], {}).items():
                                if all(b == a or (b in ("0", "?") or isinstance(b, tuple)) and a == "n" or b == "0" and est_ref(a)
                                       or b == "=" and g_ is f or b == "v" and tableau(a) for a, b in zip(k_, sg)):
                                    g = g_
                                    break
                            appels.setdefault((g.nom, k), []).append((x[3], sg))
                    elif x[0] == "appelv":
                        g, args = fonction_de_valeur(cible_de(x)), x[2]
                    elif x[0] == "appel" and x[1] in BIBLIO_FONCTION and x[1] in du_prelude and len(x[2]) >= 2:
                        g, args = fonction_de_valeur(x[2][1]), []
                        for c in BIBLIO_FONCTION[x[1]]:
                            args.append(une_case(x[2][0]) if c == "c" else x[2][2] if len(x[2]) > 2 else nul)
                    else:
                        continue
                    if g is None or not getattr(g, "libre", None) or len(args) != len(g.params):
                        continue
                    for i, a in enumerate(args):
                        if g.libre[0][i] and not (g is f and (a[0] == "var" and a[1] == g.params[i]
                                                             or a != nul and type_de(a, env) is None and not sur(a))):
                            # (elle s'appelle elle-même avec un morceau de ce qu'elle reçoit : les autres appels le disent)
                            votes.setdefault((g.nom, i, k), []).append((type_de(a, env), a == nul, neuf(a)))
                    if x[0] == "appel" and x[1] not in par_nom:
                        g.vue_biblio = True
                f.a_fermetures = any(x[0] == "fref" and x[1].startswith("__ferme") for x in tous)
                f.corps = garde
        rassemble = {}
        for (n, i, _k), v in votes.items():
            rassemble.setdefault((n, i), []).extend(v)
        devines = {}
        dits = {q: {t for t, z, w in v if not z and not w} for q, v in rassemble.items()}
        partage = {n for (n, _i), ts in dits.items() if len(ts) > 1}      # un autre paramètre reçoit plusieurs types : des versions
        for (n, i), v in sorted(rassemble.items()):
            f = par_nom[n]
            if f.ptypes[i] != "e" or f.params[i] in f.tabe or (getattr(f, "reference", False) and not hasattr(f, "vue_biblio")
                                                               and not f.prof):
                continue
            ts, vide = dits[n, i], any(w for _t, _z, w in v)
            if n not in partage and (vide and not ts or any(map(pas_encore, ts)) and len(ts) == 1) and len(getattr(f, "ranges", {}).get(i, ())) == 1:
                ts = f.ranges[i]                          # f([]) : ce que f y range
            elif vide and (n in partage or any(t is not None and not tableau(t) for t in ts)):
                continue                                  # (« [] » va avec n'importe quel tableau)
            elif vide and not ts:
                ts = {"e[]"}
            if len(ts) != 1 or None in ts or any(map(pas_encore, ts)):
                continue
            t = next(iter(ts))
            if t.endswith(":?") or any(z for _t, z, _w in v) and not est_ref(t):
                continue
            devines.setdefault(n, []).append((i, t))
        for n, v in devines.items():
            f = par_nom[n]
            for i, t in bons(f, v):
                poser_type(f, i, t)
                change = True
                sales |= {k for k, g in enumerate(groupes) if f in g}
        if change or champs() or ensemble() or tableaux_rendus():
            continue
        if not tard[0]:
            tard[0] = True
            sales, depuis = depuis, set()
            continue
        # tout est deviné : une fonction qui reçoit tantôt un type, tantôt un autre a une version pour chacun
        par_fonction = {}
        for (n, _k), v in sorted(appels.items()):
            par_fonction.setdefault(n, []).extend(v)
        bon = nombres_partout(par_fonction)
        for f in miennes:
            if f.libre and not f.prof and f.a_fermetures and f.nom in par_fonction:
                # 0.947 : une fonction qui en contient une sans nom n'a qu'une version : deux types y donnaient des adresses, sans rien dire
                for i, p in enumerate(f.params):
                    vus = {}
                    for l, sg in sorted(par_fonction[f.nom], key=lambda x: x[0]):
                        t = "n" if isinstance(sg[i], tuple) and bon(sg[i]) or sg[i] in LETTRES_NOMBRES else sg[i]
                        if t == "n" or isinstance(t, str) and (t == "t" or tableau(t) or est_dico(t) and not t.endswith(":?")):
                            vus.setdefault(t, l)
                    if len(vus) > 1:
                        (a, _l), (b, l) = list(vus.items())[:2]
                        un = lambda t: "un nombre" if t == "n" else "un " + dire_rendu(t)
                        raise VtxError(f"ligne {l} : « {f.nom} » reçoit tantôt {un(a)}, tantôt {un(b)} (son paramètre « {p} ») : elle contient une "
                                       f"fonction sans nom, et n'a qu'une version : écrivez-en une par type")
        for f in miennes:
            if not f.libre or f.prof or getattr(f, "reference", False) or getattr(f, "surcharge", False) or f.nom == "principal" \
                    or getattr(f, "origine", "") == "surcharge" or f.a_fermetures:
                continue
            siens = [(l, tuple(("n" if bon(t) else "?") if isinstance(t, tuple) else t for t in sg)) for l, sg in par_fonction.get(f.nom, [])]
            if any("?" in sg for _l, sg in siens):
                continue
            mien = tuple("" if not l_ else "e" + "[]" * f.tabe[p] if p in f.tabe else "n" if t == "e" else t
                         for p, t, l_ in zip(f.params, f.ptypes, f.libre[0]))
            autres, pris = [], mien in [sg for _l, sg in siens]
            simple = [all(sg[i] in ("", "v", "0", "=", "…") or tableau(sg[i]) for _l, sg in siens) for i in range(len(mien))]
            for l, sg in sorted(siens, key=lambda x: x[0]):
                if "=" in sg or "…" in sg:
                    continue
                va = all(a == b or a == "0" and (est_ref(b) or b == "n") or a == "v" and (tableau(b) or b == "n" and c)
                         for a, b, c in zip(sg, mien, simple))
                pris = pris or va and ("v" in sg or "n" in sg)
                sg = tuple(a if a != "0" else b if est_ref(b) else "n" for a, b in zip(sg, mien))
                if not va and sg not in autres and any(x not in ("", "n") for x in sg + mien):
                    autres.append(sg)
            if not pris and autres and all(x in ("", "n") for x in mien):
                # aucun appel ne lui donne des nombres : elle est sa première version
                for i, t in bons(f, [(i, t) for i, t in enumerate(autres[0]) if t not in ("", "n", "v")]):
                    poser_type(f, i, t)
                    change = True
                if change and f.libre[1] and (f.rtype in FLOTTANTS or fin_plate(f.rtype) in FINS_FLOTTANTES):
                    f.rtype = "e"                 # 0.947 : ce qu'elle rend dépend de ce qu'elle reçoit (x * 0.5)
                    rtabflot.discard(f.nom)
                    rtab.pop(f.nom, None)
                autres = [] if change else autres[1:]
            for sg in autres:
                v = [(i, t) for i, t in enumerate(sg) if t not in ("", "n", "v")]
                if len(bons(f, v)) != len(v):
                    continue
                g = copy.copy(f)
                g.nom, g.ptypes, g.tabe = f"{f.nom}__v{len(versions.get(f.nom, {})) + 2}", list(f.ptypes_ecrits), dict(f.tabe_ecrits)
                g.rtype, g.tabe_r = f.r_ecrit
                g.ptypes_ecrits, g.tabe_ecrits, g.r_ecrit = f.ptypes_ecrits, f.tabe_ecrits, f.r_ecrit
                for i, t in enumerate(sg):
                    if t not in ("", "n", "v"):
                        poser_type(g, i, t)
                versions.setdefault(f.nom, {})[sg] = g
                fs.append(g)
                par_nom[g.nom] = g
                uplets_neufs(g, f)
                if g.rtype != "e":
                    poser_type(g, None, g.rtype)
                groupes.append([g])
                sales.add(len(groupes) - 1)
                if len(groupes) > 20000:
                    raise VtxError(f"ligne {f.ligne} : « {f.nom} » a trop de versions : écrivez les types de ses paramètres")
                change = True
            if change:
                sales |= appelants.get(f.nom, set()) | {k for k, g in enumerate(groupes) if f in g}
                tard[0] = False
                break
        if not change:
            break
    for f in miennes:
        ts = [t for t in getattr(f, "rend_types", ()) if t is not None]
        if f.libre and f.libre[1] and f.rtype == "e" and not f.tabe_r and len(ts) + f.rend_nombre > 1 \
                and any(t == "t" or t[:2] == "e[" or est_tab(t) for t in ts):
            a, b = ([dire_rendu(t) for t in ts] + ["entier"])[:2]
            raise VtxError(f"ligne {f.ligne} : « {f.nom} » rend tantôt un {a}, tantôt un {b} : une fonction rend une seule sorte de valeurs")
    for q in sorted(libres & set(nombres)):
        if any(t == "t" for (q_, _k), v in recus.items() if q_ == q for t, _z in v):
            l = min(nombres[q])
            raise VtxError(f"ligne {l} : le champ « {q[1]} » de {lisible(q[0])} reçoit des textes et des nombres : écrivez son type "
                           f"({q[1]}: texte, ou {q[1]}: entier)")


def dire_rendu(t):
    return "entier" + t[1:] if t[:2] == "e[" else t[2:] if est_ref(t) else "dico" if t[:2] in ("D:", "N:") else "flottant" if t in FLOTTANTS \
        else "logique" if t == "q" else dire_type(t)


def est_dico(t):
    """0.943 : le type d'un dictionnaire : « D:T » (dico[T]), « N:T » (dico_nombres[T])"""
    return isinstance(t, str) and t[:2] in ("D:", "N:")


NOMBRES_ECRITS = {"fnombre": "f", "wnombre": "w", "xnombre": "x", "qnombre": "q"}
LETTRES_NOMBRES = ("x", "f", A_NAITRE, "w", "q")


def dire_type(t):
    if est_anid(t):
        return dire_type(t[2:]) + "[]"
    if est_tabref(t):
        return t[2:] + "[]"
    return {"F": "flottant[]", "L": "logique[]", "t": "texte", "f": "flottant_64"}.get(t, "entier")


def est_tabref(t):
    """0.933 : le type d'un tableau de structures (Nom[]) : « R:Nom »."""
    return isinstance(t, str) and t.startswith("R:")


def bits_flottant(n):
    """Les bits du flottant (quaternaire, 64 bits) le plus proche de l'entier n (exact pour |n| < 2^51)."""
    return Q64.de_entier(n)


def en_bits_de(k, v):
    """0.947 : une valeur rangée dans un tableau de flottants de lettre k : ses bits, à cette largeur"""
    if k == flt():
        return en_bits(v)
    neg = v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0)
    x, l = v[3] if neg else v, ligne_de(v)
    b = x[1] if x[0] == "fnombre" else Q64.de_entier(x[1]) if x[0] == "nombre" and x[1] < 1 << 20 else None
    if b is None:
        return ("appel", "bits", [("appel", "flottant_64", [v], l)], l)
    return ("nombre", Q64.neg(b) if neg else b)


def en_bits(v):
    """Une valeur rangée dans un tableau de flottants : ses bits ; un nombre écrit est converti dès la compilation."""
    if not COMPAT_64 and not ENTIER_LARGE:
        # 0.939 : « dunon; » : un tableau de flottants range des flottants de 64 bits (comme vtxc128 depuis la 0.859c)
        if v[0] == "fnombre":
            return ("nombre", v[1])
        neg = v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0)
        if neg and v[3][0] == "fnombre":
            return ("nombre", Q64.neg(v[3][1]))
        if v[0] == "nombre":
            return ("nombre", bits_flottant(v[1]))
        if neg and v[3][0] == "nombre":
            return ("nombre", bits_flottant(-v[3][1]))
        return ("appel", "bits", [("appel", "flottant", [v], ligne_de(v))], ligne_de(v))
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
    f = ("fnombre",) if COMPAT_64 else ("fnombre", "xnombre")          # 0.939 : les deux, comme vtxc128
    return v[0] in f or (v[0] == "bin" and v[1] == "-" and v[2] == ("nombre", 0) and v[3][0] in f)


def sans_type_texte(x):
    if isinstance(x, list):
        return [sans_type_texte(y) for y in x]
    if isinstance(x, tuple) and x:
        if x[0] == "soit" and len(x) > 4 and (x[4] == "t" or est_tab(x[4]) or est_dico(x[4])):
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


RIEN_A_LANCER = [""]


def _noms_poses(x, r, aussi=False):
    """les variables que x déclare (soit, pour) : nom -> la ligne de la première ; aussi : celles à qui il donne une valeur"""
    if isinstance(x, list):
        for y in x:
            _noms_poses(y, r, aussi)
    elif isinstance(x, tuple) and x:
        # (un champ peut s'appeler « var » : (son nom, sa valeur) n'est pas une instruction)
        if len(x) > 3 and isinstance(x[1], str):
            if x[0] == "soit" or aussi and x[0] == "affecter":
                r.setdefault(x[1], x[3])
            elif x[0] in ("pour", "segments"):
                r.setdefault(x[1], x[5])
        for y in x[1:]:
            if isinstance(y, (list, tuple)):
                _noms_poses(y, r, aussi)


INSTRUCTIONS_A_LIGNE = {"expr", "retour", "ecrire", "ecrire_champ", "affecter", "si", "tantque"}


def _derniere_valeur(s):
    """le dernier « si » d'un selon : les valeurs déjà prises, un bit chacune (rangé par _selons)"""
    return SELONS.get(id(s), 0)


def _selons(x):
    """pour chaque « si __selonN == une des quatre valeurs » : les valeurs prises par lui et par ceux d'avant"""
    if isinstance(x, list):
        for y in x:
            _selons(y)
        return
    if not isinstance(x, tuple) or not x:
        return
    if x[0] == "si" and id(x) not in SELONS:
        s, pris, qui = x, 0, None
        while True:
            c = s[1]
            if not (c[0] == "bin" and c[1] == "==" and c[2][0] == "var" and str(c[2][1]).startswith("__selon") and c[3][0] == "qnombre"
                    and qui in (None, c[2][1])):
                break
            qui, pris = c[2][1], pris | 1 << c[3][1]
            SELONS[id(s)] = pris
            if not (isinstance(s[3], list) and len(s[3]) == 1 and s[3][0][0] == "si"):
                break
            s = s[3][0]
    for y in x[1:]:
        if isinstance(y, (list, tuple)):
            _selons(y)


SELONS = {}


class _Inconnue(Exception):
    pass


def valeurs_lues(fs):
    """0.957 : une variable se lit quand elle a sûrement une valeur. Avant, « si c { soit r = 1; } afficher(r); » montrait 0 quand c est faux, sans un
    mot. On suit chaque fonction du programme, instruction après instruction : « sûr » est ce qui a une valeur par tous les chemins, « possible » ce qui
    en a une par l'un d'eux. Les deux compilateurs : le même parcours, le même refus (le premier dans l'ordre du texte)."""
    fautes = []
    if not any(f.nom == "principal" for f in fs):
        return
    SELONS.clear()
    for f in fs:
        _selons(f.corps)
        poses = {}
        _noms_poses(f.corps, poses)
        suivis = {v for v in poses if v not in f.params and not v.startswith("__")}
        if not suivis:
            continue

        def lire(e, sur, possible, ligne):
            if isinstance(e, list):
                for y in e:
                    lire(y, sur, possible, ligne)
            elif isinstance(e, tuple) and e:
                if e[0] == "var" and isinstance(e[1], str):
                    v = e[1]
                    if v in suivis and v not in sur:
                        ici = e[2] if len(e) > 2 and e[2] else ligne
                        n = poses[v]
                        if v in possible:
                            raise _Inconnue(ici, f"ligne {ici} : « {v} » est inconnue dans certains cas : elle ne reçoit sa valeur que si l'on passe par "
                                           f"la ligne {lieu_mot(n) & 0xFFFF} ; donnez-lui une valeur avant")
                        raise _Inconnue(ici, f"ligne {ici} : « {v} » est encore inconnue ici : elle ne reçoit sa valeur qu'à la ligne {lieu_mot(n) & 0xFFFF}")
                    return
                for y in e[1:]:
                    if isinstance(y, (list, tuple)):
                        lire(y, sur, possible, ligne)

        def boucle(corps, sur, possible, var):
            """le corps d'une boucle : joué peut-être, et plusieurs fois"""
            dedans = {}
            _noms_poses(corps, dedans, True)
            possible |= set(dedans)
            suite(corps, sur | ({var} if var else set()), set(possible))

        def suite(b, sur, possible):
            """joue b ; rend faux si l'on n'arrive jamais à sa fin (la suite n'est pas lue)"""
            for s in b or []:
                g = s[0]
                if g in ("soit", "affecter"):
                    lire(s[2], sur, possible, s[3])
                    sur.add(s[1])
                    possible.add(s[1])
                elif g == "si":
                    lire(s[1], sur, possible, s[4])
                    s1, p1, s2, p2 = set(sur), set(possible), set(sur), set(possible)
                    a, z = suite(s[2], s1, p1), suite(s[3], s2, p2)
                    if not s[3] and _derniere_valeur(s) == 15:
                        z = False                         # selon l { vrai … faux … inconnu … variable … } : il n'y a pas de cinquième cas
                    if not a and not z:
                        return False
                    ici = s1 & s2 if a and z else s1 if a else s2
                    sur.clear()
                    sur |= ici
                    possible |= p1 | p2
                elif g == "tantque":
                    lire(s[1], sur, possible, s[3])
                    boucle(s[2], sur, possible, None)
                elif g in ("pour", "segments"):
                    lire(s[2], sur, possible, s[5])
                    lire(s[3], sur, possible, s[5])
                    boucle(s[4], sur, possible, s[1])
                    sur.add(s[1])
                    possible.add(s[1])
                elif g in ("retour", "arreter", "continuer"):
                    lire(list(s[1:]), sur, possible, s[-1] if isinstance(s[-1], int) else 0)
                    return False
                elif g == "bloc":
                    if not suite(s[1], sur, possible):
                        return False
                else:
                    lire(list(s[1:]), sur, possible, s[-1] if isinstance(s[-1], int) else 0)
            return True

        try:
            suite(f.corps, set(f.params), set(f.params))
        except _Inconnue as e:
            fautes.append(e)
    if fautes:
        raise VtxError(min(fautes, key=lambda e: e.args[0]).args[1])


def noms_inconnus(fs):
    """0.957 : un nom que rien ne déclare se dit même dans une fonction que rien n'appelle (avant, elle n'était pas regardée)"""
    if not any(f.nom == "principal" for f in fs):
        return                           # rien à lancer : un module, qui se sert de ce que le programme lui donne ; on le dit, et rien d'autre
    for f in fs:
        if getattr(f, "origine", "") == "prélude":
            continue
        poses = {}
        _noms_poses(f.corps, poses)

        def lire(x, ligne):
            if isinstance(x, list):
                for y in x:
                    lire(y, y[-1] if isinstance(y, tuple) and len(y) > 1 and isinstance(y[-1], int) and y[0] in INSTRUCTIONS_A_LIGNE else ligne)
            elif isinstance(x, tuple) and x:
                if x[0] in ("var", "affecter") and isinstance(x[1], str) and x[1] not in poses and x[1] not in f.params:
                    raise VtxError(f"ligne {x[2] if x[0] == 'var' and len(x) > 2 and x[2] else ligne} : variable « {x[1]} » inconnue")
                for y in x[1:]:
                    if isinstance(y, (list, tuple)):
                        lire(y, ligne)
        lire(f.corps, f.ligne)


def rien_a_lancer(fs):
    """0.945 : un programme fait de fonctions que personne n'appelle : la faute nomme la dernière, et dit quoi écrire"""
    siennes = [f for f in fs if f.nom[0] != "_" and f.ligne > 0 and not lieu_mot(f.ligne) >> 16]
    RIEN_A_LANCER[0] = ""
    if siennes:
        f = max(siennes, key=lambda f: f.ligne)
        RIEN_A_LANCER[0] = (f"ligne {f.ligne} : il n'y a rien à lancer : « {f.nom} » est écrite, mais aucune phrase ne l'appelle"
                            f" (écrivez « {f.nom}({'…' if f.params else ''}) » après elle, sans retrait)")


def _compiler(src, prelude=True, optim=True, partition=True, melange=None, remplacer=None):
    if remplacer is None:
        PROVENANCE_PLACE[0] = PROVENANCE_DEBUT
    HEXAS.clear()
    regler_largeur(ENTIER_LARGE_DEFAUT and not COMPAT_64)   # le langage du SPU-64 sur Lugus : l'entier de Dunon
    a = Analyseur(lexer(src))
    a.compat = COMPAT_64
    fs = a.programme()
    rien_a_lancer(fs)
    surcharger(fs)
    valeurs_lues(fs)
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
    if any(f.nom == "__constantes" for f in fs):
        for f in fs:
            if f.nom == "principal":
                f.corps = [("expr", ("appel", "__constantes", [], 0), 0)] + f.corps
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
    montre = ce_qui_se_montre(a)
    trampoline = resoudre_valeurs(fs)          # 0.940 : d'abord : le type d'une fonction en valeur peut être relatif
    noms_inconnus(fs)
    typer_relatifs(fs, a.types_champs, a.lignes_champs)
    typer_textes(fs, a.types_champs, montre)
    for f in fs:
        if getattr(f, "origine", "") != "prélude":
            f.corps = signer_doux(f.corps)
    if not COMPAT_64:                          # 0.939 : « dunon; » : flottant(), pi()… restent ceux de 64 bits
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
                       "__borne": ({(3, 0, 1 << 24)}, set()), "__borne_n": (set(), set()), "gemv": ({(2, 0, 1 << 24)}, {(2, 0, 1 << 24)}),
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
     "fonction principal() { sortie(5 / 0 sinon 9); sortie(5 % 0 sinon 8); sortie(-1); sortie(6 & 3 == 2); }",
     (), [9, 8, 2 ** 64 - 1, 1]),
    ("SPU-64 : suffixes LL et Q (128 bits), point profond, deux points profonds",
     "fonction principal() { sortie(#0123456789ABCDEF); sortie(bas(#0123456789ABCDEF_FEDCBA9876543210)); "
     "sortie(haut(#0123456789ABCDEF_FEDCBA9876543210)); soit w = 5LL; sortie(w * w); sortie(bits(1.0)); }",
     (), [0x0123456789ABCDEF,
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
     'structure S { n: entier_64, m } fonction triple(x: entier_64): entier_64 {     retour x * 3; } fonction principal() {     soit a: entier_64 = 18446744073709551615;     sortie(a + 1);     soit b: entier_64 = a * a;     sortie(b);     sortie(a .< 0);     sortie(a < 5);     soit c: entier_64 = 0 - 7;     sortie(c);     sortie(c ./ 2);     sortie(c .>> 1);     sortie(c .% 3);     sortie(~c);     soit e: entier = c;     sortie(e + 1);     sortie(entier_64(340282366920938463463374607431768211455));     sortie(entier_64(0.0 - 5.0));     sortie(entier_128_signe(c));     soit w: entier_128 = c;     sortie(entier(w));     sortie(abs(c));     sortie(min(c, 5));     sortie(max(c, 5));     sortie(triple(a));     soit d = c + 2;     sortie(d);     sortie(entier(flottant_signe(c)));     soit s = S { n: 0 - 1, m: 0 - 1 };     sortie(s.n);     s.n = s.n + 2;     sortie(s.n);     sortie(c << 60);     sortie(a / 0 sinon a); } ',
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
    ("Lugus : la variable de boucle de deux niveaux au-dessus, le type d'une fonction sans nom, l'entier_64 signé (0.859v)",
     'fonction principal() { soit fs = [0]; retirer(fs); pour i dans 0..3 { ajouter(fs, fonction() { retour fonction() { retour i * 7; }; }); } pour k dans fs { soit kk = k(); sortie(kk()); } soit v: flottant = 1.5; soit h = fonction(): flottant { retour v * v; }; sortie(entier(h() * 100.0)); soit a: entier_64 = entier_64(0 - 17); sortie(a ./ entier_64(5)); sortie(abs(a)); } ', (), [0, 7, 14, 225, 18446744073709551613, 17]))
TESTS_128.append(
    ("Lugus : quitter(code) arrête le programme et rend son code (0.859w)",
     'fonction principal() { sortie(5); quitter(7); sortie(6); } ', (), [5]))

ERREURS_128 = [
    ("Lugus : un point ne s'additionne pas", "fonction principal() { soit p = #FF8000 + #000001; }"),
    ("Lugus : champ inconnu d'un point", "fonction principal() { soit p = #FF8000; sortie(p.a); }"),
    ("Lugus : poids de melanger écrit", "fonction principal() { soit k = 3; soit p = melanger(#FF8000, #000000, k); }"),
    ("Lugus : un flottant de 128 bits ne se range pas en 64 sans le dire", "fonction principal() { soit x = 1.5; soit d: flottant_64 = x; }"),
    ("Lugus : arrêter ne sort pas d'un essayer (0.859t)",
     "fonction principal() { pour i dans 0..3 { essayer { si i == 1 { arrêter; } } sinon (e) { sortie(1); } } }"),
    ("Lugus : une fonction sans nom ne change pas la variable de boucle (0.859u)",
     "fonction principal() { pour i dans 0..3 { soit f = fonction() { i = 5; retour i; }; sortie(f()); } }"),
]

ERREURS = [
    ("SPU-64 : écrire dans le code (ADN) arrête la machine", "fonction principal() { @0[3] = 1; }"),
    ("SPU-64 : écrire dans un texte fixé", "fonction principal() { soit t = copier_arn(\"ab\"); fixer(t); changer_car(t, 0, 66); }"),
    ("plus de nombres de 32 bits (0.948) : entier_32", "fonction principal() { soit b: entier_32 = 5; }"),
    ("plus de nombres de 32 bits (0.948) : flottant_32()", "fonction principal() { sortie(flottant_32(1)); }"),
    ("plus de nombres de 32 bits (0.948) : 5S", "fonction principal() { sortie(5S); }"),
    ("plus de nombres de 32 bits (0.948) : 1.5S", "fonction principal() { sortie(1.5S); }"),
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
    ("syntaxe : deux phrases collées", "fonction principal() { soit a = 1 soit b = 2; }"),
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
                    larg = {1: ".64"}.get((h >> 32) & 15, "")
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
        e = dire_lieu(str(e))
        print(f"erreur : {e}", file=sys.stderr)
        m = re.match(r"ligne (\d+)(?! de )(?!\d)", e)
        if m:
            lignes = open(sys.argv[2], encoding="utf-8").read().splitlines()
            if 1 <= int(m.group(1)) <= len(lignes):
                print(f"    {lignes[int(m.group(1)) - 1].strip()}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
