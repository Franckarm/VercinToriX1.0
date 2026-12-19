N=9
perm1=list(range(N)); cnt=[0]*16; maxf=0; cs=0; np_=0; r=N
while True:
    while r!=1: cnt[r-1]=r; r-=1
    perm=perm1[:]; f=0; k=perm[0]
    while k:
        perm[:k+1]=perm[k::-1]; f+=1; k=perm[0]
    maxf=max(maxf,f); cs+= f if np_%2==0 else -f
    fin=False
    while True:
        if r==N: fin=True; break
        p0=perm1.pop(0); perm1.insert(r,p0); cnt[r]-=1
        if cnt[r]>0: break
        r+=1
    if fin: break
    np_+=1
print(cs,maxf)
