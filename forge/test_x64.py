#!/usr/bin/env python3
"""0.859 : le code machine x86-64 écrit par vtxc128 lui-même (lugus forger --x64, sans Rust) contre Lugus : chaque
programme que vtxc128 sait écrire en code machine doit sortir la même chose que Lugus (lugus PROG.vtx). Les programmes
d'essai de vtx128 y passent deux fois : tels quels, et avec « dunon; » devant (le code machine ne sait que les entiers
de 64 bits). Ceux qu'il ne sait pas encore écrire sont comptés, par raison. Linux seulement (l'ELF est lancé ici).

    python3 forge/test_x64.py"""
import collections
import concurrent.futures
import os
import re
import shutil
import time
import subprocess
import sys
import tempfile

# le numéro de version lu dans vtxc128 (la ligne de rythme le porte)
import re as _re
VERSION_X = int(_re.search(r"constante X_VERSION = (\d+);", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vtxc", "vtxc128.vtx"), encoding="utf-8").read()).group(1))

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path.insert(0, racine)
import vtx128  # noqa: E402  (seulement pour ses programmes d'essai)

LUGUS = os.path.join(racine, "vtx-rs", "target", "release", "lugus")
if sys.platform != "linux":
    print("test_x64 : l'exécutable ELF ne se lance que sous Linux")
    sys.exit(0)
TMP = tempfile.mkdtemp(prefix="x64-test-")

PROPRES = [
    ("opérations", "dunon; fonction principal() { soit a = 1234567; soit b = 89; sortie(a + b); sortie(a - b); "
     "sortie(b - a); sortie(a * b); sortie(a / b); sortie(a % b); sortie(a & b); sortie(a | b); sortie(a ^ b); "
     "sortie(a << 7); sortie(a >> 3); sortie(a << 70); sortie(!a); }"),
    ("divisions par zéro", "dunon; fonction z() { retour 0; } fonction principal() { soit a = 77; sortie(a / z()); "
     "sortie(a % z()); sortie(a ./ z()); sortie(a .% z()); sortie(a / 0); sortie(a % 0); }"),
    ("signés", "dunon; fonction principal() { soit a = 0 - 17; soit b = 5; sortie(a ./ b); sortie(a .% b); "
     "sortie(a .>> 2); sortie(a .< b); sortie(b .< a); sortie(a .<= a); sortie(a .> b); sortie(a .>= b); "
     "soit m = 9223372036854775808; sortie(m ./ (0 - 1)); sortie(m .% (0 - 1)); sortie(a > b); }"),
    ("comparaisons en valeur", "dunon; fonction principal() { soit n = 0; pour i dans 0..20 { n = n + (i < 7) + "
     "2 * (i == 9) + 4 * (i >= 15 && i != 17) + 8 * (i < 2 || i > 18); } sortie(n); }"),
    ("boucles", "dunon; fonction principal() { soit s = 0; pour i dans 0..10 { pour j dans i..10 { si j == 7 "
     "{ continuer; } si j > 8 { arrêter; } s = s + i * j; } } sortie(s); soit k = 100; tantque k > 3 { k = k / 2; "
     "si k == 12 { continuer; } s = s + k; } sortie(s); sortie(k); }"),
    ("récursion à plusieurs paramètres", "dunon; fonction ack(m, n) { si m == 0 { retour n + 1; } si n == 0 { "
     "retour ack(m - 1, 1); } retour ack(m - 1, ack(m, n - 1)); } fonction principal() { sortie(ack(2, 3)); "
     "sortie(ack(3, 3)); }"),
    ("accumulateur", "dunon; fonction s(n, k) { si n == 0 { retour k; } pour i dans 0..3 { si i == n % 3 { "
     "retour s(n - 1, k + i) + i * n; } } retour 99; } fonction t(n) { soit x = n * 2; si n < 1 { retour x; } "
     "retour x + t(n - 1); } fonction principal() { sortie(s(30, 1)); sortie(t(100)); }"),
    ("beaucoup de variables", "dunon; fonction principal() { soit a = 1; soit b = 2; soit c = 3; soit d = 4; "
     "soit e = 5; soit f = 6; soit g = 7; soit h = 8; soit i = 9; soit j = 10; soit k = 11; soit l = 12; "
     "soit m = 13; soit n = 14; pour q dans 0..5 { a = a + b; b = b + c; c = c + d; d = d + e; e = e + f; "
     "f = f + g; g = g + h; h = h + i; i = i + j; j = j + k; k = k + l; l = l + m; m = m + n; n = n + a; } "
     "sortie(a + b + c + d + e + f + g + h + i + j + k + l + m + n); sortie(n); }"),
    ("sortie en valeur", "dunon; fonction principal() { soit x = sortie(5) + sortie(6); sortie(x); }"),
    ("tableaux de toutes largeurs", "dunon; tableau a[100] @1[0]; tableau b[300] @1[1000]; tableau g[200] @3[5000]; "
     "fonction principal() { pour i dans 0..100 { a[i] = i & 3; } pour i dans 0..300 { b[i] = i * 1000; } "
     "pour i dans 0..200 { g[i] = i * 12345678901; } soit s = 0; pour i dans 0..100 { s = s + a[i]; } "
     "pour i dans 0..300 { s = s + b[i]; } pour i dans 0..200 { s = s ^ g[i]; } sortie(s); sortie(b[299]); "
     "sortie(g[199]); }"),
    ("quaternaire", "dunon; fonction principal() { soit n = 0; pour i dans 0..100 { n = n + nb_bits(qegal(i * "
     "2654435761, i * 40503) & 6148914691236517205); } sortie(n); }"),
    ("entier_64 (0.859s)", 'fonction z() { retour 0; } fonction g(a: entier_64, b: entier_64): entier_64 { si a .< b { retour b - a; } retour a ./ (b + 1); } fonction principal() { soit a: entier_64 = 0 - 1000; soit b: entier_64 = 7; sortie(a ./ b); sortie(a .% b); sortie(a / b); sortie(a % b); sortie(a ./ z()); sortie(a .% z()); sortie(a / z()); sortie(a .>> 70); sortie(a >> 70); sortie(a << 70); sortie(a .>> 63); soit m: entier_64 = 9223372036854775808; sortie(m ./ (0 - 1)); sortie(m .% (0 - 1)); soit big = 340282366920938463463374607431768211455; sortie(a & big); sortie(a | big); sortie(a ^ big); sortie(a + big); sortie(a % big); sortie(g(a, b)); sortie(g(b, a)); sortie(g(m, m)); soit n = 0; pour i dans 0..50 { soit k: entier_64 = i * 3 - 70; si k .< 0 && k .> 0 - 40 { n = n + 1; } si k .>= 10 { n = n + 100; } si k > 10 { n = n + 10000; } } sortie(n); soit s: entier_64 = 1; tantque s .> 0 { s = s * 3; } sortie(s); sortie(entier_64(big)); sortie(entier_64(a) == a); sortie(~a); sortie(~big); sortie(entier_64(0.5)); sortie(entier_64(0.0 - 0.5)); }'),
    ("entier_64, champs et conversions (0.859s)", 'structure P { a: entier_64, b } fonction somme(n: entier_64): entier_64 { si n == 0 { retour 0; } retour n + somme(n - 1); } fonction principal() { soit x: entier_64 = 0; pour i dans 0..10 { x = x * 1000003 + i; } sortie(x); sortie(x .> 0); sortie(x .< 0); sortie(x .>= 5); sortie(x .<= 5); sortie(x > 5); soit y: entier_64 = 0 - 1; sortie(y .< 0); sortie(y < 0); sortie(y == 18446744073709551615); sortie(abs(y)); sortie(max(y, 0 - 5)); sortie(min(y, 0 - 5)); sortie(max(y, 2)); sortie(flottant(y)); sortie(flottant_signe(y)); sortie(entier_64(1.0e30)); sortie(entier_64(0.0 - 1.0e30)); sortie(entier_64(123456789012345678901234567890)); sortie(somme(100)); soit p = P { a: 0 - 3, b: 4 }; sortie(p.a); sortie(p.a .>> 1); sortie(p.a >> 60); p.a = p.a * p.a; sortie(p.a); afficher(texte(y)); afficher(y); soit z = y + 2; sortie(z); soit w = 340282366920938463463374607431768211455; soit v: entier_64 = w; sortie(v); sortie(v + w); sortie(w .< v); }'),
]

PROPRES += [
    ("128 bits : grands nombres", "fonction principal() { soit a = 340282366920938463463374607431768211455; "
     "soit b = 18446744073709551629; soit c = 12345678901234567890123456789; sortie(a / b); sortie(a % b); "
     "sortie(c * c); sortie(c / 7); sortie(c % 1000000007); sortie(a / c); sortie(a % c); sortie(c << 40); "
     "sortie(c >> 70); sortie((0 - c) .>> 3); sortie((0 - c) ./ 13); sortie((0 - c) .% 13); sortie(c ./ (0 - 1)); "
     "soit m = 170141183460469231731687303715884105728; sortie(m ./ (0 - 1)); sortie(m .% (0 - 1)); "
     "sortie(a / 0); sortie(c % 0); sortie(c < a); sortie(a .< c); sortie(a == a); sortie(c != c); }"),
    ("128 bits : boucle et tableau", "tableau t[64] @1[0]; fonction principal() { soit x = 1; pour i dans 0..64 { "
     "t[i] = x; x = x * 3 + i; } soit s = 0; pour i dans 0..64 { s = s ^ t[i]; } sortie(s); sortie(x); }"),
]
# 0.859e : le tas (structures, tableaux dynamiques, un indice hors du tableau), les textes écrits (l'étage 0)
PROPRES += [
    ("tas : structures et liste chaînée", "dunon; " + 'structure Point { x, y } structure Noeud2 { val, suite: Noeud2 } fonction somme(p: Point) { retour p.x + p.y; } fonction principal() {     soit p = Point { x: 3, y: 4 };     p.x = p.x * 10;     sortie(somme(p));     soit tete: Noeud2 = nul;     pour i dans 0..1000 {         soit n = Noeud2 { val: i, suite: tete };         tete = n;     }     soit s = 0;     soit q = tete;     tantque q != nul { s = s + q.val; q = q.suite; }     sortie(s); } '),
    ("tas : tableau dynamique, trier, copie, hors du tableau", "dunon; " + 'fonction principal() {     soit t = tableau(0);     pour i dans 0..500 { ajouter(t, i * i); }     soit s = 0;     pour i dans 0..longueur(t) { s = s + t[i]; }     sortie(s); sortie(longueur(t));     trier(t);     sortie(t[499]);     soit u = copie(t);     retirer(u);     sortie(longueur(u));     soit k = 600;     sortie(t[k]); } '),
    ("textes écrits et construits", "dunon; " + 'fonction principal() {     soit a = "bonjour";     soit b = a + " le monde";     sortie(longueur(b));     si texte_egal(b, "bonjour le monde") { sortie(1); }     soit n = 0;     pour i dans 0..longueur(b) { n = n + car(b, i); }     sortie(n); } '),
]
# 0.859f : les logiques (vrai, faux, inconnu, variable ; selon ; et4, ou4, non4, anti, fusion, consensus ; la valeur sue)
PROPRES += [
    ("logiques (dunon)", "dunon; " + 'fonction f(x): logique { si x > 5 { retour vrai; } si x == 0 { retour inconnu; } retour faux; } fonction principal() {     soit b: logique = logique(3 < 4);     sortie(entier(b));     soit c2 = f(7);     sortie(entier(c2)); sortie(entier(f(0))); sortie(entier(f(1)));     selon f(3) { vrai { sortie(10); } faux { sortie(11); } inconnu { sortie(12); } variable { sortie(13); } }     soit d = et4(f(7), f(0));     sortie(entier(d)); sortie(entier(non4(f(1)))); sortie(entier(ou4(f(1), f(7))));     si b == vrai { sortie(99); } } '),
    ("logiques : mots et valeur sue (dunon)", "dunon; " + 'fonction g(x: logique): logique { selon x { vrai { retour faux; } faux { retour vrai; } } retour inconnu; } fonction principal() {     soit a = 0x9C;     soit b = 0x6A3;     sortie(et4(a, b)); sortie(ou4(a, b)); sortie(non4(a)); sortie(anti(a));     sortie(fusion(a, b)); sortie(consensus(a, b));     soit l: logique = comme_logique(6);     sortie(entier(l)); sortie(entier(anti(l))); sortie(entier(fusion(l, vrai)));     sortie(entier(logique(0))); sortie(entier(logique(5)));     sortie(entier(g(vrai))); sortie(entier(g(faux))); sortie(entier(g(inconnu)));     soit m = 0 - 1;     selon m { vrai { sortie(1); } faux { sortie(2); } inconnu { sortie(3); } variable { sortie(4); } }     soit m2 = m - 2;     selon m2 { vrai { sortie(1); } faux { sortie(2); } inconnu { sortie(3); } variable { sortie(4); } }     soit m3 = 7;     selon m3 { vrai { sortie(1); } faux { sortie(2); } inconnu { sortie(3); } variable { sortie(4); } }     soit gros = (0x123456789 << 70) | 0x9C;     sortie(non4(gros) >> 64); sortie(et4(gros, gros) == gros); } '),
]
# 0.874 : les relatifs (les mêmes mots sur les trois voies), avec et sans dunon
PROPRES += [
    ("relatif : l'entier signé naturel (0.874)", "dunon; " + 'fonction ecart(a: relatif, b: relatif): relatif { retour a - b; } fonction principal() { soit x: relatif = 0 - 5; sortie(x < 0); sortie(x / 2); sortie(x % 3); sortie(x >> 1); sortie(x <= 0 - 5); sortie(x > 0 - 6); sortie(x >= 0); soit d = ecart(3, 10); sortie(d < 0); soit y = d * 2 + 1; sortie(y); sortie(min(y, 4)); sortie(max(y, 0 - 100)); sortie(abs(y)); soit n = 0 - 1; sortie(n < 5); soit s: relatif = 0; pour i dans 0..10 { s = s - i; } sortie(s); sortie(s >= 0 - 45); soit a: relatif = 0 - 3; soit k = 0; pour i2 dans a..3 { k = k + 1; si i2 < 0 { sortie(i2); } } pour j dans 0 - 10..a par 4 { sortie(j); } pour j2 dans 5..a { k = k + 100; } sortie(k); afficher(y); }'),
]
# 0.876 : « tracer; »
PROPRES += [
    ("tracer : les erreurs de la machine dans la voie B (0.876)", 'tracer; structure P { x, suite: P } fonction lire(t, k) {     retour t[k]; } fonction calcul(n) {     soit t = [1, 2, 3];     retour lire(t, n) + 1; } fonction poser_dans(t, k) {     t[k] = 9;     retour t[0]; } fonction champ(p: P) {     retour p.x; } fonction principal() {     essayer {         afficher(calcul(7));     } sinon (e) {         afficher("rattrapé : " + e);         afficher(trace_erreur());     }     soit u = [5, 6];     essayer {         poser_dans(u, 4);     } sinon (e2) {         afficher("rattrapé : " + e2);         afficher(trace_erreur());     }     afficher("u intact :", u[0], u[1], longueur(u));     soit q = P { x: 4 };     afficher(champ(q));     essayer {         afficher(champ(q.suite));     } sinon (e3) {         afficher("rattrapé : " + e3);         afficher(trace_erreur());     }     afficher(calcul(2)); } '),
    ("tracer : un indice fautif dans une condition (0.876)", 'tracer; fonction compte(t) {     soit i = 0;     tantque t[i] > 0 {         i = i + 1;     }     retour i; } fonction principal() {     afficher(compte([3, 2, 0]));     soit n = 2;     soit u = [1, 2];     si n < 2 && u[n] > 0 { afficher("non"); }     essayer { afficher(compte([3, 2, 1])); } sinon (e) { afficher(e); afficher(trace_erreur()); } } '),
]
# 0.877 : les derniers refus du code machine
PROPRES += [
    ("quits et point de matière en code machine (0.877)", 'fonction principal() {     soit a = 0q0123;     soit b = 0q2130;     afficher("min4 :", min4(a, b), " max4 :", max4(a, b), " addm4 :", addm4(a, b));     afficher("le quit 1 de a :", a.q(1), " a <<q 2 :", a <<q 2);     @2[0] = #01020304;     @2[1] = #01010101;     @2[10] = #01010101;     @2[11] = #02020202;     @2[12] = #00000001;     @2[13] = #00000001;     gemv(2, 2, 0, 10, 100);     afficher("gemv :", @2[100], @2[101]);     soit p = matiere(100, 200, 300, 10, 20, 30, 40, 50);     afficher("le point : r", p.r, " v", p.v, " b", p.b, " reflet", p.reflet, " rugosité", p.rugosite);     soit c: entier_32 = 4000000000S + 4000000000S;     afficher("entier_32 :", c, " (4000000000 + 4000000000, coupé à 32 bits)"); } '),
    ("entier_32 (0.877)", "dunon; " + 'fonction f(x: entier_32): entier_32 { retour x * 3S; } fonction principal() {     soit a = 4000000000S;     soit b: entier_32 = a + a;     sortie(b);     sortie(f(b));     sortie(entier(b ./ 7S));     soit c: entier_32 = 0S - 5S;     sortie(c .< 0S);     afficher(c); } '),
]
# 0.879 : le réseau quaternaire du Druide (druide/reseau.vtx et son essai, mis bout à bout)
PROPRES += [("le réseau quaternaire du Druide (0.879)",
             open(os.path.join(racine, "druide", "reseau.vtx"), encoding="utf-8").read() + "\n"
             + open(os.path.join(racine, "druide", "reseau_essai.vtx"), encoding="utf-8").read().replace('importer "reseau.vtx";', ""))]
# 0.880 : dormir(ms) (le code machine dort sans prendre le processeur ; Lugus aussi)
PROPRES += [("dormir (0.880)", 'fonction principal() { soit t0 = horloge(); dormir(30); soit d = horloge() - t0; sortie(d >= 25); sortie(d < 2000); }')]
# 0.859c : les programmes propres aussi sans « dunon; » (les entiers de 128 bits)
PROPRES += [(n + " (128 bits)", s.replace("dunon; ", "", 1)) for n, s in list(PROPRES) if s.startswith("dunon; ")]
# 0.859h : sans dunon, le flottant de 128 bits (Q128) et l'entier_petuar (signé, 128 bits)
PROPRES += [
    ("flottants de 128 bits", ' fonction carre(x: flottant): flottant { retour x * x; } fonction principal() {     soit a = 1.5;     soit b: flottant = 3;     soit c2 = a * b + 0.25 - carre(a) / 7.0;     sortie(bits(c2));     sortie(entier(c2 * 1000.0)); sortie(arrondi(c2 * 1000.0)); sortie(entier(racine(2.0) * 1000000.0));     si a < b { sortie(1); } si a > b { sortie(2); } si a <= 1.5 { sortie(3); } si a >= 2.0 { sortie(4); }     si a == 1.5 { sortie(5); } si a != 1.5 { sortie(6); }     soit s = 0.0;     pour i dans 0..1000 { s = s + flottant(i) * 0.001; }     sortie(bits(s)); sortie(bits(0 - s)); sortie(bits(flottant_signe(0 - 5)));  } '),
    ("flottants de 128 bits : afficher, ecrire_car", ' fonction principal() { soit x = 2.0; afficher(racine(x)); afficher(1.0 / 3.0); afficher(x * 1e30); sortie(7); ecrire_car(1, 233); ecrire_car(1, 0x1F600); ecrire_car(1, 10); }'),
    ("entier_petuar : bits, bas, haut, signé", 'fonction principal() { soit w = bits(0 - 1.5); sortie(bas(w)); sortie(haut(w)); soit v: entier_petuar = 0 - 5; sortie(haut(v)); sortie(bas(v)); }'),
]
# 0.859g : les flottants de 64 bits (dunon seulement : sans dunon, flottant est celui de 128 bits), afficher un flottant, ecrire_car (le texte, après la ligne des sorties)
PROPRES += [
    ("flottants", "dunon; " + 'fonction carre(x: flottant): flottant { retour x * x; } fonction principal() {     soit a = 1.5;     soit b: flottant = 3;     soit c2 = a * b + 0.25 - carre(a) / 7.0;     sortie(bits(c2));     sortie(entier(c2 * 1000.0)); sortie(arrondi(c2 * 1000.0)); sortie(entier(racine(2.0) * 1000000.0));     si a < b { sortie(1); } si a > b { sortie(2); } si a <= 1.5 { sortie(3); } si a >= 2.0 { sortie(4); }     si a == 1.5 { sortie(5); } si a != 1.5 { sortie(6); }     soit s = 0.0;     pour i dans 0..1000 { s = s + flottant(i) * 0.001; }     sortie(bits(s)); sortie(bits(0 - s)); sortie(bits(flottant_signe(0 - 5)));  } '),
    ("flottants : afficher, ecrire_car", "dunon; " + 'fonction principal() { soit x = 2.0; afficher(racine(x)); afficher(1.0 / 3.0); afficher(x * 1e30); sortie(7); ecrire_car(1, 233); ecrire_car(1, 0x1F600); ecrire_car(1, 10); }'),
    ("flottants : ecrire_flottant (une fonction de plus de 11 variables)", "dunon; " + 'fonction principal() { soit x = 2.0; __afficher_f(x); ecrire_flottant(1, x, 0 - 1); ecrire_car(1, 10); }'),
]
# 0.921, 0.923 : les tableaux de flottants neufs à zéro ; le vocabulaire du rendu et de la chimie
PROPRES += [("tableau de flottants à zéro (0.921)", 'fonction principal() { soit t: flottant[] = tableau(3); ecrire_flottant(1, t[1] + 1.5, 3); afficher(""); }'),
            ("le rendu et la chimie (0.923)", open(os.path.join(racine, "exemples", "rendu_chimie.vtx"), encoding="utf-8").read()),
            ("le vocabulaire sous dunon (0.926)", 'dunon; fonction principal() { afficher(texte(bruit_perlin_entier(300, 700)), " ", texte(bruit_voronoi_entier(300, 700)), " ", texte(attenuation_entier(128, 0))); ecrire_flottant(1, bruit_perlin(1.3, 2.7, 0.5), 6); afficher(""); soit m = materiau(0.8, 0.1, 0.1, 0.0, 0.5); soit n = vecteur(0.0, 0.0, 1.0); soit l = lumiere_pbr(m, n, n, n); ecrire_flottant(1, l[0], 6); afficher(""); ecrire_flottant(1, flottant(masse_molaire("H2O")), 3); afficher(""); }')]
cas = [(n, s) for n, s in PROPRES]
for nom, src, entrees, _ in vtx128.TESTS + vtx128.TESTS_128:
    if entrees:
        continue
    cas.append((nom, src))
    if not src.lstrip().startswith("dunon"):
        cas.append((nom + " (dunon)", "dunon;\n" + src))
for d in ["mesures/banc", "mesures/src"]:
    for f in sorted(os.listdir(os.path.join(racine, d))):
        if f.endswith(".vtx"):
            cas.append((d + "/" + f, open(os.path.join(racine, d, f), encoding="utf-8").read()))


def essayer(k):
    nom, src = cas[k]
    f = os.path.join(TMP, "p%d.vtx" % k)
    exe = os.path.join(TMP, "p%d.x" % k)
    with open(f, "w", encoding="utf-8") as o:
        o.write(src)
    r = subprocess.run([LUGUS, "forger", f, "--x64-linux", "--seul", "-o", exe], capture_output=True, text=True,
                       timeout=600)
    if r.returncode != 0:
        raisons = [ligne for ligne in r.stderr.splitlines() if ligne.startswith("pas encore en x86-64")]
        if not raisons:
            return (nom, "refus", r.stderr.strip().splitlines()[-1:] or ["?"])
        return (nom, "pas encore", [re.sub(r" \(ligne.*", "", raisons[0])])
    ref = subprocess.run([LUGUS, f], capture_output=True, text=True, timeout=600)
    # 0.859m : le code machine dans un dossier à lui (un programme qui range des cubes ne lit pas ceux de Lugus)
    dn = os.path.join(TMP, "n%d" % k)
    os.makedirs(dn, exist_ok=True)
    with open(os.path.join(dn, "p.vtx"), "w", encoding="utf-8") as o:
        o.write(src)
    nat = subprocess.run([exe], capture_output=True, text=True, timeout=600, cwd=dn)
    if ref.returncode != 0:
        # Lugus s'arrête sur une erreur : le code machine doit s'arrêter aussi
        if nat.returncode == 0:
            return (nom, "écart", ["Lugus : %s ; code machine : %s" % (ref.stderr.strip()[:80], nat.stdout.strip()[:80])])
        return (nom, "conforme", [])
    if nat.stdout != ref.stdout or nat.returncode != 0:
        return (nom, "écart", ["Lugus : %r ; code machine : %r %s" % (ref.stdout[:120], nat.stdout[:120],
                                                                        nat.stderr.strip()[:80])])
    return (nom, "conforme", [])


with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
    resultats = list(ex.map(essayer, range(len(cas))))

conformes = [n for n, e, _ in resultats if e == "conforme"]
ecarts = [(n, d) for n, e, d in resultats if e == "écart"]
refus = [(n, d) for n, e, d in resultats if e == "refus"]
manque = collections.Counter(d[0] for _, e, d in resultats if e == "pas encore")
for n, d in ecarts:
    print("ÉCART", n, ":", d[0])
for n, d in refus:
    print("refusé par la forge", n, ":", d[0])
print("pas encore en code machine :", sum(manque.values()))
for raison, k in manque.most_common(12):
    print("   %3d  %s" % (k, raison))
print("%d programmes en code machine x86-64 écrit par vtxc128 : %d conformes à Lugus, %d écarts"
      % (len(conformes) + len(ecarts), len(conformes), len(ecarts)))
for n in PROPRES:
    if n[0] not in conformes:
        print("ÉCART : un programme propre au code machine n'y passe pas :", n[0])
        ecarts.append(n)
# 0.881 : le pont natif (taranis/vulkan.vtx) : propre au code machine ; Lugus le dit absent. Puis le .exe de Windows de
# la sonde importe vulkan-1.dll en clair (39 fonctions), et un programme sans carte ne l'importe pas.
VERGOBRET = 'actif 1 arn 4 12345 2 1 3\nattend 999 1 attend 5 0\nentree 0 43 1\nfait 3 0\navis 1235 77\n'
RESIDENCE = 'monter 0 1\ncacher 0 1\nmonter 1 1\ncacher 1 1\npages visibles 0\nlu 4242 196630 31\nsur la carte encore 0 redescentes 2 visibles 2\nsomme 7349969226\nmonter 256 1\ncacher 256 1\ngardée 77 5 1 0\n'
PONT = "vulkan là : 0\n1234605616436508552 3735928559 65535 44 1146447479\nhors de l'ardoise : 0 -1 -1 3\nmain 2 0\nappel : 4294967295\nfonction hors de la liste : 1\nardoise trop grande : 1 ardoise vide : 1\nune période de 1.0 ns : 1000 de 0.52 ns : 519999\nrefus : 3\n"
def pont():
    f = os.path.join(racine, "taranis", "pont_essai.vtx")
    exe = os.path.join(TMP, "pont.x")
    subprocess.run([LUGUS, "forger", f, "--x64-linux", "--seul", "-o", exe], capture_output=True, timeout=600)
    nat = subprocess.run([exe], capture_output=True, text=True, timeout=60) if os.path.exists(exe) else None
    if nat is None or nat.stdout != PONT:
        return "le pont natif : %r" % (nat.stdout[:200] if nat else "pas forgé")
    ref = subprocess.run([LUGUS, f], capture_output=True, text=True, timeout=60)
    if ref.stdout != "pas de pont natif ici\n":
        return "le pont sur Lugus : %r" % ref.stdout[:200]
    imports = {}
    for nom, src in [("sonde", os.path.join(racine, "taranis", "sonde.vtx")),
                     ("sans", os.path.join(racine, "exemples", "fils_vivants.vtx"))]:
        e = os.path.join(TMP, nom + ".exe")
        subprocess.run([LUGUS, "forger", src, "--x64-windows", "--seul", "-o", e], capture_output=True, timeout=600)
        if not os.path.exists(e):
            return "pas forgé pour Windows : " + nom
        try:
            o = subprocess.run(["objdump", "-p", e], capture_output=True, text=True, timeout=60).stdout
        except FileNotFoundError:
            return None
        imports[nom] = (o.count("DLL Name: vulkan-1.dll"), len(re.findall(r"\s0\s+vk[A-Z]\w+", o)))
    if imports["sonde"] != (1, 39) or imports["sans"] != (0, 0):
        return "la table d'import de Vulkan : %r" % imports
    # 0.882 : « taranis; » : les deux boucles en segments ont leur noyau dans le .exe ; sans carte (ici), le processeur les
    # joue : les mêmes lignes que Lugus
    tm = os.path.join(racine, "exemples", "premiers", "taranis_machine.vtx")
    e = os.path.join(TMP, "taranis_machine.exe")
    subprocess.run([LUGUS, "forger", tm, "--x64-windows", "--seul", "-o", e], capture_output=True, timeout=600)
    if not os.path.exists(e) or open(e, "rb").read().count(bytes.fromhex("03022307")) != 2:
        return "taranis; : les noyaux ne sont pas dans le .exe"
    x = os.path.join(TMP, "taranis_machine.x")
    subprocess.run([LUGUS, "forger", tm, "--x64-linux", "--seul", "-o", x], capture_output=True, timeout=600)
    nat = subprocess.run([x], capture_output=True, text=True, timeout=120) if os.path.exists(x) else None
    ref = subprocess.run([LUGUS, tm], capture_output=True, text=True, timeout=600)
    if nat is None or nat.stdout != ref.stdout or not ref.stdout:
        return "taranis; : le code machine et Lugus diffèrent : %r %r" % (nat.stdout[:100] if nat else None, ref.stdout[:100])
    # 0.883 : la résidence sans carte : une page cachée revient quand le processeur la lit
    rx = os.path.join(TMP, "residence.x")
    subprocess.run([LUGUS, "forger", os.path.join(racine, "taranis", "residence_essai.vtx"), "--x64-linux", "--seul",
                    "-o", rx], capture_output=True, timeout=600)
    rn = subprocess.run([rx], capture_output=True, text=True, timeout=120) if os.path.exists(rx) else None
    if rn is None or rn.stdout != RESIDENCE:
        return "la résidence : %r" % (rn.stdout[-300:] if rn else "pas forgé")
    # 0.898 : le Vergobret dans Taranis : son ARN lu, la façon qui attend sa paire, ses temps notés
    vd = os.path.join(TMP, "vergobret_essai")
    shutil.rmtree(vd, ignore_errors=True)
    os.makedirs(vd)
    open(os.path.join(vd, "vergobret.arn"), "w").write("# ARN\ncarte 12345 vrai\ncarte 777 faux\ncarte 5 variable\ncarte 0 faux\n")
    open(os.path.join(vd, "vergobret.mesures"), "w").write("temps carte 999 0 50\n")
    open(os.path.join(vd, "druide.avis"), "w").write("avis 1\ncharte 517490710310286826\ncout 1234 77\n")
    vx = os.path.join(TMP, "vergobret_essai.x")
    subprocess.run([LUGUS, "forger", os.path.join(racine, "taranis", "vergobret_essai.vtx"), "--x64-linux", "--seul",
                    "-o", vx], capture_output=True, timeout=600)
    vn = subprocess.run([vx], capture_output=True, text=True, timeout=120, env=dict(os.environ, VTX_VERGOBRET=vd, VTX_NEMETON=vd)) if os.path.exists(vx) else None
    vm = open(os.path.join(vd, "vergobret.mesures")).read()
    if vn is None or vn.stdout != VERGOBRET or vm != "temps carte 999 0 50\n":
        return "le Vergobret de Taranis : %r %r" % (vn.stdout[-300:] if vn else "pas forgé", vm)
    # 0.899 : le programme fini, le Vergobret a tenu son carnet lui-même (la carte 321 µs, le processeur bien moins :
    # une preuve forte contre) ; l'ARN garde ses autres lignes, dont « carte 0 » (ce que le Druide transmet)
    vc = open(os.path.join(vd, "vergobret.carnet")).read()
    va = open(os.path.join(vd, "vergobret.arn")).read()
    if "gene carte 18652613 0 3 faux\n" not in vc or va != "# ARN\ncarte 12345 vrai\ncarte 777 faux\ncarte 5 variable\ncarte 0 faux\ncarte 18652613 faux\n":
        return "le carnet du Vergobret dans le programme : %r %r" % (vc, va)
    # 0.900 : le rythme de chaque programme (le code machine écrit sa ligne à la fin), puis le Druide : le cahier des
    # leçons (Maponos jugé par le Vergobret), le rythme comparé, le journal pour Claude
    nd = os.path.join(TMP, "nemeton_druide")
    shutil.rmtree(nd, ignore_errors=True)
    os.makedirs(os.path.join(nd, "taranis"))
    open(os.path.join(nd, "taranis", "vergobret.carnet"), "w").write(
        "gene carte 1 0 3 faux\ngene carte 2 0 3 faux\ngene carte 3 0 3 faux\n")
    rp = os.path.join(TMP, "rythme_essai.vtx")
    open(rp, "w").write("fonction principal() {\n    afficher(7);\n}\n")
    rx2 = os.path.join(TMP, "rythme_essai.x")
    subprocess.run([LUGUS, "forger", rp, "--x64-linux", "--seul", "-o", rx2], capture_output=True, timeout=600)
    for _ in range(2):
        subprocess.run([rx2], capture_output=True, timeout=60, env=dict(os.environ, VTX_NEMETON=nd))
    subprocess.run([rx2], capture_output=True, timeout=60, env=dict(os.environ, VTX_NEMETON=nd, VTX_DRUIDE="non"))
    rl = open(os.path.join(nd, "rythme_essai.rythme")).read().splitlines() if os.path.exists(os.path.join(nd, "rythme_essai.rythme")) else []
    # 0.910 : la signature au bout (non nulle : vtxc128 l'écrit par Lugus comme par le pilote)
    if len(rl) != 2 or any(not l.startswith("rythme %d x64 - " % VERSION_X) or l.split()[5:11] != ["0"] * 6
                           or l.split()[11] == "0" or len(l.split()) != 13 for l in rl):
        return "le rythme du code machine : %r" % rl
    open(os.path.join(nd, "rythme_essai.rythme"), "a").write("rythme %d x64 - 1000000 0 0 0 0 0 0 %s 0\n" % (VERSION_X, rl[-1].split()[11]))  # 0.934 : la même forge
    # 0.902 : un banc d'essai (des temps faits à la main : le léger jamais sur la carte, le moyen dès 2048 tours, le lourd
    # dès 128) : le Druide apprend à décider et se juge contre la loi de Gutuater
    for kb, (ob, w) in enumerate([(600, 0.02), (1500, 0.3), (3000, 5.0)]):
        for nb in [64, 128, 256, 512, 1024, 2048, 4000, 16384, 65536, 262144]:
            db = os.path.join(nd, "banc", "%d_%d" % (kb, nb))
            os.makedirs(db)
            open(os.path.join(db, "druide.registre"), "w").write("experience %d %d %d 0 %d\nexperience %d %d %d 1 %d\n" % (
                1000 + kb, nb, ob, int(nb * w) + 5, 1000 + kb, nb, ob, 400 + nb // 100))
    dx = os.path.join(TMP, "druide_cube.x")
    subprocess.run([LUGUS, "forger", os.path.join(racine, "druide", "utilisateur.vtx"), "--x64-linux", "-o", dx],
                   capture_output=True, timeout=900)
    dn = subprocess.run([dx], input=nd + "/\n", capture_output=True, text=True, timeout=300, cwd=racine,
                        env=dict(os.environ, VTX_NEMETON=nd, VTX_UTILISATEUR=os.path.join(TMP, "utilisateur_druide"))) if os.path.exists(dx) else None
    attendu = ["druide : leçon « carte petite_boucle » : Maponos dit faux, je mesure faux : confirmée",
               "druide : rythme de rythme_essai (x64, 3 lancement(s)) : variable, plus lent de ",
               "druide : le journal pour Claude (",
               "le réseau fait mieux (vrai)",
               "druide : la charte : signée, 10 articles",
               "druide : le débat de Maponos (Claude et le créateur) : 0 accord(s), 0 désaccord(s)",
               "druide : le livre des conseils : conseil 1 donné au Vergobret : la carte coûte 434 µs + 9 ns par tour",
               "le coût de la carte ici : 434 µs + 9 ns par tour ; jugé sur ce qu'il n'a pas vu : 30 juste(s), 0 faux"]
    if dn is None or any(a not in dn.stdout for a in attendu):
        return "le Druide (le cahier, le rythme, le journal) : %r" % (dn.stdout[-1500:] if dn else "pas forgé")
    if "rythme de rythme_essai" not in open(os.path.join(nd, "druide.journal")).read():
        return "le journal du Druide : %r" % open(os.path.join(nd, "druide.journal")).read()
    # 0.901 : Claude lit le journal, le cahier et les rythmes par le parloir (des réponses signées)
    bx = os.path.join(TMP, "boite_druide")
    shutil.rmtree(bx, ignore_errors=True)
    shutil.copytree(os.path.join(racine, "druide", "parloir_druide"), bx)
    subprocess.run([LUGUS, os.path.join(racine, "druide", "parloir.vtx")], input=nd + "/\n" + bx + "/\n--essai\n",
                   capture_output=True, text=True, timeout=600, cwd=racine)
    def rep_(n):
        f = os.path.join(bx, "r-%04d.txt" % n)
        return open(f).read() if os.path.exists(f) else ""
    if ("etat vrai" not in rep_(5) or "rythme de rythme_essai" not in rep_(5)
            or "lecon carte petite_boucle maponos faux mesure faux verdict vrai" not in rep_(6)
            or "rythme de rythme_essai" not in rep_(7)
            or "avis noyau 2048 : 64=le processeur 128=la carte" not in rep_(8)
            or "seuil noyau 1024 carte_des 2048" not in rep_(9) or "cout_carte 434 9" not in rep_(9)
            or "vergobret cout 434 9 donne ; preuve : 30 justes" not in rep_(10)
            or "etat vrai\nla charte : signée (517490710310286826)" not in rep_(11)
            or "# le débat de Maponos" not in rep_(12) or "ta section est vide : écris-y par le chat" not in rep_(13)
            or "module(s) dans" not in rep_(15) or "# la santé" not in rep_(16)):
        return "le parloir : journal … santé : %r" % ([rep_(k) for k in range(5, 17)],)
    # 0.905 : le Druide en service : une page qui finit (il réfléchit), une question du parloir, puis fermé au bout du temps
    os.makedirs(os.path.join(nd, "parloir"), exist_ok=True)
    shutil.copy(os.path.join(racine, "druide", "parloir_druide", "q-0012.txt"), os.path.join(nd, "parloir", "q-0012.txt"))
    sx = os.path.join(TMP, "druide_service.x")
    subprocess.run([LUGUS, "forger", os.path.join(racine, "druide", "service.vtx"), "--x64-linux", "--seul", "-o", sx],
                   capture_output=True, timeout=600)
    if not os.path.exists(sx):
        return "le Druide en service : pas forgé"
    sv = subprocess.Popen([sx], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          cwd=racine)
    sv.stdin.write(nd + "/\n6\n")
    sv.stdin.close()
    # sa sortie ne vient qu'à la fin (le code machine la garde quand elle va dans un tuyau) : sa ronde dit qu'il est ouvert
    so = ""
    for _ in range(100):
        if "ouvert pour" in open(os.path.join(nd, "druide.service")).read() if os.path.exists(os.path.join(nd, "druide.service")) else "":
            break
        time.sleep(0.1)
    time.sleep(1.5)
    # du neuf au registre (sinon il ne réfléchit pas : 0.906), puis la page qui finit
    os.makedirs(os.path.join(nd, "taranis"), exist_ok=True)
    open(os.path.join(nd, "taranis", "druide.registre"), "a").write("experience 77 128 600 0 50\n")
    open(os.path.join(nd, "service_essai.page"), "w").write("page 905 service_essai\netat fini\nlancements 3\nsaccade_us 0\npire_us 0\nreflexes 0\n")
    so += sv.stdout.read()
    sv.wait(timeout=600)
    if ("druide : service_essai : fini (3 lancement(s)" not in so or "1 fini(s), 1 réflexion(s), 1 question(s) du parloir" not in so
            or not os.path.exists(os.path.join(nd, "parloir", "r-0012.txt"))):
        return "le Druide en service : %r" % so[-600:]
    # 0.904 : la charte signée : sa somme (FNV-1a 64, caractère par caractère) est celle du Druide et du Vergobret
    ct = open(os.path.join(racine, "druide", "charte.txt"), encoding="utf-8").read()
    hc = 14695981039346656037
    for ch in ct:
        hc = ((hc ^ ord(ch)) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    if ("CHARTE_SOMME = %d;" % hc) not in open(os.path.join(racine, "druide", "charte.vtx"), encoding="utf-8").read() \
            or ("== %d" % hc) not in open(os.path.join(racine, "vtxc", "runtime_x64.vtx"), encoding="utf-8").read():
        return "la charte n'est plus signée (sa somme : %d) : le créateur la signe dans druide/charte.vtx et le runtime" % hc
    # la boucle lourde : son noyau dans le .exe
    tl = os.path.join(racine, "exemples", "premiers", "taranis_lourd.vtx")
    e2 = os.path.join(TMP, "taranis_lourd.exe")
    subprocess.run([LUGUS, "forger", tl, "--x64-windows", "--seul", "-o", e2], capture_output=True, timeout=600)
    if not os.path.exists(e2) or open(e2, "rb").read().count(bytes.fromhex("03022307")) != 1:
        return "taranis; : le noyau de la boucle lourde n'est pas dans le .exe"
    # 0.885 : le prisme (le produit du brassage en 32 bits : OpIMul sur l'entier de 32 bits) ; sans lui, en 64
    def produits(chemin):
        d = open(chemin, "rb").read()
        p = d.find(bytes.fromhex("03022307"))
        w = lambda i: int.from_bytes(d[p + 4 * i:p + 4 * i + 4], "little")
        i, larg, vus = 5, {}, []
        while True:
            h = w(i)
            n, op = h >> 16, h & 0xFFFF
            if n == 0:
                return vus
            a = [w(i + j) for j in range(1, n)]
            if op == 21:
                larg[a[0]] = a[1]
            if op == 132:
                vus.append(larg.get(a[0]))
            i += n
            if op == 56:
                return vus
    sp = os.path.join(TMP, "taranis_lourd_sp.vtx")
    open(sp, "w", encoding="utf-8").write(open(tl, encoding="utf-8").read().replace("\ntaranis;\n", "\ntaranis_sans_prisme;\n"))
    e3 = os.path.join(TMP, "taranis_lourd_sp.exe")
    subprocess.run([LUGUS, "forger", sp, "--x64-windows", "--seul", "-o", e3], capture_output=True, timeout=600)
    if not os.path.exists(e3) or produits(e2) != [64, 32] or produits(e3) != [64, 64]:
        return "le prisme : %r %r" % (produits(e2), produits(e3) if os.path.exists(e3) else None)
    # 0.890 : l'écran (l'étage 1) sur la carte : le noyau dans le .exe ; sans carte, le code machine comme Lugus
    te = os.path.join(racine, "exemples", "premiers", "taranis_ecran.vtx")
    e4 = os.path.join(TMP, "taranis_ecran.exe")
    subprocess.run([LUGUS, "forger", te, "--x64-windows", "--seul", "-o", e4], capture_output=True, timeout=600)
    if not os.path.exists(e4) or open(e4, "rb").read().count(bytes.fromhex("03022307")) != 1:
        return "l'écran sur la carte : le noyau n'est pas dans le .exe"
    x4 = os.path.join(TMP, "taranis_ecran.x")
    subprocess.run([LUGUS, "forger", te, "--x64-linux", "--seul", "-o", x4], capture_output=True, timeout=600)
    nat = subprocess.run([x4], capture_output=True, text=True, timeout=120) if os.path.exists(x4) else None
    ref = subprocess.run([LUGUS, te], capture_output=True, text=True, timeout=600)
    if nat is None or nat.stdout != ref.stdout or not ref.stdout:
        return "l'écran : le code machine et Lugus diffèrent : %r %r" % (nat.stdout[:100] if nat else None, ref.stdout[:100])
    # 0.891 : la présentation directe : la fenêtre et Vulkan dans le .exe ; sans carte ni fenêtre, comme Lugus
    tf = os.path.join(racine, "exemples", "premiers", "taranis_fenetre.vtx")
    e5 = os.path.join(TMP, "taranis_fenetre.exe")
    subprocess.run([LUGUS, "forger", tf, "--x64-windows", "--seul", "-o", e5], capture_output=True, timeout=600)
    if not os.path.exists(e5):
        return "la présentation : pas forgée"
    d5 = open(e5, "rb").read()
    if d5.count(b"vkGetInstanceProcAddr") != 1 or d5.count(b"USER32.dll") != 1 or d5.count(bytes.fromhex("03022307")) != 3:
        return "la présentation : le .exe n'a pas Vulkan, la fenêtre ou ses trois noyaux (les deux boucles, la conversion)"
    x5 = os.path.join(TMP, "taranis_fenetre.x")
    subprocess.run([LUGUS, "forger", tf, "--x64-linux", "--seul", "-o", x5], capture_output=True, timeout=600)
    nat = subprocess.run([x5], capture_output=True, text=True, timeout=120) if os.path.exists(x5) else None
    ref = subprocess.run([LUGUS, tf], capture_output=True, text=True, timeout=600)
    if nat is None or nat.stdout != ref.stdout or not ref.stdout:
        return "la présentation : le code machine et Lugus diffèrent : %r %r" % (nat.stdout[:100] if nat else None, ref.stdout[:100])
    # 0.894 : un gros programme (les noyaux de Gergovie, plus d'un million d'octets de données) garde ses textes ; et
    # « taranis_dire; » dit chaque boucle à la forge (les neuf de creer_monde, toutes sur la carte)
    # 0.894a : la marque de la table des imports, la même partout (le code de l'assembleur recopié dans vtxc128 aussi) ;
    # la 0.894 l'avait changée dans vtxc128 mais pas dans recopier.py : sous Windows, le pont natif sautait au hasard
    v128 = open(os.path.join(racine, "vtxc", "vtxc128.vtx"), encoding="utf-8").read()
    cons = open(os.path.join(racine, "forge", "construire.vtx"), encoding="utf-8").read()
    if "x_abs(c, 3, 1000000" in v128 or v128.count("x_abs(c, 3, X_IAT_REF") < 2 or "x_abs(c, 3, 1000000" in cons:
        return "la table des imports : une adresse marquée à l'ancienne (1000000) dans vtxc128.vtx ou forge/construire.vtx"
    tg = os.path.join(racine, "belenos", "gergovie_textes.vtx")
    x6 = os.path.join(TMP, "gergovie_textes.x")
    f6 = subprocess.run([LUGUS, "forger", tg, "--x64-linux", "--seul", "-o", x6], capture_output=True, text=True, timeout=900)
    dits = [l for l in f6.stdout.splitlines() if l.startswith("taranis : ")]
    if len(dits) != 9 or any("sur la carte" not in l for l in dits):
        return "taranis_dire : %d boucles dites (9 attendues, toutes sur la carte) : %r" % (len(dits), dits[:3])
    nat = subprocess.run([x6], capture_output=True, text=True, timeout=120) if os.path.exists(x6) else None
    if nat is None or nat.stdout != "bonjour 3\nfin 4\n":
        return "un gros programme perd ses textes : %r" % (nat.stdout[:100] if nat else None)
    e6 = os.path.join(TMP, "gergovie_textes.exe")
    subprocess.run([LUGUS, "forger", tg, "--x64-windows", "--seul", "-o", e6], capture_output=True, timeout=900)
    if not os.path.exists(e6) or open(e6, "rb").read().count(bytes.fromhex("03022307")) < 9:
        return "un gros programme : le .exe n'est pas forgé, ou il lui manque des noyaux"
    return None
r_pont = pont()
if r_pont:
    print("ÉCART :", r_pont)
    ecarts.append(("pont", r_pont))
else:
    print("le pont natif : conforme (l'ardoise, les refus, vulkan-1.dll importée par la sonde seule)")
sys.exit(1 if ecarts else 0)
