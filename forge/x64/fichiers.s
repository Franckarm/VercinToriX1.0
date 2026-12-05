# 0.859k : les fichiers en code machine (comme les services 1 à 4 de Lugus, lire_car et ecrire_car sur un canal de
# fichier) : Linux (les appels du noyau) et Windows (KERNEL32 : CreateFileW, ReadFile, WriteFile, CloseHandle,
# GetFileSizeEx, VirtualAlloc, VirtualFree). Un fichier lu est chargé en entier (lu caractère par caractère, en
# UTF-8) ; un fichier écrit est gardé et écrit à sa fermeture (en UTF-8 ; « octets: » : un octet par valeur), comme
# Lugus. Les chemins : relatifs au dossier courant.
# Le bloc (dans la mémoire du programme) : son adresse est posée par vtxc128 dans io_bloc (et l'IAT dans io_iat).
#   0 : drapeaux ; 64 + 64 i : le canal i + 2 : genre (0 libre, 1 lu, 2 écrit, 3 octets, 4 octets lus), tampon, longueur, position,
#   capacité ; TPATH (1088) : le chemin en UTF-8, fini par 0 ; WPATH (5184) : en UTF-16 (Windows) ; 13376 + 4096 i :
#   le chemin du canal écrit i.
# Entrées : io_ouvrir (rax : 1 lire, 2 écrire ; le chemin dans TPATH) -> rax le canal ou -1 ; io_lire (rax : le
# canal) -> rax le caractère ou -1 ; io_ecrire (rax : le canal, rcx : la valeur) ; io_fermer (rax) -> 0 ou -1 ;
# io_fin (rax) -> 0 ou 1. Tous les registres gardés sauf rax.
        .intel_syntax noprefix
        .text
        .set TPATH, 1088
        .set WPATH, 5184
        .set CHEMINS, 13376
        .set CAP, 64 * 1024 * 1024
        .set STDIN, 78912               # 0.859m : l'entrée (canal 1) : longueur, position, fin, puis 2048 octets à + 32

        .macro GARDER_TOUT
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
        mov rbp, rsp
        and rsp, -16
        sub rsp, 96
        .endm

        .macro RENDRE_TOUT
        mov rsp, rbp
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
        .endm

        .macro IO s, WIN
        .globl io_ouvrir_\s, io_lire_\s, io_ecrire_\s, io_fermer_\s, io_fin_\s, io_nombre_\s, io_horloge_\s, io_cadence_\s, io_lister_\s, io_page_\s, io_lire_page_\s, io_argument_\s, io_lancer_\s

# r12 : le bloc ; r15 : l'IAT (Windows)
io_debut_\s:
        mov r12, [rip + io_bloc_\s]
        .if \WIN
        mov r15, [rip + io_iat_\s]
        .endif
        ret

# l'entrée du canal rax dans r13 (0 s'il n'est pas un canal de fichier)
io_entree_\s:
        xor r13d, r13d
        sub rax, 2
        cmp rax, 16
        jae 1f
        shl rax, 6
        lea r13, [r12 + 64 + rax]
1:      ret

# un tampon de rcx octets -> rax (0 si refusé)
io_allouer_\s:
        .if \WIN
        mov rdx, rcx
        xor ecx, ecx
        mov r8d, 0x3000
        mov r9d, 4
        sub rsp, 40                     # (appelé : la pile réalignée, l'ombre des 32 octets)
        call [r15 + 8 * 3]
        add rsp, 40
        .else
        mov rsi, rcx
        mov eax, 9
        xor edi, edi
        mov edx, 3
        mov r10d, 0x22
        mov r8, -1
        xor r9d, r9d
        syscall
        cmp rax, -4096
        jb 1f
        xor eax, eax
1:
        .endif
        ret

# le tampon r13 rendu
io_liberer_\s:
        mov rax, [r13 + 8]
        test rax, rax
        jz 1f
        .if \WIN
        mov rcx, rax
        xor edx, edx
        mov r8d, 0x8000
        sub rsp, 40
        call [r15 + 8 * 8]
        add rsp, 40
        .else
        mov rdi, rax
        mov rsi, [r13 + 32]
        mov eax, 11
        syscall
        .endif
1:      ret

        .if \WIN
# le chemin TPATH (UTF-8) en UTF-16 dans WPATH
io_large_\s:
        lea rsi, [r12 + TPATH]
        lea rdi, [r12 + WPATH]
1:      movzx eax, byte ptr [rsi]
        test eax, eax
        jz 9f
        inc rsi
        cmp eax, 0x80
        jb 5f
        mov ecx, eax                    # un octet de tête : le nombre d'octets qui suivent
        and eax, 0x1F
        mov edx, 1
        cmp ecx, 0xE0
        jb 2f
        and eax, 0x0F
        mov edx, 2
        cmp ecx, 0xF0
        jb 2f
        and eax, 0x07
        mov edx, 3
2:      movzx ecx, byte ptr [rsi]
        test ecx, ecx
        jz 9f
        inc rsi
        shl eax, 6
        and ecx, 0x3F
        or eax, ecx
        dec edx
        jnz 2b
        cmp eax, 0x10000
        jb 5f
        sub eax, 0x10000                # une paire de substitution
        mov ecx, eax
        shr ecx, 10
        add ecx, 0xD800
        mov [rdi], cx
        add rdi, 2
        and eax, 0x3FF
        add eax, 0xDC00
5:      mov [rdi], ax
        add rdi, 2
        jmp 1b
9:      mov word ptr [rdi], 0
        ret
        .endif

io_ouvrir_\s:
        GARDER_TOUT
        call io_debut_\s
        mov rbx, rax                    # le mode
        mov ecx, 1                      # le canal : le plus grand ouvert, plus un (au moins 2)
        xor edx, edx
1:      cmp qword ptr [r12 + 64 + rdx], 0
        je 2f
        mov rax, rdx
        shr rax, 6
        add rax, 2
        cmp rax, rcx
        cmovg rcx, rax
2:      add rdx, 64
        cmp rdx, 1024
        jb 1b
        inc rcx
        mov r14, rcx                    # le canal
        mov rax, rcx
        call io_entree_\s
        test r13, r13
        jz 90f
        mov [r13 + 40], rbx             # le mode (3 : des octets lus tels quels, 5 : des octets écrits, 0.859l)
        cmp rbx, 2
        je 20f
        cmp rbx, 5
        je 20f
        # 0.859m : « octets: » à la lecture (le code machine seulement : le runtime de ranger_cube) : des octets lus tels
        # quels (le genre 4), le préfixe retiré du chemin
        lea rsi, [r12 + TPATH]
        mov rcx, [rsi]
        movabs rdx, 0x00FFFFFFFFFFFFFF
        and rcx, rdx
        movabs rdx, 0x003A73746574636F
        cmp rcx, rdx
        jne 65f
        mov qword ptr [r13 + 40], 3
        lea rdi, [r12 + TPATH]
