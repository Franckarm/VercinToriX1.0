# 0.859i : les morceaux du déballage écrits en ligne dans le code (sans appel) : la grille de Q64, la somme exacte, le
# produit exact (FMA ou Dekker), le remballage, la question au processeur (FMA ?). recopier.py en fait x_en_ligne
# dans vtxc128.vtx. Les entrées : xmm0, xmm1 ; les registres changés : rax, rcx, rdx, r10, r11, xmm0 à xmm5.
        .intel_syntax noprefix
        .text
# la grille quaternaire de Q64, en ligne : hi xmm0, lo xmm1 -> xmm0 (NaN hors de la zone sûre) ; rax rcx rdx r10 r11
        .globl g_debut, g_fin
g_debut:
        movq rax, xmm0
        movq rdx, xmm1
        mov rcx, rax
        shr rcx, 52
        and ecx, 0x7FF
        lea r10d, [rcx - 123]
        cmp r10d, 1800
        ja 8f
        and ecx, 1
        inc ecx                         # s = 1 + (e & 1)
        xor r10d, r10d
        bt rax, rcx
        setc r10b                       # impair
        mov r11, rdx
        add r11, r11                    # lo nul ?
        xor rdx, rax
        not rdx
        shr rdx, 63                     # lo du côté de |hi|
        test r11, r11
        cmovnz r10, rdx                 # T
        mov r11, rax
        neg ecx
        add ecx, 64
        shl r11, cl                     # le reste en haut
        add r11, r10
        movabs rdx, 0x8000000000000000
        cmp rdx, r11
        sbb r11, r11                    # -monte
        neg ecx
        add ecx, 64
        mov rdx, -1
        shl rdx, cl                     # -(1 << s)
        and rax, rdx
        neg rdx                         # 1 << s
        and rdx, r11
        add rax, rdx
        movq xmm0, rax
        jmp 9f
8:      add rax, rax
        jz 9f                           # un zéro : lui-même
        movabs rax, 0x7FF8000000000000
        movq xmm0, rax
9:
g_fin:

# la somme exacte (Knuth) : xmm0 + xmm1 -> hi xmm0, lo xmm1
        .globl a_debut, a_fin
a_debut:
        movapd xmm2, xmm0
        addsd xmm0, xmm1
        movapd xmm3, xmm0
        subsd xmm3, xmm2
        movapd xmm4, xmm0
        subsd xmm4, xmm3
        subsd xmm2, xmm4
        subsd xmm1, xmm3
        addsd xmm1, xmm2
a_fin:

# le signe de xmm1 changé
        .globl n_debut, n_fin
n_debut:
        movq rax, xmm1
        btc rax, 63
        movq xmm1, rax
n_fin:

# le produit exact par FMA : xmm0 * xmm1 -> hi xmm0, lo xmm1
        .globl f_debut, f_fin
f_debut:
        movapd xmm2, xmm0
        mulsd xmm0, xmm1                # hi
        movapd xmm3, xmm0
        vfmsub231sd xmm3, xmm2, xmm1    # xmm3 = a b - hi
        movapd xmm1, xmm3
f_fin:

# le produit exact (Dekker) : xmm0 * xmm1 -> hi xmm0, lo xmm1 (xmm2 à xmm5)
        .globl d_debut, d_fin
d_debut:
        movapd xmm5, xmm0
        mulsd xmm5, xmm1
        movabs rax, 0x41A0000002000000
        movq xmm4, rax
        movapd xmm2, xmm0
        mulsd xmm2, xmm4
        movapd xmm3, xmm2
        subsd xmm3, xmm0
        subsd xmm2, xmm3
        subsd xmm0, xmm2
        movapd xmm3, xmm1
        mulsd xmm3, xmm4
        movapd xmm4, xmm3
        subsd xmm4, xmm1
        subsd xmm3, xmm4
        subsd xmm1, xmm3
        movapd xmm4, xmm2
        mulsd xmm4, xmm3
        subsd xmm4, xmm5
        mulsd xmm2, xmm1
        addsd xmm4, xmm2
        mulsd xmm3, xmm0
        addsd xmm4, xmm3
        mulsd xmm0, xmm1
        addsd xmm4, xmm0
        movapd xmm1, xmm4
        movapd xmm0, xmm5
d_fin:

# remballer xmm0 (un double de la grille de Q64) -> rax ; rcx rdx r10
        .globl p_debut, p_fin
p_debut:
        movq rax, xmm0
        mov r10, rax
        shr r10, 63
        xor r10d, 1
        inc r10d                        # l'état : 2 positif, 1 négatif
        shl r10, 62
        mov rcx, rax
        add rcx, rcx
        jz 1f
        shr rcx, 53
        sub rcx, 1023                   # e2
        mov rdx, rcx
        sar rdx, 1
        add rdx, 537 - 25               # ef
        shl rdx, 52
        or r10, rdx
        and ecx, 1
        neg ecx
        add ecx, 2                      # s
        movabs rdx, 0xFFFFFFFFFFFFF
        and rax, rdx
        bts rax, 52
        shr rax, cl
        or rax, r10
        jmp 2f
1:      mov rax, r10
2:
p_fin:

# l'élément FMA du processeur (cpuid 1 : ecx bits 12 FMA, 27 OSXSAVE, 28 AVX ; xgetbv : XMM et YMM gardés) : al = 1
        .globl c_debut, c_fin
c_debut:
        push rbx
        mov eax, 1
        cpuid
        mov eax, ecx
        and eax, (1 << 12) | (1 << 27) | (1 << 28)
        cmp eax, (1 << 12) | (1 << 27) | (1 << 28)
        jne 1f
        xor ecx, ecx
        xgetbv
        and eax, 6
        cmp eax, 6
        jne 1f
        mov eax, 1
        jmp 2f
1:      xor eax, eax
2:      pop rbx
c_fin:
