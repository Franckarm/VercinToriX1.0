"""0.938 : les tableaux de tableaux, texte[], les champs tableaux, les constantes tableaux, « pour i, x dans t », les
textes cherchés et triés, Outil.nom / de / du_nom : les mêmes mots par vtx128.py et vtxc128, la même sortie par la machine
Python, la machine Rust et le code machine ; les refus, dits de même par les deux compilateurs ; une constante est de
l'ADN : une écriture détournée arrête la machine."""
import os
import subprocess
import sys
import tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
import vtx128  # noqa: E402
vtx128.COMPAT_64 = False
LUGUS = os.path.join(R, "vtx-rs", "target", "release", "lugus")
ok = True


def dire(nom, bon, detail=""):
    global ok
    ok &= bool(bon)
    print(("OK   " if bon else "ÉCHEC ") + nom + ("" if bon else " : " + str(detail)[:600]))


def lire(p):
    return open(os.path.join(R, "exemples128", p), encoding="utf-8").read()


TT = ("7.0 3.5 18.0 2.5 3\n4.0\ndeux! trois\nun.deux.2\na.b.2\n2 1 1\n5 2\n1.0 7.5 z 4 1\ninconnu\n5\n5.0\n")
CK = ("atelier 3 forge!\n-2.0 0.5\nnégatif en 0\nun 3\ndeux 8\n2 7 2.0 chaudron x\nforge-atelier-chaudron\n"
      "atelier-chaudron-forge\n1 2\ngomme inconnu pinceau\ninconnu ?\n")