64:     mov al, [rsi + 7]
        mov [rdi], al
        inc rsi
        inc rdi
        test al, al
        jnz 64b
65:
        # lire : le fichier entier
        .if \WIN
        call io_large_\s
        lea rcx, [r12 + WPATH]
        mov edx, 0x80000000
        mov r8d, 1
        xor r9d, r9d
        mov qword ptr [rsp + 32], 3
        mov qword ptr [rsp + 40], 0x80
        mov qword ptr [rsp + 48], 0
        call [r15 + 8 * 4]
        cmp rax, -1
        je 90f
        mov rbx, rax                    # le fichier
        mov rcx, rax
        lea rdx, [rsp + 64]
        call [r15 + 8 * 7]
        mov rsi, [rsp + 64]             # la taille
        .else
        lea rdi, [r12 + TPATH]
        xor esi, esi
        mov eax, 2
        syscall
        test rax, rax
        js 90f
        mov rbx, rax
        mov rdi, rax
        xor esi, esi
        mov edx, 2
        mov eax, 8
        syscall                         # lseek(fd, 0, SEEK_END)
        push rax
        push rax
        mov rdi, rbx
        xor esi, esi
        xor edx, edx
        mov eax, 8
        syscall
        pop rsi
        pop rsi
        test rsi, rsi
        js 91f
        .endif
        mov [r13 + 16], rsi
        mov qword ptr [r13 + 24], 0
        lea rcx, [rsi + 16]
        mov [r13 + 32], rcx
        call io_allouer_\s
        test rax, rax
        jz 91f
        mov [r13 + 8], rax
        xor r14d, r14d                  # lu jusqu'ici (le canal se retrouve depuis r13)
3:      mov rax, [r13 + 16]
        sub rax, r14
        jle 4f
        .if \WIN
        mov rcx, rbx
        mov rdx, [r13 + 8]
        add rdx, r14
        mov r8, rax
        lea r9, [rsp + 72]
        mov qword ptr [rsp + 72], 0
        mov qword ptr [rsp + 32], 0
        call [r15 + 8 * 5]
        test eax, eax
        jz 4f
        mov rax, [rsp + 72]
        test rax, rax
        jz 4f
        .else
        mov rdi, rbx
        mov rsi, [r13 + 8]
        add rsi, r14
        mov rdx, rax
        xor eax, eax
        syscall
        test rax, rax
        jle 4f
        .endif
        add r14, rax
        jmp 3b
4:      mov [r13 + 16], r14             # ce qui a été lu
        .if \WIN
        mov rcx, rbx
        call [r15 + 8 * 6]
        .else
        mov rdi, rbx
        mov eax, 3
        syscall
        .endif
        mov qword ptr [r13], 1
        cmp qword ptr [r13 + 40], 3
        jne 61f
        mov qword ptr [r13], 4          # 0.859l : des octets lus (sauver_bloc, charger_bloc)
61:     mov rax, r13                    # le canal : (r13 - r12 - 64) / 64 + 2
        sub rax, r12
        sub rax, 64
        shr rax, 6
        add rax, 2
        jmp 99f
20:     # écrire : le chemin gardé ; « octets: » : un octet par valeur
        mov qword ptr [r13], 2
        lea rsi, [r12 + TPATH]
        mov rcx, [rsi]
        movabs rdx, 0x00FFFFFFFFFFFFFF
        and rcx, rdx
        movabs rdx, 0x003A73746574636F
        cmp rcx, rdx
        jne 21f
        mov qword ptr [r13], 3
        add rsi, 7
21:     cmp qword ptr [r13 + 40], 5
        jne 63f
        mov qword ptr [r13], 3          # 0.859l : des octets écrits, sans « octets: » (sauver_bloc)
63:     mov rax, r13
        sub rax, r12
        sub rax, 64
        shr rax, 6                      # i
        shl rax, 12
        lea rdi, [r12 + CHEMINS + rax]
        mov ecx, 4095
22:     mov al, [rsi]
        mov [rdi], al
        test al, al
        jz 23f
        inc rsi
        inc rdi
        dec ecx
        jnz 22b
        mov byte ptr [rdi], 0
23:     mov rcx, CAP
        mov [r13 + 32], rcx
        call io_allouer_\s
        test rax, rax
        jz 92f
        mov [r13 + 8], rax
        mov qword ptr [r13 + 16], 0
        mov rax, r14
        jmp 99f
91:     .if \WIN
        mov rcx, rbx
        call [r15 + 8 * 6]
        .else
        mov rdi, rbx
        mov eax, 3
        syscall
        .endif
92:     mov qword ptr [r13], 0
        mov qword ptr [r13 + 8], 0
90:     mov rax, -1
99:     RENDRE_TOUT
        ret

# lire_car : le caractère suivant (UTF-8), -1 à la fin
io_lire_\s:
        GARDER_TOUT
        call io_debut_\s
        cmp rax, 1                      # 0.859m : lire_car(1) : l'entrée du programme (en UTF-8)
        je 80f
        call io_entree_\s
        mov rax, -1
        test r13, r13
        jz 99f
        cmp qword ptr [r13], 4
        je 70f
        cmp qword ptr [r13], 1
        jne 99f
70:     mov rcx, [r13 + 24]
        cmp rcx, [r13 + 16]
        jae 99f
        mov rsi, [r13 + 8]
        movzx eax, byte ptr [rsi + rcx]
        inc rcx
        cmp qword ptr [r13], 4          # des octets : l'octet tel quel
        je 9f
        cmp eax, 0x80
        jb 9f
        mov edx, 1
        mov r8d, eax
        and eax, 0x1F
        cmp r8d, 0xE0
        jb 2f
        and eax, 0x0F
        mov edx, 2
        cmp r8d, 0xF0
        jb 2f
        and eax, 0x07
        mov edx, 3
2:      cmp rcx, [r13 + 16]
        jae 9f
        movzx r8d, byte ptr [rsi + rcx]
        inc rcx
        shl eax, 6
        and r8d, 0x3F
        or eax, r8d
        dec edx
        jnz 2b
9:      mov [r13 + 24], rcx
        jmp 99f
80:     call io_stdin_octet_\s
        cmp rax, -1
        je 99f
        cmp eax, 0x80
        jb 99f
        mov ebx, eax
        mov r14d, 1
        and ebx, 0x1F
        cmp eax, 0xE0
        jb 82f
        and ebx, 0x0F
        mov r14d, 2
        cmp eax, 0xF0
        jb 82f
        and ebx, 0x07
        mov r14d, 3
