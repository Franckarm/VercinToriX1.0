# 0.859g/h : les flottants quaternaires de Lugus en code machine : Q32 (flottant_32), Q64 (flottant avec dunon),
# Q128 (flottant sans dunon, flottant_petuar). Le calcul logiciel de qflot128.rs (add_logiciel, mul_logiciel,
# div_logiciel, racine, cmp_logiciel, de_entier, vers_entier, vers), en entiers seulement, au bit près. Les octets sont
# recopiés dans vtxc128.vtx (x_flot_routines) par forge/x64/recopier.py ; vtxc128 les écrit lui-même dans l'exécutable.
# Q32 et Q64 : a dans rax, b dans rcx, le résultat dans rax ; un entier de 128 bits dans rdx:rax (itof, stof,
# ftoi128) ; rcx et rdx changés, les autres registres gardés.
# Q128 : a dans rdx:rax, b dans rsi:rcx, le résultat dans rdx:rax ; rcx et rsi changés, les autres gardés.
        .intel_syntax noprefix
        .text

        .macro GARDER
        push rbx
        push rsi
        push rdi
        push r8
        push r9
        push r10
        push r11
        .endm

# =====================================================================================================================
# Q32 et Q64 : un format d'un mot de 64 bits au plus : nom, p (bits de mantisse), ebits, biais, t (taille)
        .macro PETIT n, P, EB, B, T
        .globl \n\()_add, \n\()_sub, \n\()_mul, \n\()_div, \n\()_cmp, \n\()_neg, \n\()_itof, \n\()_stof64
        .globl \n\()_stof128, \n\()_ftoi64, \n\()_round64, \n\()_ftoi128, \n\()_round128, \n\()_racine, \n\()_depuis
        .set \n\()_EMAX, (1 << \EB) - 1

# arrondir : m dans rdx:rax (non nul), ex dans rcx, collant dans r8 ; rend « exposant << p | mantisse » dans rax ;
# change rcx, rdx, r8 à r11 (rbx, rsi, rdi gardés)
\n\()_arr:
        test rdx, rdx
        jz 1f
        bsr r9, rdx
        add r9, 65
        jmp 2f
1:      bsr r9, rax
        inc r9
2:      sub r9, \P
        lea r10, [rcx + r9]
        test r10, 1
        jz 3f
        inc r9
3:      lea r10, [rcx + r9]
        cmp r10, 2 * (1 - \B)
        jge 4f
        mov r9, 2 * (1 - \B)
        sub r9, rcx
4:      add rcx, r9
        test r9, r9
        jg 5f
        neg r9
        push rcx
        mov rcx, r9
        shl rax, cl
        pop rcx
        jmp 20f
5:      cmp r9, 128
        jg 30f
        je 8f
        mov r10, rax
        mov r11, rdx
        push rcx
        mov rcx, r9
        cmp rcx, 64
        jae 6f
        mov rax, r10
        shrd rax, r11, cl
        jmp 7f
6:      mov rax, r11
        sub ecx, 64
        shr rax, cl
7:      mov rcx, 128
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
8:      mov r10, rax
        mov r11, rdx
        xor eax, eax
11:     bt r11, 63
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
        bt rax, \P
        jnc 20f
        shr rax, 2
        add rcx, 2
20:     mov rdx, rax
        shr rdx, \P - 2
        jz 21f
        sar rcx, 1
        add rcx, \B
        cmp rcx, \n\()_EMAX
        jge 22f
        shl rcx, \P
        or rax, rcx
21:     ret
22:     movabs rax, \n\()_EMAX << \P
        ret
30:     xor eax, eax
        ret

\n\()_sortie:
        pop r11
        pop r10
        pop r9
        pop r8
        pop rdi
        pop rsi
        pop rbx
        ret
\n\()_var:
        movabs rax, 3 << (\T - 2)
        jmp \n\()_sortie
\n\()_inc:
        xor eax, eax
        jmp \n\()_sortie
\n\()_arr_s:
        xor edx, edx
\n\()_arr_m:
        xor r8d, r8d
\n\()_arr_c:
        call \n\()_arr
        shl rbx, \T - 2
        or rax, rbx
        jmp \n\()_sortie
\n\()_zero:
        mov rax, rsi
        shl rax, \T - 2
        jmp \n\()_sortie
\n\()_inf:
        mov rax, rsi
        shl rax, \T - 2
        movabs rdx, \n\()_EMAX << \P
        or rax, rdx
        jmp \n\()_sortie

# depuis : un nombre d'état rbx (1 ou 2), de mantisse rdx:rax (zéro permis), d'exposant rcx : dans ce format
# (une conversion d'un autre format y saute ; GARDER déjà fait)
\n\()_depuis:
        mov rsi, rax
        or rsi, rdx
        jnz \n\()_arr_m
        mov rax, rbx
        shl rax, \T - 2
        jmp \n\()_sortie

        .macro ETATS_\n
        .if \T == 32
        mov eax, eax
        mov ecx, ecx
        .endif
        mov r8, rax
        mov r9, rcx
        mov rdx, rax
        shr rdx, \T - 2
        mov rbx, rcx
        shr rbx, \T - 2
        cmp rdx, 3
        je \n\()_var
        cmp rbx, 3
        je \n\()_var
        test rdx, rdx
        jz \n\()_inc
        test rbx, rbx
        jz \n\()_inc
        mov r10, r8
        shr r10, \P
        and r10, \n\()_EMAX
        mov r11, r9
        shr r11, \P
        and r11, \n\()_EMAX
        .endm

        .macro MANTISSES_\n
        movabs rax, (1 << \P) - 1
        and r8, rax
        and r9, rax
        cmp r10, 1
        adc r10, 0
        sub r10, \B
        add r10, r10
        cmp r11, 1
        adc r11, 0
        sub r11, \B
        add r11, r11
        .endm

\n\()_sub:
        mov rdx, rcx
        shr rdx, \T - 2
        and edx, 3
        dec rdx
        cmp rdx, 1
        ja \n\()_add
        btc rcx, \T - 1
        btc rcx, \T - 2
\n\()_add:
        GARDER
        ETATS_\n
        cmp r10, \n\()_EMAX
        jne 1f
        cmp r11, \n\()_EMAX
        jne 2f
        cmp rdx, rbx
        je 2f
        jmp \n\()_var
2:      mov rax, r8
        jmp \n\()_sortie
1:      cmp r11, \n\()_EMAX
        jne 3f
        mov rax, r9
        jmp \n\()_sortie
3:      mov rsi, rdx
        mov rdi, rbx
        MANTISSES_\n
        mov rax, r8
        or rax, r9
        jnz 4f
        mov eax, 2
        cmp rsi, 1
        jne 5f
        cmp rdi, 1
        jne 5f
        mov eax, 1
5:      shl rax, \T - 2
        jmp \n\()_sortie
4:      test r8, r8
        jnz 6f
        mov rbx, rdi
        mov rax, r9
        mov rcx, r11
        jmp \n\()_arr_s
6:      test r9, r9
        jnz 7f
        mov rbx, rsi
        mov rax, r8
        mov rcx, r10
        jmp \n\()_arr_s
7:      cmp r10, r11
        jge 8f
        xchg r8, r9
        xchg r10, r11
        xchg rsi, rdi
