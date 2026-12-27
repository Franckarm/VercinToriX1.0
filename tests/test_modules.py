#!/usr/bin/env python3
"""Les modules promis par leur empreinte (0.61) : « importer "x.vtx" empreinte "16 chiffres hexadécimaux"; ». Les deux
compilateurs de Lugus et de Dunon calculent la même empreinte (FNV-1a de 64 bits sur les caractères, les retours chariot
sautés), comme « lugus empreinte » et « vtx64 empreinte » ; un module qui a changé est refusé, l'empreinte trouvée dite ;
la promesse ne change aucun mot ; un module promis peut en promettre un autre (la chaîne est vérifiée de bout en bout)."""
import os
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
for p in (racine, os.path.join(racine, "spu64"), os.path.join(racine, "spu128")):
    sys.path.insert(0, p)

X = ".exe" if os.name == "nt" else ""
BIN = os.path.join(racine, "vtx-rs", "target", "release")
d = tempfile.mkdtemp()
echecs = 0


def verifier(nom, ok, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok else f" : {detail}"), flush=True)
    echecs += 0 if ok else 1


def ecrire(nom, texte, crlf=False):
    with open(os.path.join(d, nom), "w", encoding="utf-8", newline="") as f:
        f.write(texte.replace("\n", "\r\n") if crlf else texte)
    return os.path.join(d, nom)


def empreinte(machine, chemin):
    r = subprocess.run([os.path.join(BIN, machine + X), "empreinte", chemin], capture_output=True, text=True)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout else "?"


