"""0.939 : les deux compilateurs (vtx128.py et vtxc128) donnent les mêmes mots, partout : chaque programme du dépôt qui a
un « principal », puis les mêmes avec « dunon; » en tête, et des cas choisis (les flottants de 64 bits de « dunon; »,
les noms qui ne diffèrent que par la casse ou par « _fin », « tracer; », « taranis; »). Un programme refusé doit l'être
par les deux.
    python3 tests/test_memes_mots_partout.py [--rapide] [FICHIER.vtx…]"""
import concurrent.futures as cf
import os
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(ici)
sys.path.insert(0, R)
LUGUS = os.path.join(R, "vtx-rs", "target", "release", "lugus" + (".exe" if os.name == "nt" else ""))

CAS = {
    "un tableau de flottants, dunon": "dunon;\nfonction principal() { soit t: flottant[] = [1, 2.5, -3, -0.5]; t[1] = 3.5; ajouter(t, 7); "
        "afficher(t[0], somme(t), indice(t, 7.0), contient(t, -3), retirer(t)); trier(t); pour x: flottant dans t { afficher(x); } }",
    "un tableau de flottants, 128": "fonction principal() { soit t: flottant[] = [1, 2.5, -3, -0.5]; t[1] = 3.5; ajouter(t, 7); "
        "afficher(t[0], somme(t), indice(t, 7.0), contient(t, -3), retirer(t)); trier(t); pour x: flottant dans t { afficher(x); } }",
    "tableau(n) de flottants à zéro, dunon": "dunon;\nfonction principal() { soit t: flottant[] = tableau(5); t[2] = pi(); "
        "afficher(t[2] + t[0], flottant(3) / 2, racine(2.0), sinus(1.5)); }",
    "structures et flottants, dunon": "dunon;\nstructure P { x: flottant, n, l: flottant[] }\nfonction f(p: P, k: flottant): flottant "
        "{ retour p.x * k + p.l[1]; }\nfonction principal() { soit p = P { x: 1.5, n: 3, l: [1, 2.25] }; p.l[0] = 9; afficher(f(p, 2.0), p.l[0]); }",
    "un tableau qui commence par un flottant_64": "fonction principal() { soit t = [1.5D, 2]; afficher(t[0], t[1]); }",
    "dunon après un commentaire": "// un mot\n\n  // un autre\ndunon ;\nfonction principal() { soit x = 1.5; afficher(x * 2.0, 0.1 + 0.2); }",
    "la casse et _fin": "fonction aa() { retour 1; }\nfonction AA() { retour 2; }\nfonction bb(n) { si n > 3 { retour 5; } retour n + aa() * 100; }\n"
        "fonction bb_fin(n) { retour 9; }\nfonction principal() { soit g = AA; afficher(aa(), AA(), bb(1), bb(7), bb_fin(2), g()); }",
    "tracer": "tracer;\nstructure P { x, s: P }\nfonction lire(t, k) { retour t[k]; }\nfonction ch(p: P) { retour p.s.x; }\n"
        "fonction principal() { essayer { afficher(lire([1, 2], 7)); } sinon (e) { afficher(e, trace_erreur()); }\n"
        "soit q = P { x: 4 }; essayer { q.s.x = 3; } sinon (e2) { afficher(e2); }\nessayer { afficher(ch(q)); } sinon (e3) { afficher(e3); }\n"
        "soit t = [[1, 2], [3]]; tantque t[0][1] > 1 { t[0][1] = t[0][1] - 1; } si t[1][0] == 3 { afficher(t[1][0]); } afficher(t[1][4]); }",
    "taranis": "dunon;\ntaranis;\ntableau A[4096] @2[0];\nfonction principal() { pour i dans 0..4096 en segments { A[i] = i * 3; } afficher(A[7]); }",
}
# ce que ces cas doivent écrire (sur la machine Rust ; la même chose en Python)
DIT = {
    "la casse et _fin": "1 2 101 5 9 2",
    "un tableau de flottants, dunon": "1.0 8.0 4 1 7.0\n-3.0\n-0.5\n1.0\n3.5",
    "un tableau de flottants, 128": "1.0 8.0 4 1 7.0\n-3.0\n-0.5\n1.0\n3.5",
}
# 0.960 : seul vtxc128 évolue ; ces programmes se servent de ce que vtx128.py, témoin, ne sait pas : deux modules qui s'importent l'un l'autre, des
# structures comparées et copiées par leur contenu. vtxc128 doit les accepter ; leur sortie est jugée ailleurs (test_gobatix, test_ecriture)
NEUFS = ("gobatix/gobatix.vtx", "tests/gobatix/epreuve.vtx", "tests/gobatix/angles.vtx", "tests/gobatix/symetrie.vtx", "tests/gobatix/nids.vtx", "tests/ecriture/biblio_a.vtx", "tests/ecriture/biblio_s.vtx")