8:      mov rcx, r10
        sub rcx, r11
        bsr rax, r8
        inc rax
        lea rdx, [rax + rcx]
        cmp rdx, 126
        jg 20f
        mov rax, r8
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
        movabs rax, 2 << (\T - 2)
        jmp \n\()_sortie
13:     mov rcx, r11
        jmp \n\()_arr_m
20:     mov rdx, 126
        sub rdx, rax
        mov r11, r10
        sub r11, rdx
        sub rcx, rdx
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
        jmp \n\()_arr_m

        .macro SIGNE_\n
        mov esi, 2
        cmp rdx, rbx
        je 99f
        mov esi, 1
99:
        .endm

\n\()_mul:
        GARDER
        ETATS_\n
        SIGNE_\n
        movabs rax, (1 << \P) - 1
        cmp r10, \n\()_EMAX
        je 1f
        cmp r11, \n\()_EMAX
        jne 3f
1:      test r8, rax
        jnz 2f
        cmp r10, \n\()_EMAX
        jne \n\()_var
2:      test r9, rax
        jnz \n\()_inf
        cmp r11, \n\()_EMAX
        jne \n\()_var
        jmp \n\()_inf
3:      MANTISSES_\n
        mov rax, r8
        mul r9
        mov rcx, rax
        or rcx, rdx
        jz \n\()_zero
        mov rcx, r10
        add rcx, r11
        mov rbx, rsi
        jmp \n\()_arr_m

\n\()_div:
        GARDER
        ETATS_\n
        SIGNE_\n
        cmp r10, \n\()_EMAX
        jne 1f
        cmp r11, \n\()_EMAX
        je \n\()_var
        jmp \n\()_inf
1:      cmp r11, \n\()_EMAX
        je \n\()_zero
        movabs rax, (1 << \P) - 1
        test r9, rax
        jnz 2f
        test r8, rax
        jz \n\()_var
        jmp \n\()_inf
2:      test r8, rax
        jz \n\()_zero
        MANTISSES_\n
        bsr rcx, r9
        bsr rax, r8
        sub rcx, rax
        add rcx, 62
        sub r10, r11
        sub r10, rcx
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
        jmp \n\()_arr_c

\n\()_cmp:
        GARDER
        .if \T == 32
        mov eax, eax
        mov ecx, ecx
        .endif
        mov r8, rax
        mov r9, rcx
        mov rdx, rax
        shr rdx, \T - 2
        mov rbx, rcx
        shr rbx, \T - 2
        lea rax, [rdx - 1]
        cmp rax, 1
        ja 9f
        lea rax, [rbx - 1]
        cmp rax, 1
        ja 9f
        mov rax, r8
        call \n\()_cle
        mov rsi, rax
        mov rax, r9
        call \n\()_cle
        xor edx, edx
        cmp rsi, rax
        je 1f
        mov edx, 1
        jl 1f
        mov edx, 2
1:      mov rax, rdx
        jmp \n\()_sortie
9:      mov eax, 3
        jmp \n\()_sortie
\n\()_cle:
        mov rcx, rax
        shr rcx, \P
        and rcx, \n\()_EMAX
        cmp rcx, \n\()_EMAX
        jne 1f
        movabs rdx, \n\()_EMAX << \P
        jmp 3f
1:      movabs rdx, (1 << \P) - 1
        test rax, rdx
        jnz 2f
        xor eax, eax
        ret
2:      movabs rdx, (1 << (\T - 2)) - 1
        and rdx, rax
3:      bt rax, \T - 1
        jc 4f
        neg rdx
4:      mov rax, rdx
        ret

\n\()_neg:
        mov rdx, rax
        shr rdx, \T - 2
        and edx, 3
        dec rdx
        cmp rdx, 1
        ja 1f
        btc rax, \T - 1
        btc rax, \T - 2
1:      ret

# un entier de 128 bits (rdx:rax ; sans signe : itof ; signé : stof128 ; stof64 : rax signé de 64 bits)
\n\()_stof64:
        cqo
\n\()_stof128:
        GARDER
        mov ebx, 2
        test rdx, rdx
        jns 1f
        neg rax
        adc rdx, 0
        neg rdx
        mov ebx, 1
        jmp 1f
\n\()_itof:
        GARDER
        mov ebx, 2
1:      mov rcx, rax
        or rcx, rdx
        jnz 2f
        movabs rax, 2 << (\T - 2)
        jmp \n\()_sortie
2:      xor ecx, ecx
        jmp \n\()_arr_m

# vers un entier signé de l bits (64 : rax ; 128 : rdx:rax) : tronqué ou arrondi au plus proche pair, saturé
\n\()_ftoi64:
        GARDER
        xor esi, esi
        mov edi, 64
        jmp 1f
\n\()_round64:
        GARDER
        mov esi, 1
        mov edi, 64
        jmp 1f
\n\()_ftoi128:
        GARDER
        xor esi, esi
        mov edi, 128
        jmp 1f
\n\()_round128:
        GARDER
        mov esi, 1
        mov edi, 128
1:      .if \T == 32
        mov eax, eax
        .endif
        mov rbx, rax
        shr rbx, \T - 2
        lea rdx, [rbx - 1]
        cmp rdx, 1
        ja 9f
        mov r10, rax
        shr r10, \P
        and r10, \n\()_EMAX
        cmp r10, \n\()_EMAX
        je 8f
        movabs r8, (1 << \P) - 1
        and r8, rax
        jz 9f
        cmp r10, 1
        adc r10, 0
        sub r10, \B
        add r10, r10
        test r10, r10
        js 3f
        bsr rax, r8
        inc rax
        add rax, r10
        cmp rax, rdi
        jg 8f
        mov rax, r8                     # m << ex (ex <= 127) dans rdx:rax
        xor edx, edx
        mov rcx, r10
        cmp rcx, 64
        jae 2f
        shld rdx, rax, cl
        shl rax, cl
        jmp 6f
2:      mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
        jmp 6f
3:      neg r10
        xor edx, edx
        cmp r10, 64
        jae 9f
        mov rcx, r10
        mov rax, r8
        shr rax, cl
        test esi, esi
        jz 6f
        mov r11d, 1
        shl r11, cl
        dec r11
        and r11, r8
        mov r9d, 1
        dec ecx
        shl r9, cl
        cmp r11, r9
        ja 5f
        jb 6f
        test al, 1
        jz 6f
5:      add rax, 1
        adc rdx, 0
6:      cmp edi, 64                     # au-delà de la limite : saturé
        jne 7f
        test rdx, rdx
        jnz 8f
        bt rax, 63
        jc 8f
        cmp rbx, 1
        jne \n\()_sortie
        neg rax
        jmp \n\()_sortie
7:      bt rdx, 63
        jc 8f
        cmp rbx, 1
        jne \n\()_sortie
        neg rax
        adc rdx, 0
        neg rdx
        jmp \n\()_sortie
8:      cmp edi, 64
        jne 10f
        movabs rax, 0x7FFFFFFFFFFFFFFF
        cmp rbx, 1
        jne \n\()_sortie
        movabs rax, 0x8000000000000000
        jmp \n\()_sortie
10:     mov rax, -1
        movabs rdx, 0x7FFFFFFFFFFFFFFF
        cmp rbx, 1
        jne \n\()_sortie
        xor eax, eax
        movabs rdx, 0x8000000000000000
        jmp \n\()_sortie
9:      xor eax, eax
        xor edx, edx
        jmp \n\()_sortie

