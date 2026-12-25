"""0.862 : le paquet livré, vtx-VERSION.zip, avec un seul dossier « vtx » : ce qui sert à construire, à programmer et à
lire. Les tests, les mesures, les archives et les essais restent dans le dépôt.

    python3 outils/paquet.py 0.862 -o DOSSIER [--graine VTX.EXE]"""
import os
import subprocess
import sys
import zipfile

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v = sys.argv[1]
d = sys.argv[sys.argv.index("-o") + 1] if "-o" in sys.argv else "."
SANS = ("tests/", "mesures/", "docs/archives/", "spu64/", "scor/", "compression/", "genomique/", "partition/", "ombre/",
        "logique/", "jeu2/", "outils/", "taranis/", "editeur/", ".vscode/", "vtxc/test_", "vtxc/hasard", "forge/test_",
        "spu128/test_", "spu128/verifier", "verifier.", "epreuve/", ".gitignore", "vtxc/vtxc128.mots", "vtxc/vtxc64",
        "vtxc/vtxc.vtx", "feu/feu-anime.gif", "belenos/gergovie_apprenti", "belenos/gergovie_orage",
        "belenos/gergovie_projection", "belenos/mesurer_", "belenos/fluide_", "belenos/fabriquer_", "belenos/tourbillons",
        "labyrinthe-du-cube.html", "spu128/corpus", "surface/")
f = os.path.join(d, "vtx-%s.zip" % v)
n = 0
with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for x in subprocess.check_output(["git", "-c", "core.quotepath=off", "ls-files"], cwd=racine, text=True).splitlines():
        # 0.881b : les programmes de Taranis écrits en vtx (vulkan.vtx, sonde.vtx…) partent ; ses outils Python restent
        # 0.911 : le banc officiel en vtx part aussi (l'essai le lance) ; ses versions C, Rust, Java, Python restent
        if (not x.startswith(SANS) or (x.startswith("taranis/") and x.endswith(".vtx"))
                or (x.startswith("mesures/benchmarks_game/") and x.endswith(".vtx")) or x == "mesures/largeur.vtx"):
            z.write(os.path.join(racine, x), "vtx/" + x)
            n += 1
    # 0.907 : la graine (vtx forgé par vtx, hors du dépôt) : le père du premier essai, sans Rust
    if "--graine" in sys.argv:
        z.write(sys.argv[sys.argv.index("--graine") + 1], "vtx/graine/vtx_graine.exe")
        n += 1
print("%s : %d fichiers, %.1f Mo" % (f, n, os.path.getsize(f) / 1e6))
