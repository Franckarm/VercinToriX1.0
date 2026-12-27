# 0.947 : le tas d'un seul tenant. Le cube de fréquence 0 de l'étage 3 (seize millions de mots : le tas, ce que le prélude y range) est
# posé d'un bloc dans l'exécutable (des zéros que le système ne donne qu'au premier accès : TAS, 16 octets par mot), et ses brins
# derrière lui (BRINS, un octet par mot) : un mot s'y lit à TAS + 16 a, sans chercher sa page dans la table. Les autres cubes
# gardent leurs pages de 1 Mo. recopier.py (et « vtx construire ») en fait les fonctions x_tas_… de vtxc128.vtx, une par étiquette
# globale : les nombres 0x7A5…… à 0x7AF…… ci-dessous y deviennent des adresses fixes, un saut vers une des étiquettes de la fin, un saut
# vers la routine de ce nom (c.x_…) ou vers la sortie que l'appel donne (froid, froid2).
# 0.952 : le grand tas. Deux fenêtres de l'étage 3 sont posées dans la mémoire du processeur à la place même que dit l'adresse : le mot a y est
# à 16 a (l'adresse décalée de quatre bits : le Hex de vtx et celui du processeur sont le même). Les cubes 64 à 127 (a de 0x40000000 à
# 0x7FFFFFFF) : le tas du programme ; les cubes 128 à 159 : celui du compilateur, quand vtx se compile (nouveau de vtxc128.vtx). Leurs brins, un
# octet par mot, sont à 0x200000000 et à 0x100000000 (le bit 33, le bit 32). Le système réserve ces places au premier besoin, et ne donne la mémoire qu'à
# mesure (R_GRANDIR, le service 57) : LIM et LIM3 disent combien de mots de chaque fenêtre sont là. Au-delà : les pages, comme avant.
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
        .set LIM, 0x7AC00000
        .set LIM3, 0x7AD00000
        .set PILEH, 0x7AE00000          # le haut de la pile du programme
        .set MOTS, 0x7AF00000           # les mots de contrôle du prélude : le mot 14680000 + i est à MOTS + 16 i

# au début de R_LIRE : rdx:rax l'adresse -> rdx:rax le mot
        .globl lire
lire:
        test rdx, rdx
        jne 1f
        movabs rdx, HAUT
        xor rdx, rax
        lea rax, [rdx - 0x40000000]
        cmp rax, [LIM]
        jae 8f
7:      shl rdx, 4
        mov rax, [rdx]
        mov rdx, [rdx + 8]
        ret
8:      cmp rdx, 0x1000000
        jae 9f
        shl rdx, 4
        mov rax, [rdx + TAS]
        mov rdx, [rdx + TAS + 8]
        ret
9:      sub rax, 0x40000000
        cmp rax, [LIM3]
        jb 7b
        movabs rax, HAUT
        xor rax, rdx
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
        sub rcx, 0x40000000
        cmp rcx, [LIM]
        jae 8f
        bts rcx, 33
        cmp byte ptr [rcx], 1
        je c_radn
        btr rcx, 33
7:      add rcx, 0x40000000
        shl rcx, 4
        mov [rcx], rax
        mov [rcx + 8], rdx
        pop rcx
        ret
8:      add rcx, 0x40000000
        cmp rcx, 0x1000000
        jae 9f
        cmp byte ptr [rcx + BRINS], 1
        je c_radn
        shl rcx, 4
        mov [rcx + TAS], rax
        mov [rcx + TAS + 8], rdx
        pop rcx
        ret
6:      bts rcx, 32
        cmp byte ptr [rcx], 1
        je c_radn
        btr rcx, 32
        add rcx, 0x40000000
        jmp 7b
9:      add rcx, -0x80000000
        cmp rcx, [LIM3]
        jb 6b
        sub rcx, -0x80000000
        push rsi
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
1:      cmp rax, 0xA000                 # les pages des cubes 64 à 159 de l'étage 3 (un autre étage est bien plus loin)
        jae 3f
        shl rax, 16
        sub rax, 0x40000000
        cmp rax, [LIM]
        jb 2f
        sub rax, 0x40000000
        cmp rax, [LIM3]
        jae 3f
        add rax, 0x40000000
