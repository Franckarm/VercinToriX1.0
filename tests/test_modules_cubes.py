"""0.936 : les cubes nommés et les régions d'un module importé « comme » sont les siens (ca.relief, ca.notes) : ils ne
heurtent pas ceux du programme ; les mêmes mots par vtx128.py et vtxc128, la même sortie ; un recouvrement dit avec le
nom tel qu'on l'écrit (ca.notes)."""
import os
import re
import subprocess
import sys
import tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(ICI)
sys.path[:0] = [R]
import vtx128
vtx128.COMPAT_64 = False
LUGUS = os.path.join(R, "vtx-rs", "target", "release", "lugus")
ok = True


def dire(nom, bon, detail=""):
    global ok
    ok &= bon
    print(("OK   " if bon else "ÉCHEC ") + nom + ("" if bon else " : " + str(detail)[:300]))


MODULE = ("cube relief @2;\ncube tuiles[2] @2;\nregion notes @3[100..110];\n"
          "fonction poser(i, h) { @relief[i] = h; @tuiles(1)[i] = h * 2; @notes[i] = h + 1; }\n"
          "fonction lire(i) { retour @relief[i] + @tuiles(1)[i] + @notes[i]; }\n")
PROG = ('importer "carte.vtx" comme ca;\ncube relief @2;\nregion notes @3[200..210];\n'
        "fonction principal() { @relief[3] = 7; @notes[3] = 9; ca.poser(3, 5); "
        "afficher(@relief[3], @notes[3], ca.lire(3), @ca.relief[3], @ca.notes[3], @ca.tuiles(1)[3]); }\n")


def mots_et_sortie(d, nom, src, attendu, x64=True):
    p = os.path.join(d, nom + ".vtx")
    open(p, "w", encoding="utf-8").write(src)
    f = os.path.join(d, nom + ".mots")
    subprocess.run([LUGUS, "compiler", p, f], capture_output=True, text=True)
    ml = [int(x) for x in open(f).read().split(";")[0].split(",") if x.strip()] if os.path.exists(f) else []
    m, _ = vtx128.assembler(vtx128.compiler(src, dossier=d), True)
    dire(f"{nom} : les mêmes mots par vtx128.py et vtxc128 ({len(ml)} mots)", m == ml)
    sortie = subprocess.run([LUGUS, p], capture_output=True, text=True).stdout.strip()
    dire(f"{nom} : la sortie sur Lugus", sortie == attendu, sortie)
    if x64 and sys.platform.startswith("linux"):
        x = os.path.join(d, nom + "_x64")
        subprocess.run([LUGUS, "forger", p, "--x64-linux", "--seul", "-o", x], capture_output=True, text=True)
        sx = subprocess.run([x], capture_output=True, text=True).stdout.strip() if os.path.exists(x) else "?"
        dire(f"{nom} : la sortie du code machine", sx == attendu, sx)
        fg = os.path.join(d, nom + "_forge")
        subprocess.run([LUGUS, "forger", p, "-o", fg], capture_output=True, text=True)
        sf = subprocess.run([fg], capture_output=True, text=True).stdout.strip() if os.path.exists(fg) else "?"
        dire(f"{nom} : la sortie de la forge", sf == attendu, sf)


with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "carte.vtx"), "w", encoding="utf-8").write(MODULE)
    mots_et_sortie(d, "module", PROG, "7 9 21 5 6 10")
    r = PROG.replace("region notes @3[200..210];", "region notes @3[105..120];")
    p = os.path.join(d, "r.vtx")
    open(p, "w", encoding="utf-8").write(r)
    rs = subprocess.run([LUGUS, p], capture_output=True, text=True)
    dit_c = (rs.stdout + rs.stderr).strip().splitlines()[0] if (rs.stdout + rs.stderr).strip() else ""
    try:
        vtx128.compiler(r, dossier=d)
        dit_p = ""
    except vtx128.VtxError as e:
        dit_p = str(e).splitlines()[0]
    attendu = "cette région recouvre la région « ca.notes » « notes »"
    dire("refusé de même : " + attendu, attendu in dit_c and attendu in dit_p, (dit_c, dit_p))
print("Les cubes des modules : tout est conforme" if ok else "Les cubes des modules : des écarts")
sys.exit(0 if ok else 1)
