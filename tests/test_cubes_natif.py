#!/usr/bin/env python3
"""0.864 : la mémoire et les cubes sur disque du code machine écrit par vtx (sans Rust).
1. Le ramasse-miettes : des textes et des tableaux par millions dans un tas de six millions de mots ; ce qui sert reste.
2. Les cubes : rangés par Lugus ou par le code machine, relus par l'autre, après les treize avaries de test_miroir.py :
   le même état de Belnap, les mêmes valeurs, les mêmes fichiers ensuite ; les brins ; une page qui n'a pas été touchée
   n'est pas perdue quand on range à nouveau ; un cube mère, et celui de l'utilisateur (« ~NOM »).
0.918 : les deux écrivent le format creux (les seuls mots non nuls, chacun à sa place) ; les avaries sont les mêmes.

    python3 tests/test_cubes_natif.py"""
import os
import shutil
import subprocess
import sys
import tempfile

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXT)
T = tempfile.mkdtemp(prefix="cubes-natif-")
rate = 0


def dire(ok, nom, plus=""):
    global rate
    rate += not ok
    print(("OK   " if ok else "RATÉ ") + nom + ("" if ok else " : " + str(plus)[:400]), flush=True)


def preparer(nom, src):
    f = os.path.join(T, nom + ".vtx")
    open(f, "w", encoding="utf-8").write(src)
    r = subprocess.run([L, "forger", f, "--x64", "--seul", "-o", os.path.join(T, nom + EXT)], capture_output=True, text=True)
    if r.returncode:
        dire(False, nom + " : forgé", r.stdout + r.stderr)


def jouer(nom, d, natif, **env):
    if natif:
        cmd = [os.path.join(T, nom + EXT)]
    else:
        shutil.copy(os.path.join(T, nom + ".vtx"), os.path.join(d, "joue.vtx"))
        cmd = [L, "joue.vtx"]
    r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=dict(os.environ, **env))
    if not natif:
        os.remove(os.path.join(d, "joue.vtx"))
    return r.stdout.strip() + r.stderr.strip()


# 0. Gergovie se forge (0.864 : le runtime des cubes l'avait cassée, sans qu'un test le voie)
for nom in ("gergovie", "gergovie_mesure"):
    r = subprocess.run([L, "forger", os.path.join(racine, "belenos", nom + ".vtx"), "--x64", "--seul", "-o",
                        os.path.join(T, nom + EXT)], capture_output=True, text=True)
    dire(r.returncode == 0 and os.path.exists(os.path.join(T, nom + EXT)), nom + " : forgé en code machine", r.stdout + r.stderr)
