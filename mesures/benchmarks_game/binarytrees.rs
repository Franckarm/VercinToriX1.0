struct N{g:Option<Box<N>>,d:Option<Box<N>>}
fn arbre(p:u32)->Box<N>{if p==0{Box::new(N{g:None,d:None})}else{Box::new(N{g:Some(arbre(p-1)),d:Some(arbre(p-1))})}}
fn compter(n:&N)->u32{match (&n.g,&n.d){(Some(g),Some(d))=>1+compter(g)+compter(d),_=>1}}
fn main(){let maxp=14;println!("stretch tree of depth {} check: {}",maxp+1,compter(&arbre(maxp+1)));let l=arbre(maxp);
 let mut p=4;while p<=maxp{let it=1<<(maxp-p+4);let mut c=0;for _ in 0..it{c+=compter(&arbre(p));}
 println!("{} trees of depth {} check: {}",it,p,c);p+=2;}println!("long lived tree of depth {} check: {}",maxp,compter(&l));}
