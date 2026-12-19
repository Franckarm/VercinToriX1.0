#include <stdio.h>
#include <math.h>
#define N 100000
int main(void){
  double pi4=4*M_PI*M_PI, an=365.24;
  double x[5]={0,4.84143144246472090,8.34336671824457987,12.8943695621391310,15.3796971148509165};
  double y[5]={0,-1.16032004402742839,4.12479856412430479,-15.1111514016986312,-25.9193146099879641};
  double z[5]={0,-0.103622044471123109,-0.403523417114321381,-0.223307578892655734,0.179258772950371181};
  double vx[5]={0,0.00166007664274403694*an,-0.00276742510726862411*an,0.00296460137564761618*an,0.00268067772490389322*an};
  double vy[5]={0,0.00769901118419740425*an,0.00499852801234917238*an,0.00237847173959480950*an,0.00162824170038242295*an};
  double vz[5]={0,-0.0000690460016972063023*an,0.0000230417297573763929*an,-0.0000296589568540237556*an,-0.0000951592254519715870*an};
  double m[5]={pi4,0.000954791938424326609*pi4,0.000285885980666130812*pi4,0.0000436624404335156298*pi4,0.0000515138902046611451*pi4};
  double px=0,py=0,pz=0; for(int i=0;i<5;i++){px+=vx[i]*m[i];py+=vy[i]*m[i];pz+=vz[i]*m[i];}
  vx[0]=-px/pi4; vy[0]=-py/pi4; vz[0]=-pz/pi4;
  for(int t=0;t<2;t++){
    if(t==1) for(int s=0;s<N;s++){
      for(int i=0;i<5;i++) for(int j=i+1;j<5;j++){double dx=x[i]-x[j],dy=y[i]-y[j],dz=z[i]-z[j],d2=dx*dx+dy*dy+dz*dz,mag=0.01/(d2*sqrt(d2));
        vx[i]-=dx*m[j]*mag;vy[i]-=dy*m[j]*mag;vz[i]-=dz*m[j]*mag;vx[j]+=dx*m[i]*mag;vy[j]+=dy*m[i]*mag;vz[j]+=dz*m[i]*mag;}
      for(int i=0;i<5;i++){x[i]+=0.01*vx[i];y[i]+=0.01*vy[i];z[i]+=0.01*vz[i];}}
    double e=0; for(int i=0;i<5;i++){e+=0.5*m[i]*(vx[i]*vx[i]+vy[i]*vy[i]+vz[i]*vz[i]);
      for(int j=i+1;j<5;j++){double dx=x[i]-x[j],dy=y[i]-y[j],dz=z[i]-z[j];e-=m[i]*m[j]/sqrt(dx*dx+dy*dy+dz*dz);}}
    printf("%.9f\n",e);}
  return 0;}