def compiler(machine, chemin):
    """(mots de la référence ou son refus, mots de vtxc ou son refus)."""
    src = open(chemin, encoding="utf-8").read()
    m = None   # 0.851 : sur Lugus, un seul compilateur (vtxc128, lugus) : il répond pour les deux
    try:
        if machine != "lugus":
            m = None   # 0.858a : vtx64.py retiré : vtxc64 compile seul
    except Exception as e:
        m = "refus : " + str(e)
    sortie = os.path.join(d, "x.mots")
    r = subprocess.run([os.path.join(BIN, machine + X), "compiler", chemin, sortie], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode == 0:
        ml = [int(x) for x in open(sortie).read().split(";")[0].split(",") if x.strip()]
    else:
        ml = "refus : " + (r.stdout + r.stderr).strip()
    return (ml if m is None else m), ml


def jouer(machine, chemin):
    r = subprocess.run([os.path.join(BIN, machine + X), chemin], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=d)
    return (r.stdout + r.stderr).strip()


OUTIL = "fonction double(x) { retour 2 * x; }\nfonction salut(): texte { retour \"Salut, Lugus !\"; }\n"
outil = ecrire("outil.vtx", OUTIL)
e = empreinte("lugus", outil)   # 0.858a : vtx64.py retiré : lugus donne la référence
verifier("l'empreinte : lugus empreinte et vtx64 empreinte disent la même",
         e == empreinte("lugus", outil) == empreinte("vtx64", outil),
         f"{e} {empreinte('lugus', outil)} {empreinte('vtx64', outil)}")
crlf = ecrire("outil_crlf.vtx", OUTIL, crlf=True)
verifier("un module en \\r\\n a la même empreinte que le même en \\n", empreinte("lugus", crlf) == e)

ouvrage = ecrire("ouvrage.vtx", f'importer "outil.vtx" empreinte "{e}";\nfonction quadruple(x) {{ retour double(double(x)); }}\n',
                 crlf=True)
ea = empreinte("lugus", ouvrage)
PROMIS = ecrire("promis.vtx", f'importer "ouvrage.vtx" empreinte "{ea.upper()}";\n'
                              f'importer "outil.vtx" empreinte "{e}";\n'
                              "fonction principal() { afficher(salut(), quadruple(5)); }\n")
LIBRE = ecrire("libre.vtx", 'importer "outil.vtx";\nfonction quadruple(x) { retour double(double(x)); }\n'
                            "fonction principal() { afficher(salut(), quadruple(5)); }\n")
# le même programme, ses modules non promis : les mêmes mots que le programme promis (la promesse n'en change aucun)
LIBRE2 = ecrire("libre2.vtx", 'importer "ouvrage_libre.vtx";\nimporter "outil.vtx";\n'
                              "fonction principal() { afficher(salut(), quadruple(5)); }\n")
ecrire("ouvrage_libre.vtx", 'importer "outil.vtx";\nfonction quadruple(x) { retour double(double(x)); }\n')
for machine, nom_m in (("lugus", "Lugus"), ("vtx64", "Dunon")):
    mp, mlp = compiler(machine, PROMIS)
    ml_, mll = compiler(machine, LIBRE2)
    verifier(f"{nom_m} : un module promis, puis le module qu'il promet : les deux compilateurs, les mêmes mots, et les "
             "mêmes que sans promesse", isinstance(mp, list) and mp == mlp == ml_ == mll, f"{str(mp)[:120]} / {str(mlp)[:120]}")
    verifier(f"{nom_m} : le programme promis tourne", jouer(machine, PROMIS) == "Salut, Lugus ! 20", jouer(machine, PROMIS))

# le module change : une lettre de plus
ecrire("outil.vtx", OUTIL.replace("2 * x", "2 * x + 0"))
nouvelle = empreinte("lugus", outil)
for machine, nom_m in (("lugus", "Lugus"), ("vtx64", "Dunon")):
    mp, mlp = compiler(machine, PROMIS)
    ok = (isinstance(mp, str) and isinstance(mlp, str) and "n'est plus celui promis" in mp and "n'est plus celui promis" in mlp
          and nouvelle in mp and nouvelle in mlp and e in mp and e in mlp)
    verifier(f"{nom_m} : le module a changé (ouvrage.vtx le promettait) : refusé par les deux compilateurs, l'empreinte "
             "trouvée dite", ok, f"{mp[:200]} / {mlp[:200]}")
    ml_, mll = compiler(machine, LIBRE)
    verifier(f"{nom_m} : sans promesse, le module changé est pris tel quel (comme avant)",
             isinstance(ml_, list) and ml_ == mll and jouer(machine, LIBRE) == "Salut, Lugus ! 20", str(ml_)[:200])
    ma, mla = compiler(machine, LIBRE2)
    verifier(f"{nom_m} : par un module qui ne promet rien, le module changé passe aussi",
             isinstance(ma, list) and ma == mla, str(ma)[:200])
# un module promis absent : dit introuvable ; une promesse mal écrite n'est pas une ligne d'import
os.remove(outil)
for machine, nom_m in (("lugus", "Lugus"), ("vtx64", "Dunon")):
    mp, mlp = compiler(machine, PROMIS)
    verifier(f"{nom_m} : un module promis absent : introuvable, pour les deux",
             isinstance(mp, str) and "introuvable" in mp and isinstance(mlp, str) and "introuvable" in mlp, f"{mp} / {mlp}")

# 0.859n : les espaces de noms (« importer "x.vtx" comme NOM; », point 4 de la revue du langage)
ecrire("ns_outils.vtx", "fonction double(v) { retour v * 2; }\n")
ecrire("ns_autre.vtx", "fonction aire(r) { retour r * r; }\n")
ecrire("ns_geo.vtx", 'importer "ns_outils.vtx" comme o;\nconstante PI = 3;\nstructure Point { x, y }\n'
                     'structure Cercle { centre: Point, rayon }\nfonction aire(c: Cercle) { retour PI * c.rayon * c.rayon; }\n'
                     'fonction cercle(x, y, rayon): Cercle {\n    retour Cercle { centre: Point { x: x, y: y }, rayon: rayon };\n}\n'
                     'fonction double(v) { retour o.double(v); }   // un commentaire au bout\n')
NS = ecrire("ns.vtx", 'importer "ns_geo.vtx" comme geo;\nimporter "ns_autre.vtx" comme a;\nimporter "ns_outils.vtx";\n'
                      'importer "ns_geo.vtx" comme g2;\nfonction aire(x) { retour x + 1000; }\nfonction principal() {\n'
                      '    soit c = geo.cercle(1, 2, 10);\n    afficher(geo.aire(c), a.aire(3), aire(1), geo.PI);\n'
                      '    soit p = geo.Point { x: 5, y: 6 };\n    afficher(p.x + p.y, c.centre.y, geo.double(21), double(4), g2.double(5));\n}\n')
try:
    import vtx128
    mref = list(vtx128.assembler(vtx128.compiler(open(NS, encoding="utf-8").read(), dossier=d)))
except Exception as ex:
    mref = "refus : " + str(ex)
_, mlu = compiler("lugus", NS)
verifier("Lugus : les espaces de noms (comme NOM, un module dans un module, deux copies d'un module) : vtx128.py et "
         "vtxc128, les mêmes mots", isinstance(mlu, list) and mref == mlu, f"{str(mref)[:120]} / {str(mlu)[:120]}")
verifier("Lugus : les espaces de noms : le programme tourne", jouer("lugus", NS) == "300 9 1001 3\n11 2 42 8 10",
         jouer("lugus", NS))

# 0.956 : un module que l'on a déjà, sous le même nom, est partagé ; le nom qu'un fichier donne à un module ne vaut que dans ce fichier
ecrire("p_compte.vtx", "region cases @2[100..110];\nfonction un_de_plus() { @cases[0] = @cases[0] + 1; retour @cases[0]; }\n")
ecrire("p_b.vtx", 'importer "p_compte.vtx" comme at;\nfonction f() { retour at.un_de_plus(); }\n')
ecrire("p_c.vtx", "structure P { x, sorties }\nfonction g() { soit at = P { x: 3, sorties: 4 }; retour at.sorties + at.x; }\n")
for nom, src, attendu in (
        ("un module partagé garde une seule mémoire", 'importer "p_compte.vtx" comme at;\nimporter "p_b.vtx" comme b;\nafficher(b.f(), at.un_de_plus(), b.f());\n', "1 2 3"),
        ("le nom d'un module ne déborde pas dans le module d'à côté (importé avant, ou après)",
         'importer "p_c.vtx" comme c;\nimporter "p_b.vtx" comme b;\nimporter "p_c.vtx" comme c2;\nafficher(b.f(), c.g(), c2.g());\n', "1 7 7"),
        ("ni dans le programme", 'importer "p_b.vtx" comme b;\nstructure P { x }\nsoit at = P { x: 5 };\nafficher(b.f(), at.x);\n', "1 5")):
    fic = ecrire("p_a.vtx", src)
    try:
        mref = list(vtx128.assembler(vtx128.compiler(open(fic, encoding="utf-8").read(), dossier=d)))
    except Exception as ex:
        mref = "refus : " + str(ex)
    _, mlu = compiler("lugus", fic)
    verifier("Lugus : " + nom + " ; les mêmes mots", isinstance(mlu, list) and mref == mlu and jouer("lugus", fic) == attendu, f"{str(mref)[:200]} / {str(mlu)[:200]} {jouer('lugus', fic)[:200]}")

# 0.859n : le point 8 : lancer une commande (Lugus et le code machine de Linux), le réseau (Lugus)
LANCE = ecrire("lance.vtx", 'fonction principal() {\n    afficher("avant");\n    afficher(lancer("echo dedans"));\n'
                            '    afficher(lancer("exit 3"));\n}\n')
vu = jouer("lugus", LANCE)
verifier("Lugus : lancer une commande (sa sortie à sa place, son code rendu)", vu == "avant\ndedans\n0\n3", vu)
if os.name != "nt":
    exe = os.path.join(d, "lance.exe")
    r = subprocess.run([os.path.join(BIN, "lugus" + X), "forger", LANCE, "--x64-linux", "--seul", "-o", exe], capture_output=True,
                       text=True)
    r = subprocess.run([exe], capture_output=True, text=True, cwd=d) if os.path.exists(exe) else None
    verifier("le code machine de Linux : lancer une commande", r is not None and r.stdout.strip() == "avant\ndedans\n0\n3",
             r.stdout if r else "pas forgé")
import socket
import threading
serveur = socket.socket()
serveur.bind(("127.0.0.1", 0))
serveur.listen(2)
port = serveur.getsockname()[1]


def servir():
    for _ in range(2):
        c, _ = serveur.accept()
        f = c.makefile("rwb")
        f.write(b"re\xc3\xa7u : " + f.readline())
        f.flush()
        f.close()
        c.shutdown(socket.SHUT_RDWR)
        c.close()


threading.Thread(target=servir, daemon=True).start()
RESEAU = ecrire("reseau.vtx", 'fonction principal() {\n    soit c = connecter("127.0.0.1:%d");\n'
                              '    ecrire_texte(c, "Bonjour Gergovie\\n");\n    afficher(lire_ligne_de(c));\n'
                              '    afficher(lire_ligne_de(c) == "");\n    fermer(c);\n}\n' % port)
vu = jouer("lugus", RESEAU)
verifier("Lugus : le réseau (connecter, écrire, lire une ligne en UTF-8, la fin, fermer)",
         vu == "reçu : Bonjour Gergovie\n1", vu)
if os.name != "nt":
    # 0.859o : le réseau dans le code machine de Linux (le socket, sendto, read ; « localhost »)
    ecrire("reseau2.vtx", open(RESEAU, encoding="utf-8").read().replace("127.0.0.1:", "localhost:"))
    exe = os.path.join(d, "reseau.exe")
    subprocess.run([os.path.join(BIN, "lugus" + X), "forger", os.path.join(d, "reseau2.vtx"), "--x64-linux", "--seul", "-o", exe],
                   capture_output=True, text=True)
    r = subprocess.run([exe], capture_output=True, text=True, cwd=d, timeout=30) if os.path.exists(exe) else None
    verifier("le code machine de Linux : le réseau (connecter « localhost », écrire, lire, la fin, fermer)",
             r is not None and r.stdout.strip() == "reçu : Bonjour Gergovie\n1", r.stdout if r else "pas forgé")
serveur.close()

# 0.859o : l'outil « vtx » (0.939 : vtxc/vtx.vtx) en code machine : forger puis lancer, les arguments
if os.name != "nt":
    sys.path.insert(0, os.path.join(racine, "tests"))
    from outil import outil  # noqa: E402
    vtx = outil()
    ARGS = ecrire("args.vtx", "fonction principal() {\n    pour i dans 0..nombre_arguments() {\n"
                              "        afficher(i, argument(i));\n    }\n}\n")
    r = subprocess.run([vtx, "args.vtx", "un deux", "trois"], capture_output=True, text=True, cwd=d, timeout=120) \
        if os.path.exists(vtx) else None
    verifier("l'outil vtx, en code machine : vtx PROG.vtx ARGUMENTS (forgé, puis lancé)",
             r is not None and r.stdout.strip() == "0 un deux\n1 trois", r.stdout + r.stderr if r else "pas forgé")
    r = subprocess.run([vtx, "forger", "args.vtx", "-o", "a.bin"], capture_output=True, text=True, cwd=d, timeout=120) \
        if os.path.exists(vtx) else None
    r2 = subprocess.run([os.path.join(d, "a.bin"), "x"], capture_output=True, text=True) \
        if os.path.exists(os.path.join(d, "a.bin")) else None
    verifier("l'outil vtx : vtx forger PROG.vtx -o EXE", r2 is not None and r2.stdout.strip() == "0 x",
             (r.stdout if r else "") + (r2.stdout if r2 else ""))

shutil.rmtree(d, ignore_errors=True)
print("les modules promis : " + ("tout est conforme" if echecs == 0 else f"{echecs} écart(s)"))
sys.exit(1 if echecs else 0)
