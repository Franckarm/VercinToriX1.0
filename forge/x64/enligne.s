# 0.859i : la question au processeur (a-t-il le FMA ?), écrite en ligne au départ de chaque programme ; recopier.py en fait x_en_ligne dans
# vtxc128.vtx. (Les opérations des flottants déballés, qui étaient ici, sont écrites par vtxc128.vtx lui-même depuis la 0.953 : x_quat_op.)
        .intel_syntax noprefix
        .text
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
