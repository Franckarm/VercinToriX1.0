"""0.848 : écrit essai-VERSION.bat depuis outils/essai_modele.bat (CRLF, ASCII, sans accents) et le vérifie.

    python3 outils/faire_essai.py 0.848 "le titre (ASCII)" [FICHIER_EXTRA] -o DOSSIER

Vérifié : ASCII seulement, fins de ligne CRLF, chaque « call :x » et « goto :x » a son étiquette, les « ( » et « ) »
s'équilibrent sur chaque ligne de commande, le zip et le journal portent la version."""
import os
import re
import sys

ici = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
# 0.912 : --banc : le banc seul (banc_modele.bat → banc-VERSION.bat), sans le reste de l'essai
banc = "--banc" in args
if banc:
    args.remove("--banc")
sortie = "."
if "-o" in args:
    i = args.index("-o")
    sortie = args[i + 1]
    del args[i:i + 2]
v, titre = args[0], args[1]
extra = open(args[2], encoding="ascii").read() if len(args) > 2 else ""
t = open(os.path.join(ici, "banc_modele.bat" if banc else "essai_modele.bat"), encoding="ascii").read()
t = t.replace("@V@", v).replace("@TITRE@", titre).replace("@EXTRA@", extra.rstrip("\n"))
t = t.replace("\r\n", "\n")
erreurs = []
try:
    t.encode("ascii")
except UnicodeEncodeError as e:
    erreurs.append(f"un caractère hors ASCII : {e}")
etiquettes = set(re.findall(r"^:(\w+)", t, re.M))
for cible in re.findall(r"(?:call|goto)\s+:(\w+)", t, re.I):
    if cible.lower() != "eof" and cible not in etiquettes:
        erreurs.append(f"l'étiquette « :{cible} » manque")
for n, l in enumerate(t.split("\n"), 1):
    if l.lower().startswith("rem") or l.startswith("echo"):
        continue
    if l.count("(") != l.count(")") and "for /f" not in l:
        erreurs.append(f"ligne {n} : parenthèses déséquilibrées")
if "@" in t.replace("@echo off", "").replace("@(", ""):
    erreurs.append("un « @…@ » n'est pas remplacé")
if erreurs:
    print("\n".join(erreurs))
    sys.exit(1)
f = os.path.join(sortie, f"{'banc' if banc else 'essai'}-{v}.bat")
open(f, "w", encoding="ascii", newline="\r\n").write(t)
# 0.881b : chaque programme .vtx que l'essai nomme doit être dans le paquet (la 0.881 avait oublié taranis/)
import re, zipfile
z = os.path.join(sortie, f"vtx-{v}.zip")
if os.path.exists(z):
    dans = set(zipfile.ZipFile(z).namelist())
    manque = sorted(n for n in set(re.findall(r"([\w\\]+\.vtx)", extra)) if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), n.replace("\\", "/"))) and "vtx/" + n.replace("\\", "/") not in dans)
    if manque:
        sys.exit("ces programmes manquent au paquet : " + ", ".join(manque))
else:
    print("(le paquet n'est pas encore fait : les programmes nommés ne sont pas contrôlés)")
print(f"{f} : écrit et vérifié ({t.count(chr(10))} lignes)")