82:     call io_stdin_octet_\s
        cmp rax, -1
        je 84f
        shl ebx, 6
        and eax, 0x3F
        or ebx, eax
        dec r14d
        jnz 82b
84:     mov eax, ebx
99:     RENDRE_TOUT
        ret

# 0.859m : un octet de l'entrée du programme -> rax (-1 à la fin) ; lue par morceaux de 2048 octets (ce qui est là :
# une ligne tapée, ou la suite d'un tube)
io_stdin_octet_\s:
        mov rcx, [r12 + STDIN + 8]
        cmp rcx, [r12 + STDIN]
        jb 5f
        cmp qword ptr [r12 + STDIN + 16], 0
        jne 8f
        .if \WIN
        sub rsp, 56                     # (appelé : la pile réalignée, l'ombre, le cinquième argument, le compte)
        mov rcx, -10
        call [r15 + 8 * 0]              # GetStdHandle(STD_INPUT_HANDLE)
        mov rcx, rax
        lea rdx, [r12 + STDIN + 32]
        mov r8d, 2048
        mov qword ptr [rsp + 40], 0
        lea r9, [rsp + 40]
        mov qword ptr [rsp + 32], 0
        call [r15 + 8 * 5]              # ReadFile
        mov rdx, [rsp + 40]
        add rsp, 56
        test eax, eax
        jz 7f
        mov rax, rdx
        .else
        xor eax, eax                    # read(0, tampon, 2048)
        xor edi, edi
        lea rsi, [r12 + STDIN + 32]
        mov edx, 2048
        syscall
        .endif
        test rax, rax
        jle 7f
        mov [r12 + STDIN], rax
        xor ecx, ecx
5:      movzx eax, byte ptr [r12 + STDIN + 32 + rcx]
        inc rcx
        mov [r12 + STDIN + 8], rcx
        ret
7:      mov qword ptr [r12 + STDIN + 16], 1
8:      mov rax, -1
        ret

# ecrire_car sur un canal de fichier : le caractère en UTF-8 (« ? » s'il n'en est pas un), ou l'octet
io_ecrire_\s:
        GARDER_TOUT
        call io_debut_\s
        mov rbx, rcx                    # la valeur
        call io_entree_\s
        test r13, r13
        jz 99f
        mov rax, [r13]
        cmp rax, 2
        je 2f
        cmp rax, 3
        jne 99f
        mov rcx, [r13 + 16]             # un octet
        cmp rcx, [r13 + 32]
        jae 99f
        mov rsi, [r13 + 8]
        mov [rsi + rcx], bl
        inc rcx
        mov [r13 + 16], rcx
        jmp 99f
2:      mov ecx, ebx
        call io_utf8_\s
        test edx, edx
        jnz 3f
        mov eax, '?'
        mov edx, 1
3:      mov rcx, [r13 + 16]
        lea r8, [rcx + 4]
        cmp r8, [r13 + 32]
        jae 99f
        mov rsi, [r13 + 8]
        mov [rsi + rcx], eax
        add rcx, rdx
        mov [r13 + 16], rcx
99:     RENDRE_TOUT
        ret

# fermer : un fichier écrit l'est ici (créé ou remplacé) ; le tampon rendu
io_fermer_\s:
        GARDER_TOUT
        call io_debut_\s
        mov r14, rax
        call io_entree_\s
        xor ebx, ebx                    # le résultat
        test r13, r13
        jz 99f
        mov rax, [r13]
        test rax, rax
        jz 99f
        cmp rax, 2
        jb 50f                          # lu : rendu seulement
        cmp rax, 4
        je 50f                          # des octets lus : rendus seulement
        mov rax, r14
        sub rax, 2
        shl rax, 12
        lea rsi, [r12 + CHEMINS + rax]
        lea rdi, [r12 + TPATH]
1:      mov al, [rsi]
        mov [rdi], al
        inc rsi
        inc rdi
        test al, al
        jnz 1b
        .if \WIN
        call io_large_\s
        lea rcx, [r12 + WPATH]
        mov edx, 0x40000000
        xor r8d, r8d
        xor r9d, r9d
        mov qword ptr [rsp + 32], 2
        mov qword ptr [rsp + 40], 0x80
        mov qword ptr [rsp + 48], 0
        call [r15 + 8 * 4]
        cmp rax, -1
        je 40f
        mov r14, rax
        xor esi, esi                    # écrit jusqu'ici
2:      mov r8, [r13 + 16]
        sub r8, rsi
        jle 3f
        mov rcx, r14
        mov rdx, [r13 + 8]
        add rdx, rsi
        lea r9, [rsp + 72]
        mov qword ptr [rsp + 72], 0
        mov qword ptr [rsp + 32], 0
        call [r15 + 8 * 1]
        test eax, eax
        jz 39f
        mov rax, [rsp + 72]
        test rax, rax
        jz 39f
        add rsi, rax
        jmp 2b
39:     mov rbx, -1
3:      mov rcx, r14
        call [r15 + 8 * 6]
        jmp 50f
        .else
        lea rdi, [r12 + TPATH]
        mov esi, 0x241                  # O_WRONLY | O_CREAT | O_TRUNC
        mov edx, 0x1A4                  # 0644
        mov eax, 2
        syscall
        test rax, rax
        js 40f
        mov r14, rax
        xor r9d, r9d
2:      mov rdx, [r13 + 16]
        sub rdx, r9
        jle 3f
        mov rdi, r14
        mov rsi, [r13 + 8]
        add rsi, r9
        mov eax, 1
        syscall
        test rax, rax
        jle 39f
        add r9, rax
        jmp 2b
39:     mov rbx, -1
3:      mov rdi, r14
        mov eax, 3
        syscall
        jmp 50f
        .endif
40:     mov rbx, -1
50:     call io_liberer_\s
        mov qword ptr [r13], 0
        mov qword ptr [r13 + 8], 0
99:     mov rax, rbx
        RENDRE_TOUT
        ret

# fin_de : 0 s'il reste à lire, sinon 1
io_fin_\s:
        GARDER_TOUT
        call io_debut_\s
        call io_entree_\s
        mov eax, 1
        test r13, r13
        jz 99f
        cmp qword ptr [r13], 4
        je 71f
        cmp qword ptr [r13], 1
        jne 99f
71:
        mov rcx, [r13 + 24]
        cmp rcx, [r13 + 16]
        jae 99f
        xor eax, eax
99:     RENDRE_TOUT
        ret

