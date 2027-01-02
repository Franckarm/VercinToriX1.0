#!/usr/bin/env python3
"""0.964 : quatre tours à la fois (et huit, quand un tour attend le précédent) : les flottants de 64 bits dans les registres de 256 bits.
Des programmes tirés au hasard (des « si », des « tantque », des boucles emboîtées, des cases lues et écrites, des nombres trop grands, trop petits, nuls,
des divisions par zéro) : la sortie de la machine Rust, au bit près ; puis ce qu'une boucle par quatre ne doit pas changer : les variables de celle qui
appelle, l'erreur d'une case hors du tableau et sa ligne, le partage entre les cœurs.
    python3 tests/test_quatre.py [PROGRAMMES] [GRAINE]"""
import os
import random
import re
import subprocess
import sys
import tempfile

ici = os.path.dirname(os.path.abspath(__file__))
racine = os.path.dirname(ici)
sys.path[:0] = [ici]
from outil import outil  # noqa: E402

N_ = int(sys.argv[1]) if len(sys.argv) > 1 else 60
GRAINE = int(sys.argv[2]) if len(sys.argv) > 2 else 964
V = outil()
EXE = ".exe" if os.name == "nt" else ""
L = os.path.join(racine, "vtx-rs", "target", "release", "lugus" + EXE)
D = tempfile.mkdtemp(prefix="quatre-")
E = dict(os.environ, VTX_DRUIDE="non")


def fl(r):
    k=r.random()
    if r.sage: k=.3+.7*k
    if k<.1: return '0.0D'
    if k<.16: return r.choice(['1e-70D','1e70D','1e-59D','1e62D','3e-300D','1e300D'])
    if k<.5: return '%d.0D'%r.randint(1,9)
    return ('%.6f'%r.uniform(.001,50))+'D'
class G:
    def __init__(s,r): s.r=r; s.f=['g0','g1']; s.i=['h0','i']; s.n=0; s.un=[]; s.m=0
    def F(s,d):
        r=s.r;k=r.random()
        if d<=0 or k<.25:
            k=r.random()
            if k<.55: return r.choice(s.f)
            if k<.7: return fl(r)
            if k<.77 and not s.m: return r.choice(['a[i]','a[i]','a[i + 1]','v[i % 20]'])
            if k<.85 and not s.m: return 'v[%s]'%r.choice(s.un+['h1',str(r.randint(0,19))])
            return 'flottant_64(%s)'%s.I(1)
        if k<.5: return '(%s + %s)'%(s.F(d-1),s.F(d-1))
        if k<.65: return '(%s - %s)'%(s.F(d-1),s.F(d-1))
        if k<.85: return '(%s * %s)'%(s.F(d-1),s.F(d-1))
        if k<.94: return '(%s / %s)'%(s.F(d-1),s.F(d-1))
        if k<.97: return 'racine(%s)'%s.F(d-1)
        return '(0.0D - %s)'%s.F(d-1)
    def I(s,d):
        r=s.r;k=r.random()
        if d<=0 or k<.35: return r.choice(s.i+s.un+[str(r.randint(0,40))])
        if k<.6: return '(%s + %s)'%(s.I(d-1),s.I(d-1))
        if k<.7: return '(%s - %s)'%(s.I(d-1),s.I(d-1))
        if k<.85: return '(%s * %s)'%(s.I(d-1),s.I(d-1))
        if k<.93: return '(%s / %d)'%(s.I(d-1),r.choice([2,3,4,7,8,10]))
        return '(%s %% %d)'%(s.I(d-1),r.choice([2,3,4,7,8,10]))
    def C(s,d=1):
        r=s.r
        if d and r.random()<.3: return '(%s %s %s)'%(s.C(0),r.choice(['&&','||']),s.C(0))
        o=r.choice(['<','<=','>','>=','==','!='])
        if r.random()<.6: return '(%s %s %s)'%(s.F(1),o,s.F(1))
        return '(%s %s %s)'%(s.I(1),o,s.I(1))
    def S(s,ind,prof):
        r=s.r;k=r.random();p=' '*ind;o=''
        if k<.45 or prof>2:
            if r.random()<.7:
                mine=[x for x in s.f if x[0]=='x']
                if mine and r.random()<.6: return p+'%s = %s;\n'%(r.choice(mine),s.F(2))
                if s.m or ind>8: return p+'x0 = %s;\n'%s.F(2)
                s.n+=1; t=p+'soit x%d = %s;\n'%(s.n,s.F(2)); s.f.append('x%d'%s.n); return t
            mine=[x for x in s.i if x[0]=='k']
            return p+'%s = %s;\n'%(r.choice(mine),s.I(2))
        if k<.65:
            c=s.C(); s.m+=1; a=''.join(s.S(ind+4,prof+1) for _ in range(r.randint(1,2)))
            b=''
            if r.random()<.5: b=' sinon {\n'+''.join(s.S(ind+4,prof+1) for _ in range(r.randint(1,2)))+p+'}'
            s.m-=1; return p+'si %s {\n%s%s}%s\n'%(c,a,p,b)
        if k<.82:
            s.n+=1;w='w%d'%s.n
            o=p+'%s = 0;\n'%w; s.decl.append(w)
            s.m+=1; c=s.C() ; a=''.join(s.S(ind+4,prof+1) for _ in range(r.randint(1,3))); s.m-=1
            return o+p+'tantque %s < %d && %s {\n%s%s    %s = %s + 1;\n%s}\n'%(w,r.randint(2,30),c,a,p,w,w,p)
        if s.m: return p+'x0 = %s;\n'%s.F(2)
        s.n+=1;j='j%d'%s.n; s.un.append(j); a=''.join(s.S(ind+4,prof+1) for _ in range(r.randint(1,3))); s.un.remove(j)
        return p+'pour %s dans %s {\n%s%s}\n'%(j,r.choice(['0..%d'%r.randint(1,19),'h1..%d'%r.randint(3,19)]),a,p)
