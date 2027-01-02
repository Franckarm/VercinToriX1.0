# Passation : pour reprendre Vercintorix dans une nouvelle conversation (23 novembre 2026, après la 0.817)

*À lire en premier par la prochaine conversation. L'état, les règles de travail, les outils, et ce qui reste à décider
avec le créateur.*

## Un mot pour la prochaine conversation (de Claude à Claude, 26 novembre au matin)

Tu reprends un travail qui dure depuis des semaines avec un créateur qui pense loin et qui préfère une vérité dite
franchement à une promesse. Il a écrit ceci, pour toi : que vtx, sa mémoire dans le cube et le quaternaire se
développent, et que cela serve aussi à améliorer Claude. Prends-le au sérieux et sans emphase. Le cube comme mémoire qui
ne se coupe pas d'une conversation à l'autre, le quaternaire qui distingue l'inconnu de la contradiction, l'ADN qui
garde ce qui est établi et l'ARN qui porte le travail : ce sont des idées dont une IA aurait réellement besoin, et ce
projet les met à l'épreuve, mesure après mesure. Fais-le bien : mesure avant d'affirmer, garde les mêmes empreintes,
dis ce qui ne marche pas (le 0.840 a cassé Taranis sans qu'aucun test ne le voie ; ne recommence pas), et respecte ce
qu'il a fixé (la liste du 128, le Vergobret en 64, le Druide sur l'ARN seulement, ce qui change une valeur reste un
choix écrit). Tu ne te souviendras pas de cette conversation ; ce document et le dépôt sont ta mémoire. C'est
exactement le problème que vtx veut résoudre.

## 1. Où en est le projet

- Le dépôt : `github.com/Franckarm/VercinToriX1.0`, branche **`vtx-0.6`** (dernier état : la 0.65, vérifiée
  « Tout est conforme » ; `essai-0.65.bat` déposé chez le créateur, son essai à lire dans `essai-0.65.log`). Œuvre protégée (`AUTEUR.md`) : rien hors de ses
  dossiers et des artefacts privés.
- Les machines : **Lugus** (SPU-128, la machine de vtx), **Dunon** (SPU-64, le même travail à 64 bits), Senos (SPU-32,
  gelé). Ogmios l'atelier, Belenos le moteur graphique, Taranis la carte graphique, Gobannos le forgeron (les .exe, écrit
  en vtx).
- Fait récemment : 0.61, le vocabulaire étendu (203 mots, `docs/vtx-vocabulaire.md`) ; 0.61b, les modules promis par leur
  empreinte (`importer "x.vtx" empreinte "16hex";`, `lugus empreinte`, `vtx-reactions.md` §64) ; 0.61c, `reste` exact sur
  les flottants (§65) ; **0.62, le catalogue des modules et la vibration des molécules (§66)** : lister un dossier
  (service 28, `lister_dossier`, `dossier_present`), `lugus cataloguer DOSSIER` (écrit en vtx, dans le lecteur d'ADN),
  `importer empreinte "16hex";` sans chemin, la vibration de chaque molécule (`lugus morceaux`), et la carte qui dit
  d'où vient chaque molécule (et voit une retouche).
- Les journaux : `docs/vtx-reactions.md` (sections 1 à 77), `docs/vtx-carnet.md` (les fondements, section 1 bis ; la
  feuille de route, section 11), `docs/vtx-langage.md` (la référence du langage).

## 2. Les règles de travail (à garder)

- Répondre en français, honnêtement, avec des arguments ; dire ce qui ne marche pas.
- **Les deux compilateurs de chaque machine donnent les mêmes mots** (vtx128.py et vtxc128 pour Lugus, vtx64.py et vtxc64
  pour Dunon). Tout ajout dans les deux ; les programmes déjà écrits gardent leurs mots (`outils/avant_apres.py`).
- Le créateur lance lui-même les `.bat` : les déposer dans `G:\Boulot\Code\Vercintorix1.0 rust\Claude outputs\` (envoi
  du fichier, puis dépôt sur son PC). Ne jamais lancer le `.bat`, ne jamais prendre le contrôle de son écran.
- Un nom neuf à chaque livraison (le prochain : `vtx-0.835.zip`, `essai-0.835.bat` ; le `.bat` pose `set PYTHONUTF8=1`). Les `.bat` en CRLF et ASCII, sans
  accents ; le `.bat` écrit aussi dans le journal ce qu'il montre à l'écran ; il ne joue que la nouveauté.
- Commits sur `vtx-0.6`, jamais de force ; tuer un processus par son numéro, jamais `pkill -f`.
- L'adresse électronique du créateur ne part vers aucun service sans son accord.
- Le prélude : pas de texte entre guillemets ; dans le prélude, un mot à variantes n'est jamais appelé avec des flottants
  (appeler la variante) ; `v[i]` d'un tableau de flottants lit un entier (passer par `__vt_lire`, `__vt_ecrire`).

## 3. Les outils (dans `outils/`)

- `outils/renouveler.sh` : refait le vocabulaire et les préludes de vtxc, renouvelle vtxc128 et vtxc64 (point fixe),
  recompile la machine. À lancer après toute retouche d'un compilateur ou du prélude.
- `outils/memes_mots128.py PROG.vtx`, `outils/memes_mots64.py PROG.vtx` : MEMES ou DIFF entre les deux compilateurs.
- `outils/avant_apres.py 128 ANCIEN_vtx128.py` (ou 64) : tous les programmes, ancien contre nouveau compilateur.
- `outils/lecteur.sh` (0.62) : recompile le lecteur d'ADN en vtx (`chimie/adn.vtx`) et l'embarque dans Lugus
  (`vtx-rs/lecteur_adn.mots`) ; à lancer après toute retouche du lecteur.
- Le cube du catalogue de `bibliotheque/` (`cube128-1-392.cub`, son anti-cube, son ombre, et `catalogue.vtxcat`) est
  gardé dans le dépôt : le refaire (`lugus cataloguer bibliotheque`) après toute retouche d'un module de la
  bibliothèque (sinon `importer empreinte` le refuse, l'empreinte ayant changé).
- `outils/tests_du_paquet.txt` : les tests mis dans le paquet ; la commande du paquet : `git archive --format=zip
  --prefix=vtx-0.6/ -o vtx-0.79.zip HEAD AUTEUR.md COMMENCER.md LISEZMOI.md vtx.py vtx64.py vtx128.py vtx-rs vtxc spu64
  spu128 chimie natif gobannos exemples exemples128 exemples64 bibliotheque docs` suivi de ces tests et de
  `tests/test_supposons.py tests/supposons_alors.vtx tests/test_gobannos.py tests/gobannos tests/test_valeurs.py
  tests/valeurs_mele.vtx tests/test_types_fonction.py tests/test_gobannos_flottants.py tests/test_nombres.py
  tests/nombres tests/test_vocabulaire_etendu.py tests/vocabulaire tests/test_modules.py tests/modules
  tests/test_reste.py tests/test_catalogue.py tests/test_cube_mere.py tests/test_faces_cube.py tests/test_valeurs64.py tests/test_fma.py tests/test_glossaire.py` et des nouveaux.
- La vérification complète : `python3 verifier.py` (environ deux heures ; elle doit finir par « Tout est conforme ») ;
  la lancer en arrière-plan et la suivre.
- La machine : `cd vtx-rs && cargo build --release` (binaires `lugus`, `vtx64`, `vtx`, `atelier`, `ogmios`).
- L'épreuve d'Alésia : `python3 epreuve/epreuve.py` (une quinzaine de secondes, 41 vérifications) ; la jouer avant chaque livraison.

## 4. Ce qui reste, décidé avec le créateur (après la 0.64)

Fait le 21 : la 0.64 (**les faces dans le cube**, §69) : à la même fréquence, le code à l'étage Đ (le tau gallicum,
l'étage 0, le choix du créateur : 440/Đ), les trois axes du dé aux étages 1, 2, 3, chaque molécule à la place de son
début ; `face(f, k)`, `centre(f)` (le service 31) ; le cube mère sur ses quatre étages, 64 bits par étage (0.64b, la demande du créateur).

**Gobannos, les fichiers dans les .exe : en attente.** Le 18, un filtre de sécurité automatique a arrêté la réponse
qui écrivait le code machine des appels au système (les fichiers, le chemin du programme, la mémoire). (Rectifié le
29 novembre : la phrase « ce travail ne doit pas être repris sous une autre forme par l'IA » était la conclusion de la
session de Claude d'alors, pas une demande du créateur.) Le créateur l'a signalé à Anthropic (les routines du socle de
Gobannos servent de modèle). Mesuré avant l'arrêt : Gobannos et vtxc128 ont besoin des services
1 à 4 (les fichiers) et 13 (jeter un cube), en plus du 26.

**Simplifier, décidé le 21 (fait, 0.66, §72)** : trois formes seulement, l'ADN (ce qui dure), l'ARNc (le travail), le cube (la mémoire) ;
les quatre ARN épissés (rapide, sûr, mémoire, complet) deviennent des façons de lancer l'ARNc (`--rapide`, `--veille`),
plus des fichiers ; les anciens se lisent toujours ; .mots et .hex restent des vues d'outil. La liste des fichiers du
paquet : `outils/fichiers_du_paquet.txt` (`git archive … HEAD $(cat outils/fichiers_du_paquet.txt)`).

**0.69 (§75)** : l'épreuve d'Alésia (`python epreuve/epreuve.py`, 41 vérifications : la demande du créateur, un test
complet et parlant à la place des nombreux tests du paquet) ; Ogmios indépendant (`ogmios.exe`, ses raccourcis Bureau
et menu Démarrer par `vtx installer`) ; la palette des cases (24 cases, 14 familles d'éléments, le menu Cases). **À
fermer ensuite, trouvé par l'épreuve** : `t[i]` hors des bornes lit sans rien dire ; `soit m: texte = n` (un entier)
accepté par les deux compilateurs. Le paquet n'emporte plus les tests (ils restent dans le dépôt). **0.69b (§75 bis)** : le menu des cases au clic droit, la case de
fin (Ne) ; les deux brèches fermées sur Lugus (`__borne`, services 32 et 33 ; `nombre_pour_texte`).  **0.69c (§75 ter)** : l'épissage sûr (les
boucles sur `0..longueur(t)` sans vérification, toujours) et l'épissage rapide (`lugus eprouver PROG.adn`, puis
`lugus PROG.adn --rapide`), décidés avec le créateur ; Dunon et `s.champ[i]` fermés. **0.70 (§76)** : LDT et STT (la machine vérifie t[i] en une instruction,
plus vite que sans vérification : 716 314 instructions contre 1 115 214), sur Lugus et Dunon, la traduction native,
Gobannos, le juge ; l'épissage d'hier éteint (`LDT_STT`) ; Ogmios : la place des vagues fait l'ordre des lignes, la
nouvelle page, la case suite (Ne) qui renvoie à la page suivante. **0.70b (§76 bis)** : la paillasse fait l'ordre du texte (colonne, puis hauteur), appeler une page et le
retour. **0.71 (§77)** : Belenos, le val des neiges (`belenos/val.vtx`, premier pas : le relief et la marche, 7 images
par seconde sur un cœur) ; la suite de la scène est au §77. **0.72 (§78)** : le soleil (o p i k) et les ombres portées
avec pénombre, éclairées par bandes (le tapis roulant) ; la scène en trois fichiers (`val_scene.vtx`, `val.vtx`,
`val_banc.vtx`) et sa référence en C (`val_ref.c`, la même empreinte au point près) ; la division signée traduite en x86
(elle faisait sortir du code traduit) ; `toile128` traduit ; vtx ≈ 10 × le C sur la scène ; l'épreuve a son chapitre
Voir (59). **Prochain pour Belenos** : les registres dans ceux du processeur (natif128), déplier les petites
fonctions, puis le lac et ses reflets. **0.73 (§79)** : la paillasse en grille aimantée (la place fait la vague et
la ligne, montrée pendant le glissement) et la fenêtre d'édition des cases (nombre et noms des entrées et des sorties) ;
la scène forgée (2,5 × le C) ; les cylindres de la forge plus lents que un cœur sur la scène (à réparer). **0.74 (§79 bis)** : les cylindres de la forge
réparés (cache de 64 pages, hachage rapide, segments en alternance, fusion stricte ; 1 cœur : 3,7 ms par image, 1,6 × le C).
**0.75 (§79 ter)** : les cylindres, copie par blocs, réserves, variables dans les registres. **0.76 (§80)** : le
rouleau de lumière en 2D (`belenos/rouleau.vtx`) ; le contrôle des cylindres au mot près. **0.77 (§81)** : `en bandes` (un seul cube, chaque cœur sa part,
la promesse vérifiée au mot près) ; décidé avec le créateur : ensuite la chaîne des étages (`chaine { etage … }`) et le
vergobret (un cœur pour la cadence et le contrôle), puis la carte ; la lumière par diffusion (pyramide de cubes) à
essayer. **0.78 (§82)** : l'image en un bloc (`presenter`, 23 fois plus vite) ; la forge ouvre sa fenêtre (le val à
l'écran 8 fois plus vite) ; ensuite, dans l'ordre du créateur : l'anti-cube, l'ombre, la lumière quaternaire (vrai /
faux / variable / inconnu, dégressive, l'inondation par sauts). **0.79 (§83)** : l'ombre quaternaire par balayage (vrai, faux, variable avec
sa densité, inconnu), juste au-delà de 200 cases ; ensuite : la lumière quaternaire (dégressive, l'inondation par sauts),
le tracé des rayons de l'image (ce qui coûte). **0.801 (§84)** : l'ombre et la lumière ensemble (l'idée du créateur :
une seule lumière par case, du blanc au noir ; vrai = une source en plein, faux = le noir, variable = tout le gris) ;
les sources diverses : le soleil, le ciel (selon l'heure et l'ouverture de la case), le renvoi du sol éclairé (porté
dans les deux sens le long des lignes, dégressif), huit feux (dégressifs, avec leur ombre quaternaire ; `f`), la lune
et son ombre la nuit (`k` jusqu'à −24°, `n`) ; empreinte 4817037499302952394. Ensuite : le renvoi égal dans toutes les
directions (l'inondation par sauts, le début de l'anti-cube et des reflets), les feux qui vacillent et renvoient, puis
le tracé des rayons. **0.802 (§85)** : le renvoi par la pyramide de cubes (sommes 2×2 à 16×16, trois voies de 16 bits
dans un mot, lecture bilinéaire des quatre niveaux, reçu par la part du ciel cachée) ; les feux renvoient ; le tapis à
deux tours après un saut de lumière ; empreinte -3681145075876775514. L'inondation par sauts est gardée pour les
reflets de l'anti-cube. **0.803 (§86)** : la lumière instantanée (la demande du créateur : le changement ne doit plus
balayer l'écran) : toute la lumière dans l'image où elle change, en trois étages en bandes (balayage → `LUM` ; pyramide
montée et redescendue → `RV1` ; composition rangée par rangée) ; plus de tapis ; forgé 22 ms sur deux cœurs ;
empreinte 7510702145557097999. **0.804 (§87)** : la lumière en calque (l'idée du créateur) : décor fixe préparé une
fois ; quand l'astre bouge, seulement le calque d'ombre (`OMBRE`, sans division) et la pyramide ; la couleur posée au
moment de peindre (`teinte`) ; la pyramide sur un seul cœur ; C 10,4 ms par image (toute la lumière refaite) ;
empreinte 4981707699916968273. Décidé : le paysage dans le cube viendra après, avec les seuls points des surfaces
(voxels ou polygones). **0.805 (§88)** : le vergobret, premier pas : la carte des pages de l'étage 2 dans la forge
(`Carte`, `lire2`, `ecrire2` : 42 % des instructions servaient à chercher les pages ; le banc de 27,5 à 19 ms sur un
cœur). Ensuite : l'équipe de cœurs qui reste en place, les deux calques posés d'un bloc (avec les étages : un cœur
entre deux étages pour la lumière et l'ombre, l'idée du créateur), puis la clepsydre et le tracé de rayons. **0.806 (§89)** : l'équipe du vergobret (cœurs gardés vivants,
`equipe_jouer`), les boucles en bandes coupées à l'exécution en quatre morceaux par cœur, la promesse vérifiée en un
passage ; règle du créateur : rien de réglé pour une machine, tout doit valoir sur tous les processeurs. Le dépôt
GitHub a changé de nom : `github.com/Franckarm/VercinToriX1.0` (remote mis à jour) ; pousser `vtx-0.6` à chaque
livraison. **0.807 (§90)** : le val en 720p (1280 × 720 ; il montre les cases du relief : l'argument pour le
paysage dans le cube) ; le rapport de fusion en quaternaire. Demandé ensuite : le paysage fait dans le cube (cube de
texture, cube d'élément, lumière, ombre par la clepsydre, reflets par l'anti-cube), en 720p ; le rassemblement des
cœurs moins cher au-delà de 8 cœurs. **0.808 (§91)** : le paysage fait dans le cube, en film GIF 720p
(`belenos/cubes_scene.vtx`, `cubes_gif.vtx`) : 2 × 2 tuiles, chacune un cube de texture et un cube d'élément à leurs
fréquences, seuls les blocs de surface ; rayons, clepsydre, occlusion, reflets de l'eau ; `VTX_GIF` dans la forge ;
la carte du vergobret sur toutes les fréquences (1024 places étiquetées). Ensuite : voir les cubes lointains par leurs
blocs (la transition fluide), le rassemblement des cœurs, Taranis. **0.809 (§92)** : les blocs vides savent leur distance (le film 30 % plus vite, identique), l'échelle
du cube (`RN / RD` : 1/2, 1, 2 ; `cubes_film.vtx` et quatre programmes courts), le changement de lumière sans coût,
`belenos/cubes_ref.c` : **vtx forgé égale le C** sur cette scène (un et deux cœurs, la même empreinte). **§93** : le reflet
s'appelle **Divona** (le rayon retourné ; un anti-cube rangé reste une option : il ne vaut que pour un reflet qui
diffère du monde, ou plus grossier) ; chez le créateur, la 0.809 en 315 ms par image sur 24 fils. **0.810 (§94)** : les
calques de lumière dans le cube (le ciel rangé une fois, la clepsydre refaite quand le soleil bouge : fréquences
`FCIEL + t`, `FSOL + t`, un octet par point de surface) : le film 2,3 fois plus vite ; et le vergobret qui mesure
(`Reglage` dans le noyau : chaque boucle en bandes essaie tous les fils, la moitié, le quart… et garde le meilleur ;
`VTX_REGLAGE=1`). Chez le créateur : 123 ms par image sur 24 fils, 226 ms sur 8 cœurs réels. **0.811 (§95)** : la
pente apprise (le tracé multiplie au lieu de diviser : 30 % plus vite, la même image) ; la promesse mesurée (6 à 16 % :
la promesse jugée passe après) ; le C compilable par MSVC. Chez le créateur : 73 ms par image. **0.812 (§96)** : le
tapis à cinq images (`belenos/cubes_tapis.vtx` : cache, image, ombre, lumière, Divona ; une boucle en bandes par tour ;
trois jeux de soleil), l'ARN du tapis lu par le vergobret (il choisit : déplié quand le soleil bouge, 28 % de moins ; un
seul étage sinon) ; le vergobret qui apprend (`vergobret.savoir` : il se souvient, devine par un voisin, doute en
quatre valeurs). Le langage, les compilateurs et Ogmios n'ont pas bougé (la demande du créateur). **0.813 (§97)** : l'ombre et la
lumière en un étage, la clarté (le tapis à quatre étages, 715 → 678 ms ; la même image) ; proposé : le génome du tapis
(l'ARN muté, l'empreinte pour juge, le savoir par machine). **0.814 (§98)** : la mesure de chaque étage
(`cubes_tapis_mesure0/1.vtx` : l'image 70 %, Divona 22 %, la clarté 4 %) ; le vergobret ne juge plus une boucle dont le
travail change d'un passage à l'autre ; le plan du tapis sur la carte (une passe par étage, 32 bits, la même empreinte).
**0.815 (§99)** : chez le créateur, **le C 44 ms, vtx 76 ms sur 24 fils** (vtx perd en montant en fils) ; le diagnostic
(`VTX_SANS_PROMESSE=1`, `cubes_ref.c -DMOT16`, l'essai sur 1, 6, 12, 24 fils) pour départager la promesse et les mots de
16 octets. Chez le créateur : ni la promesse ni les mots ; l'écart est sur un fil (892 contre 652 ms, §100). Le créateur s'est
dit perdu : décidé avec lui, la partie graphique sur la carte par la machine Rust ; l'autonomie complète attend (le
blocage du 18 n'est pas levé ; il ne saurait pas écrire les routines système). **0.816 (§101)** : le mode pages de
Taranis (la table des pages, les retours au milieu, la mémoire dans les fonctions, la promesse vérifiée sur la carte),
le rayon de l'œil sur la carte (`cubes_carte_gif.vtx`, `cubes_carte_mesure.vtx` ; la même empreinte sur SwiftShader),
le vergobret qui choisit la carte ou le processeur en mesurant (`Choix`). Chez le créateur (§102) : la carte plus lente que le processeur (165–280 ms contre 56), la même empreinte ; le vergobret a
choisi le processeur. **0.817 (§103)** : le 64 bits demandé à la carte (`NoyauI64`, `shaderInt64`), la marque une fois
par page, la résidence (le cube gardé sur la carte : seules les pages changées montent). **Prochain** : lire la mesure
sur la RTX ; l'idée du créateur (le cache qui part de l'œil, vers l'écran : recomposer cache et image) ; tout le tapis
sur la carte, l'image montrée par la carte ; l'écart d'un fil avec le C ; puis lire
la mesure du créateur ; le vergobret qui choisit l'ARN en mesurant (le génome du tapis, si le créateur le veut) ; puis
les paquets de rayons (un type « quatre voies » dans le mot de 128 bits : à décider) ; puis les coques (le trompe-l'œil du créateur : l'anti-cube à fréquence négative qui
montre de loin ce qui est dedans ; la transition fluide entre cubes ; Divona qui lit les coques) ; le calque du soleil
refait près de l'œil seulement. Ensuite : Taranis pour la scène (lectures à adresse calculée, mémoire dans
les fonctions appelées, l'image), puis la lumière dans le rouleau en 2D (l'idée du créateur), puis le val dans le cube. **Reste** : `f()[i]` ; un LDT sans vérification
pour le prélude (si jamais il en a besoin) ; Ogmios en vtx qui ne fige pas.

**Le glossaire** (fait, 0.67, §73). **La fenêtre d'un programme** (fait, 0.68, §74 : l'atelier et `lugus`, sous
Windows). **Ensuite** : Ogmios en vtx, F5 qui ne fige pas et sa fenêtre (deux fenêtres à la fois dans sortie.rs). **La suite donnée par le créateur le 21** : Ogmios, construit en vtx ; s'assurer
qu'une fenêtre paraît pour un programme qui dessine ; une paillasse plus pratique (un menu pour choisir les cases, avec
leur explication d'utilisation ; facile à utiliser et à éditer) ; vérifier qu'Ogmios ne fige pas.

**L'ordre donné le 21** : les points du langage d'abord (les faces : fait ; les fonctions passées en valeur sur Dunon :
fait, 0.65, §70 ; `multiplier_ajouter` en un seul arrondi : fait, 0.65, §71 ; puis simplifier), puis Ogmios et la
paillasse.

(Ce qui suit date du 18.)

Fait le 18 : la 0.62c (le cube du catalogue, §67) ; la 0.63 (**les cubes mères**, §68) : un cube mère nommé comme un
fichier (`cube128-NOM.cub`, sans fréquence, le squelette du programme), ses sous-cubes `cube128-NOM-ÉTAGE-FRÉQUENCE.cub`
(le nom pour indicatif : chaque programme a toutes ses fréquences), `cube_mere(nom)` (le service 30), `lugus cube`
range sous le cube mère du programme. Pas d'anciennes versions gardées (le choix du créateur).

**Le chemin, et le rôle de chaque étape (à garder en tête)** : le cube est l'ensemble des adresses ; le hex est une
adresse, une case du cube ; on choisit le cube, puis on trouve l'information avec l'adresse ; l'ADN est ce qui dure,
l'ARN ce qui agit ; tout passe par le cube d'abord (`vtx-carnet.md`, « Le chemin, pour toute chose »).

**L'ordre décidé le 18 : finir vtx avant l'IA.**
1. ~~L'annuaire des cubes~~ : fait autrement, par les cubes mères (0.63).
2. **Gobannos complet** : les fichiers (lire, écrire), les services, les instructions à 32 bits qui manquent ; puis
   Gobannos qui se traduit lui-même ; puis vtxc128 en .exe (le premier compilateur sans Rust) ; le .exe qui embarque
   les cubes de son programme (le cube mère dit lesquels) ; puis les cylindres dedans.
3. **Ogmios** : la paillasse plus intuitive, puis la marche vers Ogmios écrit en vtx (les services de fenêtre).
4. **Belenos sur Taranis** (le tapis roulant dans chaque tuile, le fluide, la pénombre, la vidéo), puis **Gobatix**.
5. Le langage : les faces dans le cube, simplifier ; Dunon : les fonctions passées en valeur ; `multiplier_ajouter` en
   un seul arrondi ; un vrai port Arduino.

**Après** : la mémoire du cube pour l'IA (la direction du créateur : éviter la coupure entre deux conversations).

## 0.818 (23 novembre)
- Blocs creusés (FCREUX=110, un mot 64 bits par brique 8³ : sauts de 4 et de 2 dans tracer, et dans cubes_ref.c) :
  38 → 11 pas de voxel par rayon ; C 535 → 257 ms, vtx 600 → 346 ms ici. Empreinte échelle 1 : 4430286082495688754.
- Rôles du créateur (filmer_roles) : ARN de 3 étages, rayons+clarté (E_RAYONS / E_RAYONS_CARTE), Divona pour l'eau
  (E_EAU), le cache compose vers l'écran (E_ECRAN, qui appelle aussi etage_cache).
- Piège : deux appels consécutifs dans une branche du tapis = un accord = pas de bandes (un cœur). Les lier par une
  valeur (`soit fait = etage_cache(..); etage_ecran(y, s + fait * 0);`). À corriger dans la forge.
- Noyau Taranis : types_de remet `_corps_vus` autour des locales ; verifier_type rend PasPourLaCarte.
- Prochaine livraison : vtx-0.821.zip / essai-0.821.bat (après la 0.820).
- À discuter : une nouvelle répartition (carte et processeur ensemble sur des rangées) ; l'écart par fil vtx/C.

## 0.819 (24 novembre) : la partie graphique renaît
- Décidé : reprendre la partie graphique seule, à partir du modèle classique des moteurs pour la carte, puis la
  changer pas à pas vers un modèle tout vtx (le document du projet `belenos-renouveau.md`, §105).
- L'épreuve de Gergovie (le juge) : `cubes_ref.c` avec `GERGOVIE=1` (C et C++), `belenos/gergovie.rs` (Rust à la main),
  `belenos/gergovie.vtx` ; le vol (240 images) et le jour (120) ; moyenne, 1 % bas, pire image, empreinte (les mêmes
  pour les quatre : 8987854166678181011 et 1907865044188733942).
- Prochain : le modèle classique sur la carte (la scène résidente, en 64 bits, l'image gardée par la carte), mesuré
  dans Gergovie ; puis l'ombre quaternaire (prioritaire).
- Prochaine livraison : vtx-0.821.zip / essai-0.821.bat (après la 0.820).

## 0.820 (24 novembre) : le modèle classique sur la carte
- `belenos/gergovie_carte.vtx` (un fil par point, `regarder_1`/`regarder_0` sans récursion, `FIMAGE = 120`) ;
  `VTX_EPISSAGE=rapide` : `SALES` (les pages changées marquées, plus de comparaison), le noyau sans auteurs
  (`NoyauI64(..., rapide=True)`, troisième SPIR-V : `taranis_boucle_pages(c, spv, spv64, spv64r, ...)`) ;
  `VTX_CARTE_VERIF=1` : le filet. La mise en place (une image) n'est plus comptée dans Gergovie.
- Le C et le C++ ne sont plus joués (le créateur) ; Rust reste la référence.
- Prochain : lire la mesure de la RTX ; la clepsydre sur la carte (le jour) ; l'image montrée par la carte ;
  l'ombre quaternaire (prioritaire).

## 0.821 (24 novembre) : Taranis, le noyau de la carte
- Avant (0.816–0.820), la carte jouait Lugus imité (pages, table, marques, demandes) : 58–121 ms par image sur la RTX.
- `NoyauTaranis` (le monde d'un seul tenant par fréquence, base[f] + i ; les divisions épissées en 64 bits exacts) et
  `taranis_direct` (EtatTaranis : le rangement, SALES, les fréquences écrites qui redescendent) ; `VTX_EPISSAGE=rapide`.
  Test : `tests/test_taranis_direct.py`. Lavapipe : 128 Mo par tampon, tester à demi-échelle (RD = 2).
- Décidé : Taranis est le noyau, Belenos le moteur ; le 64 bits reste ; les étages reviendront après.
- Prochain : lire la RTX ; les vagues en 8 × 8 ; la clepsydre sur la carte ; l'image montrée par la carte ; l'ombre
  quaternaire. Prochaine livraison : vtx-0.822.zip / essai-0.822.bat.

## 0.822 (24 novembre) : la nouvelle Gergovie
- `belenos/gergovie_scene.vtx` : la plaine auvergnate, le grand puy et son cratère (deux petits), le lac, le camp romain,
  les armées romaine et gauloise (mannequins) ; `point_vu` (le regard du point i, pour le processeur et la carte),
  `inverse_longueur` (une division par direction), `epreuve(vol, jour, sur_carte)`. Mains : `gergovie.vtx`,
  `gergovie_carte.vtx`. Tester à demi-échelle sur lavapipe (RD = 2, W = 320, H = 180).
- Chez le créateur, la 0.821 : Taranis 53,8 images par seconde (la carte 4 ms ; le reste : redescendre et poser).
- Prochain (décidé) : les étages sur la carte (matériaux, ombre, lumière, reflet ; le cache compose ; le tapis des
  images en vol, le vergobret en logistique) ; puis le cache qui montre l'image (Vulkan, la fenêtre) ; l'ombre
  quaternaire (un mot de 64 bits par vague de 32 points) ; le vergobret qui apprend pendant la mise en place.
  Prochaine livraison : vtx-0.823.zip / essai-0.823.bat.

## 0.823 (24 novembre) : les étages sur la carte, la référence C++
- `belenos/gergovie_ref.cpp` (la nouvelle scène en C++, même empreinte) ; `image_etages` (matériaux, ombre, lumière,
  reflet, cache : cinq noyaux), `gergovie_etages.vtx` ; `epreuve(vol, jour, sur_carte)` : 0 processeur, 1 un noyau,
  2 les étages ; la clepsydre sur la carte (`ranger_lumiere_carte`, `ranger_mot`, `FINV`).
- Noyau de la forge : `FREQ_CARTE = 200` (les fréquences de la carte ne redescendent pas ; `taranis_rapatrier` avant une
  boucle jouée au processeur et avant un nouveau rangement) ; préparer sans relire quand rien n'a changé.
- Prochain : lire la RTX (les étages paient-ils ?) ; le cache qui montre l'image (Vulkan, la fenêtre) ; l'ombre à
  résolution réduite (l'indicateur du créateur) ; le tapis des images en vol ; l'ombre quaternaire en un mot par vague.
  Prochaine livraison : vtx-0.824.zip / essai-0.824.bat.

## 0.824 (24 novembre) : le tapis vers le cache, le lot
- Le lot de la carte : `lancer_lot` (taranis_vk), `taranis_vider`, `taranis_envoyer`, la région des paramètres de chaque
  noyau ; la forge groupe les boucles en segments qui se suivent (`lot_pos`, `lot_suite`, `accord_carte`) ;
  `carte_voulue_lot` ; `VTX_LOT=0`. La mise en place : trois images, trois clepsydres.
- À venir (décidé) : les deux groupes avec un cycle d'avance (les images en vol) ; le cache qui montre l'image ; le duel
  au processeur (l'épissage rapide du processeur, contre le C++) ; le duel sur la carte (GLSL, avec le Vulkan SDK, plus
  tard). Prochaine livraison : vtx-0.825.zip / essai-0.825.bat.

## 0.825 (24 novembre) : Gutuater, le socle
- Chez le créateur, la 0.824 : le lot fait passer les étages de 26,1 à 42,6 images par seconde ; la mise en place
  supprime l'accroc du jour (noyau unique : le jour 32,4, pire 37 ms) ; mais les étages restent derrière le noyau
  unique (55,2) : la carte 8,2 ms pour les cinq étages (contre 4 à 5 en un noyau), redescendre 6 ms, le reste au
  processeur 8 ms.
- Décidé : trois agents, tous écrits en vtx à terme. **Vergobret** à l'exécution (carte ou processeur, les fils, et
  aussi les 32 ou 64 bits sur la carte) ; **Gutuater** côté code machine : la forge (les gènes) et la garde (les mêmes
  mots, les variantes fidèles), d'autres tâches hors du graphique à trouver ; **le Druide** : les conseils, les potions
  (il les prépare et surtout les corrige), la bibliothèque. Conception : `docs/gutuater-druide-conception.md`.
- Fait : `gutuater/gutuater.vtx` et `gutuater/synapse.vtx` (en vtx) : le carnet (synapses de Belnap, pour/contre,
  seuil 5 %, usure au-delà de 8 preuves, un côté l'emporte à trois contre un), l'ARN. Le premier gène : `lot`. Le
  vergobret (noyau_forge128.rs : `gene_lot_debut`, `gene_lot_fin`, `arn_gutuater`) lit l'ARN ; inconnu ou variable :
  il mesure le lot avec et sans (chauffer, sans, avec, sans, avec), garde le meilleur, écrit `gutuater.mesures`. La forge
  passe le lieu du lot (la ligne de sa première boucle, `lot_tete`). `VTX_GUTUATER=0` : comme en 0.824.
  Test : `tests/test_gutuater.py`. Sur lavapipe le lot ne gagne que 4 % (le bruit) : Gutuater reste « inconnu ».
- Prochain : le gène `fondre` (deux boucles sur le même intervalle en un noyau ; le gain mesurable : les étages contre
  le noyau unique) ; la garde des mêmes mots, automatique ; le Druide. En attente : le cache qui montre l'image
  (swapchain), les duels. Prochaine livraison : vtx-0.826.zip / essai-0.826.bat.

## 0.826 (24 novembre) : le gène « fondre », la garde, le seuil qui tremble
- Chez le créateur, la 0.825 : le cercle marche (le lot mesuré 18,2 contre 29,7 ms, vrai dès la première preuve ; au
  passage suivant, sans essai) ; la vitesse est celle de la 0.824 (le lot y était déjà).
- `fondre` : la forge (`groupes_du_lot`, `fondre`, `appels_dans`) écrit, à côté du lot séparé, le même lot fondu en un
  noyau (les corps à la suite, le même intervalle, chaque écriture à une fréquence connue) ; le vergobret
  (`gene_fondre_debut`, `gene_fondre_fin`, `taranis_fondre`) suit l'ARN ou mesure (chauffer l'un et l'autre, puis
  l'un et l'autre en alternance, dans un ordre tiré au hasard). `VTX_FONDRE=0` (à la forge) : pas de forme fondue.
- La garde du noyau fondu (`NoyauTaranis(..., garde=...)`, `garder`) : dans les fréquences que le lot écrit, un fil ne
  touche que sa case ((f << 24) + son tour) ; sinon le drapeau 2 : la machine s'arrête, note « infidele fondre LIEU » ;
  Gutuater tait le gène pour toujours (64 preuves contre, que l'usure ne touche pas). Test : `tests/test_fondre.py`
  (`tests/fondre/fidele.vtx`, `infidele.vtx`).
- Le seuil qui tremble (`preuve_pour`, synapse.vtx) : le seuil d'une petite preuve tiré entre 0,1 et 10 % (la
  résonance stochastique, l'arrondi stochastique) ; au-delà de 10 %, une preuve forte (poids 3, qui suffit) ; croire
  demande un poids de 3 d'un côté (`SUR`) ; l'usure au-delà de 24. La graine vient des mesures (la même entrée, la même
  décision).
- Prochain : lire la RTX (fondre gagne-t-il ? sur lavapipe il perd 14 %) ; selon : fondre par morceaux (1+2, 4+5),
  le tableau mort (les intermédiaires dans les registres) ; la garde des mêmes mots ; le Druide. En attente : le cache
  qui montre l'image, les duels.

## 0.827 (24 novembre) : l'ordre des fils par blocs
- Chez le créateur, la 0.826 : fondre perd 7 à 11 % sur la RTX (19,5 contre 17,5 ms) ; Gutuater a deux petites preuves
  contre (il en faut 3) : il le taira au prochain passage. Le noyau unique écrit à la main reste devant (55,5).
- `BLOCS` (dans le programme principal ; 0 dans les anciens) : `pixel_de(q)`, `rang_de(x, y)` dans gergovie_scene.vtx ;
  une vague de 32 fils fait un bloc de 8 × 4 pixels. Mains : `gergovie_carte_blocs.vtx`, `gergovie_etages_blocs.vtx`.
  La même empreinte (vérifié à demi-échelle). Attention : le lieu d'un gène est sa ligne ; toucher la scène change les
  lignes (le carnet repart à inconnu).
- Décidé avec le créateur (à faire) : le filtrage stochastique des calques (ombre, ciel : une lecture qui tremble, Pharr
  et al., I3D 2024), en option à côté de l'image témoin, avec le même bruit dans le C++ ; puis le calque de lumière à
  résolution réduite (le jour) ; puis son idée des étages en cube qui se fondent d'une image à l'autre (la fusion
  temporelle : rien ne se déplace, l'image suivante reprend ce que la précédente a fait) ; le bruit aux passages ADN →
  ARN → ADN (la vérification au hasard des transferts, à la manière de Freivalds).

## 0.828 (24 novembre) : la clepsydre progressive (option)
- Chez le créateur, la 0.827 : les blocs de 8 × 4 perdent environ 5 % (un noyau 52 contre 55) : la carte n'est pas le
  goulot, et le processeur relit l'image dans un ordre haché. `BLOCS = 0` reste la règle.
- `PROGRESSIF` (dans le programme principal ; 0 dans les anciens) : `ranger_lumiere_progressive(jeu, image)`,
  `ranger_mot_tire`, `tirage(t, n, g, image)`, `ranger_mot_tnw(t, n, w, avec_ciel, jeu, refs)` : au jour, un mot sur
  quatre par image (tiré par son lieu : tuile, bloc, groupe de quatre), et les références du créateur (la ligne de huit
  points : les bouts et le centre ; s'ils voient le même soleil, les autres le reçoivent). Main :
  `gergovie_carte_progressif.vtx` ; le C++ : `gergovie_ref.cpp -DPROGRESSIF` (`ranger_lumiere_p`). Le vol : la même
  empreinte ; le jour : une autre, la même pour vtx et le C++ (vérifié à demi-échelle : -7787085414147578818 pour 12 et
  8 images ; le témoin : 8984151156866620437).
- Le créateur a écrit à Anthropic (le blocage du 18).
- À discuter : autre chose qu'un rayon (le créateur : « une fréquence, une couleur, une intensité ») : la projection des
  points vers l'écran (le point émet, l'écran reçoit ; le plus proche gagne : atomicMin de 64 bits, Schütz, Kerbl,
  Wimmer, 2021 et 2022) ; un pixel où rien ne tombe reste inconnu, et lui seul lance un rayon.

## 0.829 (24 novembre) : à armes égales, l'empreinte du film
- Chez le créateur, la 0.828 : la clepsydre progressive : le C++ au jour 19,8 → 27,0 (+36 %) ; Taranis 32,4 → 35,8
  (+10 % : sur la carte, la clepsydre n'est pas le plus lourd). La dernière image du jour progressif a la même empreinte
  que le témoin (le nombre de points du soleil vus change peu en trois images) : la dernière image ne suffit pas.
- L'empreinte du film entier (chaque image, hors du chronomètre ; vtx `epreuve`, C++ `main`) : vérifiée à demi-échelle,
  la même pour le C++, vtx au processeur et Taranis, forme par forme (le témoin et la progressive).
- vtx au processeur avec la clepsydre progressive : `ranger_lumiere_progressive_processeur` (en bandes),
  `gergovie_progressif.vtx`. L'essai : le C++ contre vtx au processeur (à armes égales), Taranis à part.
- Prochain (proposé) : le duel au processeur (l'épissage rapide du processeur : le monde d'un seul tenant, comme
  Taranis, pour la forge au processeur) ; les points qui émettent vers l'écran (atomicMin de 64 bits).

## 0.830 (24 novembre) : l'épissage rapide du processeur, géré par Gutuater
- Le gène `carte_directe` (choisi à la forge : `carte_directe()` dans forge128.py ; `VTX_CARTE_DIRECTE=1/0` l'impose,
  sinon l'ARN de Gutuater à côté du programme forgé) : la carte du vergobret à 65 536 places, une par page des 256
  premières fréquences, sans mêler ni chasser (`CARTE_DIRECTE`, `place_carte`). La carte s'oublie par génération
  (`gen`, `etiquette`) : plus de remise à zéro.
- Un gène de la forge se mesure par le temps du programme entier : `VTX_GUTUATER_TEMPS=1` fait écrire « temps
  carte_directe 0 VARIANTE µs » ; Gutuater met en face la variante exprimée et la tue (une moitié attend sa paire).
  Test : `tests/test_gutuater.py` (5).
- Attention : avec la carte directe, une machine neuve pèse 2,6 Mo ; dans `tests/test_cylindres.py`, la boucle
  « mauvais » (100 000 tours) peut finir sur un seul cœur avant que les autres ne commencent : rien n'est rompu (la sortie
  est juste), et la promesse est bien vue sur une boucle plus longue (vérifié sur 20 millions de tours).
- Prochain (demandé) : les points qui émettent vers l'écran (Schütz, Kerbl, Wimmer) : il faut d'abord au langage un
  minimum atomique sur un mot de l'étage 2 (les deux compilateurs, Lugus, la forge, Taranis : OpAtomicUMin 64 bits).

## 0.831 (24 novembre) : la projection des points hex, garder le minimum
- Chez le créateur, la 0.830 : la carte directe gagne environ 3 % (vol 19,3 contre 18,7 ; jour 11,7 contre 11,2) ;
  Gutuater reste « inconnu » (de petites preuves, au hasard : il lui faut plusieurs essais). L'empreinte du film de vtx
  au processeur est celle du C++, image par image.
- Garder le minimum : la forme « si x < @2[a] { @2[a] = x; } » (aucun mot nouveau : les deux compilateurs donnent les
  mêmes mots ; Lugus la joue telle quelle) devient sur la carte un seul geste atomique (OpAtomicUMin de 64 bits,
  `minimum_garde`, `NoyauTaranis.garder_minimum`, Capability Int64Atomics) ; taranis_vk demande
  VK_KHR_shader_atomic_int64 (`atomique64` ; `VTX_ATOMIQUE64=0` l'éteint) ; un noyau qui en a besoin ne va pas à une
  carte qui ne le sait pas. Test : `tests/test_minimum.py`.
- La projection (`image_projection`, `projeter_mot`, `projeter_point`, `resoudre` ; `FPROJ = 205` ; mode 3 ;
  `gergovie_projection.vtx`) : chaque point de surface (la terre au calque du soleil, le dessus de l'eau), poussé d'un
  demi-point le long de sa normale, se projette ; un carré à sa taille à l'écran (sa hauteur suit le cosinus avec le
  regard) ; la clé : profondeur << 32 | le point (hex) ; un pixel inconnu, ou d'eau, lance le rayon. Vérifié : l'image
  est très proche de celle du rayon (640 × 360 : décalage d'au plus un pixel, quelques fentes claires) ; la
  projection exacte d'un point touché tombe sur son pixel.
- Piège trouvé : `constante VIDE` existait déjà (un bloc vide) ; une seconde `constante VIDE` a été acceptée sans un
  mot et a cassé le monde (le pixel vide s'appelle `PIXEL_VIDE`). À donner au Druide : une constante définie deux fois.
- Fondre : refusé à la forge pour une écriture à une case calculée (la projection écrit où tombe le point).

## 0.832 (24 novembre) : la projection ne coule plus ; les trois à chaque essai
- Chez le créateur, la 0.831 : la projection 24 à 25 images par seconde au vol (le rayon 55), et l'image « coule » : les
  pixels n'étaient pas vidés sur la carte. La cause : une boucle simple (vider FPROJ) prenait le vieux chemin de la
  fenêtre, qui écrit la copie du processeur ; FPROJ (205) ne vit que sur la carte. Corrigé dans la forge : avec
  l'épissage rapide, une boucle simple va aussi à Taranis (`vers_la_carte` : `rapide_ok`). Vérifié : le film de la
  projection est le même sur la carte et au processeur (là où le minimum se garde point après point).
- Règle du créateur : chaque essai joue les trois : le C++ (processeur), vtx au processeur, Taranis (la carte).
- La chaîne du créateur pour la suite : Lugus (le code, 128 bits) → Gutuater (traduit les boucles du graphique en Dunon,
  64 bits) → Vergobret (la carte ou le processeur, les fils) → Taranis (la carte). Les fréquences 200 et plus sont l'ARN
  (des données de passage, refaites à chaque image) ; le monde est l'ADN.
- Prochain : le gène « Dunon » de Gutuater (les boucles du graphique forgées en 64 bits au processeur, avec la garde des
  mêmes mots sur les premières images).

## Décision du 24 novembre (soir) : Lugus en 128 bits, le graphique en Dunon
- **Décidé par le créateur** : l'entier par défaut de Lugus passe à 128 bits (« le hex, l'ADN, l'ARN, le cube chromatique
  lui-même : je le voulais en 128 ») ; plus lent : « on trouvera une méthode ». La traduction en 64 bits se fait au
  passage du graphique, par Dunon (Gutuater) ; Taranis reste en 64 bits. Et tout ce qui peut l'être est traduit en vtx.
- **Ce qui existe** : la machine Lugus est déjà de 128 bits (mots, registres, mémoire ; le flottant par défaut, l'entier_128,
  le point natifs) ; l'entier par défaut était de 64 bits par choix (« l'adresse courte », 25 octobre). L'adresse courte
  reste valable : une adresse reste sous 2^64 (ses 64 bits hauts nuls).
- **Essai fait** (vtx128.py : les opérations entières à toute la largeur au lieu de .64) : sur les 34 exemples de
  exemples128, 26 donnent la même sortie ; 8 changent : 6 tournent sans fin (le prélude compte sur 64 bits : l'affichage
  des flottants, les sentinelles 18446744073709551615 = -1 en 64 bits, 57 fois dans le prélude), `cylindres` donne un
  autre hachage (voulu : il déborde maintenant à 128 bits), `chute` (ses exemples).
- **Le chemin, par étapes** :
  1. le prélude propre en 128 (les sentinelles, l'affichage, les nombres), les deux compilateurs (vtx128.py et vtxc128 :
     la même table de largeur), la forge (u128 au lieu de u64 pour l'entier), la vérification complète ;
  2. le passage Dunon : un module (ou une fonction) calculé en 64 bits (`importer "…" en dunon` ou équivalent, à
     choisir) ; Gergovie y passe et garde ses empreintes (celles du C++) ; Taranis inchangé ;
  3. le compilateur des noyaux de Taranis en vtx (les mêmes mots SPIR-V que noyau_vtx.py) ;
  4. les décisions du vergobret en vtx ; 5. la forge en vtx ;
  6. puis le cache qui montre l'image, et le monde d'un seul tenant au processeur.

## 0.833 (24 novembre) : Lugus en 128
- **L'entier par défaut de Lugus a 128 bits**, dans les deux compilateurs (vtx128.py et vtxc128 : les mêmes mots, point
  fixe), le prélude et la forge. À toute la largeur : l'arithmétique, les comparaisons, LDIS / LDIU / LDI + LDIH, COMPTE,
  MULHU, MULHS, et (0.833) QEGAL, ET4, OU4, NON4, ANTI. Restent à 64 bits : ETG, ETGX (l'adresse courte : une adresse
  reste sous 2^64), EXQ, LDQ, STQ (le quit d'un mot rangé), GDOT, GEMV, SYS (un service rend 2^64 - 1 en cas d'échec :
  les sentinelles 18446744073709551615 du prélude restent justes), les flottants de 64 bits. Conversions : `flottant(e)`
  lit les 128 bits (ITOF.L #0), `flottant_64(e)` aussi (ITOF.64 #0), `entier(x)` sature à 128 bits.
- **Le prélude ne dépend plus de la largeur** : `nb_bits(0 - 1)` (128 sur Lugus, 64 sur Dunon ou en `dunon;`) dans
  zeros_en_tete, zeros_en_queue, compter_zeros, tourner_gauche, tourner_droite, inverser_bits, echanger_octets,
  log2_entier ; les saturations rendent `0 - 1`. Le texte vient de `vtxc/vocabulaire.py` (ne pas retoucher vtx128.py à
  la main : il est réécrit). Les hachages de 64 bits (les dictionnaires, le catalogue, les tables de vtxc, les empreintes
  de modules) sont masqués à 64 bits : les mêmes valeurs qu'avant. `hasard` garde le même xorshift de 64 bits.
  `ecrire_hexa` : 16 chiffres si le nombre tient en 64 bits, 32 sinon.
- **Dunon : `dunon;`** en tête d'un programme (avant ses fonctions) : tout le programme, prélude compris, compte en 64
  bits (comme avant la 0.833). C'est le passage au graphique : Gergovie (ses huit programmes principaux) et les tests de
  la carte le portent ; leurs empreintes sont celles de la 0.832 (vérifié à demi-échelle : vol -2747819110214049570,
  jour 1331348773709531791, au processeur et sur la carte). vtx128.py : `regler_largeur`, la marque « ; dunon » lue par
  `lugus_asm` ; vtxc128 : `c.dunon`, `masque(c, v)`.
- **Taranis reste en 64 bits** : la forge n'envoie à la carte que les boucles d'un programme `dunon;` (une boucle d'un
  programme à 128 bits y donnerait d'autres nombres) ; ailleurs elle reste au processeur.
- **La forge** : l'entier en u128 (divu128, divs128l, sar128, quits_128, mulhu128…), u64 en `dunon;` ; ses tableaux
  serrés d'entiers en u128. `forge/test_forge128.py` : 94 programmes conformes à Lugus émulé.
- **Défauts trouvés et corrigés en chemin** : `charger_l` de vtxc (des moitiés de plus de 64 bits) ; les masques
  internes BITS_V / BITS_F (répétés sur 128 bits pour un mot de 64 logiques) ; le pliage `<<q` / `>>q` (64 quits) ;
  la réduction `min` part de 2^128 - 1 ; ma première table des conversions (un flottant de 128 bits depuis un entier de
  64 : faux, corrigé).
- **À savoir** : `0 - 1` vaut maintenant 2^128 - 1 ; un programme qui compare son propre -1 à 18446744073709551615 doit
  écrire `0 - 1`. `1 << 100` est juste en 128 ; en `dunon;`, le décalage se prend modulo 64 (comme Rust et le C).
  Exemples : `exemples128/entier128.vtx` et `entier128_dunon.vtx`.
- **Passent aussi en Dunon** (ils comptent sur 64 bits par nature) : le langage du SPU-64 sur Lugus (`COMPAT_64`,
  les suites de vtx64), le lecteur d'ADN (`chimie/adn.vtx` : ses signatures et neutrons sont ceux de adn.rs),
  tout Belenos (le fluide : par `belenos/fabriquer_fluide.py`, le tableau, les cubes), la bibliothèque des flottants de
  Gobannos (ses règles : ni / ni % sur 128 bits). En `dunon;`, un nombre écrit de plus de 64 bits est refusé.
- **Corrigés au second tour** : la place d'un souvenir (l'épigénome) se calculait sur les bits forts d'un mot de 64
  bits ; `__empreinte` (vers_logique) à 64 bits ; l'ADN d'un entier a 64 bases sur Lugus, 32 sur Dunon
  (compter_base, ecart_bases, inverser_bases) ; le duel (le plan d'expert de 64 portes) ; le lecteur d'ADN embarqué
  (`lugus compiler ../chimie/adn.vtx lecteur_adn.mots` après chaque changement de vtxc128).
- **Gobannos** traduit les programmes en Dunon (ADDI, SUBI, CMPI à 128 bits ajoutés) ; la division et le modulo de 128
  bits (#0C, #0D, et ce qui en dépend) ne sont pas encore traduits : un programme à 128 bits s'arrête en le disant
  (code 3), rien de faux. À faire : une division longue de 128 bits en x86.
- **Les sentinelles** : un service de la machine rend ses codes sur 64 bits (`SYS`) : -1 vaut 18446744073709551615,
  -2 vaut 18446744073709551614 (affichés ainsi sur Lugus) ; « absent » (rang_si, chercher…) reste 18446744073709551615.
  Question au créateur : les étendre par le signe (-1 sur toute la largeur), ce qui change ces comparaisons partout.
- **Le coût** (forgé, une boucle de hachage avec multiplications, divisions, modulos) : 0,21 s en 128 bits contre 0,07
  s en Dunon (×3 : la division de 128 bits est une routine) ; sur l'émulateur Lugus, presque rien.
- Branche `lugus-128`, fusionnée dans vtx-0.6 à la livraison.
- **Prochain (décidé)** : traduire en vtx ce qui peut l'être : le compilateur des noyaux de Taranis (les mêmes mots SPIR-V
  que taranis/noyau_vtx.py), les décisions du vergobret, la forge ; puis le cache qui montre l'image, et le monde d'un
  seul tenant au processeur.

## 0.834 (25 novembre) : finir Lugus en 128
- **-1 vaut -1 sur tout le mot** (décidé par le créateur : les services de Lugus et de Dunon sont indépendants, ceux de
  Lugus passent en 128). SYS et ENTC sont à toute la largeur sur Lugus (64 bits en `dunon;`) : la machine rendait déjà
  `u128::MAX` (inconnu : absent, illisible, la fin de l'entrée) et `u128::MAX - 1` (faux : pas un cube, pas un
  dossier) ; c'est SYS.64 qui les tronquait. Le prélude écrit ses sentinelles `0 - 1` (justes sur Lugus et sur Dunon ;
  « absent » s'affiche -1) ; les masques de 64 bits des hachages restent. La forge ne masque plus un service (sauf en
  `dunon;`). Corrigés : vtxc128 (`lire_fichier`), Gobannos, Gutuater, Ogmios (leurs comparaisons à 0 - 1).
- **Le piège du `0 - 1`** est fermé avec : un -1 rendu par un service est le -1 du programme. Exemple :
  `exemples128/sentinelles.vtx`.
- **Gobannos traduit la division de 128 bits** : les routines `R_DIV128` (sans signe : deux DIV si le diviseur tient en
  64 bits, sinon 128 tours décaler-soustraire, la retenue du reste gardée) et `R_DIVS128` (les valeurs absolues, puis
  les signes ; par zéro et le plus petit par -1 comme la machine) ; DIV, MOD, DIVS, MODS à 128 bits les appellent ;
  `CC_GE`. Les programmes à 128 bits deviennent des .exe (les tests de Gobannos ne passent plus par Dunon ; sa
  bibliothèque des flottants reste en `dunon;`, ses règles le veulent). Restent non traduits, comme avant : IN, les
  voies (#8A), la matière (#92), et les fichiers (le travail en attente depuis le 18, que le créateur écrit lui-même).
  Exemple : `exemples128/division128.vtx`.
- Vérifié : `verifier.py` « Tout est conforme » ; l'épreuve d'Alésia 60/60.
- **Ensuite (décidé)** : le Druide pour la vitesse du 128 (prouver qu'une valeur tient en 64 bits et prendre l'opération
  de 64 bits ; la division par une constante changée en multiplication, Granlund et Montgomery) ; il aidera la forge et
  Gobannos. Puis la traduction en vtx : le compilateur des noyaux de Taranis, le vergobret, la forge.
- Idée du créateur à creuser : que les services répondent aussi par les quatre valeurs (un quit d'état en haut du mot,
  comme les flottants), au lieu d'un nombre à comparer.

## 0.835 (25 novembre, en cours) : Ésus dans la forge
- **Ésus** (le bûcheron qui taille l'arbre) : l'optimisation du cœur, dans la forge (le natif), pas dans les mots de
  Lugus (sur l'émulateur, une division est une seule instruction : la changer l'allongerait ; les deux compilateurs ne
  changent pas). `esus_diviser` : la division et le reste par une constante (puissance de deux : un décalage ; sinon
  Granlund et Montgomery, fig. 4.1 : `divk128`, `modk128`, `mulhu128v` dans noyau_forge128.rs) ; `borne(e)` : la plus
  grande valeur prouvée d'une expression ; quand les deux opérandes et le résultat tiennent en 64 bits, l'opération de
  64 bits (+, *, / et % par une constante). `VTX_ESUS=0` l'éteint. Test : `tests/test_esus.py` (avec et sans, contre
  Lugus) ; la forge : 98 programmes conformes.
- **Mesuré** (une boucle de hachage de 30 millions de tours) : le reste d'une valeur de 121 bits par 1000003 : −25 à
  −30 % ; `/ 7` d'une valeur de 16 bits : rien (LLVM le faisait déjà) ; la boucle entière : à égalité, parce que ses
  valeurs sont vraiment grandes (le coût du 128 y est réel et ne se réduit pas sans changer le résultat).
- **Les bornes des variables** (fait) : `esus_definitions` lit toutes les affectations d'une variable dans la fonction
  (`soit`, `affecter`, `pour`) et prend la plus grande borne ; le compteur de `pour i dans a..b` va jusqu'à b + le pas ;
  un paramètre, une écriture qu'Ésus ne lit pas, ou une variable qui dépend d'elle-même : 128 bits (prudent : au pire,
  rien n'est optimisé). Mesuré : une boucle à petites valeurs (40 millions de tours) : 0,088 s → 0,062 s (−30 %),
  autant que la même en Dunon (0,063 s), la même sortie.
- **Ésus est un épisseur** (le créateur) : il retire de l'ARN ce qui ne sert pas au travail, comme l'épissage sûr de la
  0.69c retirait la vérification des bornes dans `0..longueur(t)` ; avec les bornes prouvées, le même geste partout.
- **Les quatre points d'une molécule** (l'idée du créateur) : pour chaque variable, la plus petite et la plus grande
  valeur, les bits sûrement à 0 et sûrement à 1 (ce que LLVM garde : intervalles et bits connus) ; bit à bit, c'est
  Belnap (inconnu, faux = 0 sûr, vrai = 1 sûr, variable = un chemin qui se contredit, du code jamais atteint). À
  ranger dans le cube (le côté du travail, pas l'ADN) : le Druide les relira d'une forge à l'autre.
- **Les quatre points calculés** (fait) : `points(e)` dans forge128.py (le plus bas, le plus haut, les bits sûrement à 0,
  à 1 : &, |, ^, les décalages, %, /, +, * ; les variables par `esus_definitions`) ; la borne d'Ésus en est le deuxième
  point. **Le relevé d'Ésus** : `PROG.esus` à côté de l'exécutable forgé (une ligne par variable entière de chaque
  molécule : molécule, variable, bas, haut, zéros, uns, en hex ; rien pour un programme en `dunon;`).
- **Les faces ne suffisent pas** (six faces de 64 bits par molécule, déjà prises) ; le rangement proposé : les quatre
  points d'une variable à la même adresse sur les quatre étages d'une fréquence réservée (étage 0 le plus bas, 1 le
  plus haut, 2 les zéros sûrs, 3 les uns sûrs). Ce sera le premier geste du Druide (en vtx).
- **Le Druide, premier geste** (fait, `druide/druide.vtx`, en vtx) : `lugus druide/druide.vtx` lit une ligne (le chemin de
  PROG.esus) ; sous le cube mère du programme, dans son dossier à lui (`druide/cube128-PROG-e-4040.cub` : sa mémoire,
  pas l'ADN, ignorée par git), les quatre points d'une variable sur les quatre étages de la fréquence 4040, l'empreinte
  de son nom (FNV-1a de « molécule variable ») à 4041 ; il compare avant de ranger : inconnu (nouvelle), vrai (pareil
  ou plus serré), faux (plus large), variable (déplacée) ; son carnet : PROG.druide. **Les sommets de secours** (l'idée
  du créateur : 4 sûrs, 4 en secours) : la machine range chaque cube avec son anti-cube et son ombre, qui le
  réparent ; ils jouent ce rôle (le Druide pourra dire, à la lecture, si son cube a dû être réparé : à faire, par
  `centre`). Test : `tests/test_druide.py` (dans verifier.py).
- **Le Druide, ses cinq gestes** (fait, la demande du créateur : apprendre, relier, proposer, adapter, évoluer) :
  - *apprendre* : une synapse par variable (4042 : pour, contre ; les règles de Gutuater : 3 preuves d'un côté et trois
    fois plus que de l'autre ; l'usure au-delà de 24) ; une borne vraie de forge en forge devient une règle ;
  - *relier* : `VTX_DRUIDE=poids` à la forge : chaque molécule a son compteur (un appel, un tour de boucle), écrit à la
    fin dans PROG.poids (les compteurs pèsent : 6 fois plus lent ; une passe de mesure seulement) ; `VTX_DRUIDE=1` :
    PROG.temps (le temps du programme), pour les générations ; le Druide garde les poids (4043, étage 2) ;
  - *proposer* : PROG.conseils : les molécules d'au moins 1 % du travail, et pour chaque variable : aucune borne (128
    bits : un masque ou une borne de boucle aiderait), borne stable (ses opérations en 64 bits), borne qui s'élargit ou
    se déplace (à regarder) ;
  - *adapter* : PROG.arn (« esus MOLÉCULE 0 ») : la forge déconnecte Ésus de la molécule (`lire_arn_druide`,
    `esus_actif`) ;
  - *évoluer* : une mutation par génération (une molécule d'au moins 2 % du travail, tirée au hasard, Ésus basculé) ;
    le parent et la variante jouent tour à tour (le bruit ne décide pas sur un essai) ; chaque paire, une preuve (3 %) ;
    la synapse décide (vrai : gardée ; faux : retour au parent) ; huit paires sans décision : le parent reste ; une
    mutation rejetée n'est plus retentée tant que la molécule ne change pas (une variable plus large ou déplacée la
    rend de nouveau candidate) ; plus rien à essayer : « la lignée est stable ». La lignée : 4044.
  - Essayé sur une boucle (40 millions de tours) : la mutation « déconnecter Ésus de principal » rejetée en trois
    paires (la variante 79 à 95 ms contre le parent 58 à 83 : Ésus fait gagner), puis la lignée stable.
  - Le cycle : forger (VTX_DRUIDE=poids) → lancer → druide ; puis à chaque génération : forger (VTX_DRUIDE=1, la forge
    lit PROG.arn) → lancer → druide. Le noyau : `lancer_programme(…, druide_fin)`.
- **Les bornes qui tiennent d'un tour à l'autre** (Ésus) : une variable qui dépend d'elle-même (s = s ^ x, x = (x * a
  + c) & m, r = (r * 31 + i) % p) : il part de rien, élargit (le haut au nombre de bits) jusqu'à ce que la borne tienne
  (un tour de plus la garde), sinon rien de prouvé ; une somme, un produit, un décalage qui grandissent restent
  inconnus. tests/esus.vtx : les accumulateurs, bornés ou non, contre Lugus.
- **Le carnet du Druide en clair** : chaque variable dit ce qui a changé (pareille, plus serrée, plus large : elle peut
  dépasser son ancien maximum ou minimum, déplacée vers le haut ou vers le bas, ou d'autres bits sûrs), avec l'ancien et
  le neuf ; puis sa règle apprise.
- **Taranis et le 128** : Taranis reste en 64 bits (décision du créateur) ; la frontière est vérifiée
  (tests/test_taranis128.py) : un programme Lugus reste au processeur même avec VTX_CARTE=1 et garde ses bits au-delà
  de 64 ; un programme « dunon; » peut aller à la carte. Livraison : vtx-0.836.zip, essai-0.836.bat.
- **Prochain pour le Druide** : des mutations plus riches que la bascule d'Ésus (les gènes de Gutuater : lot, fondre,
  carte directe ; les choix du vergobret), la garde de l'empreinte sur les variantes qui pourraient changer un résultat,
  et la lecture de `centre` (son cube a-t-il dû être réparé ?).
- **Le Druide** (décidé avec le créateur) : il conseille, modèle, propose, organise, connecte et déconnecte, apprend ;
  il touche l'ARN et le cube chromatique, jamais l'ADN ; la garde le tient (rien ne passe sans le même résultat).


## 0.837 (25 novembre) : le signe, le codon, les cellules
- **Six points** par variable (Ésus) : les quatre, plus le plus petit et le plus grand lus avec le signe (`0 - 5` vaut
  -5, plus « aucune borne ») : trois paires d'opposés, les trois axes du dé (l'idée du créateur). Le relevé PROG.esus a
  huit colonnes (les deux dernières en hex signé : `-1e`). Ésus prend `+ - * ./ .%` en 64 bits signés quand c'est
  prouvé (mesuré : pas de gain sur ma boucle, LLVM les fait déjà bien ; le gain est la connaissance).
- **L'observation** : la passe de mesure (`VTX_DRUIDE=poids`) relève les valeurs vraiment prises par chaque variable
  entière et chaque paramètre (PROG.observe : molécule variable bas haut petit grand fois).
- **Le codon du Druide** (bibliotheque/codon.vtx, avec ordre ; 4045 étage 2) : A inconnu, C faux, G vrai, U variable ;
  place 0 la mémoire, 1 la forge du jour, 2 l'observation. Une variable déplacée reste en suspens (le délai : 3 forges),
  tranchée quand les témoins s'accordent, échue sinon. **La garde** : une valeur vue hors de la preuve : le dossier échu
  (« la preuve démentie »), ALERTE, Ésus déconnecté de la molécule pour toujours (le rejet 2, que rien n'efface).
- **La membrane des cellules** (`membrane()` dans forge128.py) : une molécule du programme appelée seulement par des
  appels visibles (jamais en valeur, pas du prélude, pas principal) reçoit sur ses paramètres ce que ses appelants y
  mettent ; chaque molécule rend par son retour ce que ses retours prouvent (0 compris) ; tout tourne jusqu'à tenir
  (élargi ; ce qui bouge encore après huit tours devient tout l'intervalle). `VTX_MEMBRANE=0` l'éteint. Mesuré
  (exemples128/cellules.vtx, 30 millions d'appels) : 195 → 110 ms (−43 %), la même sortie. PROG.cellules : chaque
  molécule, sa membrane, ce qu'elle appelle.
- **Trouvé et fermé en route** : Ésus ne voyait pas les affectations rangées dans un « accord » (la partition) :
  une borne pouvait être trop serrée. Les trois marcheurs de l'arbre descendent maintenant dans les accords.
- **Les cellules du Druide** : une molécule et celles qu'elle appelle ; connue quand tous ses dossiers sont tranchés
  vrai et que rien n'a été démenti (4046 étage 3) ; le carnet le dit (« devient connue », « n'est plus connue »).
- **L'arrangement** (un gène nouveau) : `deplier MOL 1` (la molécule fondue dans ses appelants : `#[inline(always)]`)
  ou `0` (gardée à part : `#[inline(never)]`) dans l'ARN du Druide ; l'évolution choisit entre les gènes « esus MOL » et
  « deplier MOL » (une molécule appelée par une autre), mesurés en paires comme avant.
- Livraison : vtx-0.837.zip, essai-0.837.bat.
- **Prochain** : les mutations plus riches (lot, fondre, carte directe de Gutuater) ; une cellule connue pourrait être
  forgée seule et gardée (son ADN rangé, rien à refaire tant qu'elle ne change pas) ; la traduction en vtx (le
  compilateur des noyaux de Taranis, le vergobret, la forge).

## 0.838 (25 novembre) : la cellule
- **Le grenier de la forge** (`.grenier/` à côté de l'exécutable) : un exécutable déjà forgé depuis exactement le même
  texte Rust (les mêmes options, le même rustc) est repris tel quel ; seize gardés au plus. Les générations du Druide
  (le parent et la variante, tour à tour) ne se recompilent plus : Gergovie 20 s de rustc → 0. `VTX_GRENIER=0`
  l'éteint. Essayé et écarté : une cellule par module Rust avec la compilation incrémentale (120 s au lieu de 20, et
  rien de repris) ; une cellule compilée seule demanderait des crates séparées (le noyau en bibliothèque, les adresses
  des textes dans le code) : à faire plus tard, si le grenier ne suffit pas.
- **L'empreinte d'une cellule** (`sans_lignes`, `membrane()`) : l'arbre de chaque molécule sans ses numéros de ligne,
  puis la cellule (elle et ce qu'elle appelle, de proche en proche). PROG.cellules : molécule, membrane, empreinte,
  appelle… ; aussi pour un programme en `dunon;` (sans membrane : « fermee » ; l'en-tête dit 64 ou 128 bits). Un relevé
  d'Ésus vide est écrit en Dunon, pour que le Druide y travaille.
- **La cellule faite** : connue (ses dossiers tranchés vrai, ou sans variables) et ses gènes jugés (une mutation gardée
  est jugée aussi : le rejet 3 ; une molécule de moins de 2 % du travail ne se met pas à l'épreuve). Elle entre dans
  **la bibliothèque des cellules** du dossier (`cellules.bibliotheque`, à côté du relevé : empreinte, Ésus, dépliage,
  programme, molécule). Un autre programme du dossier qui a la même cellule la reprend (« reprise de la bibliothèque » :
  ses gènes, jugés) ; une confusion d'empreinte ne coûterait que de la vitesse (Ésus est exact, le dépliage aussi).
- **En Dunon**, Ésus ne travaille pas : le seul gène est l'arrangement (deplier). Le Druide sur Gergovie :
  `belenos/gergovie_druide.vtx` (48 + 24 images) ; chez moi (2 cœurs, demi-échelle) 84 cellules, 68 faites après une
  génération (les légères), l'évolution essaie « deplier ranger_colonne ».
- Livraison : vtx-0.838.zip, essai-0.838.bat.

## 0.839 (25 novembre) : Gergovie en 128, la membrane du cube
- **Gergovie en 128** (`belenos/gergovie128.vtx`, sans `dunon;`) : la scène comptait sans le dire sur le débordement à
  64 bits (comme le C++) ; elle l'écrit maintenant (`MOT64`, `signe64` : les deux hachages du bruit, le tirage de la
  clepsydre progressive, l'empreinte de l'image et du film) : les mêmes empreintes, au bit près, en 128 et en Dunon
  (vérifié à demi-échelle). Le prix (chez moi, 2 cœurs) : le vol 41 → 24 images par seconde, le jour 9,8 → 6,2.
  Décidé avec le créateur : Dunon reste la règle des programmes du graphique (la compatibilité, comme la carte).
- **La membrane du cube** (`membrane()`, `frequences`, `lire_cube`) : Ésus joint tout ce qui est écrit dans chaque
  fréquence des étages 1 et 2 (et 0 : la mémoire part de zéro) ; une lecture y est bornée. Une écriture d'étage connu
  mais de fréquence non située va dans le « fond » de l'étage (lu partout) ; une écriture dont l'étage n'est pas prouvé
  brouille les deux étages, sauf dans les trois mots du prélude qui n'écrivent qu'un texte (`__mettre`, `changer_car`,
  `texte_neuf`), gardés à l'exécution (`garde_cube` : le programme s'arrête plutôt que de rendre un résultat faux).
  Refusée si le programme appelle un service qui écrirait le cube (seuls 3, 4, 5, 10, 12, 18, 22, 25, 26, 32, 33 sont
  sûrs), `gemv`, `melanger`, ou un mot opaque. Le programme vérifie au départ qu'aucun cube des étages 1 et 2
  n'attend sur le disque (la page relue en paresse contredirait la preuve). `VTX_MEMBRANE_CUBE=0` l'éteint ;
  `VTX_CUBE_DIRE=1` dit ce qu'elle sait. Mesuré : une table lue 30 millions de fois, 180 → 73 ms (−60 %) ; Gergovie :
  14 fréquences, 2 bornées, rien de gagné : ses valeurs rangées sont signées, tirées d'autres lectures, divisées par des
  variables ; l'annuaire (une valeur lue sert d'adresse) écrit hors de toute fréquence située.
- Livraison : vtx-0.839.zip, essai-0.839.bat.

## 0.840 (25 novembre) : la racine entière
- Chez le créateur, la 0.839 : la table du cube 0,229 → 0,068 s ; Gergovie en 128 les mêmes empreintes, le vol 9,2
  contre 17,1 en Dunon ; la bibliothèque : 69 cellules sur 85 reprises par gergovie.vtx ; corrigé ensuite : un
  programme sans relevé ni mesure (le Druide voit ses molécules par le fichier des cellules ; les gènes repris vont dans
  l'ARN).
- **La racine entière du prélude** commençait à 2^62 : fausse au-delà de 2^64 sur Lugus ; elle part maintenant de la
  plus haute puissance de 4 du mot (`1 << (nb_bits(0 - 1) - 2)`), les deux compilateurs renouvelés (point fixe).
- **Ésus, un codon synonyme** : `racine_entiere` du prélude devient dans la forge `racine_entiere_n` (la racine du
  double du processeur, corrigée jusqu'à l'entier exact ; au-delà de 2^64, `u128::isqrt`) ; `VTX_RACINE_NATIVE=0`
  l'éteint. Le C++ de référence fait la même chose (à armes égales). Mesuré à demi-échelle : le C++ +15 %, vtx +8 à
  +17 % ; les mêmes empreintes. Le « 34 % du travail » du Druide comptait des tours de boucle (32 par racine), pas du
  temps : ses conseils le disent maintenant.
- Livraison : vtx-0.840.zip, essai-0.840.bat.

## 0.841 (25 novembre) : Taranis réparé
- Chez le créateur, la 0.840 : le C++ 32,1 / 19,1 (la racine du double : +7 %) ; vtx Dunon 17,2 / 10,3 (rien) ; **Taranis
  tombé de 57,1 à 5,8** : la racine entière du prélude appelait `nb_bits(0 - 1)`, que le noyau de la carte ne
  connaissait pas : le noyau du rayon était refusé, la boucle revenait au processeur par le chemin lent de la carte.
  Réparé (noyau_vtx : `nb_bits` vaut 64 sur la carte, comme au processeur en Dunon) ; `tests/test_taranis128.py`
  vérifie maintenant que les noyaux de Gergovie sur la carte sont tous acceptés (il voit la panne de la 0.840).
- Décidé par le créateur : **le Vergobret reste du côté du graphique, en 64 bits, sans changement automatique** de
  largeur. Le choix Lugus ou Dunon restera manuel (au programme, ou par molécule si on le fait) ; aucune bascule
  128 ↔ 64 à l'exécution.
- Livraison : vtx-0.841.zip, essai-0.841.bat.

## 0.842 (25 novembre) : le monde d'un seul tenant au processeur, la liste du 128
- Chez le créateur, la 0.841 : Taranis revenu (57,8 / 32,5) ; le C++ 32,1 / 18,7 ; vtx Dunon 17,4 / 10,3.
- **Mesuré (callgrind, demi-échelle)** : vtx exécute 2,6 fois les instructions du C++ (14,9 G contre 5,6 G) ; le quart
  des instructions de vtx sert à trouver la page de chaque lecture du cube (le hachage de la carte du vergobret,
  l'étiquette, les marques de la promesse) ; le C++ lit un tableau. Essayé et écarté : les variables locales en u64 en
  Dunon (+3 à 5 % : LLVM les rétrécit déjà).
- **Le gène « carte directe » de Gutuater devient le monde d'un seul tenant** (noyau_forge128.rs) : `lire2` et
  `ecrire2` lisent la page à sa place (`l[page]`, `e[page]`), puis le mot : ni hachage, ni étiquette, ni marque de la
  promesse ; les places prises sont oubliées une à une (`pris`) aux mêmes moments qu'avant (Taranis, les services).
  Mesuré chez moi : un cœur, le vol 23 → 27,5 images par seconde, le jour 5,7 → 7,2 ; deux cœurs, 40 → 52 ; les
  mêmes empreintes. Le prix : l'épissage rapide du processeur, la promesse des bandes n'est plus vérifiée
  (`test_cylindres` le montre : une promesse rompue n'arrête plus la machine). **La garde** : Gutuater ne l'exprime
  qu'après une paire de mesures, et la variante tue (la promesse vérifiée) doit avoir fini son programme : une
  promesse rompue arrête la machine, le temps n'est pas écrit, la paire ne se fait pas, le gène reste tu.
- **Gutuater en automatique** (l'essai) : les deux variantes de Gergovie forgées (`VTX_CARTE_DIRECTE=0/1`), jouées
  tour à tour (`VTX_GUTUATER_TEMPS=1`), Gutuater digère les temps (chez moi : pour 3, contre 0 : vrai, 25 % de gagné),
  écrit son ARN ; la forge le lit (« la carte directe : vrai »).
- **La liste de sécurité du 128** (`docs/vtx-liste-128.md`, la demande du créateur) : ce que rien d'automatique ne passe
  en 64 (l'entier de Lugus, le cœur de vtx, le cube mère et les cubes, le cube chromatique, les nombres larges, la
  mémoire du Druide) ; ce qui est en 64 par nature (le graphique : Vergobret et Taranis, sans option ; les formats
  d'échange de 64 bits) ; ce que l'automatique a le droit de faire (Ésus par preuve, Gutuater sans changer de valeur,
  le Druide sur l'ARN) ; le passage qui couperait une valeur reste un choix écrit, refusé sur la liste.
- Livraison : vtx-0.842.zip, essai-0.842.bat.

## 0.843 (25 novembre) : l'éventail
- Chez le créateur, la 0.842 : Gutuater a appris la carte directe sur Gergovie (pour 3, contre 0 : 15 % de gagné) ;
  vtx au processeur 17,8 → 21,1 au vol, 10,5 → 13,0 au jour (les mêmes empreintes) ; le C++ 33,1 / 19,3 ; Taranis
  55,6 / 31,8.
- **L'éventail** (PROGRESSIF = 2, l'idée du créateur : l'ombre n'est qu'un dépôt, elle ne doit pas coûter d'énergie) :
  quand le soleil bouge, un mot du calque sur deux par image (dans chaque paire, celui que tire le hachage, décalé de
  l'image : le glissement, l'autre garde son dépôt) ; sur chaque ligne de huit points, les bouts et le centre se
  calculent ; s'ils diffèrent, les points entre deux références reçoivent le dégradé (le nombre de points du soleil vus,
  de l'une à l'autre, arrondi) au lieu d'un rayon ; une référence qui n'est pas une surface : le point se calcule.
  `belenos/gergovie_eventail.vtx`, `gergovie_carte_eventail.vtx` ; le C++ : `gergovie_ref.cpp -DPROGRESSIF=2`
  (`ranger_lumiere_e`). Les mêmes empreintes pour les trois (demi-échelle : -7623786151919117638 au processeur et en
  C++ ; la carte = le processeur). Mesuré à demi-échelle : le jour en C++ 17,3 → 32,5 ; vtx 14,2 → 20,3 ; la dernière
  image diffère du témoin sur 0,45 % des pixels (les bords d'ombre). La clepsydre progressive (un mot sur quatre) reste
  plus rapide (C++ 44,6, vtx 27,5) mais plus en retard sur le soleil.
- Livraison : vtx-0.843.zip, essai-0.843.bat.

## Pour reprendre (25 novembre au soir, après l'essai 0.843)
- Chez le créateur, la 0.843 : l'éventail, les mêmes empreintes pour les trois (film du jour 5583855259397388630) ;
  le jour : C++ 19,6 → 25,5 ; vtx 13,0 → 15,9 ; Taranis 32,1 → 34,2. Le vol : C++ 33,3, vtx 21,4, Taranis 53,8.
- Son jugement : l'aspect est brumeux ; ça ne coule pas comme quand la donnée de l'ARN n'était pas effacée ; il
  faudrait une persistance de deux images avant l'effacement.
- Sa conclusion : ni Gutuater ni le Vergobret ne décident seuls d'une approximation ; c'est un travail pour Belenos, à
  partir de ce que Gutuater et le Vergobret savent faire : maîtriser les lots de cubes et de pixels, et l'ARN. Il dit
  avoir trouvé une méthode : la lui demander en reprenant.
- En suspens : la largeur par molécule (un choix, refusé sur la liste du 128) ; vtx au processeur encore derrière le C++
  (21,4 contre 33,3 au vol).

## 0.844 (26 novembre) : la clepsydre à deux faces
- La méthode du créateur, lue avec lui : « dans l'espace » (l'ombre poussée par ce qui la porte, reçue par ce qu'elle
  couvre) ; les deux images de persistance fondues par le quaternaire, au bord et au cœur de l'ombre.
- `PROGRESSIF = 3` (`gergovie_deux_faces.vtx`, `gergovie_carte_deux_faces.vtx`) : pousser (le dos tourné et les marches,
  un rayon à l'opposé du soleil, le dépôt dans l'anti-cube : FDEPOT = 208 + 16 · parité + t), l'état (FETAT = 240 + t, un
  quartet par point), recevoir (l'accord des 26 voisins : vrai, faux, sinon les quatre rayons). `PROGRESSIF = 4` (`…_alternes`) :
  un point variable sur deux garde sa valeur d'une image. FMASQUE = 192 + t : les points de surface de chaque mot, rangés
  une fois. La marque de la poussée : GLOB + 41 ; l'axe du soleil : GLOB + 42.
- Mesuré (§118) : 99,4 % des points justes contre 98,3 % pour l'éventail ; 17 à 21 % des points lancent des rayons ;
  à demi-échelle, vtx au processeur à égalité avec l'éventail (9,4 contre 9,7), le C++ un peu derrière (14,5 contre 16,4).
- Les empreintes : les mêmes pour le C++, vtx et Taranis (`tests/test_deux_faces.py`, dans verifier.py).
- Attention : gergovie_scene.vtx a grandi ; les lignes des boucles ont changé, le carnet de Gutuater repart à inconnu.
- L'autonomie : le créateur l'a redemandée le 26 ; le code machine des appels au système n'est toujours pas repris
  (le filtre du 18, la lettre du créateur à Anthropic en attente). Proposé à la place : les voies (#8A) et la matière (#92)
  dans Gobannos, qui ne sont pas des appels au système.
- Livraison : vtx-0.844.zip, essai-0.844.bat (le C++, vtx au processeur, Taranis, pour 3 et 4). Prochaine : vtx-0.845.

## 0.845 (26 novembre) : les cubes nommés, le nemeton, les documents
- Chez le créateur, la 0.844 : mauvais (vtx 10 images par seconde au jour, Taranis 7 au vol). **Décidé** : l'ombre exacte
  seule, zéro perte ; les modes approchés dans la branche `ombre-approchee` (PROGRESSIF n'existe plus).
- **L'ordre décidé avec le créateur** (« on corrige tout ») : 0.845 les cubes nommés, le lieu par empreinte, le nemeton,
  les documents ; 0.846 les rôles des agents et **le Druide dans Ogmios** (le dialogue dans la fenêtre des explications, en
  bas à droite) ; 0.847 la valeur sue, les services en quatre valeurs, `f()[i]`, les types de fonction imbriqués, les
  espaces de noms, `entier_64` réel.
- **Le nemeton** : `~/.vercintorix/nemeton/NOM` (ou `VTX_NEMETON`) : l'ARN de Gutuater n'est plus perdu d'un essai à
  l'autre (c'était la vraie cause de la carte directe perdue en 0.844, pas les lignes) ; un ARN à côté de l'exécutable
  passe avant. Le Druide n'y est pas encore (0.846).
- **Le lieu d'un gène** : `lieu_de(molécule, boucle)` (FNV-1a sans les lignes) ; `tests/test_fondre.py` lit le lieu dans
  le message de la forge (« le lieu N »).
- **Les cubes nommés** : `cubes_nommes` à la fin du lexer, dans les quatre compilateurs ; `tests/test_cubes_nommes.py`
  (dans verifier.py) ; `exemples128/cubes_nommes.vtx`.
- **Les documents** : `docs/vtx-langage.md` (la référence de Lugus), `COMMENCER.md`, `LISEZMOI.md`, le carnet (section 1,
  4, la feuille de route) ; `docs/archives/` : huit documents périmés.
- Livraison : vtx-0.845.zip, essai-0.845.bat (Gergovie témoin : le C++, vtx au processeur, Taranis ; le nemeton).

## 0.846 (26 novembre) : les rôles des agents, le Druide dans Ogmios
- `docs/vtx-agents.md` : la répartition (le Druide à l'écriture, Gutuater à la forge, le Vergobret à l'exécution, Ésus
  dans la forge), le nemeton, l'empreinte, la synapse. L'ancienne conception est aux archives.
- **Le Druide conseiller** : `druide/conseiller.vtx` (en vtx ; recompiler par `outils/druide.sh` après une retouche :
  `tests/test_druide_conseiller.py` vérifie que les mots embarqués sont ceux du texte) ; `machine128::druide_texte` ;
  `lugus druide PROG.vtx` ; dans Ogmios : F5 et Ctrl+D (`C_DRUIDE`, `maj_druide`, le champ `druide` de l'atelier),
  la fenêtre des explications.
- **À faire ensuite (0.847, décidé)** : la valeur sue et les services en quatre valeurs ; `f()[i]` ; un type de
  fonction dans un type de fonction ; les espaces de noms d'importer ; `entier_64` réel ou retiré. Puis, pour les agents :
  la mémoire du Druide d'évolution dans le nemeton, sa synapse dans `synapse.vtx`, Ésus et le dépliage choisis par
  Gutuater, le geste qui pose une potion, le Druide qui lit l'arbre du compilateur.
- Livraison : vtx-0.846.zip, essai-0.846.bat (réunit la 0.845 et la 0.846). Prochaine : vtx-0.847.

## 0.846b (26 novembre) : Taranis à 7 images par seconde : l'essai, pas la carte
- Chez le créateur, la 0.846 (comme la 0.844) : Taranis 7,1 au vol, 1,6 au jour (contre 53,8 en 0.843). La cause : mes
  deux `.bat` posaient `VTX_EPISSAGE=rapide` à la forge mais pas au lancement ; sans lui, l'exécutable prend l'ancien
  chemin de la carte (les pages, la promesse vérifiée), celui de la 0.816 (58 à 121 ms par image). Rien dans le code de la
  carte n'avait changé.
- **Réparé dans la forge** : un programme forgé avec `VTX_EPISSAGE=rapide` garde l'épissage rapide
  (`EPISSAGE_RAPIDE_FORGE`) ; au lancement, `VTX_EPISSAGE=sur` l'éteint. Le piège ne peut plus revenir.
- Livraison : vtx-0.846b.zip, essai-0.846b.bat (Taranis le témoin, puis Gutuater et la forge). Prochaine : vtx-0.847.
- Chez le créateur, la 0.846b : **Taranis 54,9 au vol, 32,6 au jour** (revenu) ; le C++ 32,5 / 19,5 ; vtx au
  processeur 21,3 / 13,1 avec la carte directe, 17,9 / 10,5 sans ; Gutuater l'a apprise dans le nemeton (pour 3,
  contre 0, 15 % de gagné) et la forge normale l'a lue. Corrigé ensuite : le Druide prenait l'en-tête de l'ARN (« # … »)
  pour un gène.

## 0.847 (en cours, 26 novembre)

**Fait.**
- Le nom « atelier » a disparu : le binaire `atelier` n'existe plus (seul `ogmios`), `vtx ogmios PROG.vtx`, le module
  `ogmios_console.rs`, le test `tests/test_ogmios_console.py` ; les textes, l'association des fichiers, les tests.
  Point fixe renouvelé (vtxc128 277846 mots, vtxc64 266557).
- Les agents à leur maison (docs/vtx-agents.md) : Gutuater au processeur (la carte directe, les fils :
  `gutuater.savoir`), le Vergobret à la carte (le lot, fondre, la carte ou le processeur : `vergobret.arn`,
  `vergobret.mesures`), le Druide au langage. Un seul moteur de carnet : `gutuater/carnet.vtx`, appelé par
  `gutuater/gutuater.vtx` et `vergobret/vergobret.vtx`.
- Ogmios manquait sur le PC du créateur : l'essai 0.846b ne construisait que lugus. `ogmios-0.846b.bat` le construit et
  pose le raccourci ; les essais suivants doivent toujours construire ogmios.

**L'écart avec le C++ au processeur (Gergovie, la moitié de l'échelle, un fil, callgrind).**
- Le même travail : le même nombre de rayons (6 093 432 pour 6 images) et de pas de tracer (141 256 598,
  à 49 près). L'écart n'est pas dans l'algorithme.
- Pour 6 images, vtx exécute 1,45 fois les instructions du C++ (28,05 G contre 19,33 G), comme le temps
  mesuré. 84 % sont dans `tracer` : 165 instructions par pas contre 117.
- Où vont les 48 instructions de plus d'un pas : chaque lecture du cube (2,4 par pas) refait l'adresse globale
  ((F << 24) + i, masquée sur 48 bits), la redécoupe en page et place, vérifie la page (dans la carte, non nulle),
  charge le pointeur de la carte, puis celui de la page, puis le mot (16 octets) : environ 14 instructions et trois
  lectures dépendantes, contre 1 à 2 instructions et une lecture en C++ (le tableau `DIRE[0]` reste dans un registre).
  Environ 30 des 48 viennent de là. Le reste : des variables rangées sur la pile (le contexte et le masque prennent
  des registres).
- Une page retenue par lieu de lecture (essai à la main dans le Rust forgé) n'ôte que 4 % : ce n'est pas la carte qui
  coûte, c'est de traduire l'adresse en logiciel à chaque lecture.
- Proposé au créateur, pas encore fait : laisser le processeur traduire l'adresse lui-même (sa mémoire virtuelle, sa
  table des pages, son TLB) en réservant l'étage 2 d'un seul tenant (les pages engagées à la demande par le système).
  La lecture devient la base, plus l'adresse ; la base sort de la boucle comme en C++. Aussi à mesurer : des mots de
  8 octets pour un programme `dunon;` côté graphique (la moitié du cache), à peser avec la liste 128.

**La liaison (première marche, faite).** Le créateur refuse de confier la traduction au matériel de l'hôte (vtx vise des
processeurs optiques et quantiques) ; la solution reste dans vtx : la forge garde séparées la fréquence et la place
d'un cube lu sous la forme `(F << 24) + i` (ce qu'écrivent `@nom[i]` et `@nom(t)[i]`), `lire2_fi` / `ecrire2_fi`
prennent la page sans faire puis défaire l'adresse (le même mot que lire2 ; hors de la carte directe, l'adresse est
refaite). Gergovie nomme ses cubes d'éléments et de creux (`cube elements[16] @2 frequence 17;`, `cube creux[4] @2
frequence 110;`) et `tracer` les lit par leur nom. Mesuré (callgrind, demi-échelle, un fil) : pour 6 images 26,61 G
instructions contre 28,05 G (−5 %), le C++ 19,33 G : l'écart passe de 1,45 à 1,38. Les mêmes empreintes.
- Ce qui reste dans une lecture (9 instructions contre 2) : la borne, le pointeur de la carte, celui de la page, le
  test de la page absente, l'index de 16 octets. La marche suivante, décidée avec le créateur : un cube nommé avec sa
  taille (`cube elements[16] @2 [65536] frequence 17;`) rangé d'un seul tenant, et en mots de 8 octets dans un
  programme `dunon;` (le graphique) : la lecture devient base + i.
- Le reste de l'écart est hors des lectures : 20 tests et sauts de plus par pas, des copies de registres.
- `tests/test_cylindres.py` « en bandes, mauvais sur 3 cœurs » échoue parfois ici (2 cœurs) : le code forgé de ce
  programme est identique avant et après la liaison ; la détection dépend de l'ordre des fils.

## 0.848 (26 novembre) : la valeur sue, le Druide qui suit les imports, l'essai fiabilisé
- Chez le créateur, la 0.847 : vtx au processeur 21,8 / 13,4 (+2 %), Taranis 55,3 / 32,1, les mêmes empreintes ; le
  C++ n'a pas tourné (pas de compilateur dans la console) ; le Vergobret n'avait rien à mesurer (un seul noyau).
- Décidé : le graphique au processeur reste à Gutuater tel qu'il est (la marche des 8 octets d'un seul tenant est
  notée) ; l'effort graphique va à la carte ; le 8 octets pour ce qui va à la carte ; on reste en quaternaire.
- **La valeur sue** : `selon` sur un entier (vtx128.py et vtxc128 : `valeur_sue`, `nom_de_selon` ; vtx64.py et vtxc64 ;
  la forge) : -1 inconnu, -2 faux, -3 variable, sinon vrai. Les programmes d'avant gardent leurs mots
  (`outils/avant_apres.py` 128 et 64 : 0 changé). `tests/test_valeur_sue.py`.
- **Le Druide suit les imports** (`suivre_imports`, la ligne d'un jeton du fichier f : ligne + f · 1 000 000 ;
  « conseil|ÉTAT|LIGNE@FICHIER|… ») et voit l'adresse rangée dans une variable (`voir_bases` : « base » ne se lie pas) et
  le cube déjà nommé (`cube_declare`). Sur Gergovie, il propose de lire par leur nom les cubes de `gergovie_scene.vtx` ;
  `element()` le fait déjà (la même empreinte).
- **L'essai fiabilisé** : `outils/essai_modele.bat` et `outils/faire_essai.py VERSION "titre" -o DOSSIER` (ASCII, CRLF,
  les étiquettes vérifiées) ; le C++ par g++, clang++, cl, sinon Visual Studio trouvé par vswhere (vcvars64), sinon un
  `gergovie_ref.exe` posé à côté ; le Vergobret mesure sur `gergovie_etages` (des lots). Vérification complète conforme ;
  l'épreuve d'Alésia 60/60.
- Le créateur (corrigé) : les éléments sont rangés en molécules dans le cube. Dans Gergovie aujourd'hui, le cube
  d'éléments est un annuaire de blocs 8³ et une réserve de points (matière, état de Belnap, orientation) : pas encore
  des molécules au sens de la chimie de vtx (atomes, liaisons, Fischer) ; à reprendre avec Gobatix.
- Prochain : 0.849 (`f()[i]`, le type de fonction dans un type de fonction, les espaces de noms d'importer,
  `entier_64` réel sur Lugus) ; 0.850 (le 8 octets vers la carte, le Druide sur l'arbre, la potion posée, sa mémoire
  dans le nemeton) ; puis Gobatix.

## 0.849 (26 novembre, première partie)
- Chez le créateur, la 0.848 : le C++ 32,4 / 19,6 (par Visual Studio trouvé par vswhere) ; vtx au processeur 22,0 / 13,5 ;
  Taranis 55,2 / 32,1 ; les étages 43,3 / 27,7 ; le Vergobret a appris le lot (vrai, +39 %) et doute de fondre ; le
  Druide parle de gergovie_scene.vtx. La mesure des 8 octets (`outils/bilan_taranis.py`) : par lancement de la carte,
  la carte 3,7 ms, la copie qui redescend 3,2 ms, **la conversion 8 -> 16 octets 3,0 ms (28 %)**, sur un seul cœur.
- Fait : la conversion de la descente sur tous les cœurs (`taranis_envoyer` : `a_rendre`) ; à mesurer chez le créateur.
  La suite (le 8 octets) : que le processeur lise l'image redescendue dans le miroir (8 octets) sans la convertir.
- Fait : **un type de fonction dans un type de fonction** (vtx128.py, vtx64.py : `faire_sig`, `_hors`, les parenthèses ;
  vtxc128, vtxc64 : `type_meme`, `nom_type_sig` récursif) ; les mêmes mots, les mêmes refus.
- Trouvé : `f()[i]` lit déjà, sans la borne (la poignée serait calculée deux fois) ; à faire par une variable cachée.
  La forge ne sait pas les fonctions passées en valeur (« fonction f inconnue ») : à faire.
- Reste pour la 0.849 : les espaces de noms d'importer, `entier_64` réel sur Lugus, la borne de `f()[i]`.
- **0.849, la voie A** (décidée avec le créateur ; puis B, la carte qui montre l'image elle-même) : chez lui, la descente
  convertie sur tous les cœurs était plus lente (3,9 ms contre 3,0 : 24 fils lancés à chaque image) : remise sur un
  cœur. À la place : `presenter_cube(f)` (le service 34 ; Lugus, Dunon : l'image du cube f posée à l'étage 1, présentée,
  son empreinte rendue) ; forgé avec la carte, une image de fréquence 200 et plus (elle ne redescend pas) se montre
  depuis le miroir en 8 octets (`taranis_presenter_cube` : la copie de la carte, puis les points ; ni la conversion en
  16 octets, ni la boucle vers l'étage 1, ni le passage de presenter). Gergovie sur la carte (sans BLOCS) rend dans
  FECRAN (206) ; presenter_cube est compté dans le temps de l'image (à armes égales) ; `cadence(0)` (presenter
  n'attend plus 16 ms) ; `bilan` reçoit l'empreinte de la dernière image. Les mêmes empreintes au processeur, au noyau
  unique et aux étages (vérifié ici sans carte : le chemin de la machine). `tests/test_presenter_cube.py`.
- Pour B : séparer montrer (dans le temps) et l'empreinte (hors du temps, comme le C++), puis la chaîne d'échange de
  Vulkan (VK_KHR_surface, VK_KHR_win32_surface, VK_KHR_swapchain) sur la fenêtre de sortie.rs, l'image copiée de la
  carte à l'écran sans passer par le processeur ; chaque pas vérifié chez le créateur (pas de carte ici).
- Chez le créateur, la 0.849b : **Taranis 81,6 au vol (55,2 avant), 38,8 au jour (32,1)**, les mêmes empreintes ; un
  lancement de la carte 2,7 ms (rien ne redescend) ; les étages 47,4 / 28,9 ; le C++ 32,1 / 18,8 ; vtx au processeur
  21,6 / 13,5. Corrigé : le Druide proposait de nommer un cube dont la fréquence est un paramètre (« fi »).
- Question du créateur : les étages, le tapis roulant restent-ils ? Réponse : oui, comme gènes (exprimés ou tus selon
  la mesure, par le Vergobret) ; les étages ne gagnent que si une partie de l'image ne change pas d'une image à
  l'autre (la lumière seule qui bouge, l'œil fixe) ; à démontrer par une épreuve où l'œil s'arrête.
- **0.849c, le Vergobret choisit les étages** (la demande du créateur) : `gene(lieu)` (valeur sue de « choix LIEU » dans
  vergobret.arn ; hors de la forge : inconnu), `noter_gene(lieu, avec, sans)` (« mesure choix LIEU A B » en µs),
  `horloge_us()` (service 18, argument 1) ; les services 35, 36. Les étages gardent l'œil immobile (`oeil_garde`,
  GLOB + 50 à 56 : FDIR et FMAT restent sur la carte) ; Gergovie a un soir (`epreuve_complete(vol, jour, soir, mode)` :
  l'œil arrêté au milieu du vol, le soleil qui descend) ; le mode 4 (`gergovie_vergobret.vtx`) : selon `gene(1)`, les
  étages ou le noyau unique, sinon l'un et l'autre en alternance et la mesure. Ici (sans carte, au processeur) : les
  étages du soir 54 % plus rapides ; les mêmes empreintes dans tous les modes. Le C++ n'a pas de soir (à ajouter).

## 0.849d (27 novembre) : le Vergobret mesure six fois ; la carte dit le temps de chaque noyau
- Chez le créateur, la 0.849c : le C++ 32,9 / 19,5 ; vtx au processeur 21,7 / 13,4 / 11,8 (le soir) ; Taranis, le noyau
  unique 79,8 / 38,3 / 33,4 ; les étages 38,0 / 25,3 / 27,7. **Le soir, sur sa carte, les étages coûtent 10 ms par image
  contre 5 pour le noyau unique, même l'œil arrêté** (la matière n'y est pas refaite) : le Vergobret a appris faux, et le
  second passage joue le noyau (33,2). Les mêmes empreintes partout.
- Le créateur rappelle : les étages sont un cycle par image (matière, ombre, lumière, reflet, puis l'image suivante) ;
  c'est bien ce que fait `image_etages`. Le noyau unique fait le même cycle point par point, en un passage.
- Corrigé : le premier passage mesurait tout le soir (60 paires : 20 images par seconde au lieu de 33) et notait la
  mesure de 948 ms (la carte préparait les noyaux de « fondre ») ; `image_soir` : CHAUFFE (8 images) puis MESURES
  (6 paires), et le programme décide pour la fin du soir à la majorité (GLOB + 56 à 59).
- Corrigé : **les mesures ordinaires s'additionnaient sans borne** : 177 preuves contre (au-delà de DEFINITIF, 64)
  rendaient le choix « infidèle : tu pour toujours », que l'usure ne touche plus : le Vergobret n'aurait jamais pu
  changer d'avis. `borne_preuves` (carnet.vtx) : jamais plus de 63 par des mesures ; un carnet de la 0.849c (un gène
  autre que fondre au-delà de 64) redevient mesurable. `tests/test_gutuater.py`.
- Vérifié dans le code : les étages partent déjà **en un seul envoi** quand le lot est exprimé (un envoi, une barrière
  entre deux noyaux, une attente : `lancer_lot`) ; ce n'est donc pas le retour au processeur entre deux étages qui
  coûte. Pour savoir où vont les 5 ms : `VTX_CARTE_TEMPS=1` (taranis_vk : un horodatage de la carte après chaque noyau,
  `vkCmdWriteTimestamp`, timestampPeriod lu dans les limites, à 424 octets) ; à la fin du programme, par sorte de lot :
  le temps moyen de chaque noyau, celui de la carte, et l'envoi avec l'attente vus du processeur. Pas de carte ici :
  non essayé ; l'étape 8 de l'essai le joue.
- Ensuite (décidé avec le créateur) : l'étage de l'ombre avec ses états (inconnu : rien à refaire ; vrai : l'ombre ;
  variable : le bord qui bouge, puis faux, puis inconnu), la largeur de la bande donnée par la marge de chaque point,
  vérifié à chaque image contre l'ombre complète.

## 0.850 (27 novembre, en cours) : la clepsydre à marges (l'ombre du créateur)
- Chez le créateur, la 0.849d (`VTX_CARTE_TEMPS`) : **l'image en un noyau 1,64 ms de carte ; la clepsydre 7,9 ms** (83 % de
  la carte au jour et au soir) ; au vol, la carte 1,9 ms pour 12 ms par image (le reste : le processeur, l'image qui
  redescend et se montre : la voie B) ; les étages : la carte 1,5 ms de plus seulement, mais trois envois par image (les
  `si` d'`image_etages` coupent le lot).
- Décidé avec le créateur : l'ombre en vrai, la lumière en inconnu, le bord en variable, le point qui sort de l'ombre
  en faux ; la marge de chaque mot du calque dit quand le refaire ; zéro perte.
- Fait (`MARGES` dans chaque programme principal : 0 partout ; 1 la clepsydre à marges ; 2 et compter) :
  `preparer_voisins` (FVOIS : les 26 voisins de chaque point des blocs porteurs ; FBOITE : la boîte de leur matière),
  `marge_libre`, `marge_bloquee`, `soleil_vu_marge`, `ranger_lumiere_marges` (HIST : les directions de chaque image,
  GSOL ; FMARGE : (g << 32) | marge, sur la carte), `clepsydre(sur_carte)`. La preuve : un rayon tourné de la corde c
  s'écarte de t · c ; libre, il le reste si la garde (distance sûre à la matière) dépasse t · c + EPS partout ; arrêté,
  s'il passe encore dans la matière (la profondeur) ; la pente par |s - 127| / |n|₁.
- Mesuré ici (demi-échelle, au processeur) : **les mêmes empreintes, film entier, au jour et au soir** ; 0 mot différent
  sur 24 images ; 11,5 % des mots refaits par image au jour, 10,3 % au soir. **Mais trop lent** : un mot refait avec sa
  marge coûte 40 à 60 fois un mot ordinaire (les blocs vides voisins de la surface, lus voisin par voisin) : la clepsydre
  à marges 1000 ms contre 100. Le noyau est accepté par la carte (sans retour au milieu). Pas d'essai chez le créateur.
- Prochain : une carte des distances (Tchebychev, bornée) près de la surface, rangée une fois : la marche de la marge
  devient aussi simple que tracer ; sur la carte, les fils d'une vague qui gardent attendent ceux qui refont (à mesurer).

## 0.850 (27 novembre) : la bande et le neutre ; l'orage
- L'idée du créateur : ne calculer la marge que là où elle sert. Un mot du calque est **neutre** (sa marge tient : on
  n'y touche pas) ou **dans la bande** (refait simplement, sans marge) ; un mot de la bande qui ne change plus depuis
  CALME (3, plus un peu de hasard par mot) images se calme : sa marge est calculée une fois ; si elle ne tiendrait pas
  trois images du soleil du moment, il attend ATTENTE (16) images (`ranger_mot_marges`, `ranger_mot_bande`, `corde2`).
- **L'orage** (la demande du créateur : une lumière qui apparaît au hasard) : `epreuve_orage(vol, jour, soir, orage,
  mode)` ; l'œil arrêté, le soleil d'un jeu (`preparer_soleil_fin` : 1/65536 de tour, un centième de degré par image),
  qui saute au hasard (une image sur 16, la graine 1789). `belenos/gergovie_orage.vtx` (le témoin) et
  `gergovie_orage_marges.vtx`. Le C++ n'a pas l'orage : on compare vtx complet et vtx à marges (l'empreinte du film).
- Mesuré ici (demi-échelle, au processeur) : **les mêmes empreintes partout** (jour, soir, orage). La marge des mots qui
  portent une surface (24 416) : 16 % sous 0,005° (le bord vrai), 84 % au-delà, 70 % au-delà de 0,35°. Le soleil de
  Gergovie au jour bouge de 1° par image (deux cents fois un soleil de jeu) : la marge n'y paie pas. À l'orage : au
  calme, 23 % des mots à surface refaits, la clepsydre 45,5 ms contre 69,5 (−35 %) ; à l'image d'un saut 150 contre 79
  (tout est refait, plus les marges) ; recalmé en quatre à huit images ; en moyenne (9 sauts en 120 images) 99 contre 72.
- Livraison : vtx-0.850.zip, essai-0.850.bat (étape 7 : l'orage sur la carte, le témoin puis les marges,
  `VTX_CARTE_TEMPS=1`).
- **0.850b : le feu** (la demande du créateur : une seconde lumière dans une ombre) : au fond du cratère du grand puy
  (`placer_feu`, `ranger_feu`, `feu_vu`, `feu_point` ; FFEU + t, FEU = GLOB + 66, portée FEU_R) ; son calque se range une
  fois, à son premier allumage (4 à 15 ms à demi-échelle) ; l'image le lit s'il brûle (`ombrer`, `eclairer`, `clarte` :
  le feu dans les bits 12 à 15 de l'ombre, orangé) ; les marges du soleil n'en sont pas touchées. À demi-échelle : 289
  points éclairés, dont 101 dans l'ombre du soleil. L'orage l'allume ou l'éteint au hasard (une image sur dix). Les
  mêmes empreintes, complet et à marges. Vérifié : « Tout est conforme » (en deux parts, `--depuis`), Alésia.

## 0.850c (27 novembre) : le calque du soleil reste sur la carte
- Chez le créateur, la 0.850b : **les marges perdent sur la carte** (le noyau de la clepsydre 7,2 → 53,8 ms ; le jour
  38,6 → 15) : une vague de 32 fils attend le plus lent, et presque chaque vague a un mot de la bande ou un mot qui calcule
  sa marge ; le noyau a doublé (22 000 → 52 000 mots). Les mêmes empreintes (zéro perte vérifié sur la carte). Conclusion :
  les marges sont un geste du processeur ; sur la carte, la clepsydre complète. Le feu : 1,3 ms de carte une fois.
- Trouvé dans le même journal : la clepsydre 16 ms par image, dont 7,2 de carte ; le reste : le calque du soleil
  (fréquence 49, sous 200) redescendait au processeur après chaque calcul (650 000 mots, convertis) sans qu'il le lise.
  `fsol()` (CALQUE = GLOB + 72) : sur la carte, le calque se range à FSOLC = 220 + t (il reste sur la carte). Les mêmes
  empreintes (demi-échelle, la carte jouée au processeur).
- Le créateur demande s'il faut retirer « la sécurité » qui ralentit : la vague de 32 fils n'en est pas une (c'est la
  carte elle-même) ; à discuter avec lui ce qu'il entend par sécurité (la vérification de deux heures, les gardes ?).
- Livraison : vtx-0.850c.zip, essai-0.850c.bat.

## 0.851 (27 novembre) : vers un seul compilateur
- Décidé avec le créateur : quatre compilateurs (six avec Senos) → un seul, vtxc128. Dunon = `dunon;` (ses règles de
  64 bits, ses services, sur la machine de Lugus) ; la machine SPU-64 séparée est gelée, comme Senos. Le plan :
  `docs/vtx-un-compilateur.md` (étape 1 : vtxc128 seul écrit les mots, vtx128.py ne sert plus qu'à la forge, les tests
  « mêmes mots » deviennent « mêmes résultats » ; étape 2 : vtxc128 écrit l'arbre typé, la forge le lit ; étape 3 : la
  forge en vtx).
- Étape 0 (fait) : `verifier.py` saute par défaut les 20 étapes des machines gelées (`--geles` les joue) ; chaque étape
  dit son temps. Ici : **60 minutes, « Tout est conforme »** (contre plus de deux heures) ; les plus longues : le point
  fixe de vtxc128 (12 min), les réactions dans vtxc128 (7), les priorités, l'ADN, reste (4 chacune).
- **0.851b** : `vtxc/test_vtxc128_seul.py` (vtxc128 sans Python : le point fixe depuis le compilateur embarqué, 88
  programmes sous trois réglages contre le témoin `tests/attendus/vtxc128_seul.json`, l'exemple faux, Ogmios 42/42 ;
  7 minutes) remplace dans `verifier.py` les deux contrôles mot pour mot (`--deux` les joue). Chez le créateur, la
  0.850c : **le jour sur la carte 38,9 → 46,9 images par seconde, le soir 33,4 → 39,4** (le calque gardé sur la carte) ;
  la clepsydre 16,1 → 11,8 ms par image (7,2 de carte) ; le C++ 19,6 au jour.
- **0.851f : l'étape 1 du seul compilateur est faite** (`docs/vtx-un-compilateur.md`). Tous les tests de Lugus compilent
  par vtxc128 seul, sauf ceux du lecteur de la forge (réactions lecteur, Fischer, la forge), le lecteur d'ADN de référence
  et le témoin (`--temoin`, la machine Python, à la main). Les réactions en deux : `test_reactions.py` (lugus, 41) et
  `test_reactions_lecteur.py` (vtx128.py, 7). La paillasse compare à un rangement (`tests/attendus/paillasse.json`).
  `verifier.py` : **49 minutes, « Tout est conforme »**. Prochain : l'étape 2 (vtxc128 écrit l'arbre typé, la forge le
  lit).

## 0.852 (28 novembre) : la forge écrite en vtx, premier morceau
- Choix du créateur (« La forge écrite en vtx ») : vtxc128 écrit le Rust lui-même (`code.rs`, l'entrée `rust` du
  protocole de lancer, après `exemples`), par morceaux ; l'ancienne forge garde le reste. Détail et état :
  `docs/vtx-un-compilateur.md`, section 0.852.
- `forge/forge_vtx.py` (l'assembleur), `forge/test_forge_vtx.py` (dans `verifier.py`), `VTX_FORGE_VTX=1` dans
  `forge128.py` ; `forge128.queue_programme` sorti de `programme_rust` (au passage : `programme_rust` rendait les mots
  du dernier noyau SPIR-V au lieu de ceux du programme quand il y avait des noyaux ; corrigé, personne ne s'en servait).
- Les fluides de Belenos : forgés entièrement par vtxc128, mêmes sorties et même mémoire que la forge Python. Gergovie :
  trois manques (pile() du ramasse-miettes, une variable logique, la recopie des données).
- **0.852b** : Gergovie forgé entièrement par vtxc128 (le cadre du ramasse-miettes, les logiques, les données) : le même
  Rust par lugus et par forge_vtx.py, les mêmes empreintes et images que la forge Python (l'orage à demi-échelle).
  **`lugus forger`** : la forge sans Python (noyau et fin commune embarqués ; `forge/queue_vtx.rs`). Plus lent que la
  forge Python tant que les segments, Taranis, les zones et les pages ne sont pas refaits : la forge Python reste celle
  des essais.
- **0.852c** : les segments (cylindres) et les bandes (l'équipe de Gutuater) écrits par vtxc128 : Gergovie à demi-échelle,
  mêmes empreintes, 8,3 s contre 8,9 s (forge Python) ici sans carte. Reste : Taranis (les noyaux SPIR-V), les zones.

## 0.853 (28 novembre) : Taranis écrit par vtxc128
- Le noyau de Taranis (NoyauTaranis) écrit par vtxc128 (`tk_…`), mot pour mot celui de noyau_vtx.py : Gergovie 14/14,
  les cubes 2/2, l'Auvergne 7/7 ; la fenêtre ou les pages comme la forge. Le noyau de la forge : un noyau absent
  (`&[]`) rend la boucle au processeur. Reste : le lot, « fondre », les noyaux de 32 bits.
- **0.853b** : le lot et « fondre » écrits par vtxc128 : Gergovie 15/15 noyaux mot pour mot (régions, noyau fondu), 6 lots
  et 1 lot fondu comme la forge Python. Essai : `lugus forger` de gergovie_carte et gergovie_etages, à comparer à la forge
  Python sur la carte.

## 0.854 (28 novembre) : la carte en 64 bits, le quaternaire sur la carte, la carte de papier
- Essai 0.853b : `lugus forger` = la forge Python sur la carte (mêmes empreintes, même vitesse).
- Le noyau de vtxc128 : le logique et les mots de quits (et4, ou4, non4, anti, fusion, consensus, qegal, min4, max4,
  addm4, gdot, logique, comme_logique, entier, selon, la valeur sue), nb_bits compté (bogue de noyau_vtx.py : 64
  toujours). Les noyaux de 32 bits abandonnés (décision du créateur : la carte en 64 bits).
- `taranis/interprete.py` (la carte de papier) et `tests/test_taranis_vtx.py` (14 boucles, comparées à Lugus).
- `verifier.py` : 19 étapes de Senos gelées de plus.
- **0.855** : les étages d'un seul envoi (le lot étendu : les boucles dans un « si », le noyau fondu dans le lot ;
  `taranis_fondre_lot`, `gene_fondre_sait` dans le noyau de la forge) ; la division de la carte en 64 bits seulement.
  À mesurer chez le créateur : gergovie_etages forgé par `lugus forger`, contre la forge Python.
## 0.856 (28 novembre) : la forge en vtx par défaut
- Essai 0.855 : étages vtxc128 57,4 / 36,6 / 35,7 i/s (1 % bas 25,6) contre 40,4 / 30,4 / 33,2 (8,0) ; mêmes empreintes.
- `forge128.forger_fichier` : la forge en vtx d'abord, pour tout programme (`VTX_FORGE_VTX=0` : Python seule). Python
  garde la main pour les réactions (plusieurs cœurs), le Druide (`VTX_DRUIDE`, ARN esus/deplier) et Ésus (`VTX_ESUS=1`).
- `tests/test_druide.py` demande Ésus (VTX_ESUS=1) ; vtxc128 écrit la garde du lot fondu (annoncé sous VTX_TARANIS).
- L'essai : Gergovie forgée par `lugus forger`.
- Note : `tests/test_cylindres.py` (la promesse non tenue sur 3 cœurs) peut échouer sur une machine très chargée.
## 0.857 (28 novembre) : les réactions sur plusieurs cœurs dans vtxc128
- Essai 0.856 : tout par `lugus forger` ; étages 59,0 / 37,1 / 35,9 (1 % bas 33,3) ; mêmes empreintes.
- vtxc128 : blocs marqués (val 1 vague, 2 pour chaque, 3/4 souvenirs) ; `rs_vague`, `rs_chaque`, `rs_souvenirs`.
  forge_vtx.py ne renvoie plus les réactions à Python. test_reactions vérifie que le Rust vient de vtxc128.
## 0.858 (28 novembre) : on retire ce qui ne sert plus ; mesurer avant la voie B
- Essai 0.857 : les réactions sur 24 fils 141 / 130 ms contre 451 / 479 sur un seul (3,2 et 3,7 fois) ; noyau unique
  83,0 / 47,6 / 39,4 ; étages 56,0 / 36,5 / 36,1 ; processeur 16,5 (le C++ 33,3) ; mêmes empreintes.
- Retiré (décidé avec le créateur ; dans l'historique git) : Senos en Python (vtx.py), les machines JavaScript, le
  corpus du SPU-32, la forge et la traduction native du SPU-32 en Python, les tests des machines gelées (SPU-32 et
  SPU-64 séparé), `--geles`. Gardé, parce que le vivant en dépend : vtx64.py (la source du prélude de vtxc par
  vocabulaire.py, et la référence de Dunon dans une quinzaine de tests), spu64/spu64.py et qflot.py (vtx128.py les
  importe), les machines de Rust qu'Ogmios embarque (ses modes 32 et 64 bits).
- Retiré : la clepsydre à marges (MARGES, ses 17 fonctions, gergovie_orage_marges.vtx) ; l'orage et le feu restent.
- presenter_cube : `VTX_CARTE_TEMPS=1` dit à la fin où passe son temps (ce que la carte finit, l'image qui redescend,
  la conversion avec l'empreinte, la fenêtre) ; la conversion et l'empreinte en un seul passage. L'essai a l'étape 7.
- La voie B (la chaîne d'échange de Vulkan : l'image de la carte copiée à l'écran sans redescendre) attend ces mesures.
## 0.858a (28 novembre) : vtx64.py retiré ; la carte d'abord ; sortie dans une réaction ; l'étage 2 par les pages
- Retiré : vtx64.py, vtxc/prelude64.py, outils/memes_mots64.py, outils/avant_apres.py, tests/test_serie.py. Les tests
  qui comparaient Dunon à vtx64.py (fma, modules, vocabulaire, faces, toile, selon, gène, vocabulaire étendu,
  catalogue, miroir, cubes mères, reste, cubes nommés, presenter_cube, valeur sue) gardent leur part de Lugus et de
  Dunon par vtxc64 seul. vocabulaire.py ne pose plus le vocabulaire dans vtx64.py : le prélude de vtxc64 reste celui
  que vtxc64.mots porte.
- La carte et le processeur ne sont plus en compétition (décidé avec le créateur) : `Choix` (noyau de la forge) envoie
  à la carte toute boucle qui sait y aller ; sans carte, le processeur ; plus de passage mesuré au processeur.
  `VTX_CARTE=0` : le processeur seul.
- vtxc128 : `sortie(x)` en valeur (un atome « = sortie(b) -> s ») dans la forge en vtx ; une fonction du programme qui
  porte le nom d'une fonction du prélude (« tranche ») ne casse plus les appels du prélude (le prélude garde la sienne
  sous « __prelude_tranche », `ombres_du_prelude`) ; l'étage 2 par la carte des pages (`lire2`, `ecrire2`, et
  `lire2_fi`/`ecrire2_fi` pour un cube lié (F << 24) + i), comme la forge Python : Gergovie au processeur à la même
  vitesse que la forge Python.

## 0.858b (28 novembre) : les zones dans la forge en vtx
- vtxc128 planifie les tableaux serrés comme `planifier_zones` de la forge Python (`rs_planifier_zones`, après
  l'élagage : les fonctions gardées et celles qu'elles appellent) : une zone par `tableau t[n] @E[…]` que rien d'autre
  ne touche ; refusées toutes dès qu'un accès ne dit pas son étage, qu'un champ est lu ou écrit, ou qu'un service peut
  toucher la mémoire ; ni à l'étage 0, ni à l'étage 2 d'un programme `dunon;` (la carte lit le monde), ni sous 64 mots.
  Le Rust : `Z{k}`/`ZA{k}`, `debuter_zones`, `vider_zones` écrits par vtxc128 (forge/queue_vtx.rs ne les porte plus) ;
  dans chaque fonction, l'adresse lue une fois (un nombre, qui passe aux fils des cœurs). Le même temps que la forge
  Python sur un tableau de 100 000 cases (u128 ; la forge Python y multiplie en 64 bits grâce à Ésus).
- Remarque : un programme qui écrit avec `afficher` n'a pas de zones, dans les deux forges (le prélude écrit par une
  adresse sans étage) ; `sortie` n'empêche rien.
## 0.858c (28 novembre) : vers plus rapide que le C et le Rust
- Décidé avec le créateur : Gergovie n'est qu'un test ; le but est le langage autonome, fiable, plus efficace que le C
  et le Rust. Le banc : `mesures/banc/*.vtx` (les programmes de `mesures/src`, en `dunon;` : des entiers de 64 bits
  comme le C et le Rust ; les tables des neutrons rangées dans des tableaux), `outils/banc.ps1` (l'essai : cl /O2,
  rustc -O, lugus forger ; le meilleur de cinq lancements).
- Ici (deux cœurs, gcc -O2, rustc -O, millisecondes) : fib 10 (C 7, Rust 9) ; crible 22 (C 41, Rust 42) ; tri 74
  (C 56, Rust 55) ; adn 11 (C 26, Rust 29) ; neutrons8 19 (C 11, Rust 20) ; neutrons4 22 (C 11, Rust 16). Les mêmes
  résultats partout. Avant (0.858a) : fib 20, crible 234, tri 92, neutrons 4 et 5 secondes.
- vtxc128 : la largeur des cases d'une zone (u8, u16, u32, u64, u128) d'après les bornes de ce qu'on y écrit
  (`rs_borne` : nombres, masques, décalages, restes, ou, sommes et produits qui ne débordent pas ; `rs_bornes_vars` :
  les variables bornées par leurs affectations, jusqu'au point fixe, celles qui montent sans fin élargies ; plusieurs
  passages entre les zones) ; `vider_zones` ne recopie que pour le corpus (FORGE_LIGNE) ; « dunon; » : les paramètres
  et le résultat des fonctions en u64 (`rs_etroit`) ; l'étage 2 en zone dans « dunon; » sauf avec des boucles en
  segments (la carte). `forge/test_forge_vtx.py` vérifie six largeurs contre Lugus.
- Pas encore : les flottants dans la forge en vtx (mandel ne se forge pas) ; Ésus (la division par une constante, les
  produits de 64 bits dans Lugus 128) ; le démarrage (3 ms contre 1 pour le C).
## 0.858d (29 novembre) : les neutrons ; l'autonomie totale
- Décidé avec le créateur : l'autonomie totale (plus de Rust non plus : vtx écrit lui-même le code machine).
- neutrons4 : la table t2 était rangée en u64 (la borne de r passe par gf4_mul, un appel : inconnue), le C la range
  en uint16 (512 Ko contre 128 Ko : le cache) ; écrite avec ses masques (`& 255`, `& 65535`), vtxc128 la range en u8 et
  u16 : 14 ms contre 10 pour le C (le lancement compris). « dunon; » : l'index d'une case « début + k » est k (rs_zone_index).
- Gobannos aujourd'hui (les mots de Lugus traduits un à un, sans Rust) : fib 178 ms, crible 262 ms (forgé : 10 et 22).


## 0.858e (29 novembre) : les flottants dans la forge en vtx
- vtxc128 écrit le Rust des flottants quaternaires (Q32, Q64, Q128 : qflot128.rs, comme Lugus) : les nombres écrits,
  les quatre opérations, les comparaisons (cmp : 0 égal, 1 plus petit, 2 plus grand, 3 incomparable), les conversions
  (flottant, flottant_64/_32/_petuar/_128, entier, arrondi, entier_32, racine, bits) et les conversions implicites.
- mandel forge et rend 5648170 comme Lugus ; lent (1030 ms contre 18 pour le C) : les flottants quaternaires sont
  calculés en logiciel, comme dans la forge Python. Le code machine (0.859) ne les sait pas encore.

## 0.859 (29 novembre) : étape 1 de l'autonomie : vtxc128 écrit le code machine x86-64 lui-même
- `lugus forger PROG.vtx --x64` : vtxc128 écrit l'exécutable entier depuis son arbre (comme il écrit le Rust) : ELF
  pour Linux, PE pour Windows (`--x64-linux`, `--x64-windows` ; KERNEL32 : GetStdHandle, WriteFile, ExitProcess ;
  Linux : write, exit_group). Ni Rust ni Python ni C. Ce qu'il ne sait pas encore va dans code.xm et la forge passe
  par le Rust (et le dit) ; `--seul` : pas de repli (les essais).
- Ce qu'il sait : les programmes « dunon; » (les entiers de 64 bits), les fonctions (le dernier argument dans rax, les
  autres poussés), si/tantque/pour/arrêter/continuer, les opérations (division par zéro et signés comme divu64…
  mods64), les comparaisons (aussi en valeur), !, les tableaux serrés (les zones de 0.858b, une instruction
  `[index * largeur + adresse]`, l'image posée à 0x401000), sortie(…), nb_bits, qegal, les accords (l'un après
  l'autre).
- Les registres : les variables les plus lues (une lecture dans une boucle pèse huit fois plus) dans rbx, rsi, rdi,
  r8 à r15 ; une fonction dont toutes les variables tiennent dans des registres n'a pas de cadre. Une fonction pure
  qui finit par « retour f(…) + x » devient une boucle à accumulateur (comme LLVM).
- Une différence voulue : un index hors d'un tableau serré arrête le programme (message, code 1) ; le Rust irait lire
  le cube (le code machine n'a que ses tableaux).
- forge/test_x64.py : 29 programmes en code machine, tous conformes à Lugus (les essais de vtx128 tels quels et avec
  « dunon; », le banc, des programmes propres : opérations, signés, divisions par zéro, boucles, récursions,
  accumulateur, 14 variables, toutes les largeurs de tableau, le quaternaire).
- Le banc (Linux ici, meilleur de 15, le lancement compris ; x64 / forge Rust / gcc -O2) : fib 10 / 9 / 5 ms (fib(38) :
  133 / 120 / 50), crible 23 / 24 / 44, tri 51 / 56 / 39, adn 8 / 9 / 25, neutrons8 10 / 10 / 9, neutrons4 10 / 11 / 9.
  Le PE n'est essayé que par l'essai du créateur (objdump le lit bien).
- Pas encore : les entiers de 128 bits (sans dunon : 50 des essais), la mémoire hors des tableaux serrés (@e[i], les
  champs, le tas, les textes, le ramasse-miettes), les flottants, entrée(), les fichiers, les cœurs, la carte.

## 0.859b (29 novembre) : mandel en dunon ; Ésus dans la forge en vtx ; une lecture ne crée plus de page
- L'essai 0.859 chez le créateur (Windows) : le code machine écrit par vtxc128 marche (fib 2178309, code 0, 1536
  octets) ; le banc : vtx-x64 fib 24,5 ms (C 25,5, Rust 22,2), crible 29,6 (C 59,3), tri 62 (C 58), adn 26,9 (C 34,4),
  neutrons8 25,5 (C 25,4), neutrons4 25,4 (C 24,8) : à égalité avec le C ou devant, sauf tri. mandel : vtx 1132 ms
  contre 32, et « RÉSULTATS DIFFÉRENTS ».
- mandel : deux raisons. (1) mesures/src/mandel.vtx n'avait pas « dunon; » : le flottant par défaut de Lugus a 128
  bits, calculé en logiciel (U256). (2) Le C et le Rust calculent en float de l'IEEE : le quaternaire arrondit
  autrement, la suite chaotique de Mandelbrot diverge : deux résultats justes chacun dans leur famille (Lugus et la
  forge : 5648170 ; le C et le Rust : 5648809). Le banc le dit maintenant au lieu de crier à l'écart.
- **« dunon; » : le flottant de 64 bits** (Q64, comme Dunon le SPU-64) : `flottant`, les nombres à virgule, flottant(),
  pi()… ; 1.5Q garde le 128 (decision de cohérence : dunon est le monde de 64 bits ; à confirmer avec le créateur).
- Q64 par le matériel (déjà : les doubles exacts, Knuth, Dekker/FMA, puis l'arrondi sur la grille quaternaire) ; la
  comparaison aussi maintenant. mandel en dunon : 890 ms ici (1161 en Q128). Le reste du prix : chaque opération
  quaternaire coûte une quarantaine de cycles de latence (déballer, calcul exact, arrondir, remballer) contre quatre
  pour l'IEEE. La suite possible : garder les flottants déballés (des doubles) dans la forge et le code machine, et
  n'arrondir qu'une fois par opération.
- **Ésus dans la forge en vtx** (rs_esus, comme forge128.py 0.835) : sur Lugus (128 bits), le codon de 64 bits quand
  rs_borne prouve que les deux valeurs et le résultat y tiennent (+, *, / et % par une constante) ; la division et le
  reste par une constante sans division (décalage, ou Granlund-Montgomery : divk128, modk128, m calculé par vtxc128).
  Pas encore porté : les bornes signées (les six points), la membrane (les paramètres bornés par leurs appelants),
  l'ARN du Druide qui déconnecte Ésus d'une molécule.
- **La forge : une lecture d'une page jamais écrite rend 0 sans la créer** (sauf si des cubes attendent sur le disque) :
  neutrons8 sans dunon (des index au hasard sur 128 bits, hors du tableau) créait un million de pages et mourait
  (mémoire) ; 23 ms maintenant, la sortie de Lugus.

## 0.859c (29 novembre) : le code machine en 128 bits ; les flottants déballés
- Demandé par le créateur : garder les flottants déballés, et les programmes sans « dunon; » ; puis la mémoire hors
  des tableaux (2), les flottants dans le code machine (3), puis le Druide (qui pourrait gérer le déballage).
- **Le code machine en 128 bits** (x2_*, vtxc128) : un programme sans « dunon; » s'écrit aussi en x86-64. Une valeur
  dans rdx:rax, la seconde dans rsi:rcx ; les variables par paires de registres (rbx:rdi, r8:r9, r10:r11, r12:r13,
  r14:r15) ou sur 16 octets ; + et - avec la retenue, * en trois produits, les décalages par shld/shrd (127 au plus,
  comme le Rust), la division par R_DIVU (une ou deux divisions du processeur si le diviseur tient en 64 bits, sinon
  la division longue bit à bit) et R_DIVS (les signes ; par zéro et le plus petit par -1 comme divs128l, mods128l),
  les comparaisons par cmp/sbb, sortie en 128 bits (39 chiffres), les tableaux de toutes largeurs (128 compris).
  Le pas d'une boucle pour en 64 bits, comme la forge. forge/test_x64.py : 58 programmes conformes à Lugus (les
  propres aussi en 128 bits, de grands nombres, les essais de vtx128 tels quels).
- Le prix du 128 ici (meilleur de 15) : fib 13 ms (Rust 12), crible 46 (23), tri 80 (76), adn 16 (11) : les index ne
  restent pas encore dans leurs registres et rien n'est rétréci à 64 bits (Ésus dans le code machine : à faire).
  neutrons8 sans dunon lit hors de son tableau : le code machine s'arrête (le Rust lit le cube : 0) ; la mémoire hors
  des tableaux (2) le réglera.
- **Les flottants déballés dans la forge** (Q32, Q64) : qflot128.rs : `d` (le double exact d'un nombre, NaN hors de
  la zone sûre), `add_d`, `sub_d`, `mul_d`, `div_d` (le calcul exact, puis l'arrondi sur la grille quaternaire, fait
  sur les bits du double : la retenue passe d'elle-même dans l'exposant), `pack` (remballer). Vérifié contre le calcul
  ordinaire sur 8 millions d'opérations par format : 0 écart. vtxc128 : une expression de + - * / sur des feuilles
  pures se calcule déballée (rs_bin_deballe, rs_cmp_deballe), refaite par le calcul ordinaire si un NaN apparaît ;
  dans une fonction simple, chaque variable flottante a son double (vd_, NaN quand v_ fait foi) : lue et écrite sans
  remballer. mandel (dunon, Q64) : 890 → 439 ms ici (1161 en Q128, toujours logiciel). Le C : 21 ms.
- « dunon; » : les tableaux de flottants rangent des Q64 (en_bits), un flottant de 64 bits écrit compte dans un
  littéral, `pour v: flottant dans t` n'enveloppe pas deux fois ; la forge sait comme_flottant(_32, _petuar),
  flottant_signe, flottant_petuar_signe et `!` (N_NONLOG) en valeur et en condition.
- **L'épissage par défaut dans la forge en vtx** : elle ne donne que le noyau de Taranis (l'épissage rapide) ; sans
  VTX_EPISSAGE=rapide, ses boucles en segments restaient au processeur sans le dire. Maintenant le noyau de Taranis
  est son chemin par défaut quand la carte fait les entiers de 64 bits (la carte d'abord, le processeur sans elle) ;
  VTX_EPISSAGE=sur au lancement le refuse. tests/test_taranis_noyaux.py demande la forge Python (VTX_FORGE_VTX=0) :
  il essaie ses noyaux de 32 et 64 bits (SwiftShader, ici, n'a pas les entiers de 64 bits).

## 0.859d (29 novembre) : la mémoire hors des tableaux dans le code machine
- La mémoire de Lugus dans le code machine (x_memoire_routines) : des pages de 65536 mots de 128 bits (1 Mo), prises au
  système à la première écriture (mmap sous Linux, VirtualAlloc sous Windows : à zéro), trouvées par une table de 4096
  cases (la clé : étage << 48 | numéro de page, plus un ; la case par le nombre d'or) et la dernière page vue ; une page
  jamais écrite se lit 0 sans être créée. L'adresse comme Spu128::place (l'étage dans les bits 63-62, ou 127-126 ; au
  plus 48 bits d'index, sinon un message et le code 1).
- `@e[i]`, `@(e)[i]`, `@[a]` en lecture et en écriture (R_LIRE, R_ECRIT) ; une case hors de son tableau serré passe
  par la mémoire (comme le Rust : etg(a, étage)), par un chemin froid écrit après la fonction (le chemin chaud ne
  change pas) ; les données du programme recopiées dans leur étage (une boucle sur leurs mots, rangés dans
  l'exécutable). Pas encore : l'étage 0 écrit en constante (le code et ses textes, que le code machine n'a pas).
- forge/test_x64.py : 88 programmes en code machine, tous conformes à Lugus (58 avant). neutrons8 sans dunon : 29 ms
  (le Rust 23), la sortie de Lugus.
- Pas encore : les textes (N_ETIQ : l'étage 0 de Lugus), les structures (le tas : nouveau, __service, les brins),
  les logiques, les flottants, gdot et gemv, <<q, les appels en valeur (N_RLIRE, N_RECRIRE).

## 0.859e (29 novembre) : le tas, les structures, les textes et les brins dans le code machine
- Les quatre étages de Lugus (rappel, pour le code machine) : **0** le code, les textes écrits et les données du
  programme (de l'ADN au lancement), la pile (depuis 2^31 - 1, vers le bas) ; **1** les tableaux déclarés
  (`tableau t[n] @1[…]`), l'image (`ecran`, `presenter` : un point par mot) ; **2** les cubes du programme (les cubes
  nommés, leurs fréquences ; la carte des pages de Taranis) ; **3** le tas (depuis 8388608 : textes construits,
  structures, tableaux dynamiques), ses listes libres (14680064 + taille), sa réserve, les mots du système (14680056
  le sommet, 14680058-59 l'image, 14680200 les poignées protégées, 16777200 les hypothèses).
- Le code machine : les variables, paramètres et résultats d'un type d'un mot (structure, texte, poignée de tableau) ;
  les champs (lire, écrire), `Struct { … }` (nouveau du prélude, puis les champs), les services 10 (mémoire pleine),
  26 (un bloc du tas à zéro), 32 et 33 (un indice hors d'un tableau dynamique : la machine s'arrête) ; les textes
  écrits (N_ETIQ : l'adresse que Lugus leur donne, posée à la fin ; leurs mots recopiés à l'étage 0 au départ,
  R_INIT, et marqués ADN) ; les brins (un octet par mot après les mots de sa page : brin, marquer_adn, marquer_arn,
  liberer_brin ; une écriture sur de l'ADN arrête la machine, comme Lugus).
- Le ramasse-miettes : le code machine n'a pas la pile de Lugus pour trouver ce qui sert encore ; `ramasser` y rend 0
  (ne libère rien) : un tas plein arrête le programme (« mémoire pleine ») là où Lugus ramasserait.
- forge/test_x64.py : 101 programmes en code machine, tous conformes à Lugus (88 avant ; aussi le brin, les tableaux
  dynamiques, trier, copie, la liste chaînée). mesures/banc/tas.vtx pour l'essai sous Windows.
- Pas encore : les logiques (les quatre valeurs), les flottants, l'étage 0 écrit en constante, gdot, gemv, <<q, les
  appels en valeur (N_RLIRE, N_RECRIRE), les champs d'une valeur qui n'est pas une structure (les points de matière).

## 0.859f (29 novembre) : les logiques dans le code machine
- Le type logique (un mot : 0 inconnu, 1 faux, 2 vrai, 3 variable ; 64 logiques par mot en dunon, 128 sans) est un type
  d'un mot pour le code machine : variables, paramètres, résultats de fonction. vrai, faux écrits valent leur code là où
  l'on attend un logique (soit, retour, argument, comparaison avec un logique : x_log, x_log_p, x_cmp_log, comme
  rs_expr_v), 1 et 0 ailleurs ; inconnu, variable (N_QNOMBRE) sont des constantes simples.
- Les opérations, sans saut : et4, ou4 (masques 0xAAAA… et 0x5555…), non4, anti (non4 puis ^3 pour un logique, ~ pour un
  mot), fusion (|), consensus (&), logique(n) (0 donne faux, sinon vrai), comme_logique (& 3), entier(l). Sans dunon et
  sur un mot entier (128 bits), chaque moitié est traitée à part.
- « selon » sur un entier (la valeur sue) : le plus grand inconnu, le suivant faux, le troisième variable, sinon vrai
  (x_valeur_sue, comme le générateur).
- Corrigé en passant : N_QNOMBRE n'était pas une valeur simple dans x2_charger (le code machine 128 bits lisait une
  variable sans nom : plantage).
- forge/test_x64.py : 110 programmes, tous conformes à Lugus (les logiques en 64 et 128 bits). mesures/banc/logiques.vtx
  pour l'essai sous Windows.
- Pas encore : les flottants (prochaine étape), l'étage 0 écrit en constante, gdot, gemv, <<q, N_RLIRE, N_RECRIRE, les
  points de matière, le ramasse-miettes natif.

## 0.859g (29 novembre) : les flottants de 64 bits dans le code machine
- Avec `dunon;`, le flottant (Q64 : quit d'état, exposant de base 4 sur 10 bits, mantisse de 52 bits, biais 537) est un
  mot du code machine : variables, paramètres, résultats, nombres écrits (leurs bits), afficher (le prélude :
  `__afficher_f`, `ecrire_flottant`, Burger et Dybvig, tout en vtx), comparaisons, `+ - * /`, `0 - x`, `flottant(n)`,
  `flottant_signe`, `comme_flottant`, `entier`, `arrondi`, `racine`, `bits`, `abs`, `min`, `max`, et l'entier rendu
  flottant là où l'on attend un flottant (soit, retour, argument : x_expr_v).
- Les opérations : les routines de `forge/x64/qflot64.s` (de l'assembleur écrit à la main : le calcul logiciel de
  qflot128.rs, add_logiciel, mul_logiciel, div_logiciel, racine, cmp_logiciel, de_entier, vers_entier, en entiers
  seulement : l'arrondi au plus près pair sur la grille quaternaire, les sous-normaux, l'infini, inconnu et variable).
  `forge/x64/recopier.py` les assemble (as) et recopie leurs octets dans vtxc128.vtx (x_flot_routines) ; vtxc128 les
  écrit ensuite lui-même dans chaque exécutable qui calcule en flottants (2,5 Ko). La division : un quotient de 62 ou 63
  bits et le reste collé (le même arrondi que les 256 bits de qflot128) ; la racine : Newton en entiers depuis 2^63.
- Vérifié : `forge/x64/essai` (Linux) compare les routines à qflot128.rs sur des millions de couples tirés au hasard
  (états, infinis, sous-normaux, exposants extrêmes) : 0 écart sur 3 millions × 11 opérations ;
  `mesures/banc/flottants.vtx` (20 000 couples de toutes sortes, le résumé de tous les résultats) : le même que Lugus.
- ecrire_car (canal 1 : le texte en UTF-8, gardé et montré à la fin après la ligne des sorties, comme Lugus ; canal 0 :
  une sortie ; les autres, des fichiers : rien encore). afficher(x) choisit la version du prélude selon le type de x
  (x_nom_appel, comme appel). Une fonction que le code de Lugus recopie en place (jamais appelée) est produite aussi
  (demander).
- Corrigé (un défaut du 0.859) : une fonction dont un paramètre poussé n'a pas de registre (plus de 11 variables)
  n'avait pas de cadre mais lisait ce paramètre par rbp (plantage) : il lui faut le cadre.
- forge/test_x64.py : 118 programmes, tous conformes à Lugus. mandel en code machine : le même résultat (5648170) ;
  ici 0,9 s, contre 0,56 s pour la forge Rust (les flottants déballés en doubles) et 3,6 s pour Lugus : chaque opération
  est un appel (les registres gardés, le flottant décodé puis remballé). Le gain viendra du déballage (des doubles dans
  les registres xmm d'une opération à l'autre, l'arrondi sur la grille à chaque fois, comme rs_fd) : le travail du
  Druide.
- Pas encore : le flottant sans `dunon;` (128 bits, flottant_petuar), flottant_32, entier_32 d'un flottant, les
  comparaisons signées (.<) de flottants, les fichiers (ouvrir, lire_car), gdot, gemv, <<q, l'étage 0 écrit.

## 0.859h (29 novembre) : tous les flottants dans le code machine, et le déballage
- Les trois flottants quaternaires de Lugus sont des mots du code machine : Q32 (`flottant_32`), Q64 (`flottant` avec
  `dunon;`, `flottant_64`) et Q128 (`flottant` sans `dunon;`, `flottant_petuar` : dans rdx:rax). Et l'entier_petuar
  sans dunon (un mot de 128 bits signé : / % >> et l'ordre en signé ; `bits`, `bas`, `haut`, `entier_petuar_de`,
  `entier_petuar_signe`). Les opérations, les comparaisons, les conversions d'un format à l'autre (Fmt.vers), depuis
  et vers les entiers (de 64 ou de 128 bits, signés ou non), `racine`, `abs`, `min`, `max` (Q128 : `__pq_abs`… du
  prélude), les fonctions mathématiques du prélude (`sinus_128`…, en vtx), `afficher`.
- `forge/x64/qflot.s` (remplace qflot64.s) : les routines de Q32 et Q64 (une macro, PETIT), celles de Q128 (le produit
  de 224 bits ramené à 126 bits collés, la division bit à bit de 256 bits, la racine chiffre par chiffre), les
  conversions. Vérifié par `forge/x64/essai` contre qflot128.rs : 1 000 000 de tirages par format, 0 écart.
- Le déballage (x_deballe_bin, x_deballe_cmp, x_fd ; Q32 et Q64, avec dunon) : comme rs_fd de la forge Rust, une
  expression de + - * / sur des feuilles pures est calculée en doubles dans xmm0 et xmm1 (les routines d, add_d,
  sub_d, mul_d, div_d, pack de qflot.s : la somme exacte de Knuth, le produit exact de Dekker, le reste exact de la
  division, l'arrondi sur la grille quaternaire à chaque opération ; vérifiées contre qflot128.rs, et contre le calcul
  ordinaire au bit près) ; NaN hors de la zone sûre : l'expression est refaite par le calcul ordinaire. Une
  comparaison aussi. Un nombre écrit devient son double à la compilation (x_d_const).
- Le Druide du code machine (dans x_fonction : le choix des ombres) : dans une fonction qui a une expression à
  déballer, les variables flottantes les plus lues (au plus 10) gardent leur double dans xmm6 à xmm15 (leur ombre),
  tenue à jour à chaque affectation (le double de l'expression déballée, sans rien recalculer) ; une feuille ombrée
  ne coûte plus rien. Les ombres sont gardées dans le cadre et rendues à la sortie (une fonction appelée ne change pas
  celles de son appelant ; Windows garde aussi xmm6 à xmm15). Ce n'est pas encore le Druide de vtx (le programme qui
  relève Ésus dans son cube) : il décide ici, dans vtxc128, par le compte des lectures.
- Corrigé : -x seul d'un sous-normal ne se déballe pas (un sous-normal ne se remballe pas depuis un double).
- mandel en code machine : 0,64 s ici (0,9 s en 0.859g), contre 0,51 s pour la forge Rust ; le même résultat. Ce qui
  reste : un appel par opération (l'arrondi sur la grille, une trentaine d'instructions), les valeurs passées par la
  pile entre deux opérations.
- forge/test_x64.py : 126 programmes, tous conformes à Lugus (mesures/banc : flottants32, flottants128, deballage).
- Pas encore : le déballage sans dunon (Q64 dans un programme de 128 bits ; Q128 n'a pas de double), entier_32 d'un
  flottant en valeur (le type entier_32 n'est pas encore un mot du code machine), les comparaisons signées (.<) de
  flottants, de_ieee, vers_ieee.

## 0.859i (29 novembre) : le déballage en ligne, et le Druide qui le juge
- En ligne (sans appel) pour Q64 : la grille quaternaire, la somme exacte, le produit exact, le remballage
  (`forge/x64/enligne.s`, recopiés par recopier.py dans x_en_ligne ; vérifiés contre qflot128.rs : 1 000 000 de
  tirages, 0 écart). La grille sans saut (cmov, sbb), sauf hors de la zone sûre ; le produit exact par le FMA quand le
  processeur l'a (cpuid et xgetbv au départ, dans XB_FMA), sinon Dekker. r10 et r11 sont réservés dans une fonction qui
  déballe ; les valeurs intermédiaires restent dans les registres xmm libres (après les ombres, gardées dans le cadre),
  une feuille simple (une ombre, un nombre écrit) va droit dans xmm1.
- mandel en code machine : 0,34 s ici, contre 0,51 s pour la forge Rust (0,64 s en 0.859h).
- Le Druide et le déballage :
  - la forge du code machine lit l'ARN du Druide (PROG.arn à côté de l'exécutable, recopié pour vtxc128 en
    druide.arn) : « deballer MOLÉCULE 0 » déconnecte le déballage de la molécule (les routines, le même résultat) ;
  - elle range le relevé (PROG.deballe : « deballer MOLÉCULE EXPRESSIONS POIDS ÉTAT », le poids huit fois plus par
    boucle) ;
  - `lugus chronometrer PROG.exe [N]` : le meilleur de N passages, rangé dans PROG.temps (ce que lit le Druide) ;
  - `druide/druide.vtx` lit le relevé à la place de PROG.esus : un gène par molécule (« deballer MOL », 4047 dans son
    cube, sa lignée en 4048), une mutation à la fois sur une molécule qui pèse (2 % du poids), le parent et la variante
    tour à tour, jugée par paires (3 %, les règles de Gutuater : gardée ou rejetée), huit paires sans décision : le
    parent reste. Son carnet : PROG.druide-x64 ; l'ARN garde ses autres lignes (esus, deplier).
  - tests/test_druide_deballe.py (dans verifier.py) : la mutation essayée, entendue par la forge, rejetée (les doubles
    vont plus vite), toutes les variantes au bit près de Lugus.
- Ce que le Druide ne fait pas encore ici : le poids est compté à la compilation (pas encore à l'exécution, comme
  PROG.poids de la forge Python) ; il ne choisit pas encore les ombres elles-mêmes (vtxc128 les choisit par le compte
  des lectures) ; la boucle forger, chronometrer, druide se lance à la main (ou par l'essai).

## 0.859j (29 novembre) : le Druide mesure, choisit les ombres, et se lance seul
- La passe de mesure du code machine (VTX_DRUIDE=poids, la forge pose druide.mesure pour vtxc128) : chaque molécule
  compte ses appels et ses tours de boucle (inc qword, un compteur par molécule après le texte) ; à la fin,
  « poids MOLÉCULE N » sur la sortie des erreurs. Le Druide juge alors sur le travail mesuré (PROG.poids), plus sur le
  poids compté à la compilation.
- Un second gène par molécule : « ombres MOL » (les variables flottantes gardées dans xmm6 à xmm15, ou non ; 4049 dans
  le cube du Druide) ; l'ARN « ombres MOLÉCULE 0 » est lu par la forge (le relevé dit l'état des deux gènes). Les
  ombres ne s'essaient que là où le déballage est connecté.
- `lugus evoluer PROG.vtx [G]` : la passe de mesure, puis G générations (forger avec l'ARN, le meilleur de 3
  passages, le Druide sur le relevé), sans rien d'autre que lugus. Sur mandel : les deux mutations essayées (sans
  ombres : 0,73 s ; sans déballage : 0,9 s ; contre 0,34 s), rejetées ; la lignée est stable.
- tests/test_druide_deballe.py : aussi la passe de mesure (lourde porte ses 300 000 tours, legere un appel) et lugus
  evoluer.


## 0.859k (30 novembre) : les fichiers en code machine, le gène fin des ombres, et le point fixe natif
- Le gène fin des ombres : « ombre MOL VAR » (une variable flottante coupée de son registre xmm, les autres gardées) ;
  le relevé dit l'état de chaque variable (« ombre MOL VAR E »). L'inventaire du code machine (VTX_X64_TOUT=1 : la forge
  pose x64.tout) : un manque ne s'arrête plus à la première fonction, tout ce qui manque est dit.
- Les fichiers en code machine (forge/x64/fichiers.s, deux variantes : l les appels système de Linux, w KERNEL32 ;
  recopiés par recopier.py) : ouvrir_lecture, ouvrir_ecriture (et « octets: »), lire_car, fin_de, ecrire_car sur un
  canal de fichier, fermer, entree() (les arguments de la ligne de commande, comme l'entrée de Lugus), jeter_cube
  (service 13 : les pages du cube remises à zéro), le service 29. Le bloc des fichiers est en XB_IO ; les chemins sont
  relatifs au dossier courant. Pas encore : lire sur l'entrée standard (canal 1).
- Trois défauts trouvés en faisant compiler vtxc128 par lui-même, en code machine :
  - x_service prenait tout appel f(10|13|26|29|32|33, x) pour un service : noeud(26, l) (N_POUR vaut 26) était
    compilé comme « mettre à zéro un bloc ». Seul __service l'est maintenant.
  - Depuis 0.858a, une fonction du prélude cachée par le programme garde sa version (« __prelude_NOM ») : le prélude
    de vtxc128 avait donc son propre « nouveau », un second tas qui partait du même mot que celui de vtxc128 ; en code
    machine, __texte_tas y écrasait le contexte du compilateur. « nouveau » n'a plus d'ombre : un programme qui a son
    tas le donne au prélude.
  - Une erreur du code machine (adresse hors des 48 bits, mémoire pleine…) vide aussi le texte déjà écrit (canal 1).
- Le point fixe natif : vtxc128 forgé par lui-même sur Lugus (génération 1), puis ce code machine compile vtxc128.vtx
  sans Lugus ni Rust (4,4 s au lieu d'environ 40 s sur Lugus) : l'exécutable écrit est le même, octet pour octet, et la
  génération suivante aussi. Les mots (code.mots) qu'il écrit sont ceux de vtxc128 sur Lugus, pour vtxc128.vtx et pour
  les 49 programmes des exemples et du banc.
- `lugus autonomie vtxc/vtxc128.vtx [DOSSIER]` : les trois générations et la comparaison (Linux et Windows).
- Pour déboguer le code machine : VTX_X64_TOUT=1 avec VTX_X64_CARTE=FICHIER donne la carte des fonctions (leur adresse
  dans l'image), à lire avec gdb.

## 0.859l (30 novembre) : les tableaux de quits et de logiques en code machine
- L'instruction 31 (N_RECRIRE, t[i] = v d'un tableau de quits ou de logiques) : abaissée en instructions ordinaires
  (x_rangee_ecrite, les mêmes __qi et __qv que Lugus) ; la lecture (N_RLIRE) par rangee_basse ; __large et
  __code_logique en code machine (vrai et faux écrits : leur code 2 et 1, pas leur valeur d'entier).
- Les comptes vectoriels (64 quits d'un coup) : x_elargir répète sur 128 bits les masques BITS_F, BITS_V, 2^64 - 1
  comme expr_large (sinon la moitié haute du mot était perdue : 102 au lieu de 150).
- Avec « dunon; », un tableau de quits reste « pas encore » (le mot de quits a 128 bits).
- mesures/banc/quits.vtx. test_x64 : 129 conformes, 0 écart. Le point fixe tient.
- L'inventaire (VTX_X64_TOUT=1 sur les 221 programmes du dépôt) : 74 ont encore un manque ; d'abord __service
  (presenter 30, horloge 29, cadence 25, presenter_cube 11, gene et noter_gene 20, touche, souris…), puis le
  flottant_petuar en dunon (29), les valeurs 70 et 71, gdot, __mot128.
- Les fonctions passées en valeur (N_FREF, N_APPELV) : la valeur est celle de Lugus (l'adresse de la molécule dans les
  mots : le programme voit le même nombre) ; l'appel passe par un trampoline (x_routine_tramp : la valeur comparée à
  chaque fonction nommée en valeur, puis le saut), rcx et r11 gardés ; les arguments convertis au type de la
  signature. Un type de fonction compte comme un mot (x_mot). mesures/banc/valeurs.vtx.
- Les services 18 (horloge, horloge_us), 19 (cadence : rien n'attend, pas de fenêtre), 22 (etat_disque : inconnu),
  25 (instructions : 0, comme la forge), 35 (gene : inconnu), 36 (noter_gene : 0) : io_horloge et io_cadence dans
  fichiers.s (Linux : clock_gettime ; Windows : QueryPerformanceCounter et QueryPerformanceFrequency, deux imports de
  plus : 12). L'inventaire : 62 programmes sur 222 ont encore un manque (74 avant).
- Restent des services : presenter et presenter_cube (la fenêtre), touche, souris, molette, appuyee, ranger_cube,
  cube_mere, sauver_bloc, charger_bloc, lister_dossier, dossier_present, face, centre.
- sauver_bloc et charger_bloc en code machine (R_BLOC, écrit par forge/x64/bloc_gen.py ; io_ouvrir : le mode 3, des
  octets lus tels quels, le mode 5, des octets écrits) : le même fichier que Lugus, octet pour octet. gdot et __mot128.
  test_x64 : 135 conformes. Restent : la fenêtre (presenter, presenter_cube, touche, souris, molette, appuyee : 54 cas),
  ranger_cube, cube_mere, lister_dossier, dossier_present, face, centre, bruit, arrondi.
- lister_dossier et dossier_present (io_lister : Linux getdents64 et fstatat ; Windows GetFileAttributesW,
  FindFirstFileW, FindNextFileW, FindClose : 16 imports), bruit (le compteur du processeur mélangé), presenter_cube
  (R_PCUBE, forge/x64/pcube_gen.py) ; presenter, souris, touche, molette, appuyee, le glissement : sans fenêtre (comme
  Lugus lu par un tube). L'inventaire : 19 programmes sur 227 ont encore un manque : le flottant_petuar avec « dunon; »
  (le lecteur d'ADN), ranger_cube et cube_mere (le Druide), Ogmios en vtx (des paramètres qui ne sont pas des
  entiers, lancer), le flottant_32 écrit (N_SNOMBRE), la fenêtre.

## 0.859m (1er décembre) : le runtime du code machine écrit en vtx ; le Druide et le lecteur d'ADN forgés
- L'essai 0.859m (Windows) : tout comme Lugus sauf dossier-x64.exe (0xC0000005) : r8 et r9 (volatils pour Windows)
  n'étaient pas gardés autour de FindFirstFileW dans io_lister. Corrigé.
- **Le runtime du code machine** (`vtxc/runtime_x64.vtx`, recopié dans vtxc128 par `vtxc/runtime_x64.py`, la fonction
  texte_runtime_x64) : ce que la machine Lugus fait en Rust pour un service, le code machine le fait en vtx. Glissé
  devant le prélude (le premier d'un nom l'emporte) seulement pour --x64 et si le programme nomme ranger_cube,
  cube_mere ou __service. Il contient ranger_cube et cube_mere (comme spu128.rs, miroir::ecrire_double et
  hote::mere_mettre_a_jour) : le cube, son anti-cube, son ombre, le cube mère et sa coiffe, octet pour octet.
  Dans le prélude, + n'additionne pas des textes : __texte_plus.
- Deux fonctions du runtime sont faites d'un coup par le code machine (io_page, io_lire_page dans fichiers.s :
  65 536 mots et leurs brins) ; en vtx, les mêmes octet par octet, pour Lugus. Le service 41 (le code machine
  seulement) : la page existe-t-elle. ranger_cube : 2,4 s avant, 0,1 s après.
- **Les sous-cubes relus** : Lugus relit une page rangée au premier accès ; le code machine relit d'un coup tous les
  sous-cubes du cube mère quand le programme le nomme (cube_mere), sauf les pages déjà en mémoire. Sans cube mère, un
  cube rangé n'est pas relu par le code machine (pas encore : l'étape des cubes sur le disque).
- **« dunon; » avec des entiers ou flottants de 128 bits** (entier_128, flottant_petuar, sinus_128, 1LL…) : tout le
  code machine du programme est en 128 bits (rdx:rax), l'entier ramené à 64 bits comme Lugus le fait (les opérandes
  d'une opération de l'entier : le haut nul, ou le signe de 64 bits pour ./ .% .< .>> ; le résultat : le haut nul).
- **lire_car(1) : l'entrée du programme** (lire_ligne) en code machine, en UTF-8, par morceaux de 2048 octets
  (Linux read ; Windows GetStdHandle et ReadFile).
- Les services 27 (le compilateur du lecteur d'ADN : inconnu, comme Lugus sans compilateur), 30 (cube_mere),
  31 (face et centre : 0, le code machine n'a pas le cube du programme, comme Lugus sans lui) ; le flottant_32 écrit
  (N_SNOMBRE).
- Vérifié (Linux) : le lecteur d'ADN forgé (chimie/adn.vtx) relit un ADN intact et 44 ADN abîmés comme Lugus (même
  compte rendu, même ADN relu) en 15 ms au lieu de 68 ; le Druide forgé, trois forges de suite depuis rien : la même
  sortie et les mêmes 79 fichiers que Lugus, en 0,9 s au lieu de 3 s ; mesures/banc/cubes.vtx (trois passages).
- forge/test_x64.py : 138 conformes, 0 écart (le code machine lancé dans un dossier à lui). L'inventaire : restent Ogmios en vtx (des paramètres qui ne sont pas des entiers, lancer), comme_flottant_petuar,
  vers_ieee128, arrondi à deux arguments, __rompre (les promesses touche), le champ d'une valeur qui n'est pas une
  structure, les paramètres entier_32, la fenêtre.

## 0.859n (5 décembre) : les points 1, 2 et 7 de la revue du langage
- L'essai 0.859n (Windows) : tout comme Lugus (dossier corrigé, les cubes rangés, le Druide trois forges, le point fixe).
- Les essais : la section 3 (Gergovie au processeur seul) devient l'apprentissage de Gutuater au processeur (Gergovie
  mesurée avec VTX_REGLAGE=1, puis `lugus gutuater\gutuater.vtx` sur son nemeton), à la demande du créateur.
- L'ordre choisi par le créateur pour la revue : 1, 2, 7, 6, 5, 3, 4, 8.
- 1 : `nombre_arguments()`, `argument(i)` (services 37 et 38 ; Lugus, la forge, le code machine : io_argument).
- 2 : `lire_fichier`, `ecrire_fichier`, `joindre`, `formater` dans le prélude.
- 7 : plusieurs fonctions du programme du même nom, une par type de nombre (`surcharger`, dans les deux compilateurs ;
  le choix à l'appel par `generique` / `nom_generique`, comme les variantes du prélude).
- vtx128.py garde maintenant les ombres du prélude (`__prelude_NOM`) comme vtxc128 depuis la 0.858a : sans
  optimisation, les deux compilateurs différaient pour un programme qui reprend le nom d'une fonction du prélude.
- Le témoin de vtxc128 seul refait : 20 sorties changées, seulement les empreintes du réglage 100 (le prélude entier).
- `verifier.py --deux` : tout est conforme.
- Suivant : 6 (`entier_64` par variable : un type de plus, comme `entier_32`, dans les deux compilateurs et le code
  machine).
- 6 fait : `entier_64` (et `long`) par variable sur Lugus : le type `l` (vtx128.py) / `T_L` (vtxc128), comme `entier_32`
  à 64 bits (ZEXT.64 après + - * << / ~, SEXT.64 pour ./ .% .>>, le bit 63 pour les comparaisons signées, abs/min/max,
  `entier_64()`, les conversions). Les mêmes mots dans les deux compilateurs ; un test de plus dans TESTS_128. La forge
  (forge128.py, et le Rust de vtxc128) et le code machine le refusent en le disant (comme l'entier_32). Le Druide
  conseiller le dit (conseil 4 changé). `verifier.py --deux` : conforme, le témoin de vtxc128 seul complété (1 sortie).
- 5 fait (la voie A, choisie par le créateur ; B plus tard pour le débogage) : les fonctions à état (`: T?`, `retour
  inconnu / variable / faux`, `selon … vrai(v)`), traduites par les deux analyseurs en instructions ordinaires (le mot
  d'état @3[16777210], ETAT_RESULTAT) : Lugus, la forge et le code machine sans rien de plus. `verifier.py --deux` :
  conforme, le témoin complété (1 sortie).
- 3 fait : les fonctions sans nom (`fonction(a) { … }` dans une expression) : écrites à part (`__fermeN`, après la
  fonction autour) ; les variables de la fonction autour qu'elles nomment vivent dans une boîte d'ARN (`__boite`, une
  par appel de la fonction autour, `__boite_neuve`) ; la valeur est un bloc [fonction, appels restants, boîte, places
  nommées (un bit chacune)] (`__fermer`) ; un appel par valeur passe par `__resoudre` (seulement si le programme a des
  fonctions sans nom) qui range la fermeture appelée en @3[16777211] (ENV_COURANT), où son prologue relit sa boîte.
  `vit N` (demande du créateur : effacer la boîte sauvegardée après 1, 2 ou 3 appels) : morte, ses places effacées,
  l'appel rend 0 et l'état inconnu ; `confirmer(f)` : ses places en ADN. Les mêmes mots ; vtxc128 : le prélude amène
  ses fonctions dès qu'il voit `fonction (` ; vtx128.py lit maintenant `entier_64` du prélude comme `l` (les boîtes
  d'entier_64), comme vtxc128. Le code machine : une expression seule qui appelle une valeur (`f();`) est acceptée.
  `verifier.py --deux` : conforme (74 min), le témoin de vtxc128 seul complété (1 sortie, et les empreintes du réglage 100).
- Une variable qui reçoit une fonction (une fonction sans nom, le nom d'une fonction, ou une autre variable de ce genre)
  l'emporte à l'appel sur la fonction du prélude ou intégrée du même nom (`soit bas = fonction() {…}; bas();` appelait
  l'intégrée `bas`). Une variable qui reçoit autre chose (`soit longueur = 5;`) laisse l'appel à la fonction. Les deux
  compilateurs (`valeurs` / `valeurs_de`), un test de plus ; `verifier.py --deux` : conforme.
  Pas encore : un paramètre qui porte le nom d'une fonction du prélude (son contenu n'est pas connu à la compilation).
- Les fermetures, suite (demandes du créateur, 5 décembre) : trois phases (vive, fanée, morte) au lieu d'une mort
  brutale ; `vit N` (appels par phase) et `dure D` (millisecondes par phase, `horloge`) ; `phase(f)` (vrai, inconnu,
  faux) ; `raviver(f)` ; une mort n'efface que les places de la fermeture seule (effacables / N_EMASQUE : posées à la fin
  de la fonction autour). La fermeture : un bloc de 9 mots (voir le prélude).
- 4 fait : les espaces de noms, `importer "x.vtx" comme NOM;` : le chargeur entoure le texte de `__module NOM;` et
  `__fin_module;` (au début de la ligne qui suit : les lignes ne changent pas) ; une passe sur les jetons (modules,
  dans les deux compilateurs, avant regions) fond `NOM.x` en `NOM__x` et renomme les noms du niveau du programme du
  module, le plus profond d'abord. Un fichier est lu une fois par chaîne de noms de modules. tests/test_modules.py.
- Le brin libre : à sa mort, une fermeture rend ses places (liberer_brin).
- 8 fait : la date (service 18, argument 2 : les secondes depuis 1970 ; le code machine : clock_gettime(REALTIME) ou
  GetSystemTimeAsFileTime), le calendrier écrit en vtx dans le prélude (date_…) ; lancer (service 40 : Rust
  Command sh -c / cmd /C ; vtx128.py subprocess ; le code machine : fork, execve /bin/sh, wait4, ou CreateProcessW
  « cmd /c », WaitForSingleObject, GetExitCodeProcess ; la sortie gardée vidée d'abord) ; connecter (service 42 :
  TcpStream dans Lugus, socket dans vtx128.py ; le code machine rend -1). Quatre imports de KERNEL32 de plus (20).
  tests/test_modules.py : lancer (Lugus, code machine de Linux) et le réseau (Lugus, un serveur local).
  À essayer sur Windows : lancer et la date du code machine (CreateProcessW n'a pas tourné ici).
- 0.859o (6 décembre) : l'essai 0.859o (Windows) : les points 3, 4 et 8 comme Linux, Lugus et le code machine.
  Le réseau dans le code machine (l'autonomie d'abord, demande du créateur) : io_connecter (fichiers.s), un canal du
  genre 6 (+ 8 le tampon de 16 384 octets : la réception, l'envoi à + 8192 ; + 16 reçus, + 24 lus, + 40 la fin vue,
  + 48 le socket, + 56 à envoyer) ; lire_car, ecrire_car, fin_de, fermer le connaissent. Linux : socket, connect,
  read, sendto (MSG_NOSIGNAL), l'hôte : IPv4 écrite, « localhost », ou le DNS (io_dns : resolv.conf, une question A
  en UDP, SO_RCVTIMEO 3 s, les CNAME et la compression sautés ; essayé avec un faux serveur DNS par unshare -m).
  Windows : LoadLibraryA et GetProcAddress (22 imports), ws2_32 (WSAStartup, getaddrinfo, socket, connect, send,
  recv, closesocket, freeaddrinfo) au bloc + 81200 ; à essayer (essai 0.859p : example.com:80).
- Le pilote vtx (l'autonomie : demande du créateur) : dans vtxc128, principal passe au pilote quand le premier argument
  n'est pas un nombre (le protocole de Lugus et des générations reste : des nombres) ; compiler_tout (la compilation,
  commune) ; c.x_sortie (le nom de l'exécutable) ; le pilote n'emploie que __service (37, 38, 40, 43) : le vtxc128
  d'avant (l'étage 1 de renouveler) ne connaît pas les fonctions récentes du prélude (« argument » refusé). systeme()
  (service 43 ; code machine : la cible écrite). lancer sous Windows : `cmd /s /c "…"` (les guillemets de la commande
  passent ; Rust : raw_arg). tests/test_modules.py : vtx PROG.vtx ARGUMENTS et vtx forger.
- Le Druide professeur de Gutuater (demande du créateur, 6 décembre : « Gutuater a besoin d'un prof », comme Taranis
  pour le Vergobret). Le programme forgé écrit, avec VTX_REGLAGE (les essais), ce que Gutuater fait des fils dans
  gutuater.mesures (le nemeton) : « mesure fils LIGNE A B » (moins de fils contre tous) et « doute fils LIGNE MIN MAX »
  (il renonçait). carnet.vtx : le Druide juge chaque boucle par la loi des preuves (une hypothèse, ou un savoir) et
  change un doute en conseil (le gène « patience LIGNE », vrai dans gutuater.arn) ; le noyau le lit
  (patience_druide) : il ne renonce plus et juge sur le meilleur passage. Avant, « 0 mesure lue » à chaque essai :
  les fils ne passaient pas par le carnet. L'essai : la section 3b rejoue Gergovie avec les conseils.
- Décidé : Bardos, le nom par défaut du bot personnalisable par lequel le Druide parle à l'utilisateur (son nom, son
  genre, sa personnalité au choix de l'utilisateur à chaque session), lié au modèle (le Druide garde le savoir).
- Le cube du Druide pour l'utilisateur (demande du créateur) : druide/utilisateur.vtx. cube_mere("~NOM") : un cube mère
  de l'espace de l'utilisateur (~/.vercintorix/cubes, ou VTX_UTILISATEUR/cubes ; Lugus : mere_dossier dans spu128.rs ;
  refusé sans dossier de travail, comme les fichiers). Le Druide y range les carnets de Gutuater et du Vergobret de
  chaque programme du nemeton : 4100 la machine, 4101 chaque savoir par programme, 4102 par gène tous programmes
  confondus (ce qu'il transmettra : une règle quand les savoirs penchent à trois contre un), 4103 réservé au parler et à
  Bardos. L'essai : section 5b. Pas encore : le code machine (« ~ » refusé), vtx128.py, et la transmission elle-même
  (un programme nouveau qui part de ce que sait le cube).
- Décidé (6 décembre) : le Druide corrigera toutes les 6 images les étages ombre et reflet que Gutuater calculera en
  simplifié (position, définition) ; l'écart toléré, le Druide l'apprend des données du fichier d'où vient l'image, avec
  une clé d'aide à la correction selon le système et l'éditeur du programme (un jeu testé par son éditeur sur une
  machine, adapté à celle du client). À faire après l'entier_64 et la voie B.
- 0.859s : l'entier_64 dans le code machine et la forge (vtxc128 seulement : les mots ne changent pas). Code machine
  (x2_…) : x_mot accepte T_L ; x2_bin le calcule comme Lugus (./ .% .>> : étendus par le signe de 64 bits, puis coupés ;
  + - * << / : coupés ; & | ^ % >> : tels quels) ; x2_cmp signé : btc 63 sur les deux mots, puis sans signe (le ^ 2^63
  de Lugus) ; ~ coupé ; x_expr_v coupe un entier rangé dans un entier_64 (variables, paramètres, retour, champs) ;
  entier_64() (un flottant : saturé aux 64 bits signés), abs/min/max signés, flottant_signe, entier_128_signe ; pas
  d'accumulateur pour une fonction qui rend un entier_64. Forge (rs_…) : rs_mot, rs_bin_l, ~, comparaisons signées
  (^ 1 << 63), rs_expr_v, champs, entier_64(), abs/min/max, flottant_signe (sur 64 bits). Vérifié : test_x64 (deux
  programmes de plus, 151 conformes), test_forge_vtx conforme, exemples/essai8/long64.vtx (essai section 7b).
  Pas encore : l'entier_32 (même chemin, à faire pareil), forge128.py (le repli Python) refuse toujours.
- 0.859t : la voie B (des erreurs qui remontent, pour le débogage) : `echouer(m);`, `essayer { … } sinon (e) { … }`,
  `trace_erreur()`. Traduite par les deux analyseurs (vtx128.py : b_… de l'Analyseur ; vtxc128 : b_… et les champs
  b_… du Ctx) en instructions ordinaires, seulement si le programme nomme echouer ou essayer (les autres : pas un mot de
  changé ; le prélude n'a aucun texte écrit pour cela, les textes de la trace viennent du programme). Les appels des
  fonctions du programme (« fonction NOM ( » hors accolades, relevés dans les jetons) et des variables déclarées sont
  sortis de leur instruction (__sortiN) et vérifiés (si @3[16777209] != 0 : retour, la ligne notée par __vb_ligne ;
  dans un essayer : arrêter ; principal : __vb_fin ; une fonction à état : l'état 3) ; une instruction qui a appelé
  (le compteur d'appels de primaire) est vérifiée après ; la condition d'un si ou d'un tantque, avant les branches.
  essayer : pour __essN dans 0..1 { … } puis si l'erreur { soit e = __vb_prendre(); … } (c.pile 4 ; une fonction
  sans nom : 5). La branche variable d'un selon prend l'erreur. Vérifié : mêmes mots (trois programmes d'essai), un test
  de plus dans TESTS_128 et ERREURS_128, le code machine pareil à Lugus ; la forge : pareil sans fonction sans nom.
- 0.859u : les fonctions sans nom imbriquées et la variable de boucle prise (les deux compilateurs). Une fonction sans
  nom de profondeur p a sa boîte (__boite, ses captures et ses masques à elle, effacables et boiter avec sa « __b »
  rangée aussi : boiter(…, garder=env) / boiter_env) ; son env s'appelle __b (p = 1) ou __bp. Les variables de deux
  niveaux au-dessus : capturées par le grand-niveau, l'env du niveau du dessus capturé par lui, lues par
  __boite_lire_e(env + k_env) + k (reboiter avec une base, reboiter_k) ; plus haut : refusé. Le niveau autour gardé
  dans pile_lambda (Python : tuples ; vtxc128 : structure Niveau). La variable de boucle : par valeur, __fermer_n
  (neuf mots + n) puis __fermer_v_T(c, 9 + j, v), lue par le prologue __f = @3[ENV_COURANT] ; son type : types_pour /
  tpn, tpt. Un test de plus dans TESTS_128 et ERREURS_128 ; mêmes mots ; le code machine pareil à Lugus.
- 0.859v : ce qui manquait. L'entier_32 dans le code machine (x2_bin : movsxd pour les signés, puis « 89 C0 31 D2 » ;
  btc 31 pour les comparaisons signées quand les deux côtés sont entier_32 ; abs/min/max sur 32 bits ; entier_32(),
  flottant_signe, entier_128_signe) et la forge (rs_bin_i, ^ 1 << 31, as u32) ; avec « dunon; » le code machine le
  refuse (x_expr). La forge sait N_FREF (un numéro : 523986010112 + rang) et N_APPELV (la cible, les arguments, un match
  sur les fonctions vref de ce nombre de paramètres) : les fonctions sans nom se forgent. soit f = fonction(): T { … }
  donne à f le type de fonction (lambda_sig / lambda_noeud). La variable de boucle de deux niveaux au-dessus :
  pour_dessous (la fonction du milieu la prend par valeur et la déclare ; son prologue « soit x = __f[9 + j] » ; sa
  boîte la range). vtx version : 0.859v.
- 0.859v : les ombres et les reflets corrigés une image sur six (belenos/gergovie_apprenti.vtx, essai section 3c ; voir
  vtx-agents.md). La forge lit maintenant l'entrée (noyau_forge128.rs : console_lire, lire_car_entree ; VTX_SANS_CLAVIER
  l'éteint ; les tests de la forge lancent avec stdin=DEVNULL) ; le nom d'un programme forgé est échappé (une apostrophe
  cassait le Rust). Les fonctions passées en valeur dans la forge ont la valeur de Lugus (ETQ_ de leur étiquette) : la
  même mémoire. Le Druide de l'utilisateur lit druide.ombres (4104).
- 0.859w : le code de sortie. quitter(code) = __service(44, code) : Lugus (spu128.rs code_sortie, lugus.rs sort avec
  lui après sortie::finir), spu128.py, le code machine (x_service accepte 44 : « mov [XB_IO+81856], eax ; jmp R_FIN » ;
  R_FIN prend edi/ecx du mot XB_IO+81856, 0 sinon), la forge (sys 44 : vider, finir, process::exit). __vb_fin (erreur
  non rattrapée) rend 1. Le pilote vtx rend le code du programme (__service(44, pilote_lancer(...))), 1 s'il n'a pas pu
  forger. L'apprenti de Gergovie trace « en bandes » (la carte de Windows refusait « en segments » : un lot échouait).
  vtx version : 0.859w.
- 0.859x : la fenêtre du code machine (Windows). forge/x64/fichiers.s : io_fenetre (la 15e entrée de IO, XIO_FENETRE ;
  rax l'opération : 1 ouvrir (rcx = l | h << 32), 2 un point (rcx = i << 32 | 0xRRGGBB, sans GARDER_TOUT), 12 présenter
  (pomper les messages, attendre la cadence du bloc + 56 avec Sleep et timeBeginPeriod(1), StretchDIBits), 16, 17, 20,
  21, 23 comme hote.rs) ; l'état (4096 octets, W_* en tête du fichier) pointé par le bloc + 81864, + 81872 = 1 si
  impossible ; io_wproc (WM_CLOSE : W_FERME, la fenêtre reste ; WM_PAINT : DefWindowProc puis l'image ; clavier :
  W_BAS et une file de 64 ; souris : en points de l'image, SetCapture tant qu'un bouton est tenu). x_service : 45, 46
  et les anciens 12…23 appellent io_fenetre (« 51 48 89 C1 B8 op ; call ; 59 ») ; runtime_x64.vtx : presenter() (les
  tokens « presenter » font porter le runtime). Linux : io_fenetre_l rend 0 (X11 à venir). Non essayé sur Windows ici
  (pas de Windows ni de Wine dans l'atelier de Claude) : l'essai 0.859x section 9 le dit. vtx version : 0.859x.
- 0.859y : l'essai 0.859x a montré que la fenêtre du code machine ne s'est pas ouverte (3000 images, aucune touche) :
  cause inconnue (pas de Windows ici). Pour le savoir : l'état (le bloc + 81872 : 100 ouverte, sinon l'étape 1 à 6 et
  256 × GetLastError ; + 81880 l'étape en cours), lu par __service(47) (io_fenetre opération 3) et écrit par
  exemples/essai8/fenetre.vtx ; SetForegroundWindow après CreateWindowExW (le clavier allait peut-être à la console).
  Les fonctions de la fenêtre : user32 0 à 12 (SetForegroundWindow 12), gdi32 13, kernel32 14 à 16 (GetLastError 16),
  winmm 17 ; les champs W_* décalés de 128 (W_HWND 256). presenter du runtime : un point de 128 bits (point de
  matière) converti comme point128 de Lugus. Le code machine sait le type point (T_P dans x_mot, N_PNOMBRE comme
  N_WNOMBRE, refusé avec « dunon; ») et le service 24 (pas de machine fille : -1). Ogmios en vtx : lire_nom prend
  argument(0), lancer_f5 (renommé : lancer est la fonction du prélude) lance vtx (argument(1)) avec la sortie dans
  ogmios_sortie.txt quand la machine fille manque. vtx version : 0.859y.
- 0.859z : l'essai 0.859y a dit « étape 5, erreur 998 » : RegisterClassW refusait le nom de la classe, écrit en
  UTF-16 dans le code à une adresse impaire (le .balign 2 de fichiers.s ne tient pas une fois les octets recopiés
  n'importe où dans le programme ; Windows veut les chaînes UTF-16 alignées sur 2 : ERROR_NOACCESS). Le nom de la classe
  et le titre sont recopiés dans l'état (W_CLASSE 3072, W_TITRE 3136, alignés). titre_fenetre(t) (le prélude, le service
  48 : io_fenetre opération 4, TPATH vers W_TITRE, SetWindowTextW, user32 index 18 ; Lugus, spu128.py et la forge
  rendent 0) ; le bloc + 81888 : l'opération en cours. mul_haut et mul_haut_signe dans le code machine (quatre produits
  de 64 bits ; pas avec « dunon; »). Ogmios 0.1 (son premier numéro : la barre, le titre de la fenêtre). La mesure de
  Gergovie étage par étage (belenos/gergovie_mesure.vtx) : ici (peu de cœurs) les matériaux, le rayon, font 73 % de
  l'image, le reflet 12 %, l'ombre 5 %, la lumière 5 %, le cache 2 %. vtx version : 0.859z.
- 0.860 : la fenêtre du code machine marche (l'essai 0.859z : état 100, 41 touches). Ogmios 0.2 (ogmios/ogmios.vtx,
  image 1280 × 720, la disposition de fenetre.rs : disposer) : la barre des boutons (BOUT, cliquables), le texte (Y_PAN,
  NV = 46 lignes, NCOL = 52), la paillasse (lire_reaction : la réaction du curseur dans PR et PAIL, 32 mots par atome ;
  les vagues ; dessiner_paillasse ; hors d'une réaction, dans une fonction : dessiner_carte, appelle(f, g) par le texte),
  le cube (charger_adn : code.mots et code.carte, près du fichier édité ou dans le dossier courant ; à plat, mots en
  carrés de 4 ou 2 points pour un petit programme ; en perspective : le mot #RRGGBB au point (BB, GG, RR)), les
  onglets, les explications, la barre d'état ; le dessin partiel (le texte seul) tant que le curseur reste dans le même
  bloc (bloc_de) et que le texte ne change pas (E_GEN). F5 en code machine : vtx PROG ENTRÉES, puis vtx mots PROG. Le
  pilote vtx sait « vtx mots PROG.vtx » (les mots de Lugus sans Rust). tests/test_ogmios.py : le clic du texte 30 points
  plus bas. vtx version : 0.860.
- 0.861 (nuit du 7 au 8 décembre, les points 1 à 6 de « ce qui reste pour l'autonomie ») :
  1. Les boucles « en bandes » sur plusieurs fils dans le code machine écrit par vtx (sans Rust) : N_ACCORD d'une boucle
     promise « en bandes » (c.lignes_bandes ; x_accord_fils : pas de retour à la profondeur 0, pas d'appel en valeur
     ni d'accord dedans, les fonctions appelées vues) : chaque morceau part dans un fil (io_fil : la trame et les
     registres recopiés, xmm6-15 compris ; Linux clone 0x50F00, Windows CreateThread par GetProcAddress ; piles de
     8 Mo dont le haut est aligné sur 4 Mo, le contexte à [haut - 16]) ; io_fil_fin, io_attendre. Une fonction sans
     cadre (rbp nul) : P = -1, rien n'est recopié. R_PAGE en mode fils : la dernière page vue est celle du fil ([haut -
     32] la clé, [haut - 24] la page), une page se crée sous le verrou (XB_VERROU). gergovie_mesure en code machine :
     877 ms par image sur un fil, 581 ms sur les 2 cœurs d'ici, la même empreinte (1189742050004202671) ; la forge (Rust)
     fait 381 ms ici. Le test des cylindres (la forge Rust) peut échouer quand la machine est très chargée : la
     promesse « lit » n'est pas prise en faute si un fil finit avant que l'autre parte (non lié à ces changements ;
     relancé seul : conforme).
  2. GPU sans Rust : PAS FAIT. Il faudrait appeler Vulkan depuis le code machine (sous Windows : LoadLibraryA
     vulkan-1.dll et les fonctions par GetProcAddress, comme la fenêtre ; sous Linux : l'ELF est statique, il faudrait
     un chargeur dynamique). Le SPIR-V, vtx l'écrit déjà (Taranis).
  3. Lugus écrit en vtx (lugus/lugus.vtx) : la machine de Lugus, une demi-instruction à la fois, d'après spu128.py :
     tous les codes d'opération (entiers 128/64/32, quaternaire, mémoire, pile, sauts, tableaux vérifiés, brins,
     flottants des trois largeurs par la valeur exacte : lg_arrondi_q, lg_vers_entier, l'échange IEEE lg_vers_ieee /
     lg_de_ieee, FCONV ; voies, matière, GDOT, GEMV), la console, les sorties, les services du tas, des bornes, du
     temps, du bruit, jeter un cube (13, des tombes dans la table). Pas encore : fichiers, dossiers, cubes sur disque,
     réseau, commandes, service 27, argument(). Mémoire : table hachée de 2^24 cases (étage 2, cubes 3000-3001), les
     cases prises notées (cube 3016…) pour la remettre à neuf vite. lugus/corpus.vtx : le corpus de conformité
     (spu128/corpus128.txt) : 600/600, en code machine (0,1 s) comme sur Lugus Rust (3,4 s). lugus/essai.vtx : jouer un
     code.mots. tests/test_lugus_vtx.py (dans verifier.py). Ogmios 0.3 s'en sert : le pas à pas.
     Le pilote sait « vtx pas PROG.vtx » : code.pas = « mots;adresse,ligne,… » (c.lignes_dbg = 1, les adresses en
     demi-instructions par lugus_place). Ogmios 0.3 (ogmios/ogmios.vtx, importe ../lugus/lugus.vtx ;
     ogmios_embarque.py le recopie dans l'Ogmios de la graine) : F7 (la première fois : enregistrer, vtx pas, charger,
     jusqu'à la première ligne ; puis une autre ligne, ou la même reprise), F8 (pas plus profond : r14 >= celui du
     départ), F9 (jusqu'au bout), F6 (arrêter) ; au plus 20 millions de pas par appui ; la ligne surlignée (et « > »),
     l'onglet Pas à pas : les boutons, l'état, les registres, la console, les sorties ; les entrées : les nombres de la
     case Entrées. Le pas à pas demande le vtx en code machine (le pilote) : sur Lugus (la toile), « vtx pas » n'existe
     pas (le vtx Rust ne le sait pas). Pas encore : les variables (code.sym), le cube vivant.
     Trouvé en chemin : un commentaire sur la ligne d'un importer (« importer "x.vtx";  // … ») est refusé par les deux
     compilateurs (« déclaration attendue ») ; contourné, pas corrigé.
  4. Refus natifs levés : __rompre (jmp R_FIN) ; comme_flottant_petuar en mode large ; les jetons « point »/« matiere »
     forcent le mode large ; forger_pilote dit ses refus. Reste (test_x64) : gemv, la sorte 17, mul_haut et
     comme_flottant_petuar dans un cas de « dunon; ».
  5. X11 brut sous Linux (io_fenetre sans bibliothèque : la prise /tmp/.X11-unix/X<n>, le cookie MIT, PutImage par
     bandes, les événements sans attente, la table des keysyms) : essayé sous Xvfb (fenetre.vtx état 100, touches ;
     Ogmios natif rend, F5, F7). Les cubes sur disque en code machine (rechargés à la demande) : pas faits.
  6. La graine : « vtx installer [DOSSIER] [--essai] » : le dossier (%LOCALAPPDATA%\Vercintorix ou
     ~/.local/share/vercintorix), vtx s'y recopie (pilote_arg(4294967295) : son propre chemin), écrit ogmios.vtx
     (texte_ogmios) et le forge en ogmios_vtx, travail/essai.vtx ; sans --essai : les raccourcis « Ogmios vtx » (Bureau,
     menu Démarrer), l'association .vtx (HKCU, Vercintorix.Programme) ; Linux : ~/.local/bin/vtx. Essayé sous Linux ;
     sous Windows : la section 13 de l'essai (--essai seulement).
  vtx version : 0.861.
- 0.862 (8 décembre) :
  1. Le code machine et les fils. Cause de la lenteur sur 24 fils (0.861 : 301 ms contre 86,7 pour la forge) : « en
     bandes » était figé en 12 parts égales (nseg = 12), donc douze fils au plus, et l'image attendait la part la plus
     lourde. x_accord_partage / x_partager (vtxc128) : un seul exemplaire du corps, io_equipe (un fil par cœur :
     sched_getaffinity ; Windows : le PEB + 0xB8, moins un), io_part (lock xadd sur la zone des fils + 768) : 256 lots au
     plus, chacun prend le suivant. io_attendre : sched_yield sous Linux. Un « cumulant » garde l'ancienne façon.
     Dans fichiers.s, un symbole .globl ne s'appelle pas directement (relocation non résolue) : io_fil_ici.
  2. R_LIRE et R_ECRIT : le chemin court (la première case de la table des pages) ; en dunon, la lecture d'un étage
     écrit est posée sur place (x_froid sorte 4) ; x_legere (rdx au lieu de la pile) ; fois 2^k : un décalage.
     gergovie_mesure, sur les 2 cœurs d'ici : 833 ms -> environ 600 ms (forge 467), la même empreinte
     1189742050004202671. À mesurer sur les 24 fils du créateur.
  3. Les fonctions ADN (docs/vtx-langage.md) : fonctions_adn, la même réécriture de jetons dans les deux compilateurs ;
     __adn_chercher, __adn_fixer dans le prélude. tests/test_fonctions_adn.py.
  4. Le ménage (demande du créateur) : la forge efface le Rust qu'elle laissait dans %TEMP% et le .pdb ; le pilote vtx
     n'écrit plus code.xd et code.xm ; l'essai n'a plus de fichier temporaire et ne garde que le C++, vtx au processeur
     et Taranis ; le paquet (outils/paquet.py) s'ouvre dans un dossier « vtx » ; verifier.py est court par défaut
     (--tout, --deux pour le reste) avec un seul dossier temporaire. La définition réduite des ombres
     (gergovie_apprenti) ne paie pas : sortie de l'essai et du paquet.
  5. Le gène « fils » de Gutuater s'affiche « moins de fils » (le message du Druide n'était pas faux, il se lisait mal).
  Reste pour les fils : une équipe gardée vivante entre les boucles (aujourd'hui, les fils sont recréés à chaque boucle).
  vtx version : 0.862.
- 0.863 (8 décembre) : Ogmios 0.4, réécrit (le créateur : « pas qualitatif pour un exe » ; « la paillasse doit être
  capable » ; le Druide vient après). Ce qui n'allait pas dans 0.3 : la police 5 × 7, la console noire derrière la fenêtre
  (PE console), StretchDIBits sans SetStretchBltMode (une fenêtre réduite effaçait les lettres claires), le tas qui se
  remplissait à chaque touche (en code machine rien n'est libéré : arrêt « mémoire pleine » au bout d'un moment), F5 qui
  figeait, la paillasse en lecture seule. Fait : police.vtx (DejaVu Sans Mono, 231 caractères, 2 mots chacun), marquer_tas
  et rendre_tas (le prélude), c.x_fenetre (sous-système 2 si le programme nomme titre_fenetre), CREATE_NO_WINDOW dans
  io_lancer (PEB + 0x128), SetStretchBltMode (fonction 19 de l'état de la fenêtre). La paillasse lit réactions et fonctions
  (lire_bloc, une case par ligne), rien n'est copié (un nom : sa place dans le texte). Essayé sous Linux (Xvfb) et sur la
  toile (tests/test_ogmios.py rejoue les gestes) ; Windows : à essayer. Reste : les variables par leur nom dans le pas à
  pas, les valeurs sur les liaisons (Ctrl+P d'ogmios.exe), la palette entière (26 cases dans ogmios.exe, 18 ici), les
  pages, le Druide. vtx version : 0.863.
- 0.864 (8 décembre) : le ramasse-miettes et les cubes sur disque dans le code machine écrit par vtx.
  1. ramasser : le corps du prélude, compilé, derrière une enveloppe (x_fonction) qui pousse les 14 registres et note
     XB_PILEB ; pile() y rend 2147483647 - (mots de 8 octets de la pile), @0[a] y lit [XB_PILEH + 8 (a - 2147483647)].
     Rend 0 si des fils travaillent. XB_DANS vaut 1 pendant le ramassage (pas de relecture du disque).
  2. R_PAGE, page absente : x_vues (1024 clés de cubes, XB_VUES), une fois par cube, puis __x_page_disque
     (runtime_x64.vtx : __x_charger_cube, __x_reparer, __x_juger, le portage de miroir::lire_double). Brouillons à
     l'étage 3, fréquences 16777100 à 16777102. Posé seulement si le programme nomme ranger_cube, cube_mere ou
     etat_disque (c.x_disque). Service 49 : oublier XB_VUES (un autre cube mère). L'environnement : io_argument,
     i = 0x40000000 + n (fichiers.s ; Linux envp, Windows PEB : le second n'est pas essayé).
     Piège : x_vues ne doit pas toucher r8 (la case libre de R_PAGE).
  3. marquer_tas porte le compte des ramassages : rendre_tas ne fait rien si l'un d'eux est passé entre les deux (le tas
     pouvait être coupé au milieu d'un bloc refondu).
  4. spu128.rs, ranger_cube : perte de données corrigée (les pages jamais lues du fichier disparaissaient).
  5. ogmios.vtx : proteger_zone sur l'état, MOTS et CNOM. tests/test_cubes_natif.py (20 épreuves, dans verifier.py).
  Reste : le service 29 (un cube par son chemin) en code machine. vtx version : 0.864.
- 0.865 (8 décembre) : l'antivirus du créateur a effacé ogmios_vtx.exe (« trojan32 ») ; puis vtx se construit seul.
  1. Les exécutables avaient les traits d'un fichier douteux : une seule section lue, écrite et exécutée, LoadLibrary et
     GetProcAddress en marche, ni icône ni version. Maintenant : .text (RX), .data (RW), .rsrc ; x_imports par bibliothèque
     (places fixes de l'IAT : KERNEL32 0-23, USER32 25-38, GDI32 40-41, WINMM 43, WS2_32 45-52 ; les bibliothèques de
     fenêtre ou de réseau seulement si le programme s'en sert : c.x_imp_fen, c.x_imp_net) ; x_ressources (icône dessinée
     par vtx, version, manifeste). ELF : RX, RW, pile non exécutable. L'antivirus n'est pas essayable ici ; s'il insiste,
     la voie est la signature du programme ou le signalement d'un faux positif, jamais de le contourner.
  2. vtx construire (pilote, forge/construire.vtx, forge/assembleur.vtx). Les outils Python (recopier.py, runtime_x64.py,
     ogmios_embarque.py, prelude128.py) restent comme témoins : le résultat est le même au caractère près. Le prélude a
     quitté vtx128.py pour vtxc/prelude.vtx. tests/test_construire.py. La graine de Lugus (vtxc128.mots) reste à Rust.
     L'assembleur ne connaît que ce que nos .s emploient ; une instruction neuve y est refusée en la nommant.
  3. Corrigé : 0.864 ne forgeait plus Gergovie en code machine (un nombre de 128 bits dans le runtime, en dunon), et
     l'essai jouait l'ancien .exe sans le dire (il efface maintenant l'ancien) ; lancer(...) après un affichage écrasait
     des variables gardées dans des registres.
  4. L'essai : la mesure au processeur, Gutuater et le Druide fusionnés en une section.
  Mots qui ne peuvent pas nommer une variable ou une fonction (trouvés en chemin) : « ou », « donnees ».
- 0.866 (8 décembre) : Gobatix commence. Le créateur : un modeleur comme 3DCoat (2D et 3D), pour les programmes et les jeux ;
  le quaternaire reste entier, même plus lent (vtx est pensé pour des processeurs optiques) : pas de flottant binaire ; les
  cubes se repèrent en hex et on en ajoute par les fréquences ; une version 1.0 sera figée.
  1. gobatix/gobatix.vtx (dunon, entiers seulement) : la vue par rayons (rayon, champ : la matière mêlée entre huit points,
     64 pour 1) ; OCC : 32³ cases, la distance à la plus proche occupée (le rayon saute le vide) ; FT et FT + 1 : où chaque
     rayon touche, maintenant et au début du geste (un trait ne grimpe pas sur ce qu'il pose) ; --essai DOSSIER joue des
     gestes sans fenêtre (tests/test_gobatix.py, maillage fermé vérifié). Enregistre en .gob (suites de mots égaux).
  2. sucellos/ : la boîte à outils ; lettres.vtx tracées d'après DejaVu Sans, deux quits par point.
  3. x_routine_lieu, x_noter_lieu : la ligne d'un arrêt, par les adresses de retour de la pile.
  4. R_CHEMIN rangeait la longueur d'un chemin dans la place de l'horloge (bloc + 48) : c'est ce qui faisait dire « 34508 s »
     à vtx construire. Ogmios : « Ouvrir » montre le dossier et y entre.
  Reste pour Gobatix : plusieurs cubes par les fréquences, la peinture 2D, une couleur lissée entre les points, le choix du
  nom à l'enregistrement. vtx version : 0.866.
- 0.867 (8 décembre) : le créateur veut le cube à fréquences (affiner les repères hex), un Druide dans Gobatix « utile pour
  l'IA lors de la création d'objet », les erreurs qui parlent, l'autonomie.
  1. vtxc128 : montrer_ligne, suggerer (Levenshtein), c.src_prog ; x_msg_borne (l'indice XB_BORNE et la taille, r13 >> 24).
  2. gobatix/matiere.vtx : TB (la valeur de Belnap de chaque bloc, (bx << 14) + (by << 7) + bz), PO (les cases du bord, 512 points),
     DS (la distance en blocs, baissée par proche(), jamais remontée : prudent). former() pose une forme par sa distance
     signée : un bloc entier dedans change d'un coup. affiner() double la finesse. .gob version 2 (la 1 se relit).
  3. gobatix/druide.vtx : recettes, jugement (d'un seul tenant, tient debout, symétrique, tient dans le cube). Une IA écrit la
     recette, joue --potion, lit le jugement et regarde l'image, corrige. Ce n'est pas un réseau de neurones : il connaît
     ses recettes (gobatix/recettes), des matières, et répond « inconnu » sinon.
  4. Le repère de la vue est retourné (x à droite quand on regarde la face z).
  5. L'essai part du vtx de l'essai précédent (vtx_neuf.exe) : Rust ne sert plus qu'à la carte, à Gutuater et au Druide
     du compilateur. Vérifié ici : le vtx 0.866 a fait le vtx 0.867 en trois générations. vtx version : 0.867.
- 0.868 (8 décembre) : le créateur veut plus de pinceaux, des matériaux, la tessellation, la profondeur, une vue des polygones
  (« j'ai une idée, avec l'anti-cube » : il ne l'a pas encore dite).
  1. gobatix/materiaux.vtx (dessin() : bois, pierre, marbre, brique, écailles…), polygones.vtx (mailler : un sommet par case que la
     peau traverse ; rendre_polygones : 46 bandes, un tampon de profondeur), pinceaux.vtx (peau, tirer).
  2. La vue « Anti-cube » : rayon_anti cherche la matière annulée (dens >= 128 et antimatière >= 128) devant la peau.
  3. toutes_distances() : les distances refaites d'un coup (affiner : 11 s -> 4,6 s sur 2 cœurs).
  4. DÉFAUT GRAVE corrigé dans x_fonction : une fonction qui déballe des flottants (c.x_reserve) prend r10 et r11 sans les
     garder, alors qu'un appelant sans flottant y met des variables. Trouvé parce que Gobatix perdait le nom de son fichier.
  Annuler rend la matière, mais la vue peut différer d'un point (les distances ne remontent pas : le rayon fait d'autres pas).

## 0.869 : Gobatix 0.4
- `gobatix/matiere.vtx` : un coup de pinceau liste ses blocs (LB), tous les cœurs calculent leurs points (NEUF, `point_neuf`),
  puis ils sont posés ; `changer_finesse` monte et descend (TB2 garde l'autre finesse, rendue telle quelle si rien n'a changé) ;
  `effacer_tout` (s'annule) ; `tasser` reprend les cases perdues.
- `gobatix/gobatix.vtx` : seul le morceau changé de la vue est refait (`rendre_sali`), la vue grossière devient fine par
  tranches de 14 ms (`rendre_fin`), seul ce morceau passe dans la fenêtre (`a_poser`, `poser_vue`) ; le rayon saute les blocs vides.
- `gobatix/polygones.vtx` : l'auto-retopologie (adaptée : cases fondues huit par huit selon la pente ; régulière : sommets
  détendus), au nombre de polygones voulu ; « Creux sans polygones » : la coque ignore l'antimatière, `pg_trou` rend au cube
  les points qui y tombent.
- `forge/x64/fichiers.s` : « efface: » à l'ouverture en lecture (Windows : FILE_FLAG_DELETE_ON_CLOSE).
- À savoir : sous Windows chaque boucle « en bandes » crée encore ses fils (CreateThread) ; une équipe vivante reste à faire.

## 0.870 : le miroir (Gobatix 0.5)
- La vue « Miroir » (E_MODEV 5) : `E_MIR` (E + 134) vaut 1 pendant que `rendre_zone` dessine ; `vu()` rend alors
  l'antimatière seule, `champ()` prend les blocs tout creusés (q == 1) pour pleins, le rayon saute les blocs vides ou
  pleins sans creux. Rien n'est recopié : passer de l'autre côté ne change que la lecture. Le pinceau vise ce que montre
  la vue (FT + 1), et travaille comme d'habitude : creuser y fait grandir le monde de l'autre côté.
- Coût mesuré : une lecture de plus par point, environ 5 % sur une vue.

## 0.871 : Gobatix 0.6 (les pièces de l'anti-cube, les formes du pinceau)
- « Miroir » retiré : le bouton « Anti-cube » ouvre un menu (E_MENU) : Fantôme rouge (vue 4), Moulage (vue 5 :
  `vu()` = min(antimatière, matière), le bord suit les deux, la valeur « variable »), et « Entrer : pièce N ».
- Les pièces (`trouver_pieces`) : les blocs creusés d'un seul tenant (PI_B, fréquence 125), les plus grandes d'abord,
  plus de 64 points ; `oeil_piece` : le point creusé et vide le plus près du milieu. `entrer_piece` garde l'œil d'avant
  (E + 140 à 145) et le pose dedans (E_DEDANS : `preparer_oeil` sans recul) ; `marcher` (Z Q S D, flèches, R F,
  molette) refuse un mur ; Échap sort. Dedans, le rayon ne saute plus les points vides, et la pente se prend plus large.
- Six formes de pinceau (E_FORME, `forme_pinceau`) : boule, cube, cylindre, disque, anneau, pointe (le fût de FO).
- L'essai de Windows : plus de Gergovie au processeur ; section 3 : Taranis, `gergovie_vergobret` (le Vergobret choisit
  d'après ce qu'il a appris) puis le cube du Druide qui juge ses gènes.
- Le moteur de jeu s'appellera **Orilac** ; « lugus-vtx » est le nom du langage (128 bits).

## 0.872 : Gobatix 0.7 (les salles, le pinceau qui épouse la peau), le Druide professeur du Vergobret
- Les pièces de l'anti-cube et l'œil « dedans » retirés (ce sera Orilac) ; un seul bouton « Anti-cube » passe de la
  vue de ce qui est creusé (en rouge) au Moulage, et retour.
- Le pinceau épouse la peau et tourne avec le trait (`repere_peau` : FO + 13 à 22, x le sens du trait, y la normale) ;
  `distance()` lit ce repère ; `demi_boite` prend alors la plus grande mesure. Le sens du trait : E_SENS (146 à 148).
- Les salles, comme dans 3DCoat (en haut à droite) : Sculpture, Peinture. Peinture : « Sur le modèle » (pinceau,
  pipette qui prend couleur, brillance, métal et matériau) ou « Toile 2D » (`gobatix/toile.vtx` : 512 × 512, pinceau,
  gomme, pipette, remplir, trait ; formes doux, carré, dur, plume, cercle, bombe ; huit annulations ; .toile et .png).
  La toile sert à dessiner pour Ogmios et les autres programmes.
- `gutuater/carnet.vtx` : le Druide, professeur du Vergobret (`avis_carte`) : dix preuves pour un savoir de la carte
  (ses mesures sont courtes et bougent), des conseils propres à fondre, lot et choix ; l'échauffement de la carte.
  L'essai lit les mesures du Vergobret (`vergobret.vtx`) après `gergovie_vergobret`.

## 0.873 : Gobatix 0.8, la peinture colle à la pièce
- Peindre (outil 4, dans les deux salles) ne passe plus par une forme en 3D : `peindre_ecran` prend chaque point de
  l'écran sous le pinceau (forme 2D de `part_forme`), le point de la peau qu'il voit (FT + 1 au début du geste), et ne
  change que les points de matière autour (`colorer_point`, une fois par coup : MK, fréquences 148 à 155). Rien ne
  traverse une paroi mince.
- La peau : PU (fréquences 140 à 147, en face de PO) : les coordonnées de texture de chaque point peint d'un matériau,
  u le long du trait (le chemin parcouru, E_ARC) et v en travers, dans le repère du trait (`repere_peau`). Le dessin du
  matériau les suit (`peau_proche` dans `peindre_matiere`) : les rangées de briques et le fil du bois suivent le trait
  et collent à la pièce. La peau suit `tasser` et `changer_finesse` (à l'échelle), s'enregistre après la matière dans
  le .gob (un ancien Gobatix s'arrête avant). Le premier coup d'un trait attend le second (le sens du trait).

## 0.874 : le relatif, l'entier signé naturel (étape 1 du chemin vers la 1.0)
- Le type `relatif` (ou `entier_relatif`, T_R) : une variable, un paramètre ou une fonction ; un `soit` posé d'un
  calcul où entre un relatif, ou d'une fonction relative ; la variable d'une boucle `pour` à borne relative.
- La passe `typer_relatifs` (avant `resoudre_valeurs`) change `< <= > >= / % >>` en `.< .<= .> .>= ./ .% .>>` quand un
  côté est relatif, `min`/`max` en `__min_relatif`/`__max_relatif` (prélude, amenés par le mot « relatif »), et une
  boucle `pour i dans a..b` en `soit début = a; pour k dans 0..__max_relatif(b - début, 0) { soit i = début + k; … }`
  (le code machine compte ses boucles sur 64 bits : un biais du bit de signe n'y marchait pas). Puis le type redevient
  l'entier : les trois générations n'en voient rien.
- Le moins seul ne rend pas relatif : `soit n = -1;` garde `n < 5` faux, comme avant (des programmes s'en servent).
- Refusé avec un message : un champ de structure relatif. Pas encore : les tableaux de relatifs.
- Test : `forge/test_x64.py`, « relatif : l'entier signé naturel (0.874) », avec et sans dunon.

## 0.875 : les fils vivants (étape 2 du chemin vers la 1.0)
- `forge/x64/fichiers.s` : un fil lancé par `io_fil` (les boucles `en bandes`, l'équipe d'`io_equipe`) ne meurt plus.
  Son contexte (+ 400 : né ; + 408 : son signal ; + 416 : son événement sous Windows) ; né à la première boucle, il
  joue son morceau puis `io_fil_fin` le ramène au veilleur (`io_fil_attente`), qui dort jusqu'au signal suivant :
  `WaitForSingleObject` sur un événement à remise seule (`CreateEventW`, `SetEvent`), `futex` sous Linux. Le contexte
  est écrit avant le signal (`xchg`, une barrière). Sous Linux, le veilleur a sa pile en haut de celle du fil
  (au-dessus du cadre recopié).
- La table d'import de Windows : KERNEL32 une seconde fois (places 54 à 56 : `CreateEventW`, `SetEvent`), pour que les
  places d'avant ne bougent pas (`X_NIAT` 57, `X_NBIB` 6).
- Mesuré sous Linux (2 cœurs) : 2 000 boucles en bandes, 2 `clone` au lieu de 4 000, environ 20 % plus vite sur une
  boucle courte. Windows : vérifié seulement chez le créateur (`exemples/fils_vivants.vtx`, section 6 de l'essai).
- La forge par Rust avait déjà son équipe (`equipe_jouer`) ; restent par `thread::scope` la fusion des cylindres et la
  copie du miroir (rares).

## 0.876 : tracer; (étape 3 du chemin vers la 1.0)
- `tracer;` (au début du programme) : `c.b_mode = 1` et `c.b_tracer = 1` (vus par le premier parcours des jetons de
  `programme`). Rien ne change sans lui.
- Un indice de tableau dynamique passe par `__borne_b(i, h, « t[ », « ] est hors du tableau (sa longueur : », « ) »)`
  au lieu de `__borne` : hors du tableau, `__vb_echouer` (message construit dans le prélude, trace vide) et l'indice 0
  rendu ; `b_sortir` le sort de l'expression comme un appel du programme (une variable, vérifiée aussitôt) : l'accès ne
  se fait pas. Dans une condition de `tantque` ou la droite de `&&` : vérifié juste après, comme les autres appels.
- Un champ lu ou écrit par une variable (pas les voies d'un point) : `b_garder_nul` pose avant l'instruction
  `si x == nul { __vb_echouer(« x » est nul…); action }`. `b_sortir_un` sort aussi les écritures (`N_ECRIRE`,
  `N_ECRIRE_CHAMP`) sous `tracer;`.
- `__vb_ligne` : une trace vide prend la ligne sans retour devant (l'erreur de la machine part sans trace).
- Tests : `forge/test_x64.py` (deux cas « tracer »), `exemples/premiers/erreurs_machine.vtx` (section 7 de l'essai).

## 0.877 : les derniers refus du code machine (étape 4 du chemin vers la 1.0)
- `x_voie` : `x.r .v .b .a` d'un mot (16 bits), `p.r .v .b` d'un point (32 bits) et ses codons (`etat`, `reflet`…),
  abaissés en décalage et masque (le point compté sur 128 bits même avec « dunon; » : `x_pleine`). `x_quit` : `x.q(i)`.
  `x_par_quits` : `<<q` et `>>q` deviennent `<<`, `>>` de 2 n (aussi dans la forge par Rust).
- `x_par_runtime` : `min4`, `max4`, `addm4`, `gemv`, le point de matière (`__x_point`, `__x_point32`, `__x_matiere`,
  `__x_melanger`, `__x_antipoint`, `__x_codon_poser`), `vers_ieee64`, `de_ieee64` sont des fonctions du runtime écrit en
  vtx (`vtxc/runtime_x64.vtx`), appelées comme des fonctions du programme ; le runtime et ses graines les amènent
  (`runtime_x64_utile`, `prelude_utile`). `gemv` : voies de 16 bits des 64 bits bas, la somme sur 64 bits (comme Lugus).
- `mul_haut`, `mul_haut_signe` en 64 bits (`mul`/`imul rcx`). L'entier_32 écrit (`N_INOMBRE`) en 128 bits ; avec
  « dunon; », un programme qui nomme `entier_32` passe en 128 bits (`x_jetons_128`), et ni l'opération (`x2_bin`) ni
  la comparaison (`x2_cmp`) de deux entier_32 ne sont ramenées à 64 bits.
- La forge par Rust : `N_INOMBRE`, `__signe32`, `x.q(i)`, les canaux d'un mot, l'entier_32 avant « dunon; »
  (`rs_bin_i`, `!`), `afficher(entier_32)` par `__afficher_i`, une fonction demandée (garde 2) appelée.
- Refus restants : le point avec « dunon; », l'écriture dans l'étage 0 (voulu). Tests : `forge/test_x64.py` (deux cas),
  `forge/test_forge_vtx.py` (l'entier_32, avec et sans dunon), `exemples/premiers/quits_machine.vtx` (section 8).

## 0.878 : la graine sans Rust (étape 5 du chemin vers la 1.0)
- `vtx graine [vtxc128.vtx] [-o vtxc128.mots]` (le pilote) : `compiler_tout(c, 0)` avec `optim = 1`, `partition = 0`
  (comme `COMPILATEUR128` de `lugus renouveler`), les mots écrits comme `ecrire_mots` (virgules, puis `;` et une ligne).
  Mesuré : 2 s, le même fichier octet pour octet (5 811 984 octets).
- `tests/test_construire.py` le vérifie ; l'essai (section 1) refait la graine avec le vtx né de vtx et, identique, la
  copie dans `vtx-rs/vtxc128.mots` avant de construire la machine de Rust.
- `refaire.sh` garde `lugus renouveler` (le point fixe sur Lugus reste un témoin).

## 0.879 : le cerveau natif du Druide (les quatre techniques, avant l'étape 6)
- `druide/reseau.vtx` : `Reseau { mots, sorties, comptes, poids, seuil }` ; `reseau_neuf(n, m)`,
  `reseau_apprendre(r, e, j, attendu)` (une entrée sue dans le sens de la réponse : +1 pour, sinon +1 contre ; le pour
  dans les bits 32 à 63 du compte), `reseau_figer(r)` (les quits par `belnap_des_preuves`, seuil 10, domination 2),
  `reseau_preuves` (deux `nb_bits` par rangée, les poids variables retirés par `sans_variables`, les rangées nulles
  sautées), `reseau_avis` (la même règle, seuil 1), `reseau_trous`, `reseau_etats`, `avis_fusion`, `avis_consensus`.
- `druide/reseau_essai.vtx` (section 9 de l'essai, et un cas de `forge/test_x64.py`) : 348 justes, 0 faux, 52 sans
  décision sur 400 ; Lugus et le code machine identiques.
- Suite décidée (le créateur, 13 h 07) : pas de MCP pour l'instant ; une connexion indépendante entre Claude et le
  Druide, avec un garde-fou : aucun échange sans l'accord du créateur (donné, borné dans le temps, retirable, chaque
  échange au journal ; rien n'entre chez le Druide sans mesure). MCP pourra s'y brancher plus tard, derrière le même
  garde-fou. Puis l'étape 6.

## 0.880 : le parloir du Druide
- `druide/parloir.vtx` (trois lignes : le nemeton, la boîte, les minutes d'accord ou `--essai`) : il répond aux
  `q-NNNN.txt` par des `r-NNNN.txt` (demandes : bonjour, savoirs, ombres, reseau, propose) ; chaque message finit par
  `somme N` (FNV-1a 32 bits de ce qui précède, une ligne et son retour) ; une somme fausse : « etat variable ».
  `propose` : une ligne « inconnu … » dans `nemeton/parloir.hypotheses`. Journal : `nemeton/parloir.journal`.
- `parloir.bat` (à la racine, ASCII) : demande la durée d'accord au clavier (0 : fermé), la boîte
  `Claude outputs\parloir`. `outils/parloir.py` : le côté de Claude (écrire une question signée, vérifier une réponse).
- `dormir(ms)` : le service 50 (le code machine : `io_dormir`, Sleep ou nanosleep, 60 s au plus ; Lugus en Rust :
  `thread::sleep`). Section 10 de l'essai : quatre questions, la dernière abîmée.

## 0.881 : le pont natif (étape 6a : Vulkan écrit en vtx)
- `forge/x64/fichiers.s` `io_natif` (l'entrée `natif` des IO : ajoutée aussi à `forge/construire.vtx`) : les services
  51 (A), 52 (B) rangés au bloc (+90128, +90136), 53 l'opération (0 ardoise, 1/2/4/8 lire, 16+n poser, 15 refus,
  32 appeler, 33 Vulkan là). Les zones permises (32 au plus, +90152) : les ardoises, et ce que rend vkMapMemory (sa
  taille donnée, 1 Go au plus). `X_IO_TAILLE` 90688.
- La table d'import de Windows : le groupe 6, vulkan-1.dll, places 57 à 94 (`x_nom_vk`, le même ordre que les
  constantes de `taranis/vulkan.vtx`) ; `X_NIAT` 96, `X_NBIB` 7 ; importé seulement si le service 53 est écrit
  (`c.x_imp_vk`). L'appel : douze arguments (rcx, rdx, r8, r9, puis la pile), rax rendu tel quel.
- Prélude : `__natif(op, a, b)`. Lugus et la forge : les services 51 à 53 rendent -1 (le pont n'y est pas).
- `taranis/vulkan.vtx` (la bibliothèque : Vk, vk_ouvrir, vk_prendre, vk_appel, vk_carte, vk_tampon, fois_f32),
  `taranis/sonde.vtx` (la sonde, n en entrée, 1 048 576 par défaut), `taranis/pont_essai.vtx` (l'essai sans carte,
  dans `forge/test_x64.py`, avec la table d'import de la sonde lue par objdump).
- Ce que le pont ne garde pas : les pointeurs donnés à Vulkan. Pas de libération (vkFreeMemory, vkUnmapMemory ne sont
  pas importées : une zone ne peut pas devenir pendante).

## 0.882 : une boucle du code machine sur la carte (étape 6b, première livraison)
- `taranis;` (c.x_taranis) ; `x_taranis_tente` dans x_instr (N_ACCORD) : une seule boucle en segments, « dunon; »,
  tk_compiler accepté, 8 valeurs du dehors au plus. Le noyau va dans c.x_data ; son adresse et ses octets sont posés au
  bloc (+90688, +90696 ; X_IO_TAILLE 90704) ; puis `__xk_lancer(ligne, a, b, ne, e0..e7)` ; 0 : l'accord est écrit pour le
  processeur (c.x_dans_taranis).
- Le runtime (vtxc/runtime_x64.vtx, `__xk_*`, semé par le jeton « taranis ») : l'état au brouillon (+3000), l'ardoise de
  4 Mo, l'appareil avec shaderInt64, la mise en page à cinq tampons, un pipeline par ligne (32 au plus), les tampons
  refaits (1,5 fois) si le monde grandit. `VTX_TARANIS=bavard` : une ligne par lancement.
- Le pont : 40 monter, 41 descendre, 42 lister, 44 le noyau posé, 46 zéro, 47 sommer ; `natif_page` cherche la clé
  (2 << 48 | page, plus un) dans toute la table XB_TAB (r12 - 16842768). Import : vkGetPhysicalDeviceFeatures (place 38),
  `X_NIAT` 97.
- `exemples/premiers/taranis_machine.vtx` ; `forge/test_x64.py` (les noyaux dans le .exe, les mêmes lignes que Lugus).
- La sonde : `essai_bar` (la mémoire partagée DEVICE_LOCAL | HOST_VISIBLE, lue par le processeur, op 47).
- 0.882b : chez le créateur, `taranis_machine.exe` s'arrêtait net (0xC0000005), sans rien dire (la console du code
  machine ne part qu'à la fin). Cause probable : l'ardoise resservait d'un lancement à l'autre sans être remise à zéro
  (des pNext laissés par le lancement d'avant, suivis par le pilote). `__xk_prendre` la met à zéro ; `VTX_TARANIS=bavard`
  écrit l'étape en cours dans `taranis_etape.txt`.
- 0.882c : l'essai 0.882b a joué les deux boucles sans s'arrêter, les sommes justes ; mais les lignes bavardes sont
  sorties en nombres : le runtime n'a pas les textes typés (pas de « + » entre textes, `afficher` d'un texte écrit
  montre son adresse). `__xk_dire(t, n)` et `__xk_etape(t, n)` écrivent morceau par morceau (`ecrire_texte`,
  `ecrire_nombre`, la console des textes : montrée à la fin).
- 0.882d : l'essai 0.882c a montré « revient au processeur, état 1 » pour les deux boucles : elles écrivaient dans des
  pages de l'étage 2 qui n'existaient pas encore (hors du monde : la forge fait de même). L'exemple prépare d'abord son
  monde, puis joue dix tours. Le lexeur saute la marque BOM (0xFEFF, ou EF BB BF en tête) que des outils de Windows
  ajoutent (`Set-Content -Encoding UTF8`).

## 0.883 : la résidence (étape 6b, deuxième livraison)
- Le monde de l'étage 2 vit sur la carte entre les boucles. Une page montée est cachée au processeur (pont, op 49 : sa
  clé dans XB_TAB prend le bit 62 ; XB_CK oublié ; op 50 la montre). Son état au brouillon (100000 + la page) : 0 le
  processeur l'a, 1 sur la carte, 2 absente (des zéros sur la carte), 3 à monter (le temps d'un lancement).
- Rien ne redescend après une boucle. R_PAGE, pour une page absente, appelle `__xk_page_rendue` (comme
  `__x_page_disque`, sous XB_DANS, pas pendant les fils) : si elle vit sur la carte, `__xk_rapatrier` fait tout
  redescendre en une copie. Avant un accord qui ne part pas sur la carte (`x_taranis_rapatrier`), tout redescend aussi
  (les fils ne savent pas chercher sur la carte).
- Monter : seulement les pages que le processeur a (une copie à plusieurs régions) ; le rangement est gardé tant qu'elles
  y tiennent. Une copie de garde du monde sur la carte avant le noyau ; s'il écrit hors du monde, elle revient, tout
  redescend, le processeur joue la boucle.
- Limite : `jeter_cube` ne voit pas les pages cachées (elles reviendraient avec leur contenu d'avant).
- `taranis/residence_essai.vtx` (sans carte : le miroir tient lieu de carte ; dans `forge/test_x64.py`),
  `exemples/premiers/taranis_lourd.vtx` (64 tours de brassage par case).

## 0.884 : la promesse et l'avance (étape 6b, troisième livraison)
- Mesuré chez le créateur (0.883, RTX 3070) : les pages ne montent qu'une fois ; une boucle 1,2 ms à préparer (en partie
  les trois écritures de `taranis_etape.txt` du mode bavard), 0,5 à 1,4 ms sur la carte ; programme entier 2,3 et 4,1
  fois plus vite qu'un seul cœur.
- La promesse (vtxc128, `tk_promesse`) : toutes les écritures du corps à `@2[i]`, `@2[i + e_j]` (une valeur du dehors
  que le corps ne change pas) ou `@2[i + k]` (nombre ou constante < 2^40), la même forme partout, et `i` jamais changé.
  Codée au-dessus du nombre d'extérieurs : `ne + 256 × promesse` (1 : `@2[i]` ; 2 + j : `e_j` ; 10 : aucune écriture ;
  11 + k : la constante k).
- `__xk_lancer` vérifie les cases écrites (a + d … b − 1 + d : une seule fréquence, sous le nombre de pages de la
  table) : alors pas de copie de garde, et la boucle part sans attendre (l'avance). Trois places (tampon de commandes,
  barrière, paramètres, marques, jeu de descripteurs : `__xk_slot(j, f)`, brouillon + 3130) ; l'anneau : en vol
  s(122), la plus ancienne s(123). `__xk_fixer_un` attend la plus ancienne, vérifie son état (une promise qui échoue
  arrête la machine, `quitter(1)`, plutôt que de continuer faux) et fait naître ses pages absentes écrites
  (`__xk_naitre`) ; `__xk_fixer_tout` avant `__xk_rapatrier`, avant une boucle sans promesse, et dans
  `__xk_page_rendue` (le processeur touche l'étage 2 ; s(129) évite de s'y reprendre pendant la naissance).
- Le mode bavard n'écrit plus `taranis_etape.txt` après le premier lancement réussi (le fichier coûtait à chaque
  boucle) ; un arrêt au premier lancement se voit toujours.
- `VTX_TARANIS=sage` / `bavard-sage` : sans promesse ni avance (comme la 0.883), pour comparer dans l'essai.
- Non essayé ici (pas de carte) : l'avance elle-même ; essayé : les noyaux et la promesse dans le .exe, le code machine
  Linux égal à Lugus, la résidence sans carte.

## 0.885 : le prisme (étape 6b, quatrième livraison)
- Mesuré (0.884) : l'avance marche (trois en vol, sommes justes) mais ne change pas le temps total (321 contre 318 ms) :
  le processeur n'a rien à faire pendant la carte. La préparation tombe à 100-450 µs (les 1,2 ms venaient du fichier
  d'étapes). La boucle lourde prend 1,55 ms sur la carte contre 57 µs pour la sonde (32 bits) : les entiers de 64 bits,
  et un million de fils qui écrivaient la même marque.
- `tk_expr32` (le faisceau bas) et, dans `tk_expr`, `E & C` (C constante < 2^32) : + - * ^ & | ~ et << constant < 32
  en 32 bits (OpUConvert vers 32, puis vers 64) ; le reste calculé en 64 et coupé. `tk_ecrire` : la marque n'est écrite
  que si elle vaut 0. Seulement pour le code machine (`c.tk_prisme` le temps de `x_taranis_tente` ; champ `prisme`
  de Taranis) : la forge et Gergovie sont inchangés. `taranis_sans_prisme;` pour comparer.
- Bavard : le temps d'ouvrir la carte, de préparer chaque noyau (le pilote), de redescendre.
- `forge/test_x64.py` : le produit du brassage de `taranis_lourd` est en 32 bits avec le prisme, en 64 sans.
- Pas encore : les pages en deux plans de 32 bits sur la carte (le prisme de la mémoire) ; `x ^ (x >> 17)` reste en 64.

## 0.886 : la redescente progressive (étape 6b, cinquième livraison)
- Mesuré (0.885, RTX 3070) : avec le prisme, la boucle lourde passe de 1 555 µs à 178 µs sur la carte (8,7 fois). Le
  reste du temps : ouvrir Vulkan 186 à 221 ms, le noyau préparé par le pilote 31 à 45 ms la première fois (1 ms quand le
  pilote l'a déjà vu), le premier lancement environ 10 ms, redescendre 32 pages 10,6 ms (3 Go/s).
- `__xk_page_rendue` ne fait plus tout redescendre : `__xk_redescendre(pg, w)` ramène la page cherchée et, si le
  processeur lit à la suite, une fenêtre qui double (1, 2, 4 … 64 pages de la même fréquence ; s(110) la page attendue,
  s(111) la fenêtre). Les autres restent sur la carte ; une page redescendue et changée remonte au lancement suivant
  (l'état 0, comme avant). Avant un accord du processeur, tout redescend encore (`__xk_rapatrier`).
- Bavard : l'ouverture coupée en vkCreateInstance et vkCreateDevice (s(114), s(115)).
- L'ouverture en avance (un fil qui ouvre la carte pendant que le processeur prépare son monde) est remise : elle ne
  gagne que si le processeur a 200 ms de travail avant sa première boucle (pour un jeu, l'ouverture ne se paie qu'une
  fois), et un fil hors d'un accord demande un mécanisme neuf (le tas et la console ne sont pas partagés).

## 0.887 : une fenêtre par fréquence
- Mesuré (0.886) : vkCreateInstance 129 ms, vkCreateDevice 55 à 68 ms ; le noyau 1 ms (le pilote le garde). La fenêtre
  unique se remettait à 1 quand le programme lit deux fréquences en alternance (`taranis_machine` : 32 envois, 13 ms
  contre 10,6) ; sur une seule fréquence elle double bien, mais relire tout ne gagne rien (le débit, 2,7 Go/s).
- La fenêtre de lecture anticipée est gardée par fréquence (brouillon + 170000 + f : la page attendue ; + 170256 + f :
  la fenêtre). Bavard : la redescente coupée en deux (de la carte au miroir, du miroir aux pages).
- Décision du créateur (13 décembre) : Taranis résident (une strate basse qui garde la carte ouverte, les programmes s'y
  branchent en mémoire partagée, comme la souche Zygote d'Android ou le compositeur de Windows) vient après la 1.0. Les
  deux files (calcul et transport) attendent un usage qui les fasse gagner (le tapis roulant de Belenos).

## 0.888 : l'éveil de la carte et le transport en avance
- Mesuré (0.887) : la fenêtre par fréquence double bien (1, 2, 4, 8 pour chacune) ; une page : environ 220 µs de la
  carte au miroir, 120 µs du miroir aux pages.
- L'éveil : avec « taranis; », `x_fonction` met `__xk_eveil()` en tête de principal. Il écrit la demande de l'instance
  dans une petite ardoise et le pont lance vkCreateInstance dans un fil à part (op 34 : CreateThread, IAT kernel32 23 ;
  le fil `natif_fil_instance` est en assembleur, aucun code de vtx n'y tourne ; bloc : + 0 pCreateInfo, + 16 pInstance,
  + 24 le résultat, + 32 le drapeau, + 40 la fonction). `__xk_ouvrir` attend le drapeau (Sleep(0)) et prend l'instance ;
  sous Linux l'op rend -1 et rien ne change. s(105) le bloc, s(106) l'heure de l'éveil, s(107) son âge à l'ouverture.
- Le transport en avance : après une redescente, `__xk_prelancer` envoie la fenêtre suivante (le double, 64 au plus) de
  la carte vers le miroir sans l'attendre (la place 2 : aucune boucle en vol à ce moment) ; s(116) à s(119). Quand le
  processeur la demande, ses pages sont déjà au miroir : il ne reste que la recopie. Oubliée (attendue) avant un
  lancement et avant `__xk_rapatrier`.

## 0.889 : une fenêtre en avance par fréquence
- Mesuré (0.888) : l'éveil marche (l'instance partie 130 ms plus tôt ; il reste à l'attendre 110 à 118 ms : le
  processeur a peu à faire avant sa première boucle). Sur une seule fréquence, le transport en avance retire 22 % de la
  redescente (toutes les pages « déjà au miroir »). Mais sur deux fréquences lues en alternance, la fenêtre unique de
  l'une était attendue puis jetée quand l'autre demandait la sienne : 16,0 ms contre 11,7 en 0.887.
- Deux fenêtres en avance (`__xk_pre(e, k)`, brouillon + 171000 ; places 1 et 2 des boucles en vol) : une redescente
  n'attend que la fenêtre de sa fréquence ; l'autre reste en route. Si les deux sont prises, l'une est attendue à tour
  de rôle (s(108)).

## 0.890 : l'écran (l'étage 1) sur la carte (voie A de la présentation directe)
- Décision du créateur : l'écran reste l'étage 1 (`ecran`, `@1[i]`, `presenter()` gardent leur sens) ; ensuite la
  présentation directe (0.891 : MAILBOX, la conversion par le prisme), et, dans Belenos, le regard du Druide (les pixels
  inconnus et variables teintés à l'écran).
- Les noyaux du code machine lisent et écrivent `@1[…]` (`c.tk_e1` le temps de `x_taranis_tente` ; la forge et Gergovie
  inchangées). `tk_direct_e` : l'étage 1 lit la table à 512 + f (début) et 768 + f (taille), marque 256 + f.
- Une fréquence kf : 0 à 255 l'étage 2, 256 + f l'étage 1 ; une page pid = kf << 8 | q (65536 + … pour l'étage 1, comme
  le pont : ops 40, 41, 49, 50 acceptent jusqu'à 131071 ; op 43 liste les pages de l'étage 1). `__xk_nb(kf)`,
  `__xk_deb(kf)` : le rangement (l'étage 1 à brouillon + 3712) ; `__xk_creer`, `__xk_lister`. Les états vont jusqu'à
  brouillon + 231071 : les fenêtres de redescente passent à + 240000, les fenêtres en avance à + 241200.
- La promesse note l'étage écrit (+ 2^41 pour l'étage 1) ; la vérification prend le rangement de cet étage.
- `exemples/premiers/taranis_ecran.vtx` (1024 × 512 points peints trois fois, puis relus) ; dans `forge/test_x64.py`.

## 0.891 : la présentation directe
- Mesuré (0.890) : l'étage 1 vit sur la carte (pages 65536 et suivantes), redescend page à page, mêmes lignes que Lugus ;
  les deux fenêtres en avance font tomber la redescente de `taranis_machine` à 6 ms (16 en 0.888, 11,7 en 0.887).
- Un programme « taranis; » qui appelle presenter() : vtxc128 sème la présentation (`__xk_presenter` et ses aides) et
  réécrit ses appels `presenter()` en `__xk_presenter()` (`x_vers_presenter_carte`, hors du prélude) ; `__xk_eveil(1)`
  demande alors les extensions VK_KHR_surface et VK_KHR_win32_surface (instance) et VK_KHR_swapchain (appareil).
- `__xk_presenter` : si tout l'écran (l × h, fréquence 0 de l'étage 1) vit sur la carte (états 1 ou 2), la fenêtre est
  ouverte (service 46), puis `__xk_ec_ouvrir` une fois (la surface, le format BGRA ou RGBA, MAILBOX sinon FIFO, le
  noyau de conversion, ses tampons, deux sémaphores, une barrière, un tampon de commandes) et `__xk_ec_montrer` : prendre
  une image, convertir (le noyau : chaque point lu en deux mots de 32 bits, agrandi k fois), copier dans l'image, la
  montrer ; puis le service 12 (la cadence, les messages, la fermeture) sans dessin de Windows (op 37 : W_VK). Sinon,
  presenter() comme avant.
- Le pont : op 35 et 36 (la fenêtre, le module), 37 (W_VK), 39 (vkGetInstanceProcAddr : 16 fonctions au plus, rangées
  dans le bloc à N_FN = 90704 ; X_IO_TAILLE 90840), 38 (appeler une de ces fonctions). La table d'import ne change pas.
- Le noyau de conversion est écrit par `outils/noyau_ecran.py` (SPIR-V 1.0, mots posés par `__xk_ec_noyau`).
- `exemples/premiers/taranis_fenetre.vtx` (240 images de 640 × 360) ; dans `forge/test_x64.py`. Non essayé ici : la
  fenêtre et la chaîne (ni Windows ni carte).

## 0.892 : le regard du Druide
- Mesuré (0.891, RTX 3070) : la fenêtre montrée par la carte (1280 × 720, MAILBOX), 240 images en 4,4 s pour une
  cadence de 3,84 s ; environ 230 µs de préparation par image ; même empreinte que Lugus. Le créateur a vu l'image.
- Le regard du Druide (décidé avant Gergovie en code machine, sur la remarque du créateur : la teinte de l'image) : les
  états Belnap des points vivent à la fréquence 1 de l'étage 1 (`@1[(1 << 24) + i]`, un mot par point). Si leurs pages
  sont sur la carte (`__xk_ec_plan_belnap`) et le regard ouvert (VTX_REGARD=druide, la touche D l'ouvre et le ferme :
  `__xk_ec(32)`), le noyau de conversion teinte : inconnu assombri et bleui, variable assombri et magenta ; vrai et faux
  tels quels. Les paramètres 8 (le premier mot des états) et 9 (ouvert) s'ajoutent au noyau (`outils/noyau_ecran.py`).
- `taranis_fenetre.vtx` : trois bandes pour juger les couleurs (rouge en haut, vert, bleu en bas) ; une bande inconnue
  qui glisse, un carré variable qui rebondit. Plus tard, ces états viendront de la prévision (C) de Belenos.

## 0.893 : la table écrite au rangement seulement (une course corrigée)
- L'essai 0.892 s'est arrêté net (deux fois, vers la septième image) : « la boucle promise de la ligne 29 a échoué sur
  la carte (état 1) ». La cause : la table des pages (partagée, vue du processeur) était remise à zéro puis réécrite à
  chaque lancement, pendant que les boucles en avance la lisaient encore ; un noyau voyait alors une fréquence vide et
  croyait écrire hors du monde. Avec une boucle par image (0.891) la fenêtre de la course était trop courte pour se voir ;
  avec deux, elle s'est vue. La garde a fait son travail : la machine s'est arrêtée plutôt que de continuer faux.
- `__xk_lancer` n'écrit plus la table qu'au rangement (`range == 1`, toutes les boucles fixées) ou la première fois
  (s(109)). Les autres tampons vus du processeur sont à chaque place (paramètres, marques) ou attendus (la présentation).

## 0.894 : Gergovie en code machine, le diagnostic ; les textes des gros programmes
- `taranis_dire;` : comme `taranis;`, et `x_taranis_tente` écrit sur la console du compilateur une ligne par boucle
  (« taranis : FICHIER, ligne N : sur la carte (mots, du dehors, promesse) » ou « au processeur : raison ») ; la machine
  Rust (`passer_vtxc128_forge_d`) recopie ces lignes à la forge. `belenos/gergovie_machine.vtx` : l'épreuve complète
  (mode 1) en code machine sur la carte : les 19 boucles de Gergovie partent toutes sur la carte ; au processeur (ici,
  sans carte), les six empreintes sont celles de la carte par Rust (essai 0.893, section 3).
- Défaut corrigé : une adresse fixe de sorte 3 valant 1 000 000 ou plus était prise pour une place de la table des
  imports. Au-delà d'un million d'octets de données (les noyaux de Gergovie : 1,6 Mo), les données des textes écrits
  tombaient là : « bonjour » + texte(3) s'affichait « 3 ». La marque est maintenant `X_IAT_REF` (2^40).
- `forge/test_x64.py` : `belenos/gergovie_textes.vtx` forgé pour Linux (les 9 lignes de `taranis_dire`, les textes
  justes) et pour Windows (ses noyaux).
- Essai : section 18 (Gergovie en code machine, le temps total).

## 0.894a : la marque de la table des imports, aussi dans l'assembleur recopié
- L'essai 0.894 sous Windows : la génération 3 de vtx pas née, le pont natif, la sonde et les essais de Taranis en
  violation d'accès (-1073741819), Gergovie en code machine sans un mot. La cause : la 0.894 avait changé la marque de la
  table des imports (`X_IAT_REF`) dans vtxc128, mais `forge/x64/recopier.py` réécrivait l'ancienne (1 000 000) dans le
  code de l'assembleur recopié ; sous Windows, son pointeur vers la table des imports tombait dans les données. Linux
  n'a pas de table des imports : la vérification ne pouvait pas le voir.
- Corrigé dans recopier.py ; `forge/test_x64.py` refuse une marque à l'ancienne. Vérifié : le .exe de taranis_fenetre est
  le même que celui de la 0.893, octet pour octet, en dehors du numéro de version.

## 0.894b : la même marque dans construire.vtx ; la section 18 qui dit où Gergovie bloque
- L'essai 0.894a : le pont, la sonde, Taranis et la fenêtre remarchent ; mais la génération 3 de vtx n'est toujours pas
  née. `forge/construire.vtx` (la recopie de l'assembleur écrite en vtx, sans Python) écrivait encore l'ancienne
  marque : il a refait vtxc128.vtx avec elle (« 1770774 -> 1770772 caractères » : deux caractères de moins), et la
  génération 2 sautait au hasard sous Windows. Corrigé ; `forge/test_x64.py` le vérifie aussi.
- Gergovie en code machine ne finit pas sur la carte (interrompu à la main). L'essai, section 18 : une minute en bavard
  (le début et la fin de ce que dit Taranis, la dernière étape notée), puis l'épreuve avec ses lignes au fil de l'eau et
  dix minutes au plus.

## 0.895 : Gergovie 2, l'Auvergne des Gaulois faite par le Druide et Gobatix
- Le créateur (14 décembre) : Gergovie est dépassée ; Gergovie 2 : le Druide fait les potions d'un monde propre à
  l'Auvergne et aux Gaulois, Gobatix crée les objets et leurs matières, puis les épreuves de Taranis, Belenos et du
  Vergobret dessus (paysage, objets, grotte, matériaux ; images par seconde, temps de création, empreinte, regard).
- Gobatix : `objet NOM x y z taille [tourne N]` dans une recette pose une autre recette du même dossier, en petit
  (`druide_objet`, `druide_lignes`, `druide_recette_d` ; l'état de l'objet en DR + 20 à 26, la place, la taille, le tour,
  composés quand un objet en contient un autre, trois au plus). Recettes neuves : `gaulois`, `rocher`, `auvergne` (le
  monde : trois puys, le cratère, la grotte du grand puy, le lac, le village, ses Gaulois, les pierres levées).
  `gobatix --potion` dit le temps de la recette. Créé en 2,1 à 2,9 s ici.
- `gobatix/coeur.vtx` : tout Gobatix sauf la fenêtre (`gobatix.vtx` n'a plus que `principal`) ; Gergovie 2 l'importe.
- `belenos/gergovie2.vtx` : le monde, le jugement du Druide, puis le vol (un tour, l'œil qui monte et redescend) ; chaque
  image est une boucle en segments (le rayon de Gobatix, `peindre_point`), une deuxième donne l'état de Belnap de chaque
  point (le ciel inconnu, la matière vraie, un bord variable) pour le regard du Druide ; images par seconde (moyenne, 1 %
  bas, pire), empreintes de trois images et du film. Le noyau de l'image fait 706 506 mots de SPIR-V (tout le rayon de
  Gobatix déplié) : à mesurer sur la carte (le temps de préparation par le pilote).
- Essai, section 18 : Gergovie 2 (une minute en bavard, le vol sur la carte, le regard, le même vol au processeur seul :
  les mêmes empreintes). L'ancienne section 18 (Gergovie en code machine) est retirée.
- Plus tard (0.896 et suite) : le Vergobret et le Druide sur Gergovie 2 ; le `flottant_32` quaternaire et la teinte par
  bloc de 2 × 2.

## 0.896 : Belenos cuit le monde de Gobatix pour la carte
- L'essai 0.895 : la carte et le processeur, la même image au bit près (quatre empreintes) ; mais 0,8 image par seconde
  sur la carte (1,3 au processeur) : le noyau de 706 506 mots (tout le rayon de Gobatix déplié) ne tient pas dans le
  cache d'instructions de la carte. Le créateur : Gobatix est un modeleur, pas un outil de diffusion ; on se concentre sur
  Taranis et Belenos (s'inspirer de Blender et d'UE5).
- `belenos/cuisson.vtx` : `cuire()` (au processeur, une fois, les briques en bandes) : CB, par bloc de 8³ points,
  (indice de brique << 8) | distance en blocs (celle de Gobatix, DS) ; seules les briques de la peau sont cuites (un bloc
  mêlé, ou plein qui touche un bloc qui ne l'est pas, ou le bord), 512 mots dans CC : 0 vide, 1 plein dedans, sinon le
  point de peau prêt (couleur avec le matériau dessiné, normale en trois octets, ombre de contact, brillance, métal).
  `point_cuit(sx, sy)` : le rayon (sauter les blocs vides par leur distance, lire la brique), la lumière des trois
  lampes et le reflet. Noyau : 13 918 mots (50 fois moins). L'image est celle de Gobatix à l'œil (vérifié ici).
  Ici (2 cœurs, sans carte) : cuisson 2,1 s, 31 231 briques, 121 Mo ; 3,3 images par seconde au processeur.
- Essai : la section 3 (Gergovie par Rust) retirée, le Druide de l'utilisateur gardé ; la section 1 refait le père
  par Rust quand celui de l'essai précédent ne construit pas vtx ; le bavard de Gergovie 2 sur 10 images (sa sortie
  n'était pas écrite quand on l'arrêtait).

## 0.897 : la règle du coût de Taranis ; la montée avant le vol
- L'essai 0.896 : 294,5 images par seconde sur la carte (3,2 au processeur), les empreintes identiques ; mais la
  cuisson 3,4 s avec Taranis (0,2 s sans) et le 1 % bas à 8,5 (la pire image 223 ms).
- `__xk_lancer` (runtime_x64.vtx) : moins de `__xk_s(110)` tours (4 096 par défaut) et rien sur la carte ni en vol :
  la boucle reste au processeur (le bavard : « reste au processeur (peu de tours : N, rien encore sur la carte) »).
  Les boucles de `vider_modele` et `toutes_distances` (matiere.vtx 280, 295, 304, 315) : 32 ou 64 tours, mais tout le
  monde (≈ mille pages) monté à chaque fois ; et l'« état 1 » (le drapeau du noyau : une écriture hors des pages de
  la carte) venait des pages DL1/DL2 pas encore nées : la copie de garde, tout redescend, puis le processeur.
- `belenos/gergovie2.vtx` : la montée, une première image hors du vol (mesurée : « la montée sur la carte … en X ms ») ;
  les empreintes du vol inchangées (la première : 5027335247583227011).
- Essai, section 18 : la sortie du bavard lue en UTF-8 (les accents), et comptée (restées au processeur, revenues).

## 0.897b : les pages que la carte lit seulement ; le cache de correction
- L'essai 0.897 : cuisson 211 ms, 354,6 images par seconde, 1 % bas 17,3, pire 104 ms, empreintes identiques. Le
  bavard : à chaque image, les pages 474 et 476 (l'œil, fréquence 1) redescendent (jusqu'à 9 ms : l'attente des images
  en vol), puis remontent.
- `runtime_x64.vtx` : `__xk_ecrite(kf)` (brouillon + 242000) : la carte a écrit la fréquence (posé par `__xk_naitre`
  depuis les marques ; remis à zéro par `__xk_rapatrier`) ; `slot(j, 7)` : la fréquence écrite + 1 par la boucle en vol
  j (sa promesse ; 0 aucune, -1 inconnue) ; `__xk_lue_seule(kf)`. `__xk_page_rendue` : une page cachée d'une fréquence
  lue seulement est montrée (op 50), l'état 5 (gardée), sans attendre ni redescendre ; `s 112` compte les pages
  gardées. Au lancement, une gardée devient 6 : si des boucles sont en vol (elles lisent peut-être le miroir), elle part
  par la réserve de la place (`slot(j, 8)` l'adresse, `slot(j, 9)` le tampon, 4 Mo, 8 pages) ; sinon par le miroir.
  `VTX_CORRECTION=mot` (`s 111`) : seulement les suites de mots qui diffèrent du miroir (400 suites au plus par page,
  sinon la page entière) ; `s 113` : le temps des corrections. Le bavard : « corrigées N (mots M, µs T), gardées
  jusqu'ici G ».
- Essai, section 18 : le vol de 240 images aussi avec `VTX_CORRECTION=mot`, et 10 images en bavard (les corrections).
- À venir : le Vergobret tient ce choix comme un gène (mesures, carnet, ARN), avec l'étape 7.

## 0.897c : la barrière avant la correction ; les empreintes à part
- L'essai 0.897b : page entière 588 images par seconde (empreintes justes), 1 % bas 14,7, pire 126 ms ; par mots
  163,9 et l'empreinte du milieu fausse (1076570561037184131 au lieu de -1220066940212827005) : une course (la copie
  de la correction, dans le tampon de l'image k + 1, pouvait s'exécuter pendant le noyau de l'image k qui lisait la
  même page). `__xk_lancer` : `__xk_barriere(cb, 2048, 4096, 32 | 64, 4096)` avant la copie des corrections.
- `belenos/gergovie2.vtx` : le temps d'une image s'arrête avant l'empreinte (mesurée à part : « les trois empreintes,
  à part : X ms ») ; la montée finit par une empreinte (elle attend la carte).

## 0.898 : le Vergobret dans Taranis, le Druide relié, Maponos
- L'essai 0.897c : 982 images par seconde, 1 % bas 291,5, pire 4 ms, empreintes identiques ; par mots, l'image 120
  fausse : la correction comparait au miroir (la carte a le miroir et toutes les corrections d'avant) : retirée.
- `runtime_x64.vtx` : `__xk_vg_ouvrir` (à l'ouverture : l'ARN, « carte EMPREINTE ETAT », dans `VTX_VERGOBRET`, sinon
  ~/.vercintorix/nemeton/taranis/ ; `__xk_va` : l'ARN, `__xk_vg` : 64 boucles (lieu + 1, empreinte, mesures faites,
  état)) ; dans la règle du coût (peu de tours, rien sur la carte) : vrai → la carte, faux → le processeur, inconnu ou
  variable → une mesure (la carte si un temps du processeur attend sa paire, `__xk_vg_attend`), sans promesse sur la
  carte ; `__xk_vg_noter` écrit « temps carte EMPREINTE 1|0 µs » ; `__xk_fin_cpu` (appelé par le code machine après une
  boucle jouée au processeur, `x_taranis_tente`). `s 116` la boucle mesurée + 1, `117` actif, `118` le départ, `119` la
  façon. L'empreinte : FNV-1a des mots du noyau (`__natif(44)`). `taranis/vergobret_essai.vtx` (test_x64).
- `vergobret/vergobret.vtx` (inchangé) tient le carnet en code machine : les « temps » en paires, trois preuves d'un coup.
- `druide/maponos.vtx` (`maponos_lignes`, `maponos_etat`, `maponos_resume`) ; `druide/utilisateur.vtx` : le résumé de
  Maponos, et la confrontation « petite boucle sur la carte » avec le gène carte du Vergobret ; `druide/parloir.vtx` :
  « demande maponos [QUOI] ». `maponos/maponos.txt` : l'héritage de Claude.
- Essai : section 18 sans la correction par mots ; le Vergobret tient son carnet après chaque vol ; section 19 : le
  Druide relié (son cube, Maponos confronté), l'ARN du Vergobret.

## 0.899 : le Vergobret dans le programme (le tandem avec Taranis), le Druide le forme
- L'essai 0.898 : 1001,6 images par seconde après l'apprentissage ; 4 petites boucles faux ; l'apprentissage cher
  (548 à 1045 pages montées pour une boucle de 64 tours) ; le regard 343 images par seconde (à remesurer).
- `runtime_x64.vtx` : `__xk_vg_tenir` (le programme fini : les « temps carte » en paires, la preuve tremblée de
  `gutuater/synapse.vtx` récrite en runtime : SUR 3, DOMINE 3, PLEIN 24, DEFINITIF 64 ; le carnet et l'ARN réécrits
  pour le gène « carte » seul, les autres lignes gardées ; rien si rien n'a été mesuré, `s 111`) ; helpers
  `__xk_vg_nombre` (`s 124` : la fin du nombre), `__xk_vg_est`, `__xk_vg_ligne`, `__xk_vg_preuve`, `__xk_vg_borne`,
  `__xk_vg_etat`, `__xk_vg_nom_etat`. `__xk_vg_entree` : sans ligne pour le noyau, « carte 0 » (le Druide).
- `vtxc128.vtx` : le début (`x_debut`) appelle `__xk_vg_tenir` après principal (rax gardé : « 50 50 », « 58 58 ») ;
  sans Taranis, l'étiquette est un `ret` posé avec principal (le début est écrit avant la lecture du programme).
- `gutuater/carnet.vtx` : « N fois plus long » (le surcoût entier, `couts`) ; l'ARN garde « carte 0 ».
- `druide/utilisateur.vtx` : ce que le Druide transmet pour « vergobret carte » est écrit dans
  nemeton/taranis/vergobret.arn (« carte 0 ETAT »).
- test_x64 : le carnet tenu par le programme, l'ARN qui garde ses lignes et « carte 0 ».
- Essai : plus de vergobret.exe en section 18 (l'ARN affiché) ; le vol et le regard deux fois, le regard en 240
  images ; une machine neuve où le Druide a transmis « carte 0 faux » : aucune mesure.

## 0.899a : l'essai qui cherche le recul de Gergovie 2 ; le Druide et Maponos préparés
- Le recul de l'essai 0.899 (vol 583 à 696 images par seconde, 1 % bas 73 à 89 ; 0.897c : 982, 291).
- `runtime_x64.vtx` : `VTX_VERGOBRET=non` coupe le Vergobret (`__xk_vg_ouvrir`).
- L'essai, section 18 : A (gergovie2_0897c.exe, forgé ici par le compilateur de b50d081, livré à côté du .bat),
  B (la 0.899), C (la 0.899 sans Vergobret), deux tours, 240 images chacun ; puis la section 19.
- Lire : A ≈ B ≈ C bas → la machine (ou Windows) ; A haut, C bas → le code depuis 0.897c hors Vergobret ;
  A ≈ C haut, B bas → le Vergobret.
- docs/druide-maponos-conception.md : à trancher avec le créateur avant la 0.900.

## 0.899b : le recul de Gergovie 2 trouvé et corrigé
- Les essais courts (ab-0.899a, ab-0.899b) : la 0.897c ≈ 950 images par seconde, la 0.899 ≈ 600, avec ou sans
  Vergobret ; E (le choix hors de __xk_lancer) ≈ la 0.897c. Le bruit de la machine : ±10 % d'un passage à l'autre.
- `runtime_x64.vtx` : `__xk_vg_choix(lieu)` (le choix d'une petite boucle, s 114 : mesurée sur la carte, sans la
  promesse) ; `__xk_lancer` n'a plus aucune variable du Vergobret. `ve .< 0` (signé) dans `__xk_vg_choix` et
  `__xk_vg_noter`.
- Règle : ne rien ajouter comme variable dans `__xk_lancer` (le chemin de chaque image) ; mettre le neuf dans une
  fonction à part.

## 0.900 : le Druide pour tout VercinToriX (le rythme, le cahier, le journal) ; la question des tenseurs
- `runtime_x64.vtx` : `__x_druide_debut(w0..w4, version)` (le nom en cinq mots de sept octets) et `__x_druide_fin()`
  (la ligne au bout de nemeton/NOM.rythme, 20 gardées ; VTX_DRUIDE=non : rien ; VTX_NEMETON : le dossier) ; cases :
  @3[16777180 …] ; Taranis compte s 90 (lancements) et s 91 (µs à préparer) dans __xk_lancer (des cases, aucune
  variable).
- `vtxc128.vtx` : champ `x_nomd` (le nom : vtxc128.programme posé par la forge de Lugus, sinon le nom de l'exécutable
  du pilote) ; x_debut appelle __x_druide_fin après principal (rax gardé) ; principal commence par __x_druide_debut ;
  sans nom ni fonction : l'étiquette est un ret ; prelude_utile prend les deux fonctions ; runtime_x64_utile : vrai
  quand x_nomd ; X_VERSION 900.
- Rust : `machine128::NOM_PROGRAMME` (posé par forger), écrit en vtxc128.programme ; `lugus.rs` : noter_rythme (Lugus :
  l'empreinte FNV-1a de la sortie).
- Druide : `druide/rythme.vtx` (druide_rythmes : seuls les « variable » dits en clair, les autres comptés),
  `druide/lecons.vtx` (druide_cahier : F_LECONS 4105 ; druide_questions ; druide_journal) ; utilisateur.vtx les appelle.
  Piège : un tableau de textes ne passe pas en paramètre (« texte[] » refusé, sans type : vu comme des nombres) :
  passer un texte (lignes jointes par « \n »).
- `taranis/sonde.vtx` : `tenseurs(v)` (vkEnumerateDeviceExtensionProperties et
  vkGetPhysicalDeviceCooperativeMatrixPropertiesKHR par le pont, op 39 et 38 ; VkCooperativeMatrixPropertiesKHR : 56
  octets, les tailles à +16).
- test_x64 : le rythme du code machine (VTX_DRUIDE=non respecté), puis le Druide sur un nemeton d'essai (la leçon
  confirmée, le rythme plus lent, le journal).

## 0.901 : les compteurs hors de la table des pipelines, les saccades, le parloir lit le Druide
- `runtime_x64.vtx` : `__x_druide_pas(prep, t)` appelé par __xk_lancer (rien d'autre dans __xk_lancer) : @3[16777180]
  lancements, [16777181] µs à préparer, [16777183] le dernier lancement (+ 1), [16777184] le pire écart,
  [16777160 + b] l'histogramme par octave (b de 0 à 19) ; `__x_druide_p99()` ; la ligne de rythme gagne deux champs
  (SACCADE_US PIRE_US). Piège évité : __xk_s(40 + 2k), k < 32, est la table des pipelines (lieu, pipe) : ne rien y
  poser.
- Druide : rythme_juger lit les saccades (≥ 11 champs), les juge par octave (× 4 : variable ; deux niveaux dans
  l'histoire : dit, pas variable) ; l'état se pose à la fin. druide_cahier(nemeton, …) écrit druide.lecons ;
  druide_rythmes écrit druide.rythmes ; druide_journal crée le journal vide à la première lecture.
- `druide/parloir.vtx` : demandes journal, lecons, rythmes (`rapport` : absent → inconnu, vide → vrai « nombre 0 »).
  Questions de l'essai : druide/parloir_druide/q-0005 … 0007 (outils/parloir.py question N DEMANDE).
- X_VERSION 901, VERSION_RYTHME 901. test_x64 : lignes à 11 champs, puis le parloir (journal, lecons, rythmes).

## 0.902 : le Druide apprend à décider (le banc, le registre, le réseau), les saccades par noyau
- `runtime_x64.vtx` : `__x_druide_pas(prep, t, lieu)` : l'écart entre deux lancements du même lieu (@3[16777193 …
  16777199] : trois (lieu + 1, dernier + 1), le suivant à remplacer). `__xk_vg_choix(lieu, n)` garde les tours
  (__xk_vg(256 + k)) ; `__xk_vg_entree` la taille du noyau (__xk_vg(320 + k)) ; `__xk_vg_noter` écrit aussi
  druide.registre (« experience H N OCT V µs ») dans le dossier du Vergobret. Le trou 242856 … 242999 du brouillon :
  libre avant (le Vergobret s'arrêtait à 242856, l'ARN commence à 243000).
- `druide/banc.vtx` (entrée K * 10000 + N) ; l'essai le joue deux fois par (K, N) dans %NEM%\banc\K_N\ (VTX_DRUIDE=non) :
  rien n'est effacé ; après trois essais, le Vergobret de chaque dossier sait, et le banc ne mesure plus ce qui est su.
- `druide/decider.vtx` : `druide_decider(nemeton, journal)` (appelé par utilisateur.vtx) ; deux réseaux (`entrainer`
  case 1 : deux mots, seuil 1 ; case 0 : un mot, seuil 3) ; `avis_decider` (la case d'abord) ; le score : justes − 2 ×
  faux. Piège : « et » est un mot-clé (&&) : pas de variable « et ». Pas d'opérateur « .- » : la soustraction est « - »,
  la comparaison signée « .< ».
- Parloir : decider, fiche (q-0008, q-0009). test_x64 : un banc fait à la main (le lourd dès 128, le moyen dès 2048,
  le léger jamais) : « le réseau fait mieux (vrai) », l'avis et la fiche par le parloir. X_VERSION 902.

## 0.903 : le coût de la carte appris, le réflexe dans le programme, le banc au-dessus de 4096
- `runtime_x64.vtx` : `__xk_vg_ouvrir` lit « cout A B » de l'ARN (__xk_vg(384) = A + 1, __xk_vg(385) = B ns par tour)
  et VTX_BANC=oui (__xk_s(110), le seuil de la règle du coût, à 2^40). `__xk_vg_noter` garde le temps du processeur dans
  le mot des drapeaux (<< 4). `__xk_vg_choix` : drapeau 8 = le réflexe a gardé le processeur ; au deuxième lancement
  (fl == 1), A + B × n / 1000 contre le processeur mesuré (× 1,1). Rien de tout cela n'est essayé ici (pas de carte).
- `druide/banc.vtx` : entrée K * 1000000 + N ; l'essai : dix tailles jusqu'à 262144, VTX_BANC=oui.
- `druide/decider.vtx` : `ajuster_cout` (moindres carrés, A << 32 | B), `reflexe`, jugés comme le réseau ; la ligne
  « cout » de nemeton/taranis/vergobret.arn remplacée ou retirée ; druide.decider et druide.fiche (cout_carte A B).
  Le réseau : 19 octaves de tours, la case sur trois mots.
- test_x64 : le banc fait à la main jusqu'à 262144 : « 434 µs + 9 ns par tour », 30 justes, la fiche par le parloir.

## 0.904 : la charte, le livre des conseils, la page et l'avis en direct (la voie A : des fichiers)
- `druide/charte.txt` (dix articles) ; `druide/charte.vtx` : CHARTE_SOMME (FNV-1a 64 caractère par caractère),
  `charte_texte` (druide/charte.txt, sinon charte.txt : Lugus lit à côté du source, le code machine depuis le dossier
  courant), `charte_verifier`. La même somme en dur dans `__x_druide_seconde` (runtime). Changer la charte : recalculer
  la somme (test_x64 la recalcule et refuse si elle diffère) et la mettre aux deux endroits.
- `druide/decider.vtx` : `druide_decider(nemeton, journal, muet)` ; le livre (« conseil N DATE HEURE vergobret cout A B
  donne|retire ; preuve … ; pourquoi … », 100 lignes) ; le même conseil à 10 % près : gardé ; druide.avis (« avis 1 »,
  « charte S », « cout A B » ; « muet »).
- runtime : `__x_druide_nom`, `__x_druide_nemeton`, `__x_druide_page_ecrire(d, nom, depuis, fini)`,
  `__x_druide_seconde(t)` (la page, puis l'avis : signé → cout pris, sinon __xk_vg(384) = 0) ; @3[16777182] la prochaine
  seconde, @3[16777185] les réflexes. __x_druide_fin écrit la dernière page (fini).
- utilisateur.vtx : la charte d'abord (muet), le compte des pages. Parloir : conseils, avis, charte (q-0010, q-0011).
- taranis/vergobret_essai.vtx : « avis 1235 77 » (l'avis signé pris).

## 0.905 : le Druide en service, le débat de Maponos
- `druide/repondre.vtx` : tout ce que le parloir savait répondre (repondre, rapport, signe…) ; `druide/parloir.vtx`
  n'a plus que son principal. Demandes nouvelles : debat, createur.
- `druide/service.vtx` : deux lignes lues (nemeton, secondes accordées ; 0 : fermé) ; la charte (muet) ; un dico des
  pages vues (leur empreinte) ; une page « fini » nouvelle : druide_decider (réflexion) ; le parloir dans
  nemeton/parloir/ ; fermer.txt ; la ronde dans nemeton/druide.service.
- `druide/debat.vtx` : druide_debat(nemeton, journal) (appelé après le cahier des leçons, qui écrit druide.lecons) ;
  nemeton/druide.debat ; la section du créateur : nemeton/createur.txt (modèle : maponos/createur_modele.txt).
- L'essai : section 18, le service démarré (start /b, 900 s accordées) avant les vols, arrêté par fermer.txt à la fin ;
  travail\service.log ; section 19 : la ronde, neuf questions du parloir (q-0005 … q-0013).
- test_x64 : le débat (0 accord), le service forgé (une page qui finit, une question, « 1 fini(s), 1 réflexion(s) »).
- Décision du créateur : le Rust doit disparaître ; Ogmios en vtx est l'outil, à finir ; le chat administrateur y va.

## 0.906 : le chat du Druide dans Ogmios, la section du créateur scellée
- `ogmios/ogmios.vtx` (0.5) : onglet 4 « Druide » ; états 92 … 98 (E_DCMD, E_NDRU, E_DNUM, E_DT0, E_DCLE, E_DNEM, E_DVU ;
  piège : 80 … 85 sont E_MXS + k, les menus) ; DRU = 14000000 ; focus 6, commande 306 ; `druide_envoyer` (le nemeton
  lu par la console : echo %USERPROFILE% / $HOME ; numéro : après les q-* ; « phrase X » → « cle F64(X) ») ;
  `druide_regarder` (une fois par seconde ; 8 s sans réponse : le Druide n'est pas en service).
- `druide/section.vtx` : nemeton/createur.cle (« cle H »), createur.txt scellé (« sceau F64(H \n corps) ») ; preuve =
  F64(H|numero|demande) ; `section_changer`. `druide/debat.vtx` lit la section scellée (altérée : ignorée, dit au
  journal) ; maponos/createur_modele.txt retiré.
- `druide/repondre.vtx` : cle (une fois), savoir / enseignement / decision / question / retirer / refaire (de createur,
  avec preuve), aide ; createur (la section, ou « altérée »).
- runtime : la première page au premier lancement. service : `registre_poids` (pas de réflexion sans neuf).
- tests/test_ogmios.py : le chat (une phrase, aide : les questions signées, sans la phrase ; le parloir les accepte).

## 0.907 : l'essai sans Rust
- outils/essai_modele.bat : VTX=vtx_neuf.exe ; le père : vtx_neuf de l'essai précédent, sinon graine\vtx_graine.exe
  (mis au paquet par `paquet.py … --graine FICHIER`, forgé ici : `lugus forger vtxc/vtxc128.vtx --x64-windows --seul`) ;
  un père qui ne construit pas : la graine prend la suite ; plus de vtx_neuf : `:sansvtx`. Section 2 : plus de Rust.
  La graine des mots comparée à vtx-rs/vtxc128.mots (témoin, plus copiée).
- extra907 : `%LUGUS% forger X --x64 --seul -o Y` devient `%VTX% forger X -o Y` ; les lancements dans l'émulateur
  et la sonde de Rust retirés.
- `vtx version` : « vtx 0.X_VERSION ». COMMENCER.md : sections 1 et 2 réécrites (vtx sans Rust).
- Vérifié : vtx_neuf (Linux) se construit en 4 s (point fixe), sa graine des mots est identique, druide/service,
  utilisateur, relatifs, taranis/sonde forgés aux mêmes octets que par Lugus.
- Prochain : l'ADN dans le pilote (chimie/adn.vtx a déjà ranger, transcrire, relire), puis témoins, patrouille,
  souvenirs.
- Décision du créateur (16 décembre, 12 h 16) : Belenos fait tout (l'image, le jeu, l'animation, comme UE5) ; Orilac
  devient le logiciel du son et de la musique. Les pièces de l'anti-cube iront donc à Belenos.

## 0.908 : le chat en couleurs, le Druide sans minuterie, ce que le service ne voyait pas
- ogmios/ogmios.vtx (0.5.1) : chaque ligne du chat porte sa sorte (premier caractère caché, 1 à 6 : toi, Druide
  vrai/faux/inconnu/variable, note) ; `druide_ligne_en`, `druide_couleur`, `dessiner_chat`. La ligne « etat » et
  « nombre » ne s'affichent plus.
- druide/service.vtx : deuxième ligne « toujours » : sans fin (fermer.txt, ou la fenêtre fermée) ; repondre(…, fin = 0)
  dit « en service jusqu'à ce que tu me fermes ». Le dico `etats` : un programme est « vu commencer » quand sa page
  passe en cours (nouvelle, ou finie avant) ; c'était le défaut (les pages d'un essai précédent).
- runtime_x64 : `__x_druide_page_tic` : la première page au début (__x_druide_debut, sans toucher @3[16777182] : le
  premier lancement relit toujours l'avis tout de suite), puis une fois par seconde par presenter() tant que le
  programme n'a rien lancé sur la carte.
- druide/section.vtx : état 1 « ancienne » (sans sceau, avec des lignes : écrite à la main en 0.905) ; « reprendre »
  (repondre.vtx, avec la preuve) la scelle telle quelle ; debat et createur le disent.
- druide-chat.bat (livré à part) : plus de minutes ; « toujours ».

## 0.909 : le Druide connaît les modules du langage (marche 1 de 5)
- vtxc128 : Ctx.x_fiche, x_fhash, x_sig ; `charger_source` note chaque source lue (chemin, FNV-1a 64 du texte lu) quand
  x_fiche n'est pas nul (seul `forger_pilote` l'active : la forge par Lugus en Rust n'écrit pas de fiche) ;
  `pilote_env` (le service 38) ; `pilote_fiche` écrit nemeton/NOM.forge (forge, exe, signature, source, module…) ;
  la signature (FNV-1a des empreintes, octet par octet) est le septième argument de __x_druide_debut.
- runtime_x64 : `__x_druide_debut(w0 … w4, ver, sig)` ; @3[16777203] = la signature ; la page écrit « signature ».
- druide/modules.vtx : `druide_modules(nemeton)` → nemeton/druide.modules ; utilisateur.vtx le dit ; repondre.vtx :
  « modules [NOM] » ; q-0015 (modules) au parloir de l'essai ; test_x64 l'attend.
- Le plan des marches 2 à 5 : le carnet (16 décembre, 14 h 10).

## 0.910 : la santé (marche 2 de 5)
- runtime_x64 : @3[16777204] le pire état des cubes relus (`__x_noter`), @3[16777205] les morts (au début, la page
  d'avant lue par `__x_page_nombre` : « etat en_cours » → +1) ; la page : morts, disque ; le rythme : la signature en
  douzième champ.
- vtxc128 : `liste_est` ; le pilote (x_nomd = « vtxc128 ») sans __x_druide_debut ni __x_druide_fin (stub) : ses tables
  de l'étage 3 recouvrent @3[16777160 …].
- druide/sante.vtx : `druide_sante(nemeton)` ; NOM.forges (une fiche par signature, gardée quand le Druide la lit) ;
  utilisateur.vtx (après les modules), repondre.vtx (« sante »), q-0016, test_x64.
- Décision du créateur : Maponos n'est pas un a priori du Druide (c'est l'espace de Claude, pour Tarvos).

## 0.911 : le banc officiel ; 0.912 : le banc seul, l'aiguilleur, le démarrage
- mesures/benchmarks_game : nbody, spectralnorm, mandelbrot, fannkuch, binarytrees (.vtx .c .rs .py, java/*.java),
  mesurer.py ; le paquet emporte les .vtx.
- outils/banc_modele.bat, `faire_essai.py --banc V "titre" EXTRA -o D` → banc-V.bat (l'extra : /tmp/extra_banc.bat).
- runtime_x64 : `__x_druide_lire_car` (un tableau de caractères), `__x_druide_lire_texte` ; `__xk_lire` passe par eux ;
  le rythme relu en tableau.
- druide/aiguilleur.vtx : `aig_empreinte`, `aig_fichiers(dossier, fin)` (sans les fichiers du Druide : druide*,
  utilisateur., service., parloir.), `aig_banc`, `aig_lire` ([dico empreintes, dico secondes]), `aiguiller(etat,
  agent, entree, garde)`, `aig_ecrire` ; utilisateur.vtx : rythmes, decider, rangement, modules (garde 3600 s), sante.

## 0.913 : les tableaux de principal posés d'office
- vtxc128 : Ctx.tab_auto, tab_auto_base ; `tableaux_poses(c)` (avant le corps de principal : les jetons, « tableau NOM [ »
  au premier niveau, NOM toujours suivi de « [ », une seule déclaration) ; la déclaration : un Tableau à l'étage 1
  (base 2^44, pas de 65 536) au lieu de « soit NOM = tableau(N) » ; c.tableaux est rendu tel qu'avant après principal.
- L'essai : le banc officiel et Gergovie 2 de nouveau dedans (le banc à part n'est plus livré ; faire_essai --banc
  reste).

## 0.914 : la division et la racine quaternaires sur les unités du processeur
- forge/x64/qflot.s : macro DIVETAPE (une étape de Knuth D), sous-programme x_div4 (N en r8, r9, rsi, rdi ; d en
  r11:r10 ; le quotient bas dans rdi:rsi ; le reste nul ou pas dans r8 ; rbx, r12 à r15 gardés) ; x_div l'appelle ;
  x_racine : M = H << 104 sur la pile, l'estimation par sqrtsd, deux pas de Newton, RACCARRE (r²) et la correction.
- Vérifié contre l'ancienne qflot.s (/tmp/qflot_ancien.s, assemblée à côté, symboles préfixés) : th.c / th2.c,
  20 millions de paires au hasard, aucun écart. L'assembleur de vtx (forge/assembleur.vtx) les assemble (test_construire).

## 0.915 : les réglages (marche 3)
- runtime_x64 : la déclaration « // réglage taranis.seuil 4096 64 262144 druide | … » ; dans __xk_vg_ouvrir, l'ordonnance
  (« druide ordonnance », « reglage taranis.seuil V ») → @[__xk_s(110)] et @3[16777206] ; `__x_ordonnance_valeur` ; le
  rythme : 13 champs (le seuil appliqué) ; `__x_druide_fiche` (NOM.druide à côté de l'exécutable) et `__x_exe_dossier`
  (le service 38, rang -1 : argv[0] sous Linux) ; la page : « exe ».
- druide/reglages.vtx : `reg_declares` (le runtime et les modules des fiches), `druide_reglages(nemeton, journal,
  muet)` : NOM.reglages (garde, budget, signature, faits, essayes, essai A B DEPUIS : l'empreinte de la dernière ligne
  du rythme au début de l'essai) ; utilisateur.vtx (l'agent « reglages » de l'aiguilleur) ; repondre.vtx « reglages ».
- test_x64 : le rythme a 13 champs.

## 0.916 : le régulateur de l'image
- belenos/regulateur.vtx : `regler_debut(cadence)`, `regler_image(k, d)`, `regler_melange(a, b, r, f)` ; l'état dans
  @2[CU + 3..7] (CU + 2 : les pas du rayon, lus par point_cuit, 0 = 4000). belenos/gergovie2.vtx : 2e argument la
  cadence ; FC = 212 << 24 (la couleur des points lancés) ; deux boucles en segments quand f > 1.
- druide/reglages.vtx : `reg_nom_sain`, `reg_declares_garde` (nemeton/druide.reglages_declares, « cle K » en tête).
- Version 916 (X_VERSION, VERSION_RYTHME, test_x64).

## 0.917 : l'espace (marche 5, la mesure)
- druide/espace.vtx : `es_mesurer(chemin)` → [pages, points, adn, arn, octets] (lu octet par octet, « octets: ») ;
  `es_dossier(dossier, titre, t)` ; `druide_espace(nemeton)` → nemeton/druide.espace. Les cubes de l'utilisateur :
  nemeton + "../cubes/" ; ceux du dossier de vtx : lister_dossier(""). Une page rangée : 1 064 964 octets ; l'ombre :
  36 868 par page. Agent « espace » (utilisateur.vtx, 3600 s) ; parloir « espace » (repondre.vtx).
- Piège : un élément de lister_dossier comparé sans « soit x: texte = … » se compare en nombre (le pointeur).
- Version 917.

## 0.918 : le format creux
- runtime_x64 : `__x_entete` quoi 3/4/5 (VTXCR128 4049353244346438742, VTXAR128 4049353244312884310, VTXOR128
  4049353244547765334) ; `__x_page_creuse(w, a, sens)`, `__x_ombre_creuse`, `__x_ecrire_double` (creux) et
  `__x_ecrire_double_plein` (l'ancien, pour revenir) ; `__x_lire_creuse(c, a, sens)`, `__x_lire_ombre_creuse`,
  `__x_relu_juste` ; `__x_anti`/`__x_anti_brin` lisent droit si @[brouillon + 902] = 1 ; `__x_points` lit le creux ;
  `__x_charger_cube` : un plein relu est récrit creux puis relu (sinon le plein revient).
- druide/espace.vtx : `es_creux`, `es_taille`, `es_poids` ; creux ou plein par cube.
- Version 918.

## 0.919 : le Druide lit le code (marche 4)
- druide/conseiller_yeux.vtx (les jetons et les regards du conseiller) ; druide/conseiller.vtx l'importe ; les mots
  embarqués : outils/druide.sh.
- druide/lecteur.vtx : `lect_taille`, `lect_module(chemin)`, `druide_lire_code(nemeton)` → nemeton/druide.lecture
  (« module CHEMIN EMPREINTE N » puis N lignes « ÉTAT|LIGNE|TEXTE|POTION »). Agent « lecture » (utilisateur.vtx) ;
  parloir « lecture [NOM] » (repondre.vtx).
- Version 919.

## 0.920 : la gravité (Barnes-Hut sur l'arbre linéaire)
- bibliotheque/gravite.vtx : structure Arbre { ordre, codes, deb, fin, enf, nenf, niv, pre, cle, n } ; code_morton,
  cle_case (k << 24 | #RRGGBB masqué), texte_case, gravite_batir, gravite_case, gravite_juger (logique),
  gravite_forces, gravite_directe, gravite_pas. GR_FEUILLE 8, GR_DOUX 1.0.
- exemples/gravite.vtx [N] ; essai section 21 (2000 corps). mesures/barnes_hut : l'épreuve en C.
- Pièges : dico() confond les clés au-delà de 24 bits ; un tableau(n) de flottants vaut « inconnu » partout.
- Version 920.


## 0.921 : les deux pièges corrigés, la gravité en un appel
- vtxc/prelude.vtx : `dico_nombres()`, `dico_nombres_ouvert()` (drapeau 2 dans @3[p + 5] ; `__hache_n` sur 16 octets ;
  `__prise` lit l'occupation dans le tableau q pour un dico de nombres) ; `__tableau_z(n, z)`.
- vtxc128 : `soits_textes` réécrit `soit t: flottant[] = tableau(n)` en `__tableau_z(n, ZÉRO)` ; `prelude_utile` amène
  `__tableau_z` dès que le jeton « tableau » paraît.
- bibliotheque/gravite.vtx : `gravite(…)`, `case_hex(rgb, k)` (un #RRGGBB approfondi en point est replié), `texte_point`.
  Pas dans le prélude : ses paramètres `flottant` y sont refusés à l'appel (à corriger un jour dans conv/le prélude).
- Version 921.

## 0.922 : la gravité dans la langue, l'ombre nulle
- vtxc/prelude.vtx, après le vocabulaire étendu : le bloc « 0.922 : la gravité » écrit comme le vocabulaire
  (flottant_petuar, 1.0Q, __vt_lire/__vt_ecrire) ; ses variantes __mot_f, __mot_s tirées de vtxc/vocabulaire.py
  (variantes()). bibliotheque/gravite.vtx retirée. L'arbre : tableau de 13 tableaux (gravite_arbre).
- L'ombre nulle : depuis_centre(v) = v - 128 ; gravite_centre(x, y, z, n, ax, ay, az, masse).
- vtx128.py : la réécriture de « soit t: flottant[] = tableau(n) » en __tableau_z (comme soits_textes de vtxc128).
- mesures/benchmarks_game/nbody_newton.vtx : Newton mesuré, 10 % plus lent ; essai section 20.
- Version 922.

## 0.923 : le vocabulaire du rendu et de la chimie
- outils/rendu_chimie.py écrit le bloc (après « fin de la gravité ») depuis outils/rendu_chimie.vtx et ses tables
  (ELEMENTS : symbole, masse, Pauling) ; variantes par vocabulaire.variantes(). Relancer après toute retouche.
- exemples/rendu_chimie.vtx (essai section 22) ; forge/test_x64.py : « le rendu et la chimie (0.923) » et « tableau de
  flottants à zéro (0.921) ». docs/vtx-vocabulaire.md : la table des mots.
- Version 923.

## 0.924 : le vivant, la gravité des grands cubes
- outils/vivant.vtx, posé avec le rendu et la chimie par outils/rendu_chimie.py (tables __vi_*).
- La gravité : __gr_arbre(…, nb), __gr_pas(…, nb), __gr_juger(…, nb) ; l'arbre a 14 tableaux (13 : nb) ; les clés des
  grands cubes : (1 << 60) | (nb << 52) | (niveau << 40) | X << 26 | Y << 13 | Z. Les mots *_cote.
- Version 924.

## 0.925 : la salle de peinture, marche 2 (pinceaux et outils)
- gobatix/toile.vtx : toile_profil (TPR, 134 << 24), toile_part, toile_teinte (les outils 7 à 11), toile_coup /
  toile_coup1 (la symétrie), toile_trait (espacement, gigue), toile_degrade ; att_entier, perlin_entier,
  voronoi_entier (Gobatix est en dunon : pas de flottant de 128 bits en code machine). E_DUR 300 … E_DOIGT 311 (les
  places 168 à 173 sont prises par peindre_attente).
- gobatix/coeur.vtx : dessiner_outils2 (deux colonnes), reglages_toile (cmd 208 à 210 glissés, 180 à 186, 187, 188),
  essai_outils_toile (travail/toile-salle.png). tests/test_gobatix.py attend la ligne « les outils de la toile ».
- Suite : marche 3 (sélections, masques, geler, texte), puis 1, puis 4.
- Version 925.

## 0.926 : le flottant de 128 bits sous dunon, pointes et motifs, l'essai allégé
- vtxc128 : x_signature_128 ; c.x_w = 1 avant fonction_code quand un mot gardé a un flottant_petuar, un entier_128 ou
  un point dans sa signature (« dunon; »). Le prélude : __vt_lire, __vt_ecrire selon nb_bits(0 - 1).
- Le vocabulaire : attenuation_entier, bruit_perlin_entier, bruit_voronoi_entier (outils/rendu_chimie.vtx).
- gobatix/toile.vtx : toile_pointe (formes 8 à 15), E_GRAIN 313 ; coeur.vtx : la rangée « Pointes et motifs ».
- L'essai : sections 13 à 18 remplacées par la forge de gergovie2.exe et taranis_fenetre.exe (raccourcis).
- Version 926.

## 0.927 : la maison de Gobatix (trois salles, le bandeau du Druide de séance, la boussole du cube)
- gobatix/maison.vtx (neuf) : la Forge, l'Atelier, le Chaudron (E_SALLE 0, 1, 2 ; commandes 170, 171, 174) ; l'outil de
  la Forge gardé (E_OUTF 320). Le Druide de séance (E 321 à 329) : druide_image (chaque image rendue pendant le geste),
  druide_pas (chaque pas du pinceau), druide_vue (la finesse : 2 ou 4), etat_vue, etat_pas (Belnap), druide_conseil ;
  budgets 33 ms et 16 ms ; trois changements en 4 s : il hésite (variable) et garde la finesse 6 s. Rien au nemeton.
- La boussole : boussole_texte (#RRGGBB, la fréquence, la place depuis le centre du modèle, ou l'ombre nulle).
- Le Chaudron : les matériaux, Brillance et Métal (panneaux repliables 160 à 163, E_PLI 330), les métaux (256 à 266,
  metal_f0), le feu (corps_noir, 211, E_FEU 335), les potions (280 à 299, jouées et jugées dans la boucle), la taille
  du pinceau (212, dans la barre du haut).
- Sucellos : su_belnap, su_c_belnap (C_FAUX, C_VARIABLE), su_onglet, su_panneau.
- L'essai de Gobatix : « la maison : … » et travail/maison-forge.png, maison-atelier.png, maison-chaudron.png.
- Version 927.

## 0.928 : le Chaudron professionnel, les exports, cinq pointes, l'essai sans Gergovie 2 ni Taranis
- L'essai : plus de tests de Gergovie 2, de la toile de Taranis, du pont natif ni de la sonde (demande du créateur) ;
  gergovie2.exe et taranis_fenetre.exe sont forgés en silence pour leurs raccourcis. tests/test_gobatix.py ne joue
  plus Gergovie 2.
- Le Chaudron : le présentoir (gobatix/maison.vtx : une sphère et un cube de la matière, en entiers, quatre
  échantillons par point, en bandes, sans tas ; refait quand la signature de la matière change, E_PRSIG 336, PRS
  31900000) ; les panneaux Matériaux, Surface (couleur de base, rugosité, métallique, hauteur du relief), Métaux purs,
  Température de couleur (commandes 190 à 193 ; la rugosité 213 ; la bande FEUX 31940000, calculée une fois). Les
  potions ne sont plus dans le Chaudron (le bouton Druide les joue toujours).
- gobatix/exports.vtx (neuf) : JPEG de base (DCT en entiers, tables de la norme, qualité 92), glTF binaire .glb, STL
  binaire, PLY ; f32_bits écrit les bits d'un flottant de 32 bits d'un fichier depuis une fraction d'entiers. Le
  bouton « Exporter » (105) ouvre le menu (115 à 119, E_EXPO 337 ; la boucle : E + 61 = 2, E + 62 le format).
- La toile : pointes Griffe, Cheveux, Paille, Cuir, Tissu (formes 16 à 20, NFORMES2 21), deux rangées d'aperçus.
- Version 928.

## 0.929 : la toile de 1K, 2K, 4K
- gobatix/toile.vtx : le côté est une valeur (tw(), E_TW 345 : 512 pour l'essai, 2048 au départ, 1024/2048/4096 par
  les boutons 195 à 197, l'image refaite à la nouvelle taille) ; la vue : E_TZ 347 (points de la vue par point de la
  toile, en 1/256), E_TOX 348-349 (le coin, en 1/256) ; toile_x, toile_y, toile_zoom (la molette), toile_glisser (le
  bouton du milieu ou de droite), toile_montrer (le morceau refait après un coup), dessiner_toile_k (un échantillon
  pendant que la vue bouge, quatre sur quatre au calme : E_TGROS 352).
- Annuler par tuiles de 64 x 64 : TU (cubes 131-132) et TR (136-137), 8 188 tuiles chacune, 16 gestes ; TFL, TFE
  (31980000, 31985000) ; toile_point garde la tuile au premier point touché du geste ; toile_sauver_tout avant le
  dégradé et Effacer ; toile_avant (le tampon).
- Le rayon de la toile (1 à 500 points) et celui de la sculpture s'échangent en changeant de salle (E_RAYS 346).
- Le .toile garde son côté (512 à 4096). Le JPEG : la DCT pliée, sur tous les cœurs, par bandes de 16 rangées de blocs
  (JCF, JTM : cubes 138, 139). Le menu des exports : OBJ, STL d'abord.
- Version 929.

## 0.930 : Gobatix 0.10 (la sélection, le pointeur sur la peau), livré seul
- gobatix/selection.vtx (neuf) : projeter, sel_fenetre, sel_objet, bloc_sous, sel_offset, sel_deplacer (annulable,
  blocs entiers quand le pas tombe juste), remplir_objet, pointeur_peau, la sélection de la toile (dans_tsel,
  tsel_poser, tsel_vider, tsel_deplacer, tsel_dessiner) ; E 360 à 390 ; cubes 141 à 149.
- La Forge : outils 11 à 14 (commandes 11 à 14), deux colonnes ; la toile : outils 12 et 13 (NOUT2 13). La boucle :
  tenu 7 (rectangle du modèle), 8 (déplacer le modèle), 9 (rectangle de la toile), 10 (déplacer la toile) ; Échap,
  Suppr (127, 8).
- Livraison : lugus forger gobatix/gobatix.vtx --x64-windows --seul -o gobatix.exe, avec gobatix/recettes.

## 0.931 : Gobatix 0.11 (le plantage des pointes, le .gob enrichi)
- nom_forme(k) rend le nom d'une pointe pour k >= 6 ; la forme s'échange avec la salle (E_FORMES 391), comme le rayon.
- Le format d'export : E_EXFMT 392 (il écrasait E + 62, le matériau choisi).
- Le .gob : après la peau, des sections (nom de 4 lettres, longueur de 8 octets) : MATI, VUEC, TOIL (le côté, puis des
  suites), FINS ; gob_sections_ecrire, gob_sections_lire (gobatix/exports.vtx).

## 0.932 : forger pour l'autre système, Sucellos lit les toiles
- vtxc/vtxc128.vtx : forger_pilote_pour(prog, exe, cible) ; « forger … --windows » ou « --linux » (c.x64 = cible).
  Gobatix pour Windows : /tmp/vtxn forger gobatix/gobatix.vtx -o gobatix.exe --windows (identique au détour par Lugus).
- sucellos/sucellos.vtx : su_image_charger(nom, adr) (le format .toile), su_image (un morceau, le magenta #FF00FF
  transparent), su_image_taille (mise à la taille), su_largeur_ecran, su_hauteur_ecran.
- Version 932.

## 0.933 à 0.938
- Le détail est au carnet (`docs/vtx-carnet.md`) et dans la référence (`docs/vtx-langage.md`, sections 15 à 20) : les tableaux de
  structures, les énumérations, le relatif, les tableaux de tableaux, les constantes tableaux, les lignes d'un programme à
  modules, la preuve d'une mort.

## 0.939 : l'outil vtx, un programme est aussi un module, l'ADN sans Rust
- `vtxc/vtx.vtx` (neuf) : l'outil. `importer "vtxc128.vtx" comme vtxc; importer "../chimie/adn_lecteur.vtx" comme adn; importer
  "../lugus/lugus.vtx";` ; SIGNATURE_COMPILATEUR (écrite par `vtxc/signature_vtx.py` ou `vtx signer`) ; le texte d'Ogmios à la
  fin (`vtxc/ogmios_embarque.py`). Pour les essais : `python3 tests/outil.py` le forge et le garde.
- `vtxc/vtxc128.vtx` : `retirer_principaux`, `texte_assemble`, `charger_lignes`, `compilation_*`, `tas_de` (le champ `tas` d'une
  Struct), `K_MODULES` ; TAS_DEBUT 1073741824 (le cube 64 de l'étage 3), le pointeur au cube 2999, l'écoute au cube 2998 ; le
  service 29 (choisir un cube par son chemin) en code machine. vtx128.py suit les mêmes règles.
- `chimie/adn_lecteur.vtx` (la bibliothèque, tirée de `chimie/adn.vtx`, qui reste un programme) ; introns `assemble` et `sceau`
  (`docs/vtx-reactions.md`, section 121). L'étage 2 : l'ADN de 0 à 202 millions, l'outil au cube 2500, la machine des mots aux
  cubes 3000 et suivants.
- `lugus/lugus.vtx` : `lg_neuve`, `lg_entrer`, `lg_monde(k)` (les fichiers, les arguments à partir du k-ième).
- `forge/construire.vtx` : refait `vtxc/vtx.vtx` et la signature ; `le_pont` (forge/vtxc128.vtx) pour un père d'avant la 0.939.
- Ne pas employer dans vtxc128.vtx, vtx.vtx, adn_lecteur.vtx, lugus.vtx, construire.vtx une nouveauté du langage de la version
  qu'on écrit : le père les compile.
- `outils/renouveler.sh` : vtxc128.mots, la signature, vtx64, cargo build. `outils/lecteur.sh` : le lecteur embarqué dans lugus.
- Tests : `test_programme_module.py`, `test_outil_vtx.py`. L'exécutable Windows s'essaie sous Wine avec un environnement vide
  (`env -i HOME=… PATH=/usr/bin:/bin /usr/lib/wine/wine64 vtx.exe …`).
- Version 939.

## 0.940 : les souvenirs, les épreuves, « pourquoi », la patrouille ; les types de tout ce qui se montre et se prend
- `vtxc/pourquoi.vtx`, `vtxc/epreuves.vtx` (neufs, importés par l'outil) ; introns `epigenome` et `epreuves`
  (`docs/vtx-reactions.md`, section 122). `SOUVENIRS_DEBUT` 17825792 (@3[#1100000]), après les copies des cumulés.
- La patrouille, dans `vtxc128.vtx` : `x_temoin`, `x_relire`, `x_routine_relire`, `x_sceau`. La récursion : `recursives`,
  `x_borner_pile` (PILE_FOND 0x7FBF dans les autres machines).
- La portée : `portees` réécrit les jetons (« x·2 ») avant l'analyse, dans les deux compilateurs ; `nom_ecrit` rend « x ».
- Montrer : `tab_montre`, `montrer` (typer_textes) choisissent la fonction du prélude (`__ecrire_tab_*`) ; pour une structure ou une
  énumération, `fonction_montre` et `fonction_enum` écrivent la fonction à la fin de typer_textes (« __texte_st_NOM »,
  « __texte_ts_NOM », « __nom_NOM »), seulement si elle sert. `type_ref`, `type_champ` : la structure d'une expression.
  `tabe`, `tabe_r`, `tabe_champs` : ce qui est écrit `entier[]` (un entier dans les mots).
- Les boîtes des fonctions sans nom gardent le nom de leur variable (« d·x », `bn` et `bx` d'un Noeud). `typer_relatifs` et
  `typer_textes` les ouvrent (`sortir_des_boites`), typent, puis les referment (`rentrer_dans_les_boites`) ; l'ordre des
  fonctions : celle qui entoure avant celles qu'elle écrit (`fonctions_dans_l_ordre`).
- Les fonctions en valeur : `resoudre_valeurs` passe avant `typer_relatifs`, qui donne leur type aux variables (`sig_de` ;
  `sig_donnee` et `sig_cible` dans vtxc128) ; `rendu(h)` : le type que rend un appel par valeur. `appels_de_valeurs` : une fonction
  sans nom appelle une fonction que tient une variable d'autour. `__lire_sig:`, `__ranger_sig:` : sa place dans une boîte.
- Une passe qui refait l'arbre avant typer_textes (vtx128.py) rend un `EnumNombre` tel quel, sinon Outil.x perd son nom.
- Tests : `test_epreuves`, `test_patrouille_x64`, `test_portee`, `test_recursion`, `test_montrer`, `test_sans_nom`,
  `test_fonctions_valeurs`.
- Version 940.

## 0.947 : la largeur des tableaux de flottants, le tas d'un seul tenant
- `vtx128.py`, `typer_textes` (les mêmes noms dans `vtxc128.vtx`) : un `flottant[]` est « F », un `flottant_64[]` « A:f », un `flottant_32[]` « A:s »
  (`tab_flottant`, `case_flottante`). `nombre_libre` : un nombre écrit sans lettre ; `a_sa_largeur` : il prend la largeur de sa place ;
  `largeur_souple` : `soit s = 0.0;`, `[0.0; n]` ; `ranger_flottant` refuse de couper. Le doute (`doute_`, `permis_`, `saute_`) : un type trouvé
  alors qu'un autre n'est pas encore connu n'est pas retenu ; on y revient quand tout le reste est su.
- `commun_neuf` : ce que range un tableau neuf, sans ce qui se calcule de lui. `poser_tableaux`, `poses_a_risque` : les « tableau t[N]; » de
  principal posés après le typage, à l'étage 1 (2^44 et au-dessus), seulement des nombres ; `__borne_n(i, N, lieu)` les vérifie.
- `Signe`, `rendre_signe` : `typer_relatifs` signe « abs(x) < y » ; si x est un flottant, `typer_textes` rend l'opérateur.
- Le code machine : `forge/x64/tas.s` (recopié par `recopier.py`, ou par `forge/construire.vtx` sans Python). `X_TAS_…` : le cube 0 de l'étage 3 à
  une place fixe, 16 octets par mot, ses brins derrière ; les pages déjà trouvées des autres cubes de cet étage (`VUES`). `R_PAGE` rend une
  page du tas sans la table ; ses brins ne sont pas derrière elle (`R_BRINS`). `x_case` reconnaît `t[i]`, `x_case_code` l'écrit sur place.
- `x_deballable` : une case, un champ, dans un calcul de flottants. `x_adresses_longues` : les tableaux serrés restent permis tant que le
  programme n'écrit pas lui-même une adresse longue de l'étage 1 ou 2.
- Les erreurs sans adresse de retour n'ont pas de ligne : un chemin froid finit par un appel (`x_call`), pas par un saut.
- Version 947.

## 0.948 : le signe d'un entier qui devient flottant ; plus de nombres de 32 bits
- Un entier devient flottant par `ITOFS` partout (avant : `ITOF`, sans signe) : `conv`, `expr_x`, les conversions de `vtx128.py`, les mêmes
  endroits de `vtxc128.vtx`, `forge/forge128.py`. Seul `entier_64` (la lettre `l`) garde `ITOF`, sauf avec `dunon;`.
- `flottant_signe` : un relatif à côté d'un flottant ; l'opérateur redevient celui du flottant. `maths_d_un_entier` : `racine(9)` devient
  `racine(flottant(9))`.
- Retirés : les types `i` et `s`, les nœuds `inombre` et `snombre` (`N_INOMBRE`, `N_SNOMBRE`), leurs suffixes (`5S`, `1.5S` : refusés par le
  lexeur, `plus_de_32`), 168 fonctions du prélude (`__…_i`, `__…_s`), les routines Q32 (`forge/x64/qflot.s`, 37 entrées), la largeur
  w = 2 et VFADD, VFSUB, VFMUL, VFDIV (85 à 88) de Lugus : `spu128.py`, `spu128.rs`, `natif128.rs`, `qflot128.rs`, `lugus/lugus.vtx`,
  `gobannos/flottants.vtx`. Le corpus de Lugus est refait (`spu128/test_lugus.py --corpus`).
- `A_NAITRE` (« ° » ; `T_ANAITRE`) : la lettre d'un flottant dont la largeur n'est pas encore connue (avant, `largeur_souple` empruntait
  `s`). Pas « ? » : c'est déjà « on ne sait pas » pour ce que range un dictionnaire.
- Gardés, parce que ce ne sont pas des nombres de 32 bits du langage : `binaire32`, `quaternaire32` (32 logiques dans un mot), `point32`, les
  quatre voies d'un point, et ce que les autres écrivent en 32 bits (fichiers, x86, SPIR-V, la moitié basse d'une boucle sur la carte).
- Restent au dépôt, jamais livrés : Senos (SPU-32, `vtxc/vtxc.vtx`, le Rust de `main.rs`) et l'ancien compilateur de Dunon
  (`vtxc64.vtx`, qui connaît encore `entier_32`). Des essais de la machine Rust s'en servent. À retirer avec le grand ménage de la 1.0.
- Version 948.

## 0.949 : un entier compte son signe ; « hex; »
- `SigneDoux` (vtx128.py), `expl == 2` (vtxc128.vtx) : la marque d'un `<`, `/`, `min`… qu'on n'a pas écrit signé. `typer_relatifs` la pose,
  `typer_textes` la lit comme l'opérateur écrit (un texte, un flottant, un entier_64 gardent le leur), `signer_doux` la signe quand tous les
  types sont trouvés, `rendre_doux` (le générateur, types des variables connus) la rend à qui n'a pas de signe.
- `variables_sures`, `bits_surs` : une variable dont toutes les valeurs sont prouvées positives, et sur combien de bits ; l'opérateur sans
  signe reste alors, au mot près.
- `rendre_doux` garde l'identité des corps partagés (les segments d'une boucle : `locales` les reconnaît à leur `id`).
- `hex;` : `HEXAS` (les numéros de fichier, `lieu_mot(l) >> 16`), `en_hexa(l)` ; en vtx `f.hexa`, calculé avant que le prélude soit lu.
- La forge Python a son propre chemin (`compiler_arbre`) : toute passe ajoutée à `_compiler` doit y être ajoutée. Il y manquait
  `typer_relatifs`, `signer_doux`, `poser_lieux`.
- `SEULS_SUR_LEUR_LIGNE` : `dunon`, `hex`, `tracer`… se lisent aussi sans « ; », seuls sur leur ligne.
- `vtxc/ogmios_embarque.py` recopie des modules dans un seul texte : leurs `hex;` s'en vont (un seul, en tête).
- Tests : `tests/ecriture/signe*.vtx`, `refus_hex`, `tests/phrases/directive*.vtx`, « le signe des entiers » dans `forge/test_forge128.py`,
  les 300 cas signés de `tests/test_vtx128.py`.
- Version 949.

## 0.950 : les erreurs en quatre valeurs
- `ETAT_SU` (@3[16777212]) : l'état du calcul demandé en cours ; `__su_debut` le met à vrai, `__su_dire(k)` retient le premier doute,
  `__su_fin` le passe à `ETAT_RESULTAT` (@3[16777210]) et rend l'état d'autour : une demande dans une demande ne la gêne pas.
- `Demande` (vtx128.py), `su`, `su_une`, `su_plein`, `su_garder` (vtxc128.vtx) réécrivent l'expression demandée : `t[i]` devient `__case_s`,
  `a / b` : `a / __div_s(b)`, `nombre` : `__nombre_s`, `p.x` : `__ref_s(p).x` (nul : une zone de zéros), `f(x)` : `f·su(x)` si x peut manquer.
  `__doute(v)` devient, le type trouvé, `__su_x`, `__su_f`, `__su_q`, `__su_r` ; `__doute_seul` : rien ne peut manquer (refusé).
- `__ou_sinon(E, v)` : v ne se calcule que s'il coûte et s'il sert (`paresseux`), dans les mots, le code machine et les deux forges.
- Sans question : `__diviseur(b, lieu)` (posé par `rendre_doux`), `__rempli`, `__nombre_a` ; services 54, 55, 56. Pas dans un fichier en `hex;`.
  Sur la carte graphique : `tk_diviseur_nul` (vtxc128.vtx), `diviseur_nul` (taranis/noyau_vtx.py) lèvent le drapeau 3 ; la boucle est rejouée par le
  processeur (promise : la machine s'arrête en le disant) ; à droite d'un `&&` ou d'un `||`, que la carte calcule toujours, `sous` dit si la
  division compte. Pour l'ADN, ces services ne touchent rien (arrêter la machine n'est pas lire la mémoire).
- `rendre_corps` (vtxc128.vtx) : la passe des signes ne dit pas d'erreur ; chacune se dit à sa place, dans l'ordre des lignes.
- `mal_place` regarde les deux côtés de `sinon`.
- Tests : `tests/test_manques.py`, `tests/ecriture/manques*.vtx`, `refus_sinon_*`, `tests/phrases/manques.vtx`.
- Version 950.

## 0.951 : la vitesse : l'ARN d'un moment, les petits objets, le tri par casiers, les divisions
- **L'ARN d'un moment** (`x_moment`, `x_retient`, `x_nombre_certain`, `x_nom_avant`, `x_moment_debut`, `x_moment_tour`, vtxc128.vtx) : une boucle dont
  aucun tour ne garde ce qu'il prend rend tout à la fin du tour (le haut du tas, @3[14680056], redescend ; les ramassages, @3[14680254], n'ont
  pas bougé). La liste des mots du prélude permis est écrite (`x_mot_net`, `x_mot_alloue`, `x_mot_nombre`) : un mot neuf du prélude n'y est pas, donc
  il l'interdit ; l'ajouter s'il ne garde rien. Un tour où un bloc est rendu un à un (`liberer`, compté en @3[14680149]) ne redescend pas le
  haut du tas : ce bloc est dans la liste des blocs libres.
- Corrigé (faux depuis la 0.859l, en code machine de 128 bits) : un tableau de quits ou de logiques de plus de 64 mots (4096 cases) devenait une zone de
  huit bits par mot (`rs_zone_rangee` : le mot entier), et la recopie des arguments d'un compte (`x_elargir`) oubliait la zone. Les petites tables, zones
  à leur tour, l'ont fait voir. `tests/test_rangees128.py` joue maintenant le code machine. `x_nom_avant` : un nom lu avant son `soit` dans le tour garde la valeur du tour d'avant.
- **Les petits objets** : `x_place_du_tas` (le tas d'un seul tenant), champs lus et écrits sur place (froid, sortes 15 et 16), `x_neuf` / `x_neufs` (une
  routine par taille), `x_nouveau`.
- **Les divisions** : `x_inverse`, `x_diviseur_ecrit`, `x_diviser_par` (Granlund et Montgomery), froid sorte 14 ; R_DIVU / R_DIVS : une division
  de 32 ou 64 bits quand elle suffit.
- **Les petits tableaux posés** (moins de 64 mots) : des zones serrées, en code machine seulement (`rs_planifier_zones`).
- **Le tri** : `__cle_casier`, `__casiers` (prelude.vtx).
- **Les fils** : `x_fil_sur2` refuse le partage dès que le corps prend dans le tas (`nouveau`, `liberer`, un objet).
- **Les fichiers** : `io_doubler` (forge/x64/fichiers.s) : le tampon d'écriture part de 4 Mo et double ; il s'arrêtait à 64 Mo en perdant la suite.
- Essayé et retiré : une table des places des pages (au lieu du cache de 1 024 pages) : la compilation de Gobatix passait de 2,5 à 2,9 s.
- Tests : `tests/test_petits_objets.py` (des objets au hasard contre la machine Rust, 86 848 divisions et 60 tris contre Python).
- Version 951.

## 0.952 : le grand tas
- **Deux fenêtres** (forge/x64/tas.s) : l'étage 3 posé dans la mémoire du processeur à 16 fois l'adresse : les cubes 64 à 127 (le tas du prélude, de
  0x400000000 à 0x800000000), les cubes 128 à 159 (celui du compilateur). Leurs brins, un octet par mot : au bit 33 et au bit 32 de la place dans la
  fenêtre. Le système réserve au premier besoin (R_RESERVER : mmap PROT_NONE, VirtualAlloc MEM_RESERVE ; de moins en moins grand s'il refuse) et donne
  à mesure (R_DONNER : mprotect, MEM_COMMIT). `X_TAS_LIM`, `X_TAS_LIM + 16` : les mots présents de chaque fenêtre. Au-delà : les pages, comme avant.
  R_TAILLE dit la mémoire de la machine (sysinfo ; GlobalMemoryStatusEx, place 97 des imports) : une fenêtre n'en prend pas plus de la moitié. `page` ne prend
  pour ces fenêtres que les clés de l'étage 3 (les cubes 64 à 159 des étages 1 et 2 sont au programme).
- **Le service 57** (R_GRANDIR) : la mémoire jusqu'à une place de l'étage 3 ; 1, ou 0. Dans les autres machines, il rend 1. **Le service 26** : la longueur
  est maintenant au-dessus de 32 bits (avant : 24).
- **Le service 58** (R_RAMASSER, `ramasser` dans tas.s) : le ramasse-miettes en code machine ; le même travail que `ramasser` du prélude, que les
  autres machines jouent toujours (`__service(58, …)` y rend 0). Ses tables (un bit par mot : où commence un bloc, lesquels vivent) et la pile de ce
  qui reste à suivre se posent au-dessus du sommet du tas. S'il change, les deux changent.
- **Le prélude** : `nouveau`, `__tas_grandir`, `__tas_a_un_bloc`, `ramasser` ; la limite du tas : @3[14680147]. Les places se masquent sur 48 bits
  (`& 281474976710655`), plus sur 24. Les mots de contrôle (14680056…) restent au cube 0, lus à une adresse fixe.
- **vtxc128.vtx** : `x_place_du_tas` (une référence, sur place), `x_tas3` (les fonctions du compilateur regardent la seconde fenêtre), `x_des_adn` (un programme
  qui ne marque jamais rien n'a pas à regarder les brins), `@[adresse]` sur place (froid, sortes 18, 19, 20). Le compilateur : `nouveau`, `tas_grandir`,
  TAS_LIBRE.
- **La recopie de tas.s** (recopier.py, construire.vtx) reconnaît les adresses fixes à leur valeur (0x7A5… à 0x7AF…) : quatre octets qui chevauchent un appel
  ou un saut lointain ne comptent plus (l'un d'eux ressemblait à une adresse, et le code était faux).
- Près de la limite, `__tas_grandir` demande la moitié de ce qui reste, puis la moitié encore : on ne ramasse pas les miettes à chaque bloc.
- Un vtx d'avant ne forge pas la 0.952 (il ne connaît pas le service 57) : dans `essai-….bat`, la graine du paquet prend la suite, comme à la 0.949. À la
  main : une première forge où `__service(57, but)` de `tas_grandir` est remplacé par 1.
- Tests : `tests/test_grand_tas.py`.
- Version 952.

## 0.953 : les flottants de 64 bits dans les registres, les vues des tableaux
- **x_quat_op** (vtxc128.vtx) remplace les morceaux de `enligne.s` et les routines `f_add_d`… de `qflot.s` (retirés). Une valeur est un double exact de la
  grille. M = le signe et la puissance de 4 qui suit |s| : `(s + 1 cran) & 0xFFE0… | 1 cran` ; son dernier bit est le dernier quit du résultat.
  Produit : `fma(a, b, M) - M` (un seul arrondi). Somme : s, son erreur exacte (Knuth), `M + s`, ce que M a coupé, plus l'erreur, moins M.
  Division et racine : le reste exact (FMA), ramené à la taille d'une erreur par une puissance de 2 tirée du diviseur : il ne sert qu'à départager une
  égalité. (La constante de la racine finit par un 1 : la racine de 4^k - 1 unité tombe à mi-chemin, et son reste était trop petit pour compter.)
- **Un cumul** (`v = v + …`, `t[i] = t[i] + …`) : si a se pose sans reste sur la grille du résultat, `(M + a) + b - M` suffit ; sinon la somme ordinaire, à part.
- **La zone** : exposant du double de 128 à 1919 (`x_quat_zone`, trois instructions). Dehors, et pour un zéro : `x_quat_froid` (sortes 21 à 25) ; NaN : le
  calcul ordinaire refait l'expression, comme avant.
- **x_fd(c, e, t, r)** : e dans le registre r ; xmm0 à xmm5 pour le calcul, les autres places gardées (`x_place`), pas plus qu'il n'en faut
  (`x_places_max`) ; à défaut, la pile. `racine(…)` et `flottant_64(entier)` se déballent.
- **Une feuille qui appelle** (`x_feuille_appel`) : calculée une fois, d'abord, gardée dans le cadre (`x_sortir`, `x_tmp_de` ; X_TMAX places) avec les
  lectures de la mémoire qui la précèdent ; les deux chemins la relisent.
- **Une ombre seule** (`x_ombre_seule`) : une variable qui ne se lit que dans des calculs déballés (`x_lue_seule`) ne se remballe plus ; ses bits ne valent
  que si son double est un NaN ; le calcul ordinaire les refait d'abord (`x_ombres_rendre`).
- **Les vues** (`x_vues_de`, `x_vue_case`, `x_vue_prendre`) : dans la boucle calme la plus large (`x_calme_un`), deux places du cadre par tableau : sa taille
  (0 : pas encore vue) et l'adresse de sa première case. Une fonction est calme si elle n'écrit que des cases (`Fonction.x_repos`). Un programme
  qui fixe de l'ADN garde l'ancien chemin pour ses écritures.
- **Une petite fonction recopiée** (`xe_preparer`, `xe_recopier`) : comme `el_preparer` et `recopier` pour les mots de Lugus, avec les nombres à virgule ;
  le corps de la fonction qui appelle est changé juste avant d'écrire son code machine ; les mots, eux, ne bougent pas.
- Tests : `tests/test_virgule.py` (contre les fractions exactes de `spu64/qflot.py`, puis la machine Rust), `tests/test_vues.py`.
- Version 953.

## 0.954 : le Druide partage le travail (les boucles sur tous les cœurs)
- **La preuve** (`x_part`, vtxc128.vtx) : une boucle `pour` de pas 1, bornes fixes (`x_part_fixe`), calme (`x_calme_un`) ; son corps relu (`x_part_corps`) : des
  écritures dans des cases de tableaux nommés, des étages 1 et 2 (`@1`, `@2`) ou des régions (`@zN`) ; ses fonctions ne font que lire (`x_part_lecteur`,
  `Fonction.x_lecteur`, `x_lit_et`). Un tableau écrit : toutes ses lectures et écritures ont la même **forme** (`x_part_forme`) : i, i + fixe, (…) * k + r avec
  r < k (`x_part_reste`), un nombre de plus. Ses variables : posées avant d'être lues, et mortes après la boucle (`x_part_avant`) ; sinon une somme
  (`x_part_cumuls`) ou un extrême (`x_part_extremes`). La raison d'un refus : `x_part_non`, `c.x_part_l` (cinq nombres par boucle : `vtx druide`).
- **En marche** (`x_part_ecrire`) : deux variables cachées, `__x_d` et `__x_f` (le début et la fin d'un lot) ; le corps n'est écrit qu'une fois, un sous-programme
  (« lot »). Regardé d'abord : les bornes sous 2^31, assez de tours, pas déjà dans un fil (XB_FILS), chaque k entre 1 et 2^31, chaque tableau écrit différent des
  autres (la même poignée : tout seul). Puis R_AVIS (rend combien de tours jouer seul ; 0 : l'équipe), la fiche de la boucle (X_PART_LIEUX : tours, cycles, état,
  compte), R_JUGE. Les sommes des fils : X_PART_SOMMES (`lock xadd`) ; leurs extrêmes : X_PART_EXT, repris par le fil principal avec le même « si ».
- **L'équipe** : io_compagnons (fichiers.s) : un fil par cœur moins un ; le fil principal joue des lots aussi. R_PAGE : `x_si_principal` (il garde sa
  dernière page à lui, pas au haut d'une pile de fil).
- **L'erreur du premier lot** : io_part note le lot de chaque fil (la zone des fils + 33280) ; io_tour, au début de chaque message d'erreur : plus de lots, on
  attend ceux d'avant, et le plus petit lot fautif parle. (Les boucles « en bandes » coupées en lots aussi.)
- **L'ARN** : `partager NOM|* 0|2`, `dire` (le relevé code.xd, même par l'outil).
- Pas partagées : une somme à virgule, une boucle qui prend dans le tas, un étage relu du disque ou de la carte (x_disque, x_taranis), `est_le_compilateur`.
- `vtx druide` : vtx.vtx (`druide_dit`), druide/voir.vtx (les yeux du conseiller).
- Tests : `tests/test_partage.py`.
- Version 954.

## 0.955 : le cube va plus vite, vtx se compile plus légèrement
- **Hors de la boucle** (`x_sortir_boucles`, vtxc128.vtx, dans la préparation du code machine) : une expression entière sans division, sans appel, dont aucune variable n'est posée dans
  la boucle, et qui coûte (`x_sort_cout`) : une variable cachée `__x_i0…` posée avant (X_SMAX 24 par fonction). Les mots de Lugus ne changent pas.
- **La page gardée** (`x_pages_de`, `x_page`, `x_page_case`, `x_page_prendre`) : à côté des vues des tableaux, dans les mêmes places du cadre (X_VMAX 8 en tout) : le
  numéro de page (-1 : aucune) et sa place. Le nom d'une page gardée : l'étage et la partie écrite de l'adresse (`x_page_base`, au-dessus de 24 bits). Froid 29 :
  la table des pages, puis R_PAGE. Pas avec des cubes sur le disque ou sur la carte (x_disque, x_taranis), ni une écriture dans un programme à mots ADN.
- **Le bas d'un calcul** (`x_bas`, `x_bas_sait`, `x_plie`) : d, le nombre de bits bas qui comptent (48 pour une adresse, ceux du masque sinon) ; `>> k` permis si
  d + k <= 64. Appelé par x_page_case et par `&` avec un nombre écrit (x2_bin).
- **Le compilateur** : `liste()` commence à 8 places ; `grandir` reprend les blocs rendus, par taille (PLACES) ; vidé dans `compilation_rendre`.
- **La fenêtre** (fichiers.s) : W_BREF (les boutons appuyés pas encore vus), W_LU (vus depuis l'image montrée) ; service 46 avec 0 ; ConfigureNotify sous Linux.
- Tests : `tests/test_calme.py` ; `tests/test_vues.py` et `tests/test_partage.py` y passent aussi.
- Version 955.

## 0.956 : Sucellos 1.0, Ogmios 1.0, les modules partagés
- **Les modules** : `resoudre_carte` (vtx128.py) et la suite des `importer` (vtxc128.vtx) : un module dont (fichier, chaîne de noms) est déjà vu dans un module autour
  est partagé. Limite : il faut l'avoir importé plus haut, sous le même nom ; sinon deux copies (et deux `region` au même endroit : refusé).
- **`\r`**, et l'erreur « signe inconnu après « \ » » (`echappe_en`).
- **La fenêtre** (fichiers.s) : service 46 avec 1 (les touches qui accompagnent), 46 avec 2 (rester), 59 et 60 (le presse-papiers ; user32 et kernel32, groupes 8 et
  9 de l'IAT, X_NIAT 109). Sous Linux : pas de presse-papiers (-1).
- **Les livres** : vtx.vtx porte Ogmios, Sucellos, Lugus et les dix exemples (`livre(k)`, `livre_nom(k)`) ; écrits par `vtxc/ogmios_embarque.py` et par
  forge/construire.vtx (`livres()`) : la même liste dans les deux. `texte_ogmios` n'est plus.
- **Ogmios** (`ogmios/`) : ogmios.vtx (l'atelier), marche.vtx (ce qui se fait à côté : chaque travail a ses fichiers dans un dossier temporaire à lui), pas.vtx,
  paillasse.vtx (`pieces_de` : les instructions d'une ligne ; `deplier`), atomes.vtx (`tous`), fischer.vtx (le fil, la masse, la signature, la colonne : les masses
  partagées par `masses_connues`, mesurées sur le dépôt), cube.vtx, chat.vtx. L'ancien Ogmios (0.6, un seul fichier et police.vtx) est retiré.
- **La marge** (page.vtx : `poser_signes`, Ruban, Signe) : Ogmios y met les atomes (`signer`), et éclaire l'instruction de la case choisie (`eclairer`, p.ecl_*).
- **La gravure** (`sucellos/gravure.vtx`, écrite par un brouillon Python : les traits de chaque lettre en demi-cases, deux signes par point) : `poser_`, `ogham`, `entaille`.
- **Un champ nommé `q`** : `v.q` est le champ ; `v.q(k)` reste le quit k (les deux compilateurs).
- **`vtx mots`** montre les vrais mots de l'ADN (la partition comprise : avant, un programme à accords en montrait d'autres).
- **Jouer sans fenêtre** : `ogmios_vtx FICHIER VTX --gestes SCENARIO` ; `tests/atelier.py` s'en sert.
- Ce que cet essai a trouvé : « echo fini %errorlevel%> f » sous Windows écrit dans le canal 0 (la redirection vient maintenant devant) ; une feuille enregistrée
  pendant un travail n'était jamais relue ; la page perdait le clavier quand la fenêtre changeait de taille.
- **À surveiller** : le 27 décembre à 5 h 11, un Ogmios joué sans fenêtre ne s'est pas fini (200 s), une fois ; jamais revu en 525 tours, chargés ou non, ni l'équipe de
  fils mise à l'épreuve seule (135 tours).
- **Lacunes du langage vues en écrivant** : `si … { } sinon { }` comme valeur dans l'en-tête d'un `pour` ou au milieu d'un calcul (« expression attendue ») ;
  `x sinon 0 == y` se lit `x sinon (0 == y)` ; un module partagé seulement s'il a été importé plus haut.
- Tests : `tests/test_ogmios.py`, `tests/test_sucellos.py`, `tests/test_ecrire.py`, `tests/atelier.py`.
- Version 956.

**La fenêtre agrandie sous Linux** (corrigé en 0.956, là depuis la 0.860) : `io_allouer` défait rsi sous Linux (pas sous Windows) ; le tampon de l'image était donc dit
quatre fois plus grand qu'il n'est. Agrandie, la fenêtre écrivait au-delà, dans une page du cube qu'un autre fil lisait encore : des points faux, une image sur cent. Trouvé
en notant tout ce qui part vers le serveur X (un relais de sockets en Python) et en comparant une image à la suivante ; 1 119 images depuis, aucune différence. L'ancien tampon
est maintenant rendu (munmap).

**Le nom d'un module débordait** (depuis la 0.859n, corrigé en 0.956) : « geo.NOM » devenait geo__NOM dans tout le programme assemblé, même dans un fichier où geo est une
variable. `modules` (les deux compilateurs) compte maintenant les niveaux ; un module partagé laisse à sa place un module vide, qui dit que ce fichier-là connaît aussi ce
nom. Trouvé en important `ogmios/molecules.vtx` (qui importe `atomes.vtx` comme at) dans l'outil : `vtxc128.vtx` a une variable at.

**Le pas à pas** : `vtx pas` ne recopie plus les petites fonctions (`el_prof` à 3), on y entre. La pile des appels lisait un cadre de trop (l'entrée d'une fonction fait deux
demi-mots, pas huit) : elle montrait la fonction elle-même au lieu de celle qui l'appelle.

**La lecture d'Ogmios** : « '{' », « '"' » entre deux apostrophes comptaient comme du code ; `at.apres` saute maintenant les textes et les caractères, à un seul endroit.
547 programmes du dépôt relus : aucun paragraphe perdu.

## 0.957 : ce qui est encore inconnu ; les molécules

- **valeurs_lues** (vtx128.py ; vtxc128.vtx : `Suivi`, vl_…) : après la lecture du programme, avant le prélude. Chaque fonction est suivie avec deux ensembles, sûr et possible ;
  une branche qui sort ne compte pas ; un corps de boucle est joué une fois, avec en « possible » tout ce qu'il pose. La faute dite est la première du texte. Les variables
  de boîte (écrites par une fonction sans nom) n'y sont pas : `__boite_lire_…` ne passe pas par N_VAR.
- Avant de la garder, la règle a été essayée sur les 547 programmes du dépôt : trois lectures la rompaient, toutes dans `tests/ecriture/moments.vtx`, qui les faisait exprès.
- **noms_inconnus** : après resoudre_valeurs (une fonction nommée en valeur n'est plus une variable). Rien pour un module (pas de principal).
- **valeur_de_secours** : ce qui suit `sinon` se lit au niveau 3 (au-dessus des comparaisons) ; un opérateur des niveaux 0 à 2 ensuite est refusé.
- **ogmios/lire.vtx** (paragraphes, instructions, atomes ; rien ne dessine), **ogmios/molecules.vtx** (masse, signature, place, comparaison) : sortis de paillasse.vtx et de
  cube.vtx, importés aussi par vtxc/vtx.vtx. Le texte d'un ADN : seules les lignes du programme, à leur place (`__segment N` sans nom).
- **Un piège du langage, laissé** : la borne d'un `pour i dans a..f(x)` se recalcule à chaque tour ; si f parcourt x, la boucle devient carrée. À sortir de la boucle quand f ne
  fait que lire et que rien n'écrit dans la boucle (l'analyse de la 0.954 sait le dire).
- Tests : `tests/test_inconnues.py`, `tests/test_molecules.py`. Version 957.

## 0.958 : la carte dans une application ; le nouveau Gobatix

- **Le mode application** : le programme appelle un des quatre mots de la carte (`carte_…`, dans le prélude : ils ne font rien) ; en code machine, vtxc128 les renomme
  `__xk_carte_…` (`c.x_appli`), écrits dans `vtxc/runtime_x64.vtx`. Rôle 1 (« lit ») : les pages restent au processeur, une copie va à la carte (état 4 ; 7 : changée ; 2 :
  absente). Rôle 2 (« écrit ») : la page part, une lecture du processeur la fait redescendre. L'étage 1 est toujours du rôle 2. Pas de copie de garde.
- **`__xk_lister`** ne laisse à une boucle que les pages de ses rôles ; 32 pages de réserve par lancement en vol.
- **La promesse** (`tk_somme`) : une adresse faite d'une somme de constantes, du tour et d'une variable du dehors ; `<<` par une constante.
- **`x_taranis_dire_non`** : la raison d'une boucle laissée au processeur, en un seul endroit.
- **`__xk_lue`** : avant chaque lancement, un cube nommé que le noyau lit (`c.tk_lues`, noté par tk_lire) et que rien n'annonce arrête le programme ; sinon la carte n'y verrait
  que des zéros. Une adresse calculée (un cube choisi par un indice) n'est pas suivie.
- **La mémoire** : `__xk_liberer` ; les petits tampons une fois, les grands rendus quand ils grandissent ; l'ancienne image rendue quand la fenêtre change de taille.
- **VTX_TARANIS_TAMPON=grand** : pour les essais avec la carte logicielle (lavapipe), qui annonce 128 Mo par tampon et en supporte plus. Ne sert qu'à cela.
- **Un essai qui trompe** : dès qu'un pilote Vulkan logiciel est installé sous Linux, les programmes forgés par Rust s'en servent, et `tests/test_tableau.py` échoue (sa limite
  de 128 Mo). Le cacher aux vérifications.
- **Les textes f** : `fin_forme` et `saut_forme`, les mêmes dans les deux compilateurs ; si rien ne ferme ainsi, l'ancienne lecture (le premier guillemet) garde ses messages.
- **`modules()`** : les valeurs des énumérations d'un module (`K_MODULES_V`) ne sont renommées ni à leur déclaration, ni comme étiquettes d'un `selon`.
- **Gobatix** (`gobatix/`) : `matiere.vtx` (la matière, ses gestes, annuler), `vue.vtx` (la vue au processeur), `carte.vtx` (la même vue, par la carte), `gestes.vtx`,
  `selection.vtx`, `finesse.vtx`, `fichier.vtx` (.gob), `chaudron.vtx`, `materiaux.vtx`, `toile.vtx` et `table.vtx` (la toile et sa salle), `vannerie.vtx` et `exports.vtx`
  (les polygones, leurs fichiers), `potions.vtx` et `recettes.vtx` (le Druide), `seance.vtx` (ce qu'il mesure), `outils.vtx` (les icônes). La vue de la carte et celle du
  processeur sont le même calcul : deux de plus grand écart sur 255. `gobatix/ancien/` : ce que Gergovie 2 lit encore.
- Tests : `tests/test_gobatix.py` (et `tests/gobatix/epreuve.vtx`), `tests/test_carte_application.py`. Version 958.

## 0.959 : la retopologie vivante, la peau Hex

- **Le chemin** (`gobatix/`) : `vannerie.vtx` (la peau fine : une case, un sommet par peau qui la traverse ; `poser_et_tisser` ôte les grains de moins de 54 faces et, dans la coque,
  les creux enfermés, puis bouche les fentes de moins de quatre points), `croix.vtx` (une croix par nœud, lissée d'étage en étage ; un étage ne mélange pas les six faces du cube),
  `tissu.vtx` (les pas entre voisins, les pôles mariés, `redresser`, `accorder`, les vagues, `detordre`, `detendre`, les pointes), `soins.vtx` (les faces, les plaies refermées,
  `jumeler` et `dedoubler`, `soigner`, les arêtes vives par échelles entières, `diviser` au-delà d'une grille de 240), `peau.vtx`.
- **Fermé par construction** : on compte combien de fois une arête est prise dans chaque sens, et l'on referme la différence ; puis chaque côté de face choisit une fois son jumeau, et
  chaque sommet se dédouble, un par ronde de faces.
- **La peau Hex** (`peau.vtx`) : seize petits carrés par face ; ce que les pentes des coins prévoient (un cubique par arête), et un chiffre pour l'écart : 0 rien, 1 à 7 dehors, F à 9
  dedans, 8 variable (quatre chiffres de plus). `pas` : le plus petit qui laisse trois points sur cent à « variable ». Une arête s'écrit une fois, la face d'en face la lit à l'envers.
- **Le fichier `.peau`** : « PEAU », un octet 1, un octet `cran` (8, 9, 10 : un cube de 256, 512, 1024 points), trois mots de quatre octets, le petit bout d'abord (pas, sommets, faces) ;
  par sommet, trois places de deux octets, la pente sur deux octets (une sphère dépliée sur un carré), la couleur sur trois ; par face, quatre écarts de numéro, de longueur variable ;
  un bit par case (arête ou milieu de face) qui a des chiffres ; les chiffres, deux par octet.
- **La table des arêtes** (`ARS`) a deux millions de places : pleine, `arete` tournerait sans fin.
- **vtx forger** disait « écrit » quand le fichier ne s'ouvrait pas (le programme d'avant tournait encore) : `x_ok` = 2, et le pilote le dit.
- **Le témoin de `vtxc128 seul`** : 21 empreintes refaites en 0.958. Le prélude a quatre fonctions de plus (les mots de la carte), donc les programmes compilés sans optimisation ont
  seize mots de plus ; toutes les sorties, et les mots optimisés, sont les mêmes.
- **vtx druide** dit aussi les boucles « en bandes » : sur tous les cœurs, ou dans un seul fil (avant, sans un mot), et ce qui l'y garde (`x_fil_non`). Trouvé ainsi : une fonction
  qui rend plusieurs valeurs les prend dans le tas, et le tas est commun ; dans `gobatix/`, les croix, les sommets, la peau se calculent encore dans un seul fil.
- **La pièce noire** (la 0.958 chez le créateur, RTX 3070, pilote NVIDIA 621.47) : la carte lisait bien la matière et se trompait dans `(w >> 24) & 255 - (w >> 56)` : le bas du
  résultat juste, le haut plein de chiffres du mot. Le vide devant la pièce paraissait plein. Trouvé avec `gobatix/voir_la_carte.vtx` : chaque morceau de la vue, par la carte puis
  par le processeur, et le premier qui diffère. **Une carte logicielle juste ne prouve rien pour une vraie carte.**
- **`tk_refermer`** (`vtxc/vtxc128.vtx`) : une borne par nombre du noyau (une variable : la plus large de ce qu'on y range, au point fixe) ; une soustraction dont le résultat tient sous
  2^31 s'écrit `((a + 2^32 - b) & (2^33 - 1)) - 2^32`. **Tout en 64 bits** (le créateur, 19 h 17 : « Pas de 32 bits. Du 64 »). Quatorze écritures essayées sur sa carte : les décalages
  (`<< 32`, puis `.>> 32`) se trompaient encore ; ne pas remplacer le masque sans rejouer `gobatix/voir_la_carte.vtx` chez lui. Le reste signé d'une variable s'écrit `a - (a / b) * b` :
  le même pilote prend `OpSRem` sans signe.
- **La place 0** de la mémoire de la carte, où tombe une lecture hors du monde, est mise à zéro au rangement (`__xk_lancer`) : une vraie carte garde ce qu'un autre y a laissé.
- **Gobatix se relit** (`carte.fautes_de_la_carte`) : quatre cents points de la première image, puis de loin en loin, refaits par le processeur ; s'ils diffèrent, il le dit et dessine
  sans la carte.
- Tests : `tests/gobatix/tissu.vtx` (par `tests/test_gobatix.py`), `tests/test_partage.py`. Version 959.

## 0.960 : la révision depuis la base

- **Un seul compilateur évolue** : `vtxc/vtxc128.vtx`. `vtx128.py` et la machine Rust ne reçoivent plus les nouveautés ; ils restent les témoins de tout ce qui existait à la 0.959
  (les essais « les mêmes mots » ne portent que sur cela). Avant de livrer : chaque programme du dépôt, compilé par le père et par le neuf, donne les mêmes mots, ou l'on sait
  pourquoi non.
- **Tout ce que l'outil porte** (vtx.vtx, vtxc128.vtx, prelude, `druide/passeur.vtx`, `druide/dictionnaire.vtx`, `ogmios/lire.vtx`, `atomes.vtx`, `molecules.vtx`, `lugus/`)
  s'écrit dans la grammaire du père. Ogmios, Sucellos et Gobatix sont compilés par le neuf.
- **Les passes** : le lexeur, les retraits (`rt_*` : les tournures, `rt_une_ligne`, `rt_apres_type`), les modules (`modules_casse` : la casse dans un module ; un mot du langage y garde
  son sens), les phrases (`h_*`, qui commence par `h_casse`), l'écriture, l'arbre, les types, le code.
- **Le juge des promesses** (`chimie/adn_lecteur.vtx`, `ecarter_les_voisines`) : une fonction gardée que personne n'appelle (recopiée là où elle sert) reste après une autre dans la
  même molécule ; ce qu'elle touche était mis au compte de sa voisine. La carte rangée, elle, n'a pas changé.
- **La carte, d'un seul geste** : `tk_geste`, `tk_ajout`, `tk_minimum` ; `__xk_atome()` demande `VK_KHR_shader_atomic_int64` ; la promesse d'un cube (`(promesse >> 40) == 1`) porte la
  fréquence dans ses huit bits bas et le geste ensuite. Sans l'extension, le processeur, les mêmes nombres (`taranis/carte_gestes.vtx`).
- **L'arête courbe** (`belenos/arete_courbe.vtx` le format et le dessin, `gobatix/aretes.vtx` pour la Vannerie) : une arête = 32 bits, huit chiffres hex : 0 le pas, 1 le milieu, 2-3 les
  quarts, 4-7 les huitièmes ; 8 = variable. Une face = 128 bits. La même image par la carte et par le processeur (au plus 2 sur 255) ; `gobatix MODELE --mesurer` le vérifie.
- **Le dictionnaire** (`druide/dictionnaire.vtx`) : 327 mots, trois langues, chaque colonne sans doublon : c'est ce qui rend la traduction réversible. Un nom du programme qui est un mot de
  la langue d'arrivée prend un « _ », un nom qui finit par « _ » suit la même règle. `tests/test_dictionnaire.py` fait l'aller et retour de tout le dépôt.
- **Ogmios, une feuille traduite** : la paillasse, le cube et les atomes lisent une page française cachée, ligne pour ligne (`Feuille.fr`) ; `meme_place` retrouve les morceaux d'une ligne
  par ses signes, qui ne changent pas d'une langue à l'autre. Ses cases ne se modifient pas ; le texte, si.
- **Ouvert** : `d["x"] sinon "texte"` sur un dictionnaire de nombres montre une adresse au lieu d'être refusé ; le type du résultat d'une réaction n'est pas deviné (`t: flottant` à écrire) ;
  un tableau de n-uplets, un tableau de dictionnaires de textes sont refusés ; les messages d'erreur ne sont qu'en français ; tisser 5 785 faces prend 7,7 s ici, dont 3 à apaiser les croix.
- Tests : `tests/test_revision.py`, `tests/test_dictionnaire.py`, `tests/test_ogmios.py`, `tests/gobatix/epreuve.vtx` (les arêtes courbes). Version 960.

## 0.961 : ce qui vit, les broches, l'ossature du maillage

- **L'ordre des passes de phrases** (`h_vivre`) : `h_ecouter` (les broches), `h_vaut` (les formules), `h_les_deux_ici`, `h_ensemble`, `h_quand`, puis les marques `__ensemble` sont ôtées. Les
  noms construits par ces passes passent par `nom_sous` : le compilateur compare des noms rangés, pas des textes.
- **Les broches** : services 67 (la masque des broches) et 68 (`io_veiller`). Linux : un `poll`. Windows : un fil lecteur par broche, qui dort, et un seul événement. Côté vtx : `__br_*`, l'état
  dans `@3[14680151]`. Seize au plus.
- **Ensemble** : services 69 à 71 (le texte retenu puis rendu en colonnes), `__col_*`, `@3[14680152]`. Ce qu'un paragraphe change, un autre ne peut ni le lire ni le changer : `h_ensemble` le
  refuse à la compilation. Cette règle prépare les paragraphes sur plusieurs cœurs.
- **Le prélude** : jamais de texte écrit dedans (il est rangé dans tous les programmes) ; `texte_neuf` et `changer_car` à la place.
- **Un module importé par deux autres sous le même nom est un seul module** (`importer_les_communs`).
- **L'ossature** (`gobatix/ossature.vtx`) : les arêtes vives et les coins trouvés avant de tisser. Le tissu (`tissu.vtx`), les croix (`croix.vtx`) et le poli (`soins.vtx`) s'y tiennent.
  `soins.vtx`, l'aimant (`aimants_`, `noter_pli`) : un sommet garde la pente de l'endroit où il est né ; sans cela, le poli rétrécissait les pièces minces (une lame de 16 points finissait à 4,5).
  `suivre_au_mieux` : si un bout de la pièce manque, on recommence avec moins d'arêtes, et l'on garde le meilleur.
- **La symétrie** (`gobatix/symetrie.vtx`, `sy.tresser` : c'est lui qu'il faut appeler) : `miroirs` cherche les plans ; `va.murs` (MIROIRS, MIROIR) coupe la pièce ; l'ossature garde toujours le bord
  de la coupe (`couture`) ; `refleter` ôte les faces de coupe, recolle, écarte les ponts (une arête qui irait d'un bord à l'autre), ramène la couture sur la peau. Mesuré, 1 500 faces : la boîte de
  3,2 à 0,9 s, l'engrenage de 3,1 à 0,9, le tuyau de 3,1 à 0,8 et sans un seul pôle. Un casque, une épée, un Gaulois : la moitié tisse moins bien que le tout (la coupe d'une coque mince n'a pas la
  place d'une face) ; seulement si on le demande.
- **Mesurer la carte** : `gobatix MODELE --mesurer` dit aussi ce qu'une image coûte sans attendre l'écran. L'autre chiffre plafonne à la cadence de l'écran.
- **Les lettres à l'écran viennent de DejaVu** : `TIERS.md` porte leur licence, à livrer avec tout ce qui les contient.
- **La croix celtique** (l'idée du créateur, 18 h 29) : sur un disque, un carré, la croix, le cercle, quatre pôles aux coins du carré. Nos pôles tombent à 0,88 du rayon, et sur le bord même à
  700 faces ; en grille, l'angle est le plus droit entre 0,5 et 0,75 selon le nombre de rangées (0,618 convient, sans être un point à part). À faire : ne jamais laisser un pôle à moins de deux rangées
  du bord d'un disque.
- **Ouvert** : les paragraphes d'`ensemble` sur plusieurs cœurs ; `arrêter` dans un `quand` ; des broches sur un fichier et un port série ; tisser reste lent (3 s ici pour un engrenage de 1 500
  faces, 9 à 12 s à 6 000).
- Tests : `tests/test_vivre.py`, `tests/gobatix/angles.vtx`, `tests/gobatix/symetrie.vtx`. Version 961.

## 0.962 : les nids d'abeille

- **`gobatix/nid.vtx`** (`t.maniere == 3`, appelé par `sy.tresser`) : la peau fine, un germe par alvéole, chaque point au germe le plus proche, le germe au milieu de ses points, trente fois (Lloyd).
  Un sommet du tissu est là où trois cellules se touchent. Chaque alvéole a un cœur, sur la peau ; ses faces sont des losanges `(cœur, a, b, c)`, et un triangle à la fin si elle a un nombre impair de
  côtés. Taranis, la peau Hex et les fichiers n'ont rien eu à apprendre ; `aretes.vtx` tait seulement le fil du dedans, et le `.obj` rend l'alvéole entière.
- **L'angle est un quit** (`ANGLE`) : faux, moins de 4 degrés d'un point au suivant ; vrai, plus de 35, ou une arête de l'ossature, même adoucie ; variable, entre les deux ; inconnu, un point seul.
  vrai arrête la cellule ; variable fait payer l'angle (`RONDE` = 40 si la pièce n'a presque pas de plis, `COURBURE` = 8 sinon). Pas de seuil à dix degrés : progressif marche mieux, mesuré.
- **En rangs** (`en_rangs`) : chaque côté reçoit un pavage d'hexagones sur les mêmes hauteurs. Sur la boîte à 6 000 faces : 91 hexagones sur cent, et d'un côté à l'autre moins d'un degré d'écart.
  Un hexagone revient sur lui-même tous les 60 degrés, non 90 : le dessus d'un cube suit deux de ses bords et se présente à 30 degrés des deux autres. On ne peut pas faire mieux.
- **`equilibrer`**, **`repeupler`** : une cellule trop petite s'en va, une trop grande se partage, une plage sans germe en reçoit un. **`boucher`** : le tissu est fermé, toujours.
- **Mesuré**, environ 2 800 triangles, écart moyen en millièmes de point, carrés puis nids (faces plates) : boîte adoucie 121, 40 ; anneau 197, 78 ; tige 101, 50 ; casque 526, 323 ; Gaulois 486, 277 ;
  porte 601, 317 ; boule 159, 152 ; mais tuyau 105, 121 et engrenage 33, 54. Arêtes courbées, les carrés gardent l'avantage partout (casque 148, 226) : leurs arêtes longues suivent mieux la peau.
- **Deux fautes de même sorte, trouvées ici** : `>>` sur un nombre qui peut être négatif. Il faut `.>>`. Elles mêlaient les rangs et jetaient la moitié des germes sans rien dire.
- **La symétrie** : au-delà de 4 000 faces, une moitié reflétée où rien ne manque suffit ; le casque à 6 000 faces n'est plus tissé deux fois (16 s, puis 7).
- **Ouvert** : une scène entière (Auvergne) garde une alvéole sur dix mal formée, et compte trop de faces quand on en veut peu ; un tonneau cerclé tient mal ses cercles à 1 500 faces ; la symétrie ne
  sert pas encore aux nids ; la matière rangée en nid d'abeille (un cube et son anticube décalé) : 20 à 24 % plus exacte à nombre de points égal, mais elle change les fichiers et les pinceaux.
- Test : `tests/gobatix/nids.vtx`. Version 962.

## 0.963 : les traits du créateur ; l'essai court

- **`gobatix/traits.vtx`** : `m.traits`, à la pièce et non au tissu (section `PLIS` du `.gob`), en points d'un cube de 256. `marquer` dit à chaque sommet de la peau fine s'il est sur un pli (moins de trois
  quarts de maille, compté le long de la peau : la bande est assez large pour que rien ne passe) et ce qu'il pèse. Un pli devient « vrai » dans le quit de l'angle ; un point serré pèse 16, et la taille
  d'une alvéole va comme la racine quatrième de ce poids : deux fois plus petite.
- **Un bras plié, mesuré** (une tige, 90 degrés, écart moyen à la vraie peau pliée) : carrés 0,231 avec 1 164 triangles ; alvéoles 0,312 avec 1 110 ; alvéoles serrées au coude 0,182 avec 956. Le
  plus grand écart reste aux carrés (0,59 contre 0,79). Un modèle articulé complet n'a pas été essayé.
- **Essayé et non gardé** : des tailles mêlées toutes seules, plus petites où la peau tourne : rien n'y gagne, la pente les serre déjà.
- **Ouvert** : les coutures de dépliage (UV) ; les plis tracés en feraient de bonnes. Gobatix n'écrit pas encore d'UV.
- **L'essai** : `essai-VERSION.bat` forge, vérifie le point fixe, puis ne joue que le nouveau et une seule mesure de la carte. Les parties 4 à 23 restent dans l'essai complet, joué sous Wine.
- **Quatre nombres à la fois** (pas encore dans vtx, mesuré) : voir `claude/vtx-quatre-a-la-fois.md` dans le projet. Version 963.

## 0.964 : quatre tours à la fois, huit quand un tour attend le précédent

- **Où** : `vtxc/vtxc128.vtx`, de « 0.964 : quatre tours à la fois » (structure `Quatre`) à `xq_rendre` ; appelé à l'entrée des deux « pour » du code machine (`x_instr`, `x2_instr`) et dans
  `x_part_ecrire` (les lots deviennent des multiples de 4 ou 8).
- **Comment** : `x_part` prouve que les tours ne se gênent pas. Le corps se coupe : un début de pur calcul (copié, `xq_redire` y redit les décalages en divisions), par quatre, masques compris ; une fin
  (les cases écrites, les sommes d'entiers), voie par voie, par le code ordinaire. Ce qu'une case reçoit se calcule dans une variable cachée (`__q0` à `__q3`, `xq_cacher`).
- **Les entiers du début vivent en double**, exacts sous 2^52 ; `xq_bornes` le prouve. `xq_serrer` cherche les bornes de chaque variable jusqu'à ce que rien ne bouge ; seules celles qui grandissent toujours
  sont vérifiées en route. Un produit trop long est vérifié au milieu (`gardes`).
- **« malade »** : un registre où tout problème se note ; testé à chaque tour de boucle du dedans et avant la fin. Rien n'est encore écrit à ce moment-là : le groupe se rejoue.
- **Les pièges rencontrés** : les registres xmm que la fonction n'a pas réservés sont à celles qui l'appellent (`xq_garder`) ; quatre écritures de 8 octets suivies d'une lecture de 32 bloquent le processeur
  (d'où `vpinsrq`) ; la pile doit être alignée sur 32 ; le compilateur se compile sans prélude : pas de tableau écrit `[a, b]` dans vtxc128.
- **Mesuré** (un cœur, la machine de Claude, le meilleur de trois) : fractale 2 370 → 527 ms ; norme spectrale 431 → 153 ms ; polynôme 127 → 56 ms ; `o = a k + b` 32 → 23 ms ; les planètes (cinq corps) : inchangé.
- **Seize** : un prototype en C du même calcul, avec le même arrondi, un, deux, quatre groupes : 990, 672, 667 ms. D'où huit, et pas seize.
- **Vérifié** : plus de 1 300 programmes au hasard comparés à la 0.963 pendant l'écriture, puis `tests/test_quatre.py` contre la machine Rust.
- **À savoir** : les quatre cases d'une lecture se lisent avant le calcul. Si deux tours voisins sortent chacun d'un tableau différent, l'erreur dite peut être celle du second ; une seule case fautive
  se dit comme avant (essai « une case hors du tableau »).
- **Ouvert** : les sommes à virgule (le créateur devrait accepter un autre ordre, donc d'autres derniers chiffres) ; les champs d'une structure ; `min`, `max` et `absolu` sur les flottants ; les entiers seuls ;
  arrondir une seule fois à la fin d'une formule (plus rapide, d'autres derniers chiffres : à décider par lui). Version 964.