\n\()_racine:
        GARDER
        .if \T == 32
        mov eax, eax
        .endif
        mov rbx, rax
        shr rbx, \T - 2
        lea rdx, [rbx - 1]
        cmp rdx, 1
        ja \n\()_sortie
        mov r10, rax
        shr r10, \P
        and r10, \n\()_EMAX
        movabs r8, (1 << \P) - 1
        and r8, rax
        jnz 1f
        cmp r10, \n\()_EMAX
        jne \n\()_sortie
1:      cmp rbx, 1
        je \n\()_var
        cmp r10, \n\()_EMAX
        je \n\()_sortie
        cmp r10, 1
        adc r10, 0
        sub r10, \B
        add r10, r10
        bsr rcx, r8
        inc rcx
        mov rdi, 126
        sub rdi, rcx
        and rdi, -2
        lea rcx, [rdi - 64]
        mov r9, r8
        shl r9, cl
        movabs rsi, 0x8000000000000000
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
        jmp \n\()_arr_c
        .endm

        PETIT q32, 22, 8, 138, 32
        PETIT f, 52, 10, 537, 64

# =====================================================================================================================
# Q128 : p = 112, 14 bits d'exposant, biais 8247 ; a dans rdx:rax, b dans rsi:rcx
        .set XP, 112
        .set XB, 8247
        .set XEMAX, 16383
        .globl x_add, x_sub, x_mul, x_div, x_cmp, x_neg, x_itof, x_stof128, x_stof64, x_ftoi128, x_round128
        .globl x_racine, x_depuis

# arrondir : m dans rdx:rax (non nul), ex dans rcx, collant dans r8 ; rend « exposant << 112 | mantisse » dans
# rdx:rax ; change rcx, rsi, rdi, r8 à r11 (rbx gardé)
x_arr:  test rdx, rdx
        jz 1f
        bsr r9, rdx
        add r9, 65
        jmp 2f
1:      bsr r9, rax
        inc r9
2:      sub r9, XP
        lea r10, [rcx + r9]
        test r10, 1
        jz 3f
        inc r9
3:      lea r10, [rcx + r9]
        cmp r10, 2 * (1 - XB)
        jge 4f
        mov r9, 2 * (1 - XB)
        sub r9, rcx
4:      add rcx, r9
        mov rdi, rcx                    # ex
        test r9, r9
        jg 5f
        neg r9                          # q = m << -k (moins de 112)
        mov rcx, r9
        cmp rcx, 64
        jae 41f
        shld rdx, rax, cl
        shl rax, cl
        jmp 20f
41:     mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
        jmp 20f
5:      cmp r9, 128
        jg 30f
        je 8f
        mov r10, rax                    # m dans r11:r10
        mov r11, rdx
        mov rcx, r9                     # q = m >> k dans rdx:rax
        cmp rcx, 64
        jae 6f
        shrd rax, rdx, cl
        shr rdx, cl
        jmp 7f
6:      mov rax, rdx
        xor edx, edx
        sub ecx, 64
        shr rax, cl
7:      mov rcx, 128                    # le reste en haut : r11:r10 << (128 - k)
        sub rcx, r9
        cmp rcx, 64
        jae 9f
        shld r11, r10, cl
        shl r10, cl
        jmp 11f
9:      sub ecx, 64
        mov r11, r10
        shl r11, cl
        xor r10d, r10d
        jmp 11f
8:      mov r10, rax
        mov r11, rdx
        xor eax, eax
        xor edx, edx
11:     bt r11, 63
        jnc 20f
        mov rsi, r11
        shl rsi, 1
        or rsi, r10
        or rsi, r8
        mov r9, rax
        and r9, 1
        or rsi, r9
        jz 20f
        add rax, 1
        adc rdx, 0
        bt rdx, XP - 64
        jnc 20f
        shrd rax, rdx, 2
        shr rdx, 2
        add rdi, 2
20:     mov rsi, rdx                    # sous 2^110 : sous-normal
        shr rsi, XP - 2 - 64
        jz 21f
        sar rdi, 1
        add rdi, XB
        cmp rdi, XEMAX
        jge 22f
        shl rdi, XP - 64
        or rdx, rdi
21:     ret
22:     xor eax, eax
        movabs rdx, XEMAX << (XP - 64)
        ret
30:     xor eax, eax
        xor edx, edx
        ret

x_sortie:
        pop r11
        pop r10
        pop r9
        pop r8
        pop rdi
        pop rsi
        pop rbx
        ret
x_var:  xor eax, eax
        movabs rdx, 0xC000000000000000
        jmp x_sortie
x_inc:  xor eax, eax
        xor edx, edx
        jmp x_sortie
x_arr_m:
        xor r8d, r8d
x_arr_c:
        call x_arr
        shl rbx, 62
        or rdx, rbx
        jmp x_sortie
# l'état dans r15 (sauvé sur la pile) : voir x_zero_s
x_zero_b:
        xor eax, eax
        mov rdx, rbx
        shl rdx, 62
        jmp x_sortie
x_inf_b:
        xor eax, eax
        mov rdx, rbx
        shl rdx, 62
        movabs rcx, XEMAX << (XP - 64)
        or rdx, rcx
        jmp x_sortie

x_depuis:
        mov rsi, rax
        or rsi, rdx
        jnz x_arr_m
        xor eax, eax
        mov rdx, rbx
        shl rdx, 62
        jmp x_sortie

# a : r9:r8, b : r11:r10 ; les états dans rdi (a) et rbx (b) ; les exposants dans [rsp] (a) et [rsp + 8] (b)
        .macro ETATS_X
        mov r8, rax
        mov r9, rdx
        mov r10, rcx
        mov r11, rsi
        mov rdi, r9
        shr rdi, 62
        mov rbx, r11
        shr rbx, 62
        cmp rdi, 3
        je x_var
        cmp rbx, 3
        je x_var
        test rdi, rdi
        jz x_inc
        test rbx, rbx
        jz x_inc
        .endm

# rax <- l'exposant brut (14 bits) de rdx
        .macro EF reg_haut, dest
        mov \dest, \reg_haut
        shr \dest, XP - 64
        and \dest, XEMAX
        .endm

# la mantisse de r9:r8 et r11:r10 (le haut masqué)
        .macro MASQUER_X
        movabs rax, (1 << (XP - 64)) - 1
        and r9, rax
        and r11, rax
        .endm

# 2 (max(ef, 1) - biais)
        .macro EXPOSANT reg
        cmp \reg, 1
        adc \reg, 0
        sub \reg, XB
        add \reg, \reg
        .endm

# le nombre de bits de hi:lo dans dest
        .macro BITS hi, lo, dest
        test \hi, \hi
        jz 91f
        bsr \dest, \hi
        add \dest, 65
        jmp 92f
91:     bsr \dest, \lo
        inc \dest
92:
        .endm

x_sub:  push rdi                         # b = neg(b) (un nombre seulement)
        mov rdi, rsi
        shr rdi, 62
        dec rdi
        cmp rdi, 1
        pop rdi
        ja x_add
        btc rsi, 63
        btc rsi, 62
x_add:  GARDER
        ETATS_X
        sub rsp, 32
        EF r9, rcx
        EF r11, rdx
        cmp rcx, XEMAX
        jne 1f
        cmp rdx, XEMAX
        jne 2f
        cmp rdi, rbx
        je 2f
        add rsp, 32
        jmp x_var
