#!/usr/bin/env python3
"""0.859l : la carte des rôles (docs/vtx-carte-des-roles.md) vérifiée.

1. La propriété : les réserves du prélude et du compilateur ne se recouvrent pas entre elles ; vtx128.py et vtxc128 ont
   les mêmes (RESERVES, reserve_qui, COPIES_DEBUT et COPIES_FIN) ; les blocs du code machine (XB_) non plus.
2. Les régions (« region NOM @E[A..B]; ») : les deux compilateurs donnent les mêmes mots et refusent de même (deux régions
   qui se recouvrent, une région sur une réserve, une écriture à une adresse écrite dans une réserve).
3. Les flèches de la carte : chacune a son contrat (le test qui vérifie ce qu'une pièce transmet à l'autre) ; celles qui
   n'en ont pas encore sont dites (elles ne font pas échouer le test : elles sont le travail qui reste).
"""
import os
import re
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ici)
import vtx128  # noqa: E402

vtx128.COMPAT_64 = False
LUGUS = os.path.join(ici, "vtx-rs", "target", "release", "lugus")
echecs = 0


def dire(ok, quoi):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi)
    if not ok:
        echecs += 1


# ---- 1. la propriété
src128 = open(os.path.join(ici, "vtxc", "vtxc128.vtx"), encoding="utf-8").read()
res = vtx128.RESERVES
recouvre = [(a, b) for i, a in enumerate(res) for b in res[i + 1:] if a[0] == b[0] and a[1] < b[2] and b[1] < a[2]]
dire(not recouvre, "les réserves du prélude et du compilateur ne se recouvrent pas" + (f" : {recouvre}" if recouvre else ""))
cd = int(re.search(r"constante COPIES_DEBUT = (0x[0-9A-Fa-f]+|\d+);", src128).group(1), 0)
cf = int(re.search(r"constante COPIES_FIN = (0x[0-9A-Fa-f]+|\d+);", src128).group(1), 0)
dire((cd, cf) == (vtx128.COPIES_DEBUT, vtx128.COPIES_FIN), f"les copies des segments au même endroit dans les deux compilateurs ({cd}..{cf})")
corps = re.search(r"fonction reserve_qui\(etage, a, b\) \{(.*?)\n\}", src128, re.S).group(1)
bornes = re.findall(r"a < (\w+) && (\w+) < b", corps)
val = {"COPIES_FIN": cf, "COPIES_DEBUT": cd}
bornes = [(val.get(y, None) or int(y), val.get(x, None) or int(x)) for x, y in bornes]
dire(bornes == [(r[1], r[2]) for r in res], "vtxc128 (reserve_qui) et vtx128.py (RESERVES) : les mêmes réserves")
# les blocs du code machine : XB_ (la mémoire du programme) ; chaque bloc tient avant le suivant
xb = {m.group(1): int(eval(m.group(2))) for m in re.finditer(r"constante (XB_\w+) = ([0-9 +]+);", src128)}
taille_io = int(re.search(r"constante X_IO_TAILLE = (\d+);", src128).group(1)) if "X_IO_TAILLE" in src128 else 0
dire(xb.get("XB_IO", 0) >= xb.get("XB_FIN_TAB", 0) and taille_io > 0,
     f"le bloc des fichiers du code machine (XB_IO = {xb.get('XB_IO')}, {taille_io} octets) après la table des pages")

