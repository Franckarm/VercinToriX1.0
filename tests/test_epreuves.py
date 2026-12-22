#!/usr/bin/env python3
"""0.940 : ce qu'un ADN garde de ses lancements (vtxc/epreuves.vtx).
1. apprendre : les souvenirs des atomes lourds, d'un lancement à l'autre, en code machine ; l'ADN les porte (une copie les a) ; la
   machine Rust lit le même épigénome ; abîmé ou d'un autre programme, il est oublié ; oublier ;
2. éprouver : ce qu'il rend, noté avec ses arguments, rejoué, comparé ligne à ligne ; ce qui change d'une fois à l'autre n'est pas noté ;
3. un ADN rangé de nouveau hérite des épreuves de celui d'avant ; --refaire, --oublier."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
T = tempfile.mkdtemp(prefix="epreuves-")
ENV = dict(os.environ, VTX_DRUIDE="non", VTX_UTILISATEUR=os.path.join(T, "u"))
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, env=ENV):
    r = subprocess.run(a, capture_output=True, cwd=T, env=env, timeout=600)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def ecrire(nom, t):
    open(os.path.join(T, nom), "w", encoding="utf-8", newline="").write(t)


def lire(nom):
    return open(os.path.join(T, nom), encoding="utf-8", newline="").read()


# ---------------------------------------------------------------------------------------------------- 1. les souvenirs
ecrire("souv.vtx", """fonction lourd(n) {
    soit s = 0;
    pour i dans 0..n { s = s + (i * i) % 7; }
    retour s;
}
reaction scene(n) -> r {
    = lourd(n) -> a
    = a + 1 -> r
}
fonction principal() {
    soit t = horloge_us();
    soit x = scene(9000000);
    soit y = scene(9000001);
    soit d = horloge_us() - t;
    afficher(x, y);
    si d < 4000 { afficher("(souvenus)"); } sinon { afficher("(calculés)"); }
}
""")
jouer(V, "ranger", "souv.vtx")
c, t = jouer(V, "souv.adn")
c2, t2 = jouer(V, "souv.adn")
dire(c == c2 == 0 and t == t2 and t.endswith("(calculés)\n"), "sans rien apprendre : calculé à chaque lancement", t + t2)
c, t = jouer(V, "apprendre", "souv.adn")
dire(c == 0 and "l'épigénome : 6 mots de souvenirs rangés dans souv.adn" in t, "apprendre : les souvenirs dans l'ADN", t)
c, t3 = jouer(V, "souv.adn")
dire(t3 == t2.replace("(calculés)", "(souvenus)"), "au lancement suivant, rien n'est recalculé, le résultat est le même", t3)
shutil.rmtree(os.path.join(T, "u"))
os.rename(os.path.join(T, "souv.adn"), os.path.join(T, "ailleurs.adn"))
c, t4 = jouer(V, "ailleurs.adn")
dire(t4 == t3, "l'ADN les porte : sous un autre nom, sans l'atelier d'avant", t4)
c, t5 = jouer(L, "ailleurs.adn")
dire("l'épigénome : 6 mots de souvenirs repris" in t5, "la machine Rust lit le même épigénome", t5)
c, t = jouer(V, "transcrire", "ailleurs.adn")
dire(c == 0 and t.count(" : vrai") == 3, "l'ADN reste vrai : ses mots, son texte, sa carte", t)
adn = lire("ailleurs.adn")
m = re.search(r"GU epigenome 7\ncle\|(\d+)\|(\d+)\n(.*?)AG\n", adn, re.S)
souv = m.group(3).split("\n")
ecrire("faux.adn", adn.replace(souv[2], souv[2][:-1] + str((int(souv[2][-1]) + 1) % 10)))
c, t = jouer(V, "faux.adn")
dire("l'épigénome est abîmé : oublié" in t and t.endswith("(calculés)\n"), "un souvenir abîmé : tout l'épigénome est oublié, jamais lu de travers", t)
ecrire("autre.adn", adn.replace("cle|" + m.group(1), "cle|" + str(int(m.group(1)) ^ 1)))
c, t = jouer(V, "autre.adn")
dire("celui d'un autre programme : oublié" in t and t.endswith("(calculés)\n"), "l'épigénome d'un autre programme : oublié", t)
c, t = jouer(V, "oublier", "ailleurs.adn")
c2, t2 = jouer(V, "ailleurs.adn")
dire(c == 0 and t == "l'épigénome est oublié\n" and t2.endswith("(calculés)\n") and "epigenome" not in lire("ailleurs.adn"), "oublier : il recalcule", t + t2)

# les souvenirs et les copies d'un tableau « cumulant » ont chacun leur cube (avant la 0.940, le même : un compte devenait un
# souvenir, un résultat faux sans rien dire)
ecrire("heurt.vtx", """tableau h[64] @1[0];
fonction lourd(n) {
    soit s = 0;
    pour k dans 0..200 { s = s + (n + k) * (n + k); }
    retour s;
}
reaction scene(n) -> r {
    = lourd(n) -> a
    = a + 1 -> r
}
fonction compter(n) {
    pour i dans 0..n en segments cumulant h { h[i % 64] = h[i % 64] + 1; }
}
fonction principal() {
    soit justes = 0;
    pour tour dans 0..3 {
        pour n dans 0..9 { si scene(n) == lourd(n) + 1 { justes = justes + 1; } }
        compter(768 * (tour + 1));
    }
    afficher(justes, scene(1), h[5]);
}
""")
c, t = jouer(V, "heurt.vtx")
dire(c == 0 and t == "27 2686701 72\n", "les souvenirs et les copies d'un tableau cumulé : chacun son cube", t)

# ---------------------------------------------------------------------------------------------------- 2. les épreuves
ROUE = """fonction principal() {
    soit d = 66;
    si nombre_arguments() > 0 { d = nombre(argument(0)); }
    afficher("une roue de", d, "cm");
    pour i dans 0..nombre_arguments() { ecrire_texte(1, "[" + argument(i) + "] "); }
    afficher(d * 3);
    si d == 13 { quitter(4); }
}
"""
ecrire("roue.vtx", ROUE)
jouer(V, "ranger", "roue.vtx")
c, t = jouer(V, "eprouver", "roue.adn")
dire(c == 0 and "une roue de 66 cm\n198\n" in t and "l'épreuve 1 est notée dans roue.adn" in t, "la première, sans argument : montrée, notée", t)
args = ["70", "deux mots", "$HOME `ls` l'eau", ""]
c, t = jouer(V, "eprouver", "roue.adn", *args)
dire(c == 0 and "[70] [deux mots] [$HOME `ls` l'eau] [] 210\n" in t and "l'épreuve 2 est notée" in t, "des arguments avec des espaces, des « $ », un vide", t)
c, t = jouer(V, "eprouver", "roue.adn", "13")
dire(c == 0 and "le code de sortie 4" in t, "un code de sortie : noté", t)
c, t = jouer(V, "eprouver", "roue.adn", *args)
dire(c == 0 and t.startswith("l'épreuve 2, ") and " : vrai, " in t, "la même : rejouée seule", t)
c, t = jouer(V, "eprouver", "roue.adn")
dire(c == 0 and t.count(" : vrai, ") == 3 and t.endswith("les épreuves de roue.adn : 3 tenue(s) sur 3\n"), "sans argument : toutes rejouées", t)
c, t = jouer(V, "relire", "roue.adn", "copie.adn")
dire(c == 0 and lire("copie.adn") == lire("roue.adn"), "l'ADN reste sain, la copie garde ses épreuves", t)
ecrire("heure.vtx", "fonction principal() { afficher(horloge_us() + bruit() % 1000003); }\n")
jouer(V, "ranger", "heure.vtx")
c, t = jouer(V, "eprouver", "heure.adn")
dire(c == 1 and "change d'un lancement à l'autre" in t and "epreuves" not in lire("heure.adn"), "ce qui change d'une fois à l'autre n'est pas noté", t)

# ---------------------------------------------------------------------------------------------------- 3. l'hérédité
ecrire("roue.vtx", ROUE.replace("d * 3", "d * 3 + (d == 70)"))
c, t = jouer(V, "ranger", "roue.vtx")
dire(c == 0 and "3 épreuve(s) héritée(s) de l'ADN d'avant" in t, "le programme change : son ADN hérite des épreuves", t)
c, t = jouer(V, "eprouver", "roue.adn")
dire(c == 1 and t.count(" : vrai, ") == 2 and "ligne 2, attendu : « [70] [deux mots] [$HOME `ls` l'eau] [] 210 »" in t
     and "ligne 2, obtenu  : « [70] [deux mots] [$HOME `ls` l'eau] [] 211 »" in t and "2 tenue(s) sur 3" in t, "ce qui a changé est montré, code 1", t)
c, t = jouer(V, "eprouver", "roue.adn", "--refaire")
c2, t2 = jouer(V, "eprouver", "roue.adn")
dire(c == c2 == 0 and "3 notée(s) de nouveau, dont 1 changée(s)" in t and "3 tenue(s) sur 3" in t2, "--refaire : le nouveau résultat devient l'attendu", t + t2)
ecrire("roue.vtx", ROUE.replace("quitter(4)", "quitter(5)").replace('afficher("une roue de", d, "cm");', 'afficher("une roue de", d, "cm"); si d == 66 { afficher("de plus"); }'))
jouer(V, "ranger", "roue.vtx")
c, t = jouer(V, "eprouver", "roue.adn")
dire(c == 1 and "le code de sortie : attendu 4, obtenu 5" in t and "obtenu  : « de plus »" in t, "un code de sortie, une ligne de plus : dits", t)
c, t = jouer(V, "eprouver", "roue.adn", "--oublier")
dire(c == 0 and "epreuves" not in lire("roue.adn"), "--oublier", t)
c, t = jouer(V, "eprouver", "roue.vtx")
dire(c == 1 and "n'est pas un ADN" in t, "un texte n'est pas un ADN : dit", t)

shutil.rmtree(T, ignore_errors=True)
print("les épreuves et les souvenirs : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
