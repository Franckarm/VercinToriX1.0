#!/usr/bin/env python3
"""Lugus, le SPU-128 : la machine de référence (Python) et son assembleur. Spécification : docs/specification-spu128.md.

Un mot = un point de matière #RRRRRRRR_VVVVVVVV_BBBBBBBB_MMMMMMMM (128 bits, 64 quits) : trois voies de couleur et la voie
de matière (l'état de Belnap, puis cinq codons : reflet, lumière, transparence, profondeur, rugosité). Un mot de code
porte deux instructions de 64 bits (opération 16 bits, d, s, t, w la largeur, imm 32 bits) ; PC compte les demi-mots.
Adresse : étage (bits 127-126), type, état, fréquence (119-24), #RRGGBB (23-0).

    python3 spu128.py asm  prog.s128      assemble et lance
    python3 spu128.py corpus FICHIER      une ligne par programme : « mots;entrées » -> « pas|sorties|mémoire »"""
import os
import re
import sys
from collections import deque

ici = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(ici), "spu64"))
from qflot import Q64, Q128, vers_ieee, de_ieee  # noqa: E402
from spu64 import ecrire_double, lire_double, noter_etat  # noqa: E402  (le miroir inversé et l'ombre)
from spu64 import nom_de_mere_valide, fnv64_texte, nom_de_cube, mere_mettre_a_jour, lettre_etage  # noqa: E402  (0.63, 0.64)

M128 = (1 << 128) - 1
M120 = (1 << 120) - 1
M64 = (1 << 64) - 1
M48 = (1 << 48) - 1
M32 = (1 << 32) - 1
PILE = 0x7FFFFFFF
LARGEUR = {0: 128, 1: 64}                  # 0.948 : plus de largeur 32
FORMAT = {0: Q128, 1: Q64}
ENTETE = b"VTXCU128"
# la voie de matière : (décalage, nombre de bits) de chaque codon ; 0 l'état, 1 à 5 les propriétés
CODONS = {0: (30, 2), 1: (24, 6), 2: (18, 6), 3: (12, 6), 4: (6, 6), 5: (0, 6)}

OPS = {
    "NOP": (0x00, "none"), "ADD": (0x01, "rrr"), "SUB": (0x02, "rrr"), "MUL": (0x03, "rrr"),
    "SHL4": (0x04, "rr"), "SHR4": (0x05, "rr"), "ADDI": (0x06, "rri"), "SUBI": (0x07, "rri"),
    "SHL": (0x08, "rrr"), "SHR": (0x09, "rrr"), "LDI": (0x0A, "ldi"), "MOV": (0x0B, "rr"),
    "DIV": (0x0C, "rrr"), "MOD": (0x0D, "rrr"), "CMP": (0x0E, "cmp"), "CMPI": (0x0F, "cmpi"),
    "MIN": (0x10, "rrr"), "MAX": (0x11, "rrr"), "CMP3": (0x12, "rr"), "ADDM4": (0x13, "rrr"),
    "AND": (0x14, "rrr"), "OR": (0x15, "rrr"), "XOR": (0x16, "rrr"), "SAR": (0x17, "rrr"),
    "LDIS": (0x18, "ri"), "LDIU": (0x19, "ri"), "DIVS": (0x1A, "rrr"), "MODS": (0x1B, "rrr"),
    "ZEXT": (0x1C, "rr"), "SEXT": (0x1D, "rr"), "MULHS": (0x1E, "rrr"), "ETG": (0x1F, "rri"), "ETGX": (0x22, "rrr"),
    "LD": (0x20, "mem"), "ST": (0x21, "mem"), "IN": (0x23, "in"), "OUT": (0x24, "out"),
    "LDF": (0x25, "off"), "STF": (0x26, "off"), "PUSH": (0x27, "out"), "POP": (0x28, "in"),
    "LDX": (0x29, "rrr"), "STX": (0x2A, "rrr"), "LDIH": (0x2B, "ldi"),
    "LDT": (0x2C, "rrri"), "STT": (0x2D, "rrri"),
    "JMP": (0x30, "jump"), "JZ": (0x31, "jump"), "JNZ": (0x32, "jump"), "CALL": (0x33, "jump"),
    "RET": (0x34, "none"), "JC": (0x35, "jump"), "JNC": (0x36, "jump"),
    "GDOT": (0x38, "rrr"), "GEMV": (0x39, "none"), "HALT": (0x3F, "none"),
    "FADD": (0x40, "rrr"), "FSUB": (0x41, "rrr"), "FMUL": (0x42, "rrr"), "FDIV": (0x43, "rrr"),
    "FEQ": (0x44, "rrr"), "FLT": (0x45, "rrr"), "FLE": (0x46, "rrr"), "FSQRT": (0x47, "rr"),
    "ITOF": (0x48, "rri"), "ITOFS": (0x49, "rri"), "FTOI": (0x4A, "rri"), "FROUND": (0x4B, "rri"),
    "ADC": (0x4C, "rrr"), "SBC": (0x4D, "rrr"), "MULHU": (0x4E, "rrr"), "QEGAL": (0x4F, "rrr"), "COMPTE": (0x50, "rr"),
    "ENTC": (0x51, "rr"), "SORC": (0x52, "rrr"), "SYS": (0x53, "rrr"),
    "LDQ": (0x54, "rrr"), "STQ": (0x55, "rrr"),
    "ET4": (0x56, "rrr"), "OU4": (0x57, "rrr"), "NON4": (0x58, "rr"), "ANTI": (0x59, "rr"), "EXQ": (0x5A, "rrr"),
    "FNEG": (0x5B, "rr"), "FETAT": (0x5C, "rr"), "FCMP": (0x5D, "rrr"), "MARQUE": (0x5E, "marque"), "BRIN": (0x5F, "rr"),
    "FVIEEE": (0x6C, "rr"), "FDIEEE": (0x6D, "rr"), "FCONV": (0x6E, "rri"),
    "VADD": (0x80, "rrr"), "VSUB": (0x81, "rrr"), "VMUL": (0x82, "rrr"), "VMIN": (0x83, "rrr"), "VMAX": (0x84, "rrr"),
    "VBCAST": (0x89, "rr"), "VEXT": (0x8A, "rrr"), "VINS": (0x8B, "rri"),
    "MATL": (0x90, "rrr"), "MATE": (0x91, "rrri"), "MELANGE": (0x92, "rrri"), "ANTIPOINT": (0x93, "rr"),
}
NOMS = {code: nom for nom, (code, _) in OPS.items()}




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

