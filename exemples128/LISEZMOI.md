# Exemples de vtx en 128 bits (Lugus)

L'entier et le flottant par défaut ont 128 bits (le flottant est quaternaire, 112 bits de mantisse), et une couleur écrite
(`#FF8000`) est un point de matière : trois couleurs de 32 bits et sa matière (état, reflet, lumière, transparence, profondeur,
rugosité). `dunon;` en tête d'un programme ramène l'entier à 64 bits (le graphique) : voir `entier128.vtx` et
`entier128_dunon.vtx`.

    vtx exemples128/roue.vtx                 jugé, forgé en code machine, lancé
    vtx ranger exemples128/roue.vtx roue.adn son ADN, qui se lance seul : vtx roue.adn

La première ligne `// machine : lugus` fait ouvrir le programme sur Lugus dans Ogmios (les fichiers de ce dossier
s'y ouvrent de toute façon).

| Programme | Ce qu'il montre |
|---|---|
| `phrases/guet.vtx` | 0.944 : la grammaire de vtx : dire (« est … d'après »), changer (« devient »), transformer (« -> »), demander (« ? ») ; sans point-virgule, ni accolades, ni principal |
| `phrases/*.vtx` | 0.944 : dix programmes de ce dossier réécrits dans cette grammaire ; la même sortie |
| `cercle.vtx`, `roue.vtx` | 0.939 : un programme qui est aussi un module, et un programme qui l'importe ; des exemples et des promesses jugés avant chaque forge ; l'ADN de `roue.vtx` porte aussi `cercle.vtx` |
| `montrer_tableaux.vtx`, `montrer_structures.vtx` | 0.940 : une valeur se montre comme elle s'écrit : tableaux, structures, énumérations ; ce qui n'a jamais été posé se voit (`nul`, `inconnu`) |
| `composer.vtx` | 0.940 : les fonctions sont des valeurs et gardent tout leur type : composer deux fonctions, un champ qui tient une fonction, une fonction sans nom qui remplit un tableau d'autour |
| `jamais_pose.vtx` | 0.941 : principal d'abord, les déclarations ensuite ; `nul` se montre et se compare ; une référence nulle s'arrête et dit sa ligne (`vtx jamais_pose.vtx oser`) |
| `souvenirs.vtx` | 0.940 : `vtx apprendre` : ce qu'une réaction a déjà calculé reste dans l'ADN, d'un lancement à l'autre |
| `un_bit.vtx` | 0.940 : change un seul bit d'un exécutable, pour voir qu'il ne part pas ; lire et écrire un fichier octet par octet |
| `abimer.vtx` | 0.939 : change un chiffre dans quelques mots d'un ADN, pour voir vtx le réparer (`vtx relire`) ; lire et écrire un fichier |
| `bonjour128.vtx` | pi à 33 chiffres, 30 ! en entier_petuar, un point de matière et un mélange |
| `degrade128.vtx` | une image de points de matière, la transparence qui descend de gauche à droite |
| `panel.vtx` | une réaction : un panel d'atomes rangés par vagues, l'élément déduit de la valence (`python vtx128.py molecule`) |
| `mandel_reaction.vtx` | Mandelbrot en réaction : les atomes lourds d'une même vague forgés sur plusieurs cœurs |
| `scene_incrementale.vtx` | le calcul incrémental : une scène rappelée 60 fois, seuls les atomes dont une entrée a changé réagissent (10 fois moins d'instructions) ; rangé, `vtx apprendre` garde ses souvenirs pour le lancement suivant |
| `alternance.vtx` | les souvenirs rangés comme Fischer : cinq décors qui alternent, le calcul lourd ne réagit que cinq fois sur soixante (`vtx pourquoi exemples128/alternance.vtx image.fond`) |
| `chute.vtx` | une réaction avec unités physiques (m, m/s², s), contrats (`exige`, `garantit`) et exemples vérifiés à la compilation |
| `releves.vtx` | des tableaux dans une réaction (`pour chaque`, `garder`), deux résultats (`-> moyenne, ecart`), `selon`, une division réparée (`reparer … par`) ; s'ouvre sur la paillasse d'Ogmios |
| `freinage.vtx` | l'ADN vivant : `-> a lourd` (un isotope lourd), relu par la patrouille à chaque entrée et sortie ; `lugus ranger`, puis `LUGUS_AVARIE=1000050:15:100 lugus exemples128/freinage.adn` (réparé) ou `LUGUS_AVARIE=1000001:20:70 …` (l'apoptose) |
| `quatre_decors.vtx` | les souvenirs et les cœurs : quatre atomes à souvenir d'une vague ; la forge fait réagir ensemble ceux qui ont oublié (`quatre 30000000`, et `VTX_COEURS=1` pour comparer) |
| `codon.vtx` | la contradiction en suspens : trois lectures à quatre valeurs, les 20 situations de trois témoins, les trois sorties (tranché, recoupé, échu), la table du programmeur (`bibliotheque/codon.vtx`) |
| `combat.vtx` | un garde dont les quatre réactions (parer, attaquer, se garder, chercher) suivent les quatre valeurs, lues par le codon avec ordre (vue, ouïe, flair) ; le même tournoi pour un garde sans codon et deux gardes binaires |
| `gene.vtx` | le gène : 27 éclaireurs en 9 familles, lus par codons ; où est la contradiction ; et la mesure : pour décider, le compte de tous fait mieux que le gène |
| `faces.vtx` | 0.64 : les faces dans le cube : rangé par `lugus ranger` puis `lugus cube`, lancé par `lugus cube128-faces.cub`, chaque molécule lit ses six faces et son centre pendant qu'elle tourne |

Les exemples du SPU-64 (`exemples64`) sont écrits dans le langage du SPU-64 : sur Lugus, certains demandent une
conversion écrite (le flottant y a 128 bits).
