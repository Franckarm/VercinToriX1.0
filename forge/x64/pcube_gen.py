import subprocess, tempfile, os


class gen:
    @staticmethod
    def hexa(asm):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, 't.s'), 'w').write('.intel_syntax noprefix\n' + asm + '\n')
            subprocess.run(['as', '--64', '-o', os.path.join(d, 't.o'), os.path.join(d, 't.s')], check=True)
            subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', os.path.join(d, 't.o'), os.path.join(d, 't.bin')], check=True)
            return ' '.join('%02X' % b for b in open(os.path.join(d, 't.bin'), 'rb').read())


L=hex(0xC000000000000000+14680058); H=hex(0xC000000000000000+14680059)
prog=[
 ('ici','c.x_rpcube'),
 ('asm','push rbx\npush rcx\npush rsi\npush rdi\npush rbp\npush r8\npush r9\npush r10\npush r11\npush r12\npush r13\npush r14\npush r15\nmov ebx, 0xFFFFFF\nand rbx, rax\nshl rbx, 24\nmovabs rax, %s\nxor edx, edx'%L),
 ('call','c.x_rlire'),
 ('asm','mov r12, rax\nmov r13, rdx\nmovabs rax, %s\nxor edx, edx'%H),
 ('call','c.x_rlire'),
 # check 1 <= l,h <= 4096, l*h <= 2^24
 ('asm','test r13, r13\njnz 1f\ntest rdx, rdx\njnz 1f\nlea rcx, [r12 - 1]\ncmp rcx, 4095\nja 1f\nlea rcx, [rax - 1]\ncmp rcx, 4095\nja 1f\nimul rax, r12\ncmp rax, 0x1000000\nja 1f\nmov r14, rax\nxor r15d, r15d\nmovabs rbp, 14695981039346656037\njmp 2f\n1: xor r14d, r14d\nmov r15, -1\n2:'),
 ('asm','cmp r15, -1'),
 ('jcc',4,'echec'),
 ('lab','b'),
 ('asm','cmp r15, r14'),
 ('jcc',3,'fin'),
 ('asm','mov rax, rbx\nor rax, r15\nmovabs rdx, 0x8000000000000000\nor rax, rdx\nxor edx, edx'),
 ('call','c.x_rlire'),
 ('asm','and eax, 0xFFFFFF\nxor rbp, rax\nmovabs rcx, 1099511628211\nimul rbp, rcx\nmov rsi, rax\nshr esi, 16\nimul rsi, rsi, 257\nshl rsi, 48\nmov rdi, rax\nshr edi, 8\nand edi, 255\nimul rdi, rdi, 257\nshl rdi, 32\nor rsi, rdi\nmovzx edi, al\nimul rdi, rdi, 257\nshl rdi, 16\nor rsi, rdi\nor rsi, 65535\nmovabs rax, 0x4000000000000000\nor rax, r15\nxor edx, edx\npush rdx\npush rax\nmov rax, rsi'),
 ('call','c.x_recrit'),
 ('asm','add rsp, 16\ninc r15'),
 ('jmp','b'),
 ('lab','echec'),
 ('asm','mov rax, -1\nmov rdx, -1'),
 ('jmp','sortie'),
 ('lab','fin'),
 ('asm','mov rax, rbp\nxor edx, edx'),
 ('lab','sortie'),
 ('asm','pop r15\npop r14\npop r13\npop r12\npop r11\npop r10\npop r9\npop r8\npop rbp\npop rdi\npop rsi\npop rcx\npop rbx\nret'),
]
labs=sorted({p[1] for p in prog if p[0]=='lab'})
out=["// 0.859l : R_PCUBE (presenter_cube(f), écrit par forge/x64/pcube_gen.py) : l'image rangée dans le cube f de l'étage 2",
     "// (0xRRGGBB, ecran(l, h) l'a dimensionnée) posée à l'étage 1 (comme rgb) ; rdx:rax l'empreinte (FNV-1a de 64 bits des",
     "// points), 2^128 - 1 sans écran (comme Lugus) ; tous les registres gardés sauf rax et rdx. Sans fenêtre, rien n'est montré",
     "fonction x_routine_pcube(c: Ctx) {"]
for l in labs: out.append(f"    soit p_{l} = x_lab(c);")
for p in prog:
    k=p[0]
    if k=='ici': out.append(f"    x_ici(c, {p[1]});")
    elif k=='asm': out.append(f'    x_hex(c, "{gen.hexa(p[1])}");')
    elif k=='call': out.append(f"    x_call(c, {p[1]});")
    elif k=='jcc': out.append(f"    x_jcc(c, {p[1]}, p_{p[2]});")
    elif k=='jmp': out.append(f"    x_jmp(c, p_{p[1]});")
    elif k=='lab': out.append(f"    x_ici(c, p_{p[1]});")
out.append("}")
open('/tmp/pcube.vtx','w').write('\n'.join(out)+'\n')
