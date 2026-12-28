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
        .set CAP, 4 * 1024 * 1024       # 0.951 : le tampon d'un fichier écrit double quand il est plein (avant : 64 Mo, et la suite perdue)
        .set V_MASQUE, 95104            # 0.961 : les canaux que l'on guette (un bit chacun) ; + 8 : ce qui réveille le programme ; puis, à + 16 + 64 k, le lecteur du canal k
        .set V_REVEIL, 95112
        .set V_LECT, 95120
        .set STDIN, 78912               # 0.859m : l'entrée (canal 1) : longueur, position, fin, puis 2048 octets à + 32
        .set W_HWND, 256                # 0.859x : l'état de la fenêtre (io_fenetre) ; 0 à 255 : ses fonctions
        .set W_L, 264
        .set W_H, 272
        .set W_BUF, 280
        .set W_BUFN, 288
        .set W_CW, 296
        .set W_CH, 304
        .set W_SOURIS, 312
        .set W_GX, 320
        .set W_GY, 328
        .set W_LX, 336
        .set W_LY, 344
        .set W_LV, 352
        .set W_MOL, 360
        .set W_FERME, 368
        .set W_QH, 376
        .set W_QT, 384
        .set W_DERN, 392
        .set W_HINST, 400
        .set W_FREQ, 408
        .set W_VK, 416                  # 0.891 : la fenêtre est montrée par la chaîne d'images de la carte (plus de dessin)
        .set W_BREF, 424                # 0.955 : les boutons appuyés que le programme n'a pas encore vus (un clic bref ne se perd pas)
        .set W_LU, 432                  # ceux qu'il a vus depuis l'image montrée
        .set W_PRESSE, 440              # 0.956 : le presse-papiers : 1 048 576 caractères de 16 bits, et combien y sont
        .set W_PRN, 448
        .set W_MODS, 456                # la dernière touche lue : Maj 1, Ctrl 2, Alt 4 au moment où elle a été appuyée
        .set W_FILE, 512
        .set W_BAS, 1536
        .set W_MSG, 2048
        .set W_BMI, 2112
        .set W_WC, 2176
        .set W_RECT, 2256
        .set W_CLASSE, 3072             # 0.859z : le nom de la classe et le titre, en UTF-16 alignés (Windows les veut
        .set W_TITRE, 3136              # alignés sur 2 : sinon RegisterClassW refuse, erreur 998)
        .set W_TAILLE, 4096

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
        .globl io_ouvrir_\s, io_lire_\s, io_ecrire_\s, io_fermer_\s, io_fin_\s, io_nombre_\s, io_horloge_\s, io_cadence_\s, io_lister_\s, io_page_\s, io_lire_page_\s, io_argument_\s, io_lancer_\s, io_connecter_\s, io_fenetre_\s, io_fil_\s, io_attendre_\s, io_fil_fin_\s, io_equipe_\s, io_part_\s, io_dormir_\s, io_natif_\s, io_compagnons_\s, io_tour_\s, io_veiller_\s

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
        je 67f
        # 0.869 : « efface: » : le fichier est effacé (0 rendu), -1 s'il ne peut pas l'être
        movabs rdx, 0x003A656361666665
        cmp rcx, rdx
        jne 65f
        mov qword ptr [r13 + 40], 9
        jmp 68f
67:     mov qword ptr [r13 + 40], 3
68:     lea rdi, [r12 + TPATH]
64:     mov al, [rsi + 7]
        mov [rdi], al
        inc rsi
        inc rdi
        test al, al
        jnz 64b
65:     cmp qword ptr [r13 + 40], 9
        jne 69f
        .if \WIN
        call io_large_\s
        lea rcx, [r12 + WPATH]
        mov edx, 0x10000                # DELETE ; FILE_FLAG_DELETE_ON_CLOSE : effacé à sa fermeture
        mov r8d, 7
        xor r9d, r9d
        mov qword ptr [rsp + 32], 3
        mov qword ptr [rsp + 40], 0x4000080
        mov qword ptr [rsp + 48], 0
        call [r15 + 8 * 4]
        cmp rax, -1
        je 90f
        mov rcx, rax
        call [r15 + 8 * 6]
        .else
        lea rdi, [r12 + TPATH]
        mov eax, 87
        syscall
        test rax, rax
        js 90f
        .endif
        xor eax, eax
        jmp 99f
69:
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
        cmp r8, 0x40000000
        jbe 5f
        mov r8d, 0x40000000
5:      lea r9, [rsp + 72]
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
        mov qword ptr [r13 + 24], 0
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
        cmp qword ptr [r13], 6          # 0.859o : une liaison du réseau
        je 60f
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
        jmp 99f
60:     call io_liaison_octet_\s       # 0.859o : une liaison : un caractère en UTF-8, reçu par morceaux
        cmp rax, -1
        je 99f
        cmp eax, 0x80
        jb 99f
        mov ebx, eax
        mov r14d, 1
        and ebx, 0x1F
        cmp eax, 0xE0
        jb 62f
        and ebx, 0x0F
        mov r14d, 2
        cmp eax, 0xF0
        jb 62f
        and ebx, 0x07
        mov r14d, 3
62:     call io_liaison_octet_\s
        cmp rax, -1
        je 64f
        shl ebx, 6
        and eax, 0x3F
        or ebx, eax
        dec r14d
        jnz 62b
64:     mov eax, ebx
99:     RENDRE_TOUT
        ret

# 0.859o : un octet reçu d'une liaison (r13) -> rax (-1 à la fin) ; ce qui attend d'être envoyé part d'abord. La
# liaison : + 8 le tampon (16 384 octets : la réception, puis l'envoi à + 8192), + 16 reçus, + 24 lus, + 32 la taille,
# + 40 la fin vue, + 48 le socket, + 56 à envoyer
io_liaison_octet_\s:
        mov rcx, [r13 + 24]
        cmp rcx, [r13 + 16]
        jb 5f
        cmp qword ptr [r13 + 40], 1
        je 8f
        sub rsp, 8
        call io_liaison_envoyer_\s
        add rsp, 8
        .if \WIN
        lea rax, [r13 + V_LECT + 64]    # 0.961 : (le canal k est à 64 + 64 (k - 2) du bloc, son lecteur à V_LECT + 64 k)
        cmp qword ptr [rax], 0
        je 3f
        call io_moisson_\s
        jmp io_liaison_octet_\s
3:
        sub rsp, 40
        mov rcx, [r13 + 48]
        mov rdx, [r13 + 8]
        mov r8d, 8192
        xor r9d, r9d
        call [r12 + 81200 + 8 * 6]      # recv
        add rsp, 40
        movsxd rax, eax
        .else
        xor eax, eax                    # read(socket, tampon, 8192)
        mov rdi, [r13 + 48]
        mov rsi, [r13 + 8]
        mov edx, 8192
        syscall
        .endif
        test rax, rax
        jle 7f
        mov [r13 + 16], rax
        xor ecx, ecx
5:      mov rsi, [r13 + 8]
        movzx eax, byte ptr [rsi + rcx]
        inc rcx
        mov [r13 + 24], rcx
        ret
7:      mov qword ptr [r13 + 40], 1
8:      mov rax, -1
        ret

# 0.859o : ce qui attend d'être envoyé sur la liaison (r13) part (rbx et r14 gardés)
io_liaison_envoyer_\s:
        push rbx
        push r14
        xor ebx, ebx
        mov r14, [r13 + 56]
1:      cmp rbx, r14
        jae 8f
        .if \WIN
        sub rsp, 40
        mov rcx, [r13 + 48]
        mov rdx, [r13 + 8]
        lea rdx, [rdx + rbx + 8192]
        mov r8, r14
        sub r8, rbx
        xor r9d, r9d
        call [r12 + 81200 + 8 * 5]      # send
        add rsp, 40
        movsxd rax, eax
        .else
        mov rdi, [r13 + 48]             # sendto(socket, …, MSG_NOSIGNAL, 0, 0) : une liaison coupée ne tue pas
        mov rsi, [r13 + 8]
        lea rsi, [rsi + rbx + 8192]
        mov rdx, r14
        sub rdx, rbx
        mov r10d, 0x4000
        xor r8d, r8d
        xor r9d, r9d
        mov eax, 44
        syscall
        .endif
        test rax, rax
        jle 8f
        add rbx, rax
        jmp 1b
8:      mov qword ptr [r13 + 56], 0
        pop r14
        pop rbx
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
        cmp qword ptr [r12 + V_LECT + 64], 0
        je 3f
        lea rax, [r12 + V_LECT + 64]    # 0.961 : un lecteur a commencé : c'est lui que l'on attend
        call io_moisson_\s
        jmp io_stdin_octet_\s
3:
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

# 0.951 : le tampon d'écriture de r13, deux fois plus grand -> r8 : 1, ou 0 (plus de mémoire : fermer le dira) ; rax, rcx et rdx gardés
io_doubler_\s:
        push rax
        push rcx
        push rdx
        mov rcx, [r13 + 32]
        add rcx, rcx
        push rcx
        sub rsp, 8
        call io_allouer_\s
        add rsp, 8
        pop rcx
        test rax, rax
        jz 8f
        push rcx
        push rax
        mov rdi, rax
        mov rsi, [r13 + 8]
        mov rcx, [r13 + 16]
        rep movsb
        call io_liberer_\s
        pop rax
        pop rcx
        mov [r13 + 8], rax
        mov [r13 + 32], rcx
        mov r8d, 1
        jmp 9f
8:      mov qword ptr [r13 + 24], 1
        xor r8d, r8d
9:      pop rdx
        pop rcx
        pop rax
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
        cmp rax, 6
        je 6f
        cmp rax, 3
        jne 99f
        mov rcx, [r13 + 16]             # un octet
        cmp rcx, [r13 + 32]
        jb 4f
        call io_doubler_\s
        test r8d, r8d
        jz 99f
4:      mov rsi, [r13 + 8]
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
        jb 5f
        call io_doubler_\s
        test r8d, r8d
        jz 99f
5:      mov rsi, [r13 + 8]
        mov [rsi + rcx], eax
        add rcx, rdx
        mov [r13 + 16], rcx
        jmp 99f
6:      mov ecx, ebx                    # 0.859o : une liaison : en UTF-8 dans le tampon d'envoi (parti quand plein, à la
        call io_utf8_\s                 # lecture suivante, ou à fermer)
        test edx, edx
        jnz 61f
        mov eax, '?'
        mov edx, 1
61:     cmp qword ptr [r13 + 56], 8188
        jb 62f
        push rax
        push rdx
        call io_liaison_envoyer_\s
        pop rdx
        pop rax
62:     mov rcx, [r13 + 56]
        mov rsi, [r13 + 8]
        mov [rsi + rcx + 8192], eax
        add rcx, rdx
        mov [r13 + 56], rcx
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
        cmp rax, 6
        je 70f
        cmp rax, 2
        jb 50f                          # lu : rendu seulement
        cmp rax, 4
        je 50f                          # des octets lus : rendus seulement
        cmp qword ptr [r13 + 24], 0     # 0.951 : la mémoire a manqué : rien n'est écrit (l'ancien fichier reste), et c'est dit
        jne 40f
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
        cmp r8, 0x40000000              # 0.951 : un milliard d'octets à la fois au plus
        jbe 4f
        mov r8d, 0x40000000
4:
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
        jmp 50f
70:     call io_liaison_envoyer_\s      # 0.859o : une liaison : le reste envoyé, le socket fermé
        .if \WIN
        mov rcx, [r13 + 48]
        call [r12 + 81200 + 8 * 7]      # closesocket
        lea rax, [r13 + V_LECT + 64]    # 0.961 : son lecteur, s'il en a un en route, finit d'abord (sa prise fermée, il revient aussitôt)
        cmp qword ptr [rax], 0
        je 71f
        call io_moisson_\s
71:     mov qword ptr [r13 + 40], 0
        .else
        mov rdi, [r13 + 48]
        mov eax, 3
        syscall
        .endif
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
        cmp qword ptr [r13], 6
        je 72f
        cmp qword ptr [r13], 4
        je 71f
        cmp qword ptr [r13], 1
        jne 99f
71:
        mov rcx, [r13 + 24]
        cmp rcx, [r13 + 16]
        jae 99f
        xor eax, eax
        jmp 99f
72:     call io_liaison_octet_\s       # 0.859o : une liaison : un octet attendu, puis remis
        cmp rax, -1
        mov eax, 1
        je 99f
        dec qword ptr [r13 + 24]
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
        lea rdi, [r12 + TPATH]          # « cmd /s /c " » devant, « " » derrière (0.859o : cmd retire ces deux
        xor ecx, ecx                    # guillemets-là seulement : ceux de la commande restent)
1:      cmp byte ptr [rdi + rcx], 0
        je 2f
        inc rcx
        cmp rcx, 4080
        jb 1b
        jmp 8f
2:      mov word ptr [rdi + rcx + 11], 0x0022   # le guillemet de la fin, puis 0
        dec rcx
        js 4f
3:      mov al, [rdi + rcx]
        mov [rdi + rcx + 11], al
        dec rcx
        jns 3b
4:      mov dword ptr [rdi], 0x20646D63         # « cmd »
        mov dword ptr [rdi + 4], 0x2F20732F     # « /s / »
        mov word ptr [rdi + 8], 0x2063          # « c »
        mov byte ptr [rdi + 10], 0x22           # « " »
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
        mov rax, gs:[0x60]              # 0.863 : un programme à fenêtre (PEB : sous-système 2) lance sans ouvrir de console
        cmp dword ptr [rax + 0x128], 2
        jne 6f
        mov qword ptr [rsp + 40], 0x08000000    # CREATE_NO_WINDOW
6:      mov qword ptr [rsp + 48], 0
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

# 0.859o : connecter("hôte:port") (dans TPATH) : une liaison TCP, un canal (le genre 6) ; -1 si impossible. L'hôte :
# une adresse IPv4 écrite, « localhost », ou un nom demandé au DNS (Linux : le serveur de /etc/resolv.conf, en UDP ;
# Windows : getaddrinfo de ws2_32.dll, chargée au premier appel)
io_connecter_\s:
        GARDER_TOUT
        call io_debut_\s
        mov ecx, 1                      # le canal : le plus grand ouvert, plus un (comme ouvrir)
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
        mov r14, rcx
        mov rax, rcx
        call io_entree_\s
        test r13, r13
        jz 90f
        lea rsi, [r12 + TPATH]          # le dernier « : » : le port après
        xor ebx, ebx
3:      mov al, [rsi]
        test al, al
        jz 4f
        cmp al, ':'
        cmove rbx, rsi
        inc rsi
        jmp 3b
4:      test rbx, rbx
        jz 90f
        mov byte ptr [rbx], 0
        inc rbx                         # rbx : le port écrit
        mov ecx, 16384
        call io_allouer_\s
        test rax, rax
        jz 90f
        mov [r13 + 8], rax
        mov qword ptr [r13 + 32], 16384
        .if \WIN
        call io_ws_\s
        test rax, rax
        jz 91f
        lea rdi, [r12 + 81700]          # les indices : AF_INET, SOCK_STREAM, IPPROTO_TCP
        xor eax, eax
        mov ecx, 48
        rep stosb
        mov dword ptr [r12 + 81704], 2
        mov dword ptr [r12 + 81708], 1
        mov dword ptr [r12 + 81712], 6
        lea rcx, [r12 + TPATH]
        mov rdx, rbx
        lea r8, [r12 + 81700]
        lea r9, [r12 + 81760]
        call [r12 + 81200 + 8 * 1]      # getaddrinfo
        test eax, eax
        jnz 91f
        mov ecx, 2
        mov edx, 1
        mov r8d, 6
        call [r12 + 81200 + 8 * 3]      # socket
        cmp rax, -1
        je 92f
        mov [rsp + 80], rax
        mov rcx, rax
        mov rax, [r12 + 81760]
        mov rdx, [rax + 32]             # ai_addr
        mov r8d, [rax + 16]             # ai_addrlen
        call [r12 + 81200 + 8 * 4]      # connect
        mov [rsp + 88], rax
        mov rcx, [r12 + 81760]
        call [r12 + 81200 + 8 * 2]      # freeaddrinfo
        cmp dword ptr [rsp + 88], 0
        je 6f
        mov rcx, [rsp + 80]
        call [r12 + 81200 + 8 * 7]      # closesocket
        jmp 91f
92:     mov rcx, [r12 + 81760]
        call [r12 + 81200 + 8 * 2]
        jmp 91f
        .else
        xor r8d, r8d                    # le port
5:      movzx eax, byte ptr [rbx]
        test eax, eax
        jz 51f
        sub eax, '0'
        cmp eax, 9
        ja 91f
        imul r8d, r8d, 10
        add r8d, eax
        inc rbx
        jmp 5b
51:     mov [rsp + 88], r8
        lea rsi, [r12 + TPATH]
        call io_ipv4_\s
        cmp byte ptr [rsi], 0
        jne 52f
        cmp rax, -1
        jne 54f
52:     lea rsi, [r12 + TPATH]          # « localhost »
        lea rdi, [rip + 30f]
53:     mov al, [rsi]
        cmp al, [rdi]
        jne 55f
        inc rsi
        inc rdi
        test al, al
        jnz 53b
        mov eax, 0x0100007F
        jmp 54f
55:     call io_dns_\s
        cmp rax, -1
        je 91f
54:     mov [rsp + 72], eax             # l'adresse
        mov edi, 2                      # socket(AF_INET, SOCK_STREAM, 0)
        mov esi, 1
        xor edx, edx
        mov eax, 41
        syscall
        test rax, rax
        js 91f
        mov [rsp + 80], rax
        mov word ptr [rsp + 48], 2      # sockaddr_in : la famille, le port (octets du réseau), l'adresse
        mov rax, [rsp + 88]
        xchg al, ah
        mov [rsp + 50], ax
        mov eax, [rsp + 72]
        mov [rsp + 52], eax
        mov qword ptr [rsp + 56], 0
        mov rdi, [rsp + 80]
        lea rsi, [rsp + 48]
        mov edx, 16
        mov eax, 42                     # connect
        syscall
        test rax, rax
        jns 6f
        mov rdi, [rsp + 80]
        mov eax, 3
        syscall
        jmp 91f
        .endif
