"""0.933 : les tableaux de structures (Nom[]) : vtx128.py et vtxc128 donnent les mêmes mots ; Lugus, le code machine et
la forge la même sortie (avec et sans « dunon; ») ; les mêmes refus par les deux compilateurs."""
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


EX = os.path.join(R, "exemples128", "tableaux_structures.vtx")
ATTENDU = "Forge 3 lisser\nAtelier 1 pinceau\nlisser 2\ncreuser"
with tempfile.TemporaryDirectory() as d:
    src0 = open(EX, encoding="utf-8").read()
    for nom, src in (("Lugus", src0), ("Dunon", "dunon;\n" + src0)):
        p = os.path.join(d, nom + ".vtx")
        open(p, "w", encoding="utf-8").write(src)
        f = os.path.join(d, "x.mots")
        subprocess.run([LUGUS, "compiler", p, f], capture_output=True, text=True)
        ml = [int(x) for x in open(f).read().split(";")[0].split(",") if x.strip()]
        m, _ = vtx128.assembler(vtx128.compiler(src, dossier=d), True)
        dire(f"{nom} : les mêmes mots par vtx128.py et vtxc128 ({len(ml)} mots)", m == ml)
        sortie = subprocess.run([LUGUS, p], capture_output=True, text=True).stdout.strip()
        dire(f"{nom} : la sortie sur Lugus", sortie == ATTENDU, sortie)
        if sys.platform.startswith("linux"):
            x = os.path.join(d, nom + "_x64")
            subprocess.run([LUGUS, "forger", p, "--x64-linux", "--seul", "-o", x], capture_output=True, text=True)
            sx = subprocess.run([x], capture_output=True, text=True).stdout.strip() if os.path.exists(x) else "?"
            dire(f"{nom} : la sortie du code machine", sx == ATTENDU, sx)
    refus = [("structure Pt { x; } structure Q { y; } fonction principal() { soit t: Pt[] = []; ajouter(t, Q { y: 1 }); }",
              "un tableau de Pt ne reçoit que des Pt, pas une référence à Q"),
             ("structure Pt { x; } fonction principal() { soit t = [Pt { x: 1 }]; t[0] = 5; }",
              "un tableau de Pt ne reçoit que des Pt, pas un entier"),
             ("structure Pt { x; } fonction principal() { soit t = [Pt { x: 2 }]; trier(t); }",
              "« trier » ne s'applique pas à un tableau de Pt"),
             ("structure Pt { x; } structure Q { y; } fonction f(t: Q[]) { retour longueur(t); } "
              "fonction principal() { soit t = [Pt { x: 2 }]; afficher(f(t)); }",
              "« f » attend un tableau de Q, pas un tableau de Pt")]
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
print("Les tableaux de structures : tout est conforme" if ok else "Les tableaux de structures : des écarts")
sys.exit(0 if ok else 1)
