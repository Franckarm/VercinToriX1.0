# La carte des rôles de Vercintorix (0.859l, 30 novembre)

*Décidé avec le créateur le 30 novembre : chaque pièce a un rôle, possède ce qui est à elle, et transmet à celle qui en
est destinataire. Une fiche par pièce, cinq lignes. Si deux fiches possèdent la même chose, c'est un défaut, visible ici
avant d'être un bug (les deux tas qui se recouvraient, trouvés le 30 novembre, en sont l'exemple). Ce document est la
référence : une pièce nouvelle y entre avant d'être codée.*

Les quatre couches : **machine** (le modèle Lugus et ce qui le définit), **processeur** (ce qui exécute : le code machine,
la carte), **logiciel** (ce qui compile, conseille, apprend), **graphique** (ce qui fait l'image).

La mémoire du modèle, pour lire les fiches : quatre étages, chacun fait de cubes de 16 777 216 mots (la fréquence du cube :
les bits 47 à 24 de l'adresse). L'étage 0 : le code et ses textes ; l'étage 1 : l'écran ; l'étage 2 : les cubes du
programme ; l'étage 3 : le tas et la mémoire de travail.

## 1. Machine

**Lugus (le modèle, SPU-128)**
- couche : machine
- rôle : définit ce que fait un programme vtx : les mots, l'entier de 128 bits, les quatre valeurs, le cube, les services.
- possède : la définition des instructions et des services (docs/specification-spu128.md) ; rien en mémoire.
- reçoit : les mots (code.mots) écrits par vtxc128.
- transmet : la référence de toute exécution : la machine Lugus en Rust, la forge et le code machine doivent rendre ses
  résultats.

**Dunon (`dunon;`, 64 bits)**
- couche : machine
- rôle : le même modèle compté sur 64 bits, pour le graphique et les échanges de 64 bits.
- possède : rien d'autre que Lugus ; un programme entier est Dunon ou ne l'est pas (pas de bascule automatique).
- reçoit : un programme marqué `dunon;`.
- transmet : au Vergobret et à Taranis, qui ne travaillent qu'en 64 bits.

**La machine Lugus en Rust (l'émulateur, `lugus.exe`)**
- couche : machine
- rôle : exécute les mots un par un ; c'est le témoin de tous les autres.
- possède : sa mémoire émulée (les quatre étages), les canaux de fichiers, le dossier du programme.
- reçoit : code.mots, les entrées, les fichiers du dossier.
- transmet : les sorties de référence (test_x64, test_forge128, le point fixe de vtxc128 sur Lugus).

**Le cube chromatique et les cubes sur disque**
- couche : machine
- rôle : la mémoire qui dure : un cube rangé (cube128-…cub) avec son anticube et son ombre, qui le réparent.
- possède : chaque fichier de cube, sous son cube mère (le nom du programme) ; l'anticube et l'ombre d'un cube lui
  appartiennent (la règle de Pauli : seul le miroir déclaré peut occuper la même place, en « spin » opposé).
- reçoit : ranger_cube (service 11), cube_mere (30).
- transmet : ses pages au programme qui le choisit (service 29) ; son état de réparation à etat_disque (22).

**Les brins (ADN, ARN)**
- couche : machine
- rôle : un octet par mot : 0 libre, 1 ADN (fixé, en lecture seule), 2 ARN (le travail).
- possède : le brin de chaque mot (après les mots de sa page).
- reçoit : fixer, marquer_adn, marquer_arn, liberer_brin.
- transmet : l'arrêt de la machine sur une écriture dans l'ADN.

## 2. Processeur

**Le code machine x86-64 (écrit par vtxc128, `--x64`)**
- couche : processeur
- rôle : exécute un programme vtx sur le processeur, sans Lugus ni Rust, avec les mêmes résultats.
- possède : ses blocs à lui (la sortie XB_OUT, le texte XB_TXT, la table des pages XB_TAB, les fichiers XB_IO) ; ses
  routines (qflot.s, enligne.s, fichiers.s, tas.s).
- reçoit : l'arbre et les mots du programme, de vtxc128.
- transmet : un exécutable (ELF ou PE) ; les relevés du déballage (PROG.deballe) et de la mesure (PROG.poids) au Druide.

**La forge Rust (`lugus forger`, sans `--x64`)**
- couche : processeur
- rôle : traduit le programme en Rust, compilé par rustc (le chemin d'avant le code machine, encore celui du graphique).
- possède : le grenier (.grenier/ : les exécutables déjà forgés), la carte du Vergobret dans le noyau.
- reçoit : le Rust écrit par vtxc128 ; l'ARN de Gutuater et du Vergobret.
- transmet : un exécutable ; les mesures au nemeton.

**Ésus (dans le compilateur)**
- couche : processeur
- rôle : l'épisseur : prouve les bornes et prend l'opération de 64 bits quand tout y tient ; jamais une valeur changée.
- possède : le relevé PROG.esus.
- reçoit : l'arbre du programme ; l'ARN du Druide (« esus MOL 0 »).
- transmet : le relevé au Druide.

**La carte graphique**
- couche : processeur
- rôle : exécute les noyaux SPIR-V de Taranis.
- possède : les tampons envoyés (fréquences 200 et plus : l'ARN de l'image).
- reçoit : les noyaux et les tampons, de Taranis.
- transmet : les résultats rapatriés au processeur.

## 3. Logiciel

**vtxc128 (le compilateur, écrit en vtx)**
- couche : logiciel
- rôle : compile vtx en mots de Lugus, en Rust, en SPIR-V, en code machine ; se compile lui-même.
- possède : ses tables (étage 3, cubes 3000 à 20010 : K_VARS, K_PRELUDE, K_TEXTES, K_CONSTANTES, K_FONCTIONS, K_NOMS,
  K_TNOMS, K_MOTS…) ; son tas à lui (0.952 : les cubes 128 à 159 de l'étage 3 ; ses deux premiers mots : son sommet et sa limite ; ce qu'il dit
  au cube 2998), que le programme qui l'importe ne partage pas.
- reçoit : source.vtx, ses options (la ligne de commande).
- transmet : code.mots, code.x64, code.xm, code.carte, les relevés.

**vtx128.py (le témoin en Python)**
- couche : logiciel
- rôle : l'ancien compilateur de référence ; ses tests (TESTS, TESTS_128) servent encore de corpus.
- possède : son prélude, généré par vtxc/vocabulaire.py (le même texte que celui de vtxc128).
- reçoit : un programme.
- transmet : des mots, à comparer (`--deux`).

**Le prélude**
- couche : logiciel
- rôle : les fonctions écrites en vtx ajoutées à tout programme (textes, tableaux, tas, ramasse-miettes, hypothèses,
  affichage des nombres).
- possède (étage 3) : le tas (0.952 : les cubes 64 à 127, 1 073 741 824 à 2 147 483 648 ; le ramasse-miettes travaille au-dessus du sommet) ; les mots de
  contrôle 14 680 056 à 14 680 063 (sommet, écran, bloc à sauver) ; les listes libres 14 680 064 à 14 680 128 ; les
  poignées protégées 14 680 200 à 14 680 250 ; le ramasse-miettes 14 680 252 à 14 680 255 ; le journal des hypothèses
  de 15 728 640 (sommet en 16 777 200, profondeur en 16 777 201).
- reçoit : les appels du programme.
- transmet : des blocs du tas, des textes ; les services à la machine.

**Les copies des segments (dans le compilateur)**
- couche : logiciel
- rôle : une copie de chaque tableau cumulé par une boucle en segments.
- possède : l'étage 3 de 16 777 216 à 17 825 792 (le cube 1 de l'étage 3 ; avant la 0.859l : 0xE00000, qui recouvrait
  les listes libres du prélude, voir §5).
- reçoit : les boucles en segments.
- transmet : les tableaux cumulés.

**L'outil vtx (vtxc/vtx.vtx ; vtxc/epreuves.vtx, vtxc/pourquoi.vtx)**
- couche : logiciel
- rôle : le seul exécutable : juge (exemples, promesses), forge, lance ; range, relit, transcrit et lance un ADN ; s'installe et
  se reconstruit. Il importe vtxc128, le lecteur d'ADN et la machine des mots, et ne fait que les mener.
- possède : les cubes 2500 à 2506 de l'étage 2 (2501 les souvenirs, 2504 ce que rend un programme éprouvé, 2505 et 2506 les
  épreuves) ; l'atelier (`~/.vercintorix/arn` : une forme par nom, son témoin, ses souvenirs) ; les introns `epigenome` et
  `epreuves` d'un ADN (0.940 : `vtxc/epreuves.vtx`).
- reçoit : la ligne de commande.
- transmet : les mots de vtxc128 au lecteur d'ADN (en mémoire, sans fichier) ; les exécutables au système.

**Le lecteur d'ADN (chimie/adn_lecteur.vtx ; seul : chimie/adn.vtx)**
- couche : logiciel
- rôle : lit, vérifie, répare, range un brin ; dit la carte ; sonde un cube ; catalogue un dossier de modules (catalogue.vtxcat),
  cherche un module par son empreinte pour `importer`.
- possède : l'étage 2, de 0 à 202 millions (le brin, ses témoins, ses introns, le texte gardé).
- reçoit : un fichier, ou les mots que l'outil lui donne ; de la machine Rust : neuf lignes d'entrée.
- transmet : ce qu'il a lu (l'état de Belnap, les réparations), par la voix (`voix()`).

**La machine des mots (lugus/lugus.vtx)**
- couche : logiciel
- rôle : joue des mots de Lugus en vtx : les exemples rejoués, un brin sans texte, le pas à pas d'Ogmios.
- possède : l'étage 2 à partir du cube 3000 (les quatre étages de la machine jouée, ses registres, ses sorties).
- reçoit : des mots, des entrées ; le droit de toucher le monde (`lg_monde`).
- transmet : ses sorties, son texte, son code de sortie.

**Le Druide**
- couche : logiciel
- rôle : conseille (les potions, dans Ogmios et `lugus druide`), fait évoluer le cœur (Ésus, le dépliage, le
  déballage), tient la bibliothèque des cellules ; touche l'ARN et le cube chromatique, jamais l'ADN.
- possède : ses cubes (druide/cube128-PROG-e-4040…4049.cub) ; PROG.druide, PROG.arn, PROG.conseils ;
  cellules.bibliotheque.
- reçoit : PROG.esus, PROG.poids, PROG.temps, PROG.deballe, PROG.cellules ; ce que savent Gutuater et le Vergobret.
- transmet : l'ARN à la forge (et au code machine) ; les conseils au programmeur.

**Gutuater**
- couche : logiciel (son terrain : le processeur)
- rôle : tient les gènes du processeur : la carte directe, les fils d'une boucle ; mesure, apprend, se souvient.
- possède : dans le nemeton : gutuater.carnet, gutuater.arn, gutuater.savoir.
- reçoit : gutuater.mesures, du programme forgé.
- transmet : son ARN à la forge ; ce qu'il sait au Druide.

**Le nemeton**
- couche : logiciel
- rôle : le dossier où vit ce que les agents savent d'un programme (~/.vercintorix/nemeton/NOM).
- possède : les carnets, les ARN, les mesures des agents.
- reçoit : les écritures des agents et du programme forgé.
- transmet : à la forge et au Druide.

**Ogmios**
- couche : logiciel
- rôle : l'atelier : l'éditeur, la paillasse, F5, la fenêtre des explications.
- possède : le fichier ouvert, ses réglages.
- reçoit : le programme du créateur ; les conseils du Druide.
- transmet : le programme à Lugus (F5) et au Druide (Ctrl+D).

## 4. Graphique

**Belenos (le moteur, Gergovie)**
- couche : graphique
- rôle : la scène : relief, lumière, ombre quaternaire, reflets (Divona), projection.
- possède (étage 2) : les fréquences de la scène : textures FTEX (1…), éléments (17…), ciel FCIEL (33…), creux (110…),
  image FIMAGE (120), FINV (140…), et l'ARN de l'image à partir de 200 (FDIR 200, FMAT 201, FOMB 202, FLUM 203, FREF
  204, FPROJ 205, FECRAN 206, FDEPOT 208…, FFEU 214…, FETAT 240…).
- reçoit : la scène et le temps.
- transmet : l'image (presenter, presenter_cube) ; les boucles à Taranis.

**Taranis (le compilateur des noyaux)**
- couche : graphique
- rôle : traduit les boucles d'un programme `dunon;` en SPIR-V pour la carte.
- possède : les noyaux, la région des paramètres de chaque noyau.
- reçoit : les boucles, de la forge.
- transmet : les noyaux à la carte.

**Le Vergobret**
- couche : graphique
- rôle : tient les gènes de la carte : le lot, fondre, la carte ou le processeur ; reste en 64 bits.
- possède : dans le nemeton : vergobret.carnet, vergobret.arn, vergobret.mesures.
- reçoit : les mesures du programme forgé, sur la carte.
- transmet : son ARN au programme forgé ; ce qu'il sait au Druide.

## 5. Les recouvrements trouvés en écrivant la carte

| Ce qui est possédé deux fois | Par qui | État |
|---|---|---|
| le tas de l'étage 3 (à partir de 8 388 608) | vtxc128 (son `nouveau`) et le prélude (`__prelude_nouveau`) | **réparé** en 0.859k : le prélude prend le `nouveau` du programme |
| l'étage 3 de 14 680 064 à 14 680 255 | les copies des segments et le prélude (listes libres, poignées protégées, ramasse-miettes) | **réparé** en 0.859l (décidé avec le créateur) : les copies vont au cube 1 de l'étage 3 |
| le haut de l'étage 3 au-delà de 14 080 048 | le tas de vtxc128 (sans borne) et la réserve du prélude | **réglé** (0.952) : le tas du prélude aux cubes 64 à 127, celui de vtxc128 aux cubes 128 à 159, chacun sa limite |
| une place du cube et son anticube | le cube et son miroir | **permis** : la règle de Pauli (le miroir déclaré seulement) |

## 6. La propriété, faite respecter (0.859l)

- **`region NOM @E[A..B];`** (au niveau du programme, A et B des nombres écrits) réserve les adresses A à B - 1 de
  l'étage E au programme ; `@NOM[i]` lit et écrit son mot i (réécrit en `@E[(A) + (i)]`, comme un cube nommé). Les deux
  compilateurs refusent, avec le même message : deux régions du même nom, deux régions qui se recouvrent, une région sur
  une réserve du prélude ou du compilateur.
- **Les réserves** (étage 3) : le tas du prélude et ses mots de contrôle (8 388 608 à 14 680 512 ; les poignées des
  constantes tableaux, 0.938, à partir de 14 680 256), le journal des
  hypothèses (15 728 640 à 16 777 202), les copies des segments (16 777 216 à 17 825 792). Dans tout programme, une
  écriture à une adresse écrite dans une réserve (`@3[14680056] = …`) est refusée : seul son propriétaire y écrit.
- **Le Druide** le dit dans Ogmios : une région écrite à la main (`@E[K…]`, K un grand nombre ou une constante) reçoit
  sa potion `region NOM @E[K..FIN];` ; une adresse dans une région déclarée, son nom.
- Pas encore : une adresse calculée (`@3[p + 1]`) n'est pas vérifiée (le prix d'une vérification à chaque écriture ;
  un test léger reste à trouver) ; un tableau déclaré dans une région n'est pas comparé à elle.

## 7. Un contrat à chaque flèche (0.859l)

`tests/test_roles.py` (dans verifier.py) vérifie la propriété (les réserves ne se recouvrent pas ; les deux compilateurs
ont les mêmes ; les blocs du code machine), les régions dans les deux compilateurs, et dresse la liste des flèches avec le
test qui garde chacune : vtxc128 → Lugus (le point fixe), le code machine → vtxc128 (`lugus autonomie`), le code machine
→ Lugus (test_x64), la forge → Lugus (test_forge128), Taranis → le processeur, vtx128.py → vtxc128, le Druide → la
forge, Gutuater → la forge, le Vergobret → le programme forgé, le cube → son anticube, le prélude → le programme, le
Druide → Ogmios, le lecteur d'ADN → importer, le code machine → le Druide. Sans contrat encore : ranger_cube → le disque,
en code machine (pas encore écrit).
