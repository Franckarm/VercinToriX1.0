#!/usr/bin/env python3
"""0.939 : un programme est aussi un module, et un ADN porte ses modules.
1. un fichier qui a son « principal » s'importe : le principal du programme l'emporte, celui du fichier est laissé de côté ;
   un programme sans le sien prend celui du fichier ; le « dunon; » d'un module n'impose plus sa largeur au programme ;
2. le texte assemblé (« __segment N NOM ») : compilé seul, sans aucun fichier, il redonne les mêmes mots et les mêmes messages ;
3. l'ADN d'un programme à modules : le même octet pour octet par le lecteur écrit en vtx et par chimie/adn.py ; ses modules
   retouchés ou effacés du disque, son texte reste vrai ; son texte assemblé retouché, il est faux.
Les deux compilateurs (vtxc128 et vtx128.py) disent la même chose."""
import os
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, os.path.join(racine, "chimie")]
import vtx128  # noqa: E402

L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
ENV = dict(os.environ, PYTHONUTF8="1")
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, **k):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, **k)
    return r.returncode, r.stdout, r.stderr


F = {
    "mod/outil.vtx": """// un programme qui est aussi un module
constante TAILLE = 7;
fonction carre(x) { retour x * x; }
fonction deux(x) {
    si x > 3 {
        retour carre(x) + TAILLE;
    }
    retour 2 * x;
}
fonction principal() {
    afficher("outil seul : ", carre(5), " ", deux(2));
}
fonction apres(x) { retour x + 100; }
""",
    "mod/rea.vtx": """fonction f(x) { retour x + 1; }
fonction principal() {
    si f(1) == 2 { afficher("{ ici }"); }
    pour i dans 0..3 { afficher(i); }
}
constante FIN = 12;
fonction g() { retour FIN; }""",
    "mod/dun.vtx": "dunon;\nfonction large(x) { retour x << 63; }\nfonction principal() { afficher(\"dun seul : \", large(1)); }\n",
    "mod/faute.vtx": "// un module avec une faute\nfonction g(x) {\n    retour x + inconnue;\n}\n",
    "mod/borne.vtx": "fonction prendre(t, i: entier): entier {\n    retour t[i];\n}\n",
    "avec.vtx": "importer \"mod/outil.vtx\";\nfonction principal() {\n    afficher(\"avec : \", carre(6), \" \", deux(9), \" \", apres(1));\n}\n",
    "comme.vtx": "importer \"mod/outil.vtx\" comme o;\nfonction principal() {\n    afficher(\"comme : \", o.carre(6), \" \", o.deux(9), \" \", o.TAILLE);\n}\n",
    "sans.vtx": "importer \"mod/outil.vtx\";\nfonction inutile(x) { retour x; }\n",
    "deux.vtx": "importer \"mod/outil.vtx\";\nimporter \"mod/rea.vtx\";\nimporter \"mod/outil.vtx\";\nfonction principal() { afficher(\"deux : \", f(3), \" \", g(), \" \", apres(1)); }\n",
    "alias.vtx": "importer \"mod/rea.vtx\" comme r;\nimporter \"mod/rea.vtx\" comme r;\nimporter \"mod/outil.vtx\" comme o;\nfonction principal() { afficher(r.f(3), \" \", o.deux(4)); }\nimporter \"mod/borne.vtx\" comme b;",
    "deux_sans.vtx": "importer \"mod/outil.vtx\";\nimporter \"mod/rea.vtx\";\nfonction h() { retour 1; }\n",
    "d1.vtx": "importer \"mod/dun.vtx\";\nfonction principal() { afficher(large(1)); }\n",
    "d2.vtx": "dunon;\nimporter \"mod/dun.vtx\";\nfonction principal() { afficher(\"d2 : \", large(1), \" \", large(2)); }\n",
    "d3.vtx": "importer \"mod/dun.vtx\";\nfonction autre(x) { retour x; }\n",
    "d4.vtx": "dunon;\nimporter \"mod/outil.vtx\";\nfonction principal() { afficher(\"d4 : \", carre(4294967296)); }\n",
    "err.vtx": "importer \"mod/faute.vtx\";\nfonction principal() { afficher(g(2)); }\n",
    "err2.vtx": "importer \"mod/outil.vtx\" comme o;\nfonction principal() {\n    soit t = [1, 2, 3];\n    afficher(o.carre(2));\n    afficher(t[x]);\n}\n",
    "borne.vtx": "importer \"mod/borne.vtx\";\nfonction principal() { soit t = [1, 2]; afficher(prendre(t, 9)); }\n",
}
SORTIES = {"avec": "avec :  36   88   101", "comme": "comme :  36   88   7", "sans": "outil seul :  25   4", "deux": "deux :  4   12   101",
           "alias": "4   23", "d2": "d2 :  -9223372036854775808   0", "d4": "d4 :  0"}
REFUS = {"deux_sans": ("mod/rea.vtx, ligne 2", "principal"), "d1": ("mod/dun.vtx, ligne 1", "ce module compte en 64 bits"),
         "d3": ("mod/dun.vtx, ligne 1", "ce module compte en 64 bits"), "err": ("mod/faute.vtx, ligne 3", "inconnue"),
         "err2": ("ligne 5", "x")}


def mots_python(src, dossier):
    vtx128.COMPAT_64 = False
    vtx128.REACTIONS.clear()
    try:
        return vtx128.assembler(vtx128.compiler(src, dossier=dossier))
    except vtx128.VtxError as e:
        return "erreur " + str(e)


def mots_vtx(chemin, d):
    f = os.path.join(d, "code.mots")
    if os.path.exists(f):
        os.remove(f)
    c, s, e = jouer(L, "compiler", chemin, f)
    if not os.path.exists(f):
        return "erreur " + e
    return [int(x) for x in open(f).read().split(";")[0].split(",") if x.strip()]


