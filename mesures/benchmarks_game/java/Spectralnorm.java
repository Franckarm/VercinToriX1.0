public class Spectralnorm { static final int N=200; static double a(int i,int j){return 1.0/((i+j)*(i+j+1)/2+i+1);}
 static void av(double[]v,double[]o){for(int i=0;i<N;i++){double s=0;for(int j=0;j<N;j++)s+=a(i,j)*v[j];o[i]=s;}}
 static void atv(double[]v,double[]o){for(int i=0;i<N;i++){double s=0;for(int j=0;j<N;j++)s+=a(j,i)*v[j];o[i]=s;}}
 public static void main(String[] x){double[]u=new double[N],v=new double[N],t=new double[N];java.util.Arrays.fill(u,1);
  for(int k=0;k<10;k++){av(u,t);atv(t,v);av(v,t);atv(t,u);} double vbv=0,vv=0;for(int i=0;i<N;i++){vbv+=u[i]*v[i];vv+=v[i]*v[i];}
  System.out.printf("%.9f%n",Math.sqrt(vbv/vv));}}