# ---- 2. les régions, dans les deux compilateurs
CAS = [
    ("une région, lue et écrite par son nom", "region journal @3[33554432..33554532];\nregion autre @2[0..50];\n"
     "fonction principal() {\n    pour i dans 0..10 { @journal[i] = i * i; }\n    @autre[3] = 7;\n"
     "    sortie(@journal[9]); sortie(@3[33554441]); sortie(@2[3]);\n}\n", None),
    ("une région sur le tas du prélude", "region a @3[1100000000..1100000100];\nfonction principal() { sortie(1); }\n",
     "recouvre ce qui appartient au prélude"),
    ("deux régions qui se recouvrent", "region a @2[0..100];\nregion b @2[50..150];\nfonction principal() { sortie(1); }\n",
     "recouvre la région « a »"),
    ("une écriture à une adresse écrite dans une réserve", "fonction principal() { @3[14680056] = 5; sortie(1); }\n",
     "appartient au prélude"),
    ("une région sur les copies des segments", "region c @3[16777300..16777400];\nfonction principal() { sortie(1); }\n",
     "appartient au compilateur"),
]
with tempfile.TemporaryDirectory() as d:
    for nom, src, attendu in CAS:
        f = os.path.join(d, "r.vtx")
        open(f, "w", encoding="utf-8").write(src)
        try:
            mp = vtx128.assembler(vtx128.compiler(src, dossier=d), True)[0]
            ep = None
        except vtx128.VtxError as e:
            mp, ep = None, str(e)
        r = subprocess.run([LUGUS, "compiler", f, os.path.join(d, "x.mots")], capture_output=True, text=True)
        if r.returncode == 0:
            ml = [int(x) for x in open(os.path.join(d, "x.mots")).read().split(";")[0].split(",") if x]
            el = None
        else:
            ml, el = None, (r.stdout + r.stderr)
        if attendu is None:
            dire(mp is not None and mp == ml, nom + " : les mêmes mots")
        else:
            dire(ep is not None and attendu in ep and el is not None and attendu in el
                 and ep.split(" : ", 1)[-1] in el, nom + " : refusée de même par les deux compilateurs")

# ---- 3. les flèches de la carte et leur contrat
FLECHES = [
    ("vtxc128 -> Lugus (les mots)", "vtx-rs/target/release/lugus renouveler (le point fixe)", "outils/renouveler.sh"),
    ("vtxc128 -> vtxc128 (le code machine se recompile)", "lugus autonomie (trois générations, le même exécutable)",
     "vtx-rs/src/lugus.rs"),
    ("code machine -> Lugus (les mêmes sorties)", "forge/test_x64.py", "forge/test_x64.py"),
    ("forge Rust -> Lugus (les mêmes sorties)", "forge/test_forge128.py", "forge/test_forge128.py"),
    ("Taranis -> processeur (les mêmes empreintes)", "tests/test_taranis_noyaux.py", "tests/test_taranis_noyaux.py"),
    ("vtx128.py -> vtxc128 (les mêmes mots)", "verifier.py --deux, outils/memes_mots128.py", "outils/memes_mots128.py"),
    ("le Druide -> la forge (l'ARN lu)", "tests/test_druide_deballe.py", "tests/test_druide_deballe.py"),
    ("Gutuater -> la forge (la carte directe)", "tests/test_gutuater.py", "tests/test_gutuater.py"),
    ("le Vergobret -> le programme forgé (lot, fondre)", "tests/test_fondre.py", "tests/test_fondre.py"),
    ("le cube -> son anticube et son ombre (la réparation)", "tests/test_cubes_natif.py", "tests/test_cubes_natif.py"),
    ("le prélude -> le programme (le tas, ses réserves)", "tests/test_roles.py (ce test)", "tests/test_roles.py"),
    ("le Druide -> Ogmios (les conseils)", "tests/test_druide_conseiller.py", "tests/test_druide_conseiller.py"),
    ("le lecteur d'ADN -> importer (l'empreinte)", "tests/test_catalogue.py", "tests/test_catalogue.py"),
    ("le code machine -> le Druide (PROG.deballe, PROG.poids)", "tests/test_druide_deballe.py", "tests/test_druide_deballe.py"),
    ("ranger_cube -> le disque, en code machine", None, None),
]
sans = 0
for fl, test, fichier in FLECHES:
    if fichier is None:
        print(f"     pas encore de contrat : {fl}")
        sans += 1
    else:
        dire(os.path.exists(os.path.join(ici, fichier)), f"{fl} : gardée par {test}")
print(f"\nla carte des rôles : {len(FLECHES) - sans} flèches gardées, {sans} sans contrat encore")
print("rôles : tout est conforme" if echecs == 0 else f"rôles : {echecs} échec(s)")
sys.exit(1 if echecs else 0)
