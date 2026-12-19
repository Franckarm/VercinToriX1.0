#include <stdio.h>
#define N 9
int main(void){int perm[16],perm1[16],cnt[16],maxf=0,cs=0,np=0,r=N;for(int i=0;i<N;i++)perm1[i]=i;
 for(;;){while(r!=1){cnt[r-1]=r;r--;}for(int i=0;i<N;i++)perm[i]=perm1[i];int f=0,k;
  while((k=perm[0])!=0){for(int a=0,b=k;a<b;a++,b--){int t=perm[a];perm[a]=perm[b];perm[b]=t;}f++;}
  if(f>maxf)maxf=f; cs+= (np%2==0)?f:-f;
  for(;;){if(r==N){printf("%d %d\n",cs,maxf);return 0;}int p0=perm1[0];for(int i=0;i<r;i++)perm1[i]=perm1[i+1];perm1[r]=p0;
   if(--cnt[r]>0)break;r++;}np++;}}
