// Barnes-Hut : l'arbre binaire (8 enfants, 8 niveaux) contre l'arbre des quits (64 enfants, 4 niveaux) ;
// le centre de masse contre le centre géométrique (le coin des cases du milieu)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define N 4000
double px[N],py[N],pz[N],m[N],fx[N],fy[N],fz[N],gx[N],gy[N],gz[N];
typedef struct Noeud{ double cx,cy,cz,ox,oy,oz,taille,masse; int premier,nb; int enf[64]; int nenf; } Noeud;
Noeud *nd; int nn; int *idx;
long inter;
int K; // 2 : binaire ; 4 : quits
int construire(int deb,int n,double ox,double oy,double oz,double t){
  int me=nn++; Noeud*a=&nd[me]; a->ox=ox;a->oy=oy;a->oz=oz;a->taille=t;a->premier=deb;a->nb=n;a->nenf=0;
  double M=0,X=0,Y=0,Z=0; for(int i=deb;i<deb+n;i++){int b=idx[i];M+=m[b];X+=m[b]*px[b];Y+=m[b]*py[b];Z+=m[b]*pz[b];}
  a->masse=M;a->cx=X/M;a->cy=Y/M;a->cz=Z/M;
  if(n<=1||t<=1.0/64) return me;
  double s=t/K; int nb=K*K*K;
  // tri par case
  int *tmp=malloc(sizeof(int)*n); int cnt[64]={0},off[64];
  for(int i=0;i<n;i++){int b=idx[deb+i];int cx=(int)((px[b]-ox)/s),cy=(int)((py[b]-oy)/s),cz=(int)((pz[b]-oz)/s);
    if(cx>=K)cx=K-1;if(cy>=K)cy=K-1;if(cz>=K)cz=K-1;cnt[(cx*K+cy)*K+cz]++;}
  off[0]=0;for(int c=1;c<nb;c++)off[c]=off[c-1]+cnt[c-1];
  int pos[64];for(int c=0;c<nb;c++)pos[c]=off[c];
  for(int i=0;i<n;i++){int b=idx[deb+i];int cx=(int)((px[b]-ox)/s),cy=(int)((py[b]-oy)/s),cz=(int)((pz[b]-oz)/s);
    if(cx>=K)cx=K-1;if(cy>=K)cy=K-1;if(cz>=K)cz=K-1;tmp[pos[(cx*K+cy)*K+cz]++]=b;}
  for(int i=0;i<n;i++)idx[deb+i]=tmp[i]; free(tmp);
  for(int c=0;c<nb;c++) if(cnt[c]){int cx=c/(K*K),cy=(c/K)%K,cz=c%K;
    int e=construire(deb+off[c],cnt[c],ox+cx*s,oy+cy*s,oz+cz*s,s); nd[me].enf[nd[me].nenf++]=e;}
  return me;
}
double TH; int GEO;
void force(int a,int b,double*f){
  Noeud*q=&nd[a];
  double cx=GEO?q->ox+q->taille/2:q->cx, cy=GEO?q->oy+q->taille/2:q->cy, cz=GEO?q->oz+q->taille/2:q->cz;
  double dx=cx-px[b],dy=cy-py[b],dz=cz-pz[b],d2=dx*dx+dy*dy+dz*dz+1e-4,d=sqrt(d2);
  if(q->nb==1||(q->nenf==0)||q->taille/d<TH){
    if(q->nb==1&&idx[q->premier]==b)return;
    if(q->nenf==0&&q->nb>1){ for(int i=q->premier;i<q->premier+q->nb;i++){int c=idx[i]; if(c==b)continue;
        double ex=px[c]-px[b],ey=py[c]-py[b],ez=pz[c]-pz[b],e2=ex*ex+ey*ey+ez*ez+1e-4,ee=m[c]/(e2*sqrt(e2));f[0]+=ex*ee;f[1]+=ey*ee;f[2]+=ez*ee;inter++;} return;}
    double k=q->masse/(d2*d); f[0]+=dx*k;f[1]+=dy*k;f[2]+=dz*k; inter++; return;}
  for(int e=0;e<q->nenf;e++) force(q->enf[e],b,f);
}
int main(){
  srand(7);
  for(int i=0;i<N;i++){ // une sphère de Plummer dans le cube de 256
    double r; do{ double u=(rand()+1.0)/(RAND_MAX+2.0); r=20.0/sqrt(pow(u,-2.0/3)-1);}while(r>120);
    double c=2*((double)rand()/RAND_MAX)-1, ph=6.283185307*rand()/RAND_MAX, s=sqrt(1-c*c);
    px[i]=128+r*s*cos(ph);py[i]=128+r*s*sin(ph);pz[i]=128+r*c;m[i]=1.0/N;}
  // le direct
  for(int i=0;i<N;i++){double a=0,b=0,c=0;for(int j=0;j<N;j++)if(j!=i){double ex=px[j]-px[i],ey=py[j]-py[i],ez=pz[j]-pz[i],e2=ex*ex+ey*ey+ez*ez+1e-4,ee=m[j]/(e2*sqrt(e2));a+=ex*ee;b+=ey*ee;c+=ez*ee;}gx[i]=a;gy[i]=b;gz[i]=c;}
  nd=malloc(sizeof(Noeud)*N*80); idx=malloc(sizeof(int)*N);
  printf("N=%d, le direct : %ld interactions\n",N,(long)N*(N-1));
  for(K=2;K<=4;K+=2) for(GEO=0;GEO<=1;GEO++) for(int t=0;t<4;t++){
    double ths[4]={0.3,0.5,0.7,1.0}; TH=ths[t];
    for(int i=0;i<N;i++)idx[i]=i; nn=0; construire(0,N,0,0,0,256);
    inter=0; double err=0;
    for(int b=0;b<N;b++){double f[3]={0,0,0};force(0,b,f);
      double e=sqrt((f[0]-gx[b])*(f[0]-gx[b])+(f[1]-gy[b])*(f[1]-gy[b])+(f[2]-gz[b])*(f[2]-gz[b]))/sqrt(gx[b]*gx[b]+gy[b]*gy[b]+gz[b]*gz[b]); err+=e;}
    printf("%s, %s, theta %.1f : %ld interactions (%.1f %% du direct), erreur moyenne %.3f %%, %d noeuds\n",
      K==2?"binaire (8 enfants)":"quits (64 enfants)",GEO?"centre géométrique":"centre de masse",TH,inter,100.0*inter/((double)N*(N-1)),100*err/N,nn);
  }
}
