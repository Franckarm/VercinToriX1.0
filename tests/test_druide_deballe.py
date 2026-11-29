# 0.859i : le Druide et le déballage du code machine : la forge range le relevé (PROG.deballe), lit l'ARN du Druide
# (« deballer MOL 0 » : les routines à la place des doubles, le même résultat) ; « lugus chronometrer » range le temps ;
# le Druide mute un gène à la fois et le juge par paires (parent, variante), comme pour Ésus.
import os, shutil, subprocess, sys, tempfile
ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
WIN = os.name == "nt"
LUGUS = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if WIN else ""))
d = tempfile.mkdtemp()
echecs = 0


def verifier(nom, ok, detail=""):
    global echecs
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok else " : " + str(detail)[:600]))
    if not ok:
        echecs += 1


PROG = """dunon;
fonction lourde(n): flottant {
    soit x = 0.5;
    soit y = 0.25;
    pour j dans 0..3 {
        pour i dans 0..n {
            soit t = x * y + 0.125;
            y = x - y * 0.5;
            x = t;
        }
    }
    retour x + y;
}
fonction legere(a: flottant): flottant { retour a * 2.0 + 1.0; }
fonction principal() {
    soit s = lourde(100000);
    sortie(bits(s));
    sortie(bits(legere(s)));
}
"""
os.makedirs(os.path.join(d, "druide"))
shutil.copy(os.path.join(racine, "druide", "druide.vtx"), os.path.join(d, "druide"))
os.makedirs(os.path.join(d, "bibliotheque"))
shutil.copy(os.path.join(racine, "bibliotheque", "codon.vtx"), os.path.join(d, "bibliotheque"))
p = os.path.join(d, "essai_deb.vtx")
open(p, "w", encoding="utf-8").write(PROG)
exe = os.path.join(d, "essai_deb" + (".exe" if WIN else ""))
base = os.path.join(d, "essai_deb")
attendu = subprocess.run([LUGUS, p], capture_output=True, text=True).stdout
sorties, etats, arns = [], [], []
for g in range(8):
    r = subprocess.run([LUGUS, "forger", p, "--x64", "--seul", "-o", exe], capture_output=True, text=True)
    releve = open(base + ".deballe", encoding="utf-8").read() if os.path.exists(base + ".deballe") else ""
    etats.append({l.split()[1]: l.split()[4] for l in releve.splitlines() if l.startswith("deballer ")})
    sorties.append(subprocess.run([exe], capture_output=True, text=True).stdout)
    subprocess.run([LUGUS, "chronometrer", exe, "3"], capture_output=True, text=True)
    r = subprocess.run([LUGUS, os.path.join(d, "druide", "druide.vtx")], input=base + ".deballe\n", capture_output=True, text=True)
    arns.append(open(base + ".arn", encoding="utf-8").read() if os.path.exists(base + ".arn") else "")
verifier("le relevé : les deux molécules qui ont des flottants à déballer, connectées d'abord",
         etats[0] == {"lourde": "1", "legere": "1"}, etats[0])
verifier("toutes les variantes donnent le résultat de Lugus (le déballage est exact)", all(s == attendu for s in sorties),
         sorties)
verifier("le Druide essaie d'abord de déconnecter la molécule lourde (son ARN), la forge l'entend",
         "deballer lourde 0" in arns[0] and etats[1].get("lourde") == "0", (arns[0], etats[1]))
verifier("la molécule légère (moins de 2 % du poids) n'est pas mise à l'épreuve",
         all("deballer legere 0" not in a for a in arns), arns)
carnet = open(base + ".druide-x64", encoding="utf-8").read() if os.path.exists(base + ".druide-x64") else ""
verifier("les doubles sont plus rapides : la mutation est rejetée, le déballage reste connecté",
         "est rejetée" in open(base + ".druide-x64", encoding="utf-8").read() or any("rejetée" in a for a in arns)
         or "jugé : la mutation rejetée" in carnet, carnet)
verifier("à la fin, l'ARN ne déconnecte plus rien", "deballer lourde 0" not in arns[-1], arns[-1])
shutil.rmtree(d, ignore_errors=True)
print("le Druide et le déballage : " + ("tout est conforme" if echecs == 0 else "%d échec(s)" % echecs))
sys.exit(1 if echecs else 0)