# un caractère (ecx) en UTF-8 : eax les octets, edx leur nombre (0 : pas un caractère)
io_utf8_\s:
        and ecx, 0x1FFFFF
        xor edx, edx
        cmp ecx, 0x10FFFF
        ja 9f
        mov eax, ecx
        and eax, 0xFFFFF800
        cmp eax, 0xD800
        je 9f
        mov eax, ecx
        mov edx, 1
        cmp ecx, 0x80
        jb 8f
        mov r8d, ecx
        and r8d, 0x3F
        or r8d, 0x80
        cmp ecx, 0x800
        jae 1f
        shr ecx, 6
        or ecx, 0xC0
        shl r8d, 8
        or r8d, ecx
        mov eax, r8d
        mov edx, 2
        ret
1:      shl r8d, 8
        mov r9d, ecx
        shr r9d, 6
        and r9d, 0x3F
        or r9d, 0x80
        or r8d, r9d
        cmp ecx, 0x10000
        jae 2f
        shl r8d, 8
        shr ecx, 12
        or ecx, 0xE0
        or r8d, ecx
        mov eax, r8d
        mov edx, 3
        ret
2:      shl r8d, 8
        mov r9d, ecx
        shr r9d, 12
        and r9d, 0x3F
        or r9d, 0x80
        or r8d, r9d
        shl r8d, 8
        shr ecx, 18
        or ecx, 0xF0
        or r8d, ecx
        mov eax, r8d
        mov edx, 4
8:      ret
9:      xor eax, eax
        ret


# entrée() : le nombre suivant de la ligne de commande (les mots qui ne sont pas des nombres sautés, comme Lugus) ;
# rdx:rax (0 quand il n'y en a plus). Linux : argv (rsp au départ, gardé par vtxc128 dans le bloc + 8) ; Windows :
# GetCommandLineA. Le bloc + 16 : le pointeur courant (0 : pas commencé), + 24 : le rang dans argv.
io_nombre_\s:
        GARDER_TOUT
        call io_debut_\s
1:      call io_mot_\s                  # rsi : le mot suivant (fini par un espace ou 0), 0 s'il n'y en a plus
        test rsi, rsi
        jz 8f
        xor eax, eax                    # le nombre (128 bits) dans rdx:rax
        xor edx, edx
        xor ecx, ecx                    # des chiffres vus
2:      movzx ebx, byte ptr [rsi]
        test ebx, ebx
        jz 4f
        cmp ebx, ' '
        je 4f
        cmp ebx, 9
        je 4f
        sub ebx, '0'
        cmp ebx, 9
        ja 1b                           # pas un nombre : le mot suivant
        imul rdx, rdx, 10               # rdx:rax = rdx:rax * 10 + chiffre
        mov r8, rdx
        mov r9d, 10
        mul r9
        add rdx, r8
        add rax, rbx
        adc rdx, 0
        inc ecx
        inc rsi
        jmp 2b
4:      test ecx, ecx
        jz 1b
        jmp 9f
8:      xor eax, eax
        xor edx, edx
9:      mov [rbp + 8 * 11], rdx         # rendu dans rdx (gardé sur la pile par GARDER_TOUT)
        RENDRE_TOUT
        ret

# rsi : le début du mot suivant de la ligne de commande (avancé après), 0 s'il n'y en a plus
io_mot_\s:
        .if \WIN
        mov rsi, [r12 + 16]
        test rsi, rsi
        jnz 3f
        sub rsp, 40
        call [r15 + 8 * 9]              # GetCommandLineA : sauter le nom du programme
        add rsp, 40
        mov rsi, rax
        cmp byte ptr [rsi], '"'
        jne 2f
        inc rsi
1:      mov al, [rsi]
        test al, al
        jz 3f
        inc rsi
        cmp al, '"'
        jne 1b
        jmp 3f
2:      mov al, [rsi]
        test al, al
        jz 3f
        cmp al, ' '
        je 3f
        inc rsi
        jmp 2b
3:      mov al, [rsi]                   # les espaces
        cmp al, ' '
        je 4f
        cmp al, 9
        jne 5f
4:      inc rsi
        jmp 3b
5:      test al, al
        jz 7f
        mov rdi, rsi                    # le mot : jusqu'au prochain espace
6:      mov al, [rdi]
        test al, al
        jz 61f
        cmp al, ' '
        je 61f
        inc rdi
        jmp 6b
61:     mov [r12 + 16], rdi
        ret
7:      mov [r12 + 16], rsi
        xor esi, esi
        ret
        .else
        mov rax, [r12 + 8]              # rsp au départ : argc, argv[0], argv[1]…
        test rax, rax
        jz 7f
        mov rcx, [r12 + 24]
        test rcx, rcx
        jnz 1f
        mov ecx, 1
1:      cmp rcx, [rax]
        jae 7f
        mov rsi, [rax + 8 + 8 * rcx]
        inc rcx
        mov [r12 + 24], rcx
        ret
7:      xor esi, esi
        ret
        .endif

# 0.859l : horloge() (rax 0 : les millisecondes, 1 : les microsecondes) depuis le premier appel, comme Lugus (le
# service 18) ; le bloc + 32, + 40 : la mesure, + 48 : le départ en nanosecondes, plus un (0 : pas encore)
io_horloge_\s:
        GARDER_TOUT
        mov rbx, rax
        call io_debut_\s
        cmp rbx, 2                      # 0.859n : 2 : la date, les secondes depuis 1970 (temps universel)
        jne 20f
        .if \WIN
        lea rcx, [r12 + 32]
        call [r15 + 8 * 16]             # GetSystemTimeAsFileTime (des centaines de nanosecondes depuis 1601)
        mov rax, [r12 + 32]
        mov rcx, 116444736000000000
        sub rax, rcx
        xor edx, edx
        mov rcx, 10000000
        div rcx
        .else
        mov eax, 228                    # clock_gettime(CLOCK_REALTIME, bloc + 32)
        xor edi, edi
        lea rsi, [r12 + 32]
        syscall
        mov rax, [r12 + 32]
        .endif
        jmp 9f
20:
        .if \WIN
        lea rcx, [r12 + 32]
        call [r15 + 8 * 10]             # QueryPerformanceCounter
        lea rcx, [r12 + 40]
        call [r15 + 8 * 11]             # QueryPerformanceFrequency
        mov rax, [r12 + 32]             # les nanosecondes : compte * 10^9 / fréquence (sur 128 bits)
        mov rcx, 1000000000
        mul rcx
        mov rcx, [r12 + 40]
        test rcx, rcx
        jz 7f
        cmp rdx, rcx
        jae 7f
        div rcx
        .else
        mov eax, 228                    # clock_gettime(CLOCK_MONOTONIC, bloc + 32)
        mov edi, 1
        lea rsi, [r12 + 32]
        syscall
        mov rax, [r12 + 32]
        mov rcx, 1000000000
        mul rcx
        add rax, [r12 + 40]
        .endif
        mov rcx, [r12 + 48]
        test rcx, rcx
        jnz 1f
        lea rcx, [rax + 1]
        mov [r12 + 48], rcx
