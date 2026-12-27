#!/usr/bin/env python3
"""0.956 : Sucellos 1.0 (sucellos/su.vtx), la boîte à outils des fenêtres. La vitrine, sans fenêtre : ses six planches, reconnues à leur empreinte ; les
gestes écrits d'avance (su.jouer) : un bouton, un champ, un menu, une question, une liste ; l'éditeur (page.vtx) : écrire, défaire, refaire, choisir ;
un module partagé (page.vtx et le programme importent le même su.vtx).

    python3 tests/test_sucellos.py [--images DOSSIER]"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [racine, ici]
import outil  # noqa: E402

VTX = outil.outil()
IMAGES = sys.argv[sys.argv.index("--images") + 1] if "--images" in sys.argv else None
D = tempfile.mkdtemp(prefix="sucellos-")
ENV = dict(os.environ, VTX_DRUIDE="non")
echecs = []


def dire(ok, nom, detail=""):
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok or not detail else " : " + str(detail)[:900]), flush=True)
    if not ok:
        echecs.append(nom)


def lancer(*a):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=D, env=ENV, timeout=300)
    return r.returncode, r.stdout + r.stderr


EXE = ".exe" if os.name == "nt" else ""
vitrine = os.path.join(D, "vitrine" + EXE)
c, s = lancer(VTX, "forger", os.path.join(racine, "sucellos", "vitrine.vtx"), "-o", vitrine)
dire(c == 0, "la vitrine, forgée", s)
EMPREINTES = ["7203741a73681070", "0136541f09a6c338", "840db054faa29b9c", "97213c21e237c5d5", "f507e6abaef029e1", "0101bcf06c6b2f97"]
for k, attendue in enumerate(EMPREINTES):
    nom = "p%d.ppm" % (k + 1)
    lancer(vitrine, "photo", nom, str(k + 1))
    p = os.path.join(D, nom)
    b = open(p, "rb").read() if os.path.exists(p) else b""
    e = hashlib.sha256(b).hexdigest()[:16]
    dire(e == attendue, "la vitrine, planche %d : l'image attendue" % (k + 1), e)
    if IMAGES and b:
        os.makedirs(IMAGES, exist_ok=True)
        shutil.copy(p, IMAGES)

open(os.path.join(D, "g.vtx"), "w", encoding="utf-8").write("""importer "RACINE/sucellos/su.vtx" comme su;
importer "RACINE/sucellos/page.vtx" comme pg;
structure Etat { n, t: texte, m, q, l, demande }
fonction voir(u: su.Su, e: Etat) {
    soit p = su.page(u);
    si su.bouton(u, su.case_(10, 10, 100, 30), "Compter") { e.n += 1; }
    e.t = su.champ(u, su.case_(10, 60, 200, 36), e.t, "écris");
    soit m = su.menus(u, su.case_(300, 10, 200, 38), ["Fichier|Ouvrir|Fermer"]); si m != 0 { e.m = m; }
    e.l = su.liste(u, su.case_(10, 120, 200, 120), ["un", "deux", "trois"], e.l);
    si e.demande { soit r = su.question(u, "Oui ?", "vraiment", ["non", "oui"]); si r != 0 { e.q = r; e.demande = 0; } }
}
fonction image(u: su.Su, e: Etat, x, y, b, t: entier[]) { su.jouer(u, x, y, b, t, 0); voir(u, e); su.montrer(u); }
fonction clic(u: su.Su, e: Etat, x, y) { image(u, e, x, y, 0, []); image(u, e, x, y, 1, []); image(u, e, x, y, 0, []); }
fonction principal() {
    soit u = su.ouvrir("essai", 640, 400); u.muette = 1;
    soit e = Etat { t: "", l: 0 };
    clic(u, e, 50, 20); clic(u, e, 50, 20); clic(u, e, 400, 300);
    afficher("compté", e.n);
    clic(u, e, 50, 78); image(u, e, 50, 78, 0, ['a', 'é', 'b']); image(u, e, 50, 78, 0, [8]);
    afficher("champ", e.t);
    clic(u, e, 330, 26); clic(u, e, 330, 90);
    afficher("menu", e.m);
    clic(u, e, 60, 172);
    afficher("liste", e.l);
    e.demande = 1; image(u, e, 0, 0, 0, []); image(u, e, 0, 0, 0, [13]); image(u, e, 0, 0, 0, []);
    afficher("question", e.q);
    // l'éditeur : le même su
    soit p = pg.neuve("un\\\\ndeux\\\\n"); soit c = su.case_(0, 0, 600, 380);
    u.foyer = su.id_(c);
    pour w dans [65571, ' ', 'x', 13, 'y'] { su.jouer(u, 0, 0, 0, [w], 0); pg.montrer(u, c, p); su.montrer(u); }
    afficher(remplacer(pg.le_texte(p), "\\\\n", "/"));
    pg.defaire(p); pg.defaire(p); afficher(remplacer(pg.le_texte(p), "\\\\n", "/"));
    pg.refaire(p); afficher(remplacer(pg.le_texte(p), "\\\\n", "/"));
    afficher("largeur", su.largeur("Sucellos", 1) > 40, u.l);
}
""".replace("RACINE", racine.replace("\\", "/")).replace("\\\\", "\\"))
c, s = lancer(VTX, "g.vtx")
dire(s.splitlines() == ["compté 2", "champ aé", "menu 102", "liste 1", "question 2", "un x/y/deux/", "un x/deux/", "un x//deux/", "largeur 1 640"], "les pièces rendent ce qu'on en a fait", s)
shutil.rmtree(D, ignore_errors=True)
print("Sucellos : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
sys.exit(1 if echecs else 0)