6:      mov rax, [rsp + 80]
        mov [r13 + 48], rax
        mov qword ptr [r13 + 16], 0
        mov qword ptr [r13 + 24], 0
        mov qword ptr [r13 + 40], 0
        mov qword ptr [r13 + 56], 0
        mov qword ptr [r13], 6
        mov rax, r14
        jmp 99f
91:     call io_liberer_\s
        mov qword ptr [r13 + 8], 0
90:     mov rax, -1
99:     RENDRE_TOUT
        ret
        .if \WIN
        .else
30:     .asciz "localhost"
        .endif

        .if \WIN
# 0.859o : ws2_32.dll chargée et démarrée une fois (ses fonctions au bloc + 81200) -> rax 0 si impossible
io_ws_\s:
        cmp qword ptr [r12 + 81200], 0
        jne 8f
        push rbx
        push r14
        sub rsp, 40
        xor ecx, ecx
1:      mov rax, [r15 + 8 * rcx + 8 * 45]   # 0.865 : ws2_32, dans la table d'import à partir de la place 45
        test rax, rax
        jz 7f
        mov [r12 + 81200 + 8 * rcx], rax
        inc ecx
        cmp ecx, 8
        jb 1b
        mov ecx, 0x0202
        lea rdx, [r12 + 81264]
        call [r12 + 81200]              # WSAStartup
        test eax, eax
        jnz 7f
        add rsp, 40
        pop r14
        pop rbx
8:      mov eax, 1
        ret
7:      mov qword ptr [r12 + 81200], 0
        add rsp, 40
        pop r14
        pop rbx
        xor eax, eax
        ret
        .else
# 0.859o : une adresse IPv4 écrite (rsi : « a.b.c.d ») -> eax (les octets du réseau), rax -1 sinon ; rsi après elle
io_ipv4_\s:
        xor edx, edx                    # l'adresse
        xor ecx, ecx                    # les nombres lus
1:      xor r8d, r8d
        xor r9d, r9d                    # des chiffres
2:      movzx eax, byte ptr [rsi]
        sub eax, '0'
        cmp eax, 9
        ja 3f
        imul r8d, r8d, 10
        add r8d, eax
        inc r9d
        inc rsi
        cmp r8d, 255
        ja 9f
        jmp 2b
3:      test r9d, r9d
        jz 9f
        shl r8d, cl
        shl r8d, cl
        shl r8d, cl
        shl r8d, cl
        shl r8d, cl
        shl r8d, cl
        shl r8d, cl
        shl r8d, cl
        or edx, r8d
        add ecx, 1
        cmp ecx, 4
        je 8f
        cmp byte ptr [rsi], '.'
        jne 9f
        inc rsi
        jmp 1b
8:      mov eax, edx
        ret
9:      mov rax, -1
        ret

# 0.859o : le nom TPATH demandé au DNS (en UDP, au premier « nameserver » de /etc/resolv.conf) -> eax l'adresse
# (la première réponse A), rax -1 sinon. Le tampon de la liaison (r13 + 8) sert : le fichier, la question (+ 8192), la
# réponse (+ 12288)
io_dns_\s:
        push rbx
        push r14
        push r15
        mov r15, [r13 + 8]
        lea rdi, [rip + 40f]            # /etc/resolv.conf
        xor esi, esi
        mov eax, 2
        syscall
        test rax, rax
        js 90f
        mov rbx, rax
        xor eax, eax
        mov rdi, rbx
        mov rsi, r15
        mov edx, 4095
        syscall
        push rax
        mov rdi, rbx
        mov eax, 3
        syscall
        pop rcx
        test rcx, rcx
        jle 90f
        mov byte ptr [r15 + rcx], 0
        xor ecx, ecx                    # « nameserver » au début d'une ligne
1:      lea rsi, [r15 + rcx]
        test rcx, rcx
        jz 2f
        cmp byte ptr [rsi - 1], 10
        jne 4f
2:      lea rdi, [rip + 41f]
3:      mov al, [rdi]
        test al, al
        jz 5f
        cmp al, [rsi]
        jne 4f
        inc rsi
        inc rdi
        jmp 3b
4:      cmp byte ptr [r15 + rcx], 0
        je 90f
        inc rcx
        jmp 1b
5:      mov al, [rsi]
        cmp al, ' '
        je 6f
        cmp al, 9
        jne 7f
6:      inc rsi
        jmp 5b
7:      call io_ipv4_\s
        cmp rax, -1
        je 4b
        mov r14d, eax                   # le serveur
        lea rdi, [r15 + 8192]           # la question : l'en-tête
        mov dword ptr [rdi], 0x00017456 # le numéro, RD
        mov dword ptr [rdi + 4], 0x00000100
        mov dword ptr [rdi + 8], 0
        lea rdx, [rdi + 12]             # la longueur du morceau
        lea rdi, [rdi + 13]
        lea rsi, [r12 + TPATH]
        xor ecx, ecx
10:     mov al, [rsi]
        test al, al
        jz 12f
        cmp al, '.'
        je 11f
        mov [rdi], al
        inc rdi
        inc rsi
        inc ecx
        cmp ecx, 63
        ja 90f
        jmp 10b
11:     mov [rdx], cl
        mov rdx, rdi
        inc rdi
        inc rsi
        xor ecx, ecx
        jmp 10b
12:     mov [rdx], cl
        mov byte ptr [rdi], 0
        mov dword ptr [rdi + 1], 0x01000100     # le type A, la classe IN
        lea rbx, [rdi + 5]
        sub rbx, r15
        sub rbx, 8192                   # la longueur de la question
        mov edi, 2                      # socket(AF_INET, SOCK_DGRAM, 0)
        mov esi, 2
        xor edx, edx
        mov eax, 41
        syscall
        test rax, rax
        js 90f
        push rax
        push rax
        mov qword ptr [r15 + 16300], 3  # SO_RCVTIMEO : 3 secondes
        mov qword ptr [r15 + 16308], 0
        mov rdi, rax
        mov esi, 1
        mov edx, 20
        lea r10, [r15 + 16300]
        mov r8d, 16
        mov eax, 54
        syscall
        mov word ptr [r15 + 16320], 2   # le serveur, port 53
        mov word ptr [r15 + 16322], 0x3500
        mov [r15 + 16324], r14d
        mov qword ptr [r15 + 16328], 0
        mov rdi, [rsp]
        lea rsi, [r15 + 8192]
        mov rdx, rbx
        xor r10d, r10d
        lea r8, [r15 + 16320]
        mov r9d, 16
        mov eax, 44                     # sendto
        syscall
        mov rdi, [rsp]
        lea rsi, [r15 + 12288]
        mov edx, 4000
        xor r10d, r10d
        xor r8d, r8d
        xor r9d, r9d
        mov eax, 45                     # recvfrom
        syscall
        mov rbx, rax
        pop rdi
        pop rdi
        mov eax, 3
        syscall
        cmp rbx, 12
        jl 90f
        lea rsi, [r15 + 12288]          # la réponse
        movzx r14d, word ptr [rsi + 6]
        xchg r14b, r14b
        rol r14w, 8                     # le nombre de réponses
        mov ecx, 12
        call 50f                        # la question sautée
        add ecx, 4
20:     test r14d, r14d
        jz 90f
        call 50f
        lea rax, [rcx + 10]
        cmp rax, rbx
        ja 90f
        movzx eax, word ptr [rsi + rcx]
        movzx edx, word ptr [rsi + rcx + 8]
        rol dx, 8
        add ecx, 10
        cmp eax, 0x0100                 # le type A, sur 4 octets
        jne 21f
        cmp edx, 4
        jne 21f
        mov eax, [rsi + rcx]
        jmp 91f
21:     add ecx, edx
        dec r14d
        jmp 20b
50:     cmp rcx, rbx                    # un nom sauté (rsi + rcx)
        jae 52f
        movzx eax, byte ptr [rsi + rcx]
        test eax, eax
        jz 51f
        mov edx, eax
        and edx, 0xC0
        cmp edx, 0xC0
        je 53f
        lea rcx, [rcx + rax + 1]
        jmp 50b
51:     inc ecx
        ret
53:     add ecx, 2
        ret
52:     mov rcx, rbx
        ret
90:     mov rax, -1
91:     pop r15
        pop r14
        pop rbx
        ret
40:     .asciz "/etc/resolv.conf"
41:     .asciz "nameserver"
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
1:      cmp r9d, 0x40000000             # 0.864 : i = 0x40000000 + n : la variable n de l'environnement (« NOM=valeur »)
        jb 60f
        cmp r9d, 0x50000000
        jae 60f
        sub r9d, 0x40000000
        .if \WIN
        mov rsi, gs:[0x60]              # le PEB, les paramètres du processus, l'environnement (UTF-16, fini par un vide)
        mov rsi, [rsi + 0x20]
        mov rsi, [rsi + 0x80]
61:     cmp word ptr [rsi], 0
        je 65f
        test r9d, r9d
        jz 63f
62:     movzx eax, word ptr [rsi]
        add rsi, 2
        test eax, eax
        jnz 62b
        dec r9d
        jmp 61b
63:     movzx eax, word ptr [rsi]
        test eax, eax
        jz 65f
        test r10d, r10d
        jz 99f
        dec r10d
        add rsi, 2
        jmp 63b
        .else
        mov rax, [r12 + 8]
        test rax, rax
        jz 65f
        mov rcx, [rax]
        lea rax, [rax + 8 * rcx + 16]
61:     mov rbx, [rax]
        test rbx, rbx
        jz 65f
        test r9d, r9d
        jz 62f
        dec r9d
        add rax, 8
        jmp 61b
62:     mov rdi, rbx
63:     cmp byte ptr [rdi], 0
        je 40f
        inc rdi
        jmp 63b
        .endif
65:     mov rax, -1
        jmp 99f
60:
        .if \WIN
        cmp r9d, -1                     # 0.860 : i = 0xFFFFFFFF : le programme lui-même (son premier mot)
        jne 5f
        cmp byte ptr [rsi], '"'
        jne 7f
        inc rsi
        mov rbx, rsi
6:      mov al, [rsi]
        test al, al
        jz 8f
        cmp al, '"'
        je 8f
        inc rsi
        jmp 6b
7:      mov rbx, rsi
9:      mov al, [rsi]
        test al, al
        jz 8f
        cmp al, ' '
        je 8f
        inc rsi
        jmp 9b
8:      mov rdi, rsi
        jmp 40f
5:      cmp byte ptr [rsi], '"'         # sauter le nom du programme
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
        cmp r9d, -1                     # 0.860 : le programme lui-même (argv[0])
        jne 20f
        mov rbx, [rax + 8]
        mov rdi, rbx
21:     cmp byte ptr [rdi], 0
        je 40f
        inc rdi
        jmp 21b
20:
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


# 0.859x : la fenêtre (Windows : user32, gdi32, chargées à la première image) : rax l'opération, rcx l'argument
# -> rax ; tous les registres gardés sauf rax. 1 : ouvrir (rcx = l | h << 32) -> 1, 0 si impossible ; 2 : un point
# (rcx = i << 32 | 0xRRGGBB) ; 12 : présenter (la cadence, l'image, les messages) -> 1 si la fenêtre a été fermée ;
# 16 souris, 17 touche, 20 molette, 21 appuyee(rcx), 23 le glissement (comme hote.rs). L'état : un bloc de
# W_TAILLE octets (son adresse au bloc + 81864 ; + 81872 : 1 si la fenêtre est impossible). Linux : 0 (à venir).
io_fenetre_\s:
        .if \WIN
        cmp eax, 2
        jne 5f
        push rdx
        push rcx
        mov rdx, [rip + io_bloc_\s]
        mov rdx, [rdx + 81864]
        test rdx, rdx
        jz 4f
        mov rax, rcx
        shr rax, 32
        cmp rax, [rdx + W_BUFN]
        jae 4f
        mov rdx, [rdx + W_BUF]
        mov [rdx + 4 * rax], ecx
4:      pop rcx
        pop rdx
        xor eax, eax
        ret
5:      GARDER_TOUT
        mov rbx, rax
        mov r14, rcx
        call io_debut_\s
        mov r13, [r12 + 81864]
        mov [r12 + 81888], rbx         # 0.859z : l'opération en cours (ouvrir 1, titre 4)
        cmp rbx, 1
        je 10f
        cmp rbx, 4
        je 10f
        cmp rbx, 3                      # 0.859y : l'état (100 ouverte, sinon l'étape qui a échoué + 256 × l'erreur)
        jne 6f
        mov rax, [r12 + 81872]
        jmp 91f
6:      test r13, r13
        jz 90f
        cmp qword ptr [r13 + W_HWND], 0
        je 90f
        cmp rbx, 59
        je 65f
        cmp rbx, 60
        je 67f
        call io_wpompe_\s
        cmp rbx, 12
        je 20f
        cmp rbx, 16
        je 30f
        cmp rbx, 17
        je 31f
        cmp rbx, 20
        je 32f
        cmp rbx, 21
        je 33f
        cmp rbx, 23
        je 34f
        jmp 90f
# 0.956 : le presse-papiers. 59 : 0 : le lire (rend combien de caractères de 16 bits), k : le k-ième ; 60 : -2 : en commencer un, un caractère, -1 : le poser
65:     test r14, r14
        jnz 66f
        cmp qword ptr [r13 + W_PRESSE], 0
        jne 55f
        mov ecx, 2097152
        call io_allouer_\s
        test rax, rax
        jz 90f
        mov [r13 + W_PRESSE], rax
55:
        mov rcx, [r13 + W_HWND]
        call [r15 + 8 * 99]             # OpenClipboard
        test eax, eax
        jz 90f
        mov qword ptr [r13 + W_PRN], 0
        mov ecx, 13                     # CF_UNICODETEXT
        call [r15 + 8 * 102]            # GetClipboardData
        test rax, rax
        jz 54f
        mov rsi, rax
        mov rcx, rax
        call [r15 + 8 * 106]            # GlobalLock
        test rax, rax
        jz 54f
        mov rdi, [r13 + W_PRESSE]
        xor ecx, ecx
52:     movzx edx, word ptr [rax + 2 * rcx]
        test edx, edx
        jz 53f
        mov [rdi + 2 * rcx], dx
        inc ecx
        cmp ecx, 1048575
        jb 52b
53:     mov [r13 + W_PRN], rcx
        mov rcx, rsi
        call [r15 + 8 * 107]            # GlobalUnlock
54:     call [r15 + 8 * 103]            # CloseClipboard
        mov rax, [r13 + W_PRN]
        jmp 91f
66:     cmp r14, [r13 + W_PRN]
        ja 90f
        mov rcx, [r13 + W_PRESSE]
        movzx eax, word ptr [rcx + 2 * r14 - 2]
        jmp 91f
67:     cmp qword ptr [r13 + W_PRESSE], 0
        jne 56f
        mov ecx, 2097152
        call io_allouer_\s
        test rax, rax
        jz 90f
        mov [r13 + W_PRESSE], rax
56:     cmp r14, -1
        je 57f
        cmp r14, -2
        jne 58f
        mov qword ptr [r13 + W_PRN], 0
        jmp 18f
58:     mov rcx, [r13 + W_PRN]
        cmp rcx, 1048575
        jae 90f
        mov rdx, [r13 + W_PRESSE]
        mov word ptr [rdx + 2 * rcx], r14w
        inc qword ptr [r13 + W_PRN]
        jmp 18f
57:
        mov ecx, 2                      # GMEM_MOVEABLE
        mov rdx, [r13 + W_PRN]
        lea rdx, [2 * rdx + 2]
        call [r15 + 8 * 105]            # GlobalAlloc
        test rax, rax
        jz 90f
        mov rsi, rax
        mov rcx, rax
        call [r15 + 8 * 106]            # GlobalLock
        test rax, rax
        jz 90f
        mov rdi, [r13 + W_PRESSE]
        mov r8, [r13 + W_PRN]
        xor ecx, ecx
51:     cmp rcx, r8
        jae 50f
        movzx edx, word ptr [rdi + 2 * rcx]
        mov [rax + 2 * rcx], dx
        inc rcx
        jmp 51b
50:     mov word ptr [rax + 2 * rcx], 0
        mov rcx, rsi
        call [r15 + 8 * 107]            # GlobalUnlock
        mov rcx, [r13 + W_HWND]
        call [r15 + 8 * 99]             # OpenClipboard
        test eax, eax
        jz 90f
        call [r15 + 8 * 100]            # EmptyClipboard
        mov ecx, 13
        mov rdx, rsi
        call [r15 + 8 * 101]            # SetClipboardData
        call [r15 + 8 * 103]            # CloseClipboard
        jmp 18f
# ouvrir : la première fois, les bibliothèques et la classe
10:     test r13, r13
        jnz 76f
        cmp qword ptr [r12 + 81872], 0
        jne 90f
        mov qword ptr [r12 + 81880], 1  # 0.859y : l'étape en cours (dite si elle échoue)
        mov ecx, W_TAILLE
        call io_allouer_\s
        test rax, rax
        jz 19f
        mov r13, rax
        mov [r12 + 81864], rax
        mov esi, 25
        mov qword ptr [r12 + 81880], 2
        xor edi, edi
        mov ebx, 13
        call io_wcharger_\s
        test eax, eax
        jz 19f
        mov esi, 40
        mov qword ptr [r12 + 81880], 3
        mov edi, 13
        mov ebx, 1
        call io_wcharger_\s
        test eax, eax
        jz 19f
        mov esi, 20
        mov qword ptr [r12 + 81880], 4
        mov edi, 14
        mov ebx, 3
        call io_wcharger_\s
        test eax, eax
        jz 19f
        mov esi, 43            # winmm : timeBeginPeriod(1), pour que Sleep tienne la cadence (sans : tant pis)
        mov edi, 17
        mov ebx, 1
        call io_wcharger_\s
        test eax, eax
        jz 12f
        mov ecx, 1
        call [r13 + 8 * 17]
