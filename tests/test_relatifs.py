"""0.936 : le relatif dans une structure et le tableau de relatifs : vtx128.py (qui connaît désormais le relatif) et
vtxc128 donnent les mêmes mots ; Lugus, le code machine et la forge la même sortie (avec et sans « dunon; ») ; les
programmes du dépôt qui s'en servent (fannkuch) ; le champ ambigu refusé de même."""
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


EX = os.path.join(R, "exemples128", "relatifs.vtx")
ATTENDU = "-3 -1 1 0 -3 -1 -5\n-12 -3 1\n-12 -3 8 -1\nde -10 à 3 : 13 tours\n-4 -1 1"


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
    src0 = open(EX, encoding="utf-8").read()
    for nom, src in (("Lugus", src0), ("Dunon", "dunon;\n" + src0)):
        mots_et_sortie(d, nom, src, ATTENDU)
    for chemin in ("mesures/benchmarks_game/fannkuch.vtx", "exemples/premiers/relatifs.vtx"):
        p = os.path.join(R, chemin)
        f = os.path.join(d, "f.mots")
        subprocess.run([LUGUS, "compiler", p, f], capture_output=True, text=True)
        ml = [int(x) for x in open(f).read().split(";")[0].split(",") if x.strip()]
        m, _ = vtx128.assembler(vtx128.compiler(open(p, encoding="utf-8").read(), dossier=os.path.dirname(p)), True)
        dire(f"{chemin} : les mêmes mots par vtx128.py et vtxc128 ({len(ml)} mots)", m == ml)
    refus = [("structure A { x: relatif; }\nstructure B { y; x; }\nfonction principal() { }",
              "le champ « x » est d'un autre type dans B et relatif dans A : donne-leur deux noms"),
             ("structure A { t: relatif[]; }\nstructure B { t: relatif; }\nfonction principal() { }",
              "le champ « t » est relatif dans B et un tableau de relatifs dans A : donne-leur deux noms")]
    for k, (r, attendu) in enumerate(refus):
        p = os.path.join(d, f"r{k}.vtx")
        open(p, "w", encoding="utf-8").write(r + "\n")
        rs = subprocess.run([LUGUS, p], capture_output=True, text=True)
        dit_c = (rs.stdout + rs.stderr).strip().splitlines()[0] if (rs.stdout + rs.stderr).strip() else ""
        try:
            vtx128.compiler(r + "\n", dossier=d)
            dit_p = ""
        except vtx128.VtxError as e:
            dit_p = str(e).splitlines()[0]
        dire(f"refusé de même : {attendu}", attendu in dit_c and attendu in dit_p, (dit_c, dit_p))
print("Les relatifs : tout est conforme" if ok else "Les relatifs : des écarts")
sys.exit(0 if ok else 1)
