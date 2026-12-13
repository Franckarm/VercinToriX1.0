# le noyau de la présentation (l'écran de l'étage 1 -> l'image de la fenêtre), SPIR-V 1.0 écrit à la main
import struct, sys
W=[]
nid=[1]
def new():
    nid[0]+=1; return nid[0]-1
def ins(op,*a):
    W.append(((len(a)+1)<<16)|op); W.extend(a)
def strw(s):
    b=s.encode()+b'\0'
    b+=b'\0'*((4-len(b)%4)%4)
    return list(struct.unpack('<%dI'%(len(b)//4),b))
head=[];deco=[];types=[];code=[]
def put(lst,op,*a):
    lst.append(((len(a)+1)<<16)|op); lst.extend(a)
main=new(); gid=new()
tvoid=new(); tfn=new(); tbool=new(); tu=new(); tv3=new(); tpv3=new()
tarr=new(); tst=new(); tpst=new(); tpu=new()
src=new(); dst=new(); par=new()
put(head,17,1)                     # Capability Shader
put(head,14,0,1)                   # MemoryModel Logical GLSL450
put(head,15,5,main,*strw("main"),gid)
put(head,16,main,17,64,1,1)        # LocalSize 64 1 1
put(deco,71,gid,11,28)             # BuiltIn GlobalInvocationId
put(deco,71,tarr,6,4)              # ArrayStride 4
put(deco,72,tst,0,35,0)            # Offset 0
put(deco,71,tst,3)                 # BufferBlock
for v,b in ((src,0),(dst,1),(par,2)):
    put(deco,71,v,34,0); put(deco,71,v,33,b)
put(types,19,tvoid); put(types,33,tfn,tvoid); put(types,20,tbool)
put(types,21,tu,32,0); put(types,23,tv3,tu,3); put(types,32,tpv3,1,tv3)
put(types,29,tarr,tu); put(types,30,tst,tarr); put(types,32,tpst,2,tst); put(types,32,tpu,2,tu)
consts={}
def c(v):
    if v not in consts:
        i=new(); consts[v]=i; put(types,43,tu,i,v)
    return consts[v]
put(types,59,tpv3,gid,1); put(types,59,tpst,src,2); put(types,59,tpst,dst,2); put(types,59,tpst,par,2)
def op(o,t,*a):
    r=new(); put(code,o,t,r,*a); return r
lab=new()
put(code,54,tvoid,main,0,tfn); put(code,248,lab)
def p(k):
    ptr=op(65,tpu,par,c(0),c(k)); return op(61,tu,ptr)
v3=op(61,tv3,gid)
gx=op(81,tu,v3,0); gy=op(81,tu,v3,1)
base=p(0); l=p(1); h=p(2); k=p(3); Wd=p(4); Hd=p(5); swap=p(6); rang=p(7)
idx=op(128,tu,gx,op(132,tu,gy,rang))
tot=op(132,tu,Wd,Hd)
dans=op(176,tbool,idx,tot)
X=op(137,tu,idx,Wd); Y=op(134,tu,idx,Wd)
sx=op(134,tu,X,k); sy=op(134,tu,Y,k)
ok=op(167,tbool,op(176,tbool,sx,l),op(176,tbool,sy,h))
i=op(128,tu,op(132,tu,sy,l),sx)
i=op(169,tu,ok,i,c(0))
w2=op(128,tu,base,op(132,tu,i,c(2)))
lo=op(61,tu,op(65,tpu,src,c(0),w2))
hi=op(61,tu,op(65,tpu,src,c(0),op(128,tu,w2,c(1))))
r=op(194,tu,hi,c(24)); g=op(199,tu,op(194,tu,hi,c(8)),c(255)); b=op(194,tu,lo,c(24))
# 0.892 : le regard du Druide : l'état Belnap du point (un mot par point, à p8 ; p9 = 1 si le regard est ouvert) ;
# inconnu (0) : assombri et bleui ; variable (3) : assombri et teinté de magenta ; vrai et faux : tels quels
pb=p(8); vu=p(9)
et=op(199,tu,op(61,tu,op(65,tpu,src,c(0),op(128,tu,pb,op(132,tu,i,c(2))))),c(3))
regard=op(171,tbool,vu,c(0))
estI=op(167,tbool,regard,op(170,tbool,et,c(0)))
estV=op(167,tbool,regard,op(170,tbool,et,c(3)))
teint=op(166,tbool,estI,estV)
r=op(169,tu,teint,op(128,tu,op(194,tu,r,c(1)),op(169,tu,estV,c(128),c(0))),r)
g=op(169,tu,teint,op(194,tu,g,c(1)),g)
b=op(169,tu,teint,op(128,tu,op(194,tu,b,c(1)),c(128)),b)
bgra=op(197,tu,op(197,tu,b,op(196,tu,g,c(8))),op(197,tu,op(196,tu,r,c(16)),c(0xFF000000)))
rgba=op(197,tu,op(197,tu,r,op(196,tu,g,c(8))),op(197,tu,op(196,tu,b,c(16)),c(0xFF000000)))
px=op(169,tu,op(171,tbool,swap,c(0)),rgba,bgra)
px=op(169,tu,ok,px,c(0xFF000000))
oui=new(); fin=new()
put(code,247,fin,0); put(code,250,dans,oui,fin)
put(code,248,oui)
put(code,62,op(65,tpu,dst,c(0),idx),px)
put(code,249,fin)
put(code,248,fin); put(code,253); put(code,56)
words=[0x07230203,0x00010000,0,nid[0],0]+head+deco+types+code
out=sys.argv[1] if len(sys.argv) > 1 else 'noyau_ecran.vtx'
with open(out,'w',encoding='utf-8') as f:
    f.write("// 0.891 : le noyau de la présentation (écrit par outils/noyau_ecran.py) : l'écran de l'étage 1 (des points\n")
    f.write("// #RRRRGGGGBBBBAAAA de 64 bits, lus en deux mots de 32 : le prisme) -> les points de 32 bits de l'image de la\n")
    f.write("// fenêtre (BGRA, ou RGBA), agrandie k fois. Rend sa taille en octets.\n")
    f.write("fonction __xk_ec_noyau(d) {\n")
    for n,w_ in enumerate(words):
        f.write("    __natif(20, d + %d, %d);\n"%(4*n,w_))
    f.write("    retour %d;\n}\n"%(4*len(words)))
print(len(words))

