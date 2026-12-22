"""0.938 : la ligne juste dans un programme à modules : un t[i] hors du tableau dit la ligne dans SON fichier et le
module, par la machine Python, la machine Rust et le code machine ; les deux compilateurs donnent les mêmes mots (un
module importé deux fois, un module « comme », des modules emboîtés) ; une erreur de compilation après un importer dit
aussi la ligne du fichier."""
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
    print(("OK   " if bon else "ÉCHEC ") + nom + ("" if bon else " : " + str(detail)[:500]))


FICHIERS = {
    "a.vtx": "// a\nfonction fa(t, i) {\n    retour t[i];\n}\n",
    "b.vtx": '// b\nimporter "a.vtx";\nfonction fb(t, i) {\n    retour fa(t, i) + t[i];\n}\n',
    "c.vtx": "// c\nfonction fc(t, i) {\n\n\n    retour t[i];\n}\n",
}
B = 'importer "b.vtx";\nimporter "a.vtx";\nimporter "c.vtx";\n'
P = "fonction principal() {\n    soit t = [1, 2];\n    afficher(%s);\n}\n"
CAS = [  # (nom, programme, fichier, ligne, numéro du module)
    ("juste", B + P % "fb(t, 1) + fc(t, 0)", None, 0, 0),
    ("dans a (importé par b)", B + P % "fa(t, 9)", "a.vtx", 3, 2),
    ("dans b, après son importer", B + P % "fb(t, 1) + fc(t, 9)", "c.vtx", 5, 3),
    ("dans le programme, après trois importer", B + P % "t[9]", "", 6, 0),
    ("dans c, module comme", 'importer "c.vtx" comme m;\n' + P % "m.fc(t, 9)", "c.vtx", 5, 1),
    ("après un module comme", 'importer "c.vtx" comme m;\nimporter "a.vtx";\n' + P % "m.fc(t, 1) + fa(t, 9)", "a.vtx", 3, 2),
]
with tempfile.TemporaryDirectory() as d:
    for f, t in FICHIERS.items():
        open(os.path.join(d, f), "w", encoding="utf-8").write(t)
    p, x = os.path.join(d, "p.vtx"), os.path.join(d, "p.x")
    for nom, src, fichier, ligne, module in CAS:
        open(p, "w", encoding="utf-8").write(src)
        mots, _ = vtx128.assembler(vtx128.compiler(src, dossier=d), True)
        subprocess.run([LUGUS, "compiler", p, p + ".mots"], capture_output=True)
        ml = [int(v) for v in open(p + ".mots").read().split(";")[0].split(",") if v]
        dire(nom + " : les mêmes mots", mots == ml)
        ru = subprocess.run([LUGUS, p], capture_output=True, text=True)
        py = subprocess.run([sys.executable, os.path.join(R, "vtx128.py"), "run", p], capture_output=True, text=True)
        if fichier is None:
            dire(nom + " : sans erreur", ru.returncode == 0 and py.returncode == 0, ru.stderr + py.stderr)
            continue
        dire(nom + " : la machine Rust", f"ligne {ligne}{f' du module {module}' if module else ''} : t[9]" in ru.stdout + ru.stderr, ru.stderr)
        dire(nom + " : la machine Python", f"ligne {ligne}{f' de {fichier}' if fichier else ''} : t[9]" in py.stderr, py.stderr)
        if sys.platform.startswith("linux"):
            subprocess.run([LUGUS, "forger", p, "--x64-linux", "--seul", "-o", x], capture_output=True)
            r = subprocess.run([x], capture_output=True, text=True, env=dict(os.environ, VTX_DRUIDE="non"))
            dire(nom + " : le code machine", f"ligne {ligne}{f' de {fichier}' if fichier else ''}\n" in r.stderr, r.stderr)
    # une erreur de compilation dans le programme, après les importer
    src = B + "fonction principal() {\n    soit x = 1;\n    y = 2;\n}\n"
    open(p, "w", encoding="utf-8").write(src)
    try:
        vtx128.compiler(src, dossier=d)
        dit = ""
    except vtx128.VtxError as e:
        dit = str(e)
    r = subprocess.run([LUGUS, "compiler", p, p + ".mots"], capture_output=True, text=True)
    dire("une erreur de compilation après trois importer : ligne 6", dit.startswith("ligne 6 ") and "ligne 6 " in r.stdout + r.stderr, (dit, r.stdout + r.stderr))
r = subprocess.run([sys.executable, os.path.join(R, "outils", "memes_mots128.py"), "druide/utilisateur.vtx"], capture_output=True, text=True, cwd=R)
dire("le Druide de l'utilisateur (douze modules) : les mêmes mots", "MEMES" in r.stdout, r.stdout[:200])
print("les lignes des modules : tout est conforme" if ok else "les lignes des modules : ÉCHEC")
sys.exit(0 if ok else 1)
