// 0.859h : les routines des flottants de forge/x64/qflot.s (Q32, Q64, Q128 et les conversions) comparées au calcul
// de qflot128.rs, sur des millions de nombres tirés au hasard (états, infinis, sous-normaux, exposants extrêmes).
// Linux seulement (l'appel de System V).    cd forge/x64/essai && cargo run --release -- 300000
#[path = "../../../../vtx-rs/src/qflot128.rs"]
#[allow(dead_code)]
mod qflot128;
use qflot128::{Fmt, Q128, Q32, Q64};
use std::arch::global_asm;
global_asm!(include_str!("../../qflot.s"), ".att_syntax");
global_asm!(".intel_syntax noprefix",
".globl t2", "t2: mov rax, rdi\n mov rcx, rsi\n call rdx\n ret",
".globl tx", "tx: mov rax, rdi\n mov r9, rdx\n mov rdx, rsi\n mov rsi, rcx\n mov rcx, r9\n call r8\n ret",
".globl td", "td: mov rax, rdi\n call rsi\n movq rax, xmm0\n ret",
".globl tp", "tp: movq xmm0, rdi\n call rsi\n ret",
".globl to", "to: movq xmm0, rdi\n movq xmm1, rsi\n call rdx\n movq rax, xmm0\n ret",
".att_syntax");
extern "C" {
    fn td(a: u64, f: usize) -> u64;
    fn tp(x: u64, f: usize) -> u64;
    fn to(x: u64, y: u64, f: usize) -> u64;
    fn t2(a: u64, b: u64, f: usize) -> u64;
    fn tx(alo: u64, ahi: u64, blo: u64, bhi: u64, f: usize) -> u128;
}
macro_rules! ext { ($($n:ident),*) => { extern "C" { $(fn $n();)* } } }
ext!(q32_add, q32_sub, q32_mul, q32_div, q32_cmp, q32_neg, q32_itof, q32_stof64, q32_stof128, q32_ftoi64, q32_round64,
     q32_ftoi128, q32_round128, q32_racine,
     f_add, f_sub, f_mul, f_div, f_cmp, f_neg, f_itof, f_stof64, f_stof128, f_ftoi64, f_round64, f_ftoi128, f_round128,
     f_racine,
     x_add, x_sub, x_mul, x_div, x_cmp, x_neg, x_itof, x_stof64, x_stof128, x_ftoi128, x_round128, x_racine,
     q32_vers_f, q32_vers_x, f_vers_q32, f_vers_x, x_vers_q32, x_vers_f, f_utf8,
     q32_d, q32_pack, q32_add_d, q32_sub_d, q32_mul_d, q32_div_d, f_d, f_pack, f_add_d, f_sub_d, f_mul_d, f_div_d);