def prog(seed):
    r=random.Random(seed);r.sage=seed%2;g=G(r);g.f.append('x0');g.i.append('k0');g.decl=[]
    b=''.join(g.S(8,0) for _ in range(r.randint(1,5)))
    fin=r.sample(['        o[i] = %s;\n'%r.choice([x for x in g.f]),'        t = t + k0;\n','        q[i] = k0;\n','        o2[i] = %s;\n'%g.F(3),'        o[i] = %s;\n'%g.F(2),'        o2[i] = o[i] + a[i] * 2.0D;\n','        si x0 > 1.0D { c = c + 1; }\n'],r.randint(1,4))
    vals=','.join(r.choice(['','0.0D - '])+fl(r) for _ in range(20))
    dep=''.join('        soit %s = 0;\n'%w for w in g.decl)
    N=r.choice([3,4,5,8,37,64,203])
    t=('dunon;\n' if r.random()<.4 else '// machine : lugus\n')+'''fonction essai(v: flottant_64[], a: flottant_64[], o: flottant_64[], o2: flottant_64[], q, g0: flottant_64, g1: flottant_64, h0, h1) {
    soit t = 0;
    soit c = 0;
    pour i dans %d..%d {
%s        soit x0 = %s;
        soit k0 = %s;
%s%s    }
    afficher(t, c);
}
fonction principal() {
    soit v: flottant_64[] = [%s];
    soit a: flottant_64[] = tableau(0);
    pour i dans 0..%d { ajouter(a, v[i %% 20] * flottant_64(i %% 7)); }
    soit o: flottant_64[] = tableau(0);
    soit o2: flottant_64[] = tableau(0);
    soit q = tableau(0);
    pour i dans 0..%d { ajouter(o, 0.0D); ajouter(o2, 0.0D); ajouter(q, 0); }
    essai(v, a, o, o2, q, %s, %s, %d, %d);
    pour i dans 0..%d { afficher(bits(o[i]), bits(o2[i]), q[i]); }
}
'''%(r.choice([0,0,3]),N,dep,r.choice(['g0','flottant_64(i)','1.5D']),r.choice(['0','i','h0']),b,''.join(fin),vals,N+2,N,fl(r),fl(r),r.choice([1,3,17,900] if r.sage else [0,3,17,900000]),r.choice([0,1,5]),N)
    return t