class Erreur(Exception):
    pass


def instr(op, d=0, s=0, t=0, imm=0, w=0):
    return (op << 48) | (d << 44) | (s << 40) | (t << 36) | (w << 32) | (imm & M32)


def entier(t):
    t = t.strip().lstrip("#").replace("_", "")
    if t.lower().startswith("0x"):
        return int(t, 16)
    if t.lower().startswith("0q"):
        return int(t[2:], 4)
    if t.lower().startswith("-"):
        return -entier(t[1:])
    return int(t)


def assembler(texte, avec_etiquettes=False):
    """Assemble ; rend les mots de 128 bits (et les étiquettes, avec avec_etiquettes) (deux instructions par mot, la première en haut).

    Une ligne : « étiquette: OP args ; commentaire ». OP.64 ou OP.32 choisit la largeur (128 sans suffixe).
    « LDI rd, v » range une constante de 64 bits ; « LDI128 rd, v » une constante de 128 bits (LDI puis LDIH).
    « .MOT v, v… » range des mots entiers de 128 bits (alignés sur un mot) ; l'étiquette d'une ligne .MOT donne l'indice
    du mot, celle d'une instruction l'indice de la demi-instruction (pour les sauts)."""
    def taille(ligne):
        t0 = ligne.split()[0].upper().split(".")[0]
        if t0 == "LDI128":
            return 4
        return 2 if t0 in ("LDI", "LDIH") else 1

    etiquettes, lignes, h = {}, [], 0
    noms = []                    # une étiquette seule sur sa ligne va à la ligne suivante (mot ou instruction)
    for brut in texte.splitlines():
        ligne = brut.split(";")[0].strip()
        while ":" in ligne:
            nom, ligne = ligne.split(":", 1)
            noms.append(nom.strip().upper())
            ligne = ligne.strip()
        if ligne and ligne.split()[0].upper() == ".DEPUIS":
            # 0.941 : « .depuis 64 » : ce qui suit ne commence pas avant ce mot (des mots nuls jusque-là)
            h += h & 1
            manque = int(ligne.split()[1]) - h // 2
            if manque > 0:
                lignes.append(".MOT " + ",".join(["0"] * manque))
                h += 2 * manque
            continue
        if ligne and ligne.split()[0].upper() == ".MOT":
            h += h & 1
            for n in noms:
                etiquettes[n] = h // 2
            lignes.append(ligne)
            h += 2 * len(ligne.split(None, 1)[1].split(","))
            noms = []
            continue
        if ligne:
            for n in noms:
                etiquettes[n] = h
            noms = []
            lignes.append(ligne)
            h += taille(ligne)
    for n in noms:               # étiquettes de la fin : l'indice du mot qui suit
        etiquettes[n] = (h + 1) // 2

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

    demis = []
    for ligne in lignes:
        parts = ligne.split(None, 1)
        mn = parts[0].upper()
        args = [a.strip() for a in parts[1].split(",")] if len(parts) > 1 else []
        if mn == ".MOT":
            if len(demis) & 1:
                demis.append(0)
            for a in args:
                v = val(a) & M128
                demis += [v >> 64, v & M64]
            continue
        nom, _, suffixe = mn.partition(".")
        w = {"": 0, "128": 0, "64": 1}.get(suffixe)
        if w is None:
            raise Erreur(f"largeur inconnue : {mn}")
        if nom == "LDI128":
            v = val(args[1]) & M128
            demis += [instr(0x0A, reg(args[0])), v & M64, instr(0x2B, reg(args[0])), v >> 64]
            continue
        if nom not in OPS:
            raise Erreur(f"instruction inconnue : {nom}")
        code, forme = OPS[nom]
        if forme == "none":
            demis.append(instr(code, w=w))
        elif forme == "rrr":
            demis.append(instr(code, reg(args[0]), reg(args[1]), reg(args[2]), w=w))
        elif forme == "rrri":
            demis.append(instr(code, reg(args[0]), reg(args[1]), reg(args[2]), imm32(val(args[3]), False), w=w))
        elif forme in ("rri", "mem"):
            signe = code not in (0x48, 0x49, 0x4A, 0x4B, 0x6E, 0x8B)
            demis.append(instr(code, reg(args[0]), reg(args[1]), 0, imm32(val(args[2]) if len(args) > 2 else 0, signe), w=w))
        elif forme == "rr":
            demis.append(instr(code, reg(args[0]), reg(args[1]), w=w))
        elif forme == "ri":
            demis.append(instr(code, reg(args[0]), 0, 0, imm32(val(args[1]), code == 0x18), w=w))
        elif forme == "cmp":
            demis.append(instr(code, 0, reg(args[0]), reg(args[1]), w=w))
        elif forme == "cmpi":
            demis.append(instr(code, 0, reg(args[0]), 0, imm32(val(args[1]), True), w=w))
        elif forme == "marque":
            demis.append(instr(code, 0, reg(args[0]), reg(args[1]), imm32(val(args[2]), True)))
        elif forme == "in":
            demis.append(instr(code, reg(args[0]), w=w))
        elif forme == "out":
            demis.append(instr(code, 0, reg(args[0]), w=w))
        elif forme == "off":
            demis.append(instr(code, reg(args[0]), 0, 0, imm32(val(args[1]), True)))
        elif forme == "jump":
            demis.append(instr(code, imm=imm32(val(args[0]), False)))
        elif forme == "ldi":
            demis.append(instr(code, reg(args[0])))
            demis.append(val(args[1]) & M64)
    if len(demis) & 1:
        demis.append(0)
    mots = [(demis[k] << 64) | demis[k + 1] for k in range(0, len(demis), 2)]
    return (mots, etiquettes) if avec_etiquettes else mots