1:      dec rcx
        sub rax, rcx
        xor edx, edx
        mov ecx, 1000
        test rbx, rbx
        jnz 2f
        mov ecx, 1000000
2:      div rcx
        jmp 9f
7:      xor eax, eax
9:      RENDRE_TOUT
        ret

# 0.859l : cadence(ms) : la cadence des images (60 000 au plus), l'ancienne rendue (16 au départ), comme le service 19 ;
# sans fenêtre, rien n'attend. Le bloc + 56 : la cadence, plus un (0 : pas encore posée)
io_cadence_\s:
        GARDER_TOUT
        mov rbx, rax
        call io_debut_\s
        mov rax, [r12 + 56]
        test rax, rax
        jnz 1f
        mov eax, 17
1:      dec rax
        cmp rbx, 60000
        jbe 2f
        mov ebx, 60000
2:      inc rbx
        mov [r12 + 56], rbx
        RENDRE_TOUT
        ret


# 0.859l : lister un dossier (le service 28 de Lugus) : le chemin dans TPATH (vide : « . ») ; ses noms, triés octet par
# octet, un par ligne, un sous-dossier fini par « / », se lisent comme un fichier : rax le canal ; -1 s'il est absent,
# -2 s'il n'est pas un dossier. Un brouillon de 16 Mo : les noms à 8 Mo, leurs adresses à 12 Mo (Linux : les
# entrées du noyau d'abord, à 0).
io_lister_\s:
        GARDER_TOUT
        call io_debut_\s
        cmp byte ptr [r12 + TPATH], 0
        jne 1f
        mov word ptr [r12 + TPATH], 0x2E          # « . »
1:      mov ecx, 1                      # le canal : le plus grand ouvert, plus un (au moins 2)
        xor edx, edx
2:      cmp qword ptr [r12 + 64 + rdx], 0
        je 3f
        mov rax, rdx
        shr rax, 6
        add rax, 2
        cmp rax, rcx
        cmovg rcx, rax
3:      add rdx, 64
        cmp rdx, 1024
        jb 2b
        inc rcx
        mov r14, rcx
        mov rax, rcx
        call io_entree_\s
        mov rbx, -1
        test r13, r13
        jz 99f
        .if \WIN
        call io_large_\s
        lea rcx, [r12 + WPATH]
        call [r15 + 8 * 12]             # GetFileAttributesW
        cmp eax, -1
        je 99f
        mov rbx, -2
        test eax, 0x10
        jz 99f
        .else
        lea rdi, [r12 + TPATH]
        mov esi, 0x90000                # O_RDONLY | O_DIRECTORY | O_CLOEXEC
        xor edx, edx
        mov eax, 2
        syscall
        test rax, rax
        jns 4f
        cmp rax, -2                     # ENOENT : absent
        je 99f
        mov rbx, -2
        jmp 99f
4:      mov [rsp + 80], rax             # le dossier ouvert
        .endif
        mov rcx, 16 * 1024 * 1024
        call io_allouer_\s
        mov rbx, -1
        test rax, rax
        jz 98f
        mov [rsp + 72], rax             # le brouillon
        lea rdi, [rax + 8 * 1024 * 1024]  # les noms
        lea r8, [rax + 12 * 1024 * 1024]  # leurs adresses
        xor r9d, r9d                    # leur nombre
        .if \WIN
        # WPATH + « \* »
        lea rsi, [r12 + WPATH]
5:      cmp word ptr [rsi], 0
        je 6f
        add rsi, 2
        jmp 5b
6:      mov dword ptr [rsi], 0x002A005C
        mov word ptr [rsi + 4], 0
        mov [rsp + 64], rdi
        mov [rsp + 56], r8              # r8 et r9 : volatils pour Windows (0.859m : ils n'étaient pas gardés ici)
        mov [rsp + 48], r9
        lea rcx, [r12 + WPATH]
        mov rdx, [rsp + 72]             # WIN32_FIND_DATAW au début du brouillon
        call [r15 + 8 * 13]             # FindFirstFileW
        mov rdi, [rsp + 64]
        mov r8, [rsp + 56]
        mov r9, [rsp + 48]
        cmp rax, -1
        je 30f
        mov [rsp + 80], rax
10:     mov rsi, [rsp + 72]
        add rsi, 44                     # cFileName
        # « . » et « .. » sautés
        cmp word ptr [rsi], 0x2E
        jne 11f
        cmp word ptr [rsi + 2], 0
        je 19f
        cmp word ptr [rsi + 2], 0x2E
        jne 11f
        cmp word ptr [rsi + 4], 0
        je 19f
11:     mov [r8 + 8 * r9], rdi
        inc r9
12:     movzx eax, word ptr [rsi]       # UTF-16 -> UTF-8
        test eax, eax
        jz 16f
        add rsi, 2
        cmp eax, 0xD800
        jb 13f
        cmp eax, 0xDC00
        jae 13f
        movzx ecx, word ptr [rsi]
        add rsi, 2
        sub eax, 0xD800
        shl eax, 10
        sub ecx, 0xDC00
        add eax, ecx
        add eax, 0x10000
13:     cmp eax, 0x80
        jae 14f
        mov [rdi], al
        inc rdi
        jmp 12b
14:     cmp eax, 0x800
        jae 15f
        mov ecx, eax
        shr ecx, 6
        or ecx, 0xC0
        mov [rdi], cl
        and eax, 0x3F
        or eax, 0x80
        mov [rdi + 1], al
        add rdi, 2
        jmp 12b
15:     cmp eax, 0x10000
        jae 17f
        mov ecx, eax
        shr ecx, 12
        or ecx, 0xE0
        mov [rdi], cl
        mov ecx, eax
        shr ecx, 6
        and ecx, 0x3F
        or ecx, 0x80
        mov [rdi + 1], cl
        and eax, 0x3F
        or eax, 0x80
        mov [rdi + 2], al
        add rdi, 3
        jmp 12b
17:     mov ecx, eax
        shr ecx, 18
        or ecx, 0xF0
        mov [rdi], cl
        mov ecx, eax
        shr ecx, 12
        and ecx, 0x3F
        or ecx, 0x80
        mov [rdi + 1], cl
        mov ecx, eax
        shr ecx, 6
        and ecx, 0x3F
        or ecx, 0x80
        mov [rdi + 2], cl
        and eax, 0x3F
        or eax, 0x80
        mov [rdi + 3], al
        add rdi, 4
        jmp 12b
