#!/usr/bin/env python3
"""0.939 : l'outil vtx (vtxc/vtx.vtx), un seul exécutable écrit en vtx, fait ce que la machine Rust faisait seule :
1. il juge ce qu'un programme dit de lui-même (ses exemples, ses promesses) avant de forger, de ranger ou de lancer ;
2. l'ADN : ranger, arnc, retrotranscrire, transcrire, relire, hex, cube, carte, morceaux, cataloguer, empreinte : les mêmes
   fichiers que la machine Rust, octet pour octet, et les mêmes phrases ;
3. un .adn, un .arn, un .hex, un .cub se lancent : vérifiés, réparés, forgés de leur texte (et de leurs modules, qu'ils
   portent), gardés dans l'atelier ; sans texte, ou retouchés, leurs mots sont joués par la machine écrite en vtx."""
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici, racine, os.path.join(racine, "chimie")]
import adn  # noqa: E402
from outil import outil  # noqa: E402

V = outil()
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
T = tempfile.mkdtemp(prefix="outil-vtx-")
A, B, U = (os.path.join(T, x) for x in ("a", "b", "u"))
ENV = dict(os.environ, VTX_DRUIDE="non", VTX_UTILISATEUR=U, PYTHONUTF8="1")
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:1200]), flush=True)
    echecs += not ok


def jouer(o, d, *a):
    r = subprocess.run([o, *a], capture_output=True, cwd=d, env=ENV, timeout=600)
    t = (r.stdout + r.stderr).decode("utf-8", "replace").replace(A + os.sep, "").replace(B + os.sep, "")
    return r.returncode, t


def ecrire(d, nom, t):
    os.makedirs(os.path.dirname(os.path.join(d, nom)), exist_ok=True)
    open(os.path.join(d, nom), "w", encoding="utf-8", newline="").write(t)


def lire(d, nom):
    return open(os.path.join(d, nom), encoding="utf-8", newline="").read()


PROGS = {
    # (des données de 128 bits : tout entières dans une moitié de mot)
    "donnees": "constante GRANDS = [3323120696260023141905147364754063360, 11806096351159249797760, 7];\n"
               "fonction principal() {\n    pour i, x dans GRANDS { afficher(i, \" \", x); }\n    sortie(GRANDS[1]);\n}\n",
    "chute": open(os.path.join(racine, "exemples128", "chute.vtx"), encoding="utf-8").read(),
    "iso": "// machine : lugus\r\n// un isotope lourd, des accents (« é », « œ »), des fins de ligne de Windows\r\n"
           "reaction freinage(v: flottant, d: flottant) -> a: flottant {\r\n    = v * v / (2.0 * d)   -> a lourd\r\n}\r\n"
           "fonction principal() {\r\n    afficher(freinage(30.0, 45.0));\r\n    sortie(7);\r\n}\r\n",
    "avec": 'importer "mod/outil.vtx" comme o;\nfonction double(x) touche rien { retour 2 * x; }\nexemple double(4) == 8\n'
            'fonction principal() {\n    afficher("avec : ", o.carre(6), " ", double(o.deux(9)));\n    sortie(entrée() + 1);\n'
            '    sortie(7);\n}\n',
}
MODULE = ("constante TAILLE = 7;\nfonction carre(x) { retour x * x; }\nfonction deux(x) {\n    si x > 3 {\n"
          "        retour carre(x) + TAILLE;\n    }\n    retour 2 * x;\n}\n")
for d in (A, B):
    for n, t in PROGS.items():
        ecrire(d, n + ".vtx", t)
    ecrire(d, "mod/outil.vtx", MODULE)