# 0.950 : ce qui manque sans qu'on l'ait demandé (les services 54, 55 et 56 : __diviseur, __rempli, __nombre_a)
MANQUES = {54: "une division par zéro ; la machine s'arrête plutôt que de donner un nombre faux (« a / b sinon v » dit quoi prendre alors)",
           55: "rien à prendre dans un tableau vide ; la machine s'arrête (« premier(t) sinon v » dit quoi prendre alors)",
           56: "ce texte n'est pas un nombre ; la machine s'arrête (« nombre(t) sinon v » dit quoi prendre alors)"}


def manque(code, ligne):
    module = f" du module {ligne >> 16}" if ligne >> 16 else ""
    return f"ligne {ligne & 0xFFFF}{module} : {MANQUES[code]}"


def hors_du_tableau(ligne, indice, n):
    """0.70 : le message d'un t[i] hors de son tableau (LDT, STT, et le service 33 de __borne)"""
    # 0.938 : la ligne dans son fichier, et le module (bits 16 à 23 ; 0 : le programme)
    module = f" du module {ligne >> 16}" if ligne >> 16 else ""
    return (f"ligne {ligne & 0xFFFF}{module} : t[{indice}] est hors du tableau (sa longueur : {n}, les indices vont de 0 à "
            f"{n - 1 if n else 'rien : il est vide'}) ; la machine s'arrête plutôt que de lire ou d'écrire à côté")


def signe(v, L):
    v &= (1 << L) - 1
    return v - (1 << L) if v >> (L - 1) else v


def quits(f, a, b, n):
    return sum(f((a >> (2 * k)) & 3, (b >> (2 * k)) & 3) << (2 * k) for k in range(n))


V128, F128 = int("AA" * 16, 16), int("55" * 16, 16)


def voies(x, L=128):
    """Les quatre voies d'un mot : de 32 bits à la largeur 128 (R, V, B, M), de 16 bits à la largeur 64."""
    b = L // 4
    return [(x >> (b * k)) & ((1 << b) - 1) for k in range(4)]


