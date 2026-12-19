import sys
sys.setrecursionlimit(10000)
def arbre(p): return (None,None) if p==0 else (arbre(p-1),arbre(p-1))
def compter(n): return 1 if n[0] is None else 1+compter(n[0])+compter(n[1])
maxp=14
print("stretch tree of depth %d check: %d"%(maxp+1,compter(arbre(maxp+1))))
l=arbre(maxp)
for p in range(4,maxp+1,2):
    it=1<<(maxp-p+4); c=sum(compter(arbre(p)) for _ in range(it))
    print("%d trees of depth %d check: %d"%(it,p,c))
print("long lived tree of depth %d check: %d"%(maxp,compter(l)))