# ---------------------------------------------------------------------------------------------------- 1. juger
JUGES = {
    "un exemple faux": ('fonction f(x) { retour x + x; }\nexemple f(2) == 5\nfonction principal() { afficher(f(1)); }\n',
                        "erreur ligne 2 : l'exemple « f(2) == 5 » est faux : le côté gauche vaut 4"),
    "un exemple faux dans un module": ('importer "mod/ex.vtx";\nfonction principal() { afficher(h(3)); }\n',
                                       "erreur mod/ex.vtx, ligne 2 : l'exemple « h(2) == 2 » est faux : le côté gauche vaut 1"),
    "une promesse rompue": ('fonction g(x) touche rien { afficher(x); retour x; }\nfonction principal() { g(1); }\n',
                            "promesse rompue : g (ligne 1) promet de ne rien toucher, mais elle touche le monde : par afficher"),
}
for d in (A, B):
    ecrire(d, "mod/ex.vtx", "fonction h(x) { retour x - 1; }\nexemple h(2) == 2\n")
fautes = []
for quoi, (src, dit) in JUGES.items():
    for d in (A, B):
        ecrire(d, "juge.vtx", src)
    x, y = jouer(L, A, "juge.vtx"), jouer(V, B, "juge.vtx")
    z = jouer(V, B, "ranger", "juge.vtx")
    if dit not in x[1] or dit not in y[1] or dit not in z[1] or y[0] == 0 or z[0] == 0 \
            or os.path.exists(os.path.join(B, "juge")) or os.path.exists(os.path.join(B, "juge.adn")):
        fautes.append((quoi, x, y, z))
dire(not fautes, "un exemple faux, une promesse rompue : dits à leur ligne (celle du module), rien n'est forgé, rangé ni lancé",
     fautes)
c, t = jouer(V, B, "juger", "avec.vtx")
dire(c == 0 and "avec.vtx tient ce qu'il dit" in t and not os.path.exists(os.path.join(B, "avec")),
     "vtx juger : les exemples et les promesses, sans rien écrire", t)

# ---------------------------------------------------------------------------------------------------- 2. l'ADN
pareils, dif = 0, []


def fichiers(d):
    s = {}
    for b, _, fs in os.walk(d):
        for f in fs:
            s[os.path.relpath(os.path.join(b, f), d)] = open(os.path.join(b, f), "rb").read()
    return s


def meme(*a, tri=False):
    """la même commande par la machine Rust (dans A) et par l'outil (dans B) : la même fin, les mêmes phrases, les mêmes
    fichiers"""
    global pareils
    x, y = jouer(L, A, *a), jouer(V, B, *a)
    lignes = [[l for l in r[1].rstrip("\n").replace("lugus", "vtx").split("\n")
               if "est joué mot à mot" not in l and "au-delà de ses témoins" not in l and "rien n'est lancé" not in l
               and not (a[0].endswith(".cub") and l == "le cube : vrai")]          # (l'outil ne dit rien d'un brin vrai)
              for r in (x, y)]
    if tri:
        lignes = [sorted(l) for l in lignes]
    for f in os.listdir(B):
        if "." not in f and os.path.isfile(os.path.join(B, f)):
            os.remove(os.path.join(B, f))          # l'exécutable d'un .vtx lancé par l'outil
    fa, fb = fichiers(A), fichiers(B)
    autres = sorted(f for f in set(fa) | set(fb) if fa.get(f) != fb.get(f))
    if x[0] == y[0] and lignes[0] == lignes[1] and not autres:
        pareils += 1
        return
    dif.append((a, x[0], y[0], lignes[0][:6], lignes[1][:6], autres[:5]))
    for f in autres:                                # la suite repart des mêmes fichiers
        if f in fa:
            os.makedirs(os.path.dirname(os.path.join(B, f)), exist_ok=True)
            open(os.path.join(B, f), "wb").write(fa[f])
        else:
            os.remove(os.path.join(B, f))