def de_voies(v):
    return sum((x & M32) << (32 * k) for k, x in enumerate(v))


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
        self.pages_vues = set()
        self.mere = None              # 0.63 : le nom du cube mère (service 30)
        self.pas = 0
        self.presenter = None

    def charger(self, mots):
        for i, w in enumerate(mots):
            self.mem[(0, i)] = w & M128

    # --- mémoire
    @staticmethod
    def place(adr):
        """(étage, indice) d'une adresse : courte si ses 64 bits hauts sont nuls (celle du SPU-64 : étage 63-62,
        fréquence 47-24, #RRGGBB 23-0), longue sinon (étage 127-126, fréquence 119-24, #RRGGBB 23-0)."""
        adr &= M128
        if adr >> 64 == 0:
            return adr >> 62, adr & M48
        return adr >> 126, adr & M120

    def page_disque(self, e, i):
        if self.dossier is None:
            return
        cle = (e, i >> 16)
        if cle in self.pages_vues:
            return
        self.pages_vues.add(cle)
        f = i >> 24
        b, etat = lire_double(os.path.join(self.dossier, self.nom_fichier_cube(e, f)), ENTETE)
        noter_etat(self, etat)
        if b is None:
            return
        k, voulue = 8, (i >> 16) & 255
        taille = 4 + 65536 * 16 + 16384
        while k + taille <= len(b):
            p = int.from_bytes(b[k:k + 4], "little")
            if p == voulue:
                base = (f << 24) | (p << 16)
                for j in range(65536):
                    v = int.from_bytes(b[k + 4 + 16 * j:k + 20 + 16 * j], "little")
                    q = (b[k + 4 + 65536 * 16 + j // 4] >> (2 * (j % 4))) & 3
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

    def borner_pile(self):
        """0.940 : la pile (elle descend de 2^31 - 1) arrive à la page 0x7FBF : quatre millions de mots d'appels"""
        if self.r[14] >> 16 == 0x7FBF:
            raise Erreur("trop d'appels les uns dans les autres (une récursion sans fin ?)")

    def pas_nulle(self, adr):
        """0.941 : les 64 premiers mots de l'étage 0 (le début du code) ne se lisent ni ne s'écrivent par un programme : une
        adresse qui y tombe est nul, ou un champ, une case de nul"""
        if adr & M128 < 64:
            raise Erreur("une référence nulle : nul n'a ni champ, ni case, ni longueur")
        return adr

    def ecrire_mem(self, adr, v):
        e, i = self.place(adr)
        self.page_disque(e, i)
        if self.brin.get((e, i)) == 1:
            raise Erreur(f"écriture dans un mot ADN (fixé) à l'adresse étage {e}, #{i:030X}")
        self.mem[(e, i)] = v & M128

    def ecrire(self, d, v):
        if d:
            self.r[d] = v & M128

    def poser(self, d, v, c=False, L=128):
        v &= (1 << L) - 1
        self.ecrire(d, v)
        self.z, self.n, self.c = v == 0, (v >> (L - 1)) == 1, c

    # --- canaux et services
    def lire_canal(self, c):
        if c == 0:
            return self.entree.popleft() if self.entree else 0
        if c == 1:
            return self.texte_entree.popleft() if self.texte_entree else M128
        f = self.fichiers.get(c)
        if f is not None and f[0] == "r":
            return self.lire_reseau(f)
        if f is None or f[0] != "l" or f[2] >= len(f[1]):
            return M128
        f[2] += 1
        return f[1][f[2] - 1]

    def ecrire_canal(self, c, v):
        if c == 0:
            self.sortie.append(v)
        elif c == 1:
            self.texte.append(v)
        elif c in self.fichiers and self.fichiers[c][0] == "e":
            self.fichiers[c][1].append(v)
        elif c in self.fichiers and self.fichiers[c][0] == "o":
            self.fichiers[c][1].append(v & 255)
        elif c in self.fichiers and self.fichiers[c][0] == "r":
            self.fichiers[c][3] += chr(v & 0x1FFFFF).encode("utf-8", "replace")

    def lire_reseau(self, f):
        """0.859n : un caractère reçu (UTF-8) d'une liaison ; ce qui reste à envoyer part d'abord ; M128 à la fin"""
        if f[3]:
            try:
                f[1].sendall(bytes(f[3]))
            except OSError:
                pass
            f[3] = bytearray()

        def octet():
            if not f[2]:
                try:
                    b = f[1].recv(4096)
                except OSError:
                    b = b""
                if not b:
                    return None
                f[2] += b
            o = f[2][0]
            del f[2][0]
            return o
        o = octet()
        if o is None:
            return M128
        n = 0 if o < 0x80 else 3 if o >= 0xF0 else 2 if o >= 0xE0 else 1
        v = o if n == 0 else o & (0x3F >> n)
        for _ in range(n):
            s = octet()
            if s is None:
                return M128
            v = (v << 6) | (s & 0x3F)
        return v

    def texte_memoire(self, adr):
        n = self.lire(adr)
        return "".join(chr(self.lire(adr + 1 + k) & 0x1FFFFF) for k in range(min(n, 4096)))

    def service(self, code, arg):
        if code in (1, 2):
            if self.dossier is None:
                return M128
            nom = self.texte_memoire(arg)
            canal = max([1] + list(self.fichiers)) + 1
            if code == 2 and nom.startswith("octets:"):
                # un fichier d'octets : chaque mot écrit donne un octet (ses 8 bits bas)
                self.fichiers[canal] = ["o", bytearray(), 0, os.path.join(self.dossier, nom[7:])]
                return canal
            chemin = os.path.join(self.dossier, nom)
            if code == 1:
                try:
                    with open(chemin, encoding="utf-8") as h:
                        self.fichiers[canal] = ["l", [ord(ch) for ch in h.read()], 0, chemin]
                except OSError:
                    return M128
            else:
                self.fichiers[canal] = ["e", [], 0, chemin]
            return canal
        if code == 48:
            return 0                               # 0.859z : le titre de la fenêtre (le code machine) : rien ici
        if code == 44:
            # 0.859w : quitter(code) : le programme s'arrête, avec ce code de sortie
            self.code_sortie = arg & 255
            self.arrete = True
            return 0
        if code == 43:
            return 2 if os.name == "nt" else 1     # 0.859o : systeme()
        if code == 42:
            # 0.859n : connecter("hôte:port") : une liaison TCP, un canal qui se lit et s'écrit comme un fichier
            if self.dossier is None:
                return M128
            import socket
            hote, _, port = self.texte_memoire(arg).rpartition(":")
            try:
                so = socket.create_connection((hote, int(port)), timeout=30)
            except (OSError, ValueError):
                return M128
            canal = max([1] + list(self.fichiers)) + 1
            self.fichiers[canal] = ["r", so, bytearray(), bytearray()]
            return canal
        if code == 3 and arg in self.fichiers and self.fichiers[arg][0] == "r":
            f = self.fichiers.pop(arg)
            r = 0
            try:
                if f[3]:
                    f[1].sendall(bytes(f[3]))
            except OSError:
                r = M128
            f[1].close()
            return r
        if code == 3:
            f = self.fichiers.pop(arg, None)
            if f and f[0] == "o":
                try:
                    with open(f[3], "wb") as h:
                        h.write(bytes(f[1]))
                except OSError:
                    return M128
                return 0
            if f and f[0] == "e":
                try:
                    with open(f[3], "w", encoding="utf-8") as h:
                        h.write("".join(chr(c & 0x1FFFFF) for c in f[1]))
                except OSError:
                    return M128
            return 0
        if code == 4:
            f = self.fichiers.get(arg)
            return 1 if f is None or f[0] != "l" or f[2] >= len(f[1]) else 0
        if code == 5:
            return int.from_bytes(os.urandom(16), "little")
        if code in (6, 7):
            if self.dossier is None:
                return M128
            e3 = 3 << 126
            chemin = os.path.join(self.dossier, self.texte_memoire(self.lire(e3 | 14680060)))
            a, n = self.lire(e3 | 14680061), self.lire(e3 | 14680062)
            try:
                if code == 6:
                    with open(chemin, "wb") as h:
                        h.write(b"".join(self.lire(a + k).to_bytes(16, "little") for k in range(n)))
                    return n
                with open(chemin, "rb") as h:
                    b = h.read()
            except OSError:
                return M128
            k = min(len(b) // 16, n)
            for j in range(k):
                self.ecrire_mem(a + j, int.from_bytes(b[16 * j:16 * j + 16], "little"))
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
            return 0
        if code == 32:
            # 0.69b : t[i] hors des bornes : 32 retient l'indice, 33 arrête la machine (arg = longueur << 24 | ligne)
            self.borne_indice = arg
            return 0
        if code == 33:
            i = getattr(self, "borne_indice", 0) & ((1 << 64) - 1)
            raise Erreur(hors_du_tableau(arg & 0xFFFFFF, i - (1 << 64) if i >= 1 << 63 else i, arg >> 24))
        if code in MANQUES:
            raise Erreur(manque(code, arg & 0xFFFFFF))
        if code == 31:
            # 0.64 : les faces du programme lancé depuis son cube (Lugus en Rust) ; cette machine n'est pas lancée depuis
            # un cube : rien (inconnu)
            return 0
        if code == 30:
            # 0.63 : le cube mère (un nom, comme un fichier) : ranger_cube écrit cube128-NOM-ÉTAGE-FRÉQUENCE.cub et met à
            # jour cube128-NOM.cub ; rend l'indicatif (FNV-1a du nom) ; vide : plus de cube mère (0) ; refusé : M128 - 1
            nom = self.texte_memoire(arg)
            if not nom:
                self.mere = None
                return 0
            if not nom_de_mere_valide(nom):
                return M128 - 1
            if self.mere != nom:
                self.mere = nom
                self.pages_vues = set()
            return fnv64_texte(nom)
        if code == 29:
            # 0.62c : choisir un cube par son chemin (avec son anti-cube et son ombre) : accordé dans son étage à la
            # première fréquence libre depuis la sienne ; rend cette fréquence (M128 - 1 : pas un nom de cube ; M128 :
            # absent ou illisible), comme Lugus en Rust
            nom = self.texte_memoire(arg)
            chemin = os.path.join(self.dossier, nom) if self.dossier is not None else nom
            q = nom_de_cube(chemin, "cube128")
            if q is None:
                return M128 - 1
            mere = q[0] == "mere"
            ef = (1, 0xFFFFFF) if mere else q[-2:]
            b, etat = lire_double(chemin, ENTETE)
            noter_etat(self, etat)
            if b is None or b[:8] != ENTETE:
                return M128
            e, g = ef
            # 0.64b : un cube mère porte ses quatre étages : la fréquence libre dans chacun
            etages = range(4) if mere else [e]
            prises = {j >> 24 for (ee, j) in self.mem if ee in etages}
            while g in prises:
                g = (g - 1) & 0xFFFFFF if mere else (g + 1) & 0xFFFFFF
            for x in etages:
                for p in range(256):
                    self.pages_vues.add((x, (g << 8) | p))
            taille = 4 + 65536 * 16 + 16384
            k = 8
            while k + taille <= len(b):
                hp = int.from_bytes(b[k:k + 4], "little")
                p = hp & 255
                ep = (hp >> 8) & 3 if mere else e
                base = (g << 24) | (p << 16)
                for j in range(65536):
                    v = int.from_bytes(b[k + 4 + 16 * j:k + 20 + 16 * j], "little")
                    q = (b[k + 4 + 65536 * 16 + j // 4] >> (2 * (j % 4))) & 3
                    if v:
                        self.mem[(ep, base | j)] = v
                    if q:
                        self.brin[(ep, base | j)] = q
                k += taille
            return g
        if code == 28:
            # 0.62 : lister un dossier (le nom depuis le dossier de la machine ; vide : lui-même) ; ses noms se lisent
            # comme un fichier ; absent : M128 (inconnu) ; pas un dossier : M128 - 1 (faux)
            if self.dossier is None:
                return M128
            nom = self.texte_memoire(arg)
            r = lister_dossier(os.path.join(self.dossier, nom) if nom else self.dossier)
            if r is None or r is False:
                return M128 if r is None else M128 - 1
            canal = max([1] + list(self.fichiers)) + 1
            self.fichiers[canal] = ["l", [ord(ch) for ch in r], 0, ""]
            return canal
        if code == 57:
            # 0.952 : la mémoire du grand tas jusqu'à cette place : ici, chaque page naît quand on y écrit
            return 1
        if code == 25:
            # le compte des instructions jouées (instructions() du prélude)
            return self.pas
        if code == 26:
            # effacer n mots de l'étage 3 à partir de p (arg = p + n * 2^32 ; 0.952), comme les boucles de nouveau d'avant
            # (0.6k) : chaque mot écrit à zéro, l'ADN vérifié ; une seule instruction au lieu de neuf par mot
            p, n = arg & 0xFFFFFFFF, (arg >> 32) & 0xFFFFFFFF
            for k in range(n):
                self.ecrire_mem((3 << 62) + p + k, 0)
            return 0
        if code == 27:
            # le compilateur du lecteur d'ADN (0.6n bis) : le texte en mémoire compilé (ici par vtx128.py, la
            # référence ; Lugus en Rust le donne à vtxc128), les importations cherchées dans le dossier de la machine ;
            # ses mots se lisent comme un fichier, « a,b,c;\n », ou « ! » suivi de l'erreur
            if self.dossier is None:
                return M128
            src = "".join(chr(self.lire(arg + 1 + k) & 0x1FFFFF) for k in range(min(self.lire(arg), 1 << 24)))
            try:
                if os.path.dirname(ici) not in sys.path:
                    sys.path.insert(0, os.path.dirname(ici))
                import vtx128
                vtx128.COMPAT_64 = False
                vtx128.REACTIONS.clear()
                mots, etiq = vtx128.assembler(vtx128.compiler(src, dossier=self.dossier), True)
                # 0.62 : après les mots, les noms des fonctions (« nom|mot » par ligne), comme Lugus en Rust
                rendu = ",".join(map(str, mots)) + ";\n" + "".join(
                    f"{k[2:].split('·')[0].lower()}|{v // 2}\n" for k, v in etiq.items()
                    if k.startswith("F_") and not k.endswith("·FIN"))       # 0.939 : la fin d'une fonction : « F_NOM·FIN »
            except Exception as e:      # noqa: BLE001
                rendu = "!" + str(e).rstrip()
            canal = max([1] + list(self.fichiers)) + 1
            self.fichiers[canal] = ["l", [ord(ch) for ch in rendu], 0, ""]
            return canal
        if code == 22:
            etat = getattr(self, "_etat_disque", 0)
            self._etat_disque = 0
            return etat
        if code == 19:
            ancienne = self.__dict__.get("_cadence", 16)
            self._cadence = min(arg, 60000)
            return ancienne
        if code == 18 and arg == 2:
            import time
            return int(time.time())              # 0.859n : la date (secondes depuis 1970, temps universel)
        if code == 40:
            # 0.859n : lancer(commande), attendue ; son code de sortie, -1 (M128) impossible ; refusé sans dossier
            if self.dossier is None:
                return M128
            import subprocess
            try:
                r = subprocess.run(self.texte_memoire(arg), shell=True, cwd=self.dossier)
            except OSError:
                return M128
            return r.returncode if r.returncode >= 0 else M128
        if code == 18:
            import time
            debut = self.__dict__.setdefault("_debut", time.monotonic())
            return int((time.monotonic() - debut) * 1000)
        return M128

    def jeter_cube(self, adr):
        e, i = self.place(adr)
        f = i >> 24
        pages = {(j >> 16) & 255 for (ee, j) in list(self.mem) + list(self.brin) if ee == e and j >> 24 == f}
        self.mem = {k: v for k, v in self.mem.items() if not (k[0] == e and k[1] >> 24 == f)}
        self.brin = {k: v for k, v in self.brin.items() if not (k[0] == e and k[1] >> 24 == f)}
        for p in range(256):
            self.pages_vues.add((e, (f << 8) | p))
        return len(pages)

    def nom_fichier_cube(self, e, f):
        """0.63 : cube128-NOM-e-f.cub sous un cube mère, cube128-e-f.cub sinon"""
        return f"cube128-{self.mere}-{lettre_etage(e)}-{f}.cub" if self.mere is not None else f"cube128-{lettre_etage(e)}-{f}.cub"

    def ranger_cube(self, adr):
        e, i = self.place(adr)
        f = i >> 24
        if self.dossier is None:
            return M128
        pages = {}
        for (ee, j), v in self.mem.items():
            if ee == e and j >> 24 == f and v:
                pages.setdefault((j >> 16) & 255, None)
        for (ee, j), q in self.brin.items():
            if ee == e and j >> 24 == f and q:
                pages.setdefault((j >> 16) & 255, None)
        h = [ENTETE]
        for p in sorted(pages):
            base = (f << 24) | (p << 16)
            h.append(p.to_bytes(4, "little"))
            h.append(b"".join(self.mem.get((e, base | j), 0).to_bytes(16, "little") for j in range(65536)))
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
                noter_etat(self, mere_mettre_a_jour(self.dossier, "cube128", self.mere, e, f, len(pages), b"".join(h), True))
        except OSError:
            return M128
        return len(pages)

    # --- exécution
    def demi(self, p):
        """La demi-instruction n° p : la moitié haute du mot p / 2 si p est pair, la basse sinon."""
        w = self.mem.get((0, (p >> 1) & M120), 0)
        return (w >> 64) if p & 1 == 0 else w & M64

    def pas_unique(self):
        h = self.demi(self.pc)
        op, d, s, t, wl = h >> 48, (h >> 44) & 15, (h >> 40) & 15, (h >> 36) & 15, (h >> 32) & 15
        imm = h & M32
        si = imm - (1 << 32) if imm >> 31 else imm
        if wl not in LARGEUR:
            raise Erreur(f"largeur {wl} refusée à la demi-instruction {self.pc}")
        L = LARGEUR[wl]
        m = (1 << L) - 1
        S, T, D = self.r[s], self.r[t], self.r[d]
        Sm, Tm = S & m, T & m
        suivant = (self.pc + 1) & M120
        nq = L // 2
        if op == 0x00:
            pass
        elif op in (0x01, 0x06):
            y = Tm if op == 0x01 else si & m
            x = Sm + y
            self.poser(d, x, x > m, L)
        elif op in (0x02, 0x07, 0x0E, 0x0F):
            y = Tm if op in (0x02, 0x0E) else si & m
            x = (Sm - y) & m
            if op in (0x02, 0x07):
                self.ecrire(d, x)
            self.z, self.n, self.c = x == 0, (x >> (L - 1)) == 1, Sm < y
        elif op == 0x03:
            self.poser(d, Sm * Tm, False, L)
        elif op == 0x4E:
            self.poser(d, (Sm * Tm) >> L, False, L)
        elif op == 0x1E:
            self.poser(d, (signe(Sm, L) * signe(Tm, L)) >> L, False, L)
        elif op in (0x0C, 0x0D):
            if Tm == 0:
                self.poser(d, m if op == 0x0C else Sm, False, L)
            else:
                self.poser(d, Sm // Tm if op == 0x0C else Sm % Tm, False, L)
        elif op in (0x1A, 0x1B):
            a, b = signe(Sm, L), signe(Tm, L)
            if b == 0:
                self.poser(d, m if op == 0x1A else Sm, False, L)
            else:
                q = abs(a) // abs(b)
                if (a < 0) != (b < 0):
                    q = -q
                self.poser(d, q if op == 0x1A else a - q * b, False, L)
        elif op == 0x04:
            self.poser(d, Sm << 2, False, L)
        elif op == 0x05:
            self.poser(d, Sm >> 2, False, L)
        elif op == 0x08:
            self.poser(d, Sm << (T & (L - 1)), False, L)
        elif op == 0x09:
            self.poser(d, Sm >> (T & (L - 1)), False, L)
        elif op == 0x17:
            self.poser(d, signe(Sm, L) >> (T & (L - 1)), False, L)
        elif op in (0x14, 0x15, 0x16):
            self.poser(d, {0x14: Sm & Tm, 0x15: Sm | Tm, 0x16: Sm ^ Tm}[op], False, L)
        elif op == 0x12:
            self.poser(d, ~Sm, False, L)
        elif op == 0x1C:
            self.poser(d, Sm)
        elif op == 0x1D:
            self.poser(d, signe(Sm, L))
        elif op == 0x4C:
            x = Sm + Tm + int(self.c)
            self.poser(d, x, x > m, L)
        elif op == 0x4D:
            y = Tm + int(self.c)
            self.poser(d, Sm - y, Sm < y, L)
        elif op == 0x50:
            self.poser(d, bin(Sm).count("1"))
        elif op in (0x0A, 0x2B):
            k = self.demi(suivant)
            self.poser(d, k if op == 0x0A else (k << 64) | (D & M64))
            suivant = (suivant + 1) & M120
        elif op == 0x18:
            self.poser(d, si, False, L)
        elif op == 0x19:
            self.poser(d, imm, False, L)
        elif op == 0x0B:
            self.ecrire(d, S)
        elif op in (0x1F, 0x22):
            # l'étage dans les deux bits du haut de la largeur : 127-126 (adresse longue), 63-62 (adresse courte)
            e = (imm if op == 0x1F else T) & 3
            self.ecrire(d, (Sm & ~(3 << (L - 2))) | (e << (L - 2)))
        # --- quaternaire
        elif op in (0x10, 0x11, 0x13):
            f = {0x10: min, 0x11: max, 0x13: lambda x, y: (x + y) & 3}[op]
            self.poser(d, quits(f, Sm, Tm, nq), False, L)
        elif op == 0x4F:
            x = Sm ^ Tm
            self.poser(d, ~(x | (x >> 1)) & F128 & m, False, L)
        elif op == 0x56:
            self.poser(d, ((Sm & Tm) & V128) | ((Sm | Tm) & F128), False, L)
        elif op == 0x57:
            self.poser(d, ((Sm | Tm) & V128) | ((Sm & Tm) & F128), False, L)
        elif op in (0x58, 0x59):
            v = ((Sm & V128) >> 1) | ((Sm & F128) << 1)
            self.poser(d, v ^ m if op == 0x59 else v, False, L)
        elif op == 0x5A:
            self.poser(d, (Sm >> ((T & (nq - 1)) * 2)) & 3)
        elif op == 0x54:
            # un mot porte L / 2 quits (64 à la largeur 128, 32 à la largeur 64)
            self.poser(d, (self.lire(S + T // nq) >> ((T % nq) * 2)) & 3)
        elif op == 0x55:
            a, k = (S + T // nq) & M128, (T % nq) * 2
            self.ecrire_mem(a, (self.lire(a) & ~(3 << k)) | ((D & 3) << k))
        elif op == 0x38:
            self.poser(d, sum(x * y for x, y in zip(voies(S, L), voies(T, L))), False, L)
        elif op == 0x39:
            sp = self.r[14]
            n, wd, q, k, o = [self.mem.get((0, (sp + 4 - j) & M120), 0) for j in range(5)]
            qs = [voies(self.lire(q + j), L) for j in range(wd)]
            for i in range(n):
                acc = 0
                for j in range(wd):
                    acc += sum(x * y for x, y in zip(qs[j], voies(self.lire(k + i * wd + j), L)))
                self.ecrire_mem(o + i, acc & m)
        # --- mémoire, pile, sauts, canaux, brin
        elif op == 0x20:
            self.poser(d, self.lire(self.pas_nulle(S + si)))
        elif op == 0x21:
            self.ecrire_mem(self.pas_nulle(D + si), S)
        elif op == 0x29:
            self.poser(d, self.lire(self.pas_nulle(S + T)))
        elif op == 0x2A:
            self.ecrire_mem(self.pas_nulle(D + T), S)
        elif op in (0x2C, 0x2D):
            # 0.70 : LDT / STT, la case T d'un tableau, vérifiée (la poignée : S pour LDT, D pour STT ; imm : la ligne)
            def etage3(x):
                return (x & m & ~(3 << (L - 2))) | (3 << (L - 2))
            poignee = S if op == 0x2C else D
            n = self.lire(etage3(poignee))
            if Tm >= n:
                raise Erreur(hors_du_tableau(imm, signe(Tm, L), n))
            case = etage3(self.lire(etage3(poignee + 2)) + Tm)
            if op == 0x2C:
                self.poser(d, self.lire(case))
            else:
                self.ecrire_mem(case, S)
        elif op == 0x25:
            self.poser(d, self.lire((self.r[13] + si) & M120))
        elif op == 0x26:
            self.ecrire_mem((self.r[13] + si) & M120, D)
        elif op == 0x27:
            self.r[14] = (self.r[14] - 1) & M120
            self.borner_pile()
            self.ecrire_mem(self.r[14], S)
        elif op == 0x28:
            v = self.lire(self.r[14])
            self.r[14] = (self.r[14] + 1) & M120
            self.ecrire(d, v)
        elif op in (0x30, 0x31, 0x32, 0x35, 0x36, 0x33):
            saut = {0x30: True, 0x31: self.z, 0x32: not self.z, 0x35: self.c, 0x36: not self.c, 0x33: True}[op]
            if op == 0x33:
                self.r[14] = (self.r[14] - 1) & M120
                self.borner_pile()
                self.ecrire_mem(self.r[14], suivant)
            if saut:
                suivant = imm
        elif op == 0x34:
            suivant = self.lire(self.r[14]) & M120
            self.r[14] = (self.r[14] + 1) & M120
        elif op == 0x23:
            self.ecrire(d, self.entree.popleft() if self.entree else 0)
        elif op == 0x24:
            self.sortie.append(S)
        elif op == 0x51:
            self.poser(d, self.lire_canal(S), False, L)
        elif op == 0x52:
            self.ecrire_canal(T, S)
        elif op == 0x53:
            self.poser(d, self.service(S, T), False, L)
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
        # --- flottants quaternaires
        elif 0x40 <= op <= 0x4B or op in (0x5B, 0x5C, 0x5D, 0x6C, 0x6D, 0x6E):
            self.flottant(op, d, S, T, wl, imm)
        # --- les voies
        elif 0x80 <= op <= 0x84 or 0x89 <= op <= 0x8B:
            a, b = voies(S), voies(T)
            if op == 0x80:
                v = de_voies([x + y for x, y in zip(a, b)])
            elif op == 0x81:
                v = de_voies([x - y for x, y in zip(a, b)])
            elif op == 0x82:
                v = de_voies([x * y for x, y in zip(a, b)])
            elif op == 0x83:
                v = de_voies([min(x, y) for x, y in zip(a, b)])
            elif op == 0x84:
                v = de_voies([max(x, y) for x, y in zip(a, b)])
            elif op == 0x89:
                v = de_voies([S & M32] * 4)
            elif op == 0x8A:
                v = a[T & 3]
            else:
                c = voies(D)
                c[imm & 3] = S & M32
                v = de_voies(c)
            self.poser(d, v)
        # --- la matière
        elif op == 0x90:
            k = T & 7
            self.poser(d, (S >> CODONS[k][0]) & ((1 << CODONS[k][1]) - 1) if k in CODONS else 0)
        elif op == 0x91:
            k = imm & 7
            if k in CODONS:
                dec, nb = CODONS[k]
                mk = ((1 << nb) - 1) << dec
                self.poser(d, (S & ~mk) | ((T << dec) & mk))
            else:
                self.poser(d, S)
        elif op == 0x92:
            p = min(imm & 511, 256)
            a, b = voies(S), voies(T)
            coul = [(a[k] * (256 - p) + b[k] * p) >> 8 for k in (1, 2, 3)]
            mat = (((a[0] >> 30) | (b[0] >> 30)) & 3) << 30
            for k in range(1, 6):
                dec, nb = CODONS[k]
                x, y = (a[0] >> dec) & 63, (b[0] >> dec) & 63
                mat |= ((x * (256 - p) + y * p) >> 8) << dec
            self.poser(d, de_voies([mat] + coul))
        elif op == 0x93:
            self.poser(d, S ^ (((1 << 96) - 1) << 32))
        elif op == 0x3F:
            self.arrete = True
        else:
            raise Erreur(f"code d'opération inconnu : {op:#06x} à la demi-instruction {self.pc}")
        self.pc = suivant
        self.pas += 1

    def flottant(self, op, d, S, T, wl, imm):
        F = FORMAT[wl]
        brut = S                                   # S tel quel : la source d'une conversion
        S, T = S & F.masque, T & F.masque
        li = LARGEUR.get(imm & 3, 128)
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
        elif op in (0x48, 0x49):
            x = brut & ((1 << li) - 1)
            v = F.de_entier(signe(x, li) if op == 0x49 else x)
        elif op in (0x4A, 0x4B):
            v = F.vers_entier(S, op == 0x4B, li)
        elif op == 0x6E:
            G = FORMAT.get(imm & 3, Q128)
            v = G.vers(F, brut & G.masque)
        elif op == 0x6C:
            v = vers_ieee(F, S, F.taille)
        else:
            v = de_ieee(F, brut & ((1 << F.taille) - 1), F.taille)
        self.poser(d, v)

    def executer(self, max_pas=5_000_000):
        while not self.arrete:
            if self.pas >= max_pas:
                raise Erreur(f"limite de {max_pas} instructions atteinte")
            self.pas_unique()

    def ligne_corpus(self):
        mem = sorted(((e << 120) | i, v) for (e, i), v in self.mem.items() if e >= 1 and v)
        br = sorted(((e << 120) | i, q) for (e, i), q in self.brin.items() if q)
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
