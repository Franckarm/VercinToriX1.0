#!/usr/bin/env python3
"""0.961 : ce qui est toujours vrai (« vaut »), ce que l'on fait quand on l'apprend (« quand »), les deux paragraphes ouverts ensemble (« les deux », « ensemble »), les broches
(« écoute », « parle », « se tait »).
1. tests/vivre/NOM.vtx : la sortie attendue (NOM.txt) ; les « refus_… » : ce qui ne va pas se dit.
2. les broches : le clavier, deux liaisons du réseau et une minuterie à la fois ; un programme qui dort ne prend pas le processeur ; un mot coupé en deux arrive entier.
3. un module que deux modules importent est un seul module.
« --refaire » : réécrire les sorties attendues ; les lire avant de les garder."""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

V = outil()
D = os.path.join(ici, "vivre")
T = tempfile.mkdtemp(prefix="vivre-")
E = os.path.join(T, "e")
shutil.copytree(D, E)
EXT = ".exe" if os.name == "nt" else ""
ENV = dict(os.environ, VTX_DRUIDE="non", VTX_UTILISATEUR=os.path.join(T, "u"))
REFAIRE = "--refaire" in sys.argv
echecs = 0


def dire(ok, quoi, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + quoi + ("" if ok else "\n      " + str(detail)[:900]), flush=True)
    echecs += not ok


def jouer(*a, entree=b""):
    r = subprocess.run([V, *a], capture_output=True, cwd=E, env=ENV, timeout=600, input=entree)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").replace("\r\n", "\n")


def forger(nom, texte):
    open(os.path.join(E, nom + ".vtx"), "w", encoding="utf-8").write(texte)
    code, t = jouer("forger", nom + ".vtx", "-o", nom + EXT)
    dire(code == 0, nom + " : forgé", t)
    return os.path.join(E, nom + EXT)


# 1. les programmes, et les refus
for n in sorted(f[:-4] for f in os.listdir(D) if f.endswith(".vtx")):
    code, t = jouer(n + ".vtx")
    attendu = os.path.join(D, n + ".txt")
    if REFAIRE:
        open(attendu, "w", encoding="utf-8", newline="").write(t)
    dire(t == (open(attendu, encoding="utf-8").read() if os.path.exists(attendu) else "?") and (code != 0) == ("erreur" in t), n + " : la sortie attendue", t)


# 2. les broches
def serveur(envois):
    """envois : par liaison, une liste de (secondes, octets) ; la liaison se ferme après"""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(8)

    def un(c, l):
        for d, o in l:
            time.sleep(d)
            c.sendall(o)
        c.close()

    def tous():
        for l in envois:
            c, _ = s.accept()
            threading.Thread(target=un, args=(c, l), daemon=True).start()
        s.close()
    threading.Thread(target=tous, daemon=True).start()
    return s.getsockname()[1]


port = serveur([[(.2, b"a0\n"), (.4, "coup\u00e9".encode()), (.2, " en deux\r\na2\n".encode())], [(.4, b"b0\n"), (.1, b"b1")]])
p = forger("pins", f'''nord écoute "127.0.0.1:{port}"
sud écoute "127.0.0.1:{port}"
mot écoute le clavier
tic écoute toutes les 50 ms
quand nord parle : afficher "nord", nord
quand sud parle : afficher "sud", sud
quand nord se tait : afficher "nord fini"
quand sud se tait : afficher "sud fini"
quand mot parle : afficher "mot", mot
quand mot change : afficher "neuf", mot
quand tic == 4 : afficher "tic"
afficher "début"
''')
proc = subprocess.Popen([p], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=E, env=ENV)
time.sleep(.3)
proc.stdin.write("té\nté\n".encode())
proc.stdin.flush()
time.sleep(1)
proc.stdin.write(b"fin")
proc.stdin.close()
t = proc.stdout.read().decode("utf-8", "replace").replace("\r\n", "\n").splitlines()
proc.wait(20)
dire(t[:1] == ["début"], "les broches : le programme se lit d'abord de haut en bas", t)
dire([l for l in t if l.startswith("nord")] == ["nord a0", "nord coupé en deux", "nord a2", "nord fini"], "une liaison : chaque ligne une fois, entière, dans l'ordre, puis elle se tait", t)
dire([l for l in t if l.startswith("sud")] == ["sud b0", "sud b1", "sud fini"], "l'autre liaison, en même temps ; sa dernière ligne n'a pas de fin", t)
dire([l for l in t if l[:3] in ("mot", "neu")] == ["mot té", "neuf té", "mot té", "mot fin", "neuf fin"], "le clavier : « parle » à chaque ligne, « change » si elle est neuve", t)
dire(t.count("tic") == 1 and proc.returncode == 0, "la minuterie ; le programme finit quand plus personne ne parle", t)

p = forger("dort", '''a écoute toutes les 10 ms
b écoute toutes les 70 ms
c écoute toutes les 500 ms
quand a == 150 :
    afficher a, b, c
    quitter(0)
''')
h = time.time()
if os.name != "nt":
    import resource
    u0 = resource.getrusage(resource.RUSAGE_CHILDREN)
r = subprocess.run([p], capture_output=True, cwd=E, env=ENV, timeout=60)
d = time.time() - h
dire(r.stdout.split()[:1] == [b"150"] and 1.4 < d < 3, "trois minuteries : à l'heure", (r.stdout, d))
if os.name != "nt":
    u1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pris = u1.ru_utime + u1.ru_stime - u0.ru_utime - u0.ru_stime
    dire(pris < d / 10, "un programme qui dort ne prend pas le processeur (%.0f ms sur %.0f)" % (pris * 1000, d * 1000), pris)

port = serveur([[(0, b"x\n"), (5, b"y\n")]])
code, t = jouer("forger", "pins.vtx", "-o", "pins" + EXT)
p = forger("cesse", f'''voix écoute "127.0.0.1:{port}"
perdue écoute "127.0.0.1:1"
quand voix parle :
    afficher "voix", voix
    voix se tait
quand voix se tait : afficher "on ne l'écoute plus"
quand perdue se tait : afficher "personne au bout"
''')
h = time.time()
r = subprocess.run([p], capture_output=True, cwd=E, env=ENV, timeout=60)
t = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n").splitlines()
dire(t == ["personne au bout", "voix x", "on ne l'écoute plus"] and time.time() - h < 4, "« voix se tait » : on ne l'écoute plus, et le programme finit", t)

# 3. un module commun
for nom, texte in (("commun", "dunon;\ncube memoire_ @2 frequence 50;\nfonction noter(x) { @memoire_[3] = @memoire_[3] + x; retour @memoire_[3]; }\n"),
                   ("un", 'dunon;\nimporter "commun.vtx" comme c;\nfonction g() { retour c.noter(1); }\n'),
                   ("deux", 'dunon;\nimporter "commun.vtx" comme c;\nfonction h() { retour c.noter(10); }\n'),
                   ("tout", 'dunon;\nimporter "un.vtx" comme u;\nimporter "deux.vtx" comme d;\nfonction principal() { afficher(u.g(), d.h(), u.g()); }\n')):
    open(os.path.join(E, nom + ".vtx"), "w", encoding="utf-8").write(texte)
code, t = jouer("tout.vtx")
dire(t == "1 11 12\n", "un module que deux modules importent est un seul module : sa mémoire est la même", t)

shutil.rmtree(T, ignore_errors=True)
print("\ntout est conforme" if echecs == 0 else "\n%d échec(s)" % echecs)
sys.exit(echecs != 0)
