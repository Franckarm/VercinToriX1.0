"""0.937 : la preuve d'une mort. Un programme forgé en code machine qui s'arrête sur une erreur de la machine (un indice
hors du tableau, le tas plein) garde son message dans sa page du nemeton (« etat erreur », « erreur … ») ; le code de
sortie (1) et le message sur la sortie des erreurs ne changent pas ; le lancement suivant compte la mort (« morts 1 ») et
garde la preuve (« derniere_erreur … ») ; un programme qui finit bien dit toujours « etat fini ». Le Druide de
l'utilisateur (druide/utilisateur.vtx) la range dans son cube (fréquence 4106), la santé dit « mort sur … », et le
journal pour Claude la porte une seule fois."""
import os
import shutil
import subprocess
import sys
import tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(ICI)
LUGUS = os.path.join(R, "vtx-rs", "target", "release", "lugus")
ok = True


def dire(nom, bon, detail=""):
    global ok
    ok &= bon
    print(("OK   " if bon else "ÉCHEC ") + nom + ("" if bon else " : " + str(detail)[:400]))


def champ(page, cle):
    for l in page.splitlines():
        if l.startswith(cle + " "):
            return l[len(cle) + 1:]
    return ""


PROGS = {
    "indice": ("fonction lire(t, i) { retour t[i]; }\nfonction principal() {\n    soit t = [1, 2, 3];\n"
               "    afficher(\"avant\");\n    afficher(lire(t, 7));\n}\n",
               "un indice hors du tableau", "indice 7, tableau de 3"),
    "tas": ("fonction principal() {\n    soit t = [];\n    tantque 1 == 1 { ajouter(t, [1, 2, 3, 4, 5, 6, 7, 8]); }\n}\n",
            "le tas est plein", "ligne 3"),
    "deux": ("fonction principal() {\n    soit t = [1, 2, 3];\n    si nombre_arguments() > 0 { afficher(t[9]); }\n"
             "    afficher(\"bien\");\n}\n", "un indice hors du tableau", "indice 9, tableau de 3"),
}

if not sys.platform.startswith("linux"):
    print("la preuve d'une mort : seulement sous Linux (le code machine de Linux)")
    sys.exit(0)

d = tempfile.mkdtemp(prefix="vtx_mort_")
try:
    nem = os.path.join(d, "nem")
    os.makedirs(nem)
    env = dict(os.environ, VTX_NEMETON=nem, HOME=os.path.join(d, "maison"))
    os.makedirs(os.path.join(d, "maison", ".vercintorix", "cubes"))
    exe = {}
    for nom, (src, quoi, detail) in PROGS.items():
        p = os.path.join(d, nom + ".vtx")
        open(p, "w", encoding="utf-8").write(src)
        x = os.path.join(d, nom)
        r = subprocess.run([LUGUS, "forger", p, "--x64-linux", "--seul", "-o", x], capture_output=True, text=True, cwd=R)
        dire(f"{nom} : forgé en code machine", os.path.exists(x), r.stdout + r.stderr)
        exe[nom] = x
    for nom in ("indice", "tas"):
        src, quoi, detail = PROGS[nom]
        r = subprocess.run([exe[nom]], capture_output=True, text=True, env=env, cwd=d, timeout=120)
        dire(f"{nom} : code 1, le message inchangé (une seule fois)", r.returncode == 1 and r.stderr.count(quoi) == 1
             and detail in r.stderr, (r.returncode, r.stderr))
        pg = open(os.path.join(nem, nom + ".page"), encoding="utf-8").read()
        e = champ(pg, "erreur")
        dire(f"{nom} : la page dit « etat erreur » et garde la preuve", champ(pg, "etat") == "erreur" and quoi in e
             and detail in e and "\n" not in e, pg)
    # deux : mort, puis vivant : la mort comptée, la preuve gardée
    r = subprocess.run([exe["deux"], "x"], capture_output=True, text=True, env=env, cwd=d)
    r2 = subprocess.run([exe["deux"]], capture_output=True, text=True, env=env, cwd=d)
    pg = open(os.path.join(nem, "deux.page"), encoding="utf-8").read()
    dire("deux : le lancement suivant finit, compte la mort et garde la preuve",
         r.returncode == 1 and r2.returncode == 0 and r2.stdout.strip() == "bien" and champ(pg, "etat") == "fini"
         and champ(pg, "morts") == "1" and "indice 9, tableau de 3" in champ(pg, "derniere_erreur"), pg)
    # 0.942 : les lancements finis de suite depuis la mort ; encore une mort : on repart de zéro
    f0 = champ(pg, "finis")
    for _ in range(3):
        subprocess.run([exe["deux"]], capture_output=True, text=True, env=env, cwd=d)
    pg2 = open(os.path.join(nem, "deux.page"), encoding="utf-8").read()
    dire("deux : trois lancements de plus : « finis 3 », la mort toujours comptée", f0 == "0" and champ(pg2, "finis") == "3"
         and champ(pg2, "morts") == "1", (pg, pg2))
    # le Druide de l'utilisateur
    dc = os.path.join(d, "druide_cube")
    subprocess.run([LUGUS, "forger", os.path.join("druide", "utilisateur.vtx"), "--x64-linux", "--seul", "-o", dc],
                   capture_output=True, text=True, cwd=R)
    dire("le Druide de l'utilisateur : forgé", os.path.exists(dc))
    if os.path.exists(dc):
        sorties = []
        for _ in range(2):
            r = subprocess.run([dc], input=nem + "/\n", capture_output=True, text=True, env=env, cwd=R, timeout=900)
            sorties.append(r.stdout)
        sante = open(os.path.join(nem, "druide.sante"), encoding="utf-8").read()
        dire("la santé : « mort sur … » pour les deux qui restent morts ; « deux » a fini quatre fois depuis : guéri",
             all(f"faux {n} :" in sante for n in ("indice", "tas")) and "faux deux" not in sante
             and "vrai deux : guéri (4 lancements finis de suite" in sante and sante.count("mort sur « ") == 2, sante)
        jr = open(os.path.join(nem, "druide.journal"), encoding="utf-8").read()
        dire("le journal pour Claude : chaque preuve une fois, même après deux passages",
             all(jr.count(f"preuve : {n} est mort sur « ") == 1 for n in PROGS), jr)
        cub = os.path.join(d, "maison", ".vercintorix", "cubes")
        dire("le cube du Druide garde les preuves (fréquence 4106)",
             any("4106" in f for f in os.listdir(cub)), os.listdir(cub))
        dire("les pages des programmes : trois morts sur une erreur comptées",
             "0 morts sur une erreur" not in sorties[0] and "morts sur une erreur" in sorties[0], sorties[0])
finally:
    shutil.rmtree(d, ignore_errors=True)

print("la preuve d'une mort : tout est conforme" if ok else "la preuve d'une mort : ÉCHEC")
sys.exit(0 if ok else 1)
