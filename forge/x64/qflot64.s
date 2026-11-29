# 0.859g : le flottant quaternaire de 64 bits (Q64 : 2 bits d'état, 10 bits d'exposant de base 4, 52 bits de mantisse,
# biais 537) en code machine : le calcul logiciel de qflot128.rs (add_logiciel, mul_logiciel, div_logiciel, racine,
# cmp_logiciel, de_entier, vers_entier), en entiers seulement, au bit près. Les octets sont recopiés dans vtxc128.vtx
# (x_flot_routines) par forge/x64/recopier.py ; vtxc128 les écrit lui-même dans l'exécutable (rien de ceci ne tourne
# à côté). Convention : a dans rax, b dans rcx, le résultat dans rax ; rcx et rdx changés, les autres registres gardés.
        .intel_syntax noprefix
        .text
        .globl f_add, f_sub, f_mul, f_div, f_cmp, f_neg, f_itof, f_stof, f_ftoi, f_round, f_racine

        .macro GARDER
        push rbx
        push rsi
        push rdi
        push r8
        push r9
        push r10
        push r11
        .endm

# ---- arrondir : m dans rdx:rax (non nul), ex dans rcx (l'exposant binaire du bit 0), collant dans r8 (0 ou 1) ;
# rend dans rax « exposant << 52 | mantisse » (sans l'état) ; change rcx, rdx, r8 à r11 (rbx, rsi, rdi gardés)
arr:
        test rdx, rdx
        jz 1f
        bsr r9, rdx
        add r9, 65
        jmp 2f
1:      bsr r9, rax
        inc r9
2:      sub r9, 52                      # k = bits(m) - 52
        lea r10, [rcx + r9]
        test r10, 1
        jz 3f
        inc r9
3:      lea r10, [rcx + r9]
        cmp r10, -1072                  # qmin = 2 (1 - 537)
        jge 4f
        mov r9, -1072
        sub r9, rcx
4:      add rcx, r9                     # ex += k
        test r9, r9
        jg 5f
        neg r9                          # k <= 0 : q = m << -k
        push rcx
        mov rcx, r9
        shl rax, cl
        pop rcx
        jmp 20f
5:      cmp r9, 128
        jg 30f                          # tout sous la moitié : 0
        je 8f
        mov r10, rax                    # m dans r11:r10
        mov r11, rdx
        push rcx
        mov rcx, r9
        cmp rcx, 64
        jae 6f
        mov rax, r10                    # q = m >> k
        shrd rax, r11, cl
        jmp 7f
6:      mov rax, r11
        sub ecx, 64
        shr rax, cl
7:      mov rcx, 128                    # r = m << (128 - k) : le reste en haut
        sub rcx, r9
        cmp rcx, 64
        jae 9f
        shld r11, r10, cl
        shl r10, cl
        jmp 10f
9:      sub ecx, 64
        mov r11, r10
        shl r11, cl
        xor r10d, r10d
10:     pop rcx
        jmp 11f
8:      mov r10, rax                    # k = 128 : q = 0, le reste m
        mov r11, rdx
        xor eax, eax
11:     bt r11, 63                      # la moitié au moins ?
        jnc 20f
        mov rdx, r11
        shl rdx, 1
        or rdx, r10
        or rdx, r8
        mov r9, rax
        and r9, 1
        or rdx, r9
        jz 20f
        inc rax
        bt rax, 52
        jnc 20f
        shr rax, 2
        add rcx, 2
20:     mov rdx, rax
        shr rdx, 50
        jz 21f                          # sous-normal : la mantisse seule
        sar rcx, 1
        add rcx, 537
        cmp rcx, 1023
        jge 22f
        shl rcx, 52
        or rax, rcx
21:     ret
22:     movabs rax, 0x3FF0000000000000  # l'infini
        ret
30:     xor eax, eax
        ret

# ---- les sorties communes
sortie: pop r11
        pop r10
        pop r9
        pop r8
        pop rdi
        pop rsi
        pop rbx
        ret
r_var:  movabs rax, 0xC000000000000000
        jmp sortie
r_inc:  xor eax, eax
        jmp sortie
# m dans rax (64 bits), ex dans rcx, l'état du résultat dans rbx (1 ou 2)
arr_s:  xor edx, edx
arr_m:  xor r8d, r8d
arr_c:  call arr
        shl rbx, 62
        or rax, rbx
        jmp sortie
# l'état rsi seul (un zéro signé) ; l'infini d'état rsi
r_zero: mov rax, rsi
        shl rax, 62
        jmp sortie
r_inf:  mov rax, rsi
        shl rax, 62
        movabs rdx, 0x3FF0000000000000
        or rax, rdx
        jmp sortie

