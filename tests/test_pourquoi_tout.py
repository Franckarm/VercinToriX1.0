#!/usr/bin/env python3
"""0.942 : « vtx pourquoi » pour tout le code (vtxc/pourquoi.vtx) : la machine des mots porte une ombre, et chaque valeur montrée
(ou la variable demandée) est remontée de ligne en ligne : les variables, les paramètres, les champs, les cases, les tours de
boucle, la condition qui l'a laissée passer."""
import os
import subprocess
import sys
import tempfile
ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path.insert(0, ici)
from outil import outil  # noqa: E402
V = outil()
echecs = []
D = tempfile.mkdtemp(prefix="pourquoi-tout-")


def verifier(nom, bon, detail=""):
    print(("OK   " if bon else "ÉCHEC ") + nom)
    if not bon:
        echecs.append(nom)
        print("      " + str(detail)[:1500])


def pourquoi(source, *args, fichier="p.vtx"):
    f = os.path.join(D, fichier)
    open(f, "w", encoding="utf-8").write(source)
    r = subprocess.run([V, "pourquoi", f] + list(args), capture_output=True, text=True, encoding="utf-8", timeout=120,
                       env=dict(os.environ, VTX_DRUIDE="non"))
    return r.returncode, r.stdout + r.stderr


def a(t, *lignes):
    """les lignes se suivent dans l'ordre dans le texte t (sans compter les blancs du début)"""
    l = [x.strip() for x in t.splitlines()]
    k = 0
    for x in lignes:
        while k < len(l) and l[k] != x:
            k += 1
        if k == len(l):
            return False
        k += 1
    return True


r = subprocess.run([V, "pourquoi", os.path.join(racine, "exemples128", "remise.vtx")], capture_output=True, text=True,
                   encoding="utf-8", env=dict(os.environ, VTX_DRUIDE="non"))
ATTENDU = '''texte : à payer : 95

ligne 20 : afficher("à payer :", du)   montre « à payer : 95 »
    du = 95   ← ligne 19 : soit du = remise(total, 100)
        95   ← ligne 6 : retour montant - montant / 10   (car ligne 5 : si montant > seuil, seuil = 100, montant = 105)
            montant = 105   ← ligne 19 : soit du = remise(total, 100)
                total = 105   ← ligne 17 : total = total + a.prix * a.nombre
                    total = 80   ← ligne 17 : total = total + a.prix * a.nombre
                        total = 0   ← ligne 15 : soit total = 0
                        a.prix = 40   ← ligne 13 : ajouter(panier, Article { nom: "bouclier", prix: 40, nombre: 2 })
                        a.nombre = 2   ← ligne 13 : ajouter(panier, Article { nom: "bouclier", prix: 40, nombre: 2 })
                    a.prix = 25   ← ligne 14 : ajouter(panier, Article { nom: "torque", prix: 25, nombre: 1 })
                    a.nombre = 1   ← ligne 14 : ajouter(panier, Article { nom: "torque", prix: 25, nombre: 1 })
'''
verifier("exemples128/remise.vtx : l'arbre entier", r.stdout.replace("\r", "") == ATTENDU, r.stdout + r.stderr)

SRC = """fonction cout(prix, n) {
    soit t = prix * n;
    si t > 10 {
        t = t - 1;                 // la remise
    }
    retour t;
}
fonction principal() {
    soit s = 0;
    pour i dans 0..3 {
        s = s + cout(4, i + 1);
    }
    afficher("somme ", s);
    soit nom: texte = "bon" + "jour";
    ecrire(nom + " " + s + "\\n");
}
"""
c, t = pourquoi(SRC)
verifier("les tours d'une boucle, les paramètres, la condition", c == 0 and a(
    t, 's = 23   ← ligne 11 : s = s + cout(4, i + 1)   (tour i = 2)', 's = 0   ← ligne 9 : soit s = 0',
    't = 11   ← ligne 4 : t = t - 1   (car ligne 3 : si t > 10, t = 12)', 't = 12   ← ligne 2 : soit t = prix * n',
    'n = 3   ← ligne 11 : s = s + cout(4, i + 1)   (tour i = 2)'), t)
verifier("un texte, et ce qui est déjà dit ne l'est qu'une fois", a(
    t, 'nom = "bonjour"   ← ligne 14 : soit nom: texte = "bon" + "jour"', 's = 23   [vu plus haut]'), t)
c, t = pourquoi(SRC, "t")
verifier("une variable demandée : sa dernière valeur", c == 0 and t.splitlines()[2].startswith("t = 11   ← ligne 4"), t)
c, t = pourquoi(SRC, "cout.n")
verifier("fonction.variable : un paramètre", c == 0 and t.splitlines()[2].startswith("n = 3   ← ligne 11"), t)
c, t = pourquoi(SRC, "cervoise")
verifier("un nom inconnu : dit", c == 1 and "aucune variable « cervoise »" in t, t)