def en_dunon(src):
    """« dunon; » en tête, après les commentaires du début"""
    l, i = src.split("\n"), 0
    while i < len(l) and (l[i].startswith("//") or not l[i].strip()):
        i += 1
    return "\n".join(l[:i] + ["dunon;"] + l[i:])


def comparer(a):
    nom, src, dossier = a
    import vtx128
    vtx128.COMPAT_64 = False
    vtx128.REACTIONS.clear()
    try:
        m = vtx128.assembler(vtx128.compiler(src, dossier=dossier), True)[0]
    except (vtx128.VtxError, RecursionError) as e:
        m = "refus : " + str(e)[:120]
    d = tempfile.mkdtemp()
    # le programme est posé à côté du sien, pour ses « importer »
    f = os.path.join(dossier or d, f"__mots_{os.getpid()}.vtx")
    s = os.path.join(d, "x.mots")
    with open(f, "w", encoding="utf-8", newline="\n") as g:
        g.write(src)
    try:
        r = subprocess.run([LUGUS, "compiler", f, s], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 and os.path.exists(s):
            ml = [int(x) for x in open(s).read().split(";")[0].split(",") if x.strip()]
        else:
            ml = "refus : " + (r.stdout + r.stderr).strip()[:120]
        dit = None
        if nom in DIT and not isinstance(ml, str):
            r = subprocess.run([LUGUS, f], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            dit = (r.stdout + r.stderr).strip()
    finally:
        os.remove(f)
    if isinstance(m, str) and isinstance(ml, str):
        return nom, "refus", ""
    if nom.split(" (")[0] in NEUFS and not isinstance(ml, str):
        return nom, "mêmes", ""
    if isinstance(m, str) or isinstance(ml, str):
        return nom, "écart", (m if isinstance(m, str) else "vtx128.py l'accepte") + " | " + (ml if isinstance(ml, str) else "vtxc128 l'accepte")
    if m != ml:
        k = next((i for i in range(min(len(m), len(ml))) if m[i] != ml[i]), min(len(m), len(ml)))
        return nom, "écart", f"{len(m)} et {len(ml)} mots, le premier écart au mot {k}"
    if dit is not None and dit != DIT[nom]:
        return nom, "écart", f"écrit {dit!r} au lieu de {DIT[nom]!r}"
    return nom, "mêmes", ""


def main():
    rapide = "--rapide" in sys.argv
    noms = [a for a in sys.argv[1:] if not a.startswith("--")]
    travail = [(n, s, None) for n, s in CAS.items()] if not noms else []
    refus_permis = set()
    if not noms and not rapide:
        r = subprocess.run(["git", "ls-files", "*.vtx"], cwd=R, capture_output=True, text=True, encoding="utf-8")
        noms = [os.path.join(R, f) for f in r.stdout.split("\n") if f and not f.startswith("vtxc/")]
    for f in sorted(noms):
        src = open(f, encoding="utf-8").read()
        if "fonction principal" not in src and "reaction principal" not in src:
            continue
        d, n = os.path.dirname(os.path.abspath(f)), os.path.relpath(f, R).replace(os.sep, "/")
        travail.append((n, src, d))
        if "dunon;" not in src and n.startswith(("exemples", "tests/", "mesures/")):
            travail.append((n + " (dunon)", en_dunon(src), d))
    n, ecarts = {"mêmes": 0, "refus": 0, "écart": 0}, []
    with cf.ProcessPoolExecutor(2) as p:
        for nom, etat, quoi in p.map(comparer, travail, chunksize=1):
            n[etat] += 1
            if etat == "écart":
                ecarts.append((nom, quoi))
                print(f"ÉCHEC {nom} : {quoi}", flush=True)
            elif etat == "refus" and nom in CAS:
                ecarts.append((nom, "refusé"))
                print(f"ÉCHEC {nom} : refusé par les deux", flush=True)
    print(f"{'ÉCHEC' if ecarts else 'OK  '} {len(travail)} programmes : {n['mêmes']} donnent les mêmes mots par les deux compilateurs, "
          f"{n['refus']} sont refusés par les deux")
    print("les mêmes mots, partout : " + ("tout est conforme" if not ecarts else f"{len(ecarts)} écart(s)"))
    return 1 if ecarts else 0


if __name__ == "__main__":
    sys.exit(main())