# états dans rdx (a) et rbx (b), a et b dans r8 et r9, exposants dans r10 et r11 ; inconnu, variable : sortis
        .macro ETATS
        mov r8, rax
        mov r9, rcx
        mov rdx, rax
        shr rdx, 62
        mov rbx, rcx
        shr rbx, 62
        cmp rdx, 3
        je r_var
        cmp rbx, 3
        je r_var
        test rdx, rdx
        jz r_inc
        test rbx, rbx
        jz r_inc
        mov r10, r8
        shr r10, 52
        and r10, 1023
        mov r11, r9
        shr r11, 52
        and r11, 1023
        .endm

# r10, r11 : les exposants devenus 2 (max(ef, 1) - 537) ; r8, r9 : les mantisses
        .macro MANTISSES
        movabs rax, 0xFFFFFFFFFFFFF
        and r8, rax
        and r9, rax
        cmp r10, 1
        adc r10, 0
        sub r10, 537
        add r10, r10
        cmp r11, 1
        adc r11, 0
        sub r11, 537
        add r11, r11
        .endm

f_sub:  mov rdx, rcx
        shr rdx, 62
        dec rdx
        cmp rdx, 1
        ja f_add
        btc rcx, 63
        btc rcx, 62
f_add:  GARDER
        ETATS
        cmp r10, 1023
        jne 1f
        cmp r11, 1023
        jne 2f
        cmp rdx, rbx
        je 2f
        jmp r_var
2:      mov rax, r8                     # a infini
        jmp sortie
1:      cmp r11, 1023
        jne 3f
        mov rax, r9
        jmp sortie
3:      mov rsi, rdx
        mov rdi, rbx
        MANTISSES
        mov rax, r8
        or rax, r9
        jnz 4f
        mov eax, 2                      # deux zéros : négatif si les deux le sont
        cmp rsi, 1
        jne 5f
        cmp rdi, 1
        jne 5f
        mov eax, 1
5:      shl rax, 62
        jmp sortie
4:      test r8, r8
        jnz 6f
        mov rbx, rdi
        mov rax, r9
        mov rcx, r11
        jmp arr_s
6:      test r9, r9
        jnz 7f
        mov rbx, rsi
        mov rax, r8
        mov rcx, r10
        jmp arr_s
7:      cmp r10, r11
        jge 8f
        xchg r8, r9
        xchg r10, r11
        xchg rsi, rdi
8:      mov rcx, r10                    # d = xa - xb
        sub rcx, r11
        bsr rax, r8
        inc rax
        lea rdx, [rax + rcx]
        cmp rdx, 126
        jg 20f
        mov rax, r8                     # la somme exacte : a << d, b
        xor edx, edx
        cmp rcx, 64
        jae 9f
        shld rdx, rax, cl
        shl rax, cl
        jmp 10f
9:      mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
10:     cmp rsi, rdi
        jne 11f
        add rax, r9
        adc rdx, 0
        mov rbx, rsi
        jmp 13f
11:     test rdx, rdx
        jnz 12f
        cmp rax, r9
        jae 12f
        mov rdx, r9
        sub rdx, rax
        mov rax, rdx
        xor edx, edx
        mov rbx, rdi
        jmp 14f
12:     sub rax, r9
        sbb rdx, 0
        mov rbx, rsi
14:     mov rcx, rax
        or rcx, rdx
        jnz 13f
        movabs rax, 0x8000000000000000  # une annulation exacte : zéro positif
        jmp sortie
13:     mov rcx, r11
        jmp arr_m
20:     mov rdx, 126                    # b loin sous a : g bits de garde, b collé
        sub rdx, rax
        mov r11, r10
        sub r11, rdx
        sub rcx, rdx                    # sh = d - g
        push rcx
        lea rcx, [rdx - 64]
        mov rdx, r8
        shl rdx, cl
        pop rcx
        cmp rcx, 64
        jae 21f
        mov rax, r9
        shr rax, cl
        mov r10, r9
        neg ecx
        add ecx, 64
        shl r10, cl
        test r10, r10
        jz 22f
        or rax, 1
        jmp 22f
21:     mov eax, 1
22:     cmp rsi, rdi
        je 23f
        neg rax
        dec rdx
23:     mov rbx, rsi
        mov rcx, r11
        jmp arr_m

# l'état du produit ou du quotient dans rsi (2 si les signes sont les mêmes, sinon 1)
        .macro SIGNE
        mov esi, 2
        cmp rdx, rbx
        je 99f
        mov esi, 1
99:
        .endm

f_mul:  GARDER
        ETATS
        SIGNE
        movabs rax, 0xFFFFFFFFFFFFF
        cmp r10, 1023
        je 1f
        cmp r11, 1023
        jne 3f