# lancer après un affichage : les variables gardées dans des registres restent
preparer("lancer", """fonction cite(t: texte): texte { retour car_texte(34) + t + car_texte(34); }
fonction f(a: texte, b: texte) { afficher("a=" + a + " b=" + b); retour 0; }
fonction principal() {
    soit d = "x/";
    soit noms = [d + "un", d + "deux"];
    soit g = 0;
    soit parent = "xy";
    soit enfant: texte = noms[g % 2];
    afficher(enfant);
    soit r = lancer("echo " + cite(parent) + cite(enfant));
    soit n = f(parent, enfant);
    soit autre: texte = noms[1 - g % 2];
    afficher(autre);
}
""")
dire(jouer("lancer", T, True).split("\n")[-2:] == ["a=xy b=x/un", "x/deux"], "lancer ne change pas les variables", jouer("lancer", T, True))
# 0.866 : ouvrir un fichier ne change pas l'horloge ; un arrêt dit sa ligne
preparer("horloge", """fonction principal() {
    soit a = horloge();
    soit c = ouvrir_lecture("absent.txt");
    sortie(horloge() - a < 5000);
}
""")
dire(jouer("horloge", T, True) == "1", "l'horloge, un fichier ouvert entre deux", jouer("horloge", T, True))
preparer("lieu", """fonction g(t, i) {
    soit y = t[i + 3];
    retour y;
}
fonction principal() {
    soit t = [1, 2, 3];
    g(t, 5);
}
""")
dire("ligne 2" in jouer("lieu", T, True), "un arrêt du code machine dit sa ligne", jouer("lieu", T, True))
# 0.868 : une fonction qui calcule en flottants garde les variables de celle qui l'appelle (r10 et r11)
preparer("flottants", """dunon;
fonction f() { soit s = sinus(1.0); @2[5] = entier(s * 100.0); retour 0; }
fonction principal() {
    soit a = 11; soit b = 12; soit c = 13; soit d = 14; soit e = 15; soit g = 16; soit h = 17; soit i = 18;
    f();
    sortie(a); sortie(b); sortie(c); sortie(d); sortie(e); sortie(g); sortie(h); sortie(i);
}
""")
dire(jouer("flottants", T, True) == "11,12,13,14,15,16,17,18", "un calcul en flottants garde les variables de l'appelant", jouer("flottants", T, True))
# 1. la mémoire
MEM = """structure Noeud { v, nom: texte, suivant: Noeud }
fonction principal() {
    soit garde = tableau(0);
    soit tete: Noeud = nul;
    soit phrase = "";
    pour i dans 0..400000 {
        soit t = texte(i) + "-" + texte(i * 7);
        soit x = [i, i + 1, i + 2];
        si i % 20000 == 0 {
            ajouter(garde, t);
            tete = Noeud { v: x[2], nom: t + "!", suivant: tete };
            phrase = phrase + t + " ";
        }
    }
    soit s = 0;
    tantque tete != nul { s = s + tete.v + longueur(tete.nom); tete = tete.suivant; }
    sortie(s);
    sortie(longueur(garde));
    sortie(longueur(phrase));
    si purges() > 0 { sortie(1); } sinon { sortie(0); }
    @2[500] = "tenu " + texte(123456);
    proteger_zone(cube_adresse(2, 0, 500), 1);
    soit avant = purges();
    pour j dans 0..400000 { soit u = texte(j) + "#" + texte(j * 3); }
    ramasser();
    afficher(@2[500] + 0 == @2[500]);
    soit tenu: texte = @2[500];
    afficher(tenu);
}
"""
for nom, src in (("mem", MEM), ("mem_dunon", "dunon;\n" + MEM)):
    preparer(nom, src)
    a, b = jouer(nom, T, False), jouer(nom, T, True)
    dire(a == b and "tenu 123456" in a, nom + " : le ramasse-miettes, comme Lugus", (a, b))

# 2. les cubes
ECRIRE = """fonction principal() {
    soit d = cube_adresse(1, 42, 0);
    pour i dans 0..1000 { @[d + i * 97] = i * 3 + 1; }
    @[d + 5] = 77; marquer_adn(d + 5, 1);
    @[d + 70000] = 78; marquer_arn(d + 70000, 1);
    sortie(ranger_cube(1, 42));
}"""
LIRE = """fonction principal() {
    soit d = cube_adresse(1, 42, 0);
    soit s = 0;
    pour i dans 0..1000 { s = s + @[d + i * 97]; }
    sortie(entier(etat_disque()));
    sortie(s); sortie(brin(d + 5)); sortie(brin(d + 70000)); sortie(@[d + 70000]);
    sortie(entier(etat_disque()));
}"""
AILLEURS = """fonction principal() {
    soit d = cube_adresse(1, 42, 0);
    @[d + 1] = 5;
    sortie(ranger_cube(1, 42));
}"""
MERE = """fonction principal() {
    sortie(cube_mere("%s") > 0);
    soit d = cube_adresse(2, 440, 0);
    sortie(@[d + 3]);
    @[d + 3] = @[d + 3] + 11;
    sortie(ranger_cube(2, 440));
    cube_mere("");
    sortie(ranger_cube(2, 441));
}"""
JETER = """fonction principal() {
    jeter_cube(1, 42);
    soit d = cube_adresse(1, 42, 0);
    sortie(@[d + 97]); sortie(entier(etat_disque()));
}"""
for nom, src in (("ecrire", ECRIRE), ("lire", LIRE), ("ailleurs", AILLEURS), ("mere", MERE % "essai"), ("util", MERE % "~essai"),
                 ("jeter", JETER)):
    preparer(nom, src)


