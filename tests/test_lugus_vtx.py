#!/usr/bin/env python3
"""0.861 : Lugus écrit en vtx (lugus/lugus.vtx), la machine du pas à pas d'Ogmios 0.3. Les deux compilateurs en donnent
les mêmes mots ; forgée en code machine (sans Rust), elle redonne les 600 lignes du corpus de conformité de Lugus
(spu128/corpus128.txt) ; jouée sur la machine Rust aussi ; et des programmes d'exemple, compilés puis joués par elle,
sortent ce que sort Lugus.

    python3 tests/test_lugus_vtx.py"""
import os
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
LUGUS = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
DOS = os.path.join(racine, "lugus")
TMP = tempfile.mkdtemp(prefix="lugus-vtx-")
CORPUS = os.path.join(racine, "spu128", "corpus128.txt")
ATTENDU = open(os.path.join(racine, "spu128", "corpus128_attendu.txt")).read().strip("\n").split("\n")
echecs = []


def verifier(nom, ok, detail=""):
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok else " : " + str(detail)[:400]))
    if not ok:
        echecs.append(nom)


def ecarts(obtenu):
    o = obtenu.strip("\n").split("\n")
    return sum(1 for a, b in zip(ATTENDU, o) if a != b) + abs(len(ATTENDU) - len(o))


# les mêmes mots par les deux compilateurs
sys.path.insert(0, racine)
import vtx128  # noqa: E402
for nom in ("corpus", "essai"):
    f = os.path.join(DOS, nom + ".vtx")
    a = os.path.join(TMP, nom + "_vtxc.mots")
    r = subprocess.run([LUGUS, "compiler", f, a], capture_output=True, text=True)
    mots_py = vtx128.assembler(vtx128.compiler(open(f, encoding="utf-8").read(), dossier=DOS))
    mots_c = open(a).read().split(";")[0].strip() if r.returncode == 0 and os.path.exists(a) else ""
    verifier(f"lugus/{nom}.vtx : les mêmes mots par vtx128.py et vtxc128", mots_c == ",".join(map(str, mots_py)),
             r.stdout + r.stderr)

# sur la machine Rust
r = subprocess.run([LUGUS, os.path.join(DOS, "corpus.vtx"), CORPUS], capture_output=True, text=True, timeout=1800)
verifier("sur Lugus (Rust) : les 600 lignes du corpus", ecarts(r.stdout) == 0, f"{ecarts(r.stdout)} écart(s)")

# en code machine (Linux : l'ELF est lancé ici)
if sys.platform == "linux":
    exe = os.path.join(TMP, "corpus")
    f = subprocess.run([LUGUS, "forger", os.path.join(DOS, "corpus.vtx"), "--x64-linux", "--seul", "-o", exe],
                       capture_output=True, text=True, timeout=900)
    verifier("forgée en code machine (sans Rust)", f.returncode == 0 and os.path.exists(exe), f.stdout + f.stderr)
    if os.path.exists(exe):
        r = subprocess.run([exe, CORPUS], capture_output=True, text=True, timeout=600)
        verifier("en code machine : les 600 lignes du corpus", ecarts(r.stdout) == 0, f"{ecarts(r.stdout)} écart(s)")
    jeu = os.path.join(TMP, "essai")
    f = subprocess.run([LUGUS, "forger", os.path.join(DOS, "essai.vtx"), "--x64-linux", "--seul", "-o", jeu],
                       capture_output=True, text=True, timeout=900)
    verifier("lugus/essai.vtx forgé", f.returncode == 0, f.stdout + f.stderr)
    for prog in ("premiers/bonjour.vtx", "premiers/textes.vtx", "premiers/tableaux.vtx", "premiers/purge.vtx",
                 "flottant64/precision.vtx", "entier128/factorielle128.vtx", "petuar/pi_machin.vtx", "petuar/quatre_etats.vtx"):
        p = os.path.join(racine, "exemples", prog)
        if not os.path.exists(p):
            continue
        d = os.path.dirname(p)
        mots = os.path.join(TMP, "prog.mots")
        subprocess.run([LUGUS, "compiler", p, mots], capture_output=True, text=True, cwd=d)
        ref = subprocess.run([LUGUS, p], capture_output=True, text=True, cwd=d, stdin=subprocess.DEVNULL).stdout
        r = subprocess.run([jeu, mots], capture_output=True, text=True, cwd=d, stdin=subprocess.DEVNULL, timeout=600)
        lignes = [x for x in r.stdout.split("\n") if not (x.startswith("(") and x.endswith(" pas)"))]
        ok = "".join(lignes).replace(" ", "") == ref.replace("\n", "").replace(" ", "")
        verifier(f"{prog} joué par Lugus en vtx : la sortie de Lugus", ok, r.stdout[-300:] + " / " + ref[-300:])
print("Lugus en vtx : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
sys.exit(1 if echecs else 0)