BOITES = """enumeration Outil { pinceau, gomme }
structure Boite { nom: texte, prix, outil: Outil }
fonction plus_chere(bs: Boite[]): Boite {
    soit m = bs[0];
    pour b dans bs {
        si b.prix > m.prix {
            m = b;
        }
    }
    retour m;
}
fonction principal() {
    soit bs: Boite[] = [];
    ajouter(bs, Boite { nom: "a", prix: 3, outil: Outil.gomme });
    ajouter(bs, Boite { nom: "b", prix: 8, outil: Outil.pinceau });
    soit m = plus_chere(bs);
    m.prix = m.prix + 1;
    afficher(m.nom, m.prix, m.outil);
    soit t = [5, 2, 9];
    trier(t);
    soit i = 1;
    afficher(t[i] * 10);
    soit r: flottant = 3.0;
    r = r / 2.0;
    afficher(r);
    soit n = 0;
    tantque n < 1000 {
        n = n + 7;
    }
    afficher(n);
    soit g = n < 5 || i == 1;
    si g { afficher("oui"); }
    soit z: Boite = nul;
FIN
}
"""
c, t = pourquoi(BOITES.replace("FIN", ""))
verifier("les champs d'une structure, laquelle, et pourquoi elle", c == 0 and a(
    t, 'm.nom = "b"   ← ligne 15 : ajouter(bs, Boite { nom: "b", prix: 8, outil: Outil.pinceau })',
    'm = Boite { nom: "b", prix: 9, outil: pinceau }   ← ligne 7 : m = b   (car ligne 6 : si b.prix > m.prix, m.prix = 3, b.prix = 8)',
    'm.prix = 9   ← ligne 17 : m.prix = m.prix + 1'), t)
verifier("une case d'un tableau trié : d'où elle vient, et son indice", a(
    t, 'ligne 22 : afficher(t[i] * 10)   montre « 50 »', '5   ← ligne 19 : soit t = [5, 2, 9]', 'i = 1   ← ligne 21 : soit i = 1'), t)
verifier("un flottant", a(t, 'r = 1.5   ← ligne 24 : r = r / 2.0', 'r = 3   ← ligne 23 : soit r: flottant = 3.0'), t)
verifier("une longue boucle se résume, jusqu'à son début", a(
    t, 'n = 1001   ← ligne 28 : n = n + 7   (car ligne 27 : tantque n < 1000, n = 994)', '… la même ligne, encore 139 fois …',
    'n = 7   ← ligne 28 : n = n + 7   (car ligne 27 : tantque n < 1000, n = 0)', 'n = 0   ← ligne 26 : soit n = 0'), t)
verifier("une ligne qui porte sa condition", 'si g { afficher("oui"); }   (g = 1)   montre « oui »' in t, t)
c, t = pourquoi(BOITES.replace("FIN", "    si n > 3 {\n        afficher(z.prix);\n    }"))
verifier("un programme qui s'arrête : où, et la valeur en cause", a(
    t, "erreur : une référence nulle : nul n'a ni champ, ni case, ni longueur",
    "ligne 35 : afficher(z.prix)   (car ligne 34 : si n > 3, n = 1001)   s'arrête là", "z = nul   ← ligne 33 : soit z: Boite = nul"), t)

c, t = pourquoi("""fonction principal() {
    soit a = 5;
    soit b = 7;
    soit t: entier[] = [];
    pour i dans 0..4 { ajouter(t, i * a); }
    soit carres = transformer(t, fonction(x) { retour x * x; });
    afficher(carres[2]);
    soit d = dico();
    ranger(d, "prix", b * 2);
    afficher(trouver(d, "prix"));
    soit plus = a < b;
    afficher(plus);
}
""")
verifier("une fonction donnée à une autre : la case, le tour", c == 0 and a(
    t, '100   ← ligne 6 : soit carres = transformer(t, fonction(x) { retour x * x; })',
    'x = 10   ← ligne 5 : pour i dans 0..4 { ajouter(t, i * a); }   (tour i = 2)', 'a = 5   ← ligne 2 : soit a = 5'), t)
verifier("un dictionnaire", a(t, '14   ← ligne 9 : ranger(d, "prix", b * 2)', 'b = 7   ← ligne 3 : soit b = 7'), t)
verifier("une comparaison rangée : ce qu'elle a comparé", a(t, 'plus = 1   ← ligne 11 : soit plus = a < b'), t)

open(os.path.join(D, "outils.vtx"), "w", encoding="utf-8").write("fonction double(x) {\n    retour x * 2;\n}\n")
c, t = pourquoi('importer "outils.vtx" comme o;\nfonction principal() {\n    soit v = lire_nombre_();\n    afficher(o.double(v));\n}\n'
                'fonction lire_nombre_() { retour entrée(); }\n', "21")
verifier("un module : son fichier et sa ligne ; une entrée du programme", c == 0 and "42   ← outils.vtx, ligne 2 : retour x * 2" in t
         and "21   ← ligne 6" in t, t)
c, t = pourquoi("fonction principal() { soit x = 1; }\n")
verifier("un programme qui ne montre rien : dit", c == 1 and "ne montre rien" in t, t)
print("pourquoi, tout le code : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
sys.exit(1 if echecs else 0)
