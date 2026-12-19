public class Binarytrees { static final class N{N g,d;N(N g,N d){this.g=g;this.d=d;}}
 static N arbre(int p){return p==0?new N(null,null):new N(arbre(p-1),arbre(p-1));}
 static int compter(N n){return n.g==null?1:1+compter(n.g)+compter(n.d);}
 public static void main(String[] a){int maxp=14;System.out.println("stretch tree of depth "+(maxp+1)+" check: "+compter(arbre(maxp+1)));N l=arbre(maxp);
  for(int p=4;p<=maxp;p+=2){int it=1<<(maxp-p+4),c=0;for(int i=0;i<it;i++)c+=compter(arbre(p));System.out.println(it+" trees of depth "+p+" check: "+c);}
  System.out.println("long lived tree of depth "+maxp+" check: "+compter(l));}}