2:      add rax, 0x40000000
        shl rax, 4
        ret
3:
# R_BRINS : rax une page (R_PAGE) -> rax ses brins (un octet par mot) ; le reste gardé
        .globl brins
brins:
        push rcx
        mov rcx, rax
        shr rax, 4
        sub rax, 0x40000000
        cmp rax, [LIM]
        jb 2f
        sub rax, 0x40000000
        cmp rax, [LIM3]
        jb 3f
        mov rax, rcx
        pop rcx
        sub rax, TAS
        cmp rax, 0x10000000
        jb 1f
        add rax, PAGES
        ret
1:      shr rax, 4
        add rax, BRINS
        ret
2:      bts rax, 33
        pop rcx
        ret
3:      bts rax, 32
        pop rcx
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
        push rcx
        push rdi
        mov rcx, [rsp + 24]
        lea rdi, [rdx - 0x40000000]
        cmp rdi, [LIM]
        jb 7f
        sub rdi, 0x40000000
        cmp rdi, [LIM3]
        jae 8f
        lea rax, [rdi + rcx]
        cmp rax, [LIM3]
        ja 3f
        bts rdi, 32
        jmp 0f
7:      lea rax, [rdi + rcx]
        cmp rax, [LIM]
        ja 3f
        bts rdi, 33
        jmp 0f
8:      cmp rdx, 0x1000000
        jae 3f
        mov edi, 0x1000000
        sub rdi, rdx
        cmp rcx, rdi
        ja 3f
        lea rdi, [rdx + BRINS]
0:      mov rax, [rsp + 32]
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
        movabs rax, HAUT
        xor rax, rdx
        xor edx, edx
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
2:      sub rdx, 0x40000000
        cmp rdx, [LIM]
        jb 4f
        sub rdx, 0x40000000
        cmp rdx, [LIM3]
        jae 3f
        bts rdx, 32
        movzx eax, byte ptr [rdx]
        xor edx, edx
        ret
4:      bts rdx, 33
        movzx eax, byte ptr [rdx]
        xor edx, edx
        ret
3:      xor edx, edx
1:
# dans R_BRIN, le chemin long
        .globl brin_un
brin_un:
        call c_rbrins
        movzx eax, byte ptr [rax + r8]
        xor edx, edx
# R_ZERO (le service 26) : rax : la place d'un bloc de l'étage 3 et, au-dessus de 32 bits, sa longueur : remis à zéro (nouveau vient de libérer
# ses brins) ; rax 0
        .globl zero
zero:
        push rcx
        push rdx
        push rdi
        mov rcx, rax
        shr rcx, 32
        mov eax, eax
        mov rdi, rax
        cmp rdi, 0x1000000
        jae 4f
        shl rdi, 4
        add rdi, TAS
        jmp 7f
4:      shl rdi, 4
7:      xor eax, eax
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
        pop rdx
        pop rcx
        ret
# R_GRANDIR (le service 57) : rax : une place de l'étage 3 ; la mémoire de sa fenêtre est là jusqu'à elle -> rax 1 ; 0 : le système n'en a
# plus, ou la fenêtre est trop petite
        .globl grandir
grandir:
        push rcx
        push rdx
        push rsi
        push rdi
        push r8
        push r9
        # rdi la limite de sa fenêtre (et, à côté, les mots réservés), rsi sa première place, rdx ses mots au plus, r9 ses brins
        mov edi, LIM
        mov esi, 0x40000000
        mov edx, 0x40000000
        xor r9d, r9d
        bts r9, 33
        mov ecx, 0x80000000
        cmp rax, rcx
        jbe 1f
        mov edi, LIM3
        mov esi, ecx
        xor r9d, r9d
        bts r9, 32
