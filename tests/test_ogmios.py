#!/usr/bin/env python3
"""0.956 : Ogmios sur Sucellos (ogmios/ogmios.vtx), l'atelier de Vercintorix. Forgé par l'outil, il se joue sans fenêtre : « ogmios_vtx FICHIER VTX --gestes
SCENARIO » (une ligne, un geste), et dit ce qu'il a : le texte, les marques, les cases de la paillasse, ce qu'un programme a écrit. On vérifie :
une édition et l'enregistrement (les fins de ligne \\r\\n et la marque de tête gardées) ; F5, une faute, une erreur en marche ; le pas à pas ; la paillasse (chaque
geste réécrit le texte, une ligne serrée se déplie) ; les atomes et leurs combinaisons ; le rangement de Fischer (le fil de Hilbert de chimie/fischer.py, la
signature sans les noms, « existe déjà ») ; le cube, ses images reconnues à leur empreinte ; le chat du Druide.

    python3 tests/test_ogmios.py [--images DOSSIER]"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, ici, os.path.join(racine, "chimie")]
import fischer  # noqa: E402
from atelier import BAS, FIN, SAUVER, SUPPR, Atelier, cases, frappe  # noqa: E402

LUGUS = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
IMAGES = sys.argv[sys.argv.index("--images") + 1] if "--images" in sys.argv else None
D = tempfile.mkdtemp(prefix="ogmios-")
echecs = []


def dire(ok, nom, detail=""):
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok or not detail else " : " + str(detail)[:1500]), flush=True)
    if not ok:
        echecs.append(nom)


def fin(titre="Ogmios"):
    shutil.rmtree(D, ignore_errors=True)
    print(titre + " : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
    sys.exit(1 if echecs else 0)


A = Atelier(D)
VTX, ENV, MAISON, lire, ecrire, jouer = A.vtx, A.env, A.maison, A.lire, A.ecrire, A.jouer
dire(A.la, "Ogmios, forgé par vtx", A.dit)
if not A.la:
    fin()

# ---- 1. écrire
ESSAI = "// un essai\r\nafficher 1\r\nafficher \"été\"\r\n"
ecrire("e.vtx", "\ufeff" + ESSAI)
t = jouer("e.vtx", ["touche %d" % BAS, "touche %d" % FIN] + frappe(" + 2") + SAUVER + ["dire"])
dire(lire("e.vtx") == "\ufeff" + ESSAI.replace("afficher 1", "afficher 1 + 2"), "une édition enregistrée : les \\r\\n, la marque de tête et les accents gardés", (lire("e.vtx"), t))
dire("état vrai" in t[-1], "le programme est relu : il se compile", t[-1])
ecrire("r.vtx", "\n")
jouer("r.vtx", frappe("x est 4\nsi x > 3 :\nafficher \"ab") + ["touche %d" % FIN, "touche 13", "touche 8"] + frappe("afficher x") + SAUVER)
dire((lire("r.vtx") or "").rstrip("\n") == "x est 4\nsi x > 3 :\n    afficher \"ab\"\nafficher x", "« : » puis Entrée ouvre un retrait, Retour arrière le ferme ; les guillemets vont par deux",
     repr(lire("r.vtx")))
c = subprocess.run([VTX, "r.vtx"], capture_output=True, text=True, encoding="utf-8", cwd=D, env=ENV)
dire(c.stdout == "ab\n4\n", "et ce programme tourne", c.stdout + c.stderr)

ecrire("f.vtx", "afficher 1\n")
t = jouer("f.vtx", ["touche %d" % FIN] + frappe("2") + ["menu 108", "touche 27", "fini", "menu 108", "touche 13", "fini"])
dire("fini 0" in t[0] and "fini 1" in t[0] and lire("f.vtx") == "afficher 12\n", "quitter avec une feuille changée : Échap reste, Entrée enregistre puis quitte", (t, lire("f.vtx")))

# ---- 2. lancer
ecrire("l.vtx", 'soit t = [1, 2, 3];\npour x dans t { afficher("tour " + texte(x)); }\nafficher(t[1 + longueur(t)]);\n')
t = jouer("l.vtx", ["attendre", "menu 301", "attendre", "dire"])
dire("tour 1 / tour 2 / tour 3" in t[-1] and "marque 3" in t[-1] and "état variable" in t[-1], "F5 : ce qu'il écrit ; l'erreur en marche est dite sur sa ligne, en « variable »", t[-1])
ecrire("l.vtx", "soit x = 1;\nafficher(x +);\n")
t = jouer("l.vtx", ["attendre", "dire"])
dire("marque 2" in t[-1] and "état faux" in t[-1], "une faute est dite sur sa ligne avant qu'on lance", t[-1])
ecrire("l.vtx", "exemple double(2) == 5\nfonction double(x) { retour 2 * x; }\nafficher double(4);\n")
t = jouer("l.vtx", ["attendre", "menu 301", "attendre", "dire"])
dire("est faux" in t[-1] and "/ 8 /" not in t[-1], "un exemple faux : le programme ne part pas", t[-1])

ecrire("d.vtx", 'nom est demander("Ton nom ? ")\nafficher "Salut", nom\n')
t = jouer("d.vtx", ["attendre", "menu 301", "attendre 3000", "repondre Ana", "attendre", "dire"])
dire("Ton nom ? Ana" in t[-1] and "Salut Ana" in t[-1], "un programme qui demande : la question paraît, la réponse lui arrive", t[-1])

ecrire("b_ogmios_essai.vtx", "soit k = 0;\ntantque k < 600 { afficher(k); dormir(100); k += 1; }\n")
t = jouer("b_ogmios_essai.vtx", ["attendre", "menu 301", "attendre 4000", "menu 302", "attendre 20000", "dire", "menu 301", "attendre 3000"])
dire("le programme tourne" not in t[-1].split("\n")[0], "arrêter un programme qui tourne", t[-1][:300])
if os.name != "nt":
    r = subprocess.run(["pgrep", "-x", "b_ogmios_essai"], capture_output=True, text=True)
    dire(r.stdout == "", "l'atelier fermé, le programme lancé ne reste pas derrière", r.stdout)

# ---- 3. le pas à pas
ecrire("p.vtx", "fonction double(x) {\n    soit r = 2 * x;\n    retour r;\n}\nsoit a = 5;\nsoit b = double(a);\nafficher b;\n")
t = jouer("p.vtx", ["attendre", "menu 305", "attendre", "menu 305", "menu 305", "menu 305", "dire"])
dire("double ligne" in t[-1] and re.search(r"^    x 5$", t[-1], re.M), "le pas à pas entre dans une fonction : la pile des appels, les variables par leur nom", t[-1])
dire(re.search(r"^    double ligne 3\n    x 5\n    r 10\n    principal appelée ligne 6$", t[-1], re.M), "qui a appelé, et de quelle ligne", t[-1])
ecrire("p.vtx", "fonction double(x) {\n    retour 2 * x;\n}\nsoit b = double(5);\nafficher(b + double(1));\n")
t = jouer("p.vtx", ["attendre", "menu 305", "attendre", "menu 305", "dire"])
dire(re.search(r"^    double ligne 2\n    x 5\n    principal appelée ligne 4$", t[-1], re.M), "une fonction d'une seule ligne : on y entre aussi", t[-1])

# ---- 4. la paillasse
CHUTE = "reaction chute(h, g) -> t {\n    = 2 * h -> double\n    = double / g -> carre\n    = carre + 1 -> t\n}\nafficher chute(8, 2)\n"


def port(k, i):
    return k[7] + 62 + 20 * i


def geste(nom, src, ligne, gestes, attendu):
    """gestes : une fonction des cases du paragraphe de la ligne"""
    ecrire("c.vtx", src)
    debut = ["touche %d" % BAS] * ligne
    k = cases(jouer("c.vtx", debut + ["dire"])[-1])
    t = jouer("c.vtx", debut + gestes(k) + SAUVER + ["dire"])
    dire(lire("c.vtx") == attendu, "la paillasse : " + nom, repr(lire("c.vtx")) + str(k) + t[-1][:300])


geste("tirer une liaison sur une entrée", CHUTE, 1, lambda k: ["tirer %d %d %d %d" % (k[0][6] + k[0][8], port(k[0], 0), k[2][6], port(k[2], 1))], CHUTE.replace("double / g", "double / h"))
geste("délier une entrée", CHUTE, 1, lambda k: ["tirer %d %d %d %d" % (k[2][6], port(k[2], 1), k[2][6] - 40, 700)], CHUTE.replace("double / g", "double / _"))
geste("délier, puis annuler", CHUTE, 1, lambda k: ["tirer %d %d %d %d" % (k[2][6], port(k[2], 1), k[2][6] - 40, 700), "menu 201"], CHUTE)
geste("retirer une case (Suppr)", CHUTE, 1, lambda k: ["clic %d %d" % (k[1][6] + 60, k[1][7] + 40), "touche %d" % SUPPR], CHUTE.replace("    = 2 * h -> double\n", ""))
geste("éditer une case (double clic)", CHUTE, 1, lambda k: ["double %d %d" % (k[1][6] + 60, k[1][7] + 40)] + frappe("s\n"), CHUTE.replace("-> double\n", "-> doubles\n"))
FONC = "fonction f(x) {\n    soit a = x * 2;\n    soit b = x + 1;\n    si a > b {\n        afficher(a);\n    }\n    retour a - b;\n}\nafficher f(3);\n"
geste("déplacer une case : ses lignes suivent", FONC, 1, lambda k: ["tirer %d %d %d %d" % (k[2][6] + 60, k[2][7] + 15, k[1][6] + 60, k[1][7] + 4)],
      FONC.replace("    soit a = x * 2;\n    soit b = x + 1;\n", "    soit b = x + 1;\n    soit a = x * 2;\n"))
# dans une fonction, les cases sont l'une sous l'autre, et les mots de la case choisie se tirent (0.960) : « a » de la première, sur le « x » de la deuxième
def mot(k, col, long_=1):
    return k[6] + 36 + 14 * (len(k[1].split("·")) - 1) + 8 * col + 4 * long_, k[7] + 15


LIEN = "fonction h(x) {\n    soit a = x;\n    soit b = x;\n    retour a - b;\n}\nafficher h(3);\n"
geste("tirer un mot sur un autre", LIEN, 1, lambda k: ["clic %d %d" % (k[1][6] + 200, k[1][7] + 15), "tirer %d %d %d %d" % (*mot(k[1], 5), *mot(k[2], 9))], LIEN.replace("soit b = x", "soit b = a"))
geste("sortir un mot : la place est libre", LIEN, 1, lambda k: ["clic %d %d" % (k[2][6] + 200, k[2][7] + 15), "tirer %d %d %d %d" % (*mot(k[2], 9), k[2][6] + 60, k[2][7] + 200)], LIEN.replace("soit b = x", "soit b = _"))
SERREE = "fonction g(x) { soit a = x * 2; si a > 9 { retour 9; } retour a; }     // tout sur une ligne\nafficher g(2); afficher g(20);\n"
ecrire("c.vtx", SERREE)
k = cases(jouer("c.vtx", ["dire"])[-1])
dire([x[1] for x in k] == ["H", "C", "Si", "He", "He"], "une ligne serrée : une case par instruction", k)
geste("en retirer une met une instruction par ligne", SERREE, 0, lambda k: ["clic %d %d" % (k[2][6] + 60, k[2][7] + 15), "touche %d" % SUPPR],
      "// tout sur une ligne\nfonction g(x) {\n    soit a = x * 2;\n    retour a;\n}\nafficher g(2); afficher g(20);\n")
ecrire("c.vtx", "\n// le premier\nfonction un() { retour 1; }\n\nfonction deux() { retour 2; }\n\nafficher un() + deux();\n")
k = cases(jouer("c.vtx", ["clic 860 100", "dire"])[-1])
t = jouer("c.vtx", ["clic 860 100", "tirer %d %d %d %d" % (k[0][6] + 60, k[0][7] + 40, k[1][6] + 60, k[1][7] + k[1][9] - 4)] + SAUVER)
dire(lire("c.vtx") == "\nfonction deux() { retour 2; }\n\n// le premier\nfonction un() { retour 1; }\n\nafficher un() + deux();\n", "déplacer un paragraphe : son commentaire le suit",
     repr(lire("c.vtx")) + str(k))

ACCOLADES = '''fonction ouvrante(x) {
    si x == '{' { retour 1; }
    si x == '"' { retour 2; }     // « { »
    retour contient_texte("a { b", car_texte(x));
}
fonction apres(y) {
    retour y + 1;
}
afficher ouvrante('{'), apres(2);
'''
ecrire("c.vtx", ACCOLADES)
k = cases(jouer("c.vtx", ["touche %d" % BAS] * 6 + ["dire"])[-1])
dire([x[0] for x in k] == [6, 7] and [x[1] for x in k] == ["H", "He"], "une accolade, un guillemet écrits entre deux apostrophes ne ferment ni n'ouvrent rien", k)
k = cases(jouer("c.vtx", ["touche %d" % BAS, "dire"])[-1])
dire([x[1] for x in k][:1] == ["H"] and len(k) == 6, "et leur paragraphe se lit en entier", k)

# ---- 5. les atomes, Fischer
ecrire("a.vtx", """importer "RACINE/sucellos/su.vtx" comme su;
importer "RACINE/sucellos/page.vtx" comme pg;
importer "RACINE/ogmios/atomes.vtx" comme at;
importer "RACINE/ogmios/fischer.vtx" comme fi;
fonction principal() {
    soit t = at.table();
    pour l dans ["0;0;C", "x * 2;0;C", "3;0;Li", "f(x);0;N", "afficher(a + 1);3;Ne·C", "si a > b;1;Si·C", "retour f(a) + 1;4;He·N·C", "[1, 2];0;Na", "constante PI = 3;3;Au", "x sinon 0;0;Zn", "fusion(a, b);0;S",
                 "@2[k];0;Fe", "souris_x();0;Cu", "pour x dans t;2;Mg", "(a, b);5;H", "racine(x);0;P", "vrai;0;S", "Point { x: 1 };0;Al", "hasard(6);0;Ra"] {
        soit z = decouper(l, ";"); soit a = assembler(at.tous(t, z[0], nombre(z[1]) sinon 0), "·");
        si a != z[2] && z[0] != "0" { afficher("écart " + l + " : " + a); }
    }
    pour i dans 0..400 { soit h = (i * 7919 + i * i * 104729) % 16777216; soit c = fi.case_du_fil(h, 8); afficher("fil " + texte(h) + " " + texte(c & 255) + " " + texte((c >> 8) & 255) + " " + texte(c >> 16)); }
    soit m = fi.masses_connues(); soit avant = 0;
    pour w dans 1..6000 { soit c = fi.colonne(m, w, 0); si c < avant || c > 4095 { afficher("écart colonne " + texte(w)); } avant = c; }
    afficher("masse " + texte(fi.masse(["H", "Si·C", "He"])));
}
""".replace("RACINE", racine.replace("\\", "/")))
c = subprocess.run([VTX, "a.vtx"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=D, env=ENV)
f = [tuple(int(z) for z in x.split()[1:]) for x in c.stdout.splitlines() if x.startswith("fil ")]
dire("écart" not in c.stdout and "masse 45" in c.stdout, "les atomes d'une case et leurs combinaisons ; la masse ; les colonnes, dans l'ordre des masses", c.stdout[:600] + c.stderr)
dire(len(f) == 400 and all(fischer.case_du_fil(h) == (x, y, z) for h, x, y, z in f), "le fil de Hilbert : le même que chimie/fischer.py")
ecrire("j.vtx", "fonction plus_clair(a, b) {\n    si a > b { retour a; }\n    retour b;\n}\nfonction autre_(a, b) {\n    si a < b { retour a; }\n    retour b;\n}\n"
       "fonction plus_grand(x, y) {\n\n    si x > y { retour x; }     // le même\n    retour y;\n}\nafficher plus_grand(1, 2);\n")
t = jouer("j.vtx", ["touche %d" % BAS] * 8 + ["dire"])
dire("existe déjà : plus_clair" in t[-1], "le même paragraphe sous un autre nom : « existe déjà »", t[-1])
t = jouer("j.vtx", ["touche %d" % BAS] * 4 + ["dire"])
dire("existe déjà" not in t[-1], "un paragraphe qui en diffère d'un signe n'est pas le même", t[-1])

ecrire("j.vtx", "fonction plus_clair(a, b) {\n    si a > b { retour a; }\n    retour b;\n}\nafficher plus_clair(1, 2);\n")
t = jouer("j.vtx", ["touche %d" % FIN] + frappe(" // le plus clair") + ["menu 311", "dire"])
dire("les deux font la même chose : 2 paragraphe(s)" in t[-1], "ce qui a changé depuis l'ouverture : rien", t[-1])
t = jouer("j.vtx", ["touche %d" % BAS] * 2 + ["touche %d" % FIN, "touche 8", "touche 8", "touche 97", "touche 59", "menu 311", "dire"])
dire("changé    : plus_clair" in t[-1] and "pareils   : 1 paragraphe(s)" in t[-1], "ce qui a changé depuis l'ouverture : un paragraphe", t[-1])

# ---- 5 bis. les atomes dans la marge du texte : un clic sur celui d'une ligne choisit sa case, qui s'éclaire
ecrire("m.vtx", "fonction f(x) {\n    soit a = x * 2;\n    si a > 9 { retour 9; }\n    retour a;\n}\nafficher f(3);\n")
t = jouer("m.vtx", ["clic 58 136", "dire", "clic 200 200", "dire", "menu 411", "dire"])
dire("ligne 3" in t[0] and "choisie 3" in t[0] and "éclairé 3 5 12" in t[0] and "marge 1 rubans, 5 signes" in t[0], "un clic sur l'atome d'une ligne choisit sa case et l'éclaire", t[0])
dire("marge 0 rubans, 0 signes" in t[-1], "« Les atomes dans le texte » s'éteint", t[-1])

# ---- 5 ter. la feuille vide, la relecture sans enregistrer, « + case », un texte qui vient d'ailleurs (0.960). La fenêtre : 1700 × 940 ; la paillasse va de 651 à 1300
VIDES = [(690 + 306 * (i % 2) + 60, 196 + 66 * (i // 2) + 28) for i in range(8)]
bons = []
for i, (x, y) in enumerate(VIDES):
    for n in os.listdir(D):
        if n.startswith("mon_programme"):
            os.remove(os.path.join(D, n))
    t = jouer("", ["clic %d %d" % (x, y), "veiller", "attendre", "dire"])
    bons.append("état vrai" in t[-1] and not os.path.exists(os.path.join(D, "mon_programme.vtx")) and len(cases(t[-1])) > 1)
dire(all(bons), "la feuille vide : les huit départs s'écrivent d'un clic et se compilent, sans rien enregistrer", bons)
ecrire("n.vtx", "afficher 1\n")
t = jouer("n.vtx", ["attendre", "touche %d" % FIN] + frappe(" +") + ["veiller", "attendre", "dire"])
dire("état faux" in t[-1] and "marque 1" in t[-1] and lire("n.vtx") == "afficher 1\n", "une faute se dit pendant qu'on écrit ; le fichier n'a pas bougé", t[-1])
ecrire("mod_.vtx", "fonction double(x) { retour 2 * x; }\n")
ecrire("n.vtx", "importer \"mod_.vtx\" comme m\nafficher m.double(3)\n")
t = jouer("n.vtx", ["attendre", "touche %d" % BAS, "touche %d" % FIN] + frappe(" + 1") + ["veiller", "attendre", "dire"])
dire("état vrai" in t[-1], "un brouillon trouve les modules qui sont à côté de sa feuille", t[-1])
ecrire("n.vtx", "x est 4\nafficher x\n")
t = jouer("n.vtx", ["clic 1240 99", "clic 1200 146"] + frappe("\n") + SAUVER + ["dire"])
dire(lire("n.vtx") == "x est 4\nafficher x\nafficher _\n", "« + case » écrit dans la manière du programme : une phrase", (lire("n.vtx"), t[-1][:400]))
ecrire("n.vtx", "total = 0\nfor i in range(1, 4):\n    total += i\nprint(\"total\", total)\n")
t = jouer("n.vtx", ["attendre", "dire", "clic 480 104"] + SAUVER + ["dire"])
c = subprocess.run([VTX, "n.vtx"], capture_output=True, text=True, encoding="utf-8", cwd=D, env=ENV)
dire(c.stdout == "total 6\n" and "for i in" not in (lire("n.vtx") or ""), "un texte écrit en Python : « Le dire en vtx » le traduit, et il tourne", (lire("n.vtx"), c.stdout, t[-1][:300]))
ecrire("n.vtx", "Structure P :\n    nom: texte\n\nFonction dire_(p) :\n    Afficher p.nom\n    p.nom ?\n        \"Ana\" : afficher 1\n        autre : afficher 2\n    fin\n\nl est [\n    P { nom: \"Ana\" }\n]\ndire_(l[0])\n")
k = cases(jouer("n.vtx", ["dire"])[-1])
k2 = cases(jouer("n.vtx", ["touche %d" % BAS] * 4 + ["dire"])[-1])
dire([x[1] for x in k] == ["H", "Al", "Na", "N"] and [x[1] for x in k2] == ["H", "Ne", "Si", "Si", "Si", "He"][:len(k2)] and len(k2) == 5,
     "les atomes justes : les majuscules, une structure, une liste sur plusieurs lignes, les cas d'une question ; « fin » n'est pas une case", (k, k2))

# ---- 6. le cube : ses images, leur empreinte (le cadre du cube seulement : rien n'y dépend de l'heure)
ecrire("i.vtx", "constante PRIX = 12;\nsoit noms = [\"Brennos\", \"Epona\"];\nfonction total(n) {\n    soit s = 0;\n    pour i dans 0..n { s += i * PRIX; }\n    retour s;\n}\n"
       "pour x dans noms { afficher x, total(longueur(x)); }\n")
jouer("i.vtx", ["attendre"] + ["touche %d" % BAS] * 3 + ["attendre 1", "photo molecule.ppm", "clic 1345 66", "photo fischer.ppm", "clic 1526 66", "photo mots.ppm"])
EMPREINTES = {"molecule": "5ddd541899ff3adc", "fischer": "9be2594cc27e7b28", "mots": ""}               # (les mots changent avec le compilateur : pas d'empreinte)
vues = []
for n, attendue in EMPREINTES.items():
    p = os.path.join(D, n + ".ppm")
    b = open(p, "rb").read() if os.path.exists(p) else b""
    b = b[len(b) - 1700 * 940 * 3:]
    vue = b"".join(b[(y * 1700 + 1302) * 3:(y * 1700 + 1700) * 3] for y in range(84, 420)) if b else b""
    e = hashlib.sha256(vue).hexdigest()[:16]
    vues.append(e)
    dire(e == attendue if attendue else len(vue) > 0 and e not in vues[:-1], "le cube, vue « %s » : l'image attendue" % n, e)
    if IMAGES and vue:
        os.makedirs(IMAGES, exist_ok=True)
        open(os.path.join(IMAGES, n + ".ppm"), "wb").write(b"P6\n398 336\n255\n" + vue)


# ---- 7. le chat du Druide : la phrase devient sa seule empreinte, chaque question est signée et porte la preuve
def f64(t):
    h = 14695981039346656037
    for c in t:
        h = ((h ^ ord(c)) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def f32(t):
    h = 2166136261
    for c in t:
        h = ((h ^ ord(c)) * 16777619) % 4294967296
    return h


boite = os.path.join(MAISON, ".vercintorix", "nemeton", "parloir")
os.makedirs(boite)
for n in (1, 2):
    corps = "parloir 1\nde druide\nnumero %d\netat vrai\nréponse %d du Druide\n" % (n, n)
    open(os.path.join(boite, "r-%04d.txt" % n), "w", encoding="utf-8").write(corps + "somme %d\n" % f32(corps))
t = jouer("i.vtx", ["chat phrase x", "attendre 1", "chat aide", "attendre 1", "dire"])
q = [open(os.path.join(boite, "q-%04d.txt" % n), encoding="utf-8").read() if os.path.exists(os.path.join(boite, "q-%04d.txt" % n)) else "" for n in (1, 2)]
H = f64("x")
c1 = "parloir 1\nde createur\nnumero 1\ndemande cle %d\npreuve %d\n" % (H, f64("%d|1|cle %d" % (H, H)))
c2 = "parloir 1\nde createur\nnumero 2\ndemande aide\npreuve %d\n" % f64("%d|2|aide" % H)
dire(q == [c1 + "somme %d\n" % f32(c1), c2 + "somme %d\n" % f32(c2)] and "phrase" not in q[0] + q[1], "le chat du Druide : la phrase devient sa seule empreinte, chaque question porte sa preuve", (q, t[-1][:300]))
b2, nem2 = os.path.join(D, "boite2"), os.path.join(D, "nem2")
os.makedirs(b2)
os.makedirs(nem2)
for n in ("q-0001.txt", "q-0002.txt"):
    if os.path.exists(os.path.join(boite, n)):
        shutil.copy(os.path.join(boite, n), b2)
subprocess.run([LUGUS, os.path.join(racine, "druide", "parloir.vtx")], input=nem2 + "/\n" + b2 + "/\n--essai\n", capture_output=True, text=True, timeout=600)
ra, rb = (open(os.path.join(b2, n), encoding="utf-8").read() if os.path.exists(os.path.join(b2, n)) else "" for n in ("r-0001.txt", "r-0002.txt"))
dire("ta clé est posée" in ra and "ce que je comprends" in rb, "le Druide accepte le chat : la clé posée, l'aide", ra + rb)

# ---- 8. 0.960 : « traduis en norvégien » : sur une feuille à part ; les atomes sont ceux du programme en français ; elle ne se lance pas ; elle revient la même
SRC = "n est 0\nrépéter 3 fois :\n    n devient n + 1\nsi n == 3 : afficher \"oui\", n\n"
ecrire("tr.vtx", SRC)
t = jouer("tr.vtx", ["dire", "chat Traduis en norvégien", "dire", "menu 301", "dire", "chat remets-la en français", "dire"])


def atomes(x):
    return [(int(l.split()[1]), l.split()[2]) for l in x.split("\n") if l.startswith("case ") and not l.startswith("case 0 ")]


NO = "språk norsk\nn er 0\ngjenta 3 ganger :\n    n blir n + 1\nhvis n == 3 : vis \"oui\", n\n"
dire(len(t) == 4 and NO in t[1] and "tr.norsk.vtx" in t[1], "« traduis en norvégien » : le Druide le dit sur une feuille à part", t[1][:400] if len(t) > 1 else t)
dire(len(t) == 4 and atomes(t[0]) and [(l + 1, a) for l, a in atomes(t[0])] == atomes(t[1]), "la paillasse y voit les mêmes atomes, une ligne plus bas", (atomes(t[0]), atomes(t[1])) if len(t) > 1 else t)
dire(len(t) == 4 and "ne lit que le français" in t[2] and lire("tr.vtx") == SRC, "elle ne se lance pas ; l'original n'a pas changé", t[2][:400] if len(t) > 2 else t)
dire(len(t) == 4 and "tr.francais.vtx" in t[3] and SRC in t[3], "remise en français : la même", t[3][:400] if len(t) > 3 else t)
fin()
