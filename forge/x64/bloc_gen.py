import subprocess
def hexa(asm):
    open('t.s','w').write('.intel_syntax noprefix\n'+asm+'\n')
    subprocess.run(['as','--64','-o','t.o','t.s'],check=True)
    subprocess.run(['objcopy','-O','binary','-j','.text','t.o','t.bin'],check=True)
    return ' '.join('%02X'%b for b in open('t.bin','rb').read())
N=hex(0xC000000000000000+14680060); A=hex(0xC000000000000000+14680061); NN=hex(0xC000000000000000+14680062)
prog=[
 ('ici','c.x_rbloc'),
 ('asm','push rbx\npush rcx\npush rsi\npush rdi\npush rbp\npush r8\npush r9\npush r10\npush r11\npush r12\npush r13\npush r14\npush r15\nmov rbx, rax\nmovabs rax, %s\nxor edx, edx'%A),
 ('call','c.x_rlire'),
 ('asm','mov r12, rax\nmov r13, rdx\nmovabs rax, %s\nxor edx, edx'%NN),
 ('call','c.x_rlire'),
 ('asm','mov r14, rax\nmovabs rax, %s\nxor edx, edx'%N),
 ('call','c.x_rlire'),
 ('call','c.x_rchemin'),
 ('asm','cmp rbx, 6'),
 ('jcc',5,'charger'),
 ('asm','mov eax, 5'),
 ('call','elem(c.x_rio, XIO_OUVRIR)'),
 ('asm','cmp rax, -1'),
 ('jcc',4,'echec'),
 ('asm','mov rbp, rax\nxor r15d, r15d'),
 ('lab','s1'),
 ('asm','cmp r15, r14'),
 ('jcc',3,'sfin'),
 ('asm','mov rax, r12\nmov rdx, r13\nadd rax, r15\nadc rdx, 0'),
 ('call','c.x_rlire'),
 ('asm','mov rsi, rax\nmov rdi, rdx\nmov r8d, 16'),
 ('lab','s2'),
 ('asm','mov rcx, rsi\nand ecx, 0xFF\nmov rax, rbp'),
 ('call','elem(c.x_rio, XIO_ECRIRE)'),
 ('asm','shrd rsi, rdi, 8\nshr rdi, 8\ndec r8d'),
 ('jcc',5,'s2'),
 ('asm','inc r15'),
 ('jmp','s1'),
 ('lab','sfin'),
 ('asm','mov rax, rbp'),
 ('call','elem(c.x_rio, XIO_FERMER)'),
 ('asm','test rax, rax'),
 ('jcc',5,'echec'),
 ('asm','mov rax, r14'),
 ('jmp','fin'),
 ('lab','charger'),
 ('asm','mov eax, 3'),
 ('call','elem(c.x_rio, XIO_OUVRIR)'),
 ('asm','cmp rax, -1'),
 ('jcc',4,'echec'),
 ('asm','mov rbp, rax\nxor r15d, r15d'),
 ('lab','c1'),
 ('asm','cmp r15, r14'),
 ('jcc',3,'cfin'),
 ('asm','xor esi, esi\nxor edi, edi\nxor r8d, r8d'),
 ('lab','c2'),
 ('asm','mov rax, rbp'),
 ('call','elem(c.x_rio, XIO_LIRE)'),
 ('asm','cmp rax, -1'),
 ('jcc',4,'cfin'),
 ('asm','mov ecx, r8d\nshl ecx, 3\ncmp r8d, 8\njae 1f\nshl rax, cl\nor rsi, rax\njmp 2f\n1: sub ecx, 64\nshl rax, cl\nor rdi, rax\n2: inc r8d\ncmp r8d, 16'),
 ('jcc',5,'c2'),
 ('asm','mov rax, r12\nmov rdx, r13\nadd rax, r15\nadc rdx, 0\npush rdx\npush rax\nmov rax, rsi\nmov rdx, rdi'),
 ('call','c.x_recrit'),
 ('asm','add rsp, 16\ninc r15'),
 ('jmp','c1'),
 ('lab','cfin'),
 ('asm','mov rax, rbp'),
 ('call','elem(c.x_rio, XIO_FERMER)'),
 ('asm','mov rax, r15'),
 ('jmp','fin'),
 ('lab','echec'),
 ('asm','mov rax, -1'),
 ('lab','fin'),
 ('asm','pop r15\npop r14\npop r13\npop r12\npop r11\npop r10\npop r9\npop r8\npop rbp\npop rdi\npop rsi\npop rcx\npop rbx\nret'),
]
labs=sorted({p[1] for p in prog if p[0]=='lab'})
out=["// 0.859l : R_BLOC (rax 6 : sauver_bloc, 7 : charger_bloc ; écrit par forge/x64/bloc_gen.py) : le nom, l'adresse et",
     "// le nombre de mots lus dans @3[14680060..14680062] (comme Lugus) ; un mot : 16 octets, le bas d'abord ; rax le",
     "// nombre de mots écrits ou lus, -1 si le fichier ne s'ouvre pas ; tous les registres gardés sauf rax et rdx",
     "fonction x_routine_bloc(c: Ctx) {"]
for l in labs: out.append(f"    soit b_{l} = x_lab(c);")
for p in prog:
    k=p[0]
    if k=='ici': out.append(f"    x_ici(c, {p[1]});")
    elif k=='asm': out.append(f'    x_hex(c, "{hexa(p[1])}");')
    elif k=='call': out.append(f"    x_call(c, {p[1]});")
    elif k=='jcc': out.append(f"    x_jcc(c, {p[1]}, b_{p[2]});")
    elif k=='jmp': out.append(f"    x_jmp(c, b_{p[1]});")
    elif k=='lab': out.append(f"    x_ici(c, b_{p[1]});")
out.append("}")
open('bloc.vtx','w').write('\n'.join(out)+'\n')