1:      sub rax, rsi
        jbe 5f
        cmp qword ptr [rdi + 8], 0
        jne 2f
        push rax
        # la place : au plus la moitié de la mémoire de la machine (un programme qui s'emballe s'arrête et le dit, au lieu de tout prendre) ;
        # et au plus grand que le système accepte
        call c_rtaille
        shr rax, 5
        and rax, -0x100000
        je 3f
        cmp rdx, rax
        cmova rdx, rax
3:      cmp rdx, 0x100000
        jb 7f
        mov rax, rsi
        shl rax, 4
        mov rcx, rdx
        shl rcx, 4
        call c_rreserver
        test rax, rax
        je 4f
        mov rax, r9
        mov rcx, rdx
        call c_rreserver
        test rax, rax
        je 7f
        pop rax
        mov [rdi + 8], rdx
        jmp 2f
4:      shr rdx, 1
        jmp 3b
2:      cmp rax, [rdi + 8]
        ja 8f
        cmp rax, [rdi]
        jbe 5f
        add rax, 0xFFFFF                # par un million de mots (16 Mo)
        and rax, -0x100000
        cmp rax, [rdi + 8]
        cmova rax, [rdi + 8]
        mov r8, rax
        mov rcx, rax
        sub rcx, [rdi]
        mov rax, [rdi]
        push rcx
        push rax
        add rax, rsi
        shl rax, 4
        shl rcx, 4
        call c_rdonner
        test rax, rax
        pop rax
        pop rcx
        je 8f
        add rax, r9
        call c_rdonner
        test rax, rax
        je 8f
        mov [rdi], r8
5:      mov eax, 1
        jmp 9f
7:      pop rax
8:      xor eax, eax
9:      pop r9
        pop r8
        pop rdi
        pop rsi
        pop rdx
        pop rcx
        ret
# 0.952 : R_RAMASSER (le service 58) : ramasser() du prélude, la même chose en code machine : rax : 1 si le programme peut fixer des mots (l'ADN)
# -> rax les mots rendus. Au-dessus du tas, le temps du travail : un bit par mot (un bloc commence ici : r13 ; il est vivant : r14), et la pile de
# ce qui reste à suivre (r15, rbx) ; r12 l'étendue du tas ; rbp sa place dans la mémoire
        .globl ramasser
ramasser:
        push rbx
        push rcx
        push rdx
        push rsi
        push rdi
        push rbp
        push r8
        push r9
        push r10
        push r11
        push r12
        push r13
        push r14
        push r15
        push rax
        mov r12, [MOTS + 16 * 56]
        mov r13, r12
        mov ebp, 0x40000000
        sub r12, rbp
        shl rbp, 4
        mov rcx, r12
        shr rcx, 7
        inc rcx                         # les mots de chaque table de bits
        lea rax, [r13 + rcx * 2 + 64]
        mov rdx, r12
        shr rdx, 2
        add rax, rdx
        push rcx
        call c_rgrandir
        pop rcx
        test rax, rax
        je 90f
        shl r13, 4
        shl rcx, 4
        lea r14, [r13 + rcx]
        lea r15, [r14 + rcx]
        mov rdi, r13
        shr rcx, 2
        xor eax, eax
        rep stosq
        # 1. où commencent les blocs
        xor ecx, ecx
1:      cmp rcx, r12
        jae 2f
        lea rdx, [rcx + 1]
        mov r8, rdx
        shr r8, 6
        mov r9, [r13 + r8 * 8]
        bts r9, rdx
        mov [r13 + r8 * 8], r9
        shl rcx, 4
        mov eax, [rbp + rcx]
        and eax, 0x7FFFFFFF
        lea rcx, [rdx + rax]
        jmp 1b
        # 2. ce que tiennent la pile, les poignées et les zones protégées
2:      xor ebx, ebx
        mov rsi, rsp
3:      cmp rsi, [PILEH]
        jae 4f
        mov rax, [rsi]
        call 80f
        add rsi, 8
        jmp 3b
4:      mov rcx, [MOTS + 16 * 200]
        mov esi, MOTS + 16 * 201