12:     mov esi, 38            # 0.859z : SetWindowTextW (le titre)
        mov edi, 18
        mov ebx, 1
        call io_wcharger_\s
        mov esi, 41        # 0.863 : SetStretchBltMode (une fenêtre réduite reste lisible)
        mov edi, 19
        mov ebx, 1
        call io_wcharger_\s
        lea rsi, [rip + 68f]            # le nom de la classe et le titre par défaut, recopiés alignés
        lea rdi, [r13 + W_CLASSE]
        mov ecx, 32
        call 72f
        lea rsi, [rip + 69f]
        lea rdi, [r13 + W_TITRE]
        mov ecx, 256
        call 72f
        xor ecx, ecx
        call [r13 + 8 * 14]             # GetModuleHandleW(0)
        mov [r13 + W_HINST], rax
        mov dword ptr [r13 + W_WC], 3   # CS_HREDRAW | CS_VREDRAW
        lea rax, [rip + io_wproc_\s]
        mov [r13 + W_WC + 8], rax
        mov rax, [r13 + W_HINST]
        mov [r13 + W_WC + 24], rax
        xor ecx, ecx
        mov edx, 32512                  # IDC_ARROW
        call [r13 + 8 * 9]
        mov [r13 + W_WC + 40], rax
        lea rax, [r13 + W_CLASSE]
        mov [r13 + W_WC + 64], rax
        mov qword ptr [r12 + 81880], 5
        lea rcx, [r13 + W_WC]
        call [r13 + 8 * 0]              # RegisterClassW
        test eax, eax
        jz 19f
        mov dword ptr [r13 + W_BMI], 40
        mov word ptr [r13 + W_BMI + 12], 1
        mov word ptr [r13 + W_BMI + 14], 32
76:     cmp qword ptr [r12 + 81888], 4
        je 70f
        jmp 11f
# 0.859z : le titre (le texte dans TPATH, en UTF-8) : recopié en UTF-16, posé si la fenêtre est ouverte
70:     call io_large_\s
        lea rsi, [r12 + WPATH]
        lea rdi, [r13 + W_TITRE]
        mov ecx, 256
        call 72f
        mov rcx, [r13 + W_HWND]
        test rcx, rcx
        jz 18f
        cmp qword ptr [r13 + 8 * 18], 0
        je 18f
        lea rdx, [r13 + W_TITRE]
        call [r13 + 8 * 18]             # SetWindowTextW
        jmp 18f
# des caractères UTF-16 de rsi vers rdi, ecx au plus (le dernier : 0)
72:     dec ecx
73:     test ecx, ecx
        jz 74f
        movzx eax, word ptr [rsi]
        test eax, eax
        jz 74f
        mov [rdi], ax
        add rsi, 2
        add rdi, 2
        dec ecx
        jmp 73b
74:     mov word ptr [rdi], 0
        ret
19:     mov rax, [r12 + 81880]          # l'étape, et l'erreur de Windows (GetLastError, si chargée)
        test r13, r13
        jz 17f
        mov rcx, [r13 + 8 * 16]
        test rcx, rcx
        jz 17f
        call rcx                        # (la pile : alignée, 96 octets en dessous par GARDER_TOUT)
        mov ecx, eax
        mov rax, [r12 + 81880]
        shl rcx, 8
        or rax, rcx
17:     mov [r12 + 81872], rax
        mov qword ptr [r12 + 81864], 0
        jmp 90f
# la taille de l'image (au plus 4096 × 4096), le tampon des points, la fenêtre
11:     mov eax, r14d
        mov rdx, r14
        shr rdx, 32
        cmp r14, 2
        jne 61f
        mov qword ptr [r13 + W_FERME], 0        # 2 : la fermeture demandée est refusée, la fenêtre reste
        jmp 90f
61:     cmp r14, 1
        jne 79f
        mov rax, [r13 + W_MODS]         # 0.956 : 1 : les touches Maj, Ctrl, Alt de la dernière touche lue
        jmp 91f
79:     test eax, eax
        jnz 77f
        mov eax, [r13 + W_CW]           # 0.955 : 0 : la taille de la fenêtre, telle qu'on l'a tirée (la largeur, la hauteur au-dessus de 32 bits)
        mov edx, [r13 + W_CH]           # (pas encore de fenêtre : 0)
        shl rdx, 32
        or rax, rdx
        jmp 91f
77:
        test edx, edx
        jz 90f
        cmp eax, 4096
        ja 90f
        cmp edx, 4096
        ja 90f
        mov [r13 + W_L], rax
        mov [r13 + W_H], rdx
        mov [r13 + W_BMI + 4], eax
        neg edx
        mov [r13 + W_BMI + 8], edx      # de haut en bas
        neg edx
        imul rax, rdx
        cmp rax, [r13 + W_BUFN]
        jbe 13f
        mov rsi, rax
        lea rcx, [rax * 4]
        call io_allouer_\s
        test rax, rax
        jz 90f
        mov rdi, rax
        mov rcx, [r13 + W_BUF]
        test rcx, rcx
        jz 14f
        xor edx, edx
        mov r8d, 0x8000
        call [r15 + 8 * 8]              # VirtualFree
14:     mov [r13 + W_BUF], rdi
        mov [r13 + W_BUFN], rsi
13:     cmp qword ptr [r13 + W_HWND], 0
        jne 18f
        mov rax, [r13 + W_L]            # l'échelle : la plus grande (au plus 8) qui tient dans 1280 × 800
        mov rdx, [r13 + W_H]
        mov ecx, 1
15:     lea r8, [rcx + 1]
        cmp r8, 8
        ja 16f
        mov r9, rax
        imul r9, r8
        cmp r9, 1280
        ja 16f
        mov r9, rdx
        imul r9, r8
        cmp r9, 800
        ja 16f
        mov rcx, r8
        jmp 15b
16:     imul rax, rcx
        imul rdx, rcx
        mov [r13 + W_CW], rax
        mov [r13 + W_CH], rdx
        mov dword ptr [r13 + W_RECT], 0
        mov dword ptr [r13 + W_RECT + 4], 0
        mov [r13 + W_RECT + 8], eax
        mov [r13 + W_RECT + 12], edx
        lea rcx, [r13 + W_RECT]
        mov edx, 0x00CF0000             # WS_OVERLAPPEDWINDOW
        xor r8d, r8d
        call [r13 + 8 * 8]              # AdjustWindowRect
        mov eax, [r13 + W_RECT + 8]
        sub eax, [r13 + W_RECT]
        mov [rsp + 48], rax
        mov eax, [r13 + W_RECT + 12]
        sub eax, [r13 + W_RECT + 4]
        mov [rsp + 56], rax
        mov eax, 0x80000000             # CW_USEDEFAULT
        mov [rsp + 32], rax
        mov [rsp + 40], rax
        xor eax, eax
        mov [rsp + 64], rax
        mov [rsp + 72], rax
        mov [rsp + 88], rax
        mov rax, [r13 + W_HINST]
        mov [rsp + 80], rax
        xor ecx, ecx
        lea rdx, [r13 + W_CLASSE]
        lea r8, [r13 + W_TITRE]
        mov r9d, 0x10CF0000             # WS_OVERLAPPEDWINDOW | WS_VISIBLE
        mov qword ptr [r12 + 81880], 6
        call [r13 + 8 * 1]              # CreateWindowExW
        test rax, rax
        jz 19b
        mov [r13 + W_HWND], rax
        mov qword ptr [r12 + 81872], 100
        mov rcx, rax
        call [r13 + 8 * 12]             # SetForegroundWindow : le clavier va à la fenêtre
18:     mov eax, 1
        jmp 91f
# présenter : attendre la cadence (le bloc + 56, comme io_cadence), montrer l'image
20:     call io_wus_\s
        mov rcx, [r13 + W_DERN]
        test rcx, rcx
        jz 22f
        mov rdx, rax
        sub rdx, rcx
        mov r8, [r12 + 56]
        test r8, r8
        jnz 21f
        mov r8d, 17
21:     dec r8
        imul r8, r8, 1000
        cmp rdx, r8
        jae 22f
        sub r8, rdx
        mov rax, r8
        xor edx, edx
        mov ecx, 1000
        div rcx
        mov rcx, rax
        call [r13 + 8 * 15]             # Sleep
        call io_wus_\s
22:     mov [r13 + W_DERN], rax
        call io_wblit_\s
        mov rax, [r13 + W_LU]
        not rax
        and [r13 + W_BREF], rax
        mov qword ptr [r13 + W_LU], 0
        mov rax, [r13 + W_FERME]
        jmp 91f
30:     mov rax, [r13 + W_BREF]         # 0.955 : un bouton appuyé puis relâché entre deux lectures se voit quand même, une image
        or [r13 + W_LU], rax
        or rax, [r13 + W_SOURIS]
        jmp 91f
31:     mov rax, [r13 + W_QH]
        cmp rax, [r13 + W_QT]
        je 90f
        mov rcx, rax
        and ecx, 63
        mov rdx, [r13 + W_FILE + 8 * rcx]
        inc rax
        mov [r13 + W_QH], rax
        mov eax, edx
        shr rdx, 32
        mov [r13 + W_MODS], rdx
        jmp 91f
32:     mov rax, [r13 + W_MOL]          # les crans (120 par cran) ; le reste attend
        cqo
        mov ecx, 120
        idiv rcx
        mov [r13 + W_MOL], rdx
        jmp 91f
33:     mov rax, r14                    # appuyee : le code Windows de la touche (hote.rs : code_windows)
        cmp rax, 65536
        jb 35f
        sub rax, 65536
        cmp rax, 256
        jae 90f
        jmp 39f
35:     cmp rax, 'a'
        jb 36f
        cmp rax, 'z'
        ja 90f
        sub eax, 32
        jmp 39f
36:     cmp rax, 'A'
        jb 37f
        cmp rax, 'Z'
        jbe 39f
        jmp 90f
37:     cmp rax, '0'
        jb 38f
        cmp rax, '9'
        jbe 39f
        jmp 90f
38:     cmp eax, ' '
        je 39f
        cmp eax, 27
        je 39f
        cmp eax, 9
        je 39f
        cmp eax, 8
        je 39f
        cmp eax, 13
        je 39f
        cmp eax, 10
        jne 90f
        mov eax, 13
39:     movzx eax, byte ptr [r13 + W_BAS + rax]
        jmp 91f
34:     mov rax, [r13 + W_GX]
        mov rdx, [r13 + W_GY]
        xor ecx, ecx
        mov [r13 + W_GX], rcx
        mov [r13 + W_GY], rcx
        mov rcx, -32768
        cmp rax, rcx
        cmovl rax, rcx
        cmp rdx, rcx
        cmovl rdx, rcx
        mov ecx, 32767
        cmp rax, rcx
        cmovg rax, rcx
        cmp rdx, rcx
        cmovg rdx, rcx
        movzx eax, ax
        movzx edx, dx
        shl edx, 16
        or eax, edx
        jmp 91f
90:     xor eax, eax
91:     RENDRE_TOUT
        ret
        .balign 2
68:     .short 86, 116, 120, 70, 101, 110, 101, 116, 114, 101, 0
69:     .short 86, 101, 114, 99, 105, 110, 116, 111, 114, 105, 120, 0

# 0.865 : ebx fonctions de la table d'import, à partir de la place esi, rangées à partir de l'état + 8 * edi -> eax 1, 0 si
# l'une manque ; r13 : l'état ; rsi, rdi, rbx perdus
io_wcharger_\s:
1:      mov rax, [r15 + 8 * rsi]
        test rax, rax
        jz 8f
        mov [r13 + 8 * rdi], rax
        inc esi
        inc edi
        dec ebx
        jnz 1b
        mov eax, 1
        ret
8:      xor eax, eax
        ret

# les microsecondes (QueryPerformanceCounter) -> rax ; r13 : l'état
io_wus_\s:
        sub rsp, 40
        cmp qword ptr [r13 + W_FREQ], 0
        jne 1f
        lea rcx, [r13 + W_FREQ]
        call [r15 + 8 * 11]
1:      lea rcx, [rsp + 32]
        call [r15 + 8 * 10]
        mov rax, [rsp + 32]
        mov rcx, 1000000
        mul rcx
        mov rcx, [r13 + W_FREQ]
        test rcx, rcx
        jz 2f
        cmp rdx, rcx
        jae 2f
        div rcx
2:      add rsp, 40
        ret

# les messages en attente, traités (sans attendre) ; r13 : l'état
io_wpompe_\s:
        sub rsp, 56
1:      lea rcx, [r13 + W_MSG]
        xor edx, edx
        xor r8d, r8d
        xor r9d, r9d
        mov qword ptr [rsp + 32], 1     # PM_REMOVE
        call [r13 + 8 * 3]              # PeekMessageW
        test eax, eax
        jz 2f
        lea rcx, [r13 + W_MSG]
        call [r13 + 8 * 4]              # TranslateMessage
        lea rcx, [r13 + W_MSG]
        call [r13 + 8 * 5]              # DispatchMessageW
        jmp 1b
2:      add rsp, 56
        ret

# l'image (W_L × W_H points de 32 bits) étirée sur la fenêtre ; r13 : l'état
io_wblit_\s:
        push rbx
        sub rsp, 112
        cmp qword ptr [r13 + W_VK], 0
        jne 9f
        cmp qword ptr [r13 + W_BUF], 0
        je 9f
        mov rcx, [r13 + W_HWND]
        call [r13 + 8 * 6]              # GetDC
        test rax, rax
        jz 9f
        mov rbx, rax
        mov rax, [r13 + 8 * 19]         # 0.863 : HALFTONE si la fenêtre n'a pas la taille de l'image
        test rax, rax
        jz 2f
        mov rcx, [r13 + W_CW]
        cmp rcx, [r13 + W_L]
        je 2f
        mov rcx, rbx
        mov edx, 4
        call rax
2:      mov rcx, rbx
        xor edx, edx
        xor r8d, r8d
        mov r9, [r13 + W_CW]
        mov rax, [r13 + W_CH]
        mov [rsp + 32], rax
        xor eax, eax
        mov [rsp + 40], rax
        mov [rsp + 48], rax
        mov [rsp + 88], rax             # DIB_RGB_COLORS
        mov rax, [r13 + W_L]
        mov [rsp + 56], rax
        mov rax, [r13 + W_H]
        mov [rsp + 64], rax
        mov rax, [r13 + W_BUF]
        mov [rsp + 72], rax
        lea rax, [r13 + W_BMI]
        mov [rsp + 80], rax
        mov eax, 0x00CC0020             # SRCCOPY
        mov [rsp + 96], rax
        call [r13 + 8 * 13]             # StretchDIBits
        mov rcx, [r13 + W_HWND]
        mov rdx, rbx
        call [r13 + 8 * 7]              # ReleaseDC
9:      add rsp, 112
        pop rbx
        ret

# la procédure de la fenêtre (appelée par Windows : rcx la fenêtre, edx le message, r8, r9)
io_wproc_\s:
        push rbx
        push rsi
        push rdi
        push r12
        push r13
        sub rsp, 32
        mov rbx, [rip + io_bloc_\s]
        mov rbx, [rbx + 81864]
        mov rsi, rcx
        mov edi, edx
        test rbx, rbx
        jz 98f
        cmp edi, 0x10                   # WM_CLOSE : la fenêtre reste, presenter rend 1
        je 10f
        cmp edi, 2                      # WM_DESTROY
        je 10f
        cmp edi, 5                      # WM_SIZE
        je 11f
        cmp edi, 0x14                   # WM_ERASEBKGND : rien (l'image couvre tout)
        je 12f
        cmp edi, 0x0F                   # WM_PAINT
        je 13f
        cmp edi, 8                      # WM_KILLFOCUS : tout relâché
        je 14f
        cmp edi, 0x100                  # WM_KEYDOWN, WM_SYSKEYDOWN
        je 20f
        cmp edi, 0x104
        je 20f
        cmp edi, 0x101                  # WM_KEYUP, WM_SYSKEYUP
        je 21f
        cmp edi, 0x105
        je 21f
        cmp edi, 0x102                  # WM_CHAR
        je 22f
        cmp edi, 0x20A                  # WM_MOUSEWHEEL
        je 30f
        cmp edi, 0x200                  # la souris (WM_MOUSEMOVE … WM_MBUTTONDBLCLK)
        jb 80f
        cmp edi, 0x209
        jbe 40f
        jmp 80f
10:     mov qword ptr [rbx + W_FERME], 1
        jmp 98f
11:     movzx eax, r9w
        mov [rbx + W_CW], rax
        mov rax, r9
        shr eax, 16
        movzx eax, ax
        mov [rbx + W_CH], rax
        jmp 80f
12:     mov eax, 1
        jmp 99f
13:     mov rcx, rsi
        mov edx, edi
        call [rbx + 8 * 2]              # DefWindowProcW (la fenêtre validée)
        mov r13, rbx
        call io_wblit_\s
        jmp 98f
14:     xor eax, eax
        xor ecx, ecx
15:     mov [rbx + W_BAS + 8 * rcx], rax
        inc ecx
        cmp ecx, 32
        jb 15b
        and qword ptr [rbx + W_SOURIS], ~(7 << 24)
        jmp 80f
20:     mov eax, r8d
        and eax, 0xFFFF
        cmp eax, 256
        jae 80f
        mov byte ptr [rbx + W_BAS + rax], 1
        cmp eax, 33                     # flèches, pages, début, fin, insertion, suppression, F1 … F12 : 65536 + code
        jb 80f
        cmp eax, 40
        jbe 25f
        cmp eax, 45
        je 25f
        cmp eax, 46
        je 25f
        cmp eax, 112
        jb 80f
        cmp eax, 123
        ja 80f
25:     add eax, 65536
        call 50f
        jmp 80f
21:     mov eax, r8d
        and eax, 0xFFFF
        cmp eax, 256
        jae 80f
        mov byte ptr [rbx + W_BAS + rax], 0
        jmp 80f
22:     mov eax, r8d                    # les caractères, Ctrl+lettre (1 à 26), Échap
        and eax, 0xFFFF
        cmp eax, 32
        jae 23f
        cmp eax, 1
        jb 98f
        cmp eax, 27
        ja 98f
23:     cmp eax, 0xD800
        jb 24f
        cmp eax, 0xDFFF
        jbe 98f
24:     call 50f
        jmp 98f