2:      mov rax, r8
        mov rdx, r9
        add rsp, 32
        jmp x_sortie
1:      cmp rdx, XEMAX
        jne 3f
        mov rax, r10
        mov rdx, r11
        add rsp, 32
        jmp x_sortie
3:      EXPOSANT rcx
        EXPOSANT rdx
        mov [rsp], rcx                  # xa
        mov [rsp + 8], rdx              # xb
        MASQUER_X
        mov rax, r8
        or rax, r9
        or rax, r10
        or rax, r11
        jnz 4f
        mov edx, 2                      # deux zéros
        cmp rdi, 1
        jne 5f
        cmp rbx, 1
        jne 5f
        mov edx, 1
5:      shl rdx, 62
        xor eax, eax
        add rsp, 32
        jmp x_sortie
4:      mov rax, r8
        or rax, r9
        jnz 6f
        mov rax, r10                    # a nul : b
        mov rdx, r11
        mov rcx, [rsp + 8]
        add rsp, 32
        jmp x_arr_m
6:      mov rax, r10
        or rax, r11
        jnz 7f
        mov rax, r8
        mov rdx, r9
        mov rcx, [rsp]
        mov rbx, rdi
        add rsp, 32
        jmp x_arr_m
7:      mov rcx, [rsp]
        cmp rcx, [rsp + 8]
        jge 8f
        xchg r8, r10
        xchg r9, r11
        xchg rdi, rbx
        mov rdx, [rsp + 8]
        mov [rsp], rdx
        mov [rsp + 8], rcx
8:      mov rcx, [rsp]
        sub rcx, [rsp + 8]              # d
        BITS r9, r8, rax
        mov [rsp + 16], rax             # bits(a)
        add rax, rcx
        cmp rax, 126
        jg 20f
        mov rax, r8                     # a << d (d <= 125)
        mov rdx, r9
        cmp rcx, 64
        jae 9f
        shld rdx, rax, cl
        shl rax, cl
        jmp 10f
9:      mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
10:     cmp rdi, rbx
        jne 11f
        add rax, r10
        adc rdx, r11
        mov rbx, rdi
        jmp 13f
11:     cmp rdx, r11                    # a < b ?
        jne 111f
        cmp rax, r10
111:    jae 12f
        mov rcx, r10
        mov rsi, r11
        sub rcx, rax
        sbb rsi, rdx
        mov rax, rcx
        mov rdx, rsi
        jmp 14f                         # l'état de b (rbx)
12:     sub rax, r10
        sbb rdx, r11
        mov rbx, rdi
14:     mov rcx, rax
        or rcx, rdx
        jnz 13f
        xor eax, eax
        movabs rdx, 0x8000000000000000
        add rsp, 32
        jmp x_sortie
13:     mov rcx, [rsp + 8]
        add rsp, 32
        jmp x_arr_m
20:     mov rdx, 126                    # b loin : g bits de garde
        sub rdx, [rsp + 16]             # g (au moins 14)
        mov rax, [rsp]
        sub rax, rdx
        mov [rsp + 24], rax             # l'exposant : xa - g
        sub rcx, rdx                    # sh = d - g
        mov rsi, rcx
        mov rcx, rdx                    # a << g dans rdx:rax
        mov rax, r8
        mov rdx, r9
        cmp rcx, 64
        jae 21f
        shld rdx, rax, cl
        shl rax, cl
        jmp 22f
21:     mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
22:     mov rcx, rsi                    # b_ = b >> sh, collé (ou 1)
        cmp rcx, 128
        jae 25f
        push rax
        push rdx
        mov rax, r10
        mov rdx, r11
        cmp rcx, 64
        jae 23f
        shrd rax, rdx, cl               # le reste : b << (128 - sh) non nul ?
        shr rdx, cl
        mov rsi, r10
        mov r8, r11
        neg ecx
        add ecx, 128
        cmp ecx, 64
        jae 231f
        shld r8, rsi, cl
        shl rsi, cl
        jmp 24f
231:    sub ecx, 64
        mov r8, rsi
        shl r8, cl
        xor esi, esi
        jmp 24f
23:     mov rax, rdx
        xor edx, edx
        sub ecx, 64
        shr rax, cl                     # sh dans 64..127 : les bits perdus : r10 et le bas de r11
        mov rsi, r10
        mov r8, r11
        neg ecx
        add ecx, 64
        and ecx, 63
        jz 232f
        shl r8, cl
        jmp 24f
232:    xor r8d, r8d
24:     or rsi, r8
        jz 241f
        or rax, 1
241:    mov r10, rax
        mov r11, rdx
        pop rdx
        pop rax
        jmp 26f
25:     mov r10d, 1
        xor r11d, r11d
26:     cmp rdi, rbx
        je 27f
        sub rax, r10
        sbb rdx, r11
        jmp 28f
27:     add rax, r10
        adc rdx, r11
28:     mov rbx, rdi
        mov rcx, [rsp + 24]
        add rsp, 32
        jmp x_arr_m

        .macro SIGNE_X
        mov esi, 2
        cmp rdi, rbx
        je 99f
        mov esi, 1
99:     mov rbx, rsi
        .endm

# a infini ou b infini, ou zéros : rbx l'état du résultat ; rcx, rdx les exposants bruts de a et b
x_mul:  GARDER
        ETATS_X
        sub rsp, 32
        SIGNE_X
        EF r9, rcx
        EF r11, rdx
        cmp rcx, XEMAX
        je 1f
        cmp rdx, XEMAX
        jne 3f
1:      mov [rsp], rcx
        mov [rsp + 8], rdx
        MASQUER_X
        mov rcx, [rsp]
        mov rdx, [rsp + 8]
        add rsp, 32
        cmp rcx, XEMAX                  # a fini et nul : variable
        je 2f
        mov rax, r8
        or rax, r9
        jz x_var
2:      cmp rdx, XEMAX
        je x_inf_b
        mov rax, r10
        or rax, r11
        jz x_var
        jmp x_inf_b
3:      EXPOSANT rcx
        EXPOSANT rdx
        add rcx, rdx
        mov [rsp], rcx                  # xa + xb
        MASQUER_X
        # le produit de 224 bits : r9:r8 × r11:r10 dans [rsp+8..] : p0 rcx, p1 rsi, p2 rdi, p3 (pile)
        mov rax, r8
        mul r10
        mov rcx, rax
        mov rsi, rdx
        xor edi, edi
        mov rax, r8
        mul r11
        add rsi, rax
        adc rdi, rdx
        mov rax, r9
        mul r10
        add rsi, rax
        adc rdi, rdx
        mov r8d, 0
        adc r8, 0
        mov rax, r9
        mul r11
        add rdi, rax
        adc r8, rdx                     # p3 dans r8
        mov rax, rcx
        or rax, rsi
        or rax, rdi
        or rax, r8
        jnz 4f
        add rsp, 32
        jmp x_zero_b
4:      test r8, r8                     # le nombre de bits n
        jz 41f
        bsr r9, r8
        add r9, 193
        jmp 43f
41:     test rdi, rdi
        jz 42f
        bsr r9, rdi
        add r9, 129
        jmp 43f
42:     mov rax, rcx
        mov rdx, rsi
        mov rcx, [rsp]
        add rsp, 32
        jmp x_arr_m                     # au plus 128 bits : tel quel (n <= 126 sûrement ? sinon le même arrondi)
