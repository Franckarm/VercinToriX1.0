// 0.859g : les routines du flottant de forge/x64/qflot64.s comparées au calcul de qflot128.rs (Q64), sur des
// millions de nombres tirés au hasard (états, infinis, sous-normaux, exposants extrêmes compris).
//     cd forge/x64/essai && cargo run --release -- 1000000
#[path = "../../../../vtx-rs/src/qflot128.rs"]
#[allow(dead_code)]
mod qflot128;
use qflot128::Q64;
use std::arch::global_asm;
global_asm!(include_str!("../../qflot64.s"), ".att_syntax");
global_asm!(".intel_syntax noprefix",
"t2: mov rax, rdi\n mov rcx, rsi\n call rdx\n ret",
".globl t2", ".att_syntax");
extern "C" { fn t2(a: u64, b: u64, f: usize) -> u64; fn f_add(); fn f_sub(); fn f_mul(); fn f_div(); fn f_cmp(); fn f_neg(); fn f_itof(); fn f_stof(); fn f_ftoi(); fn f_round(); fn f_racine(); }
struct R(u64);
impl R { fn n(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 } }
fn main() {
    let mut r = R(0x9E3779B97F4A7C15);
    let mut err = 0;
    let n: usize = std::env::args().nth(1).map(|s| s.parse().unwrap()).unwrap_or(1000000);
    let gen = |r: &mut R| -> u64 {
        let k = r.n() % 10;
        let st = if k == 0 { r.n() % 4 } else { 1 + r.n() % 2 };
        let ef = match r.n() % 8 { 0 => 0, 1 => 1023, 2 => 1 + r.n() % 3, 3 => 1022 - r.n() % 3, 4 => 537 + r.n() % 60 - 30, _ => r.n() % 1024 };
        let q = match r.n() % 6 { 0 => 0, 1 => r.n() & ((1 << 50) - 1), 2 => (1 << 50) | (r.n() & 7), _ => (1u64 << 50) | (r.n() & ((1u64 << 51) | ((1 << 50) - 1))) };
        let q = if ef == 0 { q & ((1 << 50) - 1) } else if ef != 1023 && q != 0 && q < (1<<50) { q | (1 << 50) } else { q };
        (st << 62) | (ef << 52) | q
    };
    for i in 0..n {
        let a = gen(&mut r);
        let b = if r.n() % 7 == 0 { a ^ (r.n() & 0xFF) } else { gen(&mut r) };
        let ops: [(&str, usize, u128); 4] = [
            ("add", f_add as usize, Q64.add(a as u128, b as u128)),
            ("sub", f_sub as usize, Q64.sub(a as u128, b as u128)),
            ("mul", f_mul as usize, Q64.mul(a as u128, b as u128)),
            ("div", f_div as usize, Q64.div(a as u128, b as u128)),
        ];
        for (nom, f, w) in ops {
            let g = unsafe { t2(a, b, f) };
            if g as u128 != w { err += 1; if err < 20 { println!("{nom} {a:#x} {b:#x} : asm {g:#x} rust {w:#x}"); } }
        }
        let w = Q64.cmp(a as u128, b as u128) as u64;
        let g = unsafe { t2(a, b, f_cmp as usize) };
        if g != w { err += 1; if err < 20 { println!("cmp {a:#x} {b:#x} : asm {g} rust {w}"); } }
        let un: [(&str, usize, u128); 4] = [
            ("neg", f_neg as usize, Q64.neg(a as u128)),
            ("ftoi", f_ftoi as usize, Q64.vers_entier(a as u128, false, 64)),
            ("round", f_round as usize, Q64.vers_entier(a as u128, true, 64)),
            ("racine", f_racine as usize, Q64.racine(a as u128)),
        ];
        for (nom, f, w) in un {
            let g = unsafe { t2(a, 0, f) };
            if g as u128 != w { err += 1; if err < 20 { println!("{nom} {a:#x} : asm {g:#x} rust {w:#x}"); } }
        }
        let v = if i % 3 == 0 { r.n() >> (r.n() % 64) } else { r.n() };
        let w = Q64.de_entier(v as u128, 64, false);
        let g = unsafe { t2(v, 0, f_itof as usize) };
        if g as u128 != w { err += 1; if err < 20 { println!("itof {v:#x} : asm {g:#x} rust {w:#x}"); } }
        let w = Q64.de_entier(v as u128, 64, true);
        let g = unsafe { t2(v, 0, f_stof as usize) };
        if g as u128 != w { err += 1; if err < 20 { println!("stof {v:#x} : asm {g:#x} rust {w:#x}"); } }
    }
    let un = 0x8000000000000000u64 | (537u64 << 52) | (1u64 << 50); let deux = unsafe { t2(un, un, f_add as usize) }; println!("1+1 = {deux:#x}, rust {:#x}; racine(2) asm {:#x}", Q64.add(un as u128, un as u128), unsafe { t2(deux, 0, f_racine as usize) });
    println!("{n} essais, {err} écarts");
}