30:     mov rax, r8
        shr rax, 16
        movsx rax, ax
        add [rbx + W_MOL], rax
        jmp 98f
40:     movsx rax, r9w                  # x, y dans la fenêtre (signés : hors d'elle quand elle tient la souris)
        mov rdx, r9
        shr rdx, 16
        movsx rdx, dx
        cmp qword ptr [rbx + W_LV], 0
        je 41f
        mov rcx, rax
        sub rcx, [rbx + W_LX]
        add [rbx + W_GX], rcx
        mov rcx, rdx
        sub rcx, [rbx + W_LY]
        add [rbx + W_GY], rcx
41:     mov [rbx + W_LX], rax
        mov [rbx + W_LY], rdx
        mov qword ptr [rbx + W_LV], 1
        mov r10, rax
        mov r11, rdx
        mov rcx, [rbx + W_CW]
        test rcx, rcx
        jz 48f
        cmp qword ptr [rbx + W_CH], 0
        je 48f
        cmp qword ptr [rbx + W_L], 0
        je 48f
        mov rax, r10                    # en points de l'image (arrondi vers le bas)
        imul rax, [rbx + W_L]
        cqo
        idiv rcx
        test rdx, rdx
        jns 42f
        dec rax
42:     mov r10, rax
        mov rax, r11
        imul rax, [rbx + W_H]
        cqo
        idiv qword ptr [rbx + W_CH]
        test rdx, rdx
        jns 43f
        dec rax
43:     mov r11, rax
        xor ecx, ecx                    # dedans
        test r10, r10
        js 44f
        test r11, r11
        js 44f
        cmp r10, [rbx + W_L]
        jge 44f
        cmp r11, [rbx + W_H]
        jge 44f
        mov ecx, 1
44:     xor eax, eax
        test r10, r10
        cmovs r10, rax
        test r11, r11
        cmovs r11, rax
        mov rax, [rbx + W_L]
        dec rax
        cmp r10, rax
        cmovg r10, rax
        mov rax, [rbx + W_H]
        dec rax
        cmp r11, rax
        cmovg r11, rax
        mov rax, r8                     # les boutons : gauche 1, droit 2, milieu 4
        and eax, 3
        mov rdx, r8
        shr edx, 2
        and edx, 4
        or eax, edx
        shl eax, 24
        shl ecx, 27
        or eax, ecx
        mov rdx, r11
        shl edx, 12
        or eax, edx
        or eax, r10d
        mov [rbx + W_SOURIS], rax
48:     mov eax, 1 << 24
        cmp edi, 0x201                  # un bouton appuyé : la fenêtre tient la souris ; tous relâchés : elle la rend
        je 45f
        add eax, eax
        cmp edi, 0x204
        je 45f
        add eax, eax
        cmp edi, 0x207
        je 45f
        cmp edi, 0x202
        je 46f
        cmp edi, 0x205
        je 46f
        cmp edi, 0x208
        je 46f
        jmp 98f
45:     or [rbx + W_BREF], rax
        mov rcx, rsi
        call [rbx + 8 * 10]             # SetCapture
        jmp 98f
46:     test r8d, 0x13
        jnz 98f
        call [rbx + 8 * 11]             # ReleaseCapture
        jmp 98f
# une touche dans la file (eax) ; 64 au plus, les suivantes perdues
50:     mov rcx, [rbx + W_QT]
        mov rdx, rcx
        sub rdx, [rbx + W_QH]
        cmp rdx, 64
        jae 51f
        mov edx, eax
        movzx eax, byte ptr [rbx + W_BAS + 18]
        shl eax, 1
        movzx r8d, byte ptr [rbx + W_BAS + 17]
        or eax, r8d
        shl eax, 1
        movzx r8d, byte ptr [rbx + W_BAS + 16]
        or eax, r8d
        shl rax, 32
        or rax, rdx
        mov rdx, rcx
        and edx, 63
        mov [rbx + W_FILE + 8 * rdx], rax
        inc rcx
        mov [rbx + W_QT], rcx
51:     ret
80:     mov rcx, rsi
        mov edx, edi
        call [rbx + 8 * 2]              # DefWindowProcW
        jmp 99f
98:     xor eax, eax
99:     add rsp, 32
        pop r13
        pop r12
        pop rdi
        pop rsi
        pop rbx
        ret
        .else
# 0.860 : Linux : la fenêtre par le protocole X11 lui-même (une socket vers /tmp/.X11-unix/X<n>, sans libX11) : la
# connexion (le cookie MIT-MAGIC-COOKIE-1 de ~/.Xauthority ou $XAUTHORITY), la fenêtre, son contexte graphique,
# WM_DELETE_WINDOW, la table des touches ; l'image envoyée par bandes (PutImage, ZPixmap 32 bits) ; les événements lus
# sans attendre. Les mêmes opérations que Windows (1 ouvrir, 2 un point, 3 l'état, 4 le titre, 12, 16, 17, 20, 21, 23)
# et le même état (W_*), plus X_* (au-delà de 4096 octets). Pas d'agrandissement : l'image à sa taille.
        .set X_SOCK, 4096
        .set X_BASE, 4104
        .set X_ROOT, 4112
        .set X_DEPTH, 4120
        .set X_GC, 4136
        .set X_WMDEL, 4144
        .set X_WMPROT, 4152
        .set X_KMIN, 4160
        .set X_KPER, 4168
        .set X_KMAX, 4176
        .set X_MAXREQ, 4184
        .set X_TS, 4192
        .set X_EV, 4224
        .set X_REQ, 8192
        .set X_KEYS, 16384
        .set X_TAILLE, 65536
        cmp eax, 2
        jne 5f
        push rdx
        push rcx
        mov rdx, [rip + io_bloc_\s]
        mov rdx, [rdx + 81864]
        test rdx, rdx
        jz 4f
        mov rax, rcx
        shr rax, 32
        cmp rax, [rdx + W_BUFN]
        jae 4f
        mov rdx, [rdx + W_BUF]
        mov [rdx + 4 * rax], ecx
4:      pop rcx
        pop rdx
        xor eax, eax
        ret
5:      GARDER_TOUT
        mov rbx, rax
        mov r14, rcx
        call io_debut_\s
        mov r13, [r12 + 81864]
        mov [r12 + 81888], rbx
        cmp rbx, 1
        je 10f
        cmp rbx, 4
        je 10f
        cmp rbx, 3
        jne 6f
        mov rax, [r12 + 81872]
        jmp 91f
6:      test r13, r13
        jz 90f
        cmp qword ptr [r13 + W_HWND], 0
        je 90f
        cmp rbx, 59
        je 65f
        cmp rbx, 60
        je 67f
        call io_xpompe_\s
        cmp rbx, 12
        je 20f
        cmp rbx, 16
        je 30f
        cmp rbx, 17
        je 31f
        cmp rbx, 20
        je 32f
        cmp rbx, 21
        je 33f
        cmp rbx, 23
        je 34f
        jmp 90f
# 0.956 : le presse-papiers. 59 : 0 : le lire (rend combien de caractères de 16 bits), k : le k-ième ; 60 : -2 : en commencer un, un caractère, -1 : le poser
65:     test r14, r14
        jnz 66f
        cmp qword ptr [r13 + W_PRESSE], 0
        jne 55f
        mov ecx, 2097152
        call io_allouer_\s
        test rax, rax
        jz 90f
        mov [r13 + W_PRESSE], rax
55:
        mov rax, [r13 + W_PRN]
        jmp 91f
66:     cmp r14, [r13 + W_PRN]
        ja 90f
        mov rcx, [r13 + W_PRESSE]
        movzx eax, word ptr [rcx + 2 * r14 - 2]
        jmp 91f
67:     cmp qword ptr [r13 + W_PRESSE], 0
        jne 56f
        mov ecx, 2097152
        call io_allouer_\s
        test rax, rax
        jz 90f
        mov [r13 + W_PRESSE], rax
56:     cmp r14, -1
        je 57f
        cmp r14, -2
        jne 58f
        mov qword ptr [r13 + W_PRN], 0
        jmp 18f
58:     mov rcx, [r13 + W_PRN]
        cmp rcx, 1048575
        jae 90f
        mov rdx, [r13 + W_PRESSE]
        mov word ptr [rdx + 2 * rcx], r14w
        inc qword ptr [r13 + W_PRN]
        jmp 18f
57:
        jmp 18f
# la première fois : la connexion au serveur X
10:     test r13, r13
        jnz 76f
        cmp qword ptr [r12 + 81872], 0
        jne 90f
        mov qword ptr [r12 + 81880], 1
        mov ecx, X_TAILLE
        call io_allouer_\s
        test rax, rax
        jz 19f
        mov r13, rax
        mov [r12 + 81864], rax
        mov qword ptr [r12 + 81880], 2
        call io_xconnecter_\s
        test eax, eax
        jz 19f
        mov dword ptr [r13 + W_TITRE], 0x63726556    # « Vercintorix » par défaut
        mov dword ptr [r13 + W_TITRE + 4], 0x6F746E69
        mov dword ptr [r13 + W_TITRE + 8], 0x00786972
76:     cmp qword ptr [r12 + 81888], 4
        je 70f
        jmp 11f
19:     mov rax, [r12 + 81880]
        mov [r12 + 81872], rax
        mov qword ptr [r12 + 81864], 0
        jmp 90f
# le titre : TPATH (UTF-8) recopié ; posé si la fenêtre est ouverte
70:     lea rsi, [r12 + TPATH]
        lea rdi, [r13 + W_TITRE]
        mov ecx, 500
71:     mov al, [rsi]
        mov [rdi], al
        test al, al
        jz 72f
        inc rsi
        inc rdi
        dec ecx
        jnz 71b
        mov byte ptr [rdi], 0
72:     cmp qword ptr [r13 + W_HWND], 0
        je 18f
        call io_xtitre_\s
        jmp 18f
# la taille de l'image, le tampon, la fenêtre
11:     mov eax, r14d
        mov rdx, r14
        shr rdx, 32
        cmp r14, 2
        jne 61f
        mov qword ptr [r13 + W_FERME], 0        # 2 : la fermeture demandée est refusée, la fenêtre reste
        jmp 90f
61:     cmp r14, 1
        jne 79f
        mov rax, [r13 + W_MODS]         # 0.956 : 1 : les touches Maj, Ctrl, Alt de la dernière touche lue
        jmp 91f
79:     test eax, eax
        jnz 77f
        mov eax, [r13 + W_CW]           # 0.955 : 0 : la taille de la fenêtre, telle qu'on l'a tirée (la largeur, la hauteur au-dessus de 32 bits)
        mov edx, [r13 + W_CH]           # (pas encore de fenêtre : 0)
        shl rdx, 32
        or rax, rdx
        jmp 91f
77:
        test edx, edx
        jz 90f
        cmp eax, 4096
        ja 90f
        cmp edx, 4096
        ja 90f
        mov [r13 + W_L], rax
        mov [r13 + W_H], rdx
        cmp qword ptr [r13 + W_HWND], 0  # 0.955 : la fenêtre ouverte garde la taille qu'on lui a donnée en la tirant
        jne 78f
        mov [r13 + W_CW], rax
        mov [r13 + W_CH], rdx
78:     imul rax, rdx
        cmp rax, [r13 + W_BUFN]
        jbe 13f
        lea rcx, [rax * 4]
        call io_allouer_\s              # (rsi n'y survit pas : la taille se recompte. Avant la 0.956, elle était dite quatre fois trop grande)
        test rax, rax
        jz 90f
        mov rdi, [r13 + W_BUF]
        mov rsi, [r13 + W_BUFN]
        mov [r13 + W_BUF], rax
        mov rax, [r13 + W_L]
        imul rax, [r13 + W_H]
        mov [r13 + W_BUFN], rax
        test rdi, rdi
        jz 13f
        shl rsi, 2
        mov eax, 11                     # munmap : l'ancien tampon
        syscall
13:     cmp qword ptr [r13 + W_HWND], 0
        jne 18f
        mov qword ptr [r12 + 81880], 6
        call io_xfenetre_\s
        test eax, eax
        jz 19b
        mov qword ptr [r12 + 81872], 100
18:     mov eax, 1
        jmp 91f
# présenter : la cadence, l'image
20:     call io_xus_\s
        mov rcx, [r13 + W_DERN]
        test rcx, rcx
        jz 22f
        mov rdx, rax
        sub rdx, rcx
        mov r8, [r12 + 56]
        test r8, r8
        jnz 21f
        mov r8d, 17
21:     dec r8
        imul r8, r8, 1000
        cmp rdx, r8
        jae 22f
        sub r8, rdx                     # nanosleep(attente)
        mov rax, r8
        xor edx, edx
        mov ecx, 1000000
        div rcx
        mov [r13 + X_TS + 16], rax
        imul rdx, rdx, 1000
        mov [r13 + X_TS + 24], rdx
        mov eax, 35
        lea rdi, [r13 + X_TS + 16]
        xor esi, esi
        syscall
        call io_xus_\s
22:     mov [r13 + W_DERN], rax
        call io_ximage_\s
        mov rax, [r13 + W_LU]
        not rax
        and [r13 + W_BREF], rax
        mov qword ptr [r13 + W_LU], 0
        mov rax, [r13 + W_FERME]
        jmp 91f
30:     mov rax, [r13 + W_BREF]         # 0.955 : un bouton appuyé puis relâché entre deux lectures se voit quand même, une image
        or [r13 + W_LU], rax
        or rax, [r13 + W_SOURIS]
        jmp 91f
31:     mov rax, [r13 + W_QH]
        cmp rax, [r13 + W_QT]
        je 90f
        mov rcx, rax
        and ecx, 63
        mov rdx, [r13 + W_FILE + 8 * rcx]
        inc rax
        mov [r13 + W_QH], rax
        mov eax, edx
        shr rdx, 32
        mov [r13 + W_MODS], rdx
        jmp 91f
32:     mov rax, [r13 + W_MOL]
        cqo
        mov ecx, 120
        idiv rcx
        mov [r13 + W_MOL], rdx
        jmp 91f
33:     mov rax, r14                    # appuyee : le code de la touche (comme Windows)
        cmp rax, 65536
        jb 35f
        sub rax, 65536
        cmp rax, 256
        jae 90f
        jmp 39f
35:     cmp rax, 'a'
        jb 36f
        cmp rax, 'z'
        ja 90f
        sub eax, 32
        jmp 39f
36:     cmp rax, 256
        jae 90f
        cmp eax, 10
        jne 39f
        mov eax, 13
39:     movzx eax, byte ptr [r13 + W_BAS + rax]
        jmp 91f
34:     mov rax, [r13 + W_GX]
        mov rdx, [r13 + W_GY]
        xor ecx, ecx
        mov [r13 + W_GX], rcx
        mov [r13 + W_GY], rcx
        mov rcx, -32768
        cmp rax, rcx
        cmovl rax, rcx
        cmp rdx, rcx
        cmovl rdx, rcx
        mov ecx, 32767
        cmp rax, rcx
        cmovg rax, rcx
        cmp rdx, rcx
        cmovg rdx, rcx
        movzx eax, ax
        movzx edx, dx
        shl edx, 16
        or eax, edx
        jmp 91f
90:     xor eax, eax
91:     RENDRE_TOUT
        ret

# les microsecondes (CLOCK_MONOTONIC) -> rax ; r13 : l'état
io_xus_\s:
        push rcx
        push rdx
        push rsi
        push rdi
        push r11
        mov eax, 228
        mov edi, 1
        lea rsi, [r13 + X_TS]
        syscall
        mov rax, [r13 + X_TS]
        imul rax, rax, 1000000
        mov rcx, rax
        mov rax, [r13 + X_TS + 8]
        xor edx, edx
        mov esi, 1000
        div rsi
        add rax, rcx
        pop r11
        pop rdi
        pop rsi
        pop rdx
        pop rcx
        ret

# écrire rdx octets de rsi sur la socket -> rax 0 si une erreur ; rcx, r11, rdi, rsi, rdx changés
io_xecrire_\s:
1:      test rdx, rdx
        jz 2f
        mov edi, [r13 + X_SOCK]
        mov eax, 1
        push rdx
        push rsi
        syscall
        pop rsi
        pop rdx
        test rax, rax
        jle 3f
        add rsi, rax
        sub rdx, rax
        jmp 1b
2:      mov eax, 1
        ret
3:      xor eax, eax
        ret

# lire exactement rdx octets dans rsi (en attendant) -> rax 0 si une erreur
io_xlire_\s:
1:      test rdx, rdx
        jz 2f
        mov edi, [r13 + X_SOCK]
        xor eax, eax
        push rdx
        push rsi
        syscall
        pop rsi
        pop rdx
        test rax, rax
        jle 3f
        add rsi, rax
        sub rdx, rax
        jmp 1b
2:      mov eax, 1
        ret
3:      xor eax, eax
        ret

# une réponse du serveur (après une requête) : les événements d'avant sont traités ; X_EV : ses 32 premiers octets,
# X_REQ : la suite (au plus 8 Ko gardés) -> rax 1, 0 si une erreur
io_xreponse_\s:
1:      lea rsi, [r13 + X_EV]
        mov edx, 32
        call io_xlire_\s
        test eax, eax
        jz 9f
        movzx eax, byte ptr [r13 + X_EV]
        cmp eax, 1
        je 2f
        test eax, eax
        jz 9f                           # une erreur du serveur
        call io_xevenement_\s
        jmp 1b
2:      mov edx, [r13 + X_EV + 4]
        shl rdx, 2
        cmp rdx, 8192
        ja 9f
        lea rsi, [r13 + X_REQ]
        call io_xlire_\s
        ret
9:      xor eax, eax
        ret

# une variable d'environnement : rsi « NOM= » (fini par 0) -> rax sa valeur, 0 si absente ; r12 : le bloc
io_xenv_\s:
        mov rax, [r12 + 8]              # la pile au départ : argc, argv…, 0, envp…, 0
        test rax, rax
        jz 9f
        mov rcx, [rax]
        lea rax, [rax + 16 + 8 * rcx]   # envp
1:      mov rdi, [rax]
        test rdi, rdi
        jz 9f
        mov rdx, rsi