43:     sub r9, 126                     # sh = n - 126 (de 3 à 98) ; q = p >> sh, collé
        mov rax, [rsp]
        add rax, r9
        mov [rsp], rax
        mov r10, rcx                    # le bas perdu : non nul ?
        mov r11, rsi
        cmp r9, 64
        jb 44f
        mov rcx, r9                     # sh >= 64 : p0 tout perdu, et le bas de p1
        sub ecx, 64
        mov rax, rsi
        mov rdx, rdi
        shrd rax, rdx, cl
        mov rdx, rdi
        push r8
        shrd rdx, r8, cl
        pop r8
        test ecx, ecx
        jz 45f
        neg ecx
        add ecx, 64
        shl r11, cl                     # le bas de p1 perdu
        or r10, r11
        jmp 46f
45:     jmp 46f
44:     mov rcx, r9                     # sh < 64 : le bas de p0 perdu
        mov rax, r10
        mov rdx, rsi
        shrd rax, rdx, cl
        mov rdx, rsi
        shrd rdx, rdi, cl
        neg ecx
        add ecx, 64
        shl r10, cl
46:     test r10, r10
        jz 47f
        or rax, 1
47:     mov rcx, [rsp]
        add rsp, 32
        jmp x_arr_m

# la division : N = a << k (k = 120 + bits(b) - bits(a)), divisée bit à bit par b ; le reste collé
# 0.914 : une étape de la division longue (Knuth D) : A:B:C les trois mots du haut du reste (A <= v1), v = r11:r10
# normalisé ; le chiffre du quotient dans r8 ; A:B:C devient le reste ; rax, rcx, rdx, r9 changés
        .macro DIVETAPE A, B, C
        cmp \A, r11
        jb 1f
        mov r8, -1                      # q = b - 1, r = B + v1 (A = v1)
        mov r9, \B
        add r9, r11
        jc 3f
        jmp 2f
1:      mov rdx, \A
        mov rax, \B
        div r11
        mov r8, rax
        mov r9, rdx
2:      mov rax, r8                     # tant que q·v0 > r:C : q - 1, r + v1
        mul r10
        cmp rdx, r9
        ja 21f
        jb 3f
        cmp rax, \C
        jbe 3f
21:     dec r8
        add r9, r11
        jnc 2b
3:      mov rax, r8                     # A:B:C - q·v
        mul r10
        mov rcx, rax
        mov r9, rdx
        mov rax, r8
        mul r11
        add rax, r9
        adc rdx, 0
        sub \C, rcx
        sbb \B, rax
        sbb \A, rdx
        jnc 4f
        dec r8                          # une fois de trop : on rend v
        add \C, r10
        adc \B, r11
        adc \A, 0
4:
        .endm

x_div:  GARDER
        ETATS_X
        sub rsp, 64
        SIGNE_X
        EF r9, rcx
        EF r11, rdx
        mov [rsp], rcx
        mov [rsp + 8], rdx
        MASQUER_X
        mov rcx, [rsp]
        mov rdx, [rsp + 8]
        cmp rcx, XEMAX
        jne 1f
        add rsp, 64
        cmp rdx, XEMAX
        je x_var
        jmp x_inf_b
1:      cmp rdx, XEMAX
        jne 2f
        add rsp, 64
        jmp x_zero_b
2:      mov rax, r10
        or rax, r11
        jnz 3f
        add rsp, 64
        mov rax, r8
        or rax, r9
        jz x_var
        jmp x_inf_b
3:      mov rax, r8
        or rax, r9
        jnz 4f
        add rsp, 64
        jmp x_zero_b
4:      EXPOSANT rcx
        EXPOSANT rdx
        sub rcx, rdx
        mov [rsp], rcx                  # xa - xb
        BITS r11, r10, rcx
        BITS r9, r8, rdx
        sub rcx, rdx
        add rcx, 120                    # k (de 9 à 231)
        sub [rsp], rcx
        mov [rsp + 56], rbx             # l'état
        # N = a << k : 4 mots dans r12? (non gardés) : sur la pile [rsp+16..+40]
        xor eax, eax
        mov [rsp + 16], rax
        mov [rsp + 24], rax
        mov [rsp + 32], rax
        mov [rsp + 40], rax
        mov rax, rcx
        shr rax, 6                      # le mot de départ
        and ecx, 63
        mov rsi, r8
        mov rdi, r9
        xor edx, edx
        test ecx, ecx
        jz 5f
        mov rdx, rdi
        push rcx
        neg ecx
        add ecx, 64
        shr rdx, cl                     # le troisième mot (ce qui sort du haut)
        pop rcx
        shld rdi, rsi, cl
        shl rsi, cl
5:      lea rbx, [rsp + 16 + rax * 8]
        mov [rbx], rsi
        cmp rax, 3
        jae 6f
        mov [rbx + 8], rdi
        cmp rax, 2
        jae 6f
        mov [rbx + 16], rdx
6:      # 0.914 : la division longue en base 2^64 (x_div4, Knuth D) au lieu de 256 tours bit à bit : le même quotient
        # (ses deux mots du bas) et le même reste (nul ou pas), au bit près
        mov r8, [rsp + 16]              # N : n0 (le bas) … n3
        mov r9, [rsp + 24]
        mov rsi, [rsp + 32]
        mov rdi, [rsp + 40]
        call x_div4
        mov rax, rsi
        mov rdx, rdi
        mov rcx, [rsp]
        mov rbx, [rsp + 56]
        add rsp, 64
        jmp x_arr_c

# 0.914 : N (n0 r8, n1 r9, n2 rsi, n3 rdi) divisé par d (r11:r10, non nul) : le quotient (ses deux mots du bas) dans
# rdi:rsi, le reste nul (0) ou pas (1) dans r8 ; rax, rcx, rdx, r9, r10, r11 changés ; rbx, r12 à r15 gardés
x_div4: push rbx
        push r12
        push r13
        push r14
        push r15
        test r11, r11
        jnz 61f
        mov rcx, r10                    # un diviseur d'un mot : quatre div
        xor edx, edx
        mov rax, rdi
        div rcx
        mov rax, rsi
        div rcx
        mov rax, r9
        div rcx
        mov rdi, rax                    # q1
        mov rax, r8
        div rcx
        mov rsi, rax                    # q0
        xor r8d, r8d
        test rdx, rdx
        setnz r8b
        jmp 69f
61:     bsr rcx, r11                    # s = 63 - le bit du haut de d1 : le diviseur normalisé v = d << s
        xor ecx, 63
        shld r11, r10, cl
        shl r10, cl
        xor r15d, r15d                  # U = N << s : u4 r15, u3 r14, u2 r13, u1 r12, u0 rbx
        shld r15, rdi, cl
        mov r14, rdi
        shld r14, rsi, cl
        mov r13, rsi
        shld r13, r9, cl
        mov r12, r9
        shld r12, r8, cl
        mov rbx, r8
        shl rbx, cl
        DIVETAPE r15, r14, r13          # q2 (hors des deux mots gardés)
        DIVETAPE r14, r13, r12
        mov rdi, r8                     # q1
        DIVETAPE r13, r12, rbx
        mov rsi, r8                     # q0
        xor r8d, r8d                    # le reste : r12:rbx (décalé : nul ou pas, pareil)
        or r12, rbx
        setnz r8b