def changer(chemin, j, masque=0x10):
    b = bytearray(open(chemin, "rb").read())
    if bytes(b[:8]) in (b"VTXCR128", b"VTXAR128", b"VTXOR128"):
        # 0.918 : le format creux : la même avarie que dans le plein (l'octet bas du mot rangé à la place j de la
        # première page du fichier, changé par le masque), faite sur le mot creux (ajouté s'il était nul, retiré s'il le
        # devient) ; l'anti-cube est complémenté après l'en-tête
        cpl = bytes(b[:8]) == b"VTXAR128"
        c = bytes(x ^ 255 for x in b[8:]) if cpl else bytes(b[8:])
        n = int.from_bytes(c[4:8], "little")
        mots = {}
        i = 8
        for _ in range(n):
            mots[int.from_bytes(c[i:i + 2], "little")] = int.from_bytes(c[i + 2:i + 18], "little")
            i += 18
        v = mots.get(j, 0) ^ masque
        if v:
            mots[j] = v
        else:
            mots.pop(j, None)
        neuf = bytearray(c[:4]) + len(mots).to_bytes(4, "little")
        for k in sorted(mots):
            neuf += k.to_bytes(2, "little") + mots[k].to_bytes(16, "little")
        neuf += c[i:]
        if cpl:
            neuf = bytes(x ^ 255 for x in neuf)
        open(chemin, "wb").write(bytes(b[:8]) + bytes(neuf))
        return
    b[12 + j * 16] ^= masque
    open(chemin, "wb").write(bytes(b))


def avarie(d, g):
    p, a, o = (os.path.join(d, x + "128-1-42.cub") for x in ("cube", "anticube", "ombre"))
    if g in ("copie effacée", "les deux effacées"):
        os.remove(p)
    if g in ("anti-copie effacée", "les deux effacées", "copie seule, un mot changé"):
        os.remove(a)
    if g == "copie tronquée":
        b = open(p, "rb").read()
        open(p, "wb").write(b[:len(b) // 2])
    if g in ("ombre effacée", "un mot changé, sans ombre"):
        os.remove(o)
    if g in ("un mot changé", "un mot changé, sans ombre", "les deux changées ailleurs", "le même mot, autrement", "le même bit",
             "copie seule, un mot changé"):
        changer(p, 97 * 5)
    if g == "les deux changées ailleurs":
        changer(a, 97 * 300)
    if g == "le même mot, autrement":
        changer(a, 97 * 5, 3)
    if g == "le même bit":
        changer(a, 97 * 5)
    if g == "ombre changée":
        changer(o, 40)


def fichiers(d):
    return {f: open(os.path.join(d, f), "rb").read() for f in sorted(os.listdir(d)) if f.endswith(".cub")}


e = {}
for natif in (0, 1):
    d = os.path.join(T, "e%d" % natif)
    os.makedirs(d)
    e[natif] = (jouer("ecrire", d, natif), fichiers(d))
dire(e[0] == e[1] and len(e[0][1]) == 3, "ranger : Lugus et le code machine écrivent les mêmes fichiers", (e[0][0], e[1][0]))
for g in ("intact", "copie effacée", "anti-copie effacée", "copie tronquée", "un mot changé", "les deux changées ailleurs",
          "le même mot, autrement", "le même bit", "copie seule, un mot changé", "ombre effacée", "ombre changée",
          "un mot changé, sans ombre", "les deux effacées"):
    r = []
    for natif in (0, 1):
        d = os.path.join(T, "a")
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(os.path.join(T, "e0"), d)
        avarie(d, g)
        r.append((jouer("lire", d, natif), fichiers(d)))
    dire(r[0] == r[1], "relire : %s (%s)" % (g, r[0][0]), (r[0][0], r[1][0], [k for k in r[0][1] if r[0][1].get(k) != r[1][1].get(k)]))
for nom, quoi in (("ailleurs", "ranger à nouveau ne perd pas la page jamais lue"), ("jeter", "un cube jeté ne revient pas"),
                  ("mere", "un cube mère"), ("util", "un cube mère de l'utilisateur (~)")):
    r = []
    for natif in (0, 1):
        d = os.path.join(T, "b")
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(os.path.join(T, "e0"), d)
        s = [jouer(nom, d, natif, VTX_UTILISATEUR=os.path.join(d, "u")) for _ in range(2)]
        if nom == "ailleurs":
            s.append(jouer("lire", d, natif))
        u = os.path.join(d, "u", "cubes")
        r.append((s, fichiers(d), fichiers(u) if os.path.isdir(u) else None))
    dire(r[0] == r[1], "%s (%s)" % (quoi, r[0][0]), (r[0][0], r[1][0], (r[0][2] or {}).keys(), (r[1][2] or {}).keys()))
shutil.rmtree(T, ignore_errors=True)
print("la mémoire et les cubes du code machine : " + ("tout est conforme" if not rate else "%d raté(s)" % rate))
sys.exit(1 if rate else 0)