16:     mov rax, [rsp + 72]
        test dword ptr [rax], 0x10      # FILE_ATTRIBUTE_DIRECTORY
        jz 18f
        mov byte ptr [rdi], 0x2F
        inc rdi
18:     mov byte ptr [rdi], 0
        inc rdi
19:     mov [rsp + 64], rdi
        mov [rsp + 56], r8
        mov [rsp + 48], r9
        mov rcx, [rsp + 80]
        mov rdx, [rsp + 72]
        call [r15 + 8 * 14]             # FindNextFileW
        mov rdi, [rsp + 64]
        mov r8, [rsp + 56]
        mov r9, [rsp + 48]
        test eax, eax
        jnz 10b
        mov [rsp + 64], rdi
        mov [rsp + 56], r8
        mov [rsp + 48], r9
        mov rcx, [rsp + 80]
        call [r15 + 8 * 15]             # FindClose
        mov rdi, [rsp + 64]
        mov r8, [rsp + 56]
        mov r9, [rsp + 48]
30:
        .else
        mov r10, [rsp + 72]             # les entrées du noyau
        xor r11d, r11d                  # leur longueur
20:     mov [rsp + 64], rdi
        mov [rsp + 56], r8
        mov [rsp + 48], r9
        mov [rsp + 40], r10
        mov [rsp + 32], r11
        mov rdi, [rsp + 80]
        lea rsi, [r10 + r11]
        mov edx, 8 * 1024 * 1024 - 65536
        sub rdx, r11
        mov eax, 217                    # getdents64
        syscall
        mov rdi, [rsp + 64]
        mov r8, [rsp + 56]
        mov r9, [rsp + 48]
        mov r10, [rsp + 40]
        mov r11, [rsp + 32]
        test rax, rax
        jle 21f
        add r11, rax
        cmp r11, 8 * 1024 * 1024 - 131072
        jb 20b
21:     xor ecx, ecx                    # chaque entrée : d_ino 8, d_off 8, d_reclen 2, d_type 1, d_name
22:     cmp rcx, r11
        jae 29f
        lea rsi, [r10 + rcx + 19]
        movzx edx, word ptr [r10 + rcx + 16]
        add rcx, rdx
        cmp byte ptr [rsi], 0x2E
        jne 23f
        cmp byte ptr [rsi + 1], 0
        je 22b
        cmp byte ptr [rsi + 1], 0x2E
        jne 23f
        cmp byte ptr [rsi + 2], 0
        je 22b
23:     mov [r8 + 8 * r9], rdi
        inc r9
        movzx edx, byte ptr [rsi - 1]   # d_type
        mov [rsp + 24], rsi
24:     mov al, [rsi]
        test al, al
        jz 25f
        mov [rdi], al
        inc rdi
        inc rsi
        jmp 24b
25:     cmp edx, 4                      # DT_DIR
        je 27f
        cmp edx, 10                     # DT_LNK
        je 26f
        test edx, edx                   # DT_UNKNOWN
        jnz 28f
26:     # fstatat(le dossier, le nom, brouillon, 0) : le lien suivi
        mov [rsp + 64], rdi
        mov [rsp + 56], r8
        mov [rsp + 48], r9
        mov [rsp + 40], r10
        mov [rsp + 32], r11
        mov [rsp + 16], rcx
        mov rdi, [rsp + 80]
        mov rsi, [rsp + 24]
        lea rdx, [r10 + 8 * 1024 * 1024 - 65536]
        xor r10d, r10d
        mov eax, 262
        syscall
        mov rdi, [rsp + 64]
        mov r8, [rsp + 56]
        mov r9, [rsp + 48]
        mov r10, [rsp + 40]
        mov r11, [rsp + 32]
        mov rcx, [rsp + 16]
        test rax, rax
        jnz 28f
        mov eax, [r10 + 8 * 1024 * 1024 - 65536 + 24]   # st_mode
        and eax, 0xF000
        cmp eax, 0x4000
        jne 28f
27:     mov byte ptr [rdi], 0x2F
        inc rdi
28:     mov byte ptr [rdi], 0
        inc rdi
        jmp 22b
29:     mov [rsp + 64], rdi
        mov [rsp + 56], r8
        mov [rsp + 48], r9
        mov rdi, [rsp + 80]
        mov eax, 3
        syscall
        mov rdi, [rsp + 64]
        mov r8, [rsp + 56]
        mov r9, [rsp + 48]
        .endif
        # le tri (par insertion, octet par octet ; un nom qui est le début d'un autre passe avant)
        mov r10d, 1
40:     cmp r10, r9
        jae 49f
        mov r11, [r8 + 8 * r10]
        mov rcx, r10
41:     test rcx, rcx
        jz 45f
        mov rsi, [r8 + 8 * rcx - 8]
        mov rdx, r11
42:     mov al, [rsi]
        mov bl, [rdx]
        cmp al, bl
        jne 43f
        test al, al
        jz 45f
        inc rsi
        inc rdx
        jmp 42b
43:     jb 45f                          # le précédent est plus petit : à sa place
        mov rax, [r8 + 8 * rcx - 8]
        mov [r8 + 8 * rcx], rax
        dec rcx
        jmp 41b
45:     mov [r8 + 8 * rcx], r11
        inc r10
        jmp 40b
49:     # le texte : les noms, un par ligne
        mov rcx, rdi
        sub rcx, [rsp + 72]
        sub rcx, 8 * 1024 * 1024        # les octets des noms (avec leurs 0, qui deviennent des fins de ligne)
        inc rcx
        mov [rsp + 64], r8
        mov [rsp + 56], r9
        mov [rsp + 48], rcx
        call io_allouer_\s
        mov r8, [rsp + 64]
        mov r9, [rsp + 56]
        mov rbx, -1
        test rax, rax
        jz 97f
        mov [r13 + 8], rax
        mov rcx, [rsp + 48]
        mov [r13 + 32], rcx
        mov rdi, rax
        xor ecx, ecx
50:     cmp rcx, r9
        jae 52f
        mov rsi, [r8 + 8 * rcx]
51:     mov al, [rsi]
        inc rsi
        test al, al
        jz 53f
        mov [rdi], al
        inc rdi
        jmp 51b
53:     mov byte ptr [rdi], 10
        inc rdi
        inc rcx
        jmp 50b
52:     sub rdi, [r13 + 8]
        mov [r13 + 16], rdi
        mov qword ptr [r13 + 24], 0
        mov qword ptr [r13 + 40], 1
        mov qword ptr [r13], 1
        mov rbx, r14
