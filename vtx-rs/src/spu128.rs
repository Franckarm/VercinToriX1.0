// Lugus, le SPU-128 : la machine rapide (mêmes résultats que la machine de référence spu128/spu128.py). Spécification :
// docs/specification-spu128.md. Un mot = un point de matière #RRRRRRRR_VVVVVVVV_BBBBBBBB_MMMMMMMM ; un mot de code porte
// deux instructions de 64 bits (la première en haut) et PC compte les demi-mots ; chaque instruction a sa largeur w
// (128, 64, 32 bits). Adresse : étage (bits 127-126), type, état, fréquence (119-24), #RRGGBB (23-0). Mémoire en pages
// de 65 536 mots créées à la première écriture, chaque mot avec son quit de brin (libre, ADN, ARN).
use crate::qflot128::{format, Q128};
use std::collections::{HashMap, VecDeque};

const M120: u128 = (1u128 << 120) - 1;
const M64: u128 = 0xFFFF_FFFF_FFFF_FFFF;
const M32: u128 = 0xFFFF_FFFF;
const PAGE: usize = 65536;
/// 0.940 : la page où la pile s'arrête (2^31 - 2^22, moins une page), et ce qui se dit alors (les trois machines le même mot)
const PILE_FOND: u128 = 0x7FBF;
/// 0.941 : les 64 premiers mots de l'étage 0 (le début du code) ne se lisent ni ne s'écrivent par un programme : une adresse
/// qui y tombe est nul, ou un champ, une case de nul (avant, on y lisait le code du programme : un nombre faux, en silence)
pub const NULLE: &str = "une référence nulle : nul n'a ni champ, ni case, ni longueur";
pub const NULLES: u128 = 64;
pub const TROP_D_APPELS: &str = "trop d'appels les uns dans les autres (une récursion sans fin ?)";
/// la case d'une page parmi les seize : son numéro plié par quatre bits (des pages qui se suivent gardent des cases
/// différentes, comme avant ; des pages espacées de 16, 64 ou 256, comme les neuf directions d'un grand fluide,
/// ne tombent plus dans la même case)
#[inline(always)]
fn case16(cle: u128) -> usize {
    let k = cle as usize;
    (k ^ (k >> 4) ^ (k >> 8)) & 15
}

/// les pages rangées dans l'annuaire, par étage : les 65 536 premières (2^32 mots)
const ANNUAIRE: usize = 65536;
pub const PILE: u128 = 0x7FFF_FFFF;
const V128: u128 = 0xAAAA_AAAA_AAAA_AAAA_AAAA_AAAA_AAAA_AAAA;
const F128: u128 = 0x5555_5555_5555_5555_5555_5555_5555_5555;
pub const ENTETE: &[u8; 8] = b"VTXCU128";
// la voie de matière : (décalage, nombre de bits) des codons 0 (l'état) à 5 (la rugosité)
const CODONS: [(u32, u32); 6] = [(30, 2), (24, 6), (18, 6), (12, 6), (6, 6), (0, 6)];

struct Page {
    mots: Box<[u128]>,
    brins: Option<Box<[u8]>>,
}

pub struct Spu128 {
    pub r: [u128; 16],
    pub pc: u128,
    z: bool,
    c: bool,
    pub arrete: bool,
    pub code_sortie: Option<i32>,      // 0.859w : quitter(code)
    pages: [HashMap<u128, Box<Page>>; 4],
    // seize pages en cache par étage, rangées par leur numéro (les zones d'un programme sont souvent loin l'une de l'autre)
    cache: [[(u128, *mut Page); 16]; 4],
    cache_code: (u128, *mut Page),
    // l'ombre grise, derrière les seize cases : l'annuaire des pages de chaque étage, rangées par leur numéro (les
    // ANNUAIRE premières) ; une page qui sort des seize cases s'y retrouve en une lecture, sans chercher dans la table
    annuaire: [Vec<*mut Page>; 4],
    a_des_adn: bool,
    pub entree: VecDeque<u128>,
    /// 0.859n : les arguments du programme en texte (nombre_arguments, argument : les services 37 et 38)
    pub arguments: Vec<String>,
    pub sortie: Vec<u128>,
    pub texte: Vec<u128>,
    pub texte_entree: VecDeque<u128>,
    fichiers: HashMap<u128, (bool, Vec<u128>, usize, String)>,
    // les fichiers d'octets (ouvrir_ecriture("octets:nom")) : chaque mot écrit donne un octet (ses 8 bits bas) ; une
    // image (PNG), un son : ce que le texte ne sait pas porter
    octets: HashMap<u128, (std::path::PathBuf, Vec<u8>)>,
    /// 0.859n : les liaisons du réseau (connecter) : le flux TCP, les octets reçus pas encore lus, ce qui reste à envoyer
    reseau: HashMap<u128, (std::net::TcpStream, std::collections::VecDeque<u8>, Vec<u8>)>,
    // le dernier canal d'octets écrit, et son tampon (une adresse, oubliée dès qu'un fichier s'ouvre ou se ferme) : un PNG
    // de 6 millions d'octets n'interroge plus la table à chaque octet
    octets_vite: (u128, usize),
    pub dossier: Option<std::path::PathBuf>,
    pages_vues: std::collections::HashSet<(usize, u128)>,
    /// 0.63 : le nom du cube mère (service 30) : les cubes se rangent et se relisent sous lui
    pub mere: Option<String>,
    /// 0.859o : un cube mère de l'espace de l'utilisateur (« ~NOM ») : son dossier (~/.vercintorix/cubes)
    pub mere_dossier: Option<std::path::PathBuf>,
    /// 0.64 : le cube du programme lancé depuis son cube : son code (l'étage Đ), ses faces (les étages 1 à 3, une par
    /// moitié de point), l'état de sa lecture ; lus par le service 31 (face, centre)
    pub cube_programme: Option<crate::hote::CubeProgramme>,
    /// 0.69b : l'indice d'un t[i] hors des bornes, retenu par le service 32 pour le message du service 33
    pub borne_indice: u128,
    pub pas: u64,
    /// pour la traduction en x86-64 : le mot que natif_lire vient de lire
    pub natif_tampon: [u64; 2],
    /// pour le code traduit (0.6j) : soixante-quatre pages (0.6k ; seize avant) qu'il lit et écrit lui-même, sans
    /// appel : [clé, adresse du premier mot] dans la case (clé & 63). La clé est l'adresse courte >> 16 ; u64::MAX : vide. N'y entre qu'une page sans
    /// brin (rien d'ADN à protéger). Vidé chaque fois que Lugus reprend la main.
    pub natif_cache: [u64; 128],
    /// pour la traduction en x86-64 : l'erreur d'une instruction rejouée par Lugus depuis le code traduit
    pub natif_erreur: Option<String>,
    pub presenter: Option<Box<dyn FnMut(&Spu128) -> u128>>,
    /// le service 24, la machine fille (posée par celui qui lance : machine128::machine_fille ; la forge n'en a pas)
    pub machine_fille: Option<fn(&std::path::Path, u64) -> String>,
    /// le service 27, le compilateur du lecteur d'ADN (0.6n bis) : un texte vtx compilé par vtxc128 (en vtx, sur une
    /// machine fille) dans le dossier de la machine ; rend « mots;\n » ou « !l'erreur » (machine128::compiler_pour_lecteur)
    pub compilateur: Option<fn(&str, &std::path::Path) -> String>,
    // la console branchée ailleurs (Ogmios, un terminal) : ce que le programme écrit et lit sur le canal 1 passe
    // par elles au lieu du texte gardé ; arret : Maj+F5 d'Ogmios ; parler : la voix (le canal « voix: »)
    pub console_ecrire: Option<Box<dyn FnMut(u128)>>,
    pub console_lire: Option<Box<dyn FnMut() -> u128>>,
    pub arret: Option<&'static std::sync::atomic::AtomicBool>,
    pub parler: Option<fn(&str)>,
    /// la patrouille de l'ADN (chimie : docs/vtx-reactions.md) : appelée toutes les 65 536 instructions (une colonne
    /// relue), à l'entrée et à la sortie d'une molécule surveillée (un CALL vers le début d'une zone de `controles`, un
    /// RET depuis l'intérieur : les isotopes lourds), et quand le programme présente une image (la machine attend : une
    /// ronde entière). Une erreur arrête la machine (l'apoptose).
    pub patrouille: Option<Box<dyn FnMut(&mut Spu128, Ronde) -> Resultat>>,
    /// les zones surveillées, en demi-instructions : (l'entrée de la fonction, l'entrée de la suivante)
    pub controles: Vec<(u128, u128)>,
    /// des avaries posées pour l'essai : (au pas, mot du code, bit), triées par pas (LUGUS_AVARIE)
    pub avaries: VecDeque<(u64, u128, u32)>,
}

/// ce qui appelle la patrouille
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Ronde {
    Tic,
    Entree(u128),
    Sortie(u128),
    Image,
    /// avant un effet (une sortie, une écriture sur un canal) : rien d'incertain ne doit toucher le monde
    Effet,
}

pub type Resultat = Result<(), String>;

fn masque(l: u32) -> u128 {
    if l == 128 { u128::MAX } else { (1u128 << l) - 1 }
}

fn signe(v: u128, l: u32) -> i128 {
    let v = v & masque(l);
    if l == 128 { v as i128 } else if (v >> (l - 1)) & 1 == 1 { (v | !masque(l)) as i128 } else { v as i128 }
}

fn voies(x: u128) -> [u128; 4] {
    [x & M32, (x >> 32) & M32, (x >> 64) & M32, x >> 96]
}

/// Les quatre voies à la largeur l : de l / 4 bits chacune.
fn voies_l(x: u128, l: u32) -> [u128; 4] {
    if l == 128 {
        return voies(x);
    }
    let b = l / 4;
    let mk = (1u128 << b) - 1;
    [x & mk, (x >> b) & mk, (x >> (2 * b)) & mk, (x >> (3 * b)) & mk]
}

fn de_voies(v: [u128; 4]) -> u128 {
    (v[0] & M32) | ((v[1] & M32) << 32) | ((v[2] & M32) << 64) | ((v[3] & M32) << 96)
}

#[cfg(windows)]
#[link(name = "kernel32")]
extern "system" {
    fn SetErrorMode(m: u32) -> u32;
    fn SetUnhandledExceptionFilter(f: unsafe extern "system" fn(*const *const u8) -> i32) -> usize;
    fn ExitProcess(c: u32) -> !;
}

#[cfg(windows)]
unsafe extern "system" fn plantage(e: *const *const u8) -> i32 {
    let rec = *e;
    let code = *(rec as *const u32);
    let adr = *(rec.add(16) as *const usize);
    eprintln!("\nerreur : le programme a planté (exception #{:08X} à l'adresse #{:X}) ; pour un .exe de Lugus, \
               VTX_INTERPRETE=1 le joue sans la traduction", code, adr);
    ExitProcess(3)
}

/// Sous Windows, un plantage ne doit pas ouvrir la boîte « a cessé de fonctionner » (qui attend, et tient un .bat ou un
/// test) : il est dit sur la sortie d'erreur, avec son code et son adresse, et le programme s'arrête (code 3). À appeler
/// au début de main (vtx, lugus). Ailleurs : rien.
pub fn garde_plantage() {
    #[cfg(windows)]
    unsafe {
        SetErrorMode(0x8003);
        SetUnhandledExceptionFilter(plantage);
    }
}

