const N: usize = 400;
fn main(){let mut d=0;for py in 0..N{let ci=2.0*py as f64/N as f64-1.0;for px in 0..N{let cr=2.0*px as f64/N as f64-1.5;
 let (mut zr,mut zi,mut tr,mut ti)=(0.0f64,0.0f64,0.0f64,0.0f64);let mut k=0;
 while k<50&&tr+ti<=4.0{zi=2.0*zr*zi+ci;zr=tr-ti+cr;tr=zr*zr;ti=zi*zi;k+=1;}if tr+ti<=4.0{d+=1;}}}println!("{}",d);}