with tempfile.TemporaryDirectory() as d:
    for nom, t in F.items():
        os.makedirs(os.path.dirname(os.path.join(d, nom)), exist_ok=True)
        open(os.path.join(d, nom), "w", encoding="utf-8", newline="\n").write(t)
    seul = os.path.join(d, "ailleurs")
    os.makedirs(seul)
    # 1. le principal du programme, le dunon d'un module
    fautes, sorties = [], []
    for n in SORTIES:
        p = os.path.join(d, n + ".vtx")
        a, b = mots_python(F[n + ".vtx"], d), mots_vtx(p, d)
        if a != b or isinstance(a, str):
            fautes.append((n, str(a)[:200], str(b)[:200]))
        c, s, e = jouer(L, p)
        if s.strip() != SORTIES[n]:
            sorties.append((n, s, e))
    dire(not fautes, f"un programme s'importe comme un module : {len(SORTIES)} programmes, les mêmes mots par les deux compilateurs", fautes)
    dire(not sorties, "le principal du programme l'emporte ; sans le sien, celui du fichier sert ; « dunon; » : la largeur du programme",
         sorties)
    fautes = []
    for n, (lieu, quoi) in REFUS.items():
        a, b = mots_python(F[n + ".vtx"], d), mots_vtx(os.path.join(d, n + ".vtx"), d)
        if not (isinstance(a, str) and isinstance(b, str) and lieu in a and lieu in b and quoi in a and quoi in b):
            fautes.append((n, str(a)[:300], str(b)[:300]))
    dire(not fautes, "deux principaux importés sans celui du programme, un module en 64 bits dans un programme en 128, une faute dans "
         "un module : refusés, au bon endroit, par les deux", fautes)
    # 2. le texte assemblé, compilé dans un dossier vide
    fautes = []
    for n in [x[:-4] for x in F if "/" not in x]:
        src = F[n + ".vtx"]
        ass = "\n".join(vtx128.texte_assemble(src, d))
        f = os.path.join(seul, n + ".vtx")
        open(f, "w", encoding="utf-8", newline="\n").write(ass)
        a, a2 = mots_python(src, d), mots_python(ass, seul)
        b, b2 = mots_vtx(os.path.join(d, n + ".vtx"), d), mots_vtx(f, d)
        if a != a2 or b != b2:
            fautes.append((n, str(a)[:150], str(a2)[:150], str(b)[:150], str(b2)[:150]))
    dire(not fautes, "le texte assemblé : seul, sans aucun fichier, les mêmes mots et les mêmes messages (les deux compilateurs)", fautes)
    c, s, e = jouer(L, os.path.join(seul, "borne.vtx"))
    dire(c != 0 and "ligne 2 du module 1" in s + e, "une borne franchie dans un module : la ligne du module, aussi depuis le texte assemblé", s + e)
    # 3. l'ADN porte ses modules
    fautes = []
    for n in SORTIES:
        p = os.path.join(d, n + ".vtx")
        a, b = os.path.join(d, n + "_v.adn"), os.path.join(d, n + "_p.adn")
        jouer(L, "ranger", p, a)
        jouer(sys.executable, os.path.join(racine, "chimie", "adn.py"), "ranger", p, b)
        x, y = (open(q, "rb").read() if os.path.exists(q) else b"" for q in (a, b))
        if not x or x != y or b"\nGU assemble " not in x or b"\nassemble|" not in x:
            fautes.append((n, len(x), len(y)))
    dire(not fautes, "l'ADN d'un programme à modules garde leurs textes et les scelle : le même par vtx et par Python, octet pour octet", fautes)
    p_seul = os.path.join(d, "outil_seul.adn")
    jouer(L, "ranger", os.path.join(d, "mod", "outil.vtx"), p_seul)
    dire(b"GU assemble" not in open(p_seul, "rb").read(), "un programme qui n'importe rien n'en porte pas")
    a = os.path.join(d, "avec_v.adn")
    ailleurs = os.path.join(seul, "avec.adn")
    shutil.copy(a, ailleurs)
    open(os.path.join(d, "mod", "outil.vtx"), "w", encoding="utf-8", newline="\n").write(F["mod/outil.vtx"].replace("x * x", "x * x * x"))
    r1 = jouer(L, "transcrire", a, os.path.join(d, "t.mots"))
    r2 = jouer(L, "transcrire", ailleurs, os.path.join(d, "t2.mots"))
    r3 = jouer(sys.executable, os.path.join(racine, "chimie", "adn.py"), "transcrire", a, os.path.join(d, "t3.mots"))
    dire(all("le texte : vrai, le texte gardé redonne les mots" in r[1] + r[2] for r in (r1, r2, r3)),
         "un module retouché sur le disque, ou absent : le texte de l'ADN reste vrai", [r[1] + r[2] for r in (r1, r2, r3)])
    t = open(a, encoding="utf-8").read()
    debut = t.index("\nGU assemble ")
    faux = os.path.join(d, "faux.adn")
    open(faux, "w", encoding="utf-8", newline="\n").write(t[:debut] + t[debut:].replace("retour x * x;", "retour x * 2;", 1))
    r1 = jouer(L, "transcrire", faux, os.path.join(d, "t.mots"))
    r3 = jouer(sys.executable, os.path.join(racine, "chimie", "adn.py"), "transcrire", faux, os.path.join(d, "t3.mots"))
    dire(all("le texte : faux, il a été retouché depuis le rangement" in r[1] + r[2] for r in (r1, r3)),
         "le texte d'un module retouché dans l'ADN : faux (son sceau)", [r[1] + r[2] for r in (r1, r3)])

print("un programme est aussi un module : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