/// Pour le code traduit : une opération sur les flottants quaternaires, faite d'ici sans passer par le décodage de
/// Lugus. OP (le code) et W (la largeur : 0 Q128, 1 Q64) sont des constantes : le format est connu, ses champs
/// deviennent des constantes, comme dans Ogmios forgé. regs : d | s << 4 | t << 8 | (imm & 3) << 12. Les mêmes
/// calculs que le bras des flottants de pas_general, et le même poser (z selon la valeur, c effacé).
pub extern "sysv64" fn natif_flot<const OP: u16, const W: u32>(s: *mut Spu128, regs: u64) {
    let s = unsafe { &mut *s };
    let (d, rs, rt, li) = ((regs & 15) as usize, ((regs >> 4) & 15) as usize, ((regs >> 8) & 15) as usize, (regs >> 12) & 3);
    let f = format(W);
    let (sv, tv) = (s.r[rs], s.r[rt]);
    let (a, b) = (sv & f.masque(), tv & f.masque());
    let li = match li {
        1 => 64,
        _ => 128,
    };
    let v = match OP {
        0x40 => f.add(a, b),
        0x41 => f.sub(a, b),
        0x42 => f.mul(a, b),
        0x43 => f.div(a, b),
        0x47 => f.racine(a),
        0x44 => (f.cmp(a, b) == 0) as u128,
        0x45 => (f.cmp(a, b) == 1) as u128,
        0x46 => (f.cmp(a, b) < 2) as u128,
        0x5D => f.cmp(a, b),
        0x5B => f.neg(a),
        0x5C => f.etat(a),
        0x48 => f.de_entier(sv, li, false),
        _ => f.de_entier(sv, li, true),
    };
    s.poser(d, v, false, 128);
}

/// l'adresse de natif_flot pour ce code et cette largeur (None : pas une opération qu'on sait appeler ainsi)
pub fn natif_flot_pour(op: u16, w: u32) -> Option<u64> {
    macro_rules! f {
        ($o:literal) => {
            match w {
                0 => natif_flot::<$o, 0> as *const () as usize as u64,
                _ => natif_flot::<$o, 1> as *const () as usize as u64,
            }
        };
    }
    if w > 1 {
        return None;
    }
    Some(match op {
        0x40 => f!(0x40),
        0x41 => f!(0x41),
        0x42 => f!(0x42),
        0x43 => f!(0x43),
        0x47 => f!(0x47),
        0x44 => f!(0x44),
        0x45 => f!(0x45),
        0x46 => f!(0x46),
        0x5D => f!(0x5D),
        0x5B => f!(0x5B),
        0x5C => f!(0x5C),
        0x48 => f!(0x48),
        0x49 => f!(0x49),
        _ => return None,
    })
}

/// Pour le code traduit : jouer par Lugus l'instruction de la place p (ce que la traduction ne sait pas encore faire :
/// les flottants, les services…), sans quitter le code traduit. Rend 0 si l'on continue à la suite, 1 si la machine est
/// allée ailleurs ou s'est arrêtée (pc le dit), 2 pour une erreur (gardée dans natif_erreur).
pub extern "sysv64" fn natif_rejouer(s: *mut Spu128, p: u64) -> u64 {
    let s = unsafe { &mut *s };
    // Lugus reprend la main : il peut marquer un mot d'ADN, jeter ou charger des pages
    s.natif_oublier();
    s.pc = p as u128;
    match s.pas_unique() {
        Ok(()) => (s.arrete || s.pc != p as u128 + 1) as u64,
        Err(e) => {
            s.natif_erreur = Some(e);
            2
        }
    }
}

impl Spu128 {
    /// le code traduit ne garde plus aucune page
    pub fn natif_oublier(&mut self) {
        self.natif_cache = [u64::MAX; 128];
    }

    /// après un accès par le chemin de Lugus : si la page de cette adresse courte est dans le cache de Lugus et n'a
    /// aucun brin, le code traduit la lira et l'écrira lui-même la prochaine fois
    fn natif_retenir(&mut self, lo: u64, hi: u64) {
        if hi != 0 {
            return;
        }
        let (e, i) = Self::place(lo as u128);
        let cle = i >> 16;
        let k = case16(cle);
        if self.cache[e][k].0 == cle {
            let p = self.cache[e][k].1;
            if unsafe { (*p).brins.is_none() } {
                let c = 2 * ((lo >> 16) & 63) as usize;
                self.natif_cache[c] = lo >> 16;
                self.natif_cache[c + 1] = unsafe { (*p).mots.as_mut_ptr() } as u64;
            }
        }
    }

    /// la demi-instruction à cette place (pour le profil de la traduction)
    pub fn demi_pub(&mut self, p: u128) -> u64 {
        self.demi(p)
    }
}

/// Pour la traduction en x86-64 (natif128.rs) : les places des champs que le code traduit lit et écrit lui-même
/// (r, pc, z, c, pas), en octets depuis le début de la machine.
pub fn places_natif() -> [usize; 7] {
    [std::mem::offset_of!(Spu128, r), std::mem::offset_of!(Spu128, pc), std::mem::offset_of!(Spu128, z),
     std::mem::offset_of!(Spu128, c), std::mem::offset_of!(Spu128, pas), std::mem::offset_of!(Spu128, natif_tampon),
     std::mem::offset_of!(Spu128, natif_cache)]
}

/// Pour le code traduit : lire un mot (les pages, leur cache, le disque : le chemin de Lugus même). Le mot est rendu
/// dans natif_tampon (deux u64) : rien de 128 bits ne passe par la convention d'appel, la même sous Windows et Linux.
pub static LENTS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
pub extern "sysv64" fn natif_lire(s: *mut Spu128, lo: u64, hi: u64) {
    LENTS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    unsafe {
        let v = (*s).lire(((hi as u128) << 64) | lo as u128);
        (*s).natif_tampon = [v as u64, (v >> 64) as u64];
        (*s).natif_retenir(lo, hi);
    }
}

/// Pour le code traduit : écrire un mot ; 0 s'il est écrit, 1 sinon (un mot d'ADN : l'instruction est alors rejouée
/// par Lugus, qui dit l'erreur).
pub extern "sysv64" fn natif_ecrire(s: *mut Spu128, lo: u64, hi: u64, vlo: u64, vhi: u64) -> u64 {
    let v = ((vhi as u128) << 64) | vlo as u128;
    LENTS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
    unsafe {
        let r = (*s).ecrire_mem(((hi as u128) << 64) | lo as u128, v).is_err() as u64;
        (*s).natif_retenir(lo, hi);
        r
    }
}

impl Spu128 {
    pub fn nouveau() -> Spu128 {
        let mut r = [0u128; 16];
        r[14] = PILE;
        Spu128 {
            r,
            pc: 0,
            z: false,
            c: false,
            arrete: false,
            pages: [HashMap::new(), HashMap::new(), HashMap::new(), HashMap::new()],
            cache: [[(u128::MAX, std::ptr::null_mut()); 16]; 4],
            cache_code: (u128::MAX, std::ptr::null_mut()),
            annuaire: [Vec::new(), Vec::new(), Vec::new(), Vec::new()],
            a_des_adn: false,
            entree: VecDeque::new(),
            arguments: Vec::new(),
            sortie: Vec::new(),
            texte: Vec::new(),
            texte_entree: VecDeque::new(),
            fichiers: HashMap::new(),
            octets: HashMap::new(),
            reseau: HashMap::new(),
            octets_vite: (u128::MAX, 0),
            dossier: None,
            pages_vues: std::collections::HashSet::new(),
            mere: None,
            mere_dossier: None,
            cube_programme: None,
            borne_indice: 0,
            pas: 0,
            natif_tampon: [0, 0],
            natif_cache: [u64::MAX; 128],
            natif_erreur: None,
            presenter: None,
            machine_fille: None,
            compilateur: None,
            console_ecrire: None,
            console_lire: None,
            code_sortie: None,
            arret: None,
            parler: None,
            patrouille: None,
            controles: Vec::new(),
            avaries: VecDeque::new(),
        }
    }

    /// le mot i du code, réparé par la patrouille (sans regarder son brin : c'est l'ADN même qu'on répare)
    pub fn poser_code(&mut self, i: u128, w: u128) {
        let p = self.page_mut(0, i);
        p.mots[(i as usize) & (PAGE - 1)] = w;
    }

    fn appeler_patrouille(&mut self, r: Ronde) -> Resultat {
        if let Some(mut f) = self.patrouille.take() {
            let x = f(self, r);
            self.patrouille = Some(f);
            x
        } else {
            Ok(())
        }
    }

    pub fn charger(&mut self, mots: &[u128]) {
        for (i, &w) in mots.iter().enumerate() {
            let p = self.page_mut(0, i as u128);
            p.mots[i % PAGE] = w;
        }
    }

    // --- mémoire
    /// (étage, indice) : adresse courte si les 64 bits hauts sont nuls (étage 63-62, indice 47-0, celle du SPU-64),
    /// longue sinon (étage 127-126, indice 119-0).
    #[inline(always)]
    fn place(adr: u128) -> (usize, u128) {
        if adr >> 64 == 0 {
            ((adr >> 62) as usize, adr & ((1u128 << 48) - 1))
        } else {
            ((adr >> 126) as usize, adr & M120)
        }
    }

    fn page_disque(&mut self, e: usize, i: u128) {
        if self.dossier.is_none() {
            return;
        }
        let cle = (e, i >> 16);
        if !self.pages_vues.insert(cle) {
            return;
        }
        let dossier = self.mere_dossier.clone().unwrap_or_else(|| self.dossier.clone().unwrap());
        let f = i >> 24;
        let b = match crate::miroir::lire_double(&dossier.join(self.nom_fichier_cube(e, f as u64)), ENTETE) {
            Some(b) => b,
            None => return,
        };
        if b.len() < 8 || &b[..8] != ENTETE {
            return;
        }
        let voulue = (i >> 16) & 255;
        let taille = 4 + PAGE * 16 + PAGE / 4;
        let mut k = 8;
        while k + taille <= b.len() {
            let p = u32::from_le_bytes(b[k..k + 4].try_into().unwrap()) as u128;
            if p == voulue {
                let base = (f << 24) | (p << 16);
                if !self.pages[e].contains_key(&(base >> 16)) {
                    let mut mots = vec![0u128; PAGE].into_boxed_slice();
                    for j in 0..PAGE {
                        mots[j] = u128::from_le_bytes(b[k + 4 + 16 * j..k + 20 + 16 * j].try_into().unwrap());
                    }
                    let br = &b[k + 4 + PAGE * 16..k + taille];
                    let brins = if br.iter().any(|&x| x != 0) {
                        self.a_des_adn = true;
                        Some(br.to_vec().into_boxed_slice())
                    } else {
                        None
                    };
                    self.pages[e].insert(base >> 16, Box::new(Page { mots, brins }));
                    self.cache[e] = [(u128::MAX, std::ptr::null_mut()); 16];
                    self.cache_code = (u128::MAX, std::ptr::null_mut());
                }
                return;
            }
            k += taille;
        }
    }