5:      test rcx, rcx
        je 6f
        mov rax, [rsi]
        call 80f
        add rsi, 16
        dec rcx
        jmp 5b
6:      mov rdi, [MOTS + 16 * 130]
        mov esi, MOTS + 16 * 131
7:      test rdi, rdi
        je 10f
        mov r10, [rsi]
        mov r11, [rsi + 16]
8:      test r11, r11
        je 9f
        mov rax, r10
        xor edx, edx
        call c_rlire
        test rdx, rdx
        jne 11f
        call 80f
11:     inc r10
        dec r11
        jmp 8b
9:      add rsi, 32
        dec rdi
        jmp 7b
        # 3. ce qu'ils tiennent, de proche en proche
10:     test rbx, rbx
        je 20f
        dec rbx
        mov rsi, [r15 + rbx * 8]
        shl rsi, 4
        add rsi, rbp
        mov ecx, [rsi - 16]
        test ecx, ecx
        jle 10b                         # rendu déjà (le bit 31), ou vide
12:     mov rax, [rsi]
        lea rdx, [rax * 4]
        shr rdx, 2
        sub rdx, 0x40000000
        cmp rdx, r12
        jae 13f
        cmp qword ptr [rsi + 8], 0
        jne 13f
        call 80f
13:     add rsi, 16
        dec ecx
        jne 12b
        jmp 10b
        # 4. le balayage : les blocs libres voisins fondus, rangés par taille ; une suite libre au sommet fait redescendre le tas
20:     mov edi, MOTS + 16 * 64
        mov ecx, 130
        xor eax, eax
        rep stosq
        pop rdi                         # l'ADN ?
        push rdi
        xor ecx, ecx
        xor r10d, r10d
        mov r11, -1
21:     cmp rcx, r12
        jae 30f
        mov rsi, rcx
        shl rsi, 4
        mov eax, [rbp + rsi]
        lea rdx, [rcx + 1]
        test eax, eax
        js 23f
        mov r8, rdx
        shr r8, 6
        mov r9, [r14 + r8 * 8]
        bt r9, rdx
        jc 24f
        test edi, edi
        je 22f
        mov r8, rdx
        bts r8, 33
        cmp byte ptr [r8], 1
        je 24f
22:     add r10, rax
23:     cmp r11, -1
        cmove r11, rcx
        jmp 26f
24:     cmp r11, -1
        je 26f
        call 70f
        mov r11, -1
26:     and eax, 0x7FFFFFFF
        lea rcx, [rdx + rax]
        jmp 21b
30:     cmp r11, -1
        je 31f
        add r11, 0x40000000
        mov [MOTS + 16 * 56], r11
31:     mov rax, r10
        jmp 91f
90:     xor eax, eax
91:     add rsp, 8
        pop r15
        pop r14
        pop r13
        pop r12
        pop r11
        pop r10
        pop r9
        pop r8
        pop rbp
        pop rdi
        pop rsi
        pop rdx
        pop rcx
        pop rbx
        ret
        # la suite libre de r11 à rcx (sa fin) : un seul bloc, en tête de la liste de sa taille (0 : plus de 64 mots) ; rsi, r8 et r9 changés
70:     mov rsi, r11
        shl rsi, 4
        add rsi, rbp
        mov r8, rcx
        sub r8, r11
        dec r8
        mov r9, r8
        bts r9, 31
        mov [rsi], r9
        mov qword ptr [rsi + 8], 0
        cmp r8, 64
        jbe 71f
        xor r8d, r8d
71:     shl r8, 4
        mov r9, [r8 + MOTS + 16 * 64]
        mov [rsi + 16], r9
        mov qword ptr [rsi + 24], 0
        lea r9, [r11 + 0x40000001]
        mov [r8 + MOTS + 16 * 64], r9
        ret
        # rax une valeur : l'adresse d'un bloc du tas (à l'étage 0 ou 3), pas encore vu ? vivant, et à suivre ; rdx, r8 et r9 changés
