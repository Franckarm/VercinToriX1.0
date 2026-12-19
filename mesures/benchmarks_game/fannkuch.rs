const N: usize = 9;
fn main(){let mut perm=[0usize;16];let mut perm1=[0usize;16];let mut cnt=[0usize;16];let (mut maxf,mut cs,mut np,mut r)=(0i64,0i64,0u64,N);
 for i in 0..N{perm1[i]=i;}
 loop{while r!=1{cnt[r-1]=r;r-=1;}perm[..N].copy_from_slice(&perm1[..N]);let mut f=0i64;
  loop{let k=perm[0];if k==0{break;}perm[..=k].reverse();f+=1;}
  if f>maxf{maxf=f;} if np%2==0{cs+=f;}else{cs-=f;}
  loop{if r==N{println!("{} {}",cs,maxf);return;}let p0=perm1[0];for i in 0..r{perm1[i]=perm1[i+1];}perm1[r]=p0;
   cnt[r]-=1;if cnt[r]>0{break;}r+=1;}np+=1;}}