69:     pop r15
        pop r14
        pop r13
        pop r12
        pop rbx
        ret

# 0 égaux, 1 a < b, 2 a > b, 3 sans ordre
x_cmp:  GARDER
        mov rdi, rdx
        shr rdi, 62
        mov rbx, rsi
        shr rbx, 62
        lea r8, [rdi - 1]
        cmp r8, 1
        ja 9f
        lea r8, [rbx - 1]
        cmp r8, 1
        ja 9f
        call x_cle                      # rdx:rax
        mov r8, rax
        mov r9, rdx
        mov rax, rcx
        mov rdx, rsi
        call x_cle
        xor ecx, ecx
        cmp r9, rdx
        jne 1f
        cmp r8, rax
        je 3f
        jb 2f
        mov ecx, 2
        jmp 3f
1:      jl 2f
        mov ecx, 2
        jmp 3f
2:      mov ecx, 1
3:      mov eax, ecx
        xor edx, edx
        jmp x_sortie
9:      mov eax, 3
        xor edx, edx
        jmp x_sortie
x_cle:  mov r10, rdx
        shr r10, XP - 64
        and r10, XEMAX
        cmp r10, XEMAX
        jne 1f
        xor r10d, r10d
        movabs r11, XEMAX << (XP - 64)
        jmp 3f
1:      mov r10, rax
        movabs r11, (1 << (XP - 64)) - 1
        and r11, rdx
        or r10, r11
        jnz 2f
        xor eax, eax
        xor edx, edx
        ret
2:      mov r10, rax
        movabs r11, 0x3FFFFFFFFFFFFFFF
        and r11, rdx
3:      bt rdx, 63
        jc 4f
        neg r10
        adc r11, 0
        neg r11
4:      mov rax, r10
        mov rdx, r11
        ret

x_neg:  push rcx
        mov rcx, rdx
        shr rcx, 62
        dec rcx
        cmp rcx, 1
        ja 1f
        btc rdx, 63
        btc rdx, 62
1:      pop rcx
        ret

x_stof64:
        cqo
x_stof128:
        GARDER
        mov ebx, 2
        test rdx, rdx
        jns 1f
        neg rax
        adc rdx, 0
        neg rdx
        mov ebx, 1
        jmp 1f
x_itof: GARDER
        mov ebx, 2
1:      mov rcx, rax
        or rcx, rdx
        jnz 2f
        xor eax, eax
        movabs rdx, 0x8000000000000000
        jmp x_sortie
2:      xor ecx, ecx
        jmp x_arr_m

# vers un entier signé de 128 bits, tronqué ou arrondi au plus proche pair, saturé
x_ftoi128:
        GARDER
        xor esi, esi
        jmp 1f
x_round128:
        GARDER
        mov esi, 1
1:      mov rbx, rdx
        shr rbx, 62
        lea rdi, [rbx - 1]
        cmp rdi, 1
        ja 9f
        EF rdx, r10
        cmp r10, XEMAX
        je 8f
        movabs r9, (1 << (XP - 64)) - 1
        and r9, rdx
        mov r8, rax
        mov rax, r8
        or rax, r9
        jz 9f
        EXPOSANT r10
        test r10, r10
        js 3f
        BITS r9, r8, rax
        add rax, r10
        cmp rax, 128
        jg 8f
        mov rax, r8
        mov rdx, r9
        mov rcx, r10
        cmp rcx, 64
        jae 2f
        shld rdx, rax, cl
        shl rax, cl
        jmp 6f
2:      mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
        jmp 6f
3:      neg r10                         # k
        cmp r10, 128
        jae 9f                          # au moins 2^127 sous l'unité : la mantisse (moins de 2^112) sous la moitié
        mov rcx, r10
        mov rax, r8
        mov rdx, r9
        cmp rcx, 64
        jae 31f
        shrd rax, rdx, cl
        shr rdx, cl
        jmp 32f
31:     mov rax, rdx
        xor edx, edx
        sub ecx, 64
        shr rax, cl
32:     test esi, esi
        jz 6f
        # le reste r9:r8 << (128 - k) : la moitié ?
        mov rcx, 128
        sub rcx, r10
        cmp rcx, 64
        jae 33f
        shld r9, r8, cl
        shl r8, cl
        jmp 34f
33:     sub ecx, 64
        mov r9, r8
        shl r9, cl
        xor r8d, r8d
34:     bt r9, 63
        jnc 6f
        btr r9, 63
        or r9, r8
        jnz 5f
        test al, 1
        jz 6f
5:      add rax, 1
        adc rdx, 0
6:      bt rdx, 63
        jc 8f
        cmp rbx, 1
        jne x_sortie
        neg rax
        adc rdx, 0
        neg rdx
        jmp x_sortie
8:      mov rax, -1
        movabs rdx, 0x7FFFFFFFFFFFFFFF
        cmp rbx, 1
        jne x_sortie
        xor eax, eax
        movabs rdx, 0x8000000000000000
        jmp x_sortie
9:      xor eax, eax
        xor edx, edx
        jmp x_sortie

# la racine : chiffre par chiffre (base 4) sur n = m << 2j (n de 231 ou 232 bits) : n' = n << 24 = m << s (s pair),
# dont les 128 bits du haut sont H = m << (s - 128) et le bas nul ; 116 paires de bits
# 0.914 : r² (r : r15:r14) dans r11:r10:r9:r8 ; rax, rdx changés
        .macro RACCARRE
        mov rax, r14
        mul r14
        mov r8, rax
        mov r9, rdx
        mov rax, r15
        mul r15
        mov r10, rax
        mov r11, rdx
        mov rax, r14
        mul r15
        add r9, rax
        adc r10, rdx
        adc r11, 0
        add r9, rax
        adc r10, rdx
        adc r11, 0
        .endm

x_racine:
        GARDER
        mov rbx, rdx
        shr rbx, 62
        lea rdi, [rbx - 1]
        cmp rdi, 1
        ja x_sortie
        EF rdx, r10
        movabs r9, (1 << (XP - 64)) - 1
        and r9, rdx
        mov r8, rax
        mov rdi, r8
        or rdi, r9
        jnz 1f
        cmp r10, XEMAX
        jne x_sortie                    # un zéro : lui-même
1:      cmp rbx, 1
        je x_var
        cmp r10, XEMAX
        je x_sortie
        EXPOSANT r10
        BITS r9, r8, rcx
        mov rdi, 256
        sub rdi, rcx
        and rdi, -2                     # s
        push r10                        # ex
        push rdi
        lea rcx, [rdi - 128]
        mov rax, r8
        mov rdx, r9
        cmp rcx, 64
        jae 2f
        shld rdx, rax, cl
        shl rax, cl
        jmp 3f
