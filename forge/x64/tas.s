# 0.947 : le tas d'un seul tenant. Le cube de fréquence 0 de l'étage 3 (seize millions de mots : le tas, ce que le prélude y range) est
# posé d'un bloc dans l'exécutable (des zéros que le système ne donne qu'au premier accès : TAS, 16 octets par mot), et ses brins
# derrière lui (BRINS, un octet par mot) : un mot s'y lit à TAS + 16 a, sans chercher sa page dans la table. Les autres cubes
# gardent leurs pages de 1 Mo. recopier.py (et « vtx construire ») en fait les fonctions x_tas_… de vtxc128.vtx, une par étiquette
# globale : les nombres 0x7A5…… à 0x7AB…… ci-dessous y deviennent des adresses fixes, un saut vers une des étiquettes de la fin, un saut
# vers la routine de ce nom (c.x_…) ou vers la sortie que l'appel donne (froid, froid2).
        .intel_syntax noprefix
        .text
        .set HAUT, 0xC000000000000000
        .set TAS, 0x7A500000
        .set BRINS, 0x7A600000
        .set VUES, 0x7A700000
        .set RANGEE, 0x7A800000
        .set INDICE, 0x7A900000
        .set FILS, 0x7AA00000
        .set PAGES, 0x7AB00000          # TAS + 1 Mo

# au début de R_LIRE : rdx:rax l'adresse -> rdx:rax le mot
        .globl lire
lire:
        test rdx, rdx
        jne 1f
        movabs rdx, HAUT
        xor rdx, rax
        cmp rdx, 0x1000000
        jae 2f
        shl rdx, 4
        mov rax, [rdx + TAS]
        mov rdx, [rdx + TAS + 8]
        ret
# un autre cube de l'étage 3 (rdx : l'adresse sans son étage) : VUES, 1024 pages déjà trouvées (leur numéro, leur place) : les pages de cet
# étage ne quittent jamais leur place. Elles ne se notent que lorsqu'aucun fil ne travaille
2:      push rcx
        mov rcx, rdx
        shr rcx, 16
        imul eax, ecx, 0x9E3779B1
        shr eax, 22
        shl eax, 4
        cmp rcx, [rax + VUES]
        jne 3f
        mov rcx, [rax + VUES + 8]
4:      movzx edx, dx
        shl edx, 4
        mov rax, [rcx + rdx]
        mov rdx, [rcx + rdx + 8]
        pop rcx
        ret
3:      shr rcx, 46                     # pas l'étage 3 : le chemin de toutes les pages
        jne 5f
        cmp qword ptr [FILS], 0
        jne 5f
        mov rcx, rdx
        shr rcx, 16
        push rdi
        push rax
        push rcx
        movabs rax, 0x3000000000001
        add rcx, rax
        xor edi, edi
        call c_rpage
        pop rcx
        pop rdi
        test rax, rax
        je 6f
        mov [rdi + VUES + 8], rax
        mov [rdi + VUES], rcx
        mov rcx, rax
        pop rdi
        jmp 4b
6:      pop rdi
        pop rcx
        xor edx, edx
        ret
5:      pop rcx
        movabs rax, HAUT
        xor rax, rdx
        xor edx, edx
1:
# au début de R_ECRIT : [rsp + 8], [rsp + 16] l'adresse, rdx:rax le mot (un mot ADN ne s'écrit pas)
        .globl ecrire
ecrire:
        push rcx
        cmp qword ptr [rsp + 24], 0
        jne 1f
        movabs rcx, HAUT
        xor rcx, [rsp + 16]
        cmp rcx, 0x1000000
        jae 2f
        cmp byte ptr [rcx + BRINS], 1
        je c_radn
        shl rcx, 4
        mov [rcx + TAS], rax
        mov [rcx + TAS + 8], rdx
        pop rcx
        ret
2:      push rsi
        push rdi
        mov rsi, rcx
        shr rsi, 16
        imul edi, esi, 0x9E3779B1
        shr edi, 22
        shl edi, 4
        cmp rsi, [rdi + VUES]
        jne 3f
        mov rdi, [rdi + VUES + 8]
        movzx ecx, cx
        cmp byte ptr [rdi + rcx + 0x100000], 1
        je c_radn
        shl ecx, 4
        mov [rdi + rcx], rax
        mov [rdi + rcx + 8], rdx
        pop rdi
        pop rsi
        pop rcx
        ret
