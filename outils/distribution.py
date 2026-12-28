"""0.961 : le dépôt à distribuer (la 1.0), bâti depuis celui-ci : les programmes prêts à lancer, le mode d'emploi, les exemples, les droits. Ni essais, ni témoins, ni carnet.

    python3 outils/distribution.py DOSSIER [--vtx VTX] [--sources]

VTX : l'outil qui forge (sans lui, pas de programmes, et le script le dit). --sources : les sources avec, comme dans le paquet livré."""
import os
import shutil
import subprocess
import sys

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
    sys.exit(__doc__)
d = os.path.abspath(sys.argv[1])
if os.path.isdir(d) and any(x != ".git" for x in os.listdir(d)):
    sys.exit(d + " : ce dossier n'est pas vide")
os.makedirs(d, exist_ok=True)
PAGES = {"AUTEUR.md": "AUTEUR.md", "TIERS.md": "TIERS.md", "DROITS-1.0-brouillon.md": "DROITS.md", "gobatix/LISEZMOI.md": "docs/gobatix.md"}
for n in ("langage", "grammaire", "dictionnaire", "vocabulaire", "chimie"):
    PAGES["docs/vtx-%s.md" % n] = "docs/%s.md" % n
suivis = subprocess.check_output(["git", "-c", "core.quotepath=off", "ls-files"], cwd=racine, text=True, encoding="utf-8").splitlines()
manque = [x for x in PAGES if x not in suivis]
if manque:
    sys.exit("il manque : " + ", ".join(manque))


def copier(de, vers):
    os.makedirs(os.path.dirname(os.path.join(d, vers)) or d, exist_ok=True)
    shutil.copyfile(os.path.join(racine, de), os.path.join(d, vers))


for de, vers in PAGES.items():
    copier(de, vers)
for x in suivis:
    if x.startswith("exemples128/phrases/"):
        copier(x, "exemples/" + x[len("exemples128/phrases/"):])
    elif x.startswith("gobatix/recettes/"):
        copier(x, x)
if "--sources" in sys.argv:
    for x in suivis:
        if x.startswith(("vtxc/", "forge/", "chimie/", "lugus/", "ogmios/", "sucellos/", "gobatix/", "belenos/", "taranis/", "druide/", "maponos/", "gutuater/", "vergobret/", "bibliotheque/", "maths/")) \
                and x.endswith((".vtx", ".s", ".potion")):
            copier(x, "sources/" + x)
prets = []
if "--vtx" in sys.argv:
    vtx = os.path.abspath(sys.argv[sys.argv.index("--vtx") + 1])
    for de, vers in (("vtxc/vtx.vtx", "vtx.exe"), ("ogmios/ogmios.vtx", "ogmios.exe"), ("gobatix/gobatix.vtx", "gobatix.exe")):
        r = subprocess.run([vtx, "forger", os.path.join(racine, de), "-o", os.path.join(d, vers), "--windows"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=dict(os.environ, VTX_DRUIDE="non"))
        if not os.path.exists(os.path.join(d, vers)):
            sys.exit(vers + " n'a pas été forgé : " + (r.stdout + r.stderr)[-400:])
        prets.append(vers)
open(os.path.join(d, "LISEZMOI.md"), "w", encoding="utf-8", newline="\n").write("""# VercinToriX 1.0

Un langage de programmation en français, écrit en lui-même, avec son atelier (Ogmios) et son modeleur (Gobatix). Rien à installer : ni bibliothèque, ni autre langage.

- **`ogmios.exe`** : l'atelier. Une feuille vide propose huit débuts ; F5 lance.
- **`gobatix.exe`** : le modeleur. Le menu Druide propose des pièces toutes faites.
- **`vtx.exe`** : l'outil, pour un terminal. `vtx exemples/guet.vtx` lance un programme ; `vtx aide` dit le reste.

```
eau est 12
quand eau > 9 : afficher "la digue lâche"
```

Le langage : `docs/langage.md`. Gobatix : `docs/gobatix.md`.

**Avant de vous en servir, lisez `DROITS.md`.** L'auteur : `AUTEUR.md`. Ce qui vient d'ailleurs : `TIERS.md`.
""")
n = sum(len(f) for r_, _, f in os.walk(d) if ".git" not in r_)
print("%s : %d fichiers%s" % (d, n, ", " + ", ".join(prets) if prets else " ; sans les programmes (--vtx VTX pour les forger)"))
if "brouillon" in open(os.path.join(d, "DROITS.md"), encoding="utf-8").read().lower():
    print("DROITS.md est encore un brouillon : à trancher par l'auteur avant de publier quoi que ce soit")
