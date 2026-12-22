#!/usr/bin/env python3
"""La provenance (docs/vtx-reactions.md, étape 5) : « lugus pourquoi » (0.851 : un seul compilateur ; vtxc128 avec la
trace, puis vtx-rs/src/provenance.rs) remonte chaque liaison jusqu'aux constantes et
aux entrées, avec sa dernière valeur, son unité, le nombre de réactions (et, pour un atome à souvenir, combien de fois
il a vraiment réagi), et dit quand une branche n'a pas réagi. Compilée sans provenance, une réaction garde ses mots.

    python3 tests/test_provenance.py"""
import os
import subprocess
import sys

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path.insert(0, racine)
import shutil  # noqa: E402
import tempfile  # noqa: E402

echecs = []


def verifier(nom, ok, detail=""):
    print(("OK   " if ok else "ÉCHEC ") + nom + ("" if ok or not detail else " : " + detail), flush=True)
    if not ok:
        echecs.append(nom)


LUGUS = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))
TEMOIN = os.environ.get("VTX_TEMOIN") == "1"


def pourquoi(fichier, *args):
    r = subprocess.run([LUGUS, "pourquoi", fichier] + list(args), capture_output=True, text=True, encoding="utf-8")
    return r.stdout + r.stderr


def pourquoi_py(fichier, *args):
    """le témoin (la machine Python), à la main seulement"""
    r = subprocess.run([sys.executable, os.path.join(racine, "vtx128.py"), "pourquoi", fichier] + list(args),
                       capture_output=True, text=True, encoding="utf-8")
    return r.stdout + r.stderr


def mots(src, provenance):
    """les mots de src par vtxc128 (le compilateur embarqué), avec ou sans la trace de la provenance"""
    d = tempfile.mkdtemp(prefix="provenance-")
    shutil.copy(os.path.join(racine, "vtx-rs", "vtxc128.mots"), os.path.join(d, "c.mots"))
    open(os.path.join(d, "source.vtx"), "w", encoding="utf-8").write(src)
    subprocess.run([LUGUS, "lancer", os.path.join(d, "c.mots"), "0", "1", "1", "0", "0", str(int(provenance))],
                   capture_output=True, cwd=d)
    cm = os.path.join(d, "code.mots")
    m = [int(x) for x in open(cm).read().split(";")[0].split(",") if x] if os.path.exists(cm) else None
    shutil.rmtree(d, ignore_errors=True)
    return m


ex = lambda f: os.path.join(racine, "exemples128", f)  # noqa: E731
t = pourquoi(ex("panel.vtx"))
lignes = [l.strip() for l in t.splitlines()]
verifier("le panel : r2 = 42 vient du pont, de la garde, du rendez-vous, du produit de 6 et 7",
         any(l.startswith("r2 = 42   ← rangement : pont r vers @2[0]") for l in lignes)
         and any(l.startswith("p = 42   ← produit : a × b") for l in lignes)
         and any(l.startswith("a = 6   ← six : 6") for l in lignes) and "[vu plus haut]" in t, t)
t = pourquoi(ex("chute.vtx"))
verifier("la chute : les valeurs avec leurs unités (t en s, g en m/s², 2 km = 2000 m)",
         "t = 2.01927510938461 s   ← racine(carre)" in t and "g = 9.81 m/s²   ← une entrée de la réaction chute" in t
         and "aller = 2000 m   ← 2 km" in t, t)
t = pourquoi(ex("scene_incrementale.vtx"), "scene.fond")
verifier("la scène : le souvenir du décor a réagi 6 fois sur 60 appels", "souvenir : réagi 6 fois sur 60 appels" in t, t)
src = os.path.join(racine, "tests", "_provenance_si.vtx")
open(src, "w", encoding="utf-8").write("""reaction garde(x: flottant) -> r: flottant {
    = x × 3.0                      -> t
    = si t > 10.0 alors t - 10.0   -> r
}
fonction principal() { afficher(garde(2.0)); }
""")
t = pourquoi(src)
os.remove(src)
verifier("une branche qui n'a pas réagi : « porte faux », avec la valeur calculée",
         "r porte faux (sa branche n'a pas réagi" in t and "t = 6   ← x × 3.0" in t, t)
panel = open(ex("panel.vtx"), encoding="utf-8").read()
avant, avec = mots(panel, False), mots(panel, True)
verifier("sans la provenance, les mêmes mots ; avec, la trace en plus", avant is not None and mots(panel, False) == avant
         and avec is not None and len(avec) > len(avant), f"{len(avant or [])} / {len(avec or [])}")
if TEMOIN:
    # le témoin : le même arbre que vtx128.py, unités comprises (à la main seulement : VTX_TEMOIN=1)
    for f in ("panel.vtx", "scene_incrementale.vtx", "chute.vtx"):
        rs = pourquoi(ex(f)).strip()
        py = pourquoi_py(ex(f)).strip()
        verifier(f"le témoin : lugus pourquoi {f}, le même arbre que vtx128.py", rs == py, "\n".join(
            f"{a!r} / {b!r}" for a, b in zip(py.splitlines(), rs.splitlines()) if a != b)[:600])
# 0.940 : « vtx pourquoi » (vtxc/pourquoi.vtx), l'outil sans Rust : les mêmes phrases, lues dans l'état de Lugus écrit en vtx
sys.path.insert(0, ici)
from outil import outil  # noqa: E402
V = outil()


def pourquoi_vtx(fichier, *args):
    r = subprocess.run([V, "pourquoi", fichier] + list(args), capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, VTX_DRUIDE="non"))
    return r.returncode, r.stdout + r.stderr


egales = lambda x, y: [l.rstrip() for l in x.strip().splitlines()] == [l.rstrip() for l in y.strip().splitlines()]  # noqa: E731
for f, args in (("panel.vtx", ()), ("chute.vtx", ()), ("chute.vtx", ("aller",)), ("scene_incrementale.vtx", ("scene.fond",)),
                ("reparer.vtx", ()), ("cascade.vtx", ())):
    if not os.path.exists(ex(f)):
        continue
    code, t = pourquoi_vtx(ex(f), *args)
    m = pourquoi(ex(f), *args)
    verifier(f"vtx pourquoi {f} {' '.join(args)} : l'arbre de la machine Rust", egales(t, m), "\n".join(
        f"{a!r} / {b!r}" for a, b in zip(t.splitlines(), m.splitlines()) if a != b)[:600] or t[:300])
src = os.path.join(tempfile.mkdtemp(prefix="pourquoi-"), "deux.vtx")
open(src, "w", encoding="utf-8").write("""reaction ecart(a, b) -> s {
    = [a, b, 0 - a]    -> t
    = a - b            -> d
    = d + t[1]         -> s
}
fonction principal() { afficher(ecart(3, 10)); }
""")
code, t = pourquoi_vtx(src)
verifier("vtx pourquoi : un nombre négatif se lit -7, un tableau montre ses cases", "d = -7   ← a - b" in t and "[3, 10, -3]" in t, t)
code, t = pourquoi_vtx(ex("bonjour128.vtx"))
verifier("0.942 : vtx pourquoi d'un programme sans réaction : tout le code (tests/test_pourquoi_tout.py)", code == 0 and "montre «" in t, t)
shutil.rmtree(os.path.dirname(src), ignore_errors=True)
print("provenance : " + ("tout est conforme" if not echecs else f"{len(echecs)} échec(s)"))
sys.exit(1 if echecs else 0)