3:      pop rdi
        pop rsi
1:      pop rcx
# au début de R_PAGE : rcx la clé -> rax la page
        .globl page
page:
        movabs rax, -0x3000000000001
        add rax, rcx
        cmp rax, 256
        jae 1f
        shl rax, 20
        add rax, TAS
        ret
1:
# R_BRINS : rax une page (R_PAGE) -> rax ses brins (un octet par mot) ; le reste gardé
        .globl brins
brins:
        sub rax, TAS
        cmp rax, 0x10000000
        jb 1f
        add rax, PAGES
        ret
1:      shr rax, 4
        add rax, BRINS
        ret
# dans R_ECRIT, le chemin long : rax la page, r8 la place : est-ce de l'ADN ?
        .globl adn
adn:
        push rax
        call c_rbrins
        cmp byte ptr [rax + r8], 1
        pop rax
        je c_radn
# au début de R_MARQUER : rdx:rax l'adresse, [rsp + 8] n, [rsp + 16] le brin
        .globl marquer
marquer:
        test rdx, rdx
        jne 1f
        movabs rdx, HAUT
        xor rdx, rax
        cmp rdx, 0x1000000
        jae 2f
        push rcx
        push rdi
        mov rcx, [rsp + 24]
        mov edi, 0x1000000
        sub rdi, rdx
        cmp rcx, rdi
        ja 3f
        lea rdi, [rdx + BRINS]
        mov rax, [rsp + 32]
        cmp rcx, 24
        ja 5f
4:      test rcx, rcx
        je 6f
        mov [rdi + rcx - 1], al
        dec rcx
        jmp 4b
5:      rep stosb
6:      pop rdi
        pop rcx
        ret
3:      pop rdi
        pop rcx
2:      xor edx, edx
1:
# dans R_MARQUER, le chemin long : rax la page, r8 la place, [rsp + 72] le brin
        .globl marquer_un
marquer_un:
        call c_rbrins
        mov rcx, [rsp + 72]
        mov [rax + r8], cl
# au début de R_BRIN : rdx:rax l'adresse -> rax son brin
        .globl brin
brin:
        test rdx, rdx
        jne 1f
        movabs rdx, HAUT
        xor rdx, rax
        cmp rdx, 0x1000000
        jae 2f
        movzx eax, byte ptr [rdx + BRINS]
        xor edx, edx
        ret
2:      xor edx, edx
1:
# dans R_BRIN, le chemin long
        .globl brin_un
brin_un:
        call c_rbrins
        movzx eax, byte ptr [rax + r8]
        xor edx, edx
# R_ZERO (le service 26) : rax : la place d'un bloc du tas et, au-dessus de 24 bits, sa longueur : remis à zéro (nouveau vient de
# libérer ses brins) ; rax 0
        .globl zero
zero:
        push rcx
        push rdi
        mov rcx, rax
        and eax, 0xFFFFFF
        shr rcx, 24
        and ecx, 0xFFFFFF
        shl rax, 4
        lea rdi, [rax + TAS]
        xor eax, eax
        cmp rcx, 24
        ja 2f
1:      test rcx, rcx
        je 3f
        mov [rdi], rax
        mov [rdi + 8], rax
        add rdi, 16
        dec rcx
        jmp 1b
2:      add rcx, rcx
        rep stosq
3:      pop rdi
        pop rcx
        ret
# t[i], sur place : rax i (son haut nul), rcx t -> rcx l'adresse de la case (d + i), dans le tas ; froid : hors du tableau, ou t n'est
# pas une poignée du tas ; froid2 : ses données n'y sont pas (rcx leur adresse) ; rdx changé
        .globl case
case:
        mov rdx, rcx
        shl rdx, 2
        shr rdx, 26
        jne froid
        mov edx, ecx
        and edx, 0xFFFFFF
        shl rdx, 4
        cmp rax, [rdx + TAS]
        jae froid
        mov rcx, [rdx + TAS + 32]
        add rcx, rax
        mov rdx, rcx
        shl rdx, 2
        shr rdx, 26
        jne froid2
# puis : le mot (rax), son haut (rdx)
        .globl case_mot
case_mot:
        and ecx, 0xFFFFFF
        shl rcx, 4
        mov rax, [rcx + TAS]
        .globl case_haut
case_haut:
        mov rdx, [rcx + TAS + 8]
