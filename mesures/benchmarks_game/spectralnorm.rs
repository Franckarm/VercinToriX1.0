const N: usize = 200;
fn a(i:usize,j:usize)->f64{1.0/(((i+j)*(i+j+1)/2+i+1) as f64)}
fn av(v:&[f64],o:&mut [f64]){for i in 0..N{let mut s=0.0;for j in 0..N{s+=a(i,j)*v[j];}o[i]=s;}}
fn atv(v:&[f64],o:&mut [f64]){for i in 0..N{let mut s=0.0;for j in 0..N{s+=a(j,i)*v[j];}o[i]=s;}}
fn main(){let mut u=vec![1.0;N];let mut v=vec![0.0;N];let mut t=vec![0.0;N];
 for _ in 0..10{av(&u,&mut t);atv(&t,&mut v);av(&v,&mut t);atv(&t,&mut u);}
 let (mut vbv,mut vv)=(0.0,0.0);for i in 0..N{vbv+=u[i]*v[i];vv+=v[i]*v[i];}println!("{:.9}",(vbv/vv).sqrt());}