1:      test r8, rax                    # un infini : par zéro, variable
        jnz 2f
        cmp r10, 1023
        jne r_var
2:      test r9, rax
        jnz r_inf
        cmp r11, 1023
        jne r_var
        jmp r_inf
3:      MANTISSES
        mov rax, r8
        mul r9
        mov rcx, rax
        or rcx, rdx
        jz r_zero
        mov rcx, r10
        add rcx, r11
        mov rbx, rsi
        jmp arr_m

f_div:  GARDER
        ETATS
        SIGNE
        cmp r10, 1023
        jne 1f
        cmp r11, 1023
        je r_var
        jmp r_inf
1:      cmp r11, 1023
        je r_zero
        movabs rax, 0xFFFFFFFFFFFFF
        test r9, rax
        jnz 2f
        test r8, rax                    # par zéro
        jz r_var
        jmp r_inf
2:      test r8, rax
        jz r_zero
        MANTISSES
        bsr rcx, r9                     # k = 62 + bits(b) - bits(a)
        bsr rax, r8
        sub rcx, rax
        add rcx, 62
        sub r10, r11
        sub r10, rcx                    # l'exposant du quotient
        mov rax, r8
        xor edx, edx
        cmp rcx, 64
        jae 3f
        shld rdx, rax, cl
        shl rax, cl
        jmp 4f
3:      mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
4:      div r9
        xor r8d, r8d
        test rdx, rdx
        setnz r8b
        xor edx, edx
        mov rcx, r10
        mov rbx, rsi
        jmp arr_c

# 0 égaux, 1 a < b, 2 a > b, 3 sans ordre (inconnu, variable)
f_cmp:  GARDER
        mov r8, rax
        mov r9, rcx
        mov rdx, rax
        shr rdx, 62
        mov rbx, rcx
        shr rbx, 62
        lea rax, [rdx - 1]
        cmp rax, 1
        ja 9f
        lea rax, [rbx - 1]
        cmp rax, 1
        ja 9f
        mov rax, r8
        call cle
        mov rsi, rax
        mov rax, r9
        call cle
        xor edx, edx
        cmp rsi, rax
        je 1f
        mov edx, 1
        jl 1f
        mov edx, 2
1:      mov rax, rdx
        jmp sortie
9:      mov eax, 3
        jmp sortie
# la clé d'ordre d'un nombre (rax) : l'infini au-dessus de tout, les zéros égaux ; négative pour un négatif
cle:    mov rcx, rax
        shr rcx, 52
        and rcx, 1023
        cmp rcx, 1023
        jne 1f
        movabs rdx, 0x3FF0000000000000
        jmp 3f
1:      movabs rdx, 0xFFFFFFFFFFFFF
        test rax, rdx
        jnz 2f
        xor eax, eax
        ret
2:      movabs rdx, 0x3FFFFFFFFFFFFFFF
        and rdx, rax
3:      bt rax, 63                      # l'état 2 (positif) a le bit 63
        jc 4f
        neg rdx
4:      mov rax, rdx
        ret

f_neg:  mov rdx, rax
        shr rdx, 62
        dec rdx
        cmp rdx, 1
        ja 1f
        btc rax, 63
        btc rax, 62
1:      ret

# un entier (sans signe : f_itof ; signé : f_stof) vers le flottant
f_stof: GARDER
        mov ebx, 2
        test rax, rax
        jns 1f
        neg rax
        mov ebx, 1
        jmp 1f
f_itof: GARDER
        mov ebx, 2
1:      test rax, rax
        jnz 2f
        movabs rax, 0x8000000000000000
        jmp sortie
2:      xor ecx, ecx
        jmp arr_s

# vers un entier signé de 64 bits : tronqué (f_ftoi) ou arrondi au plus proche pair (f_round), saturé ; inconnu,
# variable : 0
f_ftoi: GARDER
        xor esi, esi
        jmp 1f
f_round: GARDER
        mov esi, 1
1:      mov rbx, rax
        shr rbx, 62
        lea rdx, [rbx - 1]
        cmp rdx, 1
        ja 9f
        movabs rdi, 0x7FFFFFFFFFFFFFFF
        cmp rbx, 1
        jne 2f
        movabs rdi, 0x8000000000000000
2:      mov r10, rax
        shr r10, 52
        and r10, 1023
        cmp r10, 1023
        je 8f
        movabs r8, 0xFFFFFFFFFFFFF
        and r8, rax
        jz 9f
        cmp r10, 1
        adc r10, 0
        sub r10, 537
        add r10, r10
        test r10, r10
        js 3f
        bsr rax, r8
        inc rax
        add rax, r10
        cmp rax, 64
        jg 8f
        mov rax, r8
        mov rcx, r10
        shl rax, cl
        jmp 6f