for f in ("juge.vtx", "juge.adn", "juge"):
    for d in (A, B):
        if os.path.exists(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
g = random.Random(5)
for n in PROGS:
    for a in (("ranger", n + ".vtx"), ("ranger", n + ".vtx"), ("arnc", n + ".vtx"), ("ranger", n + ".arn"),
              ("retrotranscrire", n + ".arn", n + "-r.adn"), ("transcrire", n + ".adn"), ("transcrire", n + ".adn", n + "2.arn"),
              ("relire", n + ".adn", n + "-copie.adn"), ("transcrire", n + ".adn", n + "3.arn", "--isoforme", "rapide"),
              ("hex", n + ".adn"), ("ranger", n + ".hex", n + "-h.adn"), ("cube", n + ".adn"), ("cube", n + ".hex", "441"),
              ("hex", f"cube128-{n}-Đ-440.cub", n + "-cub.hex"), ("carte", n + ".adn"), ("carte", n + ".vtx", "--tout"),
              ("carte", f"cube128-{n}.cub"), ("morceaux", n + ".vtx"), ("compiler", n + ".vtx", n + "-c.mots"),
              (n + ".adn", "41"), (n + ".arn", "41"), (n + ".vtx", "41")):
        meme(*a)
    shutil.rmtree(U, ignore_errors=True)            # sans la forme gardée : les mots joués
    meme(n + ".hex", "41")
    meme(f"cube128-{n}-Đ-440.cub", "41")
    # trois bits retournés : réparés ; quarante mots perdus : refusés
    t = lire(A, n + ".adn").split("\n")
    m = t[2].split(",")
    for k in range(3):
        i = g.randrange(len(m))
        m[i] = str(int(m[i]) ^ (1 << g.randrange(128)))
    t[2] = ",".join(m)
    for d in (A, B):
        ecrire(d, n + "-ab.adn", "\n".join(t))
        ecrire(d, n + "-ab2.adn", "\n".join(t))
    meme("transcrire", n + "-ab.adn")
    meme(n + "-ab2.adn", "41", tri=True)
    for i in range(40):
        m[g.randrange(len(m))] = str(g.getrandbits(128))
    t[2] = ",".join(m)
    for d in (A, B):
        ecrire(d, n + "-mort.adn", "\n".join(t))
    meme("transcrire", n + "-mort.adn")
    meme(n + "-mort.adn", "41")
meme("cataloguer", "mod")
for d in (A, B):
    os.makedirs(os.path.join(d, "bibliotheque"), exist_ok=True)
    for f in os.listdir(os.path.join(d, "mod")):
        shutil.copy(os.path.join(d, "mod", f), os.path.join(d, "bibliotheque", f))
meme("carte", "avec.adn")
meme("empreinte", "mod/outil.vtx", "chute.vtx")
emp = jouer(V, B, "empreinte", "mod/outil.vtx")[1][:16]
for d in (A, B):
    ecrire(d, "par_empreinte.vtx", f'importer empreinte "{emp}" comme o;\nfonction principal() {{ afficher(o.deux(9)); }}\n')
meme("par_empreinte.vtx")
meme("ranger", "par_empreinte.vtx")
dire(not dif, f"l'ADN, le hex, le cube, la carte, le catalogue : {pareils} commandes, les mêmes phrases et les mêmes fichiers que la "
     "machine Rust, octet pour octet", "\n      ".join(map(str, dif[:4])))

# ---------------------------------------------------------------------------------------------------- 3. lancer un brin
shutil.rmtree(U, ignore_errors=True)
ailleurs = os.path.join(T, "ailleurs")
os.makedirs(ailleurs)
shutil.copy(os.path.join(B, "avec.adn"), ailleurs)
c, t = jouer(V, ailleurs, "avec.adn", "41")
gardes = [f for f in os.listdir(os.path.join(U, "arn")) if f.startswith("avec-")]
dire(c == 0 and t == "42,7\navec :  36   176\n" and len(gardes) == 2,
     "un ADN seul, ailleurs, sans ses modules : il les porte ; forgé, lancé, gardé dans l'atelier, sans un mot de plus", (c, t, gardes))
# la forme gardée est relue avant d'être lancée : abîmée, elle est reforgée
exe = os.path.join(U, "arn", min(gardes, key=len))
o = bytearray(open(exe, "rb").read())
o[len(o) // 2] ^= 1
open(exe, "wb").write(o)
c, t = jouer(V, ailleurs, "avec.adn", "41")
dire(c == 0 and t == "42,7\navec :  36   176\n" and open(exe, "rb").read() != bytes(o), "la forme gardée, abîmée : vue, et reforgée", (c, t))
# d'autres mots (ceux d'un autre compilateur), le texte juste : reforgé de son texte, et dit
mots, mols, tm = adn.lire_adn(os.path.join(B, "avec.adn"))
f2 = os.path.join(T, "autre.vtx")
open(f2, "w", encoding="utf-8").write(PROGS["avec"].replace("importer \"mod/outil.vtx\" comme o;", "").replace("o.carre(6)", "36")
                                      .replace("double(o.deux(9))", "double(80)"))
mots2, mols2, tm2 = adn.ranger_texte(open(f2, encoding="utf-8").read(), T)
garde = {n: x for n, x in tm["introns"]}
tm2["introns"] = [(n, garde[n] if n in ("source", "sceau") else ["12345"] if n == "compilateur" else x) for n, x in tm2["introns"]]
tm2["introns"].insert(1, ("assemble", garde["assemble"]))
adn.ecrire_adn(os.path.join(ailleurs, "avec.adn"), mots2, mols2, tm2)
c, t = jouer(V, ailleurs, "avec.adn", "41")
dire(c == 0 and "le compilateur a changé depuis le rangement ; avec.adn est reforgé de son texte (son sceau le reconnaît)" in t
     and t.endswith("42,7\navec :  36   176\n") and len([f for f in os.listdir(os.path.join(U, "arn")) if f.startswith("avec-")]) == 2,
     "le compilateur a changé : son sceau reconnaît le texte, l'ADN est reforgé ; l'atelier n'en garde qu'une forme", (c, t))
# le texte d'un module retouché dans l'ADN : ses mots, eux, sont vrais : ils sont joués
t0 = lire(B, "avec.adn")
i = t0.index("\nGU assemble ")
ecrire(ailleurs, "retouche.adn", t0[:i] + t0[i:].replace("retour x * x;", "retour x * 2;", 1))
c, t = jouer(V, ailleurs, "retouche.adn", "41")
dire(c == 0 and "est joué mot à mot" in t and "retouché depuis le rangement" in t and t.endswith("42,7\navec :  36   176\n"),
     "un texte retouché n'est pas forgé : les mots, vrais, sont joués, et c'est dit", (c, t))
# un brin d'avant les sceaux : son texte redonne ses mots, un pour un : forgé
vieux = re.sub(r"GU sceau \d+\n(?:\w+\|\d+\n)+AG\n", "", lire(B, "chute.adn"))
ecrire(ailleurs, "vieux.adn", vieux)
c, t = jouer(V, ailleurs, "vieux.adn")
dire("joué mot à mot" not in t and t.startswith("2500\n"), "un ADN d'avant les sceaux, son texte redonne ses mots : forgé", (c, t))
# les mots seuls : la machine écrite en vtx, avec les fichiers, les arguments et le code de sortie
ecrire(ailleurs, "monde.vtx", """fonction principal() {
    pour i dans 0..nombre_arguments() { afficher(i, " ", argument(i)); }
    soit f = ouvrir_ecriture("essai.txt");
    ecrire_texte(f, "une ligne, é\\n");
    fermer(f);
    soit t: texte = lire_fichier("essai.txt");
    afficher(longueur(t), " ", t);
    soit s = 0;
    pour i dans 0..20000 { s = s + i * i; }
    afficher(s, " ", entrée() + entrée());
    quitter(3);
}
""")
jouer(V, ailleurs, "ranger", "monde.vtx")
jouer(V, ailleurs, "hex", "monde.adn")
c1, t1 = jouer(V, ailleurs, "monde.adn", "12", "deux", "30")
shutil.rmtree(U, ignore_errors=True)
c2, t2 = jouer(V, ailleurs, "monde.hex", "12", "deux", "30")
dire(c1 == c2 == 3 and "2   30" in t1 and t2.split("\n", 1)[1] == t1 and "il ne porte pas de texte" in t2,
     "un hex : ses mots joués, les mêmes sorties, les mêmes fichiers, le même code de sortie que l'ADN forgé", (c1, t1, c2, t2))
c, t = jouer(V, ailleurs, "rien.adn")
c2, t2 = jouer(V, ailleurs, "ranger", "rien.vtx")
dire(c == c2 == 1 and t == "vtx : rien.adn ne s'ouvre pas\n" and t2 == "vtx : rien.vtx ne s'ouvre pas\n", "un fichier absent : dit", t + t2)
c3, t3 = jouer(V, ailleurs, "rien.vtx")
c4, t4 = jouer(V, ailleurs, "juger", "rien.vtx")
dire(c3 == c4 == 1 and t3 == t4 == "vtx : rien.vtx ne s'ouvre pas\n", "un programme absent : dit de même", t3 + t4)

# ---------------------------------------------------------------------------------------------------- 4. l'outil lui-même
c, t = jouer(V, ailleurs, "aide")
dire(c == 0 and "vtx ranger PROG.vtx" in t and max(len(x) for x in t.split("\n")) < 120, "vtx aide : tous les verbes, sur moins de 120 colonnes", t)
c, t = jouer(V, ailleurs, "rangr", "monde.vtx")
dire(c == 1 and "« rangr » n'est ni un verbe" in t and "vouliez-vous dire « ranger » ?" in t, "un verbe mal écrit : le plus proche est proposé, code 1", t)
c, t = jouer(V, ailleurs, "monde")
dire(c == 1 and "vouliez-vous dire « monde.vtx » ?" in t, "un programme sans son extension : proposé", t)
c, t = jouer(V, ailleurs, "ranger")
dire(c == 1 and t.startswith("vtx ranger attend la suite : vtx ranger PROG.vtx [PROG.adn]\n"), "un verbe sans son programme : ce qu'il attend", t)
# les exemples de la documentation : un programme et son module dans un ADN, trois mots abîmés, réparés
ex = os.path.join(racine, "exemples128")
jouer(V, ailleurs, "ranger", os.path.join(ex, "roue.vtx"), "roue.adn")
c, t = jouer(V, ailleurs, "roue.adn", "70")
dire(c == 0 and t.endswith("et 455 tours par kilomètre\n"), "exemples128/roue.vtx : l'ADN lancé ailleurs, avec son module", t)
jouer(V, ailleurs, "forger", os.path.join(ex, "abimer.vtx"), "-o", "abimer.exe")
r = subprocess.run([os.path.join(ailleurs, "abimer.exe"), "roue.adn", "malade.adn", "3"], cwd=ailleurs, capture_output=True, env=ENV)
c, t = jouer(V, ailleurs, "relire", "malade.adn", "guerie.adn")
lu = [open(os.path.join(ailleurs, x), "rb").read() for x in ("roue.adn", "malade.adn", "guerie.adn")]
dire(c == 0 and t.count("1 mot(s) réparé(s)") == 3 and lu[0] == lu[2] != lu[1], "exemples128/abimer.vtx : trois mots abîmés, réparés, l'ADN d'avant octet pour octet", t)
# la graine : ce seul exécutable s'installe, écrit Ogmios et le forge
inst = os.path.join(T, "maison")
c, t = jouer(V, ailleurs, "installer", inst, "--essai")
vi = os.path.join(inst, "vtx" + (".exe" if os.name == "nt" else ""))
c2, t2 = jouer(vi, os.path.join(inst, "travail"), "essai.vtx") if os.path.exists(vi) else (1, "")
dire(c == c2 == 0 and t2 == "bonjour de Vercintorix\n" and any(x.startswith("ogmios_vtx") for x in os.listdir(inst)),
     "vtx installer : vtx copié, Ogmios forgé, le premier programme lancé par le vtx installé", t + t2)

shutil.rmtree(T, ignore_errors=True)
print("l'outil vtx : " + ("tout est conforme" if echecs == 0 else f"{echecs} échec(s)"))
sys.exit(1 if echecs else 0)
