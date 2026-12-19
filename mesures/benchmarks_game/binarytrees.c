#include <stdio.h>
#include <stdlib.h>
typedef struct N{struct N*g,*d;}N;
static N*arbre(int p){N*n=malloc(sizeof(N));if(p==0){n->g=n->d=0;}else{n->g=arbre(p-1);n->d=arbre(p-1);}return n;}
static int compter(N*n){return n->g?1+compter(n->g)+compter(n->d):1;}
static void liberer(N*n){if(n->g){liberer(n->g);liberer(n->d);}free(n);}
int main(void){int maxp=14;N*e=arbre(maxp+1);printf("stretch tree of depth %d check: %d\n",maxp+1,compter(e));liberer(e);
 N*l=arbre(maxp);for(int p=4;p<=maxp;p+=2){int it=1<<(maxp-p+4),c=0;for(int i=0;i<it;i++){N*t=arbre(p);c+=compter(t);liberer(t);}
 printf("%d trees of depth %d check: %d\n",it,p,c);}printf("long lived tree of depth %d check: %d\n",maxp,compter(l));return 0;}