    /// la page de l'annuaire (nulle si elle n'y est pas : pas encore vue, ou trop loin)
    #[inline(always)]
    fn dans_annuaire(&self, e: usize, cle: u128) -> *mut Page {
        match self.annuaire[e].get(cle as usize) {
            Some(&p) if cle < ANNUAIRE as u128 => p,
            _ => std::ptr::null_mut(),
        }
    }

    fn inscrire(&mut self, e: usize, cle: u128, p: *mut Page) {
        if cle < ANNUAIRE as u128 {
            let a = &mut self.annuaire[e];
            if a.len() <= cle as usize {
                a.resize(cle as usize + 1, std::ptr::null_mut());
            }
            a[cle as usize] = p;
        }
    }

    fn page_mut(&mut self, e: usize, i: u128) -> &mut Page {
        let cle = i >> 16;
        if self.cache[e][case16(cle)].0 == cle {
            return unsafe { &mut *self.cache[e][case16(cle)].1 };
        }
        // une page de l'annuaire est déjà dans la table (et sa lecture sur le disque déjà faite)
        let a = self.dans_annuaire(e, cle);
        if !a.is_null() {
            self.cache[e][case16(cle)] = (cle, a);
            return unsafe { &mut *a };
        }
        self.page_disque(e, i);
        let p = self.pages[e]
            .entry(cle)
            .or_insert_with(|| Box::new(Page { mots: vec![0u128; PAGE].into_boxed_slice(), brins: None }));
        let ptr: *mut Page = &mut **p;
        self.cache[e][case16(cle)] = (cle, ptr);
        self.inscrire(e, cle, ptr);
        unsafe { &mut *ptr }
    }

    /// Pour la forge : la page d'une adresse (le pointeur sur son premier mot ; elle est créée au besoin), la clé de
    /// la page (étage et numéro) et si des mots de la page ont un brin (ADN ou ARN : l'écriture passe alors par
    /// ecrire_mem, qui les vérifie).
    pub fn page_de(&mut self, adr: u128) -> (*mut u128, u128, bool) {
        let (e, i) = Self::place(adr);
        let p = self.page_mut(e, i);
        let brins = p.brins.is_some();
        (p.mots.as_mut_ptr(), ((e as u128) << 120) | (i >> 16), brins)
    }

    /// Pour la forge (les cylindres) : les pages présentes des étages 1 à 3 : (clé comme page_de, premier mot, a des
    /// brins). Un cylindre les lit sans les copier ; il ne copie une page que s'il y écrit.
    pub fn instantane(&mut self) -> Vec<(u128, *mut u128, bool)> {
        let mut v = Vec::new();
        for e in 1..4 {
            for (cle, p) in self.pages[e].iter_mut() {
                v.push((((e as u128) << 120) | *cle, p.mots.as_mut_ptr(), p.brins.is_some()));
            }
        }
        v
    }

    /// Pour la forge : des cubes de cette machine sont-ils sur le disque (des pages qu'un cylindre ne verrait pas) ?
    /// Pour Taranis : la page d'une adresse si elle existe (sans la créer) : son premier mot, et si elle a des brins.
    pub fn page_si(&mut self, adr: u128) -> Option<(*mut u128, bool)> {
        let (e, i) = Self::place(adr);
        self.pages[e].get_mut(&(i >> 16)).map(|p| (p.mots.as_mut_ptr(), p.brins.is_some()))
    }

    pub fn a_des_cubes_sur_disque(&self) -> bool {
        self.dossier.as_ref().map(|d| std::fs::read_dir(d).map(|l| l.flatten().any(|f| f.file_name().to_string_lossy()
            .starts_with("cube128-"))).unwrap_or(false)).unwrap_or(false)
    }

    /// Pour la forge : rend les mots des pages de ces clés (la machine d'un cylindre, qui ne sert plus ensuite).
    pub fn rendre_pages(&mut self, cles: &[u128]) -> Vec<(u128, Box<[u128]>)> {
        self.cache = [[(u128::MAX, std::ptr::null_mut()); 16]; 4];
        self.annuaire = Default::default();
        cles.iter().filter_map(|&k| {
            let e = (k >> 120) as usize;
            self.pages[e].remove(&(k & ((1u128 << 120) - 1))).map(|p| (k, p.mots))
        }).collect()
    }

    /// Pour la forge (la fusion des cylindres) : pose les mots d'une page tels quels, sans les recopier ; rend les anciens.
    /// (Les cylindres ne touchent jamais un cube sur disque : la page absente est simplement créée avec ces mots.)
    pub fn poser_page(&mut self, adr: u128, mots: Box<[u128]>) -> Option<Box<[u128]>> {
        let (e, i) = Self::place(adr);
        let cle = i >> 16;
        if let Some(p) = self.pages[e].get_mut(&cle) {
            return Some(std::mem::replace(&mut p.mots, mots));
        }
        let mut p = Box::new(Page { mots, brins: None });
        let ptr: *mut Page = &mut *p;
        self.pages[e].insert(cle, p);
        self.inscrire(e, cle, ptr);
        None
    }

    /// La clé de page d'une adresse (étage et numéro de page), comme page_de.
    #[inline(always)]
    pub fn cle_page(adr: u128) -> (u128, usize) {
        let (e, i) = Self::place(adr);
        (((e as u128) << 120) | (i >> 16), (i as usize) & (PAGE - 1))
    }

    pub fn lire(&mut self, adr: u128) -> u128 {
        let (e, i) = Self::place(adr);
        let cle = i >> 16;
        let k = case16(cle);
        if self.cache[e][k].0 == cle {
            return unsafe { *(&(*self.cache[e][k].1).mots).get_unchecked((i as usize) & (PAGE - 1)) };
        }
        self.lire_lent(adr)
    }

    #[inline(never)]
    fn lire_lent(&mut self, adr: u128) -> u128 {
        let (e, i) = Self::place(adr);
        let cle = i >> 16;
        if self.cache[e][case16(cle)].0 == cle {
            return unsafe { (*self.cache[e][case16(cle)].1).mots[(i as usize) & (PAGE - 1)] };
        }
        let a = self.dans_annuaire(e, cle);
        if !a.is_null() {
            self.cache[e][case16(cle)] = (cle, a);
            return unsafe { (*a).mots[(i as usize) & (PAGE - 1)] };
        }
        self.page_disque(e, i);
        match self.pages[e].get_mut(&cle) {
            Some(p) => {
                let ptr: *mut Page = &mut **p;
                self.cache[e][case16(cle)] = (cle, ptr);
                self.inscrire(e, cle, ptr);
                unsafe { (*ptr).mots[(i as usize) & (PAGE - 1)] }
            }
            None => 0,
        }
    }

    /// la demi-instruction n° p : la moitié haute du mot p / 2 si p est pair, la basse sinon
    #[inline(always)]
    fn demi(&mut self, p: u128) -> u64 {
        let i = (p >> 1) & M120;
        if self.cache_code.0 == i >> 16 {
            // le chemin court : la page du code est en cache (une page a toujours PAGE mots)
            let w = unsafe { *(&(*self.cache_code.1).mots).get_unchecked((i as usize) & (PAGE - 1)) };
            return if p & 1 == 0 { (w >> 64) as u64 } else { w as u64 };
        }
        self.demi_lent(p)
    }

    #[inline(never)]
    fn demi_lent(&mut self, p: u128) -> u64 {
        let i = (p >> 1) & M120;
        let cle = i >> 16;
        let w = if self.cache_code.0 == cle {
            unsafe { (*self.cache_code.1).mots[(i as usize) & (PAGE - 1)] }
        } else {
            self.page_disque(0, i);
            match self.pages[0].get_mut(&cle) {
                Some(pg) => {
                    let ptr: *mut Page = &mut **pg;
                    self.cache_code = (cle, ptr);
                    unsafe { (*ptr).mots[(i as usize) & (PAGE - 1)] }
                }
                None => 0,
            }
        };
        if p & 1 == 0 { (w >> 64) as u64 } else { w as u64 }
    }

    /// Les pages écrites de l'étage e : (le premier indice de la page, ses mots), dans l'ordre (pour les vues).
    pub fn pages_etage(&self, e: usize) -> Vec<(u128, &[u128])> {
        let mut v: Vec<(u128, &[u128])> = self.pages[e].iter().map(|(k, p)| (k << 16, &p.mots[..])).collect();
        v.sort_by_key(|x| x.0);
        v
    }

    pub fn drapeaux(&self) -> (bool, bool) {
        (self.z, self.c)
    }

    /// Un mot lu sans rien changer : pour les vues.
    /// 0.78 : les mots d'une page entière, lus sans rien changer (étage, numéro de page) : l'image part en un bloc
    pub fn page_vue(&self, e: usize, cle: u128) -> Option<&[u128]> {
        self.pages[e].get(&cle).map(|p| &p.mots[..])
    }

    pub fn regarder(&self, adr: u128) -> u128 {
        let (e, i) = Self::place(adr);
        self.pages[e].get(&(i >> 16)).map(|p| p.mots[(i as usize) & (PAGE - 1)]).unwrap_or(0)
    }

    pub fn brin(&mut self, adr: u128) -> u128 {
        let (e, i) = Self::place(adr);
        self.page_disque(e, i);
        match self.pages[e].get(&(i >> 16)) {
            Some(p) => match &p.brins {
                Some(b) => {
                    let j = (i as usize) & (PAGE - 1);
                    ((b[j / 4] >> (2 * (j % 4))) & 3) as u128
                }
                None => 0,
            },
            None => 0,
        }
    }

    pub fn ecrire_mem(&mut self, adr: u128, v: u128) -> Resultat {
        // le chemin court : la page est en cache et aucun de ses mots n'a de brin (rien d'ADN à protéger sur elle ; le
        // code, marqué ADN au lancement, reste vérifié par le chemin lent)
        let (e, i) = Self::place(adr);
        let cle = i >> 16;
        let k = case16(cle);
        if self.cache[e][k].0 == cle {
            let p = self.cache[e][k].1;
            if unsafe { (*p).brins.is_none() } {
                unsafe { *(&mut (*p).mots).get_unchecked_mut((i as usize) & (PAGE - 1)) = v };
                return Ok(());
            }
        }
        self.ecrire_mem_lent(adr, v)
    }

    #[inline(never)]
    fn ecrire_mem_lent(&mut self, adr: u128, v: u128) -> Resultat {
        let (e, i) = Self::place(adr);
        // 0.940 : la pile (elle descend de 2^31 - 1, à l'étage 0) arrive à la page 0x7FBF : quatre millions de mots d'appels les
        // uns dans les autres. Sans cette borne, une récursion sans fin prenait toute la mémoire de l'ordinateur.
        if e == 0 && i >> 16 == PILE_FOND && adr == self.r[14] {
            return Err(TROP_D_APPELS.into());
        }
        let a_des_adn = self.a_des_adn;
        let p = self.page_mut(e, i);
        let j = (i as usize) & (PAGE - 1);
        if a_des_adn {
            if let Some(b) = &p.brins {
                if (b[j / 4] >> (2 * (j % 4))) & 3 == 1 {
                    return Err(format!("écriture dans un mot ADN (fixé) à l'adresse étage {}, #{:030X}", e, i));
                }
            }
        }
        p.mots[j] = v;
        Ok(())
    }