2:      mov cl, [rdx]
        test cl, cl
        jz 3f
        cmp cl, [rdi]
        jne 4f
        inc rdx
        inc rdi
        jmp 2b
3:      mov rax, rdi
        ret
4:      add rax, 8
        jmp 1b
9:      xor eax, eax
        ret

# la connexion : la socket, le cookie, la poignée de main, la table des touches, les atomes -> rax 1, 0 si impossible
io_xconnecter_\s:
        push rbp
        push rbx
        push r14
        push r15
        # le numéro de l'écran : DISPLAY=:N (0 par défaut)
        xor r14d, r14d
        lea rsi, [rip + 60f]
        call io_xenv_\s
        test rax, rax
        jz 2f
1:      mov cl, [rax]
        test cl, cl
        jz 2f
        inc rax
        cmp cl, ':'
        jne 1b
3:      movzx ecx, byte ptr [rax]
        sub ecx, '0'
        cmp ecx, 9
        ja 2f
        imul r14, r14, 10
        add r14, rcx
        inc rax
        jmp 3b
2:      # sockaddr_un : la famille 1, « /tmp/.X11-unix/X » puis le numéro
        lea rdi, [r13 + X_REQ]
        mov word ptr [rdi], 1
        lea rdi, [rdi + 2]
        lea rsi, [rip + 61f]
4:      mov al, [rsi]
        mov [rdi], al
        inc rsi
        inc rdi
        test al, al
        jnz 4b
        dec rdi
        mov rax, r14                    # le numéro en chiffres
        lea r8, [r13 + X_EV + 31]
        mov byte ptr [r8], 0
        mov ecx, 10
5:      xor edx, edx
        div rcx
        add dl, '0'
        dec r8
        mov [r8], dl
        test rax, rax
        jnz 5b
        mov r15, r8                     # (gardé : le numéro écrit, pour le cookie)
6:      mov al, [r8]
        mov [rdi], al
        inc r8
        inc rdi
        test al, al
        jnz 6b
        mov eax, 41                     # socket(AF_UNIX, SOCK_STREAM, 0)
        mov edi, 1
        mov esi, 1
        xor edx, edx
        syscall
        test rax, rax
        js 99f
        mov [r13 + X_SOCK], rax
        mov edi, eax
        mov eax, 42                     # connect
        lea rsi, [r13 + X_REQ]
        mov edx, 110
        syscall
        test rax, rax
        jnz 99f
        # le cookie : XAUTHORITY, sinon HOME/.Xauthority ; X_KEYS sert de tampon (le fichier, 32 Ko au plus)
        xor ebx, ebx                    # rbx : l'adresse du cookie (16 octets), 0 sans
        lea rsi, [rip + 62f]
        call io_xenv_\s
        lea rdi, [r13 + X_REQ + 1024]
        test rax, rax
        jnz 8f
        lea rsi, [rip + 63f]
        call io_xenv_\s
        test rax, rax
        jz 30f
        lea rdi, [r13 + X_REQ + 1024]
7:      mov cl, [rax]
        test cl, cl
        jz 71f
        mov [rdi], cl
        inc rax
        inc rdi
        jmp 7b
71:     lea rax, [rip + 64f]
8:      mov cl, [rax]
        mov [rdi], cl
        inc rax
        inc rdi
        test cl, cl
        jnz 8b
        mov eax, 2                      # open(chemin, O_RDONLY)
        lea rdi, [r13 + X_REQ + 1024]
        xor esi, esi
        xor edx, edx
        syscall
        test rax, rax
        js 30f
        mov rbp, rax
        xor r9d, r9d                    # lu
9:      mov eax, 0
        mov rdi, rbp
        lea rsi, [r13 + X_KEYS + r9]
        mov edx, 32768
        sub rdx, r9
        jz 10f
        syscall
        test rax, rax
        jle 10f
        add r9, rax
        jmp 9b
10:     mov eax, 3
        mov rdi, rbp
        syscall
        # les entrées : famille(2) adresse(2+n) numéro(2+n) nom(2+n) données(2+n), longueurs gros-boutistes
        lea rsi, [r13 + X_KEYS]
        lea r10, [rsi + r9]
11:     lea rax, [rsi + 2]
        cmp rax, r10
        ja 30f
        add rsi, 2
        call 50f                        # l'adresse (sautée)
        mov r8, rsi                     # le numéro
        call 50f
        mov r9, rsi                     # le nom
        call 50f
        mov r11, rsi                    # les données
        call 50f
        cmp rsi, r10
        ja 30f
        # le nom MIT-MAGIC-COOKIE-1 (18), le numéro égal (ou vide), 16 octets
        movzx eax, word ptr [r9]
        xchg al, ah
        cmp eax, 18
        jne 11b
        movzx eax, word ptr [r11]
        xchg al, ah
        cmp eax, 16
        jne 11b
        movzx ecx, word ptr [r8]
        xchg cl, ch
        test ecx, ecx
        jz 12f
        lea rdi, [r8 + 2]
        mov rdx, r15
13:     mov al, [rdi]
        cmp al, [rdx]
        jne 11b
        inc rdi
        inc rdx
        dec ecx
        jnz 13b
        cmp byte ptr [rdx], 0
        jne 11b
12:     lea rbx, [r11 + 2]
30:     # la poignée de main : 'l', 0, 11, 0, longueur du nom, des données, 0, 0, puis le nom, les données
        lea rdi, [r13 + X_REQ]
        mov dword ptr [rdi], 0x000B006C
        mov dword ptr [rdi + 4], 0
        mov dword ptr [rdi + 8], 0
        mov edx, 12
        test rbx, rbx
        jz 31f
        mov word ptr [rdi + 6], 18
        mov word ptr [rdi + 8], 16
        lea rsi, [rip + 65f]            # MIT-MAGIC-COOKIE-1, complété à 20
        mov ecx, 20
        lea rdi, [rdi + 12]
        rep movsb
        mov rsi, rbx
        mov ecx, 16
        rep movsb
        mov edx, 48
31:     lea rsi, [r13 + X_REQ]
        call io_xecrire_\s
        test eax, eax
        jz 99f
        lea rsi, [r13 + X_EV]
        mov edx, 8
        call io_xlire_\s
        test eax, eax
        jz 99f
        cmp byte ptr [r13 + X_EV], 1
        jne 99f
        movzx edx, word ptr [r13 + X_EV + 6]
        shl rdx, 2
        cmp rdx, 32768
        ja 99f
        lea rsi, [r13 + X_KEYS]          # la suite (lue ici, avant la table des touches)
        call io_xlire_\s
        test eax, eax
        jz 99f
        lea rsi, [r13 + X_KEYS - 8]      # les décalages : depuis le début de la réponse
        mov eax, [rsi + 12]
        mov [r13 + X_BASE], rax
        movzx eax, word ptr [rsi + 26]
        mov [r13 + X_MAXREQ], rax
        movzx eax, byte ptr [rsi + 34]
        mov [r13 + X_KMIN], rax
        movzx eax, byte ptr [rsi + 35]
        mov [r13 + X_KMAX], rax
        movzx eax, word ptr [rsi + 24]   # le nom du fabricant, aligné sur 4
        add eax, 3
        and eax, -4
        movzx ecx, byte ptr [rsi + 29]   # les formats, 8 octets chacun
        lea rax, [rax + 8 * rcx + 40]
        add rsi, rax                     # le premier écran
        mov eax, [rsi]
        mov [r13 + X_ROOT], rax
        movzx eax, byte ptr [rsi + 38]
        mov [r13 + X_DEPTH], rax
        # la table des touches : GetKeyboardMapping(kmin, kmax - kmin + 1)
        lea rdi, [r13 + X_REQ]
        mov dword ptr [rdi], 0x00020065
        mov eax, [r13 + X_KMIN]
        mov [rdi + 4], al
        mov ecx, [r13 + X_KMAX]
        sub ecx, eax
        inc ecx
        mov [rdi + 5], cl
        mov word ptr [rdi + 6], 0
        lea rsi, [r13 + X_REQ]
        mov edx, 8
        call io_xecrire_\s
        call io_xreponse_\s
        test eax, eax
        jz 99f
        movzx eax, byte ptr [r13 + X_EV + 1]
        mov [r13 + X_KPER], rax
        mov edx, [r13 + X_EV + 4]        # la table entière (gardée dans X_KEYS, au plus 32 Ko)
        shl rdx, 2
        cmp rdx, 8192
        jbe 32f
        lea rsi, [r13 + X_REQ]           # (io_xreponse ne garde que 8 Ko : relue en entier plus bas)
32:     lea rsi, [r13 + X_REQ]
        lea rdi, [r13 + X_KEYS]
        mov rcx, rdx
        rep movsb
        # les atomes WM_PROTOCOLS et WM_DELETE_WINDOW
        lea rsi, [rip + 66f]
        mov ecx, 12
        call 40f
        test eax, eax
        jz 99f
        mov [r13 + X_WMPROT], rax
        lea rsi, [rip + 67f]
        mov ecx, 16
        call 40f
        test eax, eax
        jz 99f
        mov [r13 + X_WMDEL], rax
        mov eax, 1
        jmp 98f
99:     xor eax, eax
98:     pop r15
        pop r14
        pop rbx
        pop rbp
        ret
# InternAtom : rsi le nom, ecx sa longueur (un multiple de 4) -> rax l'atome, 0 si une erreur
40:     lea rdi, [r13 + X_REQ]
        mov byte ptr [rdi], 16
        mov byte ptr [rdi + 1], 0
        mov eax, ecx
        shr eax, 2
        add eax, 2
        mov [rdi + 2], ax
        mov [rdi + 4], cx
        mov word ptr [rdi + 6], 0
        lea rdx, [rcx + 8]
        lea rdi, [rdi + 8]
        rep movsb
        lea rsi, [r13 + X_REQ]
        call io_xecrire_\s
        call io_xreponse_\s
        test eax, eax
        jz 41f
        mov eax, [r13 + X_EV + 8]
41:     ret
# un champ de .Xauthority : rsi sur sa longueur (gros-boutiste) -> rsi après lui
50:     movzx eax, word ptr [rsi]
        xchg al, ah
        lea rsi, [rsi + rax + 2]
        ret
60:     .asciz "DISPLAY="
61:     .asciz "/tmp/.X11-unix/X"
62:     .asciz "XAUTHORITY="
63:     .asciz "HOME="
64:     .asciz "/.Xauthority"
65:     .ascii "MIT-MAGIC-COOKIE-1"
        .byte 0, 0
66:     .ascii "WM_PROTOCOLS"
67:     .ascii "WM_DELETE_WINDOW"

# la fenêtre (W_L × W_H), son contexte graphique, WM_DELETE_WINDOW, le titre, puis montrée -> rax 1, 0 si une erreur
io_xfenetre_\s:
        mov eax, [r13 + X_BASE]
        lea ecx, [rax + 1]
        mov [r13 + W_HWND], rcx
        lea ecx, [rax + 2]
        mov [r13 + X_GC], rcx
        lea rdi, [r13 + X_REQ]
        mov dword ptr [rdi], 0x000A0001  # CreateWindow, profondeur 0 (celle du parent), 10 mots
        mov eax, [r13 + W_HWND]
        mov [rdi + 4], eax
        mov eax, [r13 + X_ROOT]
        mov [rdi + 8], eax
        mov dword ptr [rdi + 12], 0      # x, y
        mov eax, [r13 + W_L]
        mov [rdi + 16], ax
        mov eax, [r13 + W_H]
        mov [rdi + 18], ax
        mov word ptr [rdi + 20], 0       # la bordure
        mov word ptr [rdi + 22], 1       # InputOutput
        mov dword ptr [rdi + 24], 0      # le visuel du parent
        mov dword ptr [rdi + 28], 0x802  # BackPixel, EventMask
        mov dword ptr [rdi + 32], 0
        mov dword ptr [rdi + 36], 0x2804F   # touches, boutons, mouvements, Expose, StructureNotify
        # CreateGC (4 mots), puis WM_PROTOCOLS = [WM_DELETE_WINDOW], puis MapWindow
        mov dword ptr [rdi + 40], 0x00040037
        mov eax, [r13 + X_GC]
        mov [rdi + 44], eax
        mov eax, [r13 + W_HWND]
        mov [rdi + 48], eax
        mov dword ptr [rdi + 52], 0
        mov dword ptr [rdi + 56], 0x00070012   # ChangeProperty, Replace, 7 mots
        mov eax, [r13 + W_HWND]
        mov [rdi + 60], eax
        mov eax, [r13 + X_WMPROT]
        mov [rdi + 64], eax
        mov dword ptr [rdi + 68], 4      # ATOM
        mov dword ptr [rdi + 72], 32     # format 32
        mov dword ptr [rdi + 76], 1
        mov eax, [r13 + X_WMDEL]
        mov [rdi + 80], eax
        mov dword ptr [rdi + 84], 0x00020008   # MapWindow
        mov eax, [r13 + W_HWND]
        mov [rdi + 88], eax
        lea rsi, [r13 + X_REQ]
        mov edx, 92
        call io_xecrire_\s
        test eax, eax
        jz 9f
        call io_xtitre_\s
9:      ret

# le titre (W_TITRE, UTF-8) : WM_NAME (STRING) et _NET_WM_NAME ne sont pas distingués : WM_NAME seul
io_xtitre_\s:
        lea rsi, [r13 + W_TITRE]
        xor ecx, ecx
1:      cmp byte ptr [rsi + rcx], 0
        je 2f
        inc ecx
        cmp ecx, 500
        jb 1b
2:      lea rdi, [r13 + X_REQ]
        mov byte ptr [rdi], 18
        mov byte ptr [rdi + 1], 0
        lea eax, [rcx + 3]
        shr eax, 2
        add eax, 6
        mov [rdi + 2], ax
        mov edx, [r13 + W_HWND]
        mov [rdi + 4], edx
        mov dword ptr [rdi + 8], 39      # WM_NAME
        mov dword ptr [rdi + 12], 31     # STRING
        mov dword ptr [rdi + 16], 8
        mov [rdi + 20], ecx
        lea rdi, [rdi + 24]
        mov edx, ecx
        rep movsb
        mov dword ptr [rdi], 0
        lea edx, [rdx + 27]
        and edx, -4
        lea rsi, [r13 + X_REQ]
        call io_xecrire_\s
        ret

# l'image : W_BUF (0x00RRGGBB par point) envoyée par bandes de lignes (PutImage, ZPixmap)
io_ximage_\s:
        push rbx
        push r14
        push r15
        mov rax, [r13 + X_MAXREQ]
        shl rax, 2
        sub rax, 32
        mov rcx, [r13 + W_L]
        shl rcx, 2                       # les octets d'une ligne
        xor edx, edx
        div rcx
        test rax, rax
        jz 9f
        mov r15, rax                     # les lignes par requête
        xor ebx, ebx                     # la première ligne de la bande
1:      cmp rbx, [r13 + W_H]
        jae 9f
        mov r14, [r13 + W_H]
        sub r14, rbx
        cmp r14, r15
        cmovg r14, r15
        lea rdi, [r13 + X_REQ]
        mov byte ptr [rdi], 72
        mov byte ptr [rdi + 1], 2
        mov rax, [r13 + W_L]
        imul rax, r14
        lea rdx, [rax + 6]
        mov [rdi + 2], dx
        mov eax, [r13 + W_HWND]
        mov [rdi + 4], eax
        mov eax, [r13 + X_GC]
        mov [rdi + 8], eax
        mov eax, [r13 + W_L]
        mov [rdi + 12], ax
        mov [rdi + 14], r14w
        mov word ptr [rdi + 16], 0
        mov [rdi + 18], bx
        mov eax, [r13 + X_DEPTH]
        mov byte ptr [rdi + 20], 0
        mov [rdi + 21], al
        mov word ptr [rdi + 22], 0
        lea rsi, [r13 + X_REQ]
        mov edx, 24
        call io_xecrire_\s
        test eax, eax
        jz 9f
        mov rax, [r13 + W_L]
        imul rax, rbx
        mov rsi, [r13 + W_BUF]
        lea rsi, [rsi + 4 * rax]
        mov rdx, [r13 + W_L]
        imul rdx, r14
        shl rdx, 2
        call io_xecrire_\s
        test eax, eax
        jz 9f
        add rbx, r14
        jmp 1b
9:      pop r15
        pop r14
        pop rbx
        ret

# les événements en attente, lus sans attendre (recvfrom, MSG_DONTWAIT)
io_xpompe_\s:
1:      mov eax, 45
        mov edi, [r13 + X_SOCK]
        lea rsi, [r13 + X_EV]
        mov edx, 32
        mov r10d, 0x40
        xor r8d, r8d
        xor r9d, r9d
        syscall
        test rax, rax
        jle 9f
        cmp rax, 32
        je 2f
        lea rsi, [r13 + X_EV + rax]      # un morceau : la suite, en attendant
        mov edx, 32
        sub rdx, rax
        call io_xlire_\s
        test eax, eax
        jz 9f
2:      cmp byte ptr [r13 + X_EV], 1
        jne 3f
        mov edx, [r13 + X_EV + 4]        # une réponse sans demande (ne devrait pas arriver) : sautée
        shl rdx, 2
        cmp rdx, 8192
        ja 9f
        lea rsi, [r13 + X_REQ]
        call io_xlire_\s
        jmp 1b
3:      call io_xevenement_\s
        jmp 1b
9:      ret

# un événement (X_EV, 32 octets) : les touches, la souris, la fermeture
io_xevenement_\s:
        push rbx
        movzx eax, byte ptr [r13 + X_EV]
        and eax, 0x7F
        cmp eax, 2
        je 20f
        cmp eax, 3
        je 21f
        cmp eax, 4
        je 40f
        cmp eax, 5
        je 40f
        cmp eax, 6
        je 40f
        cmp eax, 33
        je 30f
        cmp eax, 17                     # DestroyNotify
        je 31f
        cmp eax, 22                     # ConfigureNotify (0.955) : la taille de la fenêtre qu'on tire
        jne 99f
        movzx eax, word ptr [r13 + X_EV + 20]
        movzx edx, word ptr [r13 + X_EV + 22]
        mov [r13 + W_CW], rax
        mov [r13 + W_CH], rdx
        jmp 99f