2:      mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
3:      mov r8, rax                     # H : r9:r8
        mov r9, rdx
        # 0.914 : la racine entière de M = H << 104 (au lieu de 116 tours bit à bit) : une estimation par sqrtsd
        # (53 bits), deux pas de Newton entiers (la division longue x_div4), puis la correction au plus près
        # (r² <= M < (r + 1)²) ; la même racine et le même reste (nul ou pas), au bit près
        push r12
        push r13
        push r14
        push r15
        sub rsp, 32                     # M : m0 [rsp], m1, m2, m3 [rsp + 24]
        xor eax, eax
        mov [rsp], rax
        mov rax, r8
        shl rax, 40
        mov [rsp + 8], rax
        mov rax, r9
        shld rax, r8, 40
        mov [rsp + 16], rax
        mov rax, r9
        shr rax, 24
        mov [rsp + 24], rax
        mov rax, r9                     # l'estimation : sqrt(h1 / 4) · 2^85
        shr rax, 2
        cvtsi2sd xmm0, rax
        sqrtsd xmm0, xmm0
        movq rax, xmm0
        mov rcx, rax
        shr rcx, 52
        movabs rdx, 4503599627370495
        and rax, rdx
        bts rax, 52
        sub rcx, 990                    # r = mantisse << (e - 990)
        xor edx, edx
        cmp rcx, 64
        jae 31f
        shld rdx, rax, cl
        shl rax, cl
        jmp 32f
31:     mov rdx, rax
        sub ecx, 64
        shl rdx, cl
        xor eax, eax
32:     mov r14, rax                    # r : r15:r14
        mov r15, rdx
        mov r13d, 2                     # deux pas de Newton : r = (r + M / r) / 2
33:     mov r8, [rsp]
        mov r9, [rsp + 8]
        mov rsi, [rsp + 16]
        mov rdi, [rsp + 24]
        mov r10, r14
        mov r11, r15
        call x_div4
        add rsi, r14
        adc rdi, r15
        rcr rdi, 1
        rcr rsi, 1
        mov r14, rsi
        mov r15, rdi
        dec r13d
        jnz 33b
34:     RACCARRE                        # r² dans r11:r10:r9:r8
        mov rax, [rsp + 24]             # r² > M : r - 1
        cmp r11, rax
        jne 35f
        mov rax, [rsp + 16]
        cmp r10, rax
        jne 35f
        mov rax, [rsp + 8]
        cmp r9, rax
        jne 35f
        mov rax, [rsp]
        cmp r8, rax
35:     jbe 36f
        sub r14, 1
        sbb r15, 0
        jmp 34b
36:     mov r12, r8                     # le reste M - r² (gardé), puis (r + 1)² <= M ? r + 1
        mov r13, r9
        mov rsi, r10
        mov rdi, r11
        add r14, 1
        adc r15, 0
        RACCARRE
        mov rax, [rsp + 24]
        cmp r11, rax
        jne 37f
        mov rax, [rsp + 16]
        cmp r10, rax
        jne 37f
        mov rax, [rsp + 8]
        cmp r9, rax
        jne 37f
        mov rax, [rsp]
        cmp r8, rax
37:     jbe 34b                         # (r + 1)² <= M : r + 1 est encore trop petit ou juste : on recommence
        sub r14, 1
        sbb r15, 0
        mov rax, [rsp]                  # le reste : M - r² (r² : rdi:rsi:r13:r12)
        sub rax, r12
        mov rdx, [rsp + 8]
        sbb rdx, r13
        mov r8, [rsp + 16]
        sbb r8, rsi
        mov r9, [rsp + 24]
        sbb r9, rdi
        or rax, rdx
        or rax, r8
        or rax, r9
        mov rdx, rax
        mov rcx, r14                    # la racine : rsi:rcx
        mov rsi, r15
        add rsp, 32
        pop r15
        pop r14
        pop r13
        pop r12
        pop rdi
        pop r10
        xor r8d, r8d
        or rax, rdx
        setnz r8b
        mov rax, rcx
        mov rdx, rsi
        mov rcx, r10                    # (ex - 2j) / 2, 2j = s - 24
        sub rcx, rdi
        add rcx, 24
        sar rcx, 1
        mov ebx, 2
        jmp x_arr_c

# =====================================================================================================================
# les conversions d'un format à l'autre (Fmt.vers) : src_vers_dst ; la valeur et le résultat selon leur format
        .macro CONV_P src, P, EB, B, T, dst
        .globl \src\()_vers_\dst
\src\()_vers_\dst:
        GARDER
        .if \T == 32
        mov eax, eax
        .endif
        mov rbx, rax
        shr rbx, \T - 2
        and ebx, 3
        cmp rbx, 3
        je \dst\()_var
        test rbx, rbx
        jz \dst\()_inc
        mov r10, rax
        shr r10, \P
        and r10, (1 << \EB) - 1
        cmp r10, (1 << \EB) - 1
        je 1f
        movabs rdx, (1 << \P) - 1
        and rax, rdx
        xor edx, edx
        mov rcx, r10
        cmp rcx, 1
        adc rcx, 0
        sub rcx, \B
        add rcx, rcx
        jmp \dst\()_depuis
1:
        .ifc \dst, x
        jmp x_inf_b
        .else
        mov rsi, rbx
        jmp \dst\()_inf
        .endif
        .endm

        .macro CONV_X dst
        .globl x_vers_\dst
x_vers_\dst:
        GARDER
        mov rbx, rdx
        shr rbx, 62
        cmp rbx, 3
        je \dst\()_var
        test rbx, rbx
        jz \dst\()_inc
        EF rdx, r10
        cmp r10, XEMAX
        je 1f
        movabs rcx, (1 << (XP - 64)) - 1
        and rdx, rcx
        mov rcx, r10
        EXPOSANT rcx
        jmp \dst\()_depuis
1:      mov rsi, rbx
        jmp \dst\()_inf
        .endm

        CONV_P q32, 22, 8, 138, 32, f
        CONV_P q32, 22, 8, 138, 32, x
        CONV_P f, 52, 10, 537, 64, q32
        CONV_P f, 52, 10, 537, 64, x
        CONV_X q32
        CONV_X f

# =====================================================================================================================
# 0.859i : les flottants déballés (Q32, Q64) : comme Fmt.d, grille, pack, add_d, sub_d, mul_d, div_d de qflot128.rs.
# Une valeur d'une expression reste un double (exactement sa valeur quaternaire) d'une opération à l'autre, arrondie
# sur la grille à chaque fois ; NaN hors de la zone sûre (le code refait alors l'expression par le calcul ordinaire).
# d : les bits dans rax, le double dans xmm0 ; pack : xmm0, les bits dans rax ; les opérations : xmm0, xmm1 -> xmm0.
# Changent rax, rcx, rdx, xmm0 à xmm5 ; les autres registres gardés.
        .macro DEBALLE n, P, EB, B, T
        .globl \n\()_d, \n\()_pack, \n\()_add_d, \n\()_sub_d, \n\()_mul_d, \n\()_div_d

\n\()_d:
        .if \T == 32
        mov eax, eax
        .endif
        mov rdx, rax
        shr rdx, \T - 2
        lea rcx, [rdx - 1]
        cmp rcx, 1
        ja 8f                           # inconnu, variable
        mov rcx, rax
        shr rcx, \P
        and rcx, (1 << \EB) - 1
        cmp rcx, (1 << \EB) - 1
        je 8f                           # l'infini
        push rdx
        movabs rdx, (1 << \P) - 1
        and rax, rdx
        pop rdx
        jz 7f
        cmp rcx, 1                      # ex = 2 (max(ef, 1) - biais), dans -900..900
        adc rcx, 0
        sub rcx, \B
        add rcx, rcx
        lea rcx, [rcx + 900]
        cmp rcx, 1800
        ja 8f
        cvtsi2sd xmm0, rax
        add rcx, 1023 - 900
        shl rcx, 52
        movq xmm1, rcx
        mulsd xmm0, xmm1
        cmp rdx, 1
        jne 6f
        movq rax, xmm0
        btc rax, 63
        movq xmm0, rax