    pub fn marquer(&mut self, adr: u128, q: u8) {
        let (e, i) = Self::place(adr);
        if q == 1 {
            self.a_des_adn = true;
        }
        let p = self.page_mut(e, i);
        if p.brins.is_none() {
            if q == 0 {
                return;
            }
            p.brins = Some(vec![0u8; PAGE / 4].into_boxed_slice());
        }
        let b = p.brins.as_mut().unwrap();
        let j = (i as usize) & (PAGE - 1);
        b[j / 4] = (b[j / 4] & !(3 << (2 * (j % 4)))) | (q << (2 * (j % 4)));
    }

    // --- registres et drapeaux
    fn ecrire(&mut self, d: usize, v: u128) {
        if d != 0 {
            self.r[d] = v;
        }
    }
    pub(crate) fn poser(&mut self, d: usize, v: u128, c: bool, l: u32) {
        let v = v & masque(l);
        self.ecrire(d, v);
        self.z = v == 0;
        self.c = c;
    }

    // --- canaux et services
    pub fn lire_canal(&mut self, c: u128) -> u128 {
        if c == 0 {
            return self.entree.pop_front().unwrap_or(0);
        }
        if c == 1 {
            if let Some(f) = self.console_lire.as_mut() {
                return f();
            }
            return self.texte_entree.pop_front().unwrap_or(u128::MAX);
        }
        if self.reseau.contains_key(&c) {
            return self.lire_reseau(c);
        }
        match self.fichiers.get_mut(&c) {
            Some(f) if f.0 && f.2 < f.1.len() => {
                f.2 += 1;
                f.1[f.2 - 1]
            }
            _ => u128::MAX,
        }
    }
    pub fn ecrire_canal(&mut self, c: u128, v: u128) {
        if c == self.octets_vite.0 {
            unsafe { (*(self.octets_vite.1 as *mut Vec<u8>)).push(v as u8) };
            return;
        }
        if c == 0 {
            self.sortie.push(v);
        } else if c == 1 {
            match self.console_ecrire.as_mut() {
                Some(f) => f(v),
                None => self.texte.push(v),
            }
        } else if let Some(l) = self.reseau.get_mut(&c) {
            let mut b = [0u8; 4];
            if let Some(ch) = char::from_u32((v & 0x1F_FFFF) as u32) {
                l.2.extend_from_slice(ch.encode_utf8(&mut b).as_bytes());
            }
        } else if let Some(f) = self.fichiers.get_mut(&c) {
            if !f.0 {
                f.1.push(v);
            }
        } else if let Some(o) = self.octets.get_mut(&c) {
            o.1.push(v as u8);
            self.octets_vite = (c, &mut o.1 as *mut Vec<u8> as usize);
        }
    }

    /// un canal libre (après ceux des fichiers de texte et d'octets)
    fn canal_libre(&self) -> u128 {
        self.fichiers.keys().chain(self.octets.keys()).chain(self.reseau.keys()).copied().chain(std::iter::once(1)).max().unwrap() + 1
    }