3:      neg r10
        cmp r10, 64
        jae 9f
        mov rcx, r10
        mov rax, r8
        shr rax, cl
        test esi, esi
        jz 6f
        mov edx, 1
        shl rdx, cl
        dec rdx
        and rdx, r8
        mov r9d, 1
        dec ecx
        shl r9, cl
        cmp rdx, r9
        ja 5f
        jb 6f
        test al, 1
        jz 6f
5:      inc rax
6:      bt rax, 63
        jc 8f
        cmp rbx, 1
        jne sortie
        neg rax
        jmp sortie
8:      mov rax, rdi
        jmp sortie
9:      xor eax, eax
        jmp sortie

# la racine carrée, arrondie (comme Q.racine) : la racine entière d'une mantisse décalée (Newton), le reste collé
f_racine: GARDER
        mov rbx, rax
        shr rbx, 62
        lea rdx, [rbx - 1]
        cmp rdx, 1
        ja sortie                       # inconnu, variable : lui-même
        mov r10, rax
        shr r10, 52
        and r10, 1023
        movabs r8, 0xFFFFFFFFFFFFF
        and r8, rax
        jnz 1f
        cmp r10, 1023
        jne sortie                      # un zéro : lui-même
1:      cmp rbx, 1
        je r_var                        # un négatif
        cmp r10, 1023
        je sortie                       # l'infini
        cmp r10, 1
        adc r10, 0
        sub r10, 537
        add r10, r10
        bsr rcx, r8                     # 2j = 126 - bits(m), pair (vers le bas)
        inc rcx
        mov rdi, 126
        sub rdi, rcx
        and rdi, -2
        lea rcx, [rdi - 64]
        mov r9, r8                      # n = m << 2j : le haut r9, le bas 0
        shl r9, cl
        movabs rsi, 0x8000000000000000  # x = 2^63, au-dessus de la racine
2:      mov rdx, r9
        xor eax, eax
        div rsi
        add rax, rsi
        rcr rax, 1
        cmp rax, rsi
        jae 3f
        mov rsi, rax
        jmp 2b
3:      mov rax, rsi
        mul rsi
        xor r8d, r8d
        test rax, rax
        setnz r8b
        cmp rdx, r9
        setne al
        or r8b, al
        mov rax, rsi
        xor edx, edx
        mov rcx, r10
        sub rcx, rdi
        sar rcx, 1
        mov ebx, 2
        jmp arr_c

# ---- le texte (pas un flottant, mais du calcul pur) : un caractère (ecx) en UTF-8 : ses octets dans eax (le premier
# en bas), leur nombre dans edx (0 : pas un caractère, comme char::from_u32 de Rust) ; rcx changé
        .globl f_utf8
f_utf8: and ecx, 0x1FFFFF
        xor edx, edx
        cmp ecx, 0x10FFFF
        ja 9f
        mov eax, ecx
        and eax, 0xFFFFF800
        cmp eax, 0xD800
        je 9f
        cmp ecx, 0x80
        jae 1f
        mov eax, ecx
        mov edx, 1
        ret
1:      cmp ecx, 0x800
        jae 2f
        mov eax, ecx                    # 110xxxxx 10xxxxxx
        and eax, 0x3F
        or eax, 0x80
        shl eax, 8
        shr ecx, 6
        or ecx, 0xC0
        or eax, ecx
        mov edx, 2
        ret
2:      push rbx
        cmp ecx, 0x10000
        jae 3f
        mov eax, ecx                    # 1110xxxx 10xxxxxx 10xxxxxx
        and eax, 0x3F
        or eax, 0x80
        shl eax, 8
        mov ebx, ecx
        shr ebx, 6
        and ebx, 0x3F
        or ebx, 0x80
        or eax, ebx
        shl eax, 8
        shr ecx, 12
        or ecx, 0xE0
        or eax, ecx
        mov edx, 3
        pop rbx
        ret
3:      mov eax, ecx                    # 11110xxx et trois 10xxxxxx
        and eax, 0x3F
        or eax, 0x80
        shl eax, 8
        mov ebx, ecx
        shr ebx, 6
        and ebx, 0x3F
        or ebx, 0x80
        or eax, ebx
        shl eax, 8
        mov ebx, ecx
        shr ebx, 12
        and ebx, 0x3F
        or ebx, 0x80
        or eax, ebx
        shl eax, 8
        shr ecx, 18
        or ecx, 0xF0
        or eax, ecx
        mov edx, 4
        pop rbx
        ret
9:      xor eax, eax
        ret