97:     # le brouillon rendu
        mov rax, [rsp + 72]
        .if \WIN
        mov rcx, rax
        xor edx, edx
        mov r8d, 0x8000
        call [r15 + 8 * 8]
        .else
        mov rdi, rax
        mov rsi, 16 * 1024 * 1024
        mov eax, 11
        syscall
        .endif
        jmp 99f
98:     .if \WIN
        .else
        mov rdi, [rsp + 80]
        mov eax, 3
        syscall
        .endif
99:     mov rax, rbx
        RENDRE_TOUT
        ret

# 0.859m : une page de Lugus écrite d'un coup sur un canal d'octets (le runtime de ranger_cube) : rax le canal, rcx la
# page (son premier mot ; 0 : une page à zéro), r8 : bit 0 tout complémenté (l'anti-cube), bit 1 les mots et les brins
# retournés ; r9 l'empreinte FNV-1a de 64 bits jusque-là -> rax l'empreinte après les octets écrits. Les 65 536 mots
# (16 octets chacun, le bas d'abord), puis les brins (deux bits chacun, quatre par octet). Sans la place : rien.
io_page_\s:
        GARDER_TOUT
        call io_debut_\s
        mov rbx, rcx
        mov r10, r8
        mov r11, r9
        call io_entree_\s
        mov rax, r11
        test r13, r13
        jz 99f
        cmp qword ptr [r13], 3
        jne 99f
        mov rdi, [r13 + 16]
        lea rcx, [rdi + 1048576 + 16384]
        cmp rcx, [r13 + 32]
        ja 99f
        add rdi, [r13 + 8]
        mov r9, 0x100000001B3
        xor edx, edx
1:      mov rcx, rdx
        test r10, 2
        jz 2f
        mov ecx, 65535
        sub rcx, rdx
2:      xor r14d, r14d
        xor r15d, r15d
        test rbx, rbx
        jz 3f
        shl rcx, 4
        mov r14, [rbx + rcx]
        mov r15, [rbx + rcx + 8]
3:      test r10, 1
        jz 4f
        not r14
        not r15
4:      mov [rdi], r14
        mov [rdi + 8], r15
        add rdi, 16
        mov ecx, 8
5:      movzx r8d, r14b
        xor rax, r8
        imul rax, r9
        shr r14, 8
        dec ecx
        jnz 5b
        mov ecx, 8
6:      movzx r8d, r15b
        xor rax, r8
        imul rax, r9
        shr r15, 8
        dec ecx
        jnz 6b
        inc rdx
        cmp rdx, 65536
        jb 1b
        # les brins : l'octet k porte ceux des mots 4k à 4k + 3 (deux bits chacun, le premier en bas)
        xor edx, edx
7:      xor r14d, r14d
        xor esi, esi
8:      lea rcx, [rsi + 4 * rdx]
        test r10, 2
        jz 9f
        neg rcx
        add rcx, 65535
9:      xor r8d, r8d
        test rbx, rbx
        jz 10f
        movzx r8d, byte ptr [rbx + 1048576 + rcx]
        and r8d, 3
10:     lea ecx, [rsi + rsi]
        shl r8d, cl
        or r14d, r8d
        inc esi
        cmp esi, 4
        jb 8b
        test r10, 1
        jz 11f
        not r14d
11:     mov [rdi], r14b
        inc rdi
        movzx r8d, r14b
        xor rax, r8
        imul rax, r9
        inc rdx
        cmp rdx, 16384
        jb 7b
        add qword ptr [r13 + 16], 1048576 + 16384
99:     RENDRE_TOUT
        ret

# 0.859m : une page lue d'un coup d'un canal d'octets lus (un cube rangé) : rax le canal, rcx la page (son premier mot)
# -> rax 1 (ses 65 536 mots et leurs brins lus), 0 si le fichier finit avant (rien n'est lu)
io_lire_page_\s:
        GARDER_TOUT
        call io_debut_\s
        mov rbx, rcx
        call io_entree_\s
        xor eax, eax
        test r13, r13
        jz 99f
        cmp qword ptr [r13], 4
        jne 99f
        mov rsi, [r13 + 24]
        lea rcx, [rsi + 1048576 + 16384]
        cmp rcx, [r13 + 16]
        ja 99f
        mov [r13 + 24], rcx
        add rsi, [r13 + 8]
        mov rdi, rbx
        mov ecx, 1048576 / 8
        rep movsq
        # les brins : quatre par octet (deux bits chacun, le premier en bas), un octet par mot dans la page
        mov ecx, 16384
1:      movzx eax, byte ptr [rsi]
        inc rsi
        mov edx, 4
2:      mov r8d, eax
        and r8d, 3
        mov [rdi], r8b
        inc rdi
        shr eax, 2
        dec edx
        jnz 2b
        dec ecx
        jnz 1b
        mov eax, 1
99:     RENDRE_TOUT
        ret

# 0.859n : les arguments du programme en texte (les services 37 et 38, comme Lugus) : rax -1 : leur nombre ;
# rax (i << 32) | k : le caractère k de l'argument i (le premier après le programme : 0), -1 après le dernier ou sans
# argument i. Linux : argv, en UTF-8 ; Windows : GetCommandLineA (un mot entre guillemets est un argument), octet par
# octet. Sans toucher à la lecture des nombres (entrée)
# 0.859n : lancer(commande) : la commande (dans TPATH, en UTF-8) lancée par le système (Linux : /bin/sh -c ; Windows :
# cmd /c), attendue ; rend son code de sortie, ou -1 (impossible, ou tuée). Le bloc + 32 : le statut ; + 81000 :
# STARTUPINFOW (104 octets) puis PROCESS_INFORMATION (24) pour Windows.
io_lancer_\s:
        GARDER_TOUT
        call io_debut_\s
        .if \WIN
        lea rdi, [r12 + TPATH]          # « cmd /c » devant : la commande décalée de 7 octets
        xor ecx, ecx
1:      cmp byte ptr [rdi + rcx], 0
        je 2f
        inc rcx
        cmp rcx, 4080
        jb 1b
        jmp 8f