    /// 0.859n : un caractère reçu (UTF-8) d'une liaison ; ce qui reste à envoyer part d'abord ; u128::MAX à la fin
    fn lire_reseau(&mut self, c: u128) -> u128 {
        use std::io::{Read, Write};
        let l = self.reseau.get_mut(&c).unwrap();
        if !l.2.is_empty() {
            let _ = l.0.write_all(&l.2);
            l.2.clear();
        }
        let octet = |l: &mut (std::net::TcpStream, std::collections::VecDeque<u8>, Vec<u8>)| -> Option<u8> {
            if l.1.is_empty() {
                let mut b = [0u8; 4096];
                match l.0.read(&mut b) {
                    Ok(n) if n > 0 => l.1.extend(&b[..n]),
                    _ => return None,
                }
            }
            l.1.pop_front()
        };
        let o = match octet(l) {
            Some(o) => o,
            None => return u128::MAX,
        };
        let n = if o < 0x80 { 0 } else if o >= 0xF0 { 3 } else if o >= 0xE0 { 2 } else { 1 };
        let mut v = if n == 0 { o as u32 } else { (o & (0x3F >> n)) as u32 };
        for _ in 0..n {
            match octet(l) {
                Some(s) => v = (v << 6) | (s & 0x3F) as u32,
                None => return u128::MAX,
            }
        }
        v as u128
    }
    fn texte_memoire(&mut self, adr: u128) -> String {
        let n = self.lire(adr).min(4096);
        (0..n).map(|k| char::from_u32((self.lire(adr.wrapping_add(1 + k)) & 0x1F_FFFF) as u32).unwrap_or('?')).collect()
    }
    pub fn service(&mut self, code: u128, arg: u128) -> Result<u128, String> {
        match code {
            1 | 2 => {
                let d = match &self.dossier {
                    Some(d) => d.clone(),
                    None => return Ok(u128::MAX),
                };
                let nom = self.texte_memoire(arg);
                let canal = self.canal_libre();
                if code == 2 {
                    if let Some(n) = nom.strip_prefix("octets:") {
                        self.octets_vite = (u128::MAX, 0);
                        self.octets.insert(canal, (d.join(n), Vec::new()));
                        return Ok(canal);
                    }
                }
                let chemin = d.join(nom);
                if code == 1 {
                    match std::fs::read_to_string(&chemin) {
                        Ok(t) => {
                            self.fichiers.insert(canal, (true, t.chars().map(|c| c as u128).collect(), 0, String::new()));
                        }
                        Err(_) => return Ok(u128::MAX),
                    }
                } else {
                    self.fichiers.insert(canal, (false, Vec::new(), 0, chemin.to_string_lossy().into_owned()));
                }
                Ok(canal)
            }
            3 if self.reseau.contains_key(&arg) => {
                use std::io::Write;
                let mut l = self.reseau.remove(&arg).unwrap();
                let r = if l.2.is_empty() || l.0.write_all(&l.2).is_ok() { 0 } else { u128::MAX };
                let _ = l.0.shutdown(std::net::Shutdown::Both);
                Ok(r)
            }
            // 0.859o : systeme() : 1 Linux (et les autres Unix), 2 Windows
            43 => Ok(if cfg!(windows) { 2 } else { 1 }),
            // 0.942 : le décalage de l'heure locale (secondes, un million de plus) : Windows le tient à jour dans la page que chaque
            // programme peut lire (KUSER_SHARED_DATA.TimeZoneBias) ; ailleurs 0 : le prélude lit le fuseau lui-même
            62 => Ok(if cfg!(windows) {
                let biais = unsafe { std::ptr::read_volatile(0x7FFE_0020 as *const i64) };
                (1_000_000 - biais / 10_000_000) as u128
            } else {
                0
            }),
            // 0.859z : le titre de la fenêtre (le code machine sous Windows) : rien ici
            48 => Ok(0),
            // 0.880 : dormir(ms) : le fil s'endort (60 000 ms au plus)
            50 => {
                std::thread::sleep(std::time::Duration::from_millis(arg.min(60000) as u64));
                Ok(0)
            }
            // 0.859w : quitter(code) : la machine s'arrête ; lugus sort avec ce code
            44 => {
                self.code_sortie = Some((arg & 255) as i32);
                self.arrete = true;
                Ok(0)
            }
            // 0.859n : connecter("hôte:port") : une liaison TCP, un canal qui se lit et s'écrit comme un fichier ;
            // u128::MAX impossible (ou pas de dossier de travail : comme les fichiers)
            42 => {
                if self.dossier.is_none() {
                    return Ok(u128::MAX);
                }
                let adresse = self.texte_memoire(arg);
                match std::net::TcpStream::connect(adresse.as_str()) {
                    Ok(f) => {
                        let canal = self.canal_libre();
                        self.reseau.insert(canal, (f, std::collections::VecDeque::new(), Vec::new()));
                        Ok(canal)
                    }
                    Err(_) => Ok(u128::MAX),
                }
            }
            3 => {
                self.octets_vite = (u128::MAX, 0);
                if let Some((chemin, o)) = self.octets.remove(&arg) {
                    return Ok(if std::fs::write(&chemin, o).is_err() { u128::MAX } else { 0 });
                }
                if let Some(f) = self.fichiers.remove(&arg) {
                    if !f.0 {
                        let t: String = f.1.iter().map(|&c| char::from_u32((c & 0x1F_FFFF) as u32).unwrap_or('?')).collect();
                        if std::path::Path::new(&f.3).file_name().map(|n| n == "voix:").unwrap_or(false) {
                            // le canal « voix: » : le texte est dit par la voix de la machine hôte (jamais écrit)
                            if let Some(p) = self.parler {
                                p(&t);
                            }
                            return Ok(0);
                        }
                        if std::fs::write(&f.3, t).is_err() {
                            return Ok(u128::MAX);
                        }
                    }
                }
                Ok(0)
            }
            4 => Ok(match self.fichiers.get(&arg) {
                Some(f) if f.0 && f.2 < f.1.len() => 0,
                _ => 1,
            }),
            5 => {
                use std::hash::{BuildHasher, Hasher};
                let mut h = std::collections::hash_map::RandomState::new().build_hasher();
                h.write_u64(self.pas);
                h.write_u128(std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0));
                let a = h.finish();
                h.write_u64(a);
                Ok(((a as u128) << 64) | h.finish() as u128)
            }
            6 | 7 => {
                let d = match &self.dossier {
                    Some(d) => d.clone(),
                    None => return Ok(u128::MAX),
                };
                let e3 = 3u128 << 126;
                let nom = self.lire(e3 | 14680060);
                let chemin = d.join(self.texte_memoire(nom));
                let a = self.lire(e3 | 14680061);
                let n = self.lire(e3 | 14680062);
                if code == 6 {
                    let mut b = Vec::new();
                    for k in 0..n {
                        b.extend_from_slice(&self.lire(a.wrapping_add(k)).to_le_bytes());
                    }
                    return Ok(if std::fs::write(&chemin, b).is_ok() { n } else { u128::MAX });
                }
                let b = match std::fs::read(&chemin) {
                    Ok(b) => b,
                    Err(_) => return Ok(u128::MAX),
                };
                let k = ((b.len() / 16) as u128).min(n);
                for j in 0..k as usize {
                    let v = u128::from_le_bytes(b[16 * j..16 * j + 16].try_into().unwrap());
                    self.ecrire_mem(a.wrapping_add(j as u128), v)?;
                }
                Ok(k)
            }
            10 => Err("mémoire pleine".into()),
            11 => Ok(self.ranger_cube(arg)),
            13 => Ok(self.jeter_cube(arg)),
            16..=21 | 23 => Ok(crate::hote::service(code as u64, arg as u64, u64::MAX).unwrap_or(0) as u128),
            22 => Ok(crate::miroir::prendre_etat() as u128),
            // le compte des instructions jouées (instructions() du prélude)
            25 => Ok(self.pas as u128),
            // effacer n mots de l'étage 3 à partir de p (arg = p + n * 2^32 ; 0.952), comme les boucles de nouveau d'avant
            // (0.6k) : chaque page touchée comme la boucle la touchait (le premier mot écrit par ecrire_mem : chargée
            // du disque ou créée, l'ADN vérifié), puis le reste de la page effacé d'un coup s'il n'a pas de brin
            26 => {
                let (p, n) = (arg & 0xFFFF_FFFF, (arg >> 32) & 0xFFFF_FFFF);
                let base = 3u128 << 62;
                let mut k = 0u128;
                while k < n {
                    let adr = base + p + k;
                    self.ecrire_mem(adr, 0)?;
                    let (e, i) = Self::place(adr);
                    let j = (i as usize) & (PAGE - 1);
                    let fin = ((n - k) as usize).min(PAGE - j);
                    let a_des_adn = self.a_des_adn;
                    let pg = self.page_mut(e, i);
                    if pg.brins.is_none() || !a_des_adn {
                        pg.mots[j..j + fin].fill(0);
                    } else {
                        for q in 1..fin {
                            self.ecrire_mem(adr + q as u128, 0)?;
                        }
                    }
                    k += fin as u128;
                }
                Ok(0)
            }
            24 => {
                // la machine fille : le programme vtx nommé (un texte) compilé et lancé sur un Lugus neuf ; son compte
                // rendu se lit comme un fichier (le canal rendu, lire_car)
                let d = match &self.dossier {
                    Some(d) => d.clone(),
                    None => return Ok(u128::MAX),
                };
                let chemin = d.join(self.texte_memoire(arg));
                let rapport = match self.machine_fille {
                    Some(f) => f(&chemin, 2_000_000_000),
                    None => return Ok(u128::MAX),
                };
                let canal = self.canal_libre();
                self.fichiers.insert(canal, (true, rapport.chars().map(|c| c as u128).collect(), 0, String::new()));
                Ok(canal)
            }
            27 => {
                // le compilateur du lecteur d'ADN (0.6n bis) : le texte (en mémoire) compilé par vtxc128 sur une machine
                // fille, les importations cherchées dans le dossier de la machine ; ses mots se lisent comme un fichier
                let d = match &self.dossier {
                    Some(d) => d.clone(),
                    None => return Ok(u128::MAX),
                };
                // le texte entier (texte_memoire s'arrête à 4096 caractères : un nom de fichier)
                let n = self.lire(arg).min(1 << 24);
                let src: String = (0..n).map(|k| char::from_u32((self.lire(arg.wrapping_add(1 + k)) & 0x1F_FFFF) as u32).unwrap_or('?')).collect();
                let rendu = match self.compilateur {
                    Some(f) => f(&src, &d),
                    None => return Ok(u128::MAX),
                };
                let canal = self.canal_libre();
                self.fichiers.insert(canal, (true, rendu.chars().map(|c| c as u128).collect(), 0, String::new()));
                Ok(canal)
            }
            // 0.69b : t[i] hors des bornes : 32 retient l'indice, 33 arrête la machine (arg = longueur << 24 | ligne)
            32 => {
                self.borne_indice = arg;
                Ok(0)
            }
            33 => Err(hors_du_tableau((arg & 0xFF_FFFF) as u64, self.borne_indice as u64 as i64 as i128, arg >> 24)),
            // 0.950 : ce qui manque sans qu'on l'ait demandé
            // 0.952 : la mémoire du grand tas jusqu'à cette place : ici, chaque page naît quand on y écrit
            57 => Ok(1),
            54..=56 => Err(manque(code, (arg & 0xFF_FFFF) as u64)),
            31 => {
                // 0.64 : une face d'une molécule du programme (arg = k << 32 | sa place, k de 0 à 5), ou son centre (k = 6)
                let k = (arg >> 32) as u64;
                let place = (arg & 0xFFFF_FFFF) as u64;
                let code: Vec<u128> = match &self.cube_programme {
                    Some(c) if k == 6 => {
                        let n = c.mots_de(place);
                        (0..n).map(|j| c.code.get(&(place + j)).copied().unwrap_or(0)).collect()
                    }
                    _ => Vec::new(),
                };
                let lus: Vec<u128> = (0..code.len() as u128).map(|j| self.lire(place as u128 + j)).collect();
                Ok(match &self.cube_programme {
                    None => 0,
                    Some(c) => c.face(k, place, &lus),
                })
            }
            30 => {
                // 0.63 : le cube mère (un nom, comme un fichier ; il n'a pas de fréquence) : ensuite ranger_cube écrit
                // TETE-NOM-ÉTAGE-FRÉQUENCE.cub et met à jour TETE-NOM.cub (le squelette), et les pages se relisent sous
                // ce nom. Rend l'indicatif (FNV-1a du nom) ; un nom vide : plus de cube mère (0) ; un nom refusé :
                // tout à un moins un (faux)
                let mut nom = self.texte_memoire(arg);
                if nom.is_empty() {
                    self.mere = None;
                    self.mere_dossier = None;
                    return Ok(0);
                }
                // 0.859o : « ~NOM » : un cube de l'espace de l'utilisateur (~/.vercintorix/cubes, ou VTX_UTILISATEUR/cubes),
                // pas du dossier du programme : le cube du Druide, qui apprend pour cet utilisateur, d'un programme à l'autre
                let mut ailleurs = None;
                if let Some(n) = nom.strip_prefix('~') {
                    if self.dossier.is_none() {
                        return Ok(u128::MAX - 1);
                    }
                    let base = match std::env::var_os("VTX_UTILISATEUR") {
                        Some(b) => std::path::PathBuf::from(b),
                        None => match std::env::var_os("USERPROFILE").or_else(|| std::env::var_os("HOME")) {
                            Some(m) => std::path::PathBuf::from(m).join(".vercintorix"),
                            None => return Ok(u128::MAX - 1),
                        },
                    };
                    let d = base.join("cubes");
                    let _ = std::fs::create_dir_all(&d);
                    ailleurs = Some(d);
                    nom = n.to_string();
                }
                if !crate::hote::nom_de_mere_valide(&nom) {
                    return Ok(u128::MAX - 1);
                }
                if self.mere_dossier != ailleurs {
                    self.mere_dossier = ailleurs;
                    self.pages_vues.clear();
                }
                let h = crate::hote::fnv64_texte(&nom);
                if self.mere.as_deref() != Some(nom.as_str()) {
                    self.mere = Some(nom);
                    self.pages_vues.clear();
                }
                Ok(h as u128)
            }
            29 => {
                // 0.62c : choisir un cube par son chemin (cube128-ÉTAGE-FRÉQUENCE.cub, avec son anti-cube et son ombre à
                // côté : réparé s'il le faut, l'état noté pour etat_disque) : il est accordé, dans son étage, à la
                // première fréquence libre depuis la sienne, et ses points se lisent à leurs adresses ; rend cette
                // fréquence. Pas un nom de cube : u128::MAX - 1 (faux) ; absent ou illisible : u128::MAX (inconnu)
                let nom = self.texte_memoire(arg);
                let chemin = match &self.dossier {
                    Some(d) => d.join(&nom),
                    None => std::path::PathBuf::from(&nom),
                };
                // 0.63 : un cube simple, un sous-cube (accordé depuis sa fréquence) ou un cube mère (il n'a pas de
                // fréquence : accordé à l'étage 1, à la plus haute fréquence libre)
                let (e, f, mere) = match crate::hote::nom_de_cube(&chemin, "cube128") {
                    Some(crate::hote::NomCube::Simple(e, f)) | Some(crate::hote::NomCube::Sous(_, e, f)) => (e, f, false),
                    Some(crate::hote::NomCube::Mere(_)) => (1, 0xFF_FFFF, true),
                    None => return Ok(u128::MAX - 1),
                };
                let b = match crate::miroir::lire_double(&chemin, ENTETE) {
                    Some(b) if b.len() >= 8 && &b[..8] == ENTETE => b,
                    _ => return Ok(u128::MAX),
                };
                // 0.64b : un cube mère porte ses quatre étages (le descripteur de l'étage x d'un sous-cube à son étage x) :
                // la fréquence doit être libre dans chacun
                let etages: Vec<usize> = if mere { (0..4).collect() } else { vec![e] };
                let mut g = f as u128;
                while etages.iter().any(|&x| self.pages[x].keys().any(|k| (*k >> 8) == g)) {
                    g = if mere { g.wrapping_sub(1) & 0xFF_FFFF } else { (g + 1) & 0xFF_FFFF };
                }
                for &x in &etages {
                    for p in 0..256u128 {
                        self.pages_vues.insert((x, (g << 8) | p));
                    }
                }
                let taille = 4 + PAGE * 16 + PAGE / 4;
                let mut k = 8;
                while k + taille <= b.len() {
                    let hp = u32::from_le_bytes(b[k..k + 4].try_into().unwrap()) as u128;
                    let p = hp & 255;
                    let ep = if mere { ((hp >> 8) & 3) as usize } else { e };
                    let mut mots = vec![0u128; PAGE].into_boxed_slice();
                    for j in 0..PAGE {
                        mots[j] = u128::from_le_bytes(b[k + 4 + 16 * j..k + 20 + 16 * j].try_into().unwrap());
                    }
                    let br = &b[k + 4 + PAGE * 16..k + taille];
                    let brins = if br.iter().any(|&x| x != 0) {
                        self.a_des_adn = true;
                        Some(br.to_vec().into_boxed_slice())
                    } else {
                        None
                    };
                    self.pages[ep].insert((g << 8) | p, Box::new(Page { mots, brins }));
                    k += taille;
                }
                for &x in &etages {
                    self.annuaire[x].clear();
                    self.cache[x] = [(u128::MAX, std::ptr::null_mut()); 16];
                }
                self.cache_code = (u128::MAX, std::ptr::null_mut());
                Ok(g)
            }
            28 => {
                // 0.62 : lister un dossier (le nom, depuis le dossier de la machine ; vide : ce dossier lui-même). Ses noms,
                // triés, un par ligne (un sous-dossier finit par « / »), se lisent comme un fichier ; le dossier absent
                // (ou pas de dossier où chercher) : u128::MAX (inconnu) ; le nom n'est pas un dossier : u128::MAX - 1 (faux)
                let d = match &self.dossier {
                    Some(d) => d.clone(),
                    None => return Ok(u128::MAX),
                };
                let nom = self.texte_memoire(arg);
                let chemin = if nom.is_empty() { d } else { d.join(nom) };
                let rendu = match crate::hote::lister_dossier(&chemin) {
                    Ok(t) => t,
                    Err(e) => return Ok(if e { u128::MAX - 1 } else { u128::MAX }),
                };
                let canal = self.canal_libre();
                self.fichiers.insert(canal, (true, rendu.chars().map(|c| c as u128).collect(), 0, String::new()));
                Ok(canal)
            }
            // 0.849 : gene(lieu), noter_gene : le Vergobret vit dans la carte (la forge) : la machine ne sait rien
            // 0.859n : les arguments du programme en texte : leur nombre ; le caractère k de l'argument i (-1 après)
            // 0.859n : lancer(commande) : lancée par le système (sh -c ; Windows : cmd /c), attendue ; son code de sortie,
            // ou u128::MAX (impossible, tuée, ou pas de dossier de travail : comme les fichiers)
            40 => {
                let d = match &self.dossier {
                    Some(d) => d.clone(),
                    None => return Ok(u128::MAX),
                };
                let cmd = self.texte_memoire(arg);
                use std::io::Write;
                // le texte déjà écrit (gardé pour la fin quand la sortie est un tube) sort avant celui de la commande
                if self.sortie.is_empty() && !self.texte.is_empty() {
                    let t: String = self.texte.iter().filter_map(|&v| char::from_u32((v & 0x1F_FFFF) as u32)).collect();
                    print!("{}", t);
                    self.texte.clear();
                }
                let _ = std::io::stdout().flush();
                #[cfg(windows)]
                let mut p = {
                    // cmd /s /c "…" : les guillemets de la commande passent tels quels (raw_arg : pas l'échappement de Rust)
                    use std::os::windows::process::CommandExt;
                    let mut p = std::process::Command::new("cmd");
                    p.raw_arg(format!("/s /c \"{}\"", cmd));
                    p
                };
                #[cfg(not(windows))]
                let mut p = {
                    let mut p = std::process::Command::new("sh");
                    p.arg("-c").arg(&cmd);
                    p
                };
                if !d.as_os_str().is_empty() {
                    p.current_dir(d);
                }
                Ok(match p.status() {
                    Ok(s) => s.code().map(|c| c as u32 as u128).unwrap_or(u128::MAX),
                    Err(_) => u128::MAX,
                })
            }
            37 => Ok(self.arguments.len() as u128),
            38 => {
                let (i, k) = ((arg >> 32) as usize, (arg & 0xFFFF_FFFF) as usize);
                Ok(self.arguments.get(i).and_then(|a| a.chars().nth(k)).map_or(u128::MAX, |c| c as u128))
            }
            35 => Ok(u128::MAX),
            36 => Ok(0),
            34 => {
                // 0.849 : presenter_cube(f) : l'image rangée dans le cube de fréquence f de l'étage 2 (le point i :
                // 0xRRGGBB, comme ecran(l, h) l'a dimensionnée) : posée à l'étage 1 (comme rgb), présentée ; rend
                // l'empreinte de l'image (FNV-1a de 64 bits des points de 24 bits, dans l'ordre), 2^128 - 1 sans écran
                let (l, h) = (self.regarder((3u128 << 62) | 14_680_058), self.regarder((3u128 << 62) | 14_680_059));
                if !((1..=4096).contains(&l) && (1..=4096).contains(&h) && l * h <= 1 << 24) {
                    return Ok(u128::MAX);
                }
                let n = (l * h) as usize;
                let f = arg & 0xFF_FFFF;
                let mut px = vec![0u32; n];
                for (q, morceau) in px.chunks_mut(PAGE).enumerate() {
                    if let Some(mots) = self.page_vue(2, (f << 8) | q as u128) {
                        for (d, &v) in morceau.iter_mut().zip(mots.iter()) {
                            *d = (v & 0xFF_FFFF) as u32;
                        }
                    }
                }
                let mut emp: u64 = 14695981039346656037;
                for &c in &px {
                    emp = (emp ^ c as u64).wrapping_mul(1099511628211);
                }
                for (i, &c) in px.iter().enumerate() {
                    let (r, g, b) = ((c >> 16) as u128 & 255, (c >> 8) as u128 & 255, c as u128 & 255);
                    let w = ((r * 257) << 48) | ((g * 257) << 32) | ((b * 257) << 16) | 65535;
                    self.ecrire_mem((1u128 << 62) | i as u128, w)?;
                }
                self.appeler_patrouille(Ronde::Image)?;
                if let Some(mut fp) = self.presenter.take() {
                    let _ = fp(self);
                    self.presenter = Some(fp);
                }
                Ok(emp as u128)
            }
            12 => {
                // l'image présentée : la machine attend l'écran, la patrouille fait une ronde entière
                self.appeler_patrouille(Ronde::Image)?;
                if let Some(mut f) = self.presenter.take() {
                    let r = f(self);
                    self.presenter = Some(f);
                    Ok(r)
                } else {
                    Ok(0)
                }
            }
            _ => Ok(u128::MAX),
        }
    }

    fn jeter_cube(&mut self, adr: u128) -> u128 {
        let (e, i) = Self::place(adr);
        let f = i >> 24;
        let avant = self.pages[e].len();
        self.pages[e].retain(|k, _| (*k >> 8) != f);
        self.annuaire[e].clear();
        self.cache_code = (u128::MAX, std::ptr::null_mut());
        for p in 0..256u128 {
            self.pages_vues.insert((e, (f << 8) | p));
        }
        self.cache[e] = [(u128::MAX, std::ptr::null_mut()); 16];
        (avant - self.pages[e].len()) as u128
    }

    /// 0.63 : le fichier du cube (e, f) : TETE-NOM-e-f.cub sous un cube mère, TETE-e-f.cub sinon
    fn nom_fichier_cube(&self, e: usize, f: u64) -> String {
        match &self.mere {
            Some(m) => format!("cube128-{}-{}-{}.cub", m, crate::hote::lettre_etage(e), f),
            None => format!("cube128-{}-{}.cub", crate::hote::lettre_etage(e), f),
        }
    }

    fn ranger_cube(&mut self, adr: u128) -> u128 {
        let (e, i) = Self::place(adr);
        let f = i >> 24;
        let d = match (&self.mere_dossier, &self.dossier) {
            (_, None) => return u128::MAX,
            (Some(m), _) => m.clone(),
            (None, Some(d)) => d.clone(),
        };
        // 0.864 : les pages du cube encore sur le disque, jamais lues, sont relues d'abord : ranger un cube ne les perd plus
        if let Ok(l) = std::fs::metadata(d.join(self.nom_fichier_cube(e, f as u64))) {
            // 0.918 : un cube creux dit lui-même son nombre de pages
            let au_plus = crate::miroir::pages_creuses(&d.join(self.nom_fichier_cube(e, f as u64)))
                .unwrap_or((l.len().saturating_sub(8) as usize) / (4 + PAGE * 16 + PAGE / 4));
            let mut reste = au_plus;
            for p in 0..256u128 {
                if reste == 0 {
                    break;
                }
                let avant = self.pages[e].contains_key(&((f << 8) | p));
                if !avant && !self.pages_vues.contains(&(e, (f << 8) | p)) {
                    self.page_disque(e, (f << 24) | (p << 16));
                }
                if self.pages[e].contains_key(&((f << 8) | p)) && !avant {
                    reste -= 1;
                }
            }
        }
        let mut cles: Vec<u128> = self.pages[e]
            .iter()
            .filter(|(k, p)| (*k >> 8) == f && (p.mots.iter().any(|&v| v != 0) || p.brins.as_ref().map_or(false, |b| b.iter().any(|&x| x != 0))))
            .map(|(k, _)| *k)
            .collect();
        cles.sort();
        let mut b: Vec<u8> = ENTETE.to_vec();
        for k in &cles {
            let p = &self.pages[e][k];
            b.extend_from_slice(&((k & 255) as u32).to_le_bytes());
            for &v in p.mots.iter() {
                b.extend_from_slice(&v.to_le_bytes());
            }
            match &p.brins {
                Some(br) => b.extend_from_slice(br),
                None => b.extend(std::iter::repeat(0u8).take(PAGE / 4)),
            }
        }
        if crate::miroir::ecrire_double(&d.join(self.nom_fichier_cube(e, f as u64)), &b).is_err() {
            return u128::MAX;
        }
        // 0.63 : sous un cube mère, son squelette est mis à jour (le descripteur du sous-cube à l'adresse #f)
        if let Some(m) = self.mere.clone() {
            if crate::hote::mere_mettre_a_jour(&d, "cube128", &m, e, f as u64, cles.len() as u64, &b, true).is_err() {
                return u128::MAX;
            }
        }
        cles.len() as u128
    }

    // --- exécution
    pub fn executer(&mut self, max_pas: u64) -> Resultat {
        while !self.arrete {
            // la boucle serrée : jusqu'au prochain pas où l'un des contrôles ci-dessous peut agir (la limite, l'arrêt
            // demandé, une avarie, la ronde de la patrouille), aucun ne peut agir ; là, l'itération entière les refait
            let mut borne = max_pas;
            if self.arret.is_some() {
                borne = borne.min(self.pas.wrapping_add(0xF_FFFF) & !0xF_FFFF);
            }
            if let Some(a) = self.avaries.front() {
                borne = borne.min(a.0.max(self.pas));
            }
            if self.patrouille.is_some() {
                let t = (self.pas & !0xFFFF) | 0x8000;
                borne = borne.min(if t >= self.pas { t } else { t + 0x1_0000 });
            }
            while self.pas < borne && !self.arrete {
                self.pas_unique()?;
            }
            if self.arrete {
                break;
            }
            if self.pas >= max_pas {
                return Err(format!("limite de {} instructions atteinte", max_pas));
            }
            if self.pas & 0xF_FFFF == 0 {
                if let Some(a) = self.arret {
                    if a.load(std::sync::atomic::Ordering::Relaxed) {
                        return Err("programme arrêté".into());
                    }
                }
            }
            if !self.avaries.is_empty() && self.avaries[0].0 <= self.pas {
                let (_, i, b) = self.avaries.pop_front().unwrap();
                let w = self.regarder(i) ^ (1u128 << (b & 127));
                self.poser_code(i, w);
            }
            if self.pas & 0xFFFF == 0x8000 && self.patrouille.is_some() {
                self.appeler_patrouille(Ronde::Tic)?;
            }
            self.pas_unique()?;
        }
        Ok(())
    }

    /// Une opération entière à la largeur 64, calculée en u64 ; faux si elle n'est pas de celles-là (chemin général).
    #[inline(always)]
    fn court64(&mut self, op: u16, d: usize, s: usize, t: usize, h: u64) -> bool {
        let sv = self.r[s] as u64;
        let tv = self.r[t] as u64;
        let si = (h as u32 as i32) as i64 as u64;
        let (v, c) = match op {
            0x01 => sv.overflowing_add(tv),
            0x06 => sv.overflowing_add(si),
            0x02 | 0x07 | 0x0E | 0x0F => {
                let y = if op == 0x02 || op == 0x0E { tv } else { si };
                let x = sv.wrapping_sub(y);
                if (op == 0x02 || op == 0x07) && d != 0 {
                    self.r[d] = x as u128;
                }
                self.z = x == 0;
                self.c = sv < y;
                return true;
            }
            0x03 => (sv.wrapping_mul(tv), false),
            0x14 => (sv & tv, false),
            0x15 => (sv | tv, false),
            0x16 => (sv ^ tv, false),
            0x08 => (sv << (tv & 63), false),
            0x09 => (sv >> (tv & 63), false),
            0x17 => (((sv as i64) >> (tv & 63)) as u64, false),
            0x18 => (si, false),
            0x19 => (h & 0xFFFF_FFFF, false),
            0x1F => {
                // ETG : l'étage dans les deux bits hauts (z et c ne changent pas)
                if d != 0 {
                    self.r[d] = ((sv & !(3u64 << 62)) | ((h & 3) << 62)) as u128;
                }
                return true;
            }
            _ => return false,
        };
        if d != 0 {
            self.r[d] = v as u128;
        }
        self.z = v == 0;
        self.c = c;
        true
    }

    #[inline(always)]
    pub fn pas_unique(&mut self) -> Resultat {
        let h = self.demi(self.pc);
        let op = (h >> 48) as u16;
        let d = ((h >> 44) & 15) as usize;
        let s = ((h >> 40) & 15) as usize;
        let t = ((h >> 36) & 15) as usize;
        let wl = ((h >> 32) & 15) as u32;
        // le chemin court : les opérations entières à la largeur 64 (l'entier par défaut du langage), en u64
        if wl == 1 && self.court64(op, d, s, t, h) {
            self.pc = (self.pc + 1) & M120;
            self.pas += 1;
            return Ok(());
        }
        // le chemin court à la largeur 128 : les sauts, les accès à la mémoire et à la pile, MOV (les mêmes calculs
        // que leurs bras du match plus bas, sans les masques des autres largeurs)
        if wl == 0 {
            let si = ((h & 0xFFFF_FFFF) as u32 as i32) as i128 as u128;
            let suivant = (self.pc + 1) & M120;
            match op {
                0x30 => {
                    self.pc = (h & 0xFFFF_FFFF) as u128;
                    self.pas += 1;
                    return Ok(());
                }
                0x31 | 0x32 | 0x35 | 0x36 => {
                    let saut = match op {
                        0x31 => self.z,
                        0x32 => !self.z,
                        0x35 => self.c,
                        _ => !self.c,
                    };
                    self.pc = if saut { (h & 0xFFFF_FFFF) as u128 } else { suivant };
                    self.pas += 1;
                    return Ok(());
                }
                0x20 | 0x25 | 0x28 => {
                    let v = match op {
                        0x20 => {
                            let a = self.r[s].wrapping_add(si);
                            if a < NULLES {
                                return Err(NULLE.into());
                            }
                            self.lire(a)
                        }
                        0x25 => self.lire(self.r[13].wrapping_add(si) & M120),
                        _ => {
                            let v = self.lire(self.r[14]);
                            self.r[14] = (self.r[14] + 1) & M120;
                            v
                        }
                    };
                    self.ecrire(d, v);
                    if op != 0x28 {
                        self.z = v == 0;
                        self.c = false;
                    }
                    self.pc = suivant;
                    self.pas += 1;
                    return Ok(());
                }
                0x21 | 0x26 | 0x27 => {
                    match op {
                        0x21 => {
                            let a = self.r[d].wrapping_add(si);
                            if a < NULLES {
                                return Err(NULLE.into());
                            }
                            self.ecrire_mem(a, self.r[s])?
                        }
                        0x26 => self.ecrire_mem(self.r[13].wrapping_add(si) & M120, self.r[d])?,
                        _ => {
                            let v = self.r[s];
                            self.r[14] = self.r[14].wrapping_sub(1) & M120;
                            self.ecrire_mem(self.r[14], v)?;
                        }
                    }
                    self.pc = suivant;
                    self.pas += 1;
                    return Ok(());
                }
                0x0B => {
                    let v = self.r[s];
                    self.ecrire(d, v);
                    self.pc = suivant;
                    self.pas += 1;
                    return Ok(());
                }
                _ => {}
            }
        }
        self.pas_general(h)
    }

    /// les autres instructions (le grand match), à part : le chemin court ne paie pas sa préparation
    #[inline(never)]
    fn pas_general(&mut self, h: u64) -> Resultat {
        let op = (h >> 48) as u16;
        let d = ((h >> 44) & 15) as usize;
        let s = ((h >> 40) & 15) as usize;
        let t = ((h >> 36) & 15) as usize;
        let wl = ((h >> 32) & 15) as u32;
        let imm = (h & 0xFFFF_FFFF) as u128;
        let si = (imm as u32 as i32) as i128 as u128;
        let l: u32 = match wl {
            0 => 128,
            1 => 64,
            _ => return Err(format!("largeur {} refusée à la demi-instruction {}", wl, self.pc)),
        };
        let m = masque(l);
        let (sv, tv, dv) = (self.r[s], self.r[t], self.r[d]);
        let (sm, tm) = (sv & m, tv & m);
        let nq = l / 2;
        let mut suivant = (self.pc + 1) & M120;
        match op {
            0x00 => {}
            0x01 | 0x06 => {
                let y = if op == 0x01 { tm } else { si & m };
                let (x, c) = if l == 128 { sm.overflowing_add(y) } else { let x = sm + y; (x & m, x > m) };
                self.poser(d, x, c, l);
            }
            0x02 | 0x07 | 0x0E | 0x0F => {
                let y = if op == 0x02 || op == 0x0E { tm } else { si & m };
                let x = sm.wrapping_sub(y) & m;
                if op == 0x02 || op == 0x07 {
                    self.ecrire(d, x);
                }
                self.z = x == 0;
                self.c = sm < y;
            }
            0x03 => self.poser(d, sm.wrapping_mul(tm), false, l),
            0x4E => {
                let v = if l == 128 { U256mulhi(sm, tm) } else if l == 64 { (sm * tm) >> 64 } else { (sm * tm) >> 32 };
                self.poser(d, v, false, l);
            }
            0x1E => {
                let (a, b) = (signe(sm, l), signe(tm, l));
                let v = if l == 128 { mulhs128(a, b) } else { ((a * b) >> l) as u128 };
                self.poser(d, v, false, l);
            }
            0x0C => self.poser(d, if tm == 0 { m } else { sm / tm }, false, l),
            0x0D => self.poser(d, if tm == 0 { sm } else { sm % tm }, false, l),
            0x1A | 0x1B => {
                let (a, b) = (signe(sm, l), signe(tm, l));
                let r = if b == 0 {
                    if op == 0x1A { m } else { sm }
                } else {
                    let min = if l == 128 { i128::MIN } else { -(1i128 << (l - 1)) };
                    if a == min && b == -1 {
                        if op == 0x1A { a as u128 } else { 0 }
                    } else if op == 0x1A {
                        (a / b) as u128
                    } else {
                        (a % b) as u128
                    }
                };
                self.poser(d, r, false, l);
            }
            0x04 => self.poser(d, sm << 2, false, l),
            0x05 => self.poser(d, sm >> 2, false, l),
            0x08 => self.poser(d, sm << (tv & (l as u128 - 1)), false, l),
            0x09 => self.poser(d, sm >> (tv & (l as u128 - 1)), false, l),
            0x17 => self.poser(d, (signe(sm, l) >> (tv & (l as u128 - 1))) as u128, false, l),
            0x14 => self.poser(d, sm & tm, false, l),
            0x15 => self.poser(d, sm | tm, false, l),
            0x16 => self.poser(d, sm ^ tm, false, l),
            0x12 => self.poser(d, !sm, false, l),
            0x1C => self.poser(d, sm, false, 128),
            0x1D => self.poser(d, signe(sm, l) as u128, false, 128),
            0x4C => {
                let (x1, c1) = sm.overflowing_add(tm);
                let (x2, c2) = x1.overflowing_add(self.c as u128);
                if l == 128 {
                    self.poser(d, x2, c1 || c2, l);
                } else {
                    let x = sm + tm + self.c as u128;
                    self.poser(d, x, x > m, l);
                }
            }
            0x4D => {
                let c = self.c as u128;
                // l'emprunt : S < T + C (T + C peut valoir 2^128)
                let emprunt = if c == 1 && tm == u128::MAX { true } else { sm < tm + c };
                self.poser(d, sm.wrapping_sub(tm).wrapping_sub(c), emprunt, l);
            }
            0x50 => self.poser(d, sm.count_ones() as u128, false, 128),
            0x0A | 0x2B => {
                let k = self.demi(suivant) as u128;
                let v = if op == 0x0A { k } else { (k << 64) | (dv & M64) };
                self.poser(d, v, false, 128);
                suivant = (suivant + 1) & M120;
            }
            0x18 => self.poser(d, si, false, l),
            0x19 => self.poser(d, imm, false, l),
            0x0B => self.ecrire(d, sv),
            0x1F | 0x22 => {
                let e = if op == 0x1F { imm & 3 } else { tv & 3 };
                self.ecrire(d, (sm & !(3u128 << (l - 2))) | (e << (l - 2)));
            }
            0x10 | 0x11 | 0x13 => {
                let mut r = 0u128;
                for k in 0..nq {
                    let (x, y) = ((sm >> (2 * k)) & 3, (tm >> (2 * k)) & 3);
                    let q = match op {
                        0x10 => x.min(y),
                        0x11 => x.max(y),
                        _ => (x + y) & 3,
                    };
                    r |= q << (2 * k);
                }
                self.poser(d, r, false, l);
            }
            0x4F => {
                let x = sm ^ tm;
                self.poser(d, !(x | (x >> 1)) & F128 & m, false, l);
            }
            0x56 => self.poser(d, ((sm & tm) & V128) | ((sm | tm) & F128), false, l),
            0x57 => self.poser(d, ((sm | tm) & V128) | ((sm & tm) & F128), false, l),
            0x58 | 0x59 => {
                let v = ((sm & V128) >> 1) | ((sm & F128) << 1);
                self.poser(d, if op == 0x59 { v ^ m } else { v }, false, l);
            }
            0x5A => self.poser(d, (sm >> ((tv & (nq as u128 - 1)) * 2)) & 3, false, 128),
            0x54 => {
                let n = nq as u128;
                let v = (self.lire(sv.wrapping_add(tv / n)) >> ((tv % n) * 2)) & 3;
                self.poser(d, v, false, 128);
            }
            0x55 => {
                let n = nq as u128;
                let a = sv.wrapping_add(tv / n);
                let k = (tv % n) * 2;
                let v = (self.lire(a) & !(3u128 << k)) | ((dv & 3) << k);
                self.ecrire_mem(a, v)?;
            }
            0x38 => {
                let (a, b) = (voies_l(sv, l), voies_l(tv, l));
                let v = (0..4).fold(0u128, |acc, k| acc.wrapping_add(a[k] * b[k]));
                self.poser(d, v, false, l);
            }
            0x39 => {
                let sp = self.r[14];
                let lit = |mm: &mut Spu128, j: u128| mm.lire(sp.wrapping_add(4).wrapping_sub(j) & M120);
                let (n, wd, q, k, o) = (lit(self, 0), lit(self, 1), lit(self, 2), lit(self, 3), lit(self, 4));
                let qs: Vec<[u128; 4]> = (0..wd).map(|j| voies_l(self.lire(q.wrapping_add(j)), l)).collect();
                for i in 0..n {
                    let mut acc = 0u128;
                    for j in 0..wd {
                        let p = voies_l(self.lire(k.wrapping_add(i.wrapping_mul(wd)).wrapping_add(j)), l);
                        for mm in 0..4 {
                            acc = acc.wrapping_add(qs[j as usize][mm] * p[mm]);
                        }
                    }
                    self.ecrire_mem(o.wrapping_add(i), acc & m)?;
                }
            }
            0x20 | 0x29 => {
                let a = sv.wrapping_add(if op == 0x20 { si } else { tv });
                if a < NULLES {
                    return Err(NULLE.into());
                }
                let v = self.lire(a);
                self.poser(d, v, false, 128);
            }
            0x21 | 0x2A => {
                let a = dv.wrapping_add(if op == 0x21 { si } else { tv });
                if a < NULLES {
                    return Err(NULLE.into());
                }
                self.ecrire_mem(a, sv)?
            }
            // 0.70 : LDT / STT, la case T d'un tableau, vérifiée (la poignée : S pour LDT, D pour STT ; imm : la ligne).
            // À la largeur L : la longueur M[étage3(P)], l'adresse des données M[étage3(P + 2)], la case
            // M[étage3(données + T)] ; T hors de 0..longueur (sans signe) : la machine s'arrête et dit la ligne.
            0x2C | 0x2D => {
                let etage3 = |x: u128| (x & m & !(3u128 << (l - 2))) | (3u128 << (l - 2));
                let poignee = if op == 0x2C { sv } else { dv };
                let n = self.lire(etage3(poignee));
                if tm >= n {
                    return Err(hors_du_tableau(imm as u64, signe(tm, l), n));
                }
                let donnees = self.lire(etage3(poignee.wrapping_add(2)));
                let case = etage3(donnees.wrapping_add(tm));
                if op == 0x2C {
                    let v = self.lire(case);
                    self.poser(d, v, false, 128);
                } else {
                    self.ecrire_mem(case, sv)?;
                }
            }
            0x25 => {
                let v = self.lire(self.r[13].wrapping_add(si) & M120);
                self.poser(d, v, false, 128);
            }
            0x26 => self.ecrire_mem(self.r[13].wrapping_add(si) & M120, dv)?,
            0x27 => {
                self.r[14] = self.r[14].wrapping_sub(1) & M120;
                self.ecrire_mem(self.r[14], sv)?;
            }
            0x28 => {
                let v = self.lire(self.r[14]);
                self.r[14] = (self.r[14] + 1) & M120;
                self.ecrire(d, v);
            }
            0x30 | 0x31 | 0x32 | 0x35 | 0x36 | 0x33 => {
                let saut = match op {
                    0x31 => self.z,
                    0x32 => !self.z,
                    0x35 => self.c,
                    0x36 => !self.c,
                    _ => true,
                };
                if op == 0x33 {
                    self.r[14] = self.r[14].wrapping_sub(1) & M120;
                    self.ecrire_mem(self.r[14], suivant)?;
                    if !self.controles.is_empty() && self.controles.iter().any(|z| z.0 == imm) {
                        self.appeler_patrouille(Ronde::Entree(imm))?;
                    }
                }
                if saut {
                    suivant = imm;
                }
            }
            0x34 => {
                if !self.controles.is_empty() {
                    let w = self.pc;
                    if let Some(&(d, _)) = self.controles.iter().find(|z| z.0 <= w && w < z.1) {
                        self.appeler_patrouille(Ronde::Sortie(d))?;
                    }
                }
                suivant = self.lire(self.r[14]) & M120;
                self.r[14] = (self.r[14] + 1) & M120;
            }
            0x23 => {
                let v = self.entree.pop_front().unwrap_or(0);
                self.ecrire(d, v);
            }
            0x24 => {
                if !self.controles.is_empty() {
                    self.appeler_patrouille(Ronde::Effet)?;
                }
                self.sortie.push(sv)
            }
            0x51 => {
                let v = self.lire_canal(sv);
                self.poser(d, v, false, l);
            }
            0x52 => {
                if !self.controles.is_empty() {
                    self.appeler_patrouille(Ronde::Effet)?;
                }
                self.ecrire_canal(tv, sv)
            }
            0x53 => {
                let v = self.service(sv, tv)?;
                self.poser(d, v, false, l);
            }
            0x5E => {
                let q = (si & 3) as u8;
                let mut k = 0u128;
                while k < tv {
                    self.marquer(sv.wrapping_add(k), q);
                    k += 1;
                }
            }
            0x5F => {
                let v = self.brin(sv);
                self.poser(d, v, false, 128);
            }
            // --- flottants quaternaires (le format par la largeur)
            0x40..=0x4B | 0x5B | 0x5C | 0x5D | 0x6C | 0x6D | 0x6E => {
                let f = format(wl);
                let (a, b) = (sv & f.masque(), tv & f.masque());
                let li = match imm & 3 {
                    1 => 64,
                    _ => 128,
                };
                let v = match op {
                    0x40 => f.add(a, b),
                    0x41 => f.sub(a, b),
                    0x42 => f.mul(a, b),
                    0x43 => f.div(a, b),
                    0x47 => f.racine(a),
                    0x44 => (f.cmp(a, b) == 0) as u128,
                    0x45 => (f.cmp(a, b) == 1) as u128,
                    0x46 => (f.cmp(a, b) < 2) as u128,
                    0x5D => f.cmp(a, b),
                    0x5B => f.neg(a),
                    0x5C => f.etat(a),
                    0x48 => f.de_entier(sv, li, false),
                    0x49 => f.de_entier(sv, li, true),
                    0x4A => f.vers_entier(a, false, li),
                    0x4B => f.vers_entier(a, true, li),
                    0x6E => {
                        let g = format((imm & 3) as u32);
                        g.vers(&f, sv & g.masque())
                    }
                    0x6C => f.vers_ieee(a),
                    _ => f.de_ieee(sv & f.masque()),
                };
                self.poser(d, v, false, 128);
            }
            // --- les voies
            0x80..=0x84 | 0x89..=0x8B => {
                let (a, b) = (voies(sv), voies(tv));
                let v = match op {
                    0x80 => de_voies([a[0] + b[0], a[1] + b[1], a[2] + b[2], a[3] + b[3]]),
                    0x81 => de_voies([0, 1, 2, 3].map(|k| a[k].wrapping_sub(b[k]))),
                    0x82 => de_voies([0, 1, 2, 3].map(|k| a[k] * b[k])),
                    0x83 => de_voies([0, 1, 2, 3].map(|k| a[k].min(b[k]))),
                    0x84 => de_voies([0, 1, 2, 3].map(|k| a[k].max(b[k]))),
                    0x89 => de_voies([sv & M32; 4]),
                    0x8A => a[(tv & 3) as usize],
                    _ => {
                        let mut c = voies(dv);
                        c[(imm & 3) as usize] = sv & M32;
                        de_voies(c)
                    }
                };
                self.poser(d, v, false, 128);
            }
            // --- la matière
            0x90 => {
                let k = (tv & 7) as usize;
                let v = if k < 6 { (sv >> CODONS[k].0) & ((1u128 << CODONS[k].1) - 1) } else { 0 };
                self.poser(d, v, false, 128);
            }
            0x91 => {
                let k = (imm & 7) as usize;
                let v = if k < 6 {
                    let (dec, nb) = CODONS[k];
                    let mk = ((1u128 << nb) - 1) << dec;
                    (sv & !mk) | ((tv << dec) & mk)
                } else {
                    sv
                };
                self.poser(d, v, false, 128);
            }
            0x92 => {
                let p = (imm & 511).min(256);
                let (a, b) = (voies(sv), voies(tv));
                let mel = |x: u128, y: u128| (x * (256 - p) + y * p) >> 8;
                let mut mat = (((a[0] >> 30) | (b[0] >> 30)) & 3) << 30;
                for k in 1..6 {
                    let (dec, _) = CODONS[k];
                    mat |= mel((a[0] >> dec) & 63, (b[0] >> dec) & 63) << dec;
                }
                self.poser(d, de_voies([mat, mel(a[1], b[1]), mel(a[2], b[2]), mel(a[3], b[3])]), false, 128);
            }
            0x93 => self.poser(d, sv ^ (((1u128 << 96) - 1) << 32), false, 128),
            0x3F => self.arrete = true,
            _ => return Err(format!("code d'opération inconnu : {:#06x} à la demi-instruction {}", op, self.pc)),
        }
        self.pc = suivant;
        self.pas += 1;
        Ok(())
    }

    /// « pas|sorties|mémoire (étages 1 à 3)|B:brins|T:texte », comme la machine de référence
    pub fn ligne_corpus(&self) -> String {
        let mut mem: Vec<(u128, u128)> = Vec::new();
        let mut br: Vec<(u128, u128)> = Vec::new();
        for e in 0..4usize {
            for (k, p) in &self.pages[e] {
                for j in 0..PAGE {
                    let cle = ((e as u128) << 120) | (k << 16) | j as u128;
                    if e >= 1 && p.mots[j] != 0 {
                        mem.push((cle, p.mots[j]));
                    }
                    if let Some(b) = &p.brins {
                        let q = (b[j / 4] >> (2 * (j % 4))) & 3;
                        if q != 0 {
                            br.push((cle, q as u128));
                        }
                    }
                }
            }
        }
        mem.sort();
        br.sort();
        let mut s = format!(
            "{}|{}|{}|B:{}",
            self.pas,
            self.sortie.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(","),
            mem.iter().map(|(k, v)| format!("{}:{}", k, v)).collect::<Vec<_>>().join(","),
            br.iter().map(|(k, v)| format!("{}:{}", k, v)).collect::<Vec<_>>().join(",")
        );
        if !self.texte.is_empty() {
            s.push_str("|T:");
            s.push_str(&self.texte.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(","));
        }
        s
    }
}