struct R(u64);
impl R { fn n(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 } }
fn r128(r: &mut R) -> u128 { ((r.n() as u128) << 64) | r.n() as u128 }
fn gen(r: &mut R, f: &Fmt) -> u128 {
    let p = f.p as u32;
    let emax = (1u128 << f.ebits) - 1;
    let b = f.biais as u128;
    let st: u128 = if r.n() % 10 == 0 { (r.n() % 4) as u128 } else { 1 + (r.n() % 2) as u128 };
    let ef: u128 = match r.n() % 8 { 0 => 0, 1 => emax, 2 => 1 + (r.n() % 3) as u128, 3 => emax - 1 - (r.n() % 3) as u128,
        4 => b + (r.n() % 60) as u128 - 30, _ => r128(r) % (emax + 1) };
    let mm = (1u128 << p) - 1;
    let q: u128 = match r.n() % 6 { 0 => 0, 1 => r128(r) & ((1 << (p - 2)) - 1), 2 => (1 << (p - 2)) | (r.n() & 7) as u128,
        _ => (1u128 << (p - 2)) | (r128(r) & mm) };
    let q = q & mm;
    let q = if ef == 0 { q & ((1 << (p - 2)) - 1) } else if ef != emax && q != 0 && q < (1 << (p - 2)) { q | (1 << (p - 2)) } else { q };
    (st << (f.taille - 2)) | (ef << p) | q
}
fn main() {
    let mut r = R(0x9E3779B97F4A7C15);
    let n: usize = std::env::args().nth(1).map(|s| s.parse().unwrap()).unwrap_or(100000);
    let mut err = 0usize;
    let mut ecart = |nom: &str, a: u128, b: u128, g: u128, w: u128| {
        if g != w { err += 1; if err < 30 { println!("{nom} {a:#x} {b:#x} : asm {g:#x} rust {w:#x}"); } }
    };
    for (fm, nom) in [(Q32, "q32"), (Q64, "q64")] {
        let ops: [usize; 14] = if nom == "q32" {
            [q32_add as usize, q32_sub as usize, q32_mul as usize, q32_div as usize, q32_cmp as usize, q32_neg as usize,
             q32_racine as usize, q32_ftoi64 as usize, q32_round64 as usize, q32_ftoi128 as usize, q32_round128 as usize,
             q32_itof as usize, q32_stof64 as usize, q32_stof128 as usize]
        } else {
            [f_add as usize, f_sub as usize, f_mul as usize, f_div as usize, f_cmp as usize, f_neg as usize,
             f_racine as usize, f_ftoi64 as usize, f_round64 as usize, f_ftoi128 as usize, f_round128 as usize,
             f_itof as usize, f_stof64 as usize, f_stof128 as usize]
        };
        for _ in 0..n {
            let a = gen(&mut r, &fm);
            let b = if r.n() % 7 == 0 { a ^ (r.n() & 0xFF) as u128 } else { gen(&mut r, &fm) };
            let s = |f: usize| unsafe { t2(a as u64, b as u64, f) } as u128;
            ecart(&format!("{nom} add"), a, b, s(ops[0]), fm.add(a, b));
            ecart(&format!("{nom} sub"), a, b, s(ops[1]), fm.sub(a, b));
            ecart(&format!("{nom} mul"), a, b, s(ops[2]), fm.mul(a, b));
            ecart(&format!("{nom} div"), a, b, s(ops[3]), fm.div(a, b));
            ecart(&format!("{nom} cmp"), a, b, s(ops[4]), fm.cmp(a, b));
            ecart(&format!("{nom} neg"), a, b, s(ops[5]), fm.neg(a));
            ecart(&format!("{nom} racine"), a, b, s(ops[6]), fm.racine(a));
            ecart(&format!("{nom} ftoi64"), a, b, s(ops[7]), fm.vers_entier(a, false, 64));
            ecart(&format!("{nom} round64"), a, b, s(ops[8]), fm.vers_entier(a, true, 64));
            let w = |f: usize| unsafe { tx(a as u64, 0, 0, 0, f) };
            ecart(&format!("{nom} ftoi128"), a, b, w(ops[9]), fm.vers_entier(a, false, 128));
            ecart(&format!("{nom} round128"), a, b, w(ops[10]), fm.vers_entier(a, true, 128));
            let v = r128(&mut r) >> (r.n() % 128);
            let g = unsafe { tx(v as u64, (v >> 64) as u64, 0, 0, ops[11]) };
            ecart(&format!("{nom} itof"), v, 0, g & fm.masque(), fm.de_entier(v, 128, false));
            let g = unsafe { tx(v as u64, 0, 0, 0, ops[12]) };
            ecart(&format!("{nom} stof64"), v, 0, g & fm.masque(), fm.de_entier(v as u64 as u128, 64, true));
            let g = unsafe { tx(v as u64, (v >> 64) as u64, 0, 0, ops[13]) };
            ecart(&format!("{nom} stof128"), v, 0, g & fm.masque(), fm.de_entier(v, 128, true));
        }
    }
    for _ in 0..n {
        let a = gen(&mut r, &Q128);
        let b = if r.n() % 7 == 0 { a ^ (r.n() & 0xFF) as u128 } else { gen(&mut r, &Q128) };
        let x = |f: usize| unsafe { tx(a as u64, (a >> 64) as u64, b as u64, (b >> 64) as u64, f) };
        ecart("x add", a, b, x(x_add as usize), Q128.add(a, b));
        ecart("x sub", a, b, x(x_sub as usize), Q128.sub(a, b));
        ecart("x mul", a, b, x(x_mul as usize), Q128.mul(a, b));
        ecart("x div", a, b, x(x_div as usize), Q128.div(a, b));
        ecart("x cmp", a, b, x(x_cmp as usize), Q128.cmp(a, b));
        ecart("x neg", a, b, x(x_neg as usize), Q128.neg(a));
        ecart("x racine", a, b, x(x_racine as usize), Q128.racine(a));
        ecart("x ftoi128", a, b, x(x_ftoi128 as usize), Q128.vers_entier(a, false, 128));
        ecart("x round128", a, b, x(x_round128 as usize), Q128.vers_entier(a, true, 128));
        let v = r128(&mut r) >> (r.n() % 128);
        ecart("x itof", v, 0, unsafe { tx(v as u64, (v >> 64) as u64, 0, 0, x_itof as usize) }, Q128.de_entier(v, 128, false));
        ecart("x stof128", v, 0, unsafe { tx(v as u64, (v >> 64) as u64, 0, 0, x_stof128 as usize) }, Q128.de_entier(v, 128, true));
        ecart("x stof64", v, 0, unsafe { tx(v as u64, 0, 0, 0, x_stof64 as usize) }, Q128.de_entier(v as u64 as u128, 64, true));
        // les conversions
        let a32 = gen(&mut r, &Q32);
        let a64 = gen(&mut r, &Q64);
        let c = |v: u128, f: usize| unsafe { tx(v as u64, (v >> 64) as u64, 0, 0, f) };
        ecart("q32->q64", a32, 0, c(a32, q32_vers_f as usize) & Q64.masque(), Q32.vers(&Q64, a32));
        ecart("q32->q128", a32, 0, c(a32, q32_vers_x as usize), Q32.vers(&Q128, a32));
        ecart("q64->q32", a64, 0, c(a64, f_vers_q32 as usize) & Q32.masque(), Q64.vers(&Q32, a64));
        ecart("q64->q128", a64, 0, c(a64, f_vers_x as usize), Q64.vers(&Q128, a64));
        ecart("q128->q32", a, 0, c(a, x_vers_q32 as usize) & Q32.masque(), Q128.vers(&Q32, a));
        ecart("q128->q64", a, 0, c(a, x_vers_f as usize) & Q64.masque(), Q128.vers(&Q64, a));
        let ch = (r.n() % 0x120000) as u32;
        let w: Vec<u8> = char::from_u32(ch).map(|c| c.to_string().into_bytes()).unwrap_or_default();
        let g = unsafe { tx(0, 0, ch as u64, 0, f_utf8 as usize) };
        let mut wv = 0u128; for (k, &o) in w.iter().enumerate() { wv |= (o as u128) << (8 * k); }
        wv |= (w.len() as u128) << 64;
        ecart("utf8", ch as u128, 0, g & 0xFFFF_FFFF | (g >> 64) << 64, wv);
    }
    let un = Q128.de_entier(1, 128, false); let trois = Q128.de_entier(3, 128, false); let deux = Q128.de_entier(2, 128, false);
    let q = unsafe { tx(un as u64, (un >> 64) as u64, trois as u64, (trois >> 64) as u64, x_div as usize) };
    let rc = unsafe { tx(deux as u64, (deux >> 64) as u64, 0, 0, x_racine as usize) };
    println!("1/3 : {q:#x} (rust {:#x}) ; racine 2 : {rc:#x} (rust {:#x})", Q128.div(un, trois), Q128.racine(deux));
    // 0.859i : les déballés
    let memef = |a: f64, b: u64| -> bool { (a.is_nan() && f64::from_bits(b).is_nan()) || a.to_bits() == b };
    for (fm, nom) in [(Q32, "q32"), (Q64, "q64")] {
        let (fd, fp, fa, fs, fmu, fdv) = if nom == "q32" {
            (q32_d as usize, q32_pack as usize, q32_add_d as usize, q32_sub_d as usize, q32_mul_d as usize, q32_div_d as usize)
        } else {
            (f_d as usize, f_pack as usize, f_add_d as usize, f_sub_d as usize, f_mul_d as usize, f_div_d as usize)
        };
        for _ in 0..n {
            let a = gen(&mut r, &fm);
            let b = if r.n() % 7 == 0 { a ^ (r.n() & 0xFF) as u128 } else { gen(&mut r, &fm) };
            let (x, y) = (fm.d(a), fm.d(b));
            let gx = unsafe { td(a as u64, fd) };
            if !memef(x, gx) { err += 1; if err < 40 { println!("{nom} d {a:#x} : asm {gx:#x} rust {:#x}", x.to_bits()); } }
            if false && !x.is_nan() {
                let gp = unsafe { tp(x.to_bits(), fp) } as u128 & fm.masque();
                let wp = fm.pack(x);
                if gp != wp { err += 1; if err < 40 { println!("{nom} pack {a:#x} : asm {gp:#x} rust {wp:#x}"); } }
            }
            for (o, f) in [(0, fa), (1, fs), (2, fmu), (3, fdv)] {
                let w = match o { 0 => fm.add_d(x, y), 1 => fm.sub_d(x, y), 2 => fm.mul_d(x, y), _ => fm.div_d(x, y) };
                let g = unsafe { to(x.to_bits(), y.to_bits(), f) };
                if !memef(w, g) { err += 1; if err < 40 { println!("{nom} op{o} {a:#x} {b:#x} : asm {g:#x} rust {:#x}", w.to_bits()); } }
                if !w.is_nan() {
                    let gp = unsafe { tp(w.to_bits(), fp) } as u128 & fm.masque();
                    let wp = fm.pack(w);
                    let exact = match o { 0 => fm.add(a, b), 1 => fm.sub(a, b), 2 => fm.mul(a, b), _ => fm.div(a, b) };
                    if gp != wp || wp != exact { err += 1; if err < 40 { println!("{nom} pack op{o} {a:#x} {b:#x} : asm {gp:#x} rust {wp:#x} exact {exact:#x}"); } }
                }
            }
        }
    }
    println!("{n} tirages par format, {err} écarts");
}
#[test]
fn rien() {}
