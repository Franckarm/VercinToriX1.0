import math
N=200
def a(i,j): return 1.0/((i+j)*(i+j+1)//2+i+1)
def av(v): return [sum(a(i,j)*v[j] for j in range(N)) for i in range(N)]
def atv(v): return [sum(a(j,i)*v[j] for j in range(N)) for i in range(N)]
u=[1.0]*N
for k in range(10):
    v=atv(av(u)); u=atv(av(v))
print("%.9f"%math.sqrt(sum(u[i]*v[i] for i in range(N))/sum(x*x for x in v)))