/// les 128 bits hauts du produit sans signe de deux mots de 128 bits
#[allow(non_snake_case)]
fn U256mulhi(a: u128, b: u128) -> u128 {
    crate::qflot128::U256::mul(a, b).hi
}

/// les 128 bits hauts du produit signé
fn mulhs128(a: i128, b: i128) -> u128 {
    let neg = (a < 0) != (b < 0);
    let p = crate::qflot128::U256::mul(a.unsigned_abs(), b.unsigned_abs());
    if !neg {
        return p.hi;
    }
    // l'opposé sur 256 bits : complément et un
    let lo = (!p.lo).wrapping_add(1);
    let hi = (!p.hi).wrapping_add((lo == 0) as u128);
    hi
}

#[allow(dead_code)]
pub fn q128() -> crate::qflot128::Fmt {
    Q128
}

/// 0.950 : ce qui manque sans qu'on l'ait demandé (les services 54, 55 et 56 : __diviseur, __rempli, __nombre_a)
pub fn manque(code: u128, ligne: u64) -> String {
    let module = if ligne >> 16 == 0 { String::new() } else { format!(" du module {}", ligne >> 16) };
    let quoi = match code {
        54 => "une division par zéro ; la machine s'arrête plutôt que de donner un nombre faux (« a / b sinon v » dit quoi prendre alors)",
        55 => "rien à prendre dans un tableau vide ; la machine s'arrête (« premier(t) sinon v » dit quoi prendre alors)",
        _ => "ce texte n'est pas un nombre ; la machine s'arrête (« nombre(t) sinon v » dit quoi prendre alors)",
    };
    format!("ligne {}{} : {}", ligne & 0xFFFF, module, quoi)
}

/// 0.70 : le message d'un t[i] hors de son tableau (LDT, STT, et le service 33 de __borne)
pub fn hors_du_tableau(ligne: u64, indice: i128, n: u128) -> String {
    // 0.938 : la ligne dans son fichier, et le module (bits 16 à 23 ; 0 : le programme)
    let module = if ligne >> 16 == 0 { String::new() } else { format!(" du module {}", ligne >> 16) };
    format!("ligne {}{} : t[{}] est hors du tableau (sa longueur : {}, les indices vont de 0 à {}) ; la machine s'arrête \
             plutôt que de lire ou d'écrire à côté", ligne & 0xFFFF, module, indice, n,
            if n == 0 { "rien : il est vide".to_string() } else { (n - 1).to_string() })
}
