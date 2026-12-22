#!/usr/bin/env python3
"""0.940 : la patrouille du code machine. Un exécutable se relit avant de partir : un seul bit changé dans son code, il ne part pas
et le dit. Il se relit à la fin : un code abîmé pendant l'exécution, le résultat n'est pas rendu pour bon. Une réaction qui porte
un isotope lourd (« -> a lourd ») se relit à chaque entrée et à chaque sortie. Les témoins : le début, la longueur, la signature."""
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
T = tempfile.mkdtemp(prefix="patrouille-x64-")
ENV = dict(os.environ, VTX_DRUIDE="non", VTX_UTILISATEUR=os.path.join(T, "u"))
echecs = 0
M = (1 << 64) - 1


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a):
    r = subprocess.run(a, capture_output=True, cwd=T, env=ENV, timeout=600)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def signature(b):
    """la même que x_sceau (vtxc128) et R_RELIRE (le code machine)"""
    h, i = 14695981039346656037, 0
    while True:
        fini = i + 8 >= len(b)
        if fini:
            i = len(b) - 8
        h = ((h ^ int.from_bytes(b[i:i + 8], "little")) * 11400714819323198485) & M
        h ^= h >> 29
        i += 8
        if fini:
            return h


if sys.platform != "linux":
    print("la patrouille du code machine : essayée sous Linux seulement")
    sys.exit(0)
open(os.path.join(T, "iso.vtx"), "w", encoding="utf-8").write("""reaction freinage(v: flottant, d: flottant) -> a: flottant {
    = v * v / (2.0 * d)   -> a lourd
}
fonction principal() { afficher(freinage(30.0, 45.0)); }
""")
c, t = jouer(V, "forger", "iso.vtx", "-o", "iso")
c, t = jouer("./iso")
dire(c == 0 and t == "10.0\n", "sain : il part, il rend son résultat", (c, t))
b = open(os.path.join(T, "iso"), "rb").read()
fin = struct.unpack_from("<Q", b, 64 + 32)[0]                     # la première partie de l'ELF : l'en-tête, puis le code
code, base = b[4096:fin], 0x401000
temoins = []
for i in range(fin, len(b) - 24):
    d, l, s = struct.unpack_from("<QQQ", b, i)
    if base <= d < base + len(code) and 8 <= l <= len(code) and d + l <= base + len(code) and s == signature(code[d - base:d - base + l]):
        temoins.append((d, l, s))
dire(len(temoins) == 2 and temoins[0][:2] == (base, len(code)) and temoins[1][1] < 2000, "deux témoins : tout le code, et la réaction", temoins)
graines = random.Random(940)
vus = dits = 0
for _ in range(60):
    x = bytearray(b)
    x[4096 + graines.randrange(len(code))] ^= 1 << graines.randrange(8)
    p = os.path.join(T, "abime")
    open(p, "wb").write(x)
    os.chmod(p, 0o755)
    c, t = jouer(p)
    # (un bit touché dans le début même, ou dans une routine dont la patrouille se sert, peut arrêter le programme sans un mot, ou
    # avec un autre : 0.942, le décodeur d'adresses, « écriture dans un mot ADN ») ; ce qui compte : arrêté, et aucun résultat
    vus += c != 0 and "10.0" not in t
    dits += "cet exécutable est abîmé" in t
dire(vus == 60 and dits >= 50, f"un bit changé dans le code, soixante fois au hasard : il ne part jamais (et le dit {dits} fois)", (vus, dits))
if shutil.which("gdb"):
    d, l, _ = temoins[1]

    def gdb(adr):
        c, t = jouer("gdb", "-batch", "-ex", "starti", "-ex", f"hbreak *{hex(d)}", "-ex", "continue", "-ex",
                     f"set *(unsigned char*){hex(adr)} ^= 4", "-ex", "delete", "-ex", "continue", "./iso")
        return t
    t = gdb(d + l // 2)
    dire("la réaction « freinage », un isotope lourd, est abîmée" in t and "10.0" not in t, "la réaction abîmée en mémoire : arrêtée en y entrant", t[-400:])
    # douze autres endroits du code : là où le programme passe encore, il peut tomber ; ailleurs, la relecture de la fin le voit. Il ne
    # finit jamais comme si de rien n'était
    dits, muets = 0, 0
    for k in range(12):
        t = gdb(base + len(code) * (2 * k + 1) // 24)
        dits += "abîmé en mémoire pendant l'exécution" in t
        muets += "exited normally" in t
    dire(dits >= 4 and muets == 0, "un autre morceau abîmé pendant l'exécution (douze endroits) : dit à la fin, jamais tu",
         (dits, muets, t[-300:]))
else:
    print("     (gdb absent : les avaries en mémoire ne sont pas essayées)")
print("la patrouille du code machine : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
