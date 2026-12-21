#!/usr/bin/env python3
"""SPU-64 : la machine de référence (Python) et son assembleur. Spécification : docs/specification-spu64.md.

Un mot = un point profond #RRRRGGGGBBBBAAAA (64 bits, 32 quits). Une instruction : opération (16 bits), d, s, t, u
(4 bits chacun), imm (32 bits). Adresse longue : étage (bits 63-62), fréquence (47-24), #RRGGBB (23-0).

    python3 spu64.py asm  prog.s64        assemble et lance
    python3 spu64.py corpus FICHIER       une ligne par programme : « mots;entrées » -> « pas|sorties|mémoire »"""
import os
import re
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qflot import Q32, Q64, vers_ieee64, de_ieee64  # noqa: E402

M64 = (1 << 64) - 1
M48 = (1 << 48) - 1
M32 = (1 << 32) - 1
PILE = 0x7FFFFFFF
TAILLE_X, TAILLE_Y = 14680058, 14680059      # taille de l'image (étage 3, fréquence 0), comme au SPU-32

OPS = {
    "NOP": (0x00, "none"), "ADD": (0x01, "rrr"), "SUB": (0x02, "rrr"), "MUL": (0x03, "rrr"),
    "SHL4": (0x04, "rr"), "SHR4": (0x05, "rr"), "ADDI": (0x06, "rri"), "SUBI": (0x07, "rri"),
    "SHL": (0x08, "rrr"), "SHR": (0x09, "rrr"), "LDI": (0x0A, "ldi"), "MOV": (0x0B, "rr"),
    "DIV": (0x0C, "rrr"), "MOD": (0x0D, "rrr"), "CMP": (0x0E, "cmp"), "CMPI": (0x0F, "cmpi"),
    "MIN": (0x10, "rrr"), "MAX": (0x11, "rrr"), "CMP3": (0x12, "rr"), "ADDM4": (0x13, "rrr"),
    "AND": (0x14, "rrr"), "OR": (0x15, "rrr"), "XOR": (0x16, "rrr"), "SAR": (0x17, "rrr"),
    "LDIS": (0x18, "ri"), "LDIU": (0x19, "ri"), "DIVS": (0x1A, "rrr"), "MODS": (0x1B, "rrr"),
    "ZEXT32": (0x1C, "rr"), "SEXT32": (0x1D, "rr"), "MULHS": (0x1E, "rrr"), "ETG": (0x1F, "rri"), "ETGX": (0x22, "rrr"),
    "LD": (0x20, "mem"), "ST": (0x21, "mem"), "IN": (0x23, "in"), "OUT": (0x24, "out"),
    "LDF": (0x25, "off"), "STF": (0x26, "off"), "PUSH": (0x27, "out"), "POP": (0x28, "in"),
    "LDX": (0x29, "rrr"), "STX": (0x2A, "rrr"), "LDT": (0x2C, "rrri"), "STT": (0x2D, "rrri"),
    "JMP": (0x30, "jump"), "JZ": (0x31, "jump"), "JNZ": (0x32, "jump"), "CALL": (0x33, "jump"),
    "RET": (0x34, "none"), "JC": (0x35, "jump"), "JNC": (0x36, "jump"),
    "GDOT": (0x38, "rrr"), "GEMV": (0x39, "none"), "HALT": (0x3F, "none"),
    "FADD": (0x40, "rrr"), "FSUB": (0x41, "rrr"), "FMUL": (0x42, "rrr"), "FDIV": (0x43, "rrr"),
    "FEQ": (0x44, "rrr"), "FLT": (0x45, "rrr"), "FLE": (0x46, "rrr"), "FSQRT": (0x47, "rr"),
    "ITOF": (0x48, "rr"), "ITOFS": (0x49, "rr"), "FTOI": (0x4A, "rr"), "FROUND": (0x4B, "rr"),
    "ADC": (0x4C, "rrr"), "SBC": (0x4D, "rrr"), "MULHU": (0x4E, "rrr"), "QEGAL": (0x4F, "rrr"), "COMPTE": (0x50, "rr"),
    "ENTC": (0x51, "rr"), "SORC": (0x52, "rrr"), "SYS": (0x53, "rrr"),
    "LDQ": (0x54, "rrr"), "STQ": (0x55, "rrr"),
    "ET4": (0x56, "rrr"), "OU4": (0x57, "rrr"), "NON4": (0x58, "rr"), "ANTI": (0x59, "rr"), "EXQ": (0x5A, "rrr"),
    "FNEG": (0x5B, "rr"), "FETAT": (0x5C, "rr"), "FCMP": (0x5D, "rrr"), "MARQUE": (0x5E, "marque"), "BRIN": (0x5F, "rr"),
    "SADD": (0x60, "rrr"), "SSUB": (0x61, "rrr"), "SMUL": (0x62, "rrr"), "SDIV": (0x63, "rrr"),
    "SEQ": (0x64, "rrr"), "SLT": (0x65, "rrr"), "SLE": (0x66, "rrr"), "SSQRT": (0x67, "rr"),
    "STOF": (0x68, "rr"), "FTOS": (0x69, "rr"), "SNEG": (0x6A, "rr"),
    "FVIEEE": (0x6C, "rr"), "FDIEEE": (0x6D, "rr"),
}
NOMS = {code: nom for nom, (code, _) in OPS.items()}



# ---- les cubes sur disque : le miroir inversé et l'ombre (comme vtx-rs/src/miroir.rs). À côté de chaque cube, son
# anti-cube (« anti » devant le nom : l'opposé par le centre, valeurs complémentées et places opposées, #FFFFFF - adresse) et son ombre (« ombre » à la place de
# « cube ») : pour chaque page et chaque colonne GG, neuf mots en ou exclusif, o0 sur les 256 mots BB, ok sur ceux dont
# le bit k de BB vaut 1 ; une erreur par colonne s'y retrouve (o0) et s'y situe (les ok). À la lecture : vrai (2) tout
# s'accorde, faux (1) réparé, variable (3) contradiction que rien ne tranche, inconnu (0) rien.
_MOTS = 65536


def hors_du_tableau(ligne, indice, n):
    """0.70 : le message d'un t[i] hors de son tableau (LDT, STT, et le service 33 de __borne)"""
    return (f"ligne {ligne} : t[{indice}] est hors du tableau (sa longueur : {n}, les indices vont de 0 à "
            f"{n - 1 if n else 'rien : il est vide'}) ; la machine s'arrête plutôt que de lire ou d'écrire à côté")


def _prefixe(chemin, avant):
    d, n = os.path.split(chemin)
    return os.path.join(d, avant + n)


def _chemin_ombre(chemin):
    d, n = os.path.split(chemin)
    return os.path.join(d, n.replace("cube", "ombre", 1))


def _entete_avec(entete, quoi):
    return entete[:3] + quoi + entete[6:]