# ou son adresse (rdx:rax)
        .globl case_adresse
case_adresse:
        and ecx, 0xFFFFFF
        movabs rax, HAUT
        or rax, rcx
        xor edx, edx
# une lecture de l'étage 3, sur place : rax l'adresse -> rax le mot ; froid : pas dans le tas (rcx l'adresse) ; rcx et rdx changés
        .globl direct
direct:
        mov rcx, rax
        mov rdx, rax
        shl rdx, 2
        shr rdx, 26
        jne froid
        and ecx, 0xFFFFFF
        shl rcx, 4
        mov rax, [rcx + TAS]
# t[i] = v, sur place : rcx l'adresse (de l'étage 3), rdx:rax le mot ; froid : pas dans le tas, ou un mot ADN ; rcx changé
        .globl poser
poser:
        shl rcx, 2
        shr rcx, 2
        cmp rcx, 0x1000000
        jae froid
        cmp byte ptr [rcx + BRINS], 1
        je froid
        shl rcx, 4
        mov [rcx + TAS], rax
        mov [rcx + TAS + 8], rdx
# R_CASE : t[i] par le long chemin : rdx:rax i, rcx t, [rsp + 8] le lieu (retiré à la fin) -> rdx:rax l'adresse de la case ; hors du
# tableau : l'erreur, comme __borne
        .globl case_longue
case_longue:
        push rsi
        push rdx
        push rax
        push rcx
        movabs rsi, HAUT
        mov rax, rcx
        or rax, rsi
        xor edx, edx
        call c_rlire
        mov rcx, [rsp + 8]
        cmp rcx, rax
        mov rcx, [rsp + 16]
        sbb rcx, rdx
        jae 1f
        mov rax, [rsp]
        add rax, 2
        or rax, rsi
        xor edx, edx
        call c_rlire
        add rax, [rsp + 8]
        or rax, rsi
        xor edx, edx
        add rsp, 24
        pop rsi
        ret 8
1:      mov rcx, [rsp + 8]
        mov [INDICE], rcx
        shl rax, 24
        add rax, [rsp + 40]
        jmp c_rborne
# ranger_cube d'une page du tas : rax la page -> rax elle-même, ou, pour une page du tas, sa copie avec ses brins derrière ses mots, comme
# les autres pages (RANGEE) ; le reste gardé
        .globl rangee
rangee:
        push rcx
        push rsi
        push rdi
        mov rsi, rax
        sub rax, TAS
        cmp rax, 0x10000000
        jae 1f
        mov edi, RANGEE
        mov ecx, 0x20000
        rep movsq
        shr rax, 4
        lea rsi, [rax + BRINS]
        mov ecx, 0x2000
        rep movsq
        mov esi, RANGEE
1:      mov rax, rsi
        pop rdi
        pop rsi
        pop rcx
# jeter_cube du cube du tas (r10 : 3 << 40) : ses pages qui portent quelque chose remises à zéro ; r9 leur nombre
        .globl jeter
jeter:
        movabs rax, 0x30000000000
        cmp r10, rax
        jne 9f
        xor r9d, r9d
        xor r11d, r11d
1:      mov rdi, r11
        shl rdi, 20
        add rdi, TAS
        xor eax, eax
        mov ecx, 0x20000
        repe scasq
        jne 2f
        mov rdi, r11
        shl rdi, 16
        add rdi, BRINS
        mov ecx, 0x2000
        repe scasq
        je 3f
2:      inc r9
        mov rdi, r11
        shl rdi, 20
        add rdi, TAS
        mov ecx, 0x20000
        rep stosq
        mov rdi, r11
        shl rdi, 16
        add rdi, BRINS
        mov ecx, 0x2000
        rep stosq
3:      inc r11
        cmp r11, 256
        jb 1b
        jmp c_rjete
9:
        .globl fin
fin:
# ce qui est ailleurs, assez loin pour des sauts longs (pas globales : GNU en ferait des relocations)
        .quad 0, 0, 0, 0, 0, 0, 0, 0
        .quad 0, 0, 0, 0, 0, 0, 0, 0
        .quad 0, 0, 0, 0, 0, 0, 0, 0
froid:
        .byte 0
froid2:
        .byte 0
c_radn:
        .byte 0
c_rbrins:
        .byte 0
c_rlire:
        .byte 0
c_rpage:
        .byte 0
c_rborne:
        .byte 0
c_rjete:
        .byte 0