30:     mov eax, [r13 + X_EV + 12]       # ClientMessage : WM_DELETE_WINDOW
        cmp eax, [r13 + X_WMDEL]
        jne 99f
31:     mov qword ptr [r13 + W_FERME], 1
        jmp 99f
# une touche : sa lettre (la colonne de Maj. si Maj. est tenue), puis le code de Lugus
20:     call 50f                         # eax : le code (comme hote.rs), ebx : la touche (le code Windows)
        cmp ebx, 256
        jae 22f
        mov byte ptr [r13 + W_BAS + rbx], 1
22:     test eax, eax
        jz 99f
        mov rcx, [r13 + W_QT]
        mov rdx, rcx
        sub rdx, [r13 + W_QH]
        cmp rdx, 64
        jae 99f
        mov edx, eax
        movzx eax, byte ptr [r13 + W_BAS + 18]
        shl eax, 1
        movzx r8d, byte ptr [r13 + W_BAS + 17]
        or eax, r8d
        shl eax, 1
        movzx r8d, byte ptr [r13 + W_BAS + 16]
        or eax, r8d
        shl rax, 32
        or rax, rdx
        mov rdx, rcx
        and edx, 63
        mov [r13 + W_FILE + 8 * rdx], rax
        inc rcx
        mov [r13 + W_QT], rcx
        jmp 99f
21:     call 50f
        cmp ebx, 256
        jae 99f
        mov byte ptr [r13 + W_BAS + rbx], 0
        jmp 99f
# la souris : x, y (signés, 16 bits), l'état des boutons ; la molette : les boutons 4 et 5
40:     movsx rax, word ptr [r13 + X_EV + 24]
        movsx rdx, word ptr [r13 + X_EV + 26]
        cmp qword ptr [r13 + W_LV], 0
        je 41f
        mov rcx, rax
        sub rcx, [r13 + W_LX]
        add [r13 + W_GX], rcx
        mov rcx, rdx
        sub rcx, [r13 + W_LY]
        add [r13 + W_GY], rcx
41:     mov [r13 + W_LX], rax
        mov [r13 + W_LY], rdx
        mov qword ptr [r13 + W_LV], 1
        movzx ecx, word ptr [r13 + X_EV + 28]   # l'état avant l'événement
        xor r8d, r8d
        test ecx, 0x100
        jz 42f
        or r8d, 1
42:     test ecx, 0x400
        jz 43f
        or r8d, 2
43:     test ecx, 0x200
        jz 44f
        or r8d, 4
44:     movzx ecx, byte ptr [r13 + X_EV]
        and ecx, 0x7F
        movzx r9d, byte ptr [r13 + X_EV + 1]    # le bouton
        cmp ecx, 6
        je 47f
        cmp r9d, 4                       # la molette
        jne 45f
        cmp ecx, 4
        jne 99f
        add qword ptr [r13 + W_MOL], 120
        jmp 99f
45:     cmp r9d, 5
        jne 46f
        cmp ecx, 4
        jne 99f
        sub qword ptr [r13 + W_MOL], 120
        jmp 99f
46:     mov r10d, 1                      # 1 gauche, 2 milieu, 3 droit -> 1, 4, 2
        cmp r9d, 2
        jne 48f
        mov r10d, 4
48:     cmp r9d, 3
        jne 49f
        mov r10d, 2
49:     cmp ecx, 4
        jne 51f
        or r8d, r10d
        shl r10, 24
        or [r13 + W_BREF], r10
        jmp 47f
51:     not r10d
        and r8d, r10d
47:     xor ecx, ecx                     # dedans
        test rax, rax
        js 52f
        test rdx, rdx
        js 52f
        cmp rax, [r13 + W_L]
        jge 52f
        cmp rdx, [r13 + W_H]
        jge 52f
        mov ecx, 1
52:     xor r9d, r9d
        test rax, rax
        cmovs rax, r9
        test rdx, rdx
        cmovs rdx, r9
        mov r9, [r13 + W_L]
        dec r9
        cmp rax, r9
        cmovg rax, r9
        mov r9, [r13 + W_H]
        dec r9
        cmp rdx, r9
        cmovg rdx, r9
        shl r8d, 24
        shl ecx, 27
        or r8d, ecx
        shl edx, 12
        or r8d, edx
        or r8d, eax
        mov [r13 + W_SOURIS], r8
99:     pop rbx
        ret
# la touche de X_EV : eax le code de Lugus (0 : aucun), ebx le code de Windows (pour appuyee)
50:     movzx ecx, byte ptr [r13 + X_EV + 1]   # le code de la touche
        sub ecx, [r13 + X_KMIN]
        jb 59f
        imul ecx, [r13 + X_KPER]
        movzx edx, word ptr [r13 + X_EV + 28]  # Maj. : la deuxième colonne
        mov r8d, edx
        and edx, 1
        mov r9, [r13 + X_KPER]
        cmp r9, 2
        jb 53f
        add ecx, edx
53:     cmp ecx, 8192
        jae 59f
        mov eax, [r13 + X_KEYS + 4 * rcx]
        test eax, eax
        jnz 54f
        sub ecx, edx                     # sans deuxième colonne : la première
        mov eax, [r13 + X_KEYS + 4 * rcx]
54:     cmp eax, 0x1000000              # un code Unicode : 0x1000000 + c
        jb 58f
        sub eax, 0x1000000
        jmp 55f
58:     cmp eax, 0xFF00
        jae 60f
55:     mov ebx, eax
        cmp ebx, 'a'
        jb 56f
        cmp ebx, 'z'
        ja 56f
        sub ebx, 32
        test r8d, 4                      # Ctrl+lettre : 1 à 26
        jz 56f
        lea eax, [rbx - 64]
56:     cmp eax, 256
        jb 57f
        mov ebx, 256
57:     ret
60:     lea rdx, [rip + 70f]             # les touches sans caractère : (keysym, code de Lugus, code de Windows)
61:     mov ecx, [rdx]
        test ecx, ecx
        jz 59f
        cmp ecx, eax
        je 62f
        add rdx, 12
        jmp 61b
62:     mov eax, [rdx + 4]
        mov ebx, [rdx + 8]
        ret
59:     xor eax, eax
        mov ebx, 256
        ret
        .balign 4
70:     .long 0xFF0D, 13, 13
        .long 0xFF8D, 13, 13
        .long 0xFF1B, 27, 27
        .long 0xFF08, 8, 8
        .long 0xFF09, 9, 9
        .long 0xFFFF, 65582, 46
        .long 0xFF51, 65573, 37
        .long 0xFF52, 65574, 38
        .long 0xFF53, 65575, 39
        .long 0xFF54, 65576, 40
        .long 0xFF50, 65572, 36
        .long 0xFF57, 65571, 35
        .long 0xFF55, 65569, 33
        .long 0xFF56, 65570, 34
        .long 0xFF63, 65581, 45
        .long 0xFFBE, 65648, 112
        .long 0xFFBF, 65649, 113
        .long 0xFFC0, 65650, 114
        .long 0xFFC1, 65651, 115
        .long 0xFFC2, 65652, 116
        .long 0xFFC3, 65653, 117
        .long 0xFFC4, 65654, 118
        .long 0xFFC5, 65655, 119
        .long 0xFFC6, 65656, 120
        .long 0xFFC7, 65657, 121
        .long 0xFFC8, 65658, 122
        .long 0xFFC9, 65659, 123
        .long 0xFFE1, 0, 16
        .long 0xFFE2, 0, 16
        .long 0xFFE3, 0, 17
        .long 0xFFE4, 0, 17
        .long 0
        .endif


# 0.860 : les fils (les boucles « en bandes » sur plusieurs cœurs). Le code d'un accord : io_fil pour chaque morceau
# sauf le premier (rax : son adresse ; le bloc + 81904 : la taille des paramètres au-dessus de rbp), le premier morceau
# dans le fil courant, puis io_attendre ; chaque morceau lancé finit par io_fil_fin. Un fil reçoit une copie du cadre de
# la fonction (ses variables à lui) et ses registres ; la mémoire de Lugus est commune (R_PAGE ne garde plus la dernière
# page vue pendant que les fils travaillent, et crée les pages sous un verrou). La zone des fils (le bloc + 81896) :
# + 0 les fils en cours, + 8 les fils lancés de cet accord, + 16 CreateThread (Windows), + 64 + 8 k la pile du fil k
# (8 Mo, le haut aligné sur 4 Mo : [haut - 16] son contexte), + 1024 + 512 k son contexte (les registres, xmm6 à xmm15,
# l'adresse du morceau, sa pile, rbp, la pile du système).
        .set FILS_DEPUIS_IO, 16842832 - 16      # du bloc des entrées et sorties au drapeau des fils (XB_FILS)
io_fil_\s:
io_fil_ici_\s:
        GARDER_TOUT
        mov r14, rax                    # le morceau
        call io_debut_\s
        mov r13, [r12 + 81896]
        test r13, r13
        jnz 2f
        mov ecx, 65536
        call io_allouer_\s
        test rax, rax
        jz 90f
        mov r13, rax
        mov [r12 + 81896], rax
        .if \WIN
        mov esi, 23            # kernel32 : CreateThread (au contexte + 16)
        mov edi, 2
        mov ebx, 1
        call io_wcharger_\s
        test eax, eax
        jz 91f
        mov esi, 54            # 0.875 : CreateEventW, SetEvent (+ 24, + 32)
        mov edi, 3
        mov ebx, 2
        call io_wcharger_\s
        test eax, eax
        jz 91f
        mov esi, 18            # WaitForSingleObject (+ 40)
        mov edi, 5
        mov ebx, 1
        call io_wcharger_\s
        test eax, eax
        jz 91f
        .endif
2:      mov rbx, [r13 + 8]              # le fil k
        cmp rbx, 62
        jae 92f
        lea rax, [rbx + 1]
        mov [r13 + 8], rax
        mov rax, r12                    # les fils travaillent : R_PAGE sans sa dernière page
        sub rax, FILS_DEPUIS_IO
        mov qword ptr [rax], 1
        # sa pile : 8 Mo, le haut aligné sur 4 Mo
        mov rax, [r13 + 64 + 8 * rbx]
        test rax, rax
        jnz 3f
        mov ecx, 8 * 1024 * 1024
        call io_allouer_\s
        test rax, rax
        jz 93f
        add rax, 8 * 1024 * 1024
        and rax, -4 * 1024 * 1024
        mov [r13 + 64 + 8 * rbx], rax
3:      mov r9, rax                     # r9 : le haut de sa pile
        mov qword ptr [r9 - 32], 0      # 0.861 : sa dernière page vue : aucune (une page jetée depuis ne sera pas reprise)
        # son contexte
        mov rdi, rbx
        shl rdi, 9
        lea rdi, [r13 + 1024 + rdi]
        mov [r9 - 16], rdi
        xor ecx, ecx
4:      mov rax, [rbp + 8 * rcx]        # les quatorze registres gardés par GARDER_TOUT
        mov [rdi + 8 * rcx], rax
        inc ecx
        cmp ecx, 14
        jb 4b
        mov [rdi + 112], r14
        movdqu [rdi + 160], xmm6
        movdqu [rdi + 176], xmm7
        movdqu [rdi + 192], xmm8
        movdqu [rdi + 208], xmm9
        movdqu [rdi + 224], xmm10
        movdqu [rdi + 240], xmm11
        movdqu [rdi + 256], xmm12
        movdqu [rdi + 272], xmm13
        movdqu [rdi + 288], xmm14
        movdqu [rdi + 304], xmm15
        # le cadre de la fonction recopié : de sa pile (rbp + 120 : avant l'appel) jusqu'au-dessus de ses paramètres
        lea rsi, [rbp + 120]            # la pile de la fonction
        mov r10, [rbp + 64]             # son rbp
        mov rcx, r10
        sub rcx, rsi
        add rcx, 16
        mov rax, [r12 + 81904]          # la taille de ses paramètres ; -1 : la fonction n'a pas de cadre
        cmp rax, -1
        jne 6f
        mov r10, rsi                    # sans cadre : rien à recopier, rbp gardé tel quel
        xor ecx, ecx
        xor eax, eax
6:      add rcx, rax
        mov r11, r9
        sub r11, 256
        sub r11, rcx
        mov rax, r11
        sub rax, rsi
        and rax, 15
        sub r11, rax                    # r11 ≡ rsi (mod 16)
        mov r8, rdi                     # (le contexte)
        mov rdi, r11
        mov rdx, r10
        sub rdx, rsi                    # rbp - pile
        cld
        rep movsb
        mov rdi, r8
        cmp qword ptr [r12 + 81904], -1
        je 7f
        lea rax, [r11 + rdx]
        mov [rdi + 64], rax             # son rbp
7:
        mov [rdi + 120], r11            # sa pile
        lock inc qword ptr [r13]
        # 0.875 : les fils vivants. Un fil déjà né (contexte + 400) dort entre deux accords : son signal (+ 408) posé,
        # il est réveillé (SetEvent sur son événement + 416 ; futex sous Linux) ; sinon il naît, et restera.
        cmp qword ptr [rdi + 400], 0
        je 8f
        mov eax, 1
        xchg [rdi + 408], eax           # le signal (une barrière : le contexte est écrit avant)
        .if \WIN
        mov rcx, [rdi + 416]
        call [r13 + 32]                 # SetEvent
        test eax, eax
        jz 94f
        .else
        lea rdi, [rdi + 408]            # futex_wake(signal, 1)
        mov esi, 129
        mov edx, 1
        mov eax, 202
        syscall
        .endif
        jmp 90f
8:      mov qword ptr [rdi + 400], 1
        mov dword ptr [rdi + 408], 0    # il naît en marche : rien à attendre la première fois
        .if \WIN
        xor ecx, ecx                    # CreateEventW(nul, remise seule, pas encore, nul) ; rdi gardé (non volatil)
        xor edx, edx
        xor r8d, r8d
        xor r9d, r9d
        call [r13 + 24]
        test rax, rax
        jz 94f
        mov [rdi + 416], rax
        mov qword ptr [rsp + 32], 0
        mov qword ptr [rsp + 40], 0
        xor ecx, ecx
        mov edx, 65536
        lea r8, [rip + io_fil_entree_\s]
        mov r9, rdi
        call [r13 + 16]                 # CreateThread
        test rax, rax
        jz 94f
        mov rcx, rax
        call [r15 + 8 * 6]              # CloseHandle
        .else
        lea rsi, [r9 - 128]             # la pile du veilleur : en haut de la pile du fil, au-dessus du cadre recopié
        mov [rsi + 48], rdi
        mov edi, 0x50F00                # CLONE_VM | FS | FILES | SIGHAND | THREAD | SYSVSEM
        xor edx, edx
        xor r10d, r10d
        xor r8d, r8d
        mov eax, 56
        syscall
        test rax, rax
        jz 5f
        js 94f
        .endif
90:     RENDRE_TOUT
        ret
        .if \WIN
91:     mov qword ptr [r12 + 81896], 0
        .endif
92:
93:
94:                                     # sans fil possible : la machine s'arrête (code 3)
        .if \WIN
        mov ecx, 3
        call [r15 + 8 * 2]              # ExitProcess
        .else
        mov edi, 3
        mov eax, 231
        syscall
        .endif
        .if \WIN
        .else
5:      jmp 2f                          # l'enfant (Linux) : [rsp + 48] son contexte ; il part tout de suite
        .endif
        .if \WIN
# Windows : le fil part ici (rcx : son contexte)
io_fil_entree_\s:
        sub rsp, 56
        mov [rsp + 48], rcx
        jmp 2f
        .endif
# 0.875 : le veilleur : le fil dort jusqu'à son signal, puis joue son morceau ; io_fil_fin le ramène ici ([rsp + 48] : son
# contexte ; [contexte + 144] : cette pile, gardée pour revenir)
io_fil_attente_\s:
1:      mov rcx, [rsp + 48]
        cmp dword ptr [rcx + 408], 0
        jne 3f
        .if \WIN
        mov rcx, [rcx + 416]
        mov edx, -1                     # WaitForSingleObject(son événement, sans fin)
        mov rax, [rip + io_bloc_\s]
        mov rax, [rax + 81896]
        call [rax + 40]
        .else
        lea rdi, [rcx + 408]            # futex_wait(signal, 0)
        mov esi, 128
        xor edx, edx
        xor r10d, r10d
        mov eax, 202
        syscall
        .endif
        jmp 1b
3:      mov dword ptr [rcx + 408], 0
2:      mov rax, [rsp + 48]
        mov [rax + 144], rsp
# le départ commun : la pile du fil, ses registres, puis son morceau
io_fil_commun_\s:
        mov rsp, [rax + 120]
        movdqu xmm6, [rax + 160]
        movdqu xmm7, [rax + 176]
        movdqu xmm8, [rax + 192]
        movdqu xmm9, [rax + 208]
        movdqu xmm10, [rax + 224]
        movdqu xmm11, [rax + 240]
        movdqu xmm12, [rax + 256]
        movdqu xmm13, [rax + 272]
        movdqu xmm14, [rax + 288]
        movdqu xmm15, [rax + 304]
        push qword ptr [rax + 112]
        mov r15, [rax]
        mov r14, [rax + 8]
        mov r13, [rax + 16]
        mov r12, [rax + 24]
        mov r11, [rax + 32]
        mov r10, [rax + 40]
        mov r9, [rax + 48]
        mov r8, [rax + 56]
        mov rbp, [rax + 64]
        mov rdi, [rax + 72]
        mov rsi, [rax + 80]
        mov rdx, [rax + 88]
        mov rcx, [rax + 96]
        mov rbx, [rax + 104]
        ret

# la fin d'un morceau lancé : le fil se compte fini, puis retourne dormir (0.875 : il ne meurt plus)
io_fil_fin_\s:
        mov rax, [rip + io_bloc_\s]
        mov rax, [rax + 81896]
        mov rcx, rsp                    # le contexte : sous le haut de la pile du fil
        or rcx, 4 * 1024 * 1024 - 1
        mov rcx, [rcx + 1 - 16]
        mov rsp, [rcx + 144]            # la pile du veilleur, lue avant de se compter fini
        lock dec qword ptr [rax]
        jmp io_fil_attente_\s

