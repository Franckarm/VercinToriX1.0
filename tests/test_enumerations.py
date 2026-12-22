"""0.935 : les énumérations et « selon » par valeur : vtx128.py et vtxc128 donnent les mêmes mots ; Lugus, le code
machine et la forge la même sortie (avec et sans « dunon; ») ; une énumération d'un module « comme » ; la valeur sue
inchangée ; les mêmes refus par les deux compilateurs (le cas oublié nommé)."""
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


EX = os.path.join(R, "exemples128", "enumerations.vtx")
# (0.940 : une valeur d'une énumération se montre par son nom)
ATTENDU = "pinceau Atelier fin\npipette Chaudron rien\nremplir Atelier le plus grand\ngomme Atelier moyen\ninconnu nulle part fin\ngomme et remplir : 2\ndernier outil posé : gomme"
MODULE = "enumeration Forme { rond, carre, etoile }\nfonction aire(f: Forme) { selon f { rond { retour 3; } carre { retour 4; } etoile { retour 5; } inconnu { retour 0; } } retour 0; }\n"
AVEC_MODULE = ('importer "formes.vtx" comme fo;\n'
               "fonction principal() { soit f: fo.Forme = fo.Forme.carre; afficher(fo.aire(f), fo.Forme.etoile); "
               "selon f { fo.Forme.rond { afficher(\"rond\"); } fo.Forme.carre { afficher(\"carre\"); } autre { } } }\n")
SUE = ('fonction principal() { soit c = ouvrir_lecture("/nexiste/pas/du/tout"); '
       'selon c { vrai { afficher("ouvert"); } inconnu { afficher("absent"); } autre { afficher("?"); } } }\n')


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
    open(os.path.join(d, "formes.vtx"), "w", encoding="utf-8").write(MODULE)
    mots_et_sortie(d, "module", AVEC_MODULE, "4 etoile\ncarre", x64=False)
    mots_et_sortie(d, "valeur_sue", SUE, "absent", x64=False)
    E = "enumeration Outil { pinceau, gomme, pipette }\nenumeration Salle { forge, atelier }\n"
    refus = [(E + "fonction principal() { soit o = 1; selon o { pinceau { } gomme { } inconnu { } } }",
              "ce « selon » sur Outil oublie pipette : ajoute leurs branches, ou « autre »"),
             (E + "fonction principal() { soit o = 1; selon o { pinceau { } gomme { } pipette { } } }",
              "ce « selon » sur Outil oublie inconnu : ajoute leurs branches, ou « autre »"),
             (E + "fonction principal() { soit o = 1; selon o { inconnu { } 1 { } } }",
              "« inconnu » dans un « selon » par valeur se dit sur une énumération"),
             ("enumeration A { x = 0 }\nfonction principal() { }",
              "0 est l'inconnu d'une énumération : aucune valeur de A ne vaut 0"),
             (E + "fonction principal() { soit o = 1; selon o { Outil.pinceau { } Salle.forge { } } }",
              "ce « selon » mêle deux énumérations (Outil et Salle)"),
             (E + "fonction principal() { soit o = 1; selon o { 1 { } vrai { } } }",
              "un « selon » ne mêle pas des valeurs logiques et des nombres"),
             (E + "fonction principal() { soit o = 1; selon o { pinceau { } gomme, Outil.gomme { } } }",
              "cette valeur a déjà sa branche"),
             (E + "fonction principal() { soit o = 1; selon o { x { } } }",
              "« x » n'est ni une constante ni une valeur d'énumération"),
             (E + "fonction principal() { soit o = Outil.ciseau; }", "« ciseau » n'est pas une valeur de Outil"),
             ("enumeration A { x, y = 1 }\nfonction principal() { }", "deux valeurs de A sont égales"),
             ("enumeration A { x, y }\nenumeration B { y, z }\nfonction principal() { soit o = 1; selon o { y { } autre { } } }",
              "« y » est une valeur de A et de B : écris A.y"),
             (E + "fonction principal() { soit o = 1; soit z = 2; selon o { z + 1 { } } }",
              "une branche de « selon » est une valeur écrite"),
             # 0.937 : le vrai type
             (E + "fonction principal() { soit x: Outil = 2; }",
              "« x » attend un Outil (Outil.… ou Outil.inconnu), pas un entier"),
             (E + "fonction principal() { soit x: Outil = Salle.forge; }",
              "« x » attend un Outil (Outil.… ou Outil.inconnu), pas une valeur de Salle"),
             (E + "fonction principal() { soit x = Outil.gomme; x = 1; }", "« x » attend un Outil"),
             (E + "structure G { outil: Outil; }\nfonction principal() { soit g = G { outil: 1 }; }",
              "le champ « outil » attend un Outil"),
             (E + "structure G { outil: Outil; }\nfonction principal() { soit g = G { }; g.outil = Salle.forge; }",
              "le champ « outil » attend un Outil (Outil.… ou Outil.inconnu), pas une valeur de Salle"),
             (E + "fonction principal() { f(3, 3); }\nfonction f(a, o: Outil) { afficher(o); }",
              "l'argument 2 de f attend un Outil"),
             (E + "fonction f(): Outil { retour 1; }\nfonction principal() { afficher(f()); }",
              "le résultat de f attend un Outil"),
             (E + "fonction principal() { soit o = Outil.gomme; selon o { inconnu { } } }",
              "ce « selon » sur Outil oublie pinceau, gomme, pipette"),
             (E + "fonction principal() { soit o = Outil.gomme; selon o { Salle.forge { } autre { } } }",
              "ce « selon » porte sur un Outil : Salle.… n'en est pas une valeur"),
             (E + "fonction principal() { soit o = Outil.gomme; selon o { 1 { } autre { } } }",
              "ses branches sont les valeurs de l'énumération Outil"),
             (E + "structure G { outil: Outil; }\nstructure H { outil; }\nfonction principal() { }",
              "le champ « outil » est d'un autre type dans H et de type Outil dans G : donne-leur deux noms")]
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
print("Les énumérations : tout est conforme" if ok else "Les énumérations : des écarts")
sys.exit(0 if ok else 1)