GARDE = """fonction remplir(o: flottant_64[], k: flottant_64) {
    pour i dans 0..64 { o[i] = (flottant_64(i) * k + 1.5D) * k - 2.0D; }
}
fonction principal() {
    soit o: flottant_64[] = tableau(0);
    pour i dans 0..64 { ajouter(o, 0.0D); }
    soit a = 1.0D; soit b = 2.0D; soit c = 3.0D; soit d = 4.0D; soit e = 5.0D; soit f = 6.0D; soit g = 7.0D;
    pour t dans 0..50 {
        remplir(o, 0.5D);
        a = a * 0.9D + b; b = b * 0.8D + c; c = c * 0.7D + d; d = d * 0.6D + e; e = e * 0.5D + f; f = f * 0.4D + g; g = g * 0.3D + a * 0.01D + o[7];
    }
    afficher(bits(a), bits(b), bits(c), bits(d), bits(e), bits(f), bits(g));
}
"""
DEHORS = """fonction f(a: flottant_64[], o: flottant_64[]) {
    pour i dans 0..40 {
        soit x = a[i + 3] * 2.0D + 1.0D;
        o[i] = x * x - a[i];
    }
}
fonction principal() {
    soit a: flottant_64[] = tableau(0);
    soit o: flottant_64[] = tableau(0);
    pour i dans 0..40 { ajouter(a, flottant_64(i)); ajouter(o, 0.0D); }
    afficher("avant");
    f(a, o);
    afficher("après");
}
"""
# tous les cœurs : la même image, le même compte
PARTAGE = """fonction principal() {
    soit n = 0;
    soit o: flottant_64[] = tableau(0);
    pour i dans 0..3001 { ajouter(o, 0.0D); }
    pour p dans 0..3001 {
        soit cr = flottant_64(p % 61) / 24.0D - 2.0D;
        soit ci = flottant_64(p / 61) / 24.0D - 1.0D;
        soit x = 0.0D; soit y = 0.0D; soit k = 0;
        tantque k < 300 && x * x + y * y <= 4.0D {
            soit z = x * x - y * y + cr;
            y = 2.0D * x * y + ci;
            x = z;
            k = k + 1;
        }
        o[p] = x + y * 0.5D;
        n = n + k;
    }
    soit s = 0;
    pour p dans 0..3001 { s = s ^ (bits(o[p]) + p); }
    afficher(n, s);
}
"""


def jouer(src, nom):
    """(la même sortie et la même erreur que la machine Rust ?, par quatre ?, ce qui diffère)"""
    f, x = os.path.join(D, nom + ".vtx"), os.path.join(D, nom + EXE)
    open(f, "w", encoding="utf-8").write(src)
    r = subprocess.run([V, "forger", f, "-o", x], capture_output=True, text=True, encoding="utf-8", env=E)
    if not os.path.exists(x):
        return False, False, (r.stdout + r.stderr)[-400:]
    par4 = b"\xc5\xf8\x77" in open(x, "rb").read()
    try:
        r = subprocess.run([x], capture_output=True, text=True, encoding="utf-8", timeout=60)
        m = subprocess.run([L, f], capture_output=True, text=True, encoding="utf-8", timeout=240, env=E)
    except subprocess.TimeoutExpired:
        return None, par4, "trop long"
    lignes = [re.findall(r"ligne (\d+)", y.stderr)[:1] for y in (r, m)]
    juste = r.stdout == m.stdout and (r.returncode == 0) == (m.returncode == 0) and lignes[0] == lignes[1]
    if juste:
        os.remove(f)
    os.remove(x)
    return juste, par4, (r.returncode, m.returncode, r.stdout[-200:], m.stdout[-200:], r.stderr[-200:], m.stderr[-200:])


fautes, longs, pris = [], 0, 0
for q in range(N_):
    juste, par4, quoi = jouer(prog(GRAINE * 1000 + q), "p%d" % q)
    pris += par4
    longs += juste is None
    if juste is False:
        fautes.append((os.path.join(D, "p%d.vtx" % q), quoi))
if pris < N_ // 3:
    fautes.append(("trop peu de boucles par quatre", pris))
print(("OK   " if not fautes else "ÉCHEC ") + "%d programmes au hasard (graine %d), dont %d avec une boucle par quatre : la sortie de la machine Rust, au bit près%s"
      % (N_, GRAINE, pris, " (%d trop longs)" % longs if longs else ""))
for nom, src in (("les variables de celle qui appelle", GARDE), ("une case hors du tableau : l'erreur et sa ligne", DEHORS), ("huit tours à la fois, sur tous les cœurs", PARTAGE)):
    for tete in ("", "dunon;\n"):
        juste, par4, quoi = jouer(tete + src, "c")
        ok = juste and par4
        print(("OK   " if ok else "ÉCHEC ") + nom + (", en 64 bits" if tete else ""))
        if not ok:
            fautes.append((nom, par4, quoi))
for y in fautes[:4]:
    print("     ", str(y)[:900])
print("Tout est conforme." if not fautes else "%d ÉCHEC(S)" % len(fautes))
sys.exit(1 if fautes else 0)