# 0.862 : l'équipe : un fil par cœur de la machine, tous au même morceau (rax) ; tous les registres gardés sauf rax. Le
# compteur des lots : la zone des fils + 768 (loin de + 0, que le fil principal regarde).
# (le nombre de processeurs, 1 au moins, dans rcx ; le reste gardé)
io_coeurs_\s:
        .if \WIN
        mov rcx, gs:[0x60]              # le PEB
        mov ecx, [rcx + 0xB8]
        .else
        push rax
        push rdx
        push rsi
        push rdi
        push r11
        sub rsp, 1024
        mov eax, 204                    # sched_getaffinity
        xor edi, edi
        mov esi, 1024
        mov rdx, rsp
        syscall
        xor ecx, ecx
        test rax, rax
        jle 2f
        xor edi, edi
3:      movzx esi, byte ptr [rsp + rdi]
4:      mov edx, esi
        and edx, 1
        add ecx, edx
        shr esi, 1
        jnz 4b
        inc rdi
        cmp rdi, rax
        jb 3b
2:      add rsp, 1024
        pop r11
        pop rdi
        pop rsi
        pop rdx
        pop rax
        .endif
        cmp ecx, 1
        jge 1f
        mov ecx, 1
1:      ret
io_equipe_\s:
        push rax
        push rax                        # la place du compte
        push rcx
        mov rax, [rip + io_bloc_\s]
        mov qword ptr [rax + 81912], 1  # 0.954 : des lots ; le fil principal n'en prend pas
        call io_coeurs_\s
        .if \WIN
        cmp ecx, 2
        jbe 5f
        dec ecx                         # le fil principal attend en tournant : son cœur
        .endif
5:      cmp ecx, 60
        jle 6f
        mov ecx, 60
6:      mov [rsp + 8], rcx
        pop rcx
7:      mov rax, [rsp + 8]
        call io_fil_ici_\s
        dec qword ptr [rsp]
        jnz 7b
        pop rax
        pop rax
        ret

# 0.954 : les compagnons : un fil par cœur, moins celui du fil principal, qui travaille aussi ; tous au même morceau (rax) -> rax : leur nombre
# (0 : un seul cœur) ; tous les autres registres gardés
io_compagnons_\s:
        push rcx
        push rax
        mov rax, [rip + io_bloc_\s]
        mov qword ptr [rax + 81912], 2  # des lots ; le fil principal en prend aussi (62 : sa place dans la table des lots ; 0 : pas encore)
        mov rax, [rax + 81896]
        test rax, rax
        jz 1f
        mov qword ptr [rax + 33280 + 8 * 62], 0
1:      call io_coeurs_\s
        dec ecx
        cmp ecx, 59
        jle 2f
        mov ecx, 59
2:      push rcx                        # leur nombre ; ceux qui restent à lancer (les autres registres intacts : chaque fil en reçoit la copie)
        push rcx
        test ecx, ecx
        jz 4f
3:      mov rax, [rsp + 16]
        call io_fil_ici_\s
        dec qword ptr [rsp]
        jnz 3b
4:      pop rcx
        pop rax
        pop rcx
        pop rcx
        ret

# 0.880 : dormir(ms) : le fil s'endort rax millisecondes (60 000 au plus) sans prendre le processeur (Sleep ; sous Linux
# nanosleep) ; tous les registres gardés sauf rax
io_dormir_\s:
        GARDER_TOUT
        mov rbx, rax
        call io_debut_\s
        cmp rbx, 60000
        jbe 1f
        mov ebx, 60000
1:
        .if \WIN
        mov rcx, rbx
        call [r15 + 8 * 21]             # Sleep
        .else
        mov rax, rbx
        xor edx, edx
        mov ecx, 1000
        div rcx                         # rax : les secondes, rdx : les millisecondes qui restent
        imul rdx, rdx, 1000000
        mov [rsp + 32], rax
        mov [rsp + 40], rdx
        lea rdi, [rsp + 32]
        xor esi, esi
        mov eax, 35                     # nanosleep
        syscall
        .endif
        xor eax, eax
        RENDRE_TOUT
        ret

# 0.961 : les broches. veiller(ms) : le programme s'endort jusqu'à ce que l'un des canaux du masque (V_MASQUE : le bit k, le canal k ; 1 : le clavier) ait
# quelque chose à lire, ou soit fini ; au plus rax millisecondes (-1 : sans fin) -> rax : le masque de ceux qui parlent (0 : personne). Il ne tourne pas en
# rond : c'est le système qui le réveille. Linux : poll, un seul appel pour tous. Windows ne sait pas guetter ensemble un clavier, un tube et une liaison :
# chacun a son lecteur, un fil qui dort dans sa lecture, et réveille le programme. Un lecteur, 64 octets : + 0 : 0 au repos, 1 il lit, 2 il a lu ; + 8 combien ;
# + 16 ce qui le fait partir ; + 24 s'il est né ; + 32 : 1 le clavier, 6 une liaison ; + 40 où il lit ; + 48 la poignée, ou la prise
        .if \WIN
io_lecteur_\s:
        push rbx
        push r12
        push r15
        sub rsp, 64
        mov rbx, rcx
        call io_debut_\s
1:      cmp qword ptr [rbx], 1
        je 2f
        mov rcx, [rbx + 16]
        mov edx, -1
        call [r15 + 8 * 18]             # WaitForSingleObject : dormir jusqu'à la prochaine demande
        jmp 1b
2:      cmp qword ptr [rbx + 32], 6
        je 3f
        mov rcx, [rbx + 48]
        mov rdx, [rbx + 40]
        mov r8d, 2048
        mov qword ptr [rsp + 40], 0
        lea r9, [rsp + 40]
        mov qword ptr [rsp + 32], 0
        call [r15 + 8 * 5]              # ReadFile
        test eax, eax
        mov eax, 0
        cmovnz rax, [rsp + 40]
        jmp 4f
3:      mov rcx, [rbx + 48]
        mov rdx, [rbx + 40]
        mov r8d, 8192
        xor r9d, r9d
        call [r12 + 81200 + 8 * 6]      # recv
        movsxd rax, eax
        xor ecx, ecx
        test rax, rax
        cmovle rax, rcx
4:      mov [rbx + 8], rax
        mov eax, 2
        xchg [rbx], rax
        mov rcx, [r12 + V_REVEIL]
        call [r15 + 8 * 55]             # SetEvent : quelqu'un a parlé
        jmp 1b

# le lecteur rax : attendre qu'il ait lu, puis ranger ce qu'il a lu dans son canal ; r12 : le bloc, r15 : l'IAT ; tous les autres registres gardés
io_moisson_\s:
        push rbx
        push rcx
        push rdx
        push r8
        push r9
        push r10
        push r11
        push rbp
        mov rbp, rsp
        and rsp, -16
        sub rsp, 48
        mov rbx, rax
1:      cmp qword ptr [rbx], 2
        je 2f
        mov rcx, [r12 + V_REVEIL]
        mov edx, 50                     # (un autre lecteur a pu prendre le réveil : on regarde encore)
        call [r15 + 8 * 18]
        jmp 1b
2:      mov rdx, [rbx + 8]
        cmp qword ptr [rbx + 32], 6
        je 3f
        lea rcx, [r12 + STDIN]
        mov [rcx], rdx
        mov qword ptr [rcx + 8], 0
        test rdx, rdx
        jnz 5f
        mov qword ptr [rcx + 16], 1
        jmp 5f
3:      lea rcx, [rbx - V_LECT - 64]
        mov [rcx + 16], rdx
        mov qword ptr [rcx + 24], 0
        test rdx, rdx
        jnz 5f
        mov qword ptr [rcx + 40], 1
5:      mov qword ptr [rbx], 0
        mov rsp, rbp
        pop rbp
        pop r11
        pop r10
        pop r9
        pop r8
        pop rdx
        pop rcx
        pop rbx
        ret
        .endif

io_veiller_\s:
        GARDER_TOUT
        sub rsp, 160
        mov r14, rax
        call io_debut_\s
        xor ebx, ebx                    # ceux qui parlent
        xor edi, edi                    # (Linux : combien on en guette)
        .if \WIN
        cmp qword ptr [r12 + V_REVEIL], 0
        jne 1f
        xor ecx, ecx
        xor edx, edx
        xor r8d, r8d
        xor r9d, r9d
        call [r15 + 8 * 54]             # CreateEventW
        mov [r12 + V_REVEIL], rax
1:
        .endif
        mov esi, 1                      # le canal k
2:      bt [r12 + V_MASQUE], rsi
        jnc 7f
        cmp esi, 1
        jne 3f
        mov rcx, [r12 + STDIN + 8]
        cmp rcx, [r12 + STDIN]
        jb 6f
        cmp qword ptr [r12 + STDIN + 16], 0
        jne 6f
        jmp 4f
3:      mov rax, rsi
        call io_entree_\s
        test r13, r13
        jz 6f
        cmp qword ptr [r13], 6          # un fichier est tout entier là : il parle toujours
        jne 6f
        mov rcx, [r13 + 24]
        cmp rcx, [r13 + 16]
        jb 6f
        cmp qword ptr [r13 + 40], 1
        je 6f
        push rsi
        push rdi
        call io_liaison_envoyer_\s
        pop rdi
        pop rsi
4:
        .if \WIN
        mov rax, rsi
        shl rax, 6
        lea r13, [r12 + V_LECT + rax]
        cmp qword ptr [r13], 2
        jne 41f
        mov rax, r13
        call io_moisson_\s
        jmp 6f
41:     cmp qword ptr [r13], 1
        je 7f
        cmp esi, 1
        jne 42f
        mov qword ptr [r13 + 32], 1
        lea rax, [r12 + STDIN + 32]
        mov [r13 + 40], rax
        mov rcx, -10
        call [r15 + 8 * 0]              # GetStdHandle
        mov [r13 + 48], rax
        jmp 43f
42:     mov qword ptr [r13 + 32], 6
        mov rax, [r13 - V_LECT - 64 + 8]
        mov [r13 + 40], rax
        mov rax, [r13 - V_LECT - 64 + 48]
        mov [r13 + 48], rax
43:     mov qword ptr [r13], 1
        cmp qword ptr [r13 + 24], 0
        jne 44f
        xor ecx, ecx
        xor edx, edx
        xor r8d, r8d
        xor r9d, r9d
        call [r15 + 8 * 54]             # son départ
        mov [r13 + 16], rax
        xor ecx, ecx
        mov edx, 65536
        lea r8, [rip + io_lecteur_\s]
        mov r9, r13
        mov qword ptr [rsp + 32], 0
        mov qword ptr [rsp + 40], 0
        call [r15 + 8 * 23]             # CreateThread
        mov qword ptr [r13 + 24], 1
        test rax, rax
        jnz 7f
        mov qword ptr [r13 + 24], 0     # pas de fil : ce canal sera lu comme avant
        mov qword ptr [r13], 0
        jmp 6f
44:     mov rcx, [r13 + 16]
        call [r15 + 8 * 55]             # SetEvent
        .else
        xor eax, eax
        cmp esi, 1
        je 41f
        mov rax, [r13 + 48]
41:     mov [rsp + 8 * rdi], eax        # struct pollfd : la prise, POLLIN, la réponse
        mov dword ptr [rsp + 8 * rdi + 4], 1
        mov [rsp + 136 + rdi], sil
        inc edi
        .endif
        jmp 7f
6:      bts rbx, rsi
7:      inc esi
        cmp esi, 18
        jb 2b
        .if \WIN
        test rbx, rbx
        jnz 9f
        mov rcx, [r12 + V_REVEIL]
        mov edx, r14d
        call [r15 + 8 * 18]             # dormir jusqu'au premier qui parle
        mov esi, 1
71:     bt [r12 + V_MASQUE], rsi
        jnc 72f
        mov rax, rsi
        shl rax, 6
        lea rax, [r12 + V_LECT + rax]
        cmp qword ptr [rax], 2
        jne 72f
        call io_moisson_\s
        bts rbx, rsi
72:     inc esi
        cmp esi, 18
        jb 71b
        .else
        mov rdx, r14
        test rbx, rbx                   # quelqu'un parle déjà : on regarde les autres, sans attendre
        jz 71f
        xor edx, edx
71:     mov r13, rdi
        mov rsi, rdi
        mov rdi, rsp
        mov eax, 7                      # poll
        syscall
        test rax, rax
        jle 9f
        xor ecx, ecx
72:     cmp rcx, r13
        jae 9f
        cmp word ptr [rsp + 8 * rcx + 6], 0
        je 73f
        movzx eax, byte ptr [rsp + 136 + rcx]
        bts rbx, rax
73:     inc ecx
        jmp 72b
        .endif
9:      mov rax, rbx
        RENDRE_TOUT
        ret

# 0.881 : le pont natif (la carte graphique sans Rust : Vulkan écrit en vtx). Les services 51 et 52 ont rangé A et B dans
# le bloc (N_A, N_B) ; rax : l'opération. 0 : une ardoise de A octets (de la mémoire hors du cube, remise à zéro, pour les
# structures de Vulkan) -> son adresse, ou 0 ; 1, 2, 4, 8 : lire autant d'octets à l'adresse A ; 16 + n : poser les n
# octets bas de B à l'adresse A -> 0, ou -1 ; 15 : le nombre d'accès refusés ; 32 : appeler la fonction A de Vulkan (sa
# place dans le groupe de vulkan-1.dll de l'IAT), ses douze arguments dans l'ardoise à l'adresse B -> rax tel quel ;
# 33 : 1 si Vulkan est là (Windows : vulkan-1.dll importée), sinon 0.
# Garde-fou : on ne lit et n'écrit que dans une zone connue (une ardoise, ou une mémoire que vkMapMemory a rendue :
# notée aussitôt) ; un accès hors zone ne fait rien (lu : 0) et se compte ; on n'appelle que les fonctions de Vulkan.
# Tous les registres gardés sauf rax.
        .set N_A, 90128
        .set N_B, 90136
        .set N_REFUS, 90144
        .set N_NZ, 90152
        .set N_ZONES, 90160
        .set N_ZMAX, 32
        .set VK_BASE, 57
        .set VK_N, 39
        .set N_K, 90688
        .set N_KN, 90696
        .set N_FN, 90704                 # 0.891 : le nombre de fonctions rendues par vkGetInstanceProcAddr, puis elles (16)
        .set N_TAB, 16842768             # XB_IO - XB_TAB : la table des pages de la mémoire de Lugus
        .set VK_MAP, 32
io_natif_\s:
        GARDER_TOUT
        mov rdi, rax
        call io_debut_\s
        mov rbx, [r12 + N_A]
        mov rsi, [r12 + N_B]
        test rdi, rdi
        jz 10f
        cmp rdi, 15
        je 20f
        cmp rdi, 32
        je 30f
        cmp rdi, 33
        je 40f
        cmp rdi, 34
        je 81f
        cmp rdi, 35
        je 82f
        cmp rdi, 36
        je 82f
        cmp rdi, 37
        je 83f
        cmp rdi, 38
        je 84f
        cmp rdi, 39
        je 85f
        cmp rdi, 40
        jae 50f
        mov r8, rdi
        and r8, 15
        cmp r8, 1
        je 2f
        cmp r8, 2
        je 2f
        cmp r8, 4
        je 2f
        cmp r8, 8
        jne 90f
2:      mov r10, rbx
        call natif_dans_\s
        test eax, eax
        jz 91f
        cmp rdi, 16
        jae 5f
        cmp r8, 1
        jne 3f
        movzx eax, byte ptr [rbx]
        jmp 99f
3:      cmp r8, 2
        jne 4f
        movzx eax, word ptr [rbx]
        jmp 99f
4:      cmp r8, 4
        jne 6f
        mov eax, [rbx]
        jmp 99f
6:      mov rax, [rbx]
        jmp 99f
5:      cmp rdi, 32
        jae 90f
        cmp r8, 1
        jne 7f
        mov [rbx], sil
        jmp 8f
7:      cmp r8, 2
        jne 9f
        mov [rbx], si
        jmp 8f
9:      cmp r8, 4
        jne 11f
        mov [rbx], esi
        jmp 8f
11:     mov [rbx], rsi
8:      xor eax, eax
        jmp 99f
# une ardoise : au plus 256 Mo, 32 zones
10:     test rbx, rbx
        jz 90f
        cmp rbx, 0x10000000
        ja 90f
        cmp qword ptr [r12 + N_NZ], N_ZMAX
        jae 90f
        mov rcx, rbx
        add rcx, 4095
        and rcx, -4096
        call io_allouer_\s
        test rax, rax
        jz 99f
        mov r9, rax
        mov r10, rbx
        call natif_zone_\s
        mov rax, r9
        jmp 99f
20:     mov rax, [r12 + N_REFUS]
        jmp 99f
# 0.891 : la fenêtre et les fonctions de la chaîne d'images. 35 : la fenêtre (HWND) ; 36 : le module (HINSTANCE) ; 0 si la
# fenêtre n'est pas ouverte. 37 : A = 1, la fenêtre est montrée par la carte (Windows n'y dessine plus), 0 sinon.
# 39 : vkGetInstanceProcAddr(A, le nom à l'adresse B de l'ardoise) -> sa place k (16 au plus), ou -1 ; 38 : appeler la
# fonction k, ses douze arguments dans l'ardoise B -> rax tel quel. On n'appelle ainsi que ce que Vulkan a rendu.
82:     mov rax, [r12 + 81864]
        test rax, rax
        jz 99f
        cmp rdi, 35
        jne 86f
        mov rax, [rax + W_HWND]
        jmp 99f
86:     mov rax, [rax + W_HINST]
        jmp 99f
83:     mov rax, [r12 + 81864]
        test rax, rax
        jz 99f
        mov [rax + W_VK], rbx
        xor eax, eax
        jmp 99f
85:     mov r10, rsi
        mov r8d, 1
        call natif_dans_\s
        test eax, eax
        jz 91f
        .if \WIN
        cmp qword ptr [r12 + N_FN], 16
        jae 90f
        mov r11, [r15 + 8 * VK_BASE + 8 * 27]
        test r11, r11
        jz 90f
        mov rcx, rbx
        mov rdx, rsi
        call r11
        test rax, rax
        jz 90f
        mov rcx, [r12 + N_FN]
        mov [r12 + N_FN + 8 + 8 * rcx], rax
        lea rax, [rcx + 1]
        mov [r12 + N_FN], rax
        mov rax, rcx
        jmp 99f
        .else
        jmp 90f
        .endif