def _format(entete):
    if entete == b"VTXCU128":
        return (16, _MOTS // 4)          # Lugus, le SPU-128 : mots de 16 octets, et leurs brins
    return (8, _MOTS // 4) if entete == b"VTXCUB64" else (4, 0)


def _taille_ombre(mot):
    """Les mots de l'ombre : 8 octets (comme ceux du SPU-64, et pour le SPU-32), 16 pour Lugus."""
    return 16 if mot == 16 else 8


def _pages(corps, fmt):
    mot, suite = fmt
    t = 4 + _MOTS * mot + suite
    m, i = {}, 0
    while i + t <= len(corps):
        m[int.from_bytes(corps[i:i + 4], "little")] = bytes(corps[i + 4:i + t])
        i += t
    return m


def _retourner(page, fmt):
    """La page vue par le centre du cube : le mot GGBB passe en #FFFF - GGBB (les brins aussi) ; deux fois, elle revient."""
    mot, suite = fmt
    n = _MOTS * mot
    mots = [page[j * mot:(j + 1) * mot] for j in range(_MOTS)]
    r = bytearray(b"".join(reversed(mots)))
    if suite:
        br = page[n:]
        nb = bytearray(suite)
        for j in range(_MOTS):
            q = (br[j // 4] >> (2 * (j % 4))) & 3
            if q:
                i = _MOTS - 1 - j
                nb[i // 4] |= q << (2 * (i % 4))
        r += nb
    return bytes(r)


def _mots(page, mot):
    return [int.from_bytes(page[j * mot:(j + 1) * mot], "little") for j in range(_MOTS)]


def _ombre_page(page, mot):
    w = _mots(page, mot)
    o = [0] * (256 * 9)
    for gg in range(256):
        b = gg * 9
        for bb in range(256):
            v = w[gg * 256 + bb]
            if v:
                o[b] ^= v
                for k in range(8):
                    if bb >> k & 1:
                        o[b + 1 + k] ^= v
    return o


def _juger(calc, lue):
    d = [calc[k] ^ lue[k] for k in range(9)]
    if not any(d):
        return ("juste",)
    if d[0] == 0:
        return ("juste",) if sum(1 for x in d if x) == 1 else ("fausse",)
    bb = 0
    for k in range(8):
        if d[1 + k] == d[0]:
            bb |= 1 << k
        elif d[1 + k]:
            return ("fausse",)
    return ("rectifiable", bb, d[0])


# 0.934 : le format creux de Lugus (0.918 : vtx-rs/src/miroir.rs, vtxc/runtime_x64.vtx), le même octet pour octet ici :
#   le cube « VTXCR128 » : par page, la clé (4), N (4), N fois la place (2) et le mot (16), M (4), M fois la place (2) et
#   le brin (1) ; l'anti-cube « VTXAR128 » : les mêmes, pages et places retournées, tout complémenté après l'en-tête ;
#   l'ombre « VTXOR128 » : la clé, N, N fois la place (2, de 0 à 2 303) et le mot (16). Un fichier plein se lit toujours.
CREUX_128 = (b"VTXCR128", b"VTXAR128", b"VTXOR128")


def _creux_page(page, retourne):
    mot, suite = 16, _MOTS // 4
    mots, brins = [], []
    for j in range(_MOTS):
        q = _MOTS - 1 - j if retourne else j
        v = page[q * mot:(q + 1) * mot]
        if any(v):
            mots.append(j.to_bytes(2, "little") + v)
    b = _MOTS * mot
    for j in range(_MOTS):
        q = _MOTS - 1 - j if retourne else j
        x = (page[b + q // 4] >> (2 * (q % 4))) & 3
        if x:
            brins.append(j.to_bytes(2, "little") + bytes([x]))
    return (len(mots).to_bytes(4, "little") + b"".join(mots) + len(brins).to_bytes(4, "little") + b"".join(brins))


def _page_de_creux(b, i, retourne):
    """une page creuse (après sa clé) en page pleine : (la page, la position après), ou None"""
    mot = 16
    p = bytearray(_MOTS * mot + _MOTS // 4)
    if i + 4 > len(b):
        return None
    n = int.from_bytes(b[i:i + 4], "little")
    i += 4
    for _ in range(n):
        if i + 18 > len(b):
            return None
        j = int.from_bytes(b[i:i + 2], "little")
        q = _MOTS - 1 - j if retourne else j
        p[q * mot:(q + 1) * mot] = b[i + 2:i + 18]
        i += 18
    if i + 4 > len(b):
        return None
    m = int.from_bytes(b[i:i + 4], "little")
    i += 4
    base = _MOTS * mot
    for _ in range(m):
        if i + 3 > len(b):
            return None
        j = int.from_bytes(b[i:i + 2], "little")
        q = _MOTS - 1 - j if retourne else j
        p[base + q // 4] |= (b[i + 2] & 3) << (2 * (q % 4))
        i += 3
    return bytes(p), i


def _plein_de_creux(b):
    """les octets pleins (comme ecrire_double les écrivait avant la 0.918) d'un cube, d'un anti-cube ou d'une ombre
    creux ; None si ce n'est pas un fichier creux de Lugus"""
    tete = bytes(b[:8])
    if tete == CREUX_128[0] or tete == CREUX_128[1]:
        anti = tete == CREUX_128[1]
        corps = bytes(255 - x for x in b[8:]) if anti else bytes(b[8:])
        out, i = [], 0
        while i + 4 <= len(corps):
            k = int.from_bytes(corps[i:i + 4], "little")
            r = _page_de_creux(corps, i + 4, anti)
            if r is None:
                break
            pg, i = r
            if anti:
                pg = _retourner(pg, _format(b"VTXCU128"))      # la page pleine de l'anti-cube : retournée
            out.append(k.to_bytes(4, "little") + pg)
        c = b"".join(out)
        if anti:
            return _entete_avec(b"VTXCU128", b"ANS") + bytes(255 - x for x in c)
        return b"VTXCU128" + c
    if tete == CREUX_128[2]:
        out, i = [], 8
        while i + 8 <= len(b):
            k = int.from_bytes(b[i:i + 4], "little")
            n = int.from_bytes(b[i + 4:i + 8], "little")
            i += 8
            o = [0] * (256 * 9)
            for _ in range(n):
                if i + 18 > len(b):
                    break
                o[int.from_bytes(b[i:i + 2], "little")] = int.from_bytes(b[i + 2:i + 18], "little")
                i += 18
            out.append(k.to_bytes(4, "little") + b"".join(v.to_bytes(16, "little") for v in o))
        return _entete_avec(b"VTXCU128", b"OMB") + b"".join(out)
    return None


def _ecrire_creux(chemin, octets):
    fmt = _format(octets[:8])
    pages = _pages(octets[8:], fmt)
    c = [CREUX_128[0]] + [k.to_bytes(4, "little") + _creux_page(pages[k], False) for k in sorted(pages)]
    with open(chemin, "wb") as h:
        h.write(b"".join(c))
    corps = b"".join(((k & ~255) | (255 - (k & 255))).to_bytes(4, "little") + _creux_page(pages[k], True)
                     for k in sorted(pages, reverse=True))
    with open(_prefixe(chemin, "anti"), "wb") as h:
        h.write(CREUX_128[1] + bytes(255 - x for x in corps))
    o = [CREUX_128[2]]
    for k in sorted(pages):
        om = _ombre_page(pages[k], 16)
        nz = [(i, v) for i, v in enumerate(om) if v]
        o.append(k.to_bytes(4, "little") + len(nz).to_bytes(4, "little")
                 + b"".join(i.to_bytes(2, "little") + v.to_bytes(16, "little") for i, v in nz))
    with open(_chemin_ombre(chemin), "wb") as h:
        h.write(b"".join(o))


def ecrire_double(chemin, octets):
    if octets[:8] == b"VTXCU128":
        _ecrire_creux(chemin, octets)            # 0.934 : Lugus range creux, comme la machine Rust et le code machine
        return
    with open(chemin, "wb") as h:
        h.write(octets)
    mot, suite = _format(octets[:8])
    # l'anti-cube : chaque page à sa place opposée (255 - k), chaque mot à la sienne (#FFFF - GGBB), tout complémenté
    pages = _pages(octets[8:], (mot, suite))
    # 0.64b : les bits au-dessus du 8e (l'étage d'une page d'un cube mère) restent tels quels
    corps = b"".join(((k & ~255) | (255 - (k & 255))).to_bytes(4, "little") + _retourner(pg, (mot, suite)) for k, pg in sorted(pages.items(), reverse=True))
    with open(_prefixe(chemin, "anti"), "wb") as h:
        h.write(_entete_avec(octets[:8], b"ANS") + bytes(255 - x for x in corps))
    o = [_entete_avec(octets[:8], b"OMB")]
    for k, p in sorted(_pages(octets[8:], (mot, suite)).items()):
        o.append(k.to_bytes(4, "little") + b"".join(v.to_bytes(_taille_ombre(mot), "little") for v in _ombre_page(p, mot)))
    with open(_chemin_ombre(chemin), "wb") as h:
        h.write(b"".join(o))


def lire_double(chemin, entete):
    """Rend (contenu retenu ou None, état de Belnap) ; ce qui a été réparé est réécrit."""
    def lire(c, e):
        try:
            with open(c, "rb") as h:
                b = h.read()
        except OSError:
            return None
        if e[:8] in (b"VTXCU128", _entete_avec(b"VTXCU128", b"ANS"), _entete_avec(b"VTXCU128", b"OMB")) \
                and b[:8] in CREUX_128:
            b = _plein_de_creux(b)               # 0.934 : un fichier creux, lu comme le plein qu'il range
            if b is None:
                return None
        return b if b[:8] == e else None
    fmt = _format(entete)
    mot, suite = fmt
    p = lire(chemin, entete)
    a = lire(_prefixe(chemin, "anti"), _entete_avec(entete, b"ANS"))
    if p is None and a is None:
        return None, 0
    ob = lire(_chemin_ombre(chemin), _entete_avec(entete, b"OMB"))
    ombres = None
    if ob is not None:
        oz = _taille_ombre(mot)
        ombres, t, i = {}, 4 + 256 * 9 * oz, 8
        while i + t <= len(ob):
            k = int.from_bytes(ob[i:i + 4], "little")
            ombres[k] = [int.from_bytes(ob[i + 4 + oz * j:i + 4 + oz * (j + 1)], "little") for j in range(256 * 9)]
            i += t
    pp = _pages(p[8:], fmt) if p is not None else {}
    pa = {}
    if a is not None:
        # l'anti-cube relu : complémenté, puis chaque page et chaque mot remis à leur place
        pa = {(k & ~255) | (255 - (k & 255)): _retourner(pg, fmt) for k, pg in _pages(bytes(255 - x for x in a[8:]), fmt).items()}
    rang = {0: 0, 2: 1, 1: 2, 3: 3}
    etat = 2
    ombre_fausse = ombres is None and p is not None and a is not None

    def pire(e):
        nonlocal etat
        if rang[e] > rang[etat]:
            etat = e
    corps = [entete]
    for k in sorted(set(pp) | set(pa)):
        x, y = pp.get(k), pa.get(k)
        o = ombres.get(k) if ombres is not None else None
        if x is not None and x == y:
            if o is not None and _ombre_page(x, mot) != o:
                ombre_fausse = True
            page = x
        else:
            pire(1)
            if o is None:
                if x is not None and y is not None:
                    pire(3)
                page = x if x is not None else y
            else:
                cx = _ombre_page(x, mot) if x is not None else None
                cy = _ombre_page(y, mot) if y is not None else None
                r = bytearray(x if x is not None else y)
                for gg in range(256):
                    lue = o[gg * 9:gg * 9 + 9]
                    jx = _juger(cx[gg * 9:gg * 9 + 9], lue) if cx is not None else None
                    jy = _juger(cy[gg * 9:gg * 9 + 9], lue) if cy is not None else None
                    d0, d1 = gg * 256 * mot, (gg + 1) * 256 * mot
                    if jx and jx[0] == "juste":
                        r[d0:d1] = x[d0:d1]
                    elif jy and jy[0] == "juste":
                        r[d0:d1] = y[d0:d1]
                    elif (jx and jx[0] == "rectifiable") or (jy and jy[0] == "rectifiable"):
                        src, j = (x, jx) if jx and jx[0] == "rectifiable" else (y, jy)
                        r[d0:d1] = src[d0:d1]
                        q = (gg * 256 + j[1]) * mot
                        v = int.from_bytes(r[q:q + mot], "little") ^ j[2]
                        r[q:q + mot] = v.to_bytes(mot, "little")
                    else:
                        pire(3)
                if x is not None and y is not None and x[_MOTS * mot:] != y[_MOTS * mot:]:
                    pire(3)
                page = bytes(r)
        corps.append(k.to_bytes(4, "little") + page)
    corps = b"".join(corps)
    if etat == 2 and ombre_fausse and ombres is not None:
        etat = 1
    if etat == 1 or (etat == 2 and ombre_fausse):
        try:
            ecrire_double(chemin, corps)
        except OSError:
            pass
    return corps, etat


def noter_etat(machine, etat):
    """Le pire état vu depuis le dernier etat_disque() (inconnu < vrai < faux < variable)."""
    rang = {0: 0, 2: 1, 1: 2, 3: 3}
    if rang[etat] > rang[getattr(machine, "_etat_disque", 0)]:
        machine._etat_disque = etat



def lister_dossier(chemin):
    """0.62 : les noms d'un dossier, triés, un par ligne, un sous-dossier terminé par « / » (le service 28) ; None :
    absent ; False : le nom existe mais n'est pas un dossier"""
    chemin = chemin or "."
    try:
        noms = os.listdir(chemin)
    except OSError:
        return False if os.path.exists(chemin) else None
    return "".join(n + ("/" if os.path.isdir(os.path.join(chemin, n)) else "") + "\n"
                   for n in sorted(noms, key=lambda n: (n + ("/" if os.path.isdir(os.path.join(chemin, n)) else "")).encode("utf-8")))


# ---------------------------------------------------------------------------------------------------- les cubes mères (0.63)
def nom_de_mere_valide(n):
    """un nom de cube mère : de 1 à 64 caractères (lettres, chiffres, « _ », « - », les lettres accentuées du latin), sans
    « - » au bord, le dernier morceau après un « - » n'étant pas un nombre (comme Lugus en Rust, hote.rs)"""
    if not n or len(n) > 64 or n[0] == "-" or n[-1] == "-":
        return False
    for c in n:
        o = ord(c)
        if not ((c.isascii() and c.isalnum()) or c in "_-" or (0xC0 <= o <= 0xFF and o not in (0xD7, 0xF7))):
            return False
    return not all(c in "0123456789" for c in n.rsplit("-", 1)[-1])


def fnv64_texte(t):
    h = 0xCBF29CE484222325
    for c in t:
        h = ((h ^ ord(c)) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def fnv64_octets(b):
    h = 0xCBF29CE484222325
    for c in b:
        h = ((h ^ c) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def brasser64(z):
    z = (z + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return z ^ (z >> 31)


def lettre_etage(e):
    """0.64 : l'étage dans le nom d'un cube : Đ (le tau gallicum) pour l'étage 0, le code ; le chiffre pour les autres"""
    return "Đ" if e == 0 else str(e)


def nom_de_cube(chemin, tete):
    """ce que désigne un nom de fichier de cube : ("simple", e, f), ("sous", nom, e, f), ("mere", nom) ou None"""
    n = os.path.basename(chemin)
    if not n.startswith(tete + "-") or not n.endswith(".cub"):
        return None
    r = n[len(tete) + 1:-4]

    def ef(e, f):
        # 0.64 : l'étage 0 (le code) se nomme par le tau gallicum, Đ ; les étages 1 à 3 par leur chiffre
        if e not in ("Đ", "1", "2", "3") or not f or len(f) > 8 or not all(c in "0123456789" for c in f):
            return None
        return (0 if e == "Đ" else int(e), int(f)) if int(f) <= 0xFFFFFF else None
    m = r.rsplit("-", 2)
    if len(m) == 2 and ef(m[0], m[1]):
        return ("simple",) + ef(m[0], m[1])
    if len(m) == 3 and ef(m[1], m[2]):
        return ("sous", m[0]) + ef(m[1], m[2]) if nom_de_mere_valide(m[0]) else None
    if nom_de_mere_valide(r):
        return ("mere", r)
    return None


MARQUE_MERE = 0x5654584D45524532   # 0.64b : « VTXMERE2 », le format des cubes mères à quatre étages


def mere_mettre_a_jour(dossier, tete, nom, e, f, pages, fichier, large):
    """le cube mère NOM après le rangement du sous-cube (e, f), comme hote::mere_mettre_a_jour de Lugus en Rust (0.64b :
    ses quatre étages, le descripteur de l'étage e à son étage e, sur 64 bits) ; rend l'état de la relecture du cube
    mère (à noter pour etat_disque, comme Lugus en Rust le note)"""
    entete = b"VTXCU128" if large else b"VTXCUB64"
    ws = 16 if large else 8
    taille = 4 + 65536 * ws + 16384
    chemin = os.path.join(dossier, f"{tete}-{nom}.cub")
    points = {}
    b, etat = lire_double(chemin, entete)
    if b is not None and b[:8] == entete:
        k = 8
        while k + taille <= len(b):
            hp = int.from_bytes(b[k:k + 4], "little")
            base = (((hp >> 8) & 3) << 24) | ((hp & 255) << 16)
            for j in range(65536):
                v = int.from_bytes(b[k + 4 + ws * j:k + 4 + ws * j + ws], "little")
                if v:
                    points[base | j] = v
            k += taille
    if points.get(0xFFFFFD, 0) & 0xFFFFFFFFFFFFFFFF != MARQUE_MERE:
        points = {}
    points.pop(0xFFFFFE, None)
    points.pop(0xFFFFFF, None)
    indicatif = fnv64_texte(nom)
    lo = (0x200 | (pages & 0x1FF)) | ((fnv64_octets(fichier) & ((1 << 54) - 1)) << 10)
    points[(e << 24) | f] = (indicatif << 64) | lo if large else lo
    points[0xFFFFFD] = MARQUE_MERE
    somme, ou = 0, 0
    for p in sorted(points):
        w = points[p]
        g = brasser64(brasser64(brasser64(p) ^ (w >> 64)) ^ (w & 0xFFFFFFFFFFFFFFFF))
        somme, ou = (somme + g) & 0xFFFFFFFFFFFFFFFF, ou ^ g
    n = len(points) - 1
    points[0xFFFFFE] = brasser64(brasser64(brasser64(n) ^ somme) ^ ou)
    points[0xFFFFFF] = (indicatif << 64) | n if large else n
    sortie = [entete]
    for pg in sorted({p >> 16 for p in points}):
        sortie.append(pg.to_bytes(4, "little"))
        sortie.append(b"".join(points.get((pg << 16) | j, 0).to_bytes(ws, "little") for j in range(65536)))
        sortie.append(bytes(16384))
    ecrire_double(chemin, b"".join(sortie))
    return etat

class Erreur(Exception):
    pass


def instr(op, d=0, s=0, t=0, imm=0):
    return (op << 48) | (d << 44) | (s << 40) | (t << 36) | (imm & M32)


def entier(t):
    t = t.strip().lstrip("#").replace("_", "")
    if t.lower().startswith("0x"):
        return int(t, 16)
    if t.lower().startswith("0q"):
        return int(t[2:], 4)
    return int(t)


def assembler(texte):
    """Assemble ; rend les mots. Une ligne : « étiquette: OP args ; commentaire ». « .MOT v, v… » range des mots."""
    etiquettes, lignes, adr = {}, [], 0
    for brut in texte.splitlines():
        ligne = brut.split(";")[0].strip()
        while ":" in ligne:
            nom, ligne = ligne.split(":", 1)
            etiquettes[nom.strip().upper()] = adr
            ligne = ligne.strip()
        if ligne:
            lignes.append(ligne)
            t0 = ligne.split()[0].upper()
            adr += 2 if t0 == "LDI" else (len(ligne.split(None, 1)[1].split(",")) if t0 == ".MOT" else 1)

    def reg(s):
        m = re.fullmatch(r"[Rr](\d+)", s.strip())
        if not m or int(m.group(1)) > 15:
            raise Erreur(f"registre invalide : {s}")
        return int(m.group(1))

    def val(s):
        u = s.strip().upper()
        return etiquettes[u] if u in etiquettes else entier(s)

    def imm32(v, signe):
        if signe and not -(1 << 31) <= v < (1 << 31):
            raise Erreur(f"immédiat hors de 32 bits signés : {v}")
        if not signe and not 0 <= v <= M32:
            raise Erreur(f"immédiat hors de 32 bits : {v}")
        return v & M32

    mots = []
    for ligne in lignes:
        parts = ligne.split(None, 1)
        nom = parts[0].upper()
        args = [a.strip() for a in parts[1].split(",")] if len(parts) > 1 else []
        if nom == ".MOT":
            mots.extend(val(a) & M64 for a in args)
            continue
        if nom not in OPS:
            raise Erreur(f"instruction inconnue : {nom}")
        code, forme = OPS[nom]
        if forme == "none":
            mots.append(instr(code))
        elif forme == "rrr":
            mots.append(instr(code, reg(args[0]), reg(args[1]), reg(args[2])))
        elif forme == "rrri":
            mots.append(instr(code, reg(args[0]), reg(args[1]), reg(args[2]), imm32(val(args[3]), False)))
        elif forme == "rri" or forme == "mem":
            mots.append(instr(code, reg(args[0]), reg(args[1]), 0, imm32(val(args[2]) if len(args) > 2 else 0, True)))
        elif forme == "rr":
            mots.append(instr(code, reg(args[0]), reg(args[1])))
        elif forme == "ri":
            mots.append(instr(code, reg(args[0]), 0, 0, imm32(val(args[1]), code == 0x18)))
        elif forme == "cmp":
            mots.append(instr(code, 0, reg(args[0]), reg(args[1])))
        elif forme == "cmpi":
            mots.append(instr(code, 0, reg(args[0]), 0, imm32(val(args[1]), True)))
        elif forme == "marque":
            mots.append(instr(code, 0, reg(args[0]), reg(args[1]), imm32(val(args[2]), True)))
        elif forme == "in":
            mots.append(instr(code, reg(args[0])))
        elif forme == "out":
            mots.append(instr(code, 0, reg(args[0])))
        elif forme == "off":
            mots.append(instr(code, reg(args[0]), 0, 0, imm32(val(args[1]), True)))
        elif forme == "jump":
            mots.append(instr(code, imm=imm32(val(args[0]), False)))
        elif forme == "ldi":
            mots.append(instr(code, reg(args[0])))
            mots.append(val(args[1]) & M64)
    return mots


def sext32(v):
    v &= M32
    return v - (1 << 32) if v >> 31 else v


def signe64(v):
    return v - (1 << 64) if v >> 63 else v


def quits(f, a, b, n=32):
    return sum(f((a >> (2 * k)) & 3, (b >> (2 * k)) & 3) << (2 * k) for k in range(n))


V64, F64 = 0xAAAAAAAAAAAAAAAA, 0x5555555555555555


class CPU:
    def __init__(self, dossier=None):
        self.r = [0] * 16
        self.r[14] = PILE
        self.pc = 0
        self.z = self.c = self.n = False
        self.arrete = False
        self.mem = {}                 # (étage, indice) -> mot
        self.brin = {}                # (étage, indice) -> 1 ADN, 2 ARN (absent : libre)
        self.entree = deque()
        self.sortie = []
        self.texte = []
        self.texte_entree = deque()
        self.fichiers = {}
        self.dossier = dossier         # None : ni fichiers ni cubes sur disque (corpus, tests)
        self.pages_vues = set()        # (étage, page) déjà cherchées sur disque
        self.mere = None               # 0.63 : le nom du cube mère (service 30)
        self.pas = 0
        self.presenter = None          # rappel du service 12 (la fenêtre de la toile), ou None

    def charger(self, mots):
        for i, w in enumerate(mots):
            self.mem[(0, i)] = w & M64

    # --- mémoire
    @staticmethod
    def place(adr):
        adr &= M64
        return adr >> 62, adr & M48

    def page_disque(self, e, i):
        if self.dossier is None:
            return
        cle = (e, i >> 16)
        if cle in self.pages_vues:
            return
        self.pages_vues.add(cle)
        f = i >> 24
        chemin = os.path.join(self.dossier, self.nom_fichier_cube(e, f))
        b, etat = lire_double(chemin, b"VTXCUB64")
        noter_etat(self, etat)
        if b is None:
            return
        k, voulue = 8, (i >> 16) & 255
        taille = 4 + 65536 * 8 + 16384
        while k + taille <= len(b):
            p = int.from_bytes(b[k:k + 4], "little")
            if p == voulue:
                base = (f << 24) | (p << 16)
                for j in range(65536):
                    v = int.from_bytes(b[k + 4 + 8 * j:k + 12 + 8 * j], "little")
                    q = (b[k + 4 + 524288 + j // 4] >> (2 * (j % 4))) & 3
                    if v and (e, base | j) not in self.mem:
                        self.mem[(e, base | j)] = v
                    if q and (e, base | j) not in self.brin:
                        self.brin[(e, base | j)] = q
                return
            k += taille

    def lire(self, adr):
        e, i = self.place(adr)
        self.page_disque(e, i)
        return self.mem.get((e, i), 0)

    def ecrire_mem(self, adr, v):
        e, i = self.place(adr)
        self.page_disque(e, i)
        if self.brin.get((e, i)) == 1:
            raise Erreur(f"écriture dans un mot ADN (fixé) à l'adresse étage {e}, #{i:012X}")
        self.mem[(e, i)] = v & M64

    def ecrire(self, d, v):
        if d:
            self.r[d] = v & M64

    def drapeaux(self, v, c=False):
        self.z, self.n, self.c = v == 0, (v >> 63) == 1, c

    def poser(self, d, v, c=False):
        v &= M64
        self.ecrire(d, v)
        self.drapeaux(v, c)

    # --- canaux et services
    def lire_canal(self, c):
        if c == 0:
            return self.entree.popleft() if self.entree else 0
        if c == 1:
            return self.texte_entree.popleft() if self.texte_entree else M64
        f = self.fichiers.get(c)
        if f is None or f[0] != "l" or f[2] >= len(f[1]):
            return M64
        f[2] += 1
        return f[1][f[2] - 1]

    def ecrire_canal(self, c, v):
        if c == 0:
            self.sortie.append(v)
        elif c == 1:
            self.texte.append(v)
        elif c in self.fichiers and self.fichiers[c][0] == "e":
            self.fichiers[c][1].append(v)

    def texte_memoire(self, adr):
        n = self.lire(adr)
        return "".join(chr(self.lire(adr + 1 + k) & 0x1FFFFF) for k in range(min(n, 4096)))

    def service(self, code, arg):
        if code in (1, 2):
            if self.dossier is None:
                return M64
            chemin = os.path.join(self.dossier, self.texte_memoire(arg))
            canal = max([1] + list(self.fichiers)) + 1
            if code == 1:
                try:
                    with open(chemin, encoding="utf-8") as h:
                        self.fichiers[canal] = ["l", [ord(ch) for ch in h.read()], 0, chemin]
                except OSError:
                    return M64
            else:
                self.fichiers[canal] = ["e", [], 0, chemin]
            return canal
        if code == 3:
            f = self.fichiers.pop(arg, None)
            if f and f[0] == "e":
                try:
                    with open(f[3], "w", encoding="utf-8") as h:
                        h.write("".join(chr(c & 0x1FFFFF) for c in f[1]))
                except OSError:
                    return M64
            return 0
        if code == 4:
            f = self.fichiers.get(arg)
            return 1 if f is None or f[0] != "l" or f[2] >= len(f[1]) else 0
        if code == 5:
            return int.from_bytes(os.urandom(8), "little")
        if code == 32:
            # 0.69c : t[i] hors des bornes : 32 retient l'indice, 33 arrête la machine (arg = longueur << 24 | ligne)
            self.borne_indice = arg
            return 0
        if code == 33:
            i = getattr(self, "borne_indice", 0) & ((1 << 64) - 1)
            raise Erreur(hors_du_tableau(arg & 0xFFFFFF, i - (1 << 64) if i >= 1 << 63 else i, arg >> 24))
        if code == 31:
            # 0.64 : les faces du programme lancé depuis son cube (Lugus en Rust) ; cette machine n'est pas lancée depuis
            # un cube : rien (inconnu)
            return 0
        if code == 30:
            # 0.63 : le cube mère (un nom, comme un fichier) : ranger_cube écrit cube64-NOM-ÉTAGE-FRÉQUENCE.cub et met à
            # jour cube64-NOM.cub ; rend l'indicatif (FNV-1a du nom) ; vide : plus de cube mère (0) ; refusé : M64 - 1
            nom = self.texte_memoire(arg)
            if not nom:
                self.mere = None
                return 0
            if not nom_de_mere_valide(nom):
                return M64 - 1
            if self.mere != nom:
                self.mere = nom
                self.pages_vues = set()
            return fnv64_texte(nom)
        if code == 29:
            # 0.62c : choisir un cube de Lugus par son chemin : chaque point de 128 bits en deux mots, à la même adresse,
            # la moitié basse à la fréquence rendue g, la haute à g + 1 (M64 - 1 : pas un nom de cube ; M64 : absent)
            nom = self.texte_memoire(arg)
            chemin = os.path.join(self.dossier, nom) if self.dossier is not None else nom
            q = nom_de_cube(chemin, "cube128")
            large = q is not None
            if q is None:
                q = nom_de_cube(chemin, "cube64")
            if q is None:
                return M64 - 1
            mere = q[0] == "mere"
            ef = (1, 0xFFFFFF) if mere else q[-2:]
            if not large:
                return self.accorder_cube64(chemin, ef[0], ef[1], mere)
            b, etat = lire_double(chemin, b"VTXCU128")
            noter_etat(self, etat)
            if b is None or b[:8] != b"VTXCU128":
                return M64
            e, g = ef
            # 0.64b : un cube mère porte ses quatre étages : la fréquence (et la suivante) libres dans chacun
            etages = range(4) if mere else [e]
            prises = {j >> 24 for (ee, j) in self.mem if ee in etages}
            while g in prises or g + 1 in prises:
                g = (g - 1) & 0xFFFFFF if mere else (g + 1) & 0xFFFFFF
            for x in etages:
                for p in range(256):
                    self.pages_vues.add((x, (g << 8) | p))
                    self.pages_vues.add((x, ((g + 1) << 8) | p))
            taille = 4 + 65536 * 16 + 16384
            k = 8
            while k + taille <= len(b):
                hp = int.from_bytes(b[k:k + 4], "little")
                p = hp & 255
                ep = (hp >> 8) & 3 if mere else e
                for j in range(65536):
                    v = int.from_bytes(b[k + 4 + 16 * j:k + 20 + 16 * j], "little")
                    if v & M64:
                        self.mem[(ep, (g << 24) | (p << 16) | j)] = v & M64
                    if v >> 64:
                        self.mem[(ep, ((g + 1) << 24) | (p << 16) | j)] = v >> 64
                k += taille
            return g
        if code == 28:
            # 0.62 : lister un dossier (le nom depuis le dossier de la machine ; vide : lui-même) ; ses noms se lisent
            # comme un fichier ; absent : M64 (inconnu) ; pas un dossier : M64 - 1 (faux)
            if self.dossier is None:
                return M64
            nom = self.texte_memoire(arg)
            r = lister_dossier(os.path.join(self.dossier, nom) if nom else self.dossier)
            if r is None or r is False:
                return M64 if r is None else M64 - 1
            canal = max([1] + list(self.fichiers)) + 1
            self.fichiers[canal] = ["l", [ord(ch) for ch in r], 0, ""]
            return canal
        if code == 25:
            # le compte des instructions jouées (instructions() du prélude), comme sur Lugus
            return self.pas
        if code in (6, 7):
            # écrire ou lire un bloc de mots (nom, adresse longue et nombre de mots en @3[14680060..14680062], comme au
            # SPU-32) ; huit octets par mot, petit-boutiste
            if self.dossier is None:
                return M64
            e3 = 3 << 62
            chemin = os.path.join(self.dossier, self.texte_memoire(self.lire(e3 | 14680060)))
            a, n = self.lire(e3 | 14680061), self.lire(e3 | 14680062)
            try:
                if code == 6:
                    with open(chemin, "wb") as h:
                        h.write(b"".join(self.lire(a + k).to_bytes(8, "little") for k in range(n)))
                    return n
                with open(chemin, "rb") as h:
                    b = h.read()
            except OSError:
                return M64
            k = min(len(b) // 8, n)
            for j in range(k):
                self.ecrire_mem(a + j, int.from_bytes(b[8 * j:8 * j + 8], "little"))
            return k
        if code == 10:
            raise Erreur("mémoire pleine")
        if code == 11:
            return self.ranger_cube(arg)
        if code == 12:
            return self.presenter(self) if self.presenter else 0
        if code == 13:
            return self.jeter_cube(arg)
        if code in (16, 17, 20, 21, 23):
            return 0                          # souris, touche, molette, appuyee, glisse : pas de fenêtre ici
        if code == 22:
            etat = getattr(self, "_etat_disque", 0)   # l'état des cubes lus sur disque (miroir inversé)
            self._etat_disque = 0
            return etat
        if code == 19:
            ancienne = self.__dict__.get("_cadence", 16)   # cadence : gardée, sans effet sans fenêtre
            self._cadence = min(arg, 60000)
            return ancienne
        if code == 18:
            import time                       # horloge : millisecondes depuis le lancement
            debut = self.__dict__.setdefault("_debut", time.monotonic())
            return int((time.monotonic() - debut) * 1000)
        return M64

    def jeter_cube(self, adr):
        """Le cube de transfert jetable : toutes les pages du cube (étage, fréquence) quittent la mémoire d'un coup, sans
        être relues du disque ; rend le nombre de pages jetées."""
        e, i = self.place(adr)
        f = i >> 24
        pages = {(j >> 16) & 255 for (ee, j) in list(self.mem) + list(self.brin) if ee == e and j >> 24 == f}
        self.mem = {k: v for k, v in self.mem.items() if not (k[0] == e and k[1] >> 24 == f)}
        self.brin = {k: v for k, v in self.brin.items() if not (k[0] == e and k[1] >> 24 == f)}
        for p in range(256):
            self.pages_vues.add((e, (f << 8) | p))
        return len(pages)

    def nom_fichier_cube(self, e, f):
        """0.63 : cube64-NOM-e-f.cub sous un cube mère, cube64-e-f.cub sinon"""
        return f"cube64-{self.mere}-{lettre_etage(e)}-{f}.cub" if self.mere is not None else f"cube64-{lettre_etage(e)}-{f}.cub"

    def accorder_cube64(self, chemin, e, f, mere):
        """0.63 : un cube de Dunon choisi par son chemin, accordé tel quel (comme Lugus en Rust)"""
        b, etat = lire_double(chemin, b"VTXCUB64")
        noter_etat(self, etat)
        if b is None or b[:8] != b"VTXCUB64":
            return M64
        etages = range(4) if mere else [e]
        prises = {j >> 24 for (ee, j) in self.mem if ee in etages}
        g = f
        while g in prises:
            g = (g - 1) & 0xFFFFFF if mere else (g + 1) & 0xFFFFFF
        for x in etages:
            for p in range(256):
                self.pages_vues.add((x, (g << 8) | p))
        taille = 4 + 65536 * 8 + 16384
        k = 8
        while k + taille <= len(b):
            hp = int.from_bytes(b[k:k + 4], "little")
            p = hp & 255
            ep = (hp >> 8) & 3 if mere else e
            base = (g << 24) | (p << 16)
            for j in range(65536):
                v = int.from_bytes(b[k + 4 + 8 * j:k + 12 + 8 * j], "little")
                q = (b[k + 4 + 524288 + j // 4] >> (2 * (j % 4))) & 3
                if v:
                    self.mem[(ep, base | j)] = v
                if q:
                    self.brin[(ep, base | j)] = q
            k += taille
        return g

    def ranger_cube(self, adr):
        e, i = self.place(adr)
        f = i >> 24
        if self.dossier is None:
            return M64
        pages = {}
        for (ee, j), v in self.mem.items():
            if ee == e and j >> 24 == f and v:
                pages.setdefault((j >> 16) & 255, None)
        for (ee, j), q in self.brin.items():
            if ee == e and j >> 24 == f and q:
                pages.setdefault((j >> 16) & 255, None)
        h = [b"VTXCUB64"]
        for p in sorted(pages):
            base = (f << 24) | (p << 16)
            h.append(p.to_bytes(4, "little"))
            h.append(b"".join(self.mem.get((e, base | j), 0).to_bytes(8, "little") for j in range(65536)))
            br = bytearray(16384)
            for j in range(65536):
                q = self.brin.get((e, base | j), 0)
                if q:
                    br[j // 4] |= q << (2 * (j % 4))
            h.append(bytes(br))
        try:
            ecrire_double(os.path.join(self.dossier, self.nom_fichier_cube(e, f)), b"".join(h))
            # 0.63 : sous un cube mère, son squelette est mis à jour (le descripteur du sous-cube à l'adresse #f)
            if self.mere is not None:
                noter_etat(self, mere_mettre_a_jour(self.dossier, "cube64", self.mere, e, f, len(pages), b"".join(h), False))
        except OSError:
            return M64
        return len(pages)

    # --- exécution
    def pas_unique(self):
        w = self.mem.get((0, self.pc), 0)
        op, d, s, t = w >> 48, (w >> 44) & 15, (w >> 40) & 15, (w >> 36) & 15
        imm = w & M32
        si = sext32(imm)
        S, T, D = self.r[s], self.r[t], self.r[d]
        suivant = (self.pc + 1) & M48
        if op == 0x00:
            pass
        elif op in (0x01, 0x06):
            y = T if op == 0x01 else si & M64
            x = S + y
            self.poser(d, x, x > M64)
        elif op in (0x02, 0x07, 0x0E, 0x0F):
            y = T if op in (0x02, 0x0E) else si & M64
            x = (S - y) & M64
            if op in (0x02, 0x07):
                self.ecrire(d, x)
            self.drapeaux(x, S < y)
        elif op == 0x03:
            self.poser(d, S * T)
        elif op == 0x4E:
            self.poser(d, (S * T) >> 64)
        elif op == 0x1E:
            self.poser(d, (signe64(S) * signe64(T)) >> 64)
        elif op in (0x0C, 0x0D):
            if T == 0:
                self.poser(d, M64 if op == 0x0C else S)
            else:
                self.poser(d, S // T if op == 0x0C else S % T)
        elif op in (0x1A, 0x1B):
            a, b = signe64(S), signe64(T)
            if b == 0:
                self.poser(d, M64 if op == 0x1A else S)
            else:
                q = abs(a) // abs(b)
                if (a < 0) != (b < 0):
                    q = -q
                self.poser(d, q if op == 0x1A else a - q * b)
        elif op == 0x04:
            self.poser(d, S << 2)
        elif op == 0x05:
            self.poser(d, S >> 2)
        elif op == 0x08:
            self.poser(d, S << (T & 63))
        elif op == 0x09:
            self.poser(d, S >> (T & 63))
        elif op == 0x17:
            self.poser(d, signe64(S) >> (T & 63))
        elif op in (0x14, 0x15, 0x16):
            self.poser(d, {0x14: S & T, 0x15: S | T, 0x16: S ^ T}[op])
        elif op == 0x12:
            self.poser(d, ~S)
        elif op == 0x0A:
            self.poser(d, self.mem.get((0, suivant), 0))
            suivant = (suivant + 1) & M48
        elif op == 0x18:
            self.poser(d, si)
        elif op == 0x19:
            self.poser(d, imm)
        elif op == 0x0B:
            self.ecrire(d, S)
        elif op == 0x1F:
            self.ecrire(d, (S & ~(3 << 62)) | ((imm & 3) << 62))
        elif op == 0x22:
            self.ecrire(d, (S & ~(3 << 62)) | ((T & 3) << 62))
        elif op == 0x1C:
            self.poser(d, S & M32)
        elif op == 0x1D:
            self.poser(d, sext32(S))
        elif op == 0x4C:
            x = S + T + int(self.c)
            self.poser(d, x, x > M64)
        elif op == 0x4D:
            y = T + int(self.c)
            self.poser(d, S - y, S < y)
        elif op == 0x50:
            self.poser(d, bin(S).count("1"))
        elif op in (0x10, 0x11, 0x13):
            f = {0x10: min, 0x11: max, 0x13: lambda x, y: (x + y) & 3}[op]
            self.poser(d, quits(f, S, T))
        elif op == 0x4F:
            x = S ^ T
            self.poser(d, ~(x | (x >> 1)) & F64)
        elif op == 0x56:
            self.poser(d, ((S & T) & V64) | ((S | T) & F64))
        elif op == 0x57:
            self.poser(d, ((S | T) & V64) | ((S & T) & F64))
        elif op in (0x58, 0x59):
            v = ((S & V64) >> 1) | ((S & F64) << 1)
            self.poser(d, v ^ M64 if op == 0x59 else v)
        elif op == 0x5A:
            self.poser(d, (S >> ((T & 31) * 2)) & 3)
        elif op == 0x54:
            self.poser(d, (self.lire(S + (T >> 5)) >> ((T & 31) * 2)) & 3)
        elif op == 0x55:
            a, k = (S + (T >> 5)) & M64, (T & 31) * 2
            self.ecrire_mem(a, (self.lire(a) & ~(3 << k)) | ((D & 3) << k))
        elif op == 0x38:
            self.poser(d, sum(((S >> (16 * k)) & 0xFFFF) * ((T >> (16 * k)) & 0xFFFF) for k in range(4)))
        elif op == 0x39:
            sp = self.r[14]
            n, wd, q, k, o = [self.mem.get((0, (sp + 4 - j) & M48), 0) for j in range(5)]
            qs = [self.lire(q + j) for j in range(wd)]
            for i in range(n):
                acc = 0
                for j in range(wd):
                    p = self.lire(k + i * wd + j)
                    acc += sum(((qs[j] >> (16 * m)) & 0xFFFF) * ((p >> (16 * m)) & 0xFFFF) for m in range(4))
                self.ecrire_mem(o + i, acc & M64)
        elif op == 0x20:
            self.poser(d, self.lire(S + si))
        elif op == 0x21:
            self.ecrire_mem(D + si, S)
        elif op == 0x29:
            self.poser(d, self.lire(S + T))
        elif op == 0x2A:
            self.ecrire_mem(D + T, S)
        elif op in (0x2C, 0x2D):
            # 0.70 : LDT / STT, la case T d'un tableau, vérifiée (la poignée : S pour LDT, D pour STT ; imm : la ligne)
            def etage3(x):
                return (x & ~(3 << 62) & ((1 << 64) - 1)) | (3 << 62)
            poignee = S if op == 0x2C else D
            n = self.lire(etage3(poignee))
            if T >= n:
                raise Erreur(hors_du_tableau(imm, T - (1 << 64) if T >= 1 << 63 else T, n))
            case = etage3(self.lire(etage3(poignee + 2)) + T)
            if op == 0x2C:
                self.poser(d, self.lire(case))
            else:
                self.ecrire_mem(case, S)
        elif op == 0x25:
            self.poser(d, self.lire((self.r[13] + si) & M48))
        elif op == 0x26:
            self.ecrire_mem((self.r[13] + si) & M48, D)
        elif op == 0x27:
            self.r[14] = (self.r[14] - 1) & M48
            self.ecrire_mem(self.r[14], S)
        elif op == 0x28:
            v = self.lire(self.r[14])
            self.r[14] = (self.r[14] + 1) & M48
            self.ecrire(d, v)
        elif op in (0x30, 0x31, 0x32, 0x35, 0x36, 0x33):
            saut = {0x30: True, 0x31: self.z, 0x32: not self.z, 0x35: self.c, 0x36: not self.c, 0x33: True}[op]
            if op == 0x33:
                self.r[14] = (self.r[14] - 1) & M48
                self.ecrire_mem(self.r[14], suivant)
            if saut:
                suivant = imm
        elif op == 0x34:
            suivant = self.lire(self.r[14]) & M48
            self.r[14] = (self.r[14] + 1) & M48
        elif op == 0x23:
            self.ecrire(d, self.entree.popleft() if self.entree else 0)
        elif op == 0x24:
            self.sortie.append(S)
        elif op == 0x51:
            self.poser(d, self.lire_canal(S))
        elif op == 0x52:
            self.ecrire_canal(T, S)
        elif op == 0x53:
            self.poser(d, self.service(S, T))
        elif op == 0x5E:
            q = si & 3
            for k in range(T):
                e, i = self.place(S + k)
                if q:
                    self.brin[(e, i)] = q
                else:
                    self.brin.pop((e, i), None)
        elif op == 0x5F:
            e, i = self.place(S)
            self.page_disque(e, i)
            self.poser(d, self.brin.get((e, i), 0))
        elif 0x40 <= op <= 0x4B or op in (0x5B, 0x5C, 0x5D, 0x6C, 0x6D):
            self.flottant(op, d, S, T)
        elif op == 0x69:
            self.poser(d, Q64.vers(Q32, S))
        elif 0x60 <= op <= 0x6A:
            self.flottant32(op, d, S & M32, T & M32)
        elif op == 0x3F:
            self.arrete = True
        else:
            raise Erreur(f"code d'opération inconnu : {op:#06x} à l'adresse {self.pc}")
        self.pc = suivant
        self.pas += 1

    def flottant(self, op, d, S, T):
        F = Q64
        if op == 0x40:
            v = F.add(S, T)
        elif op == 0x41:
            v = F.sub(S, T)
        elif op == 0x42:
            v = F.mul(S, T)
        elif op == 0x43:
            v = F.div(S, T)
        elif op == 0x47:
            v = F.racine(S)
        elif op in (0x44, 0x45, 0x46):
            c = F.cmp(S, T)
            v = int(c == 0) if op == 0x44 else int(c == 1) if op == 0x45 else int(c in (0, 1))
        elif op == 0x5D:
            v = F.cmp(S, T)
        elif op == 0x5B:
            v = F.neg(S)
        elif op == 0x5C:
            v = F.etat(S)
        elif op == 0x48:
            v = F.de_entier(S)
        elif op == 0x49:
            v = F.de_entier(signe64(S))
        elif op in (0x4A, 0x4B):
            v = F.vers_entier(S, op == 0x4B)
        elif op == 0x6C:
            v = vers_ieee64(S)
        else:
            v = de_ieee64(S)
        self.poser(d, v)

    def flottant32(self, op, d, S, T):
        F = Q32
        if op == 0x60:
            v = F.add(S, T)
        elif op == 0x61:
            v = F.sub(S, T)
        elif op == 0x62:
            v = F.mul(S, T)
        elif op == 0x63:
            v = F.div(S, T)
        elif op == 0x67:
            v = F.racine(S)
        elif op in (0x64, 0x65, 0x66):
            c = F.cmp(S, T)
            v = int(c == 0) if op == 0x64 else int(c == 1) if op == 0x65 else int(c in (0, 1))
        elif op == 0x6A:
            v = F.neg(S)
        elif op == 0x68:
            v = Q32.vers(Q64, S)
        else:
            raise Erreur(f"code d'opération inconnu : {op:#06x}")
        self.poser(d, v)

    def executer(self, max_pas=5_000_000):
        while not self.arrete:
            if self.pas >= max_pas:
                raise Erreur(f"limite de {max_pas} instructions atteinte")
            self.pas_unique()

    def ligne_corpus(self):
        mem = sorted(((e << 48) | i, v) for (e, i), v in self.mem.items() if e >= 1 and v)
        br = sorted(((e << 48) | i, q) for (e, i), q in self.brin.items() if q)
        s = f"{self.pas}|{','.join(map(str, self.sortie))}|{','.join(f'{k}:{v}' for k, v in mem)}"
        s += "|B:" + ",".join(f"{k}:{q}" for k, q in br)
        if self.texte:
            s += "|T:" + ",".join(map(str, self.texte))
        return s


def lancer(mots, entrees=(), max_pas=50_000_000):
    cpu = CPU()
    cpu.charger(mots)
    cpu.entree.extend(entrees)
    try:
        cpu.executer(max_pas)
    except Erreur as e:
        return f"ERREUR {e}"
    return cpu.ligne_corpus()


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "asm":
        mots = assembler(open(sys.argv[2], encoding="utf-8").read())
        print(lancer(mots, [int(x) for x in sys.argv[3:]]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "corpus":
        for ligne in open(sys.argv[2]):
            ligne = ligne.strip()
            if not ligne:
                continue
            m, e = ligne.split(";")
            print(lancer([int(x) for x in m.split(",")], [int(x) for x in e.split(",")] if e else []))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
