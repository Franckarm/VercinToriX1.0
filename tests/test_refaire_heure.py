#!/usr/bin/env python3
"""0.942 : « vtx refaire » (un ADN abîmé au-delà de ses témoins, refait depuis son texte s'il est vrai) ; l'heure locale (le fuseau du
système, l'heure d'été) ; « soit s = 0; » puis un texte."""
import datetime
import os
import random
import shutil
import subprocess
import sys
import tempfile
ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path.insert(0, ici)
sys.path.insert(0, racine)
from outil import outil  # noqa: E402
V = outil()
echecs = []
D = tempfile.mkdtemp(prefix="refaire-")
ENV = dict(os.environ, VTX_DRUIDE="non")


def verifier(nom, bon, detail=""):
    print(("OK   " if bon else "ÉCHEC ") + nom)
    if not bon:
        echecs.append(nom)
        print("      " + str(detail)[:1500])


def vtx(*args, env=None):
    r = subprocess.run([V] + list(args), capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=D,
                       env=dict(ENV, **(env or {})))
    return r.returncode, r.stdout + r.stderr


# ---- refaire
shutil.copy(os.path.join(racine, "exemples128", "roue.vtx"), D)
c, t = vtx("ranger", os.path.join(racine, "exemples128", "roue.vtx"), "roue.adn")
verifier("l'ADN de roue.vtx, qui importe un module", c == 0, t)
brin = open(os.path.join(D, "roue.adn"), encoding="utf-8", newline="").read()
lignes = brin.split("\n")
mots = lignes[2].split(",")


def ecrire(nom, texte):
    open(os.path.join(D, nom), "w", encoding="utf-8", newline="").write(texte)


rnd = random.Random(942)
q = mots[:]
for i in range(200, 500):
    q[i] = str(rnd.getrandbits(128))
abime = "\n".join(lignes[:2] + [",".join(q)] + lignes[3:])
ecrire("abime.adn", abime)
ecrire("coupe.adn", "\n".join(lignes[:2] + [",".join(mots[:900])] + lignes[3:]))
i = abime.index("GU source")
i = abime.index("\n", i) + 3
ecrire("texte.adn", abime[:i] + ("x" if abime[i] != "x" else "y") + abime[i + 1:])
c, t = vtx("refaire", "roue.adn")
verifier("un ADN vrai : rien à refaire", c == 0 and "il n'y a rien à refaire" in t and not os.path.exists(os.path.join(D, "roue-refait.adn")), t)
c, t = vtx("abime.adn", "70")
verifier("trois cents mots changés : au-delà des témoins, il ne se lance pas", c != 0 and "variable" in t, t)
for n in ("abime", "coupe"):
    avant = open(os.path.join(D, n + ".adn"), "rb").read()
    c, t = vtx("refaire", n + ".adn")
    neuf = os.path.join(D, n + "-refait.adn")
    verifier(f"{n}.adn refait : le même, octet pour octet, que l'ADN d'origine", c == 0 and os.path.exists(neuf)
             and open(neuf, "rb").read() == open(os.path.join(D, "roue.adn"), "rb").read(), t)
    verifier(f"{n}.adn : son texte rendu aussi, et l'ancien brin gardé tel quel",
             open(os.path.join(D, n + "-refait.vtx"), encoding="utf-8").read().split() ==
             open(os.path.join(D, "roue.vtx"), encoding="utf-8").read().split() and open(os.path.join(D, n + ".adn"), "rb").read() == avant, t)
c, t = vtx("abime-refait.adn", "70")
verifier("l'ADN refait se lance", c == 0 and "2.199" in t, t)
c, t = vtx("refaire", "texte.adn")
verifier("le texte touché aussi : rien n'est refait", c == 1 and "a été touché aussi" in t and
         not os.path.exists(os.path.join(D, "texte-refait.adn")), t)
c, t = vtx("refaire", "abime.adn", "abime.adn")
verifier("l'ancien brin ne s'écrase pas", c == 1 and "la preuve" in t and
         open(os.path.join(D, "abime.adn"), encoding="utf-8", newline="").read() == abime, t)

