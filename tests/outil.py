"""0.939 : l'outil vtx (vtxc/vtx.vtx) en code machine, pour les essais : forgé une fois par la machine Rust (deux minutes),
gardé au nom de ses sources ; les essais suivants le reprennent (verifier.py vide son dossier après chaque étape : VTX_OUTIL_DIR).

    from outil import outil
    vtx = outil()"""
import hashlib
import os
import subprocess
import tempfile

racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = ".exe" if os.name == "nt" else ""
SOURCES = ("vtxc/vtx.vtx", "vtxc/vtxc128.vtx", "vtxc/pourquoi.vtx", "vtxc/epreuves.vtx",
           "chimie/adn_lecteur.vtx", "lugus/lugus.vtx", "druide/voir.vtx", "druide/passeur.vtx", "druide/dictionnaire.vtx", "vtx-rs/vtxc128.mots")


def outil():
    h = hashlib.sha256()
    for f in SOURCES:
        h.update(open(os.path.join(racine, *f.split("/")), "rb").read())
    d = os.path.join(os.environ.get("VTX_OUTIL_DIR") or tempfile.gettempdir(), "vtx-outil-" + h.hexdigest()[:16])
    exe = os.path.join(d, "vtx" + EXT)
    if not os.path.exists(exe):
        os.makedirs(d, exist_ok=True)
        neuf = os.path.join(d, f"neuf-{os.getpid()}" + EXT)
        r = subprocess.run([os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXT), "forger",
                            os.path.join(racine, "vtxc", "vtx.vtx"), "--x64", "--seul", "-o", neuf],
                           capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, VTX_DRUIDE="non"))
        if not os.path.exists(neuf):
            raise SystemExit("l'outil vtx n'a pas été forgé : " + (r.stdout + r.stderr)[-800:])
        os.replace(neuf, exe)
    return exe


if __name__ == "__main__":
    print(outil())
