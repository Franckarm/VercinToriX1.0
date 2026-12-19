#include <stdio.h>
#define N 400
int main(void){int d=0;for(int py=0;py<N;py++){double ci=2.0*py/N-1.0;for(int px=0;px<N;px++){double cr=2.0*px/N-1.5,zr=0,zi=0,tr=0,ti=0;int k=0;
 while(k<50&&tr+ti<=4.0){zi=2*zr*zi+ci;zr=tr-ti+cr;tr=zr*zr;ti=zi*zi;k++;}if(tr+ti<=4.0)d++;}}printf("%d\n",d);return 0;}