2:      mov al, [rdi + rcx]
        mov [rdi + rcx + 7], al
        dec rcx
        jns 2b
        mov dword ptr [rdi], 0x20646D63         # « cmd »
        mov word ptr [rdi + 4], 0x632F          # « /c »
        mov byte ptr [rdi + 6], 0x20
        call io_large_\s
        lea rdi, [r12 + 81000]          # STARTUPINFOW et PROCESS_INFORMATION à zéro
        xor eax, eax
        mov ecx, 128
        rep stosb
        mov dword ptr [r12 + 81000], 104
        xor ecx, ecx                    # CreateProcessW(0, ligne, 0, 0, 0, 0, 0, 0, &si, &pi)
        lea rdx, [r12 + WPATH]
        xor r8d, r8d
        xor r9d, r9d
        mov qword ptr [rsp + 32], 0
        mov qword ptr [rsp + 40], 0
        mov qword ptr [rsp + 48], 0
        mov qword ptr [rsp + 56], 0
        lea rax, [r12 + 81000]
        mov [rsp + 64], rax
        lea rax, [r12 + 81104]
        mov [rsp + 72], rax
        call [r15 + 8 * 17]             # CreateProcessW
        test eax, eax
        jz 8f
        mov rcx, [r12 + 81104]
        mov edx, -1
        call [r15 + 8 * 18]             # WaitForSingleObject(processus, INFINITE)
        mov rcx, [r12 + 81104]
        lea rdx, [r12 + 32]
        mov dword ptr [r12 + 32], -1
        call [r15 + 8 * 19]             # GetExitCodeProcess
        mov rcx, [r12 + 81112]
        call [r15 + 8 * 6]              # CloseHandle (le fil)
        mov rcx, [r12 + 81104]
        call [r15 + 8 * 6]              # CloseHandle (le processus)
        mov eax, dword ptr [r12 + 32]
        cmp eax, -1
        je 8f
        jmp 9f
        .else
        mov eax, 57                     # fork
        syscall
        test rax, rax
        js 8f
        jnz 5f
        mov rax, [r12 + 8]              # l'enfant : execve("/bin/sh", ["sh", "-c", commande], l'environnement)
        mov rcx, [rax]
        lea rdx, [rax + 8 * rcx + 16]
        sub rsp, 32
        lea rax, [rip + 20f]
        mov [rsp], rax
        lea rax, [rip + 21f]
        mov [rsp + 8], rax
        lea rax, [r12 + TPATH]
        mov [rsp + 16], rax
        mov qword ptr [rsp + 24], 0
        lea rdi, [rip + 22f]
        mov rsi, rsp
        mov eax, 59
        syscall
        mov edi, 127                    # execve a échoué : exit(127)
        mov eax, 60
        syscall
5:      mov rdi, rax                    # le parent : wait4(pid, &statut, 0, 0)
        lea rsi, [r12 + 32]
        xor edx, edx
        xor r10d, r10d
        mov eax, 61
        syscall
        test rax, rax
        js 8f
        mov eax, dword ptr [r12 + 32]
        test eax, 0x7F
        jnz 8f                          # tuée par un signal
        shr eax, 8
        and eax, 0xFF
        jmp 9f
        .endif
8:      mov rax, -1
9:      RENDRE_TOUT
        ret
        .if \WIN
        .else
20:     .asciz "sh"
21:     .asciz "-c"
22:     .asciz "/bin/sh"
        .endif

io_argument_\s:
        GARDER_TOUT
        call io_debut_\s
        mov r13, rax                    # (r8 à r11 : volatils pour Windows)
        .if \WIN
        call [r15 + 8 * 9]              # GetCommandLineA (la pile : alignée par GARDER_TOUT, l'ombre réservée)
        mov rsi, rax
        .endif
        mov r8, r13
        mov r9, r13
        shr r9, 32                      # i
        mov r10d, r13d                  # k
        cmp r8, -1
        jne 1f
        mov r9d, 0x7FFFFFFF             # le nombre : chercher un argument qui n'existe pas
1:
        .if \WIN
        cmp byte ptr [rsi], '"'         # sauter le nom du programme
        jne 3f
        inc rsi
2:      mov al, [rsi]
        test al, al
        jz 10f
        inc rsi
        cmp al, '"'
        jne 2b
        jmp 10f
3:      mov al, [rsi]
        test al, al
        jz 10f
        cmp al, ' '
        je 10f
        inc rsi
        jmp 3b
10:     xor ecx, ecx                    # le rang du mot
11:     mov al, [rsi]                   # les espaces
        cmp al, ' '
        je 12f
        cmp al, 9
        jne 13f
12:     inc rsi
        jmp 11b
13:     test al, al
        jz 30f                          # plus de mot : rcx arguments
        cmp al, '"'
        jne 15f
        inc rsi
        mov rbx, rsi
14:     mov al, [rsi]
        test al, al
        jz 16f
        cmp al, '"'
        je 16f
        inc rsi
        jmp 14b
15:     mov rbx, rsi
17:     mov al, [rsi]
        test al, al
        jz 16f
        cmp al, ' '
        je 16f
        cmp al, 9
        je 16f
        inc rsi
        jmp 17b
16:     mov rdi, rsi                    # le mot : [rbx, rdi)
        cmp byte ptr [rsi], '"'
        jne 18f
        inc rsi
18:     cmp rcx, r9
        je 40f
        inc rcx
        jmp 11b
        .else
        xor ecx, ecx
        mov rax, [r12 + 8]              # rsp au départ : argc, argv[0], argv[1]…
        test rax, rax
        jz 30f
        mov rcx, [rax]
        dec rcx                         # les arguments après le programme
        cmp r9, rcx
        jae 30f
        mov rbx, [rax + 16 + 8 * r9]
        mov rdi, rbx
19:     cmp byte ptr [rdi], 0
        je 40f
        inc rdi
        jmp 19b
        .endif
30:     mov rax, rcx                    # pas d'argument i : leur nombre (rax -1 demandé), sinon -1
        cmp r8, -1
        je 99f
        mov rax, -1
        jmp 99f
40:     xor ecx, ecx                    # le caractère k de [rbx, rdi)
41:     mov rax, -1
        cmp rbx, rdi
        jae 99f
        movzx eax, byte ptr [rbx]
        inc rbx
        .if \WIN
        .else
        cmp eax, 0xC0                   # UTF-8 : les octets de suite
        jb 44f
        mov edx, 1
        and eax, 0x1F
        cmp byte ptr [rbx - 1], 0xE0
        jb 42f
        mov edx, 2
        and eax, 0x0F
        cmp byte ptr [rbx - 1], 0xF0
        jb 42f
        mov edx, 3
        and eax, 0x07
42:     cmp rbx, rdi
        jae 44f
        movzx esi, byte ptr [rbx]
        inc rbx
        shl eax, 6
        and esi, 0x3F
        or eax, esi
        dec edx
        jnz 42b
        .endif
44:     cmp rcx, r10
        je 99f
        inc rcx
        jmp 41b
99:     RENDRE_TOUT
        ret

        .balign 8
io_bloc_\s:
        .quad 0
        .if \WIN
io_iat_\s:
        .quad 0
        .endif
        .endm

        IO l, 0
        IO w, 1
