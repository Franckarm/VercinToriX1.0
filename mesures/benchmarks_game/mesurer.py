#!/usr/bin/env python3
"""Le banc officiel (0.911) : cinq programmes du Computer Language Benchmarks Game (n-body, spectral-norm, mandelbrot,
fannkuch-redux, binary-trees), le même algorithme simple écrit en C, Rust, Java, Python et vtx, aux mêmes tailles
(réduites : le banc officiel est fait pour des machines entières ; ici n-body 100 000 pas, spectral-norm 200,
mandelbrot 400 × 400, fannkuch 9, binary-trees profondeur 14). Chaque programme est construit (non chronométré), puis
lancé R fois (Python une fois, Java trois) ; la médiane du temps réel, le démarrage du processus compris. Les sorties
doivent être les mêmes partout (sinon : écart). Les rapports sont au C de la même machine : les chiffres publiés par le
Benchmarks Game viennent de leur machine et de programmes optimisés à la main ; seuls des rapports se comparent.

    python3 mesures/benchmarks_game/mesurer.py [R] [VTX]     VTX : le vtx qui forge (par défaut vtx_neuf, ou vtx)
Ce qui manque (gcc, rustc, java) est laissé vide."""
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ICI = os.path.dirname(os.path.abspath(__file__))
R = int(sys.argv[1]) if len(sys.argv) > 1 else 5
VTX = sys.argv[2] if len(sys.argv) > 2 else (shutil.which("vtx_neuf") or shutil.which("vtx") or "vtx")
PROGS = [("nbody", "Nbody", "n-body (flottants)"), ("spectralnorm", "Spectralnorm", "spectral-norm (flottants)"),
         ("mandelbrot", "Mandelbrot", "mandelbrot (flottants)"), ("fannkuch", "Fannkuch", "fannkuch-redux (entiers)"),
         ("binarytrees", "Binarytrees", "binary-trees (mémoire)")]
T = tempfile.mkdtemp(prefix="banc-officiel-")
X = ".exe" if os.name == "nt" else ""
ENV = dict(os.environ, VTX_DRUIDE="non")
ENV.pop("JAVA_TOOL_OPTIONS", None)
ENV.pop("_JAVA_OPTIONS", None)


def construire(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, env=ENV, timeout=900).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def chrono(cmd, n, cwd=None):
    ts, sortie = [], None
    for _ in range(n):
        t0 = time.perf_counter()
        r = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=cwd)
        ts.append(time.perf_counter() - t0)
        sortie = r.stdout.strip()
    return statistics.median(ts), sortie


def main():
    jdir = os.path.join(T, "java")
    os.makedirs(jdir)
    java = shutil.which("javac") and construire(["javac", "-d", jdir] + [os.path.join(ICI, "java", j + ".java") for _, j, _ in PROGS])
    lignes = []
    print("%-28s %9s %9s %9s %9s %9s   %s" % ("", "C", "Rust", "vtx", "Java", "Python", "vtx / C"))
    for p, j, titre in PROGS:
        cas = {}
        if shutil.which("gcc") and construire(["gcc", "-O2", "-o", os.path.join(T, p + ".c" + X), os.path.join(ICI, p + ".c"), "-lm"]):
            cas["C"] = ([os.path.join(T, p + ".c" + X)], R, None)
        if shutil.which("rustc") and construire(["rustc", "-O", "-o", os.path.join(T, p + ".rs" + X), os.path.join(ICI, p + ".rs")]):
            cas["Rust"] = ([os.path.join(T, p + ".rs" + X)], R, None)
        if construire([VTX, "forger", os.path.join(ICI, p + ".vtx"), "-o", os.path.join(T, p + ".v" + X)]):
            cas["vtx"] = ([os.path.join(T, p + ".v" + X)], R, None)
        if java:
            cas["Java"] = (["java", j], 3, jdir)
        cas["Python"] = ([sys.executable, os.path.join(ICI, p + ".py")], 1, None)
        t, s = {}, {}
        for nom, (cmd, n, cwd) in cas.items():
            t[nom], s[nom] = chrono(cmd, n, cwd)
        ref = s.get("C") or s.get("Python")
        ecarts = [nom for nom in s if s[nom] != ref]
        f = lambda nom: ("%8.3fs" % t[nom]) if nom in t else "        -"
        rap = ("×%.1f" % (t["vtx"] / t["C"])) if "vtx" in t and "C" in t else "-"
        print("%-28s %s %s %s %s %s   %s%s" % (titre, f("C"), f("Rust"), f("vtx"), f("Java"), f("Python"), rap,
                                              ("   ÉCART : " + ", ".join(ecarts)) if ecarts else ""))
        lignes.append((p, t, ecarts))
    shutil.rmtree(T, ignore_errors=True)
    if any(e for _, _, e in lignes):
        sys.exit(1)


if __name__ == "__main__":
    main()
