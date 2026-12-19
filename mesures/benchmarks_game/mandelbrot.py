N=400; d=0
for py in range(N):
    ci=2.0*py/N-1.0
    for px in range(N):
        cr=2.0*px/N-1.5; zr=zi=tr=ti=0.0; k=0
        while k<50 and tr+ti<=4.0:
            zi=2*zr*zi+ci; zr=tr-ti+cr; tr=zr*zr; ti=zi*zi; k+=1
        if tr+ti<=4.0: d+=1
print(d)