# ---- l'heure locale
ecrire("h.vtx", """fonction principal() {
    soit d = decalage_local();
    afficher(d, heure_locale() - maintenant() - d < 2, longueur(environnement("VTX_ESSAI_942")), environnement("RIEN_DE_TEL"));
}
""")
if os.name != "nt":
    from zoneinfo import ZoneInfo
    from datetime import timezone
    for z in ("Europe/Paris", "America/New_York", "Asia/Kolkata", "UTC"):
        if not os.path.exists("/usr/share/zoneinfo/" + z):
            continue
        c, t = vtx("h.vtx", env={"TZ": z, "VTX_ESSAI_942": "gergovie"})
        att = int(datetime.datetime.now(ZoneInfo(z)).utcoffset().total_seconds())
        verifier(f"decalage_local(), TZ={z} : {att} ; une variable du système", c == 0 and t.split()[:3] == [str(att), "1", "8"], t)
    # des moments pris partout, et juste autour des changements d'heure, contre la bibliothèque de Python
    zones = [z for z in ("Europe/Paris", "America/New_York", "America/Sao_Paulo", "Australia/Sydney", "Asia/Kathmandu", "Africa/Casablanca",
                         "Europe/Dublin", "America/St_Johns", "Asia/Tehran", "Pacific/Chatham") if os.path.exists("/usr/share/zoneinfo/" + z)]
    moments = [rnd.randrange(0, 3_500_000_000) for _ in range(40)]
    for a in (1985, 2003, 2026, 2027, 2038, 2050):
        for m, j in ((3, 25), (3, 31), (10, 25), (11, 1), (4, 1)):
            s = int(datetime.datetime(a, m, j, tzinfo=timezone.utc).timestamp())
            moments += [s, s + 3599, s + 3600, s + 25200]
    if zones:
        for z in zones:
            liste = ", ".join(str(m) for m in moments)
            ecrire("z.vtx", f'fonction principal() {{\n    soit t = [{liste}];\n    pour s dans t {{ sortie(__fuseau_de("{z}", s)); }}\n}}\n')
            c, t = vtx("z.vtx")
            eu = [int(x) for x in t.replace(",", " ").split() if x.lstrip("-").isdigit()]
            att = [int(datetime.datetime.fromtimestamp(m, ZoneInfo(z)).utcoffset().total_seconds()) for m in moments]
            eu = [x - (1 << 128) if x >= 1 << 127 else x for x in eu]
            mal = [(m, x, y) for m, x, y in zip(moments, eu, att) if x != y]
            verifier(f"{z} : {len(moments)} moments, comme Python", len(eu) == len(att) and not mal, (mal[:5], t[:300]))
    for r, s, att in (("CET-1CEST,M3.5.0,M10.5.0/3", 1782000000, 7200), ("CET-1CEST,M3.5.0,M10.5.0/3", 1798000000, 3600),
                      ("<-03>3", 1782000000, -10800), ("AEST-10AEDT,M10.1.0,M4.1.0/3", 1798000000, 39600),
                      ("IST-5:30", 1782000000, 19800), ("EST5EDT,J60,J300", 1782000000, -14400), ("UTC0", 5, 0)):
        ecrire("r.vtx", f'fonction principal() {{ afficher(__fuseau_de("{r}", {s})); }}\n')
        c, t = vtx("r.vtx")
        verifier(f"la règle {r} au moment {s} : {att}", t.strip() == str(att), t)
else:
    import time
    c, t = vtx("h.vtx", env={"VTX_ESSAI_942": "gergovie"})
    verifier("decalage_local() : comme Windows le dit", c == 0 and t.split()[:3] == [str(time.localtime().tm_gmtoff), "1", "8"], t)

# ---- un zéro, puis un texte
import vtx128  # noqa: E402
SRC = """fonction dire(k) {
    soit s = 0;
    soit n = 0;
    si k > 1 { s = "abc"; n = 3; }
    si s == "ab" + "c" { afficher("c'est abc"); }
    afficher(s, n);
}
fonction principal() {
    dire(2);
    dire(0);
}
"""
ecrire("s.vtx", SRC)
c, t = vtx("s.vtx")
verifier("soit s = 0; puis s = \"abc\"; : un texte, nul avant", c == 0 and t.split("\n")[:3] == ["c'est abc", "abc 3", "nul 0"], t)
c, t = vtx("compiler", "s.vtx", "s.mots")
verifier("les mêmes mots par les deux compilateurs", c == 0 and
         [int(x) for x in open(os.path.join(D, "s.mots")).read().split(";")[0].split(",")] == list(vtx128.assembler(vtx128.compiler(SRC), True)[0]), t)
shutil.rmtree(D, ignore_errors=True)
print("refaire, l'heure, un zéro puis un texte : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
sys.exit(1 if echecs else 0)