80:     lea rdx, [rax * 4]
        shr rdx, 2
        sub rdx, 0x40000000
        cmp rdx, r12
        jae 81f
        mov r8, rax
        shr r8, 62
        je 82f
        cmp r8d, 3
        jne 81f
82:     mov r8, rdx
        shr r8, 6
        mov r9, [r13 + r8 * 8]
        bt r9, rdx
        jnc 81f
        mov r9, [r14 + r8 * 8]
        bts r9, rdx
        jc 81f
        mov [r14 + r8 * 8], r9
        mov [r15 + rbx * 8], rdx
        inc rbx
81:     ret
# t[i], sur place : rax i (son haut nul), rcx t -> rcx l'adresse de la case (d + i), dans le tas ; froid : hors du tableau, ou t n'est
# pas une poignée du tas ; froid2 : ses données n'y sont pas (rcx leur adresse) ; rdx changé
        .globl case
case:
        movabs rdx, HAUT + 0x40000000
        xor rdx, rcx
        cmp rdx, [LIM]
        jae froid
        mov rdx, rcx
        shl rdx, 4
        cmp rax, [rdx]
        jae froid
        mov rcx, [rdx + 32]
        add rcx, rax
        lea rdx, [rcx - 0x40000000]
        cmp rdx, [LIM]
        jae froid2
# puis : le mot (rax), son haut (rdx)
        .globl case_mot
case_mot:
        shl rcx, 4
        mov rax, [rcx]
        .globl case_haut
case_haut:
        mov rdx, [rcx + 8]
# ou son adresse (rdx:rax)
        .globl case_adresse
case_adresse:
        movabs rax, HAUT
        or rax, rcx
        xor edx, edx
# une lecture de l'étage 3, sur place : rax l'adresse -> rax le mot ; froid : pas dans le tas (rcx l'adresse) ; rcx et rdx changés
        .globl direct
direct:
        mov rcx, rax
        lea rdx, [rax * 4]
        shr rdx, 2
        sub rdx, 0x40000000
        cmp rdx, [LIM]
        jae froid
        shl rcx, 4
        mov rax, [rcx]
# t[i] = v, sur place : rcx l'adresse (de l'étage 3), rdx:rax le mot ; froid : pas dans le tas, ou un mot ADN ; rcx changé
        .globl poser
poser:
        shl rcx, 2
        shr rcx, 2
        sub rcx, 0x40000000
        cmp rcx, [LIM]
        jae 1f
        bts rcx, 33
        cmp byte ptr [rcx], 1
        je 1f
        btr rcx, 33
        add rcx, 0x40000000
        shl rcx, 4
        mov [rcx], rax
        mov [rcx + 8], rdx
        jmp 2f
1:      btr rcx, 33
        add rcx, 0x40000000
        jmp froid
2:
# la même, dans un programme qui ne fixe jamais rien (aucun ADN)
        .globl poser_libre
poser_libre:
        shl rcx, 2
        shr rcx, 2
        lea rcx, [rcx - 0x40000000]
        cmp rcx, [LIM]
        lea rcx, [rcx + 0x40000000]
        jae froid
        shl rcx, 4
        mov [rcx], rax
        mov [rcx + 8], rdx
# une adresse longue (rax) : sa place rcx dans la fenêtre du tas, ou froid ; loin3 : dans celle du compilateur
        .globl loin
loin:
        movabs rcx, HAUT + 0x40000000
        xor rcx, rax
        cmp rcx, [LIM]
        jae froid
        mov rcx, rax
        shl rcx, 4
        .globl loin3
loin3:
        movabs rcx, HAUT + 0x80000000
        xor rcx, rax
        cmp rcx, [LIM3]
        jae froid
        mov rcx, rax
        shl rcx, 4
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
        call c_rbrins
        lea rcx, [rsi + 0x100000]
        cmp rax, rcx
        je 1f
        push rax
        mov edi, RANGEE
        mov ecx, 0x20000
        rep movsq
        pop rsi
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
c_rreserver:
        .byte 0
c_rdonner:
        .byte 0
c_rtaille:
        .byte 0
c_rgrandir:
        .byte 0