84:     cmp rbx, [r12 + N_FN]
        jae 90f
        mov r10, rsi
        mov r8d, 96
        call natif_dans_\s
        test eax, eax
        jz 91f
        .if \WIN
        mov r11, [r12 + N_FN + 8 + 8 * rbx]
        mov rax, [rsi + 32]
        mov [rsp + 32], rax
        mov rax, [rsi + 40]
        mov [rsp + 40], rax
        mov rax, [rsi + 48]
        mov [rsp + 48], rax
        mov rax, [rsi + 56]
        mov [rsp + 56], rax
        mov rax, [rsi + 64]
        mov [rsp + 64], rax
        mov rax, [rsi + 72]
        mov [rsp + 72], rax
        mov rax, [rsi + 80]
        mov [rsp + 80], rax
        mov rax, [rsi + 88]
        mov [rsp + 88], rax
        mov rcx, [rsi]
        mov rdx, [rsi + 8]
        mov r8, [rsi + 16]
        mov r9, [rsi + 24]
        call r11
        jmp 99f
        .else
        jmp 90f
        .endif
# 0.888 : 34 : vkCreateInstance dans un fil à part, écrit ici (aucun code de vtx n'y tourne : ni le tas ni la console).
# A : un bloc de 48 octets de l'ardoise : + 0 pCreateInfo, + 8 pAllocator, + 16 pInstance, + 24 le VkResult, + 32 le
# drapeau (1 quand c'est fait), + 40 la fonction (posée ici) -> 1 si le fil est parti, sinon -1 (Linux : -1)
81:     mov r10, rbx
        mov r8d, 48
        call natif_dans_\s
        test eax, eax
        jz 91f
        .if \WIN
        mov r11, [r15 + 8 * VK_BASE + 8 * 19]
        test r11, r11
        jz 90f
        mov [rbx + 40], r11
        mov qword ptr [rbx + 32], 0
        mov rax, [r15 + 8 * 23]         # CreateThread
        test rax, rax
        jz 90f
        mov qword ptr [rsp + 32], 0
        mov qword ptr [rsp + 40], 0
        xor ecx, ecx
        xor edx, edx
        lea r8, [rip + natif_fil_instance_\s]
        mov r9, rbx
        call rax
        test rax, rax
        jz 90f
        mov rcx, rax
        call [r15 + 8 * 6]              # CloseHandle
        mov eax, 1
        jmp 99f
        .else
        jmp 90f
        .endif
# un appel : la fonction A de Vulkan, ses arguments les douze mots de 64 bits de l'ardoise B
30:     cmp rbx, VK_N
        jae 90f
        mov r10, rsi
        mov r8d, 96
        call natif_dans_\s
        test eax, eax
        jz 91f
        .if \WIN
        mov r11, [r15 + 8 * VK_BASE + 8 * rbx]
        test r11, r11
        jz 90f
        mov rax, [rsi + 32]
        mov [rsp + 32], rax
        mov rax, [rsi + 40]
        mov [rsp + 40], rax
        mov rax, [rsi + 48]
        mov [rsp + 48], rax
        mov rax, [rsi + 56]
        mov [rsp + 56], rax
        mov rax, [rsi + 64]
        mov [rsp + 64], rax
        mov rax, [rsi + 72]
        mov [rsp + 72], rax
        mov rax, [rsi + 80]
        mov [rsp + 80], rax
        mov rax, [rsi + 88]
        mov [rsp + 88], rax
        mov rcx, [rsi]
        mov rdx, [rsi + 8]
        mov r8, [rsi + 16]
        mov r9, [rsi + 24]
        call r11
        mov rdi, rax
        # vkMapMemory(appareil, mémoire, début, taille, drapeaux, ppData) réussi : la mémoire rendue devient une zone
        cmp rbx, VK_MAP
        jne 31f
        test eax, eax
        jnz 31f
        mov r10, [rsi + 40]
        mov r8d, 8
        call natif_dans_\s
        test eax, eax
        jz 31f
        mov r9, [rsi + 40]
        mov r9, [r9]
        mov r10, [rsi + 24]
        test r9, r9
        jz 31f
        cmp r10, 0x40000000             # une taille connue (pas VK_WHOLE_SIZE), 1 Go au plus
        ja 31f
        call natif_zone_\s
31:     mov rax, rdi
        jmp 99f
        .else
        jmp 90f
        .endif
40:     xor eax, eax
        .if \WIN
        cmp qword ptr [r15 + 8 * VK_BASE], 0
        setne al
        .endif
        jmp 99f
# 0.882 : les pages de l'étage 2 (Taranis en vtx) ; A, B : rbx, rsi
# 40 monter : la page A de l'étage 2 (A < 65536) -> ses 65 536 mots bas (8 octets) à l'adresse B (une zone) ; 0 absente
#    (B mis à zéro), 1 recopiée, 2 elle a des brins (ADN, ARN), 3 un mot a plus de 64 bits (rien de sûr dans B)
# 41 descendre : les 65 536 mots de 8 octets en B -> la page A (le haut de chaque mot à zéro) ; 1, ou 0 si elle est absente
# 42 lister : les numéros des pages présentes de l'étage 2 (< 65536), en mots de 4 octets à l'adresse A, B au plus -> leur nombre
# 44 le noyau : les octets du noyau que le code machine vient de poser (N_K, N_KN) -> à l'adresse A (B au plus) ; leur nombre
# 46 zéro : B octets à zéro à l'adresse A (une zone)
50:     cmp rdi, 40
        jne 55f
        cmp rbx, 131072                 # 0.890 : la page (0 à 65535 : l'étage 2 ; + 65536 : l'étage 1, l'écran)
        jae 90f
        mov r10, rsi
        mov r8d, 524288
        call natif_dans_\s
        test eax, eax
        jz 91f
        call natif_page_\s
        test rax, rax
        jnz 51f
        mov ecx, 65536
        mov rdx, rsi
52:     mov qword ptr [rdx], 0
        add rdx, 8
        dec ecx
        jnz 52b
        xor eax, eax
        jmp 99f
51:     mov r9, rax
        lea rdx, [r9 + 0x100000]
        mov ecx, 8192
53:     cmp qword ptr [rdx], 0
        jne 54f
        add rdx, 8
        dec ecx
        jnz 53b
        xor ecx, ecx
56:     mov rax, [r9 + 8]
        test rax, rax
        jnz 57f
        mov rax, [r9]
        mov [rsi + rcx * 8], rax
        add r9, 16
        inc ecx
        cmp ecx, 65536
        jb 56b
        mov eax, 1
        jmp 99f
54:     mov eax, 2
        jmp 99f
57:     mov eax, 3
        jmp 99f
55:     cmp rdi, 41
        jne 60f
        cmp rbx, 131072
        jae 90f
        mov r10, rsi
        mov r8d, 524288
        call natif_dans_\s
        test eax, eax
        jz 91f
        call natif_page_\s
        test rax, rax
        jz 99f
        mov r9, rax
        xor ecx, ecx
58:     mov rax, [rsi + rcx * 8]
        mov [r9], rax
        mov qword ptr [r9 + 8], 0
        add r9, 16
        inc ecx
        cmp ecx, 65536
        jb 58b
        mov eax, 1
        jmp 99f
60:     cmp rdi, 42
        je 59f
        cmp rdi, 43                     # 0.890 : 43 les pages de l'étage 1 (rendues + 65536)
        jne 63f
59:     cmp rsi, 65536
        ja 90f
        mov r10, rbx
        lea r8, [rsi * 4]
        call natif_dans_\s
        test eax, eax
        jz 91f
        lea r9, [r12]
        sub r9, N_TAB
        xor ecx, ecx
        xor edx, edx
61:     mov r11, rcx
        shl r11, 4
        mov rax, [r9 + r11]
        test rax, rax
        jz 62f
        mov r8, rax
        shr r8, 48
        mov r10, 44
        sub r10, rdi                    # l'étage voulu : 2 (op 42) ou 1 (op 43)
        cmp r8, r10
        jne 62f
        mov r8, 0xFFFFFFFFFFFF
        and rax, r8
        dec rax
        cmp rax, 65536
        jae 62f
        cmp qword ptr [r9 + r11 + 8], 0
        je 62f
        cmp rdx, rsi
        jae 62f
        cmp rdi, 43
        jne 66f
        add eax, 65536
66:     mov [rbx + rdx * 4], eax
        inc rdx
62:     inc rcx
        cmp rcx, 4096
        jb 61b
        mov rax, rdx
        jmp 99f
63:     cmp rdi, 44
        jne 65f
        mov r8, [r12 + N_KN]
        test r8, r8
        jz 64f
        cmp r8, rsi
        ja 64f
        mov r10, rbx
        call natif_dans_\s
        test eax, eax
        jz 91f
        mov rdx, [r12 + N_K]
        xor ecx, ecx
66:     mov al, [rdx + rcx]
        mov [rbx + rcx], al
        inc rcx
        cmp rcx, r8
        jb 66b
        mov rax, r8
        jmp 99f
64:     xor eax, eax
        jmp 99f
65:     cmp rdi, 47
        jne 69f
        # 47 sommer : les B mots de 4 octets à l'adresse A, additionnés (pour mesurer la lecture d'une mémoire)
        mov r10, rbx
        lea r8, [rsi * 4]
        call natif_dans_\s
        test eax, eax
        jz 91f
        xor eax, eax
        xor ecx, ecx
70:     cmp rcx, rsi
        jae 99f
        mov edx, [rbx + rcx * 4]
        add rax, rdx
        inc rcx
        jmp 70b
69:     cmp rdi, 49
        jb 71f
        cmp rdi, 50
        ja 71f
        # 0.883 : 49 cacher la page A de l'étage 2 (elle vit sur la carte : sa clé prend le bit 62, la page n'est plus
        # trouvée ; la dernière page vue est oubliée) ; 50 la montrer de nouveau ; 1 si fait, 0 sinon
        cmp rbx, 131072
        jae 90f
        call natif_cle_\s
        mov r8, rdx
        mov rax, 1
        shl rax, 62
        or r8, rax                      # la clé cachée
        cmp rdi, 50
        jne 72f
        xchg rdx, r8                    # montrer : on cherche la clé cachée, on remet la vraie
72:     lea r9, [r12]
        sub r9, N_TAB
        xor ecx, ecx
73:     cmp [r9], rdx
        je 74f
        add r9, 16
        inc ecx
        cmp ecx, 4096
        jb 73b
        xor eax, eax
        jmp 99f
74:     mov [r9], r8
        lea r9, [r12]
        sub r9, 16842832                # XB_CK : la dernière page vue (du fil principal) oubliée
        mov qword ptr [r9], 0
        mov eax, 1
        jmp 99f
71:     cmp rdi, 46
        jne 90f
        mov r10, rbx
        mov r8, rsi
        call natif_dans_\s
        test eax, eax
        jz 91f
        xor ecx, ecx
67:     cmp rcx, rsi
        jae 68f
        mov byte ptr [rbx + rcx], 0
        inc rcx
        jmp 67b
68:     xor eax, eax
        jmp 99f
91:     inc qword ptr [r12 + N_REFUS]
        xor eax, eax
        cmp rdi, 16
        jb 99f
90:     mov rax, -1
99:     RENDRE_TOUT
        ret

        .if \WIN
# 0.888 : le fil de l'instance (rcx : le bloc) : vkCreateInstance, son résultat, puis le drapeau
natif_fil_instance_\s:
        push rbx
        sub rsp, 32
        mov rbx, rcx
        mov rcx, [rbx]
        mov rdx, [rbx + 8]
        mov r8, [rbx + 16]
        call [rbx + 40]
        mov [rbx + 24], rax
        mov qword ptr [rbx + 32], 1
        xor eax, eax
        add rsp, 32
        pop rbx
        ret
        .endif

# r10 l'adresse, r8 les octets : rax 1 s'ils sont tous dans une zone ; rcx, rdx gardés
natif_dans_\s:
        push rcx
        push rdx
        mov rcx, [r12 + N_NZ]
        lea rdx, [r12 + N_ZONES]
1:      test rcx, rcx
        jz 3f
        mov rax, r10
        sub rax, [rdx]
        jb 2f
        add rax, r8
        jc 2f
        cmp rax, [rdx + 8]
        ja 2f
        mov eax, 1
        jmp 4f
2:      add rdx, 16
        dec rcx
        jmp 1b
3:      xor eax, eax
4:      pop rdx
        pop rcx
        ret

# la page rbx de l'étage 2 (sa clé : 2 << 48 | rbx, plus un) cherchée dans toute la table -> rax (0 : absente) ; rcx,
# rdx, r9 gardés
# 0.890 : la clé de la page rbx (0 à 65535 : l'étage 2 ; 65536 à 131071 : l'étage 1) -> rdx
natif_cle_\s:
        cmp rbx, 65536
        jae 1f
        mov rdx, 2
        shl rdx, 48
        lea rdx, [rdx + rbx + 1]
        ret
1:      mov rdx, 1
        shl rdx, 48
        lea rdx, [rdx + rbx - 65535]
        ret

natif_page_\s:
        push rcx
        push rdx
        push r9
        call natif_cle_\s
        lea r9, [r12]
        sub r9, N_TAB
        xor ecx, ecx
1:      cmp [r9], rdx
        je 2f
        add r9, 16
        inc ecx
        cmp ecx, 4096
        jb 1b
        xor eax, eax
        jmp 3f
2:      mov rax, [r9 + 8]
3:      pop r9
        pop rdx
        pop rcx
        ret

# une zone de plus : r9 son début, r10 sa taille (rien si la table est pleine) ; rcx, rdx gardés
natif_zone_\s:
        push rcx
        push rdx
        mov rcx, [r12 + N_NZ]
        cmp rcx, N_ZMAX
        jae 1f
        mov rdx, rcx
        shl rdx, 4
        mov [r12 + N_ZONES + rdx], r9
        mov [r12 + N_ZONES + 8 + rdx], r10
        inc rcx
        mov [r12 + N_NZ], rcx
1:      pop rdx
        pop rcx
        ret

# le lot suivant : son numéro dans rax, tous les autres registres gardés
# 0.954 : chaque fil note le lot qu'il joue (la zone des fils + 33280 + 8 k ; le fil principal : k = 62) ; 0 d'abord, le temps de le prendre
io_part_\s:
        push rcx
        push rdx
        mov rax, [rip + io_bloc_\s]
        mov rcx, [rax + 81896]
        call io_moi_\s
        lea rdx, [rcx + 33280 + 8 * rax]
        mov qword ptr [rdx], 0
        mov eax, 1
        lock xadd [rcx + 768], rax
        mov [rdx], rax
        pop rdx
        pop rcx
        ret

# rcx : la zone des fils -> rax : le fil d'ici (62 : le principal), à sa pile : moins de 4 Mo sous le haut de l'une d'elles ; rdx changé
io_moi_\s:
        xor eax, eax
1:      mov rdx, [rcx + 64 + 8 * rax]
        test rdx, rdx
        jz 2f
        sub rdx, rsp
        jb 2f
        cmp rdx, 4 * 1024 * 1024
        jb 3f
2:      inc eax
        cmp eax, 62
        jb 1b
3:      ret

# 0.954 : une erreur dans un lot : c'est celle du premier lot fautif qui se dit, comme si les tours s'étaient joués l'un après l'autre. Plus aucun lot
# ne se donne ; on attend que les fils qui ont un lot d'avant l'aient fini ; si l'un d'eux tombe aussi, c'est son tour, pas le nôtre. Tous les
# registres gardés
io_tour_\s:
        push rax
        push rcx
        push rdx
        push rbx
        push rsi
        push rdi
        mov rax, [rip + io_bloc_\s]
        mov rdi, [rax + 81912]
        test rdi, rdi
        jz 7f
        mov rcx, [rax + 81896]
        test rcx, rcx
        jz 7f
        call io_moi_\s
        mov esi, eax
        mov rbx, [rcx + 33280 + 8 * rsi]
        mov edx, 1000000
        sub rdx, rbx
1:      mov rax, [rcx + 776]
        cmp rax, rdx
        jae 2f
        lock cmpxchg [rcx + 776], rdx
        jne 1b
2:      mov qword ptr [rcx + 768], 1000000
3:      pause
        cmp [rcx + 776], rdx
        ja 3b                           # (un lot d'avant est fautif : son fil finit le programme)
        xor eax, eax
4:      cmp eax, esi
        je 6f
        cmp eax, 62
        jne 5f
        cmp edi, 2
        jne 6f
        cmp [rcx + 33280 + 8 * rax], rbx
        jb 3b
        jmp 6f
5:      cmp rax, [rcx + 8]
        jae 6f
        cmp [rcx + 33280 + 8 * rax], rbx
        jb 3b
6:      inc eax
        cmp eax, 62
        jbe 4b
7:      pop rdi
        pop rsi
        pop rbx
        pop rdx
        pop rcx
        pop rax
        ret

# attendre que tous les fils de l'accord aient fini ; tous les registres gardés sauf rax
io_attendre_\s:
        push rcx
        mov rax, [rip + io_bloc_\s]
        mov rcx, [rax + 81896]
        test rcx, rcx
        jz 2f
1:      cmp qword ptr [rcx], 0
        je 3f
        .if \WIN
        pause
        .else
        push rax                        # 0.862 : le cœur prêté à l'équipe (sched_yield) au lieu de tourner à vide
        push rcx
        push r11
        mov eax, 24
        syscall
        pop r11
        pop rcx
        pop rax
        .endif
        jmp 1b
3:      mov qword ptr [rcx + 8], 0
        mov qword ptr [rcx + 768], 0    # 0.862 : le prochain accord reprend au lot 0
        mov qword ptr [rcx + 776], 0
        mov qword ptr [rax + 81912], 0
2:      sub rax, FILS_DEPUIS_IO
        mov qword ptr [rax], 0
        pop rcx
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