6:      ret
7:      xor eax, eax                    # un zéro, avec son signe
        cmp rdx, 1
        jne 71f
        bts rax, 63
71:     movq xmm0, rax
        ret
8:      movabs rax, 0x7FF8000000000000
        movq xmm0, rax
        ret

# hi (xmm0) + lo (xmm1, exact) sur la grille quaternaire ; NaN hors de la zone sûre
\n\()_grille:
        movq rax, xmm0
        mov rdx, rax
        shl rdx, 1
        jz 9f                           # un zéro : lui-même
        shr rdx, 53
        sub rdx, 1023                   # e2
        lea rcx, [rdx + 900]
        cmp rcx, 1800
        ja 8f
        push r8
        push r9
        mov r8, rdx                     # s = 54 - p - (e2 & 1)
        and r8, 1
        mov ecx, 54 - \P
        sub rcx, r8
        mov r8, 1                       # reste, demi
        shl r8, cl
        dec r8
        and r8, rax                     # reste
        mov r9, 1
        dec ecx
        shl r9, cl                      # demi
        inc ecx
        cmp r8, r9
        ja 5f
        jb 6f
        movq rdx, xmm1                  # au milieu : lo du côté de |hi| ?
        mov r8, rdx
        shl r8, 1
        jz 4f                           # lo nul : pair
        xor rdx, rax                    # le signe de lo contre celui de hi
        bt rdx, 63
        jnc 5f
        jmp 6f
4:      bt rax, rcx                     # impair ?
        jc 5f
        jmp 6f
5:      mov r8, -1                      # monte
        shl r8, cl
        and rax, r8
        mov r8, 1
        shl r8, cl
        add rax, r8
        jmp 7f
6:      mov r8, -1
        shl r8, cl
        and rax, r8
7:      pop r9
        pop r8
        .if \P < 52
        mov rdx, rax                    # l'exposant du résultat dans le format
        shr rdx, 52
        and edx, 0x7FF
        sub rdx, 1023
        sar rdx, 1
        add rdx, \B - (\P - 2) / 2
        jle 8f
        cmp rdx, (1 << \EB) - 1
        jge 8f
        .endif
        movq xmm0, rax
9:      ret
8:      movabs rax, 0x7FF8000000000000
        movq xmm0, rax
        ret

\n\()_add_d:
        movapd xmm2, xmm0               # la somme exacte (Knuth)
        addsd xmm0, xmm1                # hi
        movapd xmm3, xmm0
        subsd xmm3, xmm2                # bb = hi - x
        movapd xmm4, xmm0
        subsd xmm4, xmm3                # hi - bb
        subsd xmm2, xmm4                # x - (hi - bb)
        subsd xmm1, xmm3                # y - bb
        addsd xmm1, xmm2                # lo
        jmp \n\()_grille

\n\()_sub_d:
        movq rax, xmm1
        btc rax, 63
        movq xmm1, rax
        jmp \n\()_add_d

# le produit exact (Dekker) : a xmm0, b xmm1 -> hi xmm0, lo xmm1 (xmm2 à xmm5 changés)
\n\()_produit:
        movapd xmm5, xmm0
        mulsd xmm5, xmm1                # hi
        movabs rax, 0x41A0000002000000  # 134217729.0
        movq xmm4, rax
        movapd xmm2, xmm0               # ah, al
        mulsd xmm2, xmm4
        movapd xmm3, xmm2
        subsd xmm3, xmm0
        subsd xmm2, xmm3                # ah
        subsd xmm0, xmm2                # al
        movapd xmm3, xmm1               # bh, bl
        mulsd xmm3, xmm4
        movapd xmm4, xmm3
        subsd xmm4, xmm1
        subsd xmm3, xmm4                # bh
        subsd xmm1, xmm3                # bl
        movapd xmm4, xmm2               # ((ah bh - hi) + ah bl + al bh) + al bl
        mulsd xmm4, xmm3
        subsd xmm4, xmm5
        mulsd xmm2, xmm1                # ah bl
        addsd xmm4, xmm2
        mulsd xmm3, xmm0                # al bh
        addsd xmm4, xmm3
        mulsd xmm0, xmm1                # al bl
        addsd xmm4, xmm0
        movapd xmm1, xmm4
        movapd xmm0, xmm5
        ret

\n\()_mul_d:
        call \n\()_produit
        jmp \n\()_grille

# la division : hi = x / y, le reste exact r = (x - p) - e (p + e = hi y) : son signe dit le côté
\n\()_div_d:
        movq rax, xmm1
        shl rax, 1
        jz 8f                           # par zéro
        movapd xmm2, xmm0               # x, y : NaN ?
        cmpunordsd xmm2, xmm1
        movq rcx, xmm2
        test rcx, rcx
        jnz 8f
        sub rsp, 24
        movsd [rsp], xmm0               # x
        movsd [rsp + 8], xmm1           # y
        divsd xmm0, xmm1                # hi
        movq rax, xmm0
        shl rax, 1
        jz 7f                           # hi nul : hors de la zone
        movsd [rsp + 16], xmm0
        call \n\()_produit              # p (xmm0), e (xmm1) de hi y
        movsd xmm2, [rsp]
        subsd xmm2, xmm0
        subsd xmm2, xmm1                # r
        xor eax, eax
        movq rcx, xmm2
        mov rdx, rcx
        shl rdx, 1
        jz 5f                           # r nul : lo = 0
        mov eax, 1                      # f64::MIN_POSITIVE : 0x0010000000000000
        shl rax, 52
        bt rcx, 63
        jnc 4f
        btc rax, 63                     # r < 0
4:      mov rdx, [rsp + 8]
        bt rdx, 63
        jnc 5f
        btc rax, 63                     # y < 0 : le côté inverse
5:      movq xmm1, rax
        movsd xmm0, [rsp + 16]
        add rsp, 24
        jmp \n\()_grille
7:      add rsp, 24
8:      movabs rax, 0x7FF8000000000000
        movq xmm0, rax
        ret

# un double de la grille (rendu par grille ou d) remballé
\n\()_pack:
        movq rax, xmm0
        mov edx, 2
        bt rax, 63
        jnc 1f
        mov edx, 1
1:      shl rdx, \T - 2
        mov rcx, rax
        shl rcx, 1
        jnz 2f
        mov rax, rdx                    # un zéro
        ret
2:      push r8
        mov r8, rdx                     # l'état
        shr rcx, 53
        sub rcx, 1023                   # e2
        mov rdx, rcx
        sar rdx, 1                      # e4
        add rdx, \B - (\P - 2) / 2      # ef
        shl rdx, \P
        or r8, rdx
        and ecx, 1                      # s = 54 - p - (e2 & 1)
        neg ecx
        add ecx, 54 - \P
        movabs rdx, 0xFFFFFFFFFFFFF
        and rax, rdx
        bts rax, 52                     # m
        shr rax, cl
        or rax, r8
        pop r8
        ret
        .endm

        DEBALLE q32, 22, 8, 138, 32
        DEBALLE f, 52, 10, 537, 64

# =====================================================================================================================
# le texte (du calcul pur) : un caractère (ecx) en UTF-8 : ses octets dans eax (le premier en bas), leur nombre dans
# edx (0 : pas un caractère, comme char::from_u32 de Rust) ; rcx changé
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