P = "fonction principal() { %s }"
JUSTES = [
    ("les tableaux de tableaux", lire("tableaux_de_tableaux.vtx"), TT, True),
    ("les constantes tableaux", lire("constantes_tableaux.vtx"), CK, True),
    ("les tableaux de tableaux (dunon)", "dunon;\n" + lire("tableaux_de_tableaux.vtx"), TT, False),
    ("les textes triés et cherchés", P % 'soit t = mots("poire pomme abricot"); trier(t); afficher(joindre(t, " ")); afficher(contient(t, "pom" + "me"), indice(t, "zut") == 0 - 1); soit x = retirer(t); afficher(x + "!"); soit k = copie(t); afficher(k[0]);',
     "abricot poire pomme\n1 1\npomme!\nabricot\n", True),
    ("un tableau de textes calculés", "fonction f(n: texte) { soit t = [n + \"!\", \"b\"]; afficher(t[0]); afficher(contient([\"b\", n], \"zo\" + \"e\")); } " + P % 'f("zoe");',
     "zoe!\n1\n", True),
    ("pour i, x imbriqués", P % 'pour i, a dans [10, 20] { pour j, b dans [1, 2] { ecrire(i * 100 + j * 10 + a + b); ecrire(" "); } } afficher("");',
     "11 22 121 132 \n", True),
    ("le résultat attendu : retour, argument, affectation",
     "fonction f(): flottant[] { retour [1, 2]; } fonction g(t: flottant[]) { afficher(t[0]); } "
     + P % "afficher(f()[1]); g([3]); soit t = [0.5]; t = [4]; afficher(t[0]); soit z: flottant[] = tableau(2); afficher(z[1]);",
     "2.0\n3.0\n4.0\n0.0\n", True),
    ("un exemple rejoué lit une constante", "constante T = [5, 6];\nfonction f(i) { retour T[i]; }\nexemple f(1) == 6\n" + P % "afficher(f(0));",
     "5\n", True),
    ("les relatifs retirés et copiés", "fonction f(): relatif[][] { retour [[-4], [2]]; } "
     + P % "soit x = f()[0][0]; soit c = copie(f()[0]); afficher(x < 0, retirer(f()[0]) < 0, c[0] < 0);", "1 1 1\n", True),
]
T = "structure Pt { x }\nstructure G { n: flottant[][]; m; }\nenumeration Outil { a, b }\nenumeration Salle { c }\nconstante NOMS = [\"x\", \"y\"];\nconstante PTS = [Pt { x: 1 }];\n"
REFUS = [
    ('fonction f(t: flottant[][]) { afficher(longueur(t)); }\n' + P % 'f([["a"]]);', "l'argument 1 de f attend un flottant[][], pas un texte[][]"),
    ('fonction f(t: texte[]) { afficher(longueur(t)); }\n' + P % "f([1.5]);", "l'argument 1 de f attend un texte[], pas un flottant[]"),
    (P % "soit t: texte[][] = [[1.5]];", "« t » attend un texte[][], pas un flottant[][]"),
    (P % 'soit t = [[1.5]]; t[0] = ["a"];', "cette case attend un flottant[], pas un texte[]"),
    (P % 'soit t = [[1.5]]; ajouter(t, ["a"]);', "ajouter attend un flottant[], pas un texte[]"),
    (P % "soit t: Pt[][] = [[Pt { x: 1 }], [3]]; afficher(t[0][0].x);", "un tableau de Pt ne reçoit que des Pt, pas un entier"),
    (P % 'soit g = G { m: 1 }; g.n = ["a"];', "le champ « n » attend un flottant[][], pas un texte[]"),
    (P % 'afficher(somme(["a"]));', "« somme » ne s'applique pas à un tableau de textes"),
    (P % 'NOMS[0] = "z";', "« NOMS » est une constante : elle ne change pas (copie(NOMS) en donne une qui change)"),
    (P % 'NOMS = ["z"];', "« NOMS » est une constante"),
    (P % 'ajouter(NOMS, "z");', "« NOMS » est une constante"),
    (P % "PTS[0].x = 3;", "« PTS » est une constante"),
    ("constante K = [lire_ligne()];\n" + P % "", "« K » : une constante tableau ne contient que des valeurs écrites"),
    ("constante K: entier = 3;\n" + P % "", "« K » : seul le type d'une constante tableau s'écrit"),
    ("constante K: texte = [3];\n" + P % "", "« K » : le type d'une constante tableau est un tableau"),
    (P % "afficher(Outil.nom(Salle.c));", "Outil.nom(…) attend un Outil, pas une valeur de Salle"),
    (P % "afficher(Outil.de(Salle.c));", "Outil.de(…) attend un entier, pas une valeur de Salle"),
    (P % "soit s: Salle = Outil.de(1);", "« s » attend un Salle"),
    (P % "pour i, x dans 0..3 { }", "parcourt un tableau (le rang, la case)"),
]
with tempfile.TemporaryDirectory() as d:
    p, x = os.path.join(d, "p.vtx"), os.path.join(d, "p.x")

    def deux(src):
        open(p, "w", encoding="utf-8").write(src)
        try:
            a = vtx128.compiler(src, dossier=d)
            mots, dit = vtx128.assembler(a, True)[0], None
        except vtx128.VtxError as e:
            mots, dit = None, str(e)
        r = subprocess.run([LUGUS, "compiler", p, p + ".mots"], capture_output=True, text=True)
        ml = [int(v) for v in open(p + ".mots").read().split(";")[0].split(",") if v] if r.returncode == 0 else None
        return mots, dit, ml, (r.stdout + r.stderr).split("\n")[0].replace("erreur ", "", 1).strip()

    for nom, src, attendu, memes in JUSTES:
        mots, dit, ml, dit2 = deux(src)
        dire(nom + " : compilé par les deux", mots is not None and ml is not None, (dit, dit2))
        if memes:      # avec « dunon; », les flottants ont deux largeurs selon le compilateur (ancien, noté)
            dire(nom + " : les mêmes mots", mots == ml)
        r = subprocess.run([LUGUS, p], capture_output=True, text=True)
        dire(nom + " : la machine Rust", r.stdout == attendu, r.stdout + r.stderr)
        if sys.platform.startswith("linux"):
            subprocess.run([LUGUS, "forger", p, "--x64-linux", "--seul", "-o", x], capture_output=True)
            r = subprocess.run([x], capture_output=True, text=True, env=dict(os.environ, VTX_DRUIDE="non"))
            dire(nom + " : le code machine", r.stdout == attendu, r.stdout + r.stderr)
    for src, attendu in REFUS:
        mots, dit, ml, dit2 = deux(T + src)
        dire("refusé : " + attendu[:70], dit is not None and ml is None and attendu in dit and dit.strip() == dit2, (dit, dit2))
    # une écriture détournée (la constante passée à une fonction qui la change) : l'ADN arrête la machine
    src = T + "fonction casse(t) { t[0] = 3; }\n" + P % 'casse(NOMS); afficher("perdu");'
    deux(src)
    r = subprocess.run([LUGUS, p], capture_output=True, text=True)
    dire("une écriture détournée : la machine Rust s'arrête", "ADN" in r.stderr and "perdu" not in r.stdout, r.stdout + r.stderr)
    if sys.platform.startswith("linux"):
        subprocess.run([LUGUS, "forger", p, "--x64-linux", "--seul", "-o", x], capture_output=True)
        r = subprocess.run([x], capture_output=True, text=True, env=dict(os.environ, VTX_DRUIDE="non"))
        dire("une écriture détournée : le code machine s'arrête", r.returncode != 0 and "ADN" in r.stderr and "perdu" not in r.stdout, r.stdout + r.stderr)
    # la constante d'un module « comme »
    open(os.path.join(d, "m.vtx"), "w", encoding="utf-8").write('constante MOTS = ["un", "deux"];\nfonction mot(i): texte { retour MOTS[i]; }\n')
    mots, dit, ml, dit2 = deux('importer "m.vtx" comme m;\n' + P % "afficher(m.mot(1), m.MOTS[0]);")
    r = subprocess.run([LUGUS, p], capture_output=True, text=True)
    dire("la constante d'un module comme", mots is not None and mots == ml and r.stdout == "deux un\n", (dit, dit2, r.stdout))
print("les tableaux de la 0.938 : tout est conforme" if ok else "les tableaux de la 0.938 : ÉCHEC")
sys.exit(0 if ok else 1)
