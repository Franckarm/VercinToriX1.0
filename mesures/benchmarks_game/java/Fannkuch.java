public class Fannkuch { public static void main(String[] x){int N=9;int[]perm=new int[16],perm1=new int[16],cnt=new int[16];int maxf=0,cs=0,np=0,r=N;for(int i=0;i<N;i++)perm1[i]=i;
 for(;;){while(r!=1){cnt[r-1]=r;r--;}for(int i=0;i<N;i++)perm[i]=perm1[i];int f=0,k;
  while((k=perm[0])!=0){for(int a=0,b=k;a<b;a++,b--){int t=perm[a];perm[a]=perm[b];perm[b]=t;}f++;}
  if(f>maxf)maxf=f; cs+=(np%2==0)?f:-f;
  for(;;){if(r==N){System.out.println(cs+" "+maxf);return;}int p0=perm1[0];for(int i=0;i<r;i++)perm1[i]=perm1[i+1];perm1[r]=p0;if(--cnt[r]>0)break;r++;}np++;}}}
